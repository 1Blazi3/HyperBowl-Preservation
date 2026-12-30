r"""Extend the two ends of San Francisco's red bridge in converted Plus level5.dat & the traffic to keep it the same.

  py patch_sf_bridge.py "C:\path\to\Data"           (extend deck, hangers and traffic)
  py patch_sf_bridge.py "C:\path\to\Data" original  (restore stock bridge)

For the three-part bridge build. Updates level5.dat and v5-sanfranciscoscene5.enc.
Original restores all three bridge changes.
"""
import hashlib
import os
from pathlib import Path
import sys
import tempfile

# The deck's two end caps follow the final slopes until their tops reach
# local Y = -8. The left and right translations differ because their grades
# differ. Duplicate UV entries are reused for repeating the underside and
# fascia textures. The last edit updates the bounding box and radius.
START, END = 2016165, 2117936
ORIGINAL = '0c80703de0871753eacde6b69cefb81c85bc038bc67fd632f273897598a8619d'
EXTENDED = 'afdafba14083456a5ccc1bbd4e8048c0f7a479c2e8e2c4ee18bef179bfb6f47a'

# Absolute file offset, original bytes, extended bytes. No change in DAT size.
EDITS = (
    (2016177, '886593c25281de41f5e634c1a1af91c20581de410d6d70c152e491c22341de41eccd70c1339a93c26f41de41d84735c1020b9ac27a83de41996c4940b23f9ac29743de4129e94740eac09bc2c983de41a3c2db4099f59bc2e743de41dd00db404efe9ec27ec20542dad5cf40fd329fc28ea205422814cf40', '32bc55c3948759c157002ec23fe154c32e8859c1dde13cc297fb54c3f2075ac115fa3cc288d655c35a075ac190182ec2ef0e59c3448359c1a15fe8c1472959c30a035ac10f90e8c1e3e959c3a68259c18b9ccac13b045ac36a025ac1fdcccac195885bc38000ffc0be97cdc1eda25bc3000000c12ac8cdc1'),
    (2016537, 'd5a59342884802422e4e1742ecef9142b8480242b62f26', '24d59943e82b5cc1de2db742a9679943282b5cc1a29ebe'),
    (2016573, '0a4b9a4240470242d2faba41ef009c4212470242cc379d41', '717e9b4308315cc17c459a42eaeb9b43c0315cc1bad49242'),
    (2016945, 'e2d0954252531942154d18421a769c420c521942acf8bc41fe2b9e42de511942a4359f41fa1a9442825319429f2e2742af2195c230a1054238c476c196d796c28ea20542273e3bc11a7d9dc28ea20542950f3040', 'e75f9a43c00000c152adb74235099c43d80500c1f2c49a42ae769c43900600c1305493426df29943000000c1171ebf42469a56c3780500c1a8773ec2397557c3000000c124962fc2fbc75ac3000000c1428bebc1'),
    (2023581, '00fe7f3f', 'b3bbf941'),
    (2023833, 'bed13d3f9540953c', '0001404085bbf941'),
    (2023993, 'cd074d3f9d601d3fcf0c4f3f9d601d', '1abff1c1a000a0b8aef3eec100fe7f'),
    (2024025, 'd43f543f9c6e1c3fd23a523f9c6e1c3f', '308ba24200fe7f3fc28aa242a000a0b8'),
    (2024329, 'd300533fc51f453f', '9f8a9cc2000000c0'),
    (2024369, 'd455543fd5ef54', '948a9cc200fe7f'),
    (2033037, 'd1f83e', '7dfa42'),
    (2033101, 'ccf93e', 'c5fd42'),
    (2033165, '88f73e', 'd4f442'),
    (2033229, 'cf1d', '070e'),
    (2034735, '00', '6d'),
    (2034747, '03', '8d'),
    (2034799, '05', 'a1'),
    (2034811, '00', 'a2'),
    (2035981, 'c1939142', '00949e43'),
    (2036115, '03', 'a5'),
    (2036127, '04', 'a6'),
    (2036157, '5a297e42', '82125543'),
    (2036291, '02', 'cb'),
    (2036303, '00', 'd0'),
    (2038691, '6d', '00'),
    (2040967, '8d', '8a'),
    (2041863, 'a1', '9b'),
    (2041875, 'a2', '9d'),
    (2041927, 'a5', '9e'),
    (2041939, 'a6', '9c'),
    (2043975, 'cb', 'b5'),
    (2044051, 'd0', 'b6'),
    (2117908, 'fd329fc240b4f3bf38c476c1fe2b9e42bd9f07439f2e2742a72d14', 'eda25bc3c0315cc1a8773ec2ae769c43bd9f0743171ebf429a3da1'),
)



