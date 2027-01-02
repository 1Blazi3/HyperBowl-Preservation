"""Enable the six-lane Plus idle rotation with Arcade first-ball recordings."""
import hashlib
import math
import statistics
import struct
import re

# Indexed by Plus lane ID. Replay numbers follow Arcade recording order.
REPLAY = bytes((0, 3, 5, 1, 2, 4, 6))
INVERT = bytes(range(255, -1, -1))
# Display profiles rewrite 0xa8800..0xa887f for the framed lane preview.
STREET = 0xa8900


def branch(op, source, target):
    opcode = bytes.fromhex(op)
    return opcode + struct.pack('<i', target - source - len(opcode) - 4)


def street_events(data):
    # Closest recorded passes through the lamp bases and manhole.
    # Newest event first so the later manhole hit supersedes lamp 11.
    table = bytearray()
    for take, frame, name in [(0,364,b'_18'), (1,350,b'_18'),
                              (2,454,b'Manh'), (3,349,b'Manh'), (3,97,b'_11')]:
        table.extend((data/f'04-{take:04}.rec').read_bytes()[:4])
        table.extend(struct.pack('<f4s', frame/30, name))
    code = bytearray()
    def emit(s):
        code.extend(bytes.fromhex(s))
    # Preserve registers for the water check. Search the active scene's
    # CFlippers for the matching name and advance only from state zero.
    emit('60 83be c00f0000 05')
    exits = []
    def finish(op):
        emit(op+' 00')
        exits.append(len(code)-1)
    finish('75')
    emit('8b16 bb408c4a00 8b4224')
    loop = len(code)
    emit('3903 7508 8b4220 3b4304 730c 8b4224')
    emit('83c30c 81fb 7c8c4a00')
    code.extend((0x72,(loop-len(code)-2)&255))
    finish('eb')
    found = len(code)
    code[loop+11] = found-loop-12
    emit('8b7b08 8b4274 8b5278')
    scan = len(code)
    emit('39d0')
    finish('73')
    emit('8b08 83c004 8139 309a4a00')
    def skip(op):
        code.extend((op,(scan-len(code)-2)&255))
    skip(0x75)
    emit('8bb1 e0000000 85f6')
    skip(0x74)
    emit('393e 740d 813e 53747265')
    skip(0x75)
    emit('397e0c')
    skip(0x75)
    emit('83b9 08030000 00')
    finish('75')
    emit('6aff')
    code.extend(branch('e8',STREET+len(code),0x24e60))
    for pos in exits:
        code[pos] = len(code)-pos-1
    emit('61')
    code.extend(branch('e9',STREET+len(code),0xa8120))
    return code, table


def water_event(data):
    # Only called from the attract update. Replay transforms don't generate
    # the physics event that normally starts the Fire_Water_1 flipper.
    code = bytearray()
    labels, jumps = {}, []
    def emit(hex_bytes):
        code.extend(bytes.fromhex(hex_bytes))
    def jump(op, label):
        emit(op + ' 00')
        jumps.append((len(code)-1, label))
    emit('83be c00f0000 05')  # SF only
    jump('75', 'done')
    emit('8b16 8b4224')  # scene and recording duration
    # Identify the two takes where the hydrant moves. Use the first
    # displacement frame in each recording (360 and 349 at 30 Hz).
    emit('3d')
    code.extend((data/'04-0000.rec').read_bytes()[:4])
    jump('75', 'second')
    emit('b8 00004041')
    jump('eb', 'time')
    labels['second'] = len(code)
    emit('3d')
    code.extend((data/'04-0001.rec').read_bytes()[:4])
    jump('75', 'done')
    emit('b8')
    code.extend(struct.pack('<f', 349/30))
    labels['time'] = len(code)
    emit('394220')  # positive float elapsed >= event time
    jump('72', 'done')
    emit('8b4274 8b5278')
    labels['loop'] = len(code)
    emit('39d0')
    jump('73', 'done')
    emit('8b08 83c004 8139 309a4a00')  # CFlipper
    jump('75', 'loop')
    emit('50 8b81 e0000000 85c0')
    jump('74', 'next')
    emit('8138 46697265')  # Fire
    jump('75', 'next')
    emit('817804 5f576174')  # _Wat
    jump('75', 'next')
    emit('817808 65725f31')  # er_1
    jump('75', 'next')
    emit('58 80b9 1d030000 00')  # already visible?
    jump('75', 'done')
    emit('6aff')  # standard advance from the hidden state
    code.extend(branch('e8', 0xa8120 + len(code), 0x24e60))
    jump('eb', 'done')
    labels['next'] = len(code)
    emit('58')
    jump('eb', 'loop')
    labels['done'] = len(code)
    emit('8bce')
    code.extend(branch('e9', 0xa8120 + len(code), 0x11bb0))
    for pos, label in jumps:
        code[pos] = struct.pack('b', labels[label]-pos-1)[0]
    return code


