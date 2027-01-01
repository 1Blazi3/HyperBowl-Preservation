r"""Give Yosemite's crossing butterflies a continuous return flight.

  py patch_yosemite_butterflies.py "C:\path\to\Data"
  py patch_yosemite_butterflies.py "C:\path\to\Data" original

Edits level2.dat and v5-forestscene3.enc. Each crossing formation gets a partner
five seconds behind it. The circling butterflies keep their original flights.
"""
import argparse
import hashlib
import math
import lzma
from pathlib import Path
import re
import struct
import tempfile

START, END = 4240349, 5461916
DIGEST = '500e57b8256201879383fe57e758dfc5617084ddb8b8bd764889007835c16ae2'
KEY = struct.Struct('<12fI')
FLIP = bytes(range(255, -1, -1))
# Tree index, first key after the jump for each of its four butterflies.
CUTS = {0: (0, 24, 89, 60), 1: (0, 24, 95, 60)}
ROOTS = (4240349, 4469666, 4611421, 4753176, 4894915, 5036667, 5178422, 5320177, END)
MAGIC = b'YOSPAIR1'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def position(key):
    return KEY.unpack(key)[9:12]


def return_flight(core):
    # The backdrop curves around the lane. Its sides reach X +/-65 and
    # its back reaches Z -62.4. Turn behind it before the diagonal entry.
    a, b = position(core[-1]), position(core[0])
    outgoing = [x-y for x, y in zip(a, position(core[-2]))]
    incoming = [x-y for x, y in zip(b, position(core[1]))]
    side = math.copysign(1, a[0])
    steps = 239-len(core)

    approach = 32
    rear = -76
    # Projected X depends on depth. Move inward throughout the approach
    # so perspective cannot pull the butterfly outward as it flies closer.
    # The final step matches the first authored displacement exactly.
    bend = (b[2] + incoming[2]*approach - rear)/(approach*(approach-1))

    def entry(n):
        depth = bend*n*(n-1)
        return (b[0] + incoming[0]*n + side*1.05*depth,
                b[2] + incoming[2]*n - depth)

    entry_x, _ = entry(approach)
    entry_dx = entry_x - entry(approach-1)[0]
    entry_dz = rear - entry(approach-1)[1]
    handle = (steps-approach-48)*.4/3

    def curve(a0, a1, a2, a3, t):
        u = 1-t
        return u**3*a0 + 3*u*u*t*a1 + 3*u*t*t*a2 + t**3*a3

    def point(i):
        if i <= 48:
            t = i/48
            x = a[0] + outgoing[0]*i + (side*82-a[0]-48*outgoing[0])*t*t
            y = a[1] + outgoing[1]*i*(1-t)**8 + math.sin(4*math.pi*t)*math.sin(math.pi*t)
            return x, y, a[2] + outgoing[2]*i*(1-t)**3
        if i >= steps-approach:
            t = (steps-i)/approach
            x, z = entry(steps-i)
            fade = max(0, (steps-i-1)/(approach-1))
            y = b[1] + incoming[1]*(steps-i)*(1-fade)**6 + .7*math.sin(math.pi*fade)**2
            return x, y, z
        t = (i-48)/(steps-approach-48)
        y = curve(a[1], a[1], b[1], b[1], t)
        if t < .6:
            return (side*curve(82, 102, 99, 90, t/.6), y,
                    curve(a[2], a[2], -60, -78, t/.6))
        u = (t-.6)/.4
        return (curve(side*90, side*84, entry_x+entry_dx*handle, entry_x, u), y,
                curve(-78, -90, rear+entry_dz*handle, rear, u))

    for i in range(1, steps):
        dx, dy, dz = (x-y for x, y in zip(point(i+1), point(i-1)))
        yaw = math.atan2(dx, dz)
        pitch = math.atan2(dy, math.hypot(dx, dz))
        c, s = math.cos(yaw), math.sin(yaw)
        h, v = math.cos(pitch), math.sin(pitch)
        yield KEY.pack(c, -s*v, s*h, 0, h, v, -s, -c*v, c*h, *point(i), 1)


def body(keys, cut, phase, restore, saved):
    # Bind each original sample to its own clock index modulo 119.
    # On an internal jump, key 119 and key 0 share the same clock tick.
    start = cut + phase*119
    if restore:
        ring = keys[:-1]
        core = (ring[start:] + ring[:start])[:119 if cut else 120]
        return core[-cut:] + core[:-cut] + ([next(saved)] if cut else [])
    if cut and not phase:
        saved.extend(keys[-1])
    core = keys[cut:119] + keys[:cut] if cut else keys
    ring = core + list(return_flight(core))
    ring = ring[-start:] + ring[:-start]
    return ring + ring[:1]


def timing(count, duration):
    return struct.pack('<IfBBf', count, duration, 0, 1, duration/(count-1))



def wings(keys):
    # Four samples per flap retain both extremes of the six-key cycle.
    angles = [math.atan2(k[1], k[0]) for k in map(KEY.unpack, keys[:6])]
    low, high = min(angles), max(angles)
    middle = (low+high)/2
    peak = high if angles[2] > angles[5] else low
    cycle = []
    for angle in (middle, peak, middle, 2*middle-peak):
        c, s = math.cos(angle), math.sin(angle)
        cycle.append(KEY.pack(c, s, 0, -s, c, 0, 0, 0, 1, *position(keys[0]), 1))
    return cycle*40 + cycle[:1]