import struct
import math

CABLE = 2118297
TRAFFIC, NEXT, TAIL = 7241591, 7337460, 7575327
# Offsets directly after each node name. The two moving nodes have a
# separate child each. The order matters for shared resource indices.
NODES = (7241645, 7242811, 7288991, 7290157, 7336346)
COPIES = 4
STEPS = 14 * COPIES
WORD = struct.Struct('<I').pack
KEY = struct.Struct('<12fI')
INVERT = bytes(range(255, -1, -1))


def require(test, message):
    if not test:
        sys.exit(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def hangers(data):
    # Pairs of vertices on the two edges of each suspension ribbon.
    # The ribbons flare out sideways, especially near the right anchor.
    sections = (
        (((161,162),(159,160),(157,158),(155,156),(152,154)),
         ((289,290),(291,292),(293,294),(295,296),(297,298),(299,301))),
        (((10,11),(8,9),(6,7),(4,5),(0,3)),
         ((138,139),(140,141),(142,143),(144,145),(146,147),(149,151)))
    )
    def centre(pair):
        ends = [struct.unpack_from('<3f',data,CABLE+12+12*i) for i in pair]
        x,y,z = ((a+b)/2 for a,b in zip(*ends))
        return abs(.97458*x+.22404*z), y, .97458*z-.22404*x

    vertices, faces = bytearray(), bytearray()
    face_start = CABLE + 12 + 841*12 + 925*8 + 482*12
    for row in range(2):
        for side, edges in enumerate(sections[row]):
            curve = list(map(centre,edges))
            sign = 2*side - 1
            source = ((2160953, 2167929), (2168057, 2175609))[row][side]
            pair = data[source:source+128]
            corners = list(struct.iter_unpack('<H10x', pair[16:64]))
            for j in range(1, 12):
                base = (62.33 + j*(2.42 + .10*j), 66.27 + j*2.62)[side]
                road = (33.41 + (76.13-base)*.2875, 38.33 + (81.53-base)*.19316)[side]
                lean = (.32, .275)[side]
                for (x0,y0,z0),(x1,y1,z1) in zip(curve, curve[1:]):
                    slope = (y1-y0)/(x1-x0)
                    top = (y0 + slope*(base-x0-lean*road))/(1-slope*lean)
                    end = base + lean*(top-road)
                    if x0 <= end <= x1:
                        z = z0 + (z1-z0)*(end-x0)/(x1-x0)
                        # The playable lane is on the +Z side. Recess
                        # the hanger behind the wide ribbon as on the stock span.
                        z -= .18
                        break
                else:
                    raise ValueError('Hanger misses main cable')
                # Follow the original winding, vertex colours and UVs.
                first = 841 + len(vertices)//12
                for i,(x,y) in enumerate([(base,road-1.6),(end,top),(end,top),(base,road-1.6)]):
                    u = sign*x + (-.135 if i<2 else .135)
                    # Keep both ends in the same plane over the deck shoulder.
                    vertices.extend(struct.pack('<3f', .97458*u-.22404*z, y, .22404*u+.97458*z))
                for offset in (0,64):
                    face = bytearray(pair[offset:offset+64])
                    normal = -1 if offset else 1
                    struct.pack_into('<3h',face,0,-7341*normal,0,31934*normal)
                    struct.pack_into('<f',face,8,z*normal)
                    for k in range(16,64,12):
                        old = struct.unpack_from('<H',face,k)
                        struct.pack_into('<H',face,k,first+corners.index(old))
                        struct.pack_into('<H',face,k+4,65535)
                    faces.extend(face)
    # All additions lie inside the existing cable bounds.
    return [(CABLE, WORD(841), WORD(1017)),
            (CABLE+12+841*12, b'', vertices),
            (face_start, WORD(553)+WORD(35500), WORD(641)+WORD(35500+len(faces))),
            (2177093, b'', faces),
            (2180021-28, b'', (b'\x01'+WORD(1229))*88)]


def route(keys, node):
    # Preserve the complete original pass, including its non-uniform speed.
    # Use 14 intervals per eight seconds for every phase of the new loop.
    if node not in (1,3):
        return keys + keys[:52]*(STEPS-14)
    start, finish = KEY.unpack_from(keys), KEY.unpack_from(keys,14*52)
    def approach(key, dx, grade, height=None):
        x,y,z = key[9:12]
        y = y+dx*grade if height is None else height
        # Match the pitch of the extended deck on both approaches.
        pitch = math.atan(grade)
        s, c = math.sin(pitch), math.cos(pitch)
        return KEY.pack(.22404,-.97458*s,.97458*c, 0,c,s, -.97458,-.22404*s,.22404*c,
                        x+dx*.97458, y, z+dx*.22404, 1)
    def run(distance, speed, count, i):
        # Ease from the original endpoint speed to the approach speed.
        t = i/count
        return speed*i + (distance-speed*count)*t*t
    exit_speed, entry_speed, distance = (16.46,4.64,151) if node == 1 else (11.17,9.85,158)
    outgoing = [approach(finish, run(244, exit_speed, 19,i), -.19316)
                for i in range(1,20)]
    incoming = [approach(start, -run(distance, entry_speed,18,i), .2875)
                for i in range(18,0,-1)]
    # Cross back well below the scene, with a buried key at each end.
    buried = [approach(finish,244,-.19316,-90)] * (STEPS-14-19-18-2)
    buried += [approach(start,-distance,.2875,-90)]
    return keys + b''.join(outgoing+buried+incoming) + keys[:52]


def controller(data, node, phase):
    b = NODES[node]
    keys = route(data[b+279:b+1059], node)
    shift = phase*14*52
    ring = keys[:-52]
    frames = ring[shift:] + ring[:shift] + ring[shift:shift+52]
    tail = bytearray(data[b+1059:b+1109])
    struct.pack_into('<If',tail,0,STEPS+1,8*COPIES)
    struct.pack_into('<I',tail,29,STEPS)
    return WORD(STEPS+1) + frames + tail


CHILDREN = 7242759
COUNT = TRAFFIC+38
# Each extra pair adds two animated groups and two animated mesh nodes.
# The meshes themselves already exist in the original group.
PAIR_SIZE = NEXT-CHILDREN - (7288975-7243937) - (7336323-7291283) + 4*(STEPS-14)*52


def extra_pair(data, phase):
    pair = bytearray(data[CHILDREN:NEXT])
    for i in (4,3,2,1):
        if i in (1,3):
            start,end = {1:(7243937,7288975),3:(7291283,7336323)}[i]
            # Keep the reference to mesh 1592 or 1597, including its material.
            del pair[start-CHILDREN:end-CHILDREN]
        b = NODES[i]-CHILDREN
        c = bytearray(controller(data,i,phase))
        ident = WORD(1601+(phase-1)*4+i-1)
        c[-4:] = ident
        pair[b+267:b+271] = ident
        number = phase*2 + (2 if i<3 else 1)
        if i in (1,3):
            pair[b-10:b-1] = f'brtruck_{number}'.encode()
        else:
            pair[b-2] = ord('0') + number
        pair[b+275:b+1109] = c
        if i in (1,3):
            # Match the initial transform to the first key even before playback.
            key = KEY.unpack_from(c,4)
            for r in range(3):
                struct.pack_into('<4f',pair,b+3+16*r,*key[3*r:3*r+3],key[9+r])
    require(len(pair)==PAIR_SIZE,'Unexpected truck layout.')
    return pair


def shift_refs(tail, restore=False):
    # Later resources move up by 12 entries in the shared table. Verify
    # the exact reference layout, leaving unrelated scene data untouched.
    import re
    delta = 4*(COPIES-1)
    start = 1601 + (delta if restore else 0)
    indices = []
    for m in re.finditer(rb'(?=.\x06\x00\x00)',tail,re.S):
        pos = m.start()
        value = struct.unpack_from('<I',tail,pos)[0]
        if start<=value<start+91 and (tail[pos-1]==1 or tail[pos-4:pos]==WORD(1)):
            indices.append((pos,value-start))
    layout = b''.join(struct.pack('<IB',*item) for item in indices)
    require(digest(layout)=='c607567f95eed447a230cb3dfc16bd57adc3eacb734ea7f4c70b4d10003f88b1', 'Unexpected SF resource table.')
    result = bytearray(tail)
    for pos,index in indices:
        struct.pack_into('<I',result,pos,1601+index+(0 if restore else delta))
    return result


def traffic_digest(block):
    # The lighting patch changes two RGB triplets per truck. Normalise only
    # those fields in a temporary copy for verification, never on disk.
    check = bytearray(block)
    for name in (b's_truck', b's_truck_2'):
        tag = WORD(len(name)) + name + b'\0'
        require(block.count(tag)==1, 'Unexpected SF truck material.')
        pos = block.index(tag)+len(tag)
        r,g,b,alpha,x,y,z,opacity = struct.unpack_from('<8f',block,pos)
        require(r==g==b and x==y==z and 0<=x<=.401 and abs(r+x-.8)<1e-6
                and alpha==opacity==1, 'Unrecognised SF truck lighting.')
        struct.pack_into('<8f',check,pos,.8,.8,.8,1,0,0,0,1)
    return digest(check)


def validate(data):
    require(digest(data[CABLE:2180021]) == '05e972086ea43c221af6bdac43c135a854c35e99daa3a086bfc5fee7c16cd2b9',
            'Unexpected suspension mesh.')
    require(traffic_digest(data[TRAFFIC:NEXT]) == '58589cf9e105f636ec865b360e0ea8a5ce9f03d6507e37fbeab650fa795abafc',
            'Unexpected bridge traffic data.')


def extend(stock):
    validate(stock)
    extra = b''.join(extra_pair(stock,i) for i in range(1,COPIES))
    changes = hangers(stock)
    for i,pos in enumerate(NODES):
        changes.append((pos+275,stock[pos+275:pos+1109],controller(stock,i,0)))
    data = bytearray(stock[:NEXT]) + extra + shift_refs(stock[NEXT:TAIL])
    data[COUNT:COUNT+4] = WORD(COPIES*2)
    for a, old, new in reversed(changes):
        require(data[a:a+len(old)] == old, 'Unexpected mesh layout.')
        data[a:a+len(old)] = new
    require(len(data)<=len(stock) and not any(stock[TAIL:]), 'Expected empty level padding.')
    return bytes(data).ljust(len(stock),b'\0')


def recover(raw):
    # The original 15 keys remain verbatim at the start of all five tracks.
    # Remove each insertion in file order so offsets revert as we go.
    data = bytearray(raw)
    data[CABLE:CABLE+4] = WORD(841)
    del data[2128401:2128401+2112]
    data[2141585:2141593] = WORD(553)+WORD(35500)
    del data[2177093:2177093+5632]
    del data[2179993:2179993+440]
    for pos in NODES:
        data[pos+275:pos+279] = WORD(15)
        del data[pos+1059:pos+1059+(STEPS-14)*52]
        struct.pack_into('<If',data,pos+1059,15,8)
        struct.pack_into('<I',data,pos+1088,14)
    require(data[COUNT:COUNT+4] == WORD(COPIES*2), 'Unexpected bridge traffic count.')
    data[COUNT:COUNT+4] = WORD(2)
    del data[NEXT:NEXT+PAIR_SIZE*(COPIES-1)]
    data[NEXT:TAIL] = shift_refs(data[NEXT:TAIL],True)
    stock = bytes(data[:TAIL]).ljust(len(raw),b'\0')
    require(extend(stock)==raw, 'Modified bridge extensions detected.')
    return stock


def scene(raw, restore):
    import re
    text = raw.translate(INVERT)
    match = re.search(rb'(?m)^load[ \t]+traffic[ \t]+-1[ \t]+5[ \t]+1[ \t]+none[ \t]+-1[ \t]+(-8|-32)(?=\r?$)',text)
    require(match, 'Unexpected SF traffic load.')
    return (text[:match.start(1)]+(b'-8' if restore else b'-32')+text[match.end(1):]).translate(INVERT)


def replace(path, content):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as handle:
        tmp = Path(handle.name)
    try:
        tmp.write_bytes(content)
        os.replace(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)


def main():
    if len(sys.argv) not in (2,3) or (len(sys.argv)==3 and sys.argv[2].lower()!='original'):
        sys.exit(__doc__)
    restore = len(sys.argv)==3
    folder = Path(sys.argv[1])
    level = folder/'level5.dat'
    config = folder/'v5-sanfranciscoscene5.enc'
    raw, enc = level.read_bytes(), config.read_bytes()
    require(len(raw)==8_000_000 and digest(raw[START:END]) in (ORIGINAL,EXTENDED),
            'Expected the converted SF three-part bridge.')
    stock = recover(raw) if raw[CABLE:CABLE+4]==WORD(1017) else raw
    validate(stock)
    data = bytearray(stock)
    for offset, before, after in EDITS:
        value = bytes.fromhex(before if restore else after)
        data[offset:offset+len(value)] = value
    require(digest(data[START:END])==(ORIGINAL if restore else EXTENDED), 'Deck verification failed.')
    result = bytes(data) if restore else extend(bytes(data))
    settings = scene(enc,restore)
    if (result,settings)==(raw,enc):
        print('Bridge already in requested state.')
        return
    require(level.read_bytes()==raw and config.read_bytes()==enc,'Files changed during patching.')
    if result!=raw:
        replace(level,result)
    try:
        if settings!=enc:
            replace(config,settings)
    except BaseException:
        if result!=raw:
            replace(level,raw)
        raise
    print('Original bridge and traffic restored.' if restore else
          'Bridge extended with 44 hangers and four staggered traffic pairs.')


if __name__ == '__main__':
    main()