def patch_image(image, data):
    result = bytearray(image)
    def put(offset, expected, replacement):
        if len(expected) != len(replacement) or result[offset:offset+len(expected)] != expected:
            raise ValueError(f'Unexpected Plus attract code at {offset:#x}')
        result[offset:offset+len(expected)] = replacement

    # Reserve 56 zero-initialized bytes in the unused tail of the last
    # .data page. DWORD mask followed by the last two lane IDs.
    section = struct.unpack_from('<I', image, 0x3c)[0] + 248 + 2*40
    if image[section:section+5] != b'.data':
        raise ValueError('Missing Plus data section')
    put(section+8, struct.pack('<I', 0xa5b88), struct.pack('<I', 0xa5bc0))
    pick = bytearray.fromhex(
        'ff15 cc924a00 bb06000000 bf88bb5600 '  # clock, lane count, state
        '31ed 833f7e 7502 892f')  # clear the mask after six different lanes
    again = len(pick)
    pick.extend(bytes.fromhex('69c0 b179379e 05 15cd5b07 89c1 f7e3 42 89c8'))
    for test, retry in [('385704', 0x74), ('385705', 0x74), ('0fab17', 0x72)]:
        # Reject either recent lane, then test-and-set the chosen bit.
        pick.extend(bytes.fromhex(test))
        pick.extend((retry, (again - len(pick) - 2) & 255))
    pick.extend(bytes.fromhex(
        '8a4704 884705 885704 8996 c00f0000 '
        '83fa06 7502 31d2 8996 f40f0000'))
    selector = bytearray(b'\x90' * (0xb0a9-0xb028))
    selector[:len(pick)] = pick
    selector[len(pick):len(pick)+5] = branch('e9', 0xb028+len(pick), 0xb0a9)
    selector[-7:] = REPLAY
    # Check the recording clock every tick, independently of the two
    # overlay phases. Use the normal teardown with EBX cleared at expiry.
    gate = bytes.fromhex('8b0e 8b5120 3b5124 7207 31db')
    gate += branch('e9', 0xa81b0+len(gate), 0xb3a7)
    gate += bytes.fromhex('8b4e18 8b11')  # displaced overlay virtual call setup
    gate += branch('e9', 0xa81b0+len(gate), 0xb37d)
    if hashlib.sha256(image[0xb028:0xb0a9]).hexdigest() != '09f0bbd13d6f00f435f7abc41ea0cf1b2ec7d6373b9ab498380eee37761e7534':
        raise ValueError('Unexpected Plus idle selector')
    put(0xb028, image[0xb028:0xb0a9], selector)
    put(0xa81b0, bytes(len(gate)), gate)
    put(0xb378, bytes.fromhex('8b4e188b11'), branch('e9',0xb378,0xa81b0))
    # Keep the first overlay reset. A completed second phase waits for expiry.
    put(0xb390, bytes.fromhex('7515'), bytes.fromhex('7578'))
    # Independent time sample for the take. EDI is the scene's record_n.
    # Per-lane DWORD of used takes plus last take (one-based).
    take = bytearray.fromhex(
        '53 ff15 cc924a00 8b8e c00f0000 8d1ccd 88bb5600 '
        '89f9 ba01000000 d3e2 4a 3913 7506 c703 00000000')
    retry = len(take)
    take.extend(bytes.fromhex('69c0 6bcaeb85 05 15cd5b07 89c1 f7e7 89c8 42 385304'))
    take.extend((0x74, (retry-len(take)-2)&255))
    take.extend(bytes.fromhex('4a 0fab13'))
    take.extend((0x72, (retry-len(take)-2)&255))
    take.extend(bytes.fromhex('8d4201 884304 5b c3'))
    put(0xa8da8, bytes(len(take)), take)
    put(0xb1b0, bytes.fromhex('ff15cc924a008bc8b8abaaaaaaf7e18bc233d2d1e8f7f78b8ec00f000033c083f9030f95c040'),
        (branch('e8',0xb1b0,0xa8da8) + bytes.fromhex('8b8e c00f0000 0fb681 a2b04000')).ljust(38, b'\x90'))
    street, table = street_events(data)
    if len(street)>0x80:
        raise ValueError('Street events exceed the space before the startup hook')
    put(STREET, bytes(len(street)), street)
    put(0xa8c40, bytes(len(table)), table)
    event = water_event(data)
    put(0xa8120, bytes(len(event)), event)
    put(0xb2c3, bytes.fromhex('e8e8680000'), branch('e8',0xb2c3,STREET))
    return result