def tree(raw, index, saved, restore=False, phase=0, shift=0):
    raw = bytearray(raw)
    if not phase:
        shift = 28 * sum(i % 4 < 2 for i in range(index))
        if restore:
            shift = -shift
        if index % 4 < 2:
            struct.pack_into('<I', raw, 38, 4 if restore else 8)
    crossing = index % 4 < 2
    duration = 5 if crossing else 3
    target = 10 if crossing else 3
    cursor = 0
    out = bytearray()
    for track in range(21):
        butterfly, part = divmod(track-1, 5)
        fixed = track == 0 or part in (2, 4)
        size = 2 if fixed else 120 if not crossing else 239 if part == 0 else 161
        count, seconds = (size, target) if restore else (120, duration)
        tail = raw.find(timing(count, seconds), cursor)
        base = tail-count*KEY.size
        require(base >= cursor+4 and raw[base-4:base] == struct.pack('<I', count)
                and struct.unpack_from('<I', raw, tail+29)[0] == count-1,
                f'Unexpected animation in formation {index}, track {track}')
        # Each added group of four siblings owns 20 nodes and eight
        # meshes. Only renumber ID fields, keeping material 1213 shared.
        fields = [base-12, tail+46]
        if track and part in (1, 3):
            fields.append(tail+63)
        for field in fields:
            old = struct.unpack_from('<I', raw, field)[0]
            struct.pack_into('<I', raw, field, old+shift)
        keys = [bytes(raw[i:i+KEY.size]) for i in range(base, tail, KEY.size)]
        if fixed or (crossing and part in (1, 3)):
            if restore:
                keys = [next(saved) for _ in range(120)]
            else:
                if not phase:
                    saved.extend(raw[base:tail])
                if fixed:
                    require(all(max(v)-min(v)<.001 for v in zip(*map(KEY.unpack, keys))),
                            'Expected a stationary transform')
                    keys = keys[:1]*2
                else:
                    keys = wings(keys)
        elif crossing:
            keys = body(keys, CUTS[index % 4][butterfly], phase, restore, saved)
        n = len(keys)
        out += raw[cursor:base-4] + struct.pack('<I', n) + b''.join(keys)
        out += timing(n, duration if restore else target) + raw[tail+14:tail+29]
        out += struct.pack('<I', n-1)
        cursor = tail+33
    out += raw[cursor:tail+55]
    return bytes(out)


def build(block):
    saved = bytearray()
    originals = [block[a-START:b-START] for a,b in zip(ROOTS, ROOTS[1:])]
    trees = []
    for i, original in enumerate(originals):
        main = tree(original, i, saved)
        if i % 4 < 2:
            # A formation receives a random starting phase which its
            # children inherit. Keep both flights under that same parent.
            # Use the compact models that reference the existing texture.
            source = 4+i%2
            next_id = (1240+29*i) + 28*sum(j%4 < 2 for j in range(i))
            shift = next_id - (1328+29*(source-4))
            partner = tree(originals[source], source, saved, phase=1, shift=shift)
            children = partner.index(timing(2, 10))+55
            main += partner[children:]
        trees.append(main)
    # Save displaced keys in unused level padding for exact restoration.
    packed = lzma.compress(saved)
    trailer = packed + struct.pack('<I8I', len(packed), *map(len, trees[:8])) + MAGIC
    room = 5750000-START-len(trailer)
    payload = b''.join(trees)
    require(len(payload) <= room, 'Not enough level padding')
    return payload.ljust(room, b'\0') + trailer


def geometry(raw, restore):
    require(len(raw) == 5750000, 'Unexpected level2.dat size')
    if raw.endswith(MAGIC):
        length, *sizes = struct.unpack_from('<I8I', raw, len(raw)-44)
        data = lzma.decompress(raw[-44-length:-44])
        saved = iter(data[i:i+52] for i in range(0, len(data), 52))
        cursor = START
        block = bytearray()
        for i, size in enumerate(sizes):
            block += tree(raw[cursor:cursor+size], i, saved, restore=True)
            cursor += size
        block = bytes(block)
        require(build(block) == raw[START:], 'Modified butterfly data')
    else:
        require(not any(raw[END:]), 'Level padding is in use')
        block = raw[START:END]
    require(hashlib.sha256(block[38:]).hexdigest() == DIGEST, 'Unexpected Yosemite level')
    return raw[:START] + (block.ljust(len(raw)-START, b'\0') if restore else build(block))


def scene(raw, restore):
    text = raw.translate(FLIP)
    pattern = rb'(?m)^load[ \t]+moth(?:_[234])?[ \t]+-1[ \t]+2[ \t]+1[ \t]+none[ \t]+-1[ \t]+(?:3|5|10)[ \t]*\r?\n'
    rows = list(re.finditer(pattern, text))
    require(len(rows) == 8, 'Unexpected butterfly load commands')
    original = [re.sub(rb'10(?=\s*$)', b'5', m[0]) for m in rows[:8]]
    patched = [re.sub(rb'5(?=\s*$)', b'10', line) for line in original]
    current = text[rows[0].start():rows[-1].end()]
    require(current in (b''.join(original), b''.join(patched)), 'Unexpected butterfly section')
    return text.replace(current, b''.join(original if restore else patched), 1).translate(FLIP)


def write(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as file:
        tmp = Path(file.name)
        file.write(data)
    try:
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('data', type=Path)
    parser.add_argument('mode', choices=('apply', 'original'), nargs='?', default='apply')
    args = parser.parse_args()
    restore = args.mode == 'original'
    dat = args.data / 'level2.dat'
    enc = args.data / 'v5-forestscene3.enc'
    old, config = dat.read_bytes(), enc.read_bytes()
    new, updated = geometry(old, restore), scene(config, restore)
    if old != new:
        write(dat, new)
    try:
        if config != updated:
            write(enc, updated)
    except OSError:
        if old != new:
            write(dat, old)
        raise
    print('Original butterflies restored.' if restore else 'Yosemite butterfly paths extended.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, lzma.LZMAError) as error:
        raise SystemExit(str(error))