def prepare(data):
    # Keep the Plus takes at index zero, followed by all Arcade takes.
    for scene, count in [('regalleyscene1', 4), ('romanscene2', 5)]:
        path = data / f'v5-{scene}.enc'
        raw = path.read_bytes().translate(INVERT)
        raw, hits = re.subn(rb'(?m)^(parameter[ \t]+\d+[ \t]+record_n[ \t]+)\d+\b',
                            lambda m: m[1] + str(count).encode(), raw)
        if hits != 1:
            raise ValueError(f'Unexpected record_n in {path}')
        path.write_bytes(raw.translate(INVERT))

    # The converted SF scene omits cable car 10. Each recording consists
    # of a duration followed by consecutive named animation blocks.
    marker = b'CAnimation\0'
    for index in range(4):
        path = data / f'04-{index:04}.rec'
        raw = path.read_bytes()
        start = raw.find(marker + b'Cable_Car_10\0')
        if start >= 0:
            end = raw.index(marker + b'Pin1\0', start)
            if raw.index(marker, start + len(marker)) != end:
                raise ValueError(f'Unexpected cable car tracks in {path}')
            path.write_bytes(raw[:start] + raw[end:])

    # Keep every original transform. Only the scene's end time changes.
    # Matrix Y.Y measures the pin's tilt. Ship roll stays above this
    # threshold for standing pins. Allow three seconds from the first fall.
    for path in sorted(data.glob('0[1-6]-*.rec')):
        raw = bytearray(path.read_bytes())
        falls = []
        for track in raw.split(b'CAnimation\0')[1:]:
            if re.fullmatch(rb'Pin(?:10|[1-9])', track.split(b'\0', 1)[0]):
                for frame, key in enumerate(struct.iter_unpack('<12fI', track[62:])):
                    if abs(key[4]) < 0.75:
                        falls.append(frame)
                        break
        if falls:
            end = min(struct.unpack_from('<f', raw)[0], min(falls)/30 + 3)
            struct.pack_into('<f', raw, 0, end)
            path.write_bytes(raw)

    sync_tokyo(data)


def route(path):
    # Convert GAF matrix rows to the column order used by REC.
    keys = []
    for frame in path.read_text(encoding='ascii').split('(frame-number ')[1:]:
        matrix = frame.split('matrix[] <', 1)[1].split('>', 1)[0]
        v = list(map(float, matrix.replace(';', ' ').split()))
        keys.append(tuple(v[i] for i in (0,4,8,1,5,9,2,6,10,12,13,14)))
    return keys


def traffic_clock(cars, routes):
    # Each Arcade take begins near bridge key 74. Fit each recorded frame
    # independently so the map paths follow variations in recording speed.
    phase = 74.0
    for frame in range(len(cars[1])):
        estimates = []
        for car in range(1, 13):
            point = cars[car][frame][9:12]
            best, estimate = 0.05, None
            for path in routes[car]:
                for j in range(int(phase)-1, int(phase)+3):
                    k = j % 418
                    a, b = path[k][9:], path[k+1][9:]
                    if math.dist(point, a) > 4:
                        continue
                    delta = [y-x for x,y in zip(a,b)]
                    length2 = sum(d*d for d in delta)
                    if not 0.001 < length2 < 16:
                        continue
                    t = sum((v-x)*d for v,x,d in zip(point,a,delta))/length2
                    if -0.01 <= t <= 1.01:
                        error = math.dist(point, [x+t*d for x,d in zip(a,delta)])
                        if error < best:
                            best, estimate = error, j+t
            if estimate is not None:
                estimates.append(estimate)
        if len(estimates) < 3:
            raise ValueError(f'Cannot match Tokyo traffic at frame {frame}')
        phase = statistics.median(estimates)
        yield phase


def sync_tokyo(data):
    # Sample both phases of the installed map routes into the demo only.
    routes = {i: [route(data/f'hbt{i:02}{suffix}.gaf') for suffix in 'ab']
              for i in range(1,35)}
    marker = b'CAnimation\0'
    for index in range(4):
        path = data / f'06-{index:04}.rec'
        header, *tracks = path.read_bytes().split(marker)
        names = [f'Tokyo_Car_{i}'.encode() for i in range(1,41)]
        if [q.split(b'\0',1)[0] for q in tracks[:40]] != names:
            raise ValueError(f'Unexpected traffic in {path}')
        cars = {i: list(struct.iter_unpack('<12fI', tracks[i-1][62:])) for i in routes}
        clock = list(traffic_clock(cars, routes))
        extras = []
        for i, pair in routes.items():
            source = tracks[i-1]
            for offset, lane in zip((0,40), pair):
                track = bytearray(source)
                name = f'Tokyo_Car_{i+offset}'.encode()
                track[:len(name)+1] = name + b'\0'
                # Short routes use 29 intervals per bridge lap. The
                # middle crossroads run twice as fast as the bridges.
                rate = (29 if len(lane)==30 else 418 if 15<=i<=30 else 209)/209
                for frame, tick in enumerate(clock):
                    pos = tick * rate
                    k = int(pos) % (len(lane)-1)
                    values = [a+(b-a)*(pos%1) for a,b in zip(lane[k],lane[k+1])]
                    original = cars[i][frame]
                    if math.dist(values[9:],original[9:12]) < 0.65:
                        values = original[:12]
                    struct.pack_into('<12f',track,62+frame*52,*values)
                if offset:
                    extras.append(track)
                else:
                    tracks[i-1] = track
        path.write_bytes(marker.join([header,*tracks[:40],*extras,*tracks[40:]]))
