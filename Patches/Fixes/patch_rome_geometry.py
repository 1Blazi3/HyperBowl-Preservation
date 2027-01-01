r"""Pins of Rome geometry, paving and doorway lighting.

  py patch_rome_geometry.py "C:\path\to\Data"
  py patch_rome_geometry.py "C:\path\to\Data" original

Fixes the grass gap, distorted fire pillars, uneven paving and shadow
receivers, including the starting walls, skirting and statue ledge.
Aligns the dip walls and blends daylight into the starting
room. Only level4.dat changes. Stone edging keeps its original mapping.
"""
import base64
import zlib
import hashlib
import math
import os
from pathlib import Path
import struct
import sys
import tempfile


def grass_plane(source, restore):
    data = bytearray(source)

    def edit(at, old, new):
        if len(old) != len(new) or source[at:at+len(old)] not in (old, new):
            sys.exit(f"Unexpected Rome data at {at:#x}. Nothing changed.")
        data[at:at+len(old)] = old if restore else new

    def check_mesh(number, vertices, count):
        tag = f"polyhedron-{number}".encode() + b"\0"
        if source[vertices-12-len(tag):vertices-12] != tag or struct.unpack_from("<I", source, vertices-12)[0] != count:
            sys.exit(f"Unexpected mesh {number}. Nothing changed.")

    # Face 62 is twisted. Its averaged normal and stored distance
    # reject the whole quad even when its near slope is visible.
    # Use the plane through corners 38, 37 and 56 for visibility.
    base = source.index(b"polyhedron-488\0") + 27
    check_mesh(488, base, 100)
    a, b, c = [struct.unpack_from("<3f", source, base+12*i) for i in (38, 37, 56)]
    u = [x-y for x, y in zip(c, a)]
    v = [x-y for x, y in zip(b, a)]
    cross = [u[i-2]*v[i-1] - u[i-1]*v[i-2] for i in range(3)]
    normal = [x/math.hypot(*cross) for x in cross]
    distance = sum(x*y for x, y in zip(normal, a))
    plane = struct.pack("<3hBBf", *(round(x*32767) for x in normal), 4, 0, distance)
    edit(base + 6992, bytes.fromhex("2de60b6ef3c30400f33da641"), plane)
    return data


# Group, stock block range, embedded material sizes beyond the reference,
# selected quad indices and hashes of complete stock and split blocks.
BLOCKS = (
    ('pillars', 1536524, 1715162, {0: 140, 42: 174944}, (34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49), '97b1d86d784c8cad68315bfb2d5f0579c3822383ef5927c18d6256f68075f8ce', 'd177047333e7f34410d4b5c44db9870802af2bdac38b8f0eb9877db5204d8917'),
    ('pillars', 2243649, 2247203, {}, (34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49), '28f6405d2d92377eda8391e5889f6071cc135782370fbfeccba04b9459fac81a', 'ddd5d659e96e42513969ab1b3ce86b4ffe159bd7e3d5405b156c596b1092d41b'),
    ('pillars', 2250915, 2254469, {}, (34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49), '5f37efcece5f7c865dc3da79f226077bf6552d34c1ceadc7bb6d9d99b8ebe48a', 'fe8c0505ddf8d162088d06b8068f4077f950fa69963a79faa7837e6a6834bc3c'),
    ('pillars', 2258184, 2261738, {}, (34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49), 'd4448fa2239ee07af27443c40d12955653428bd42ca3e6362fb70bd038b3f54b', '76caa1e27153c5be2947e13f43d68f8d7e080878887546780b03d7bb09d56523'),
)

def split_block(block, selected, extra):
    count, size = struct.unpack_from("<II", block)
    p, m = 8, 8 + size
    faces, materials = [], []
    for j in range(count):
        n = 16 + 12*block[p+6]
        face = block[p:p+n]
        p += n
        end = m + 5 + extra.get(j, 0)
        material = block[m:end]
        m = end
        materials.append(material)
        if j not in selected:
            faces.append(face)
            continue
        if n != 64 or material[0] != 1:
            sys.exit("Unexpected quad or material.")
        # Retain the original plane, flags, UVs, normals and vertex colours.
        head = face[:6] + b"\x03" + face[7:16]
        faces.extend((head + face[16:52], head + face[16:28] + face[40:64]))
        # First use can include a complete texture. Only repeat the reference.
        materials.append(material[:5])
    if p != size+8 or m != len(block) or len(faces) != count+len(selected):
        sys.exit("Invalid mesh layout.")
    body = b"".join(faces)
    return struct.pack("<II", len(faces), len(body)) + body + b"".join(materials)


def join_block(block, selected, extra):
    count, size = struct.unpack_from("<II", block)
    p, m = 8, 8 + size
    faces, materials = [], []
    for j in range(count-len(selected)):
        n = 16 + 12*block[p+6]
        face = block[p:p+n]
        p += n
        end = m + 5 + extra.get(j, 0)
        materials.append(block[m:end])
        m = end
        if j in selected:
            face = face[:6] + b"\x04" + face[7:] + block[p+40:p+52]
            p += 52
            m += 5
        faces.append(face)
    body = b"".join(faces)
    return struct.pack("<II", len(faces), len(body)) + body + b"".join(materials)


def digest(b):
    return hashlib.sha256(b).hexdigest()


def transform(source, restore):
    if len(source) != 5750000:
        sys.exit("Expected Plus level4.dat. Nothing changed.")
    data = bytearray(source)
    removed = 0
    # Restore stock offsets first before editing the grass plane.
    for group, start, end, extra, selected, stock, fixed in BLOCKS:
        growth = 45*len(selected)
        if digest(data[start:end+growth]) == fixed:
            block = join_block(data[start:end+growth], selected, extra)
            if digest(block) != stock:
                sys.exit("Mesh reconstruction failed.")
            data[start:end+growth] = block
            removed += growth

    # The stock DAT ends in a duplicate fragment of an earlier texture.
    # Restore its exact bytes from the original copy before splitting faces.
    if removed:
        data.extend(data[5750000-618496-removed:5750000-618496])
    # The optional aqueduct consumes part of the duplicate texture tail.
    tails = {
        0: "12208db130646d508262b10ded39b992386d125224bda9bc09ce27196bdeaf5c",
        41442: "88097021115cbda43350fc568b573669abadbcaabb5a9b3e402ac6be431ea167",
    }
    shift = data.find(b"polyhedron-488\0") - 4331260
    if digest(data[-30000:]) != tails.get(shift) or data[-30000:] != data[-648496:-618496]:
        sys.exit("Unexpected end of level4.dat. Nothing changed.")
    data = grass_plane(bytes(data), restore)
    for group, start, end, extra, selected, stock, fixed in reversed(BLOCKS):
        block = data[start:end]
        if digest(block) != stock:
            sys.exit(f"Unexpected {group} mesh at {start}. Nothing changed.")
        if not restore:
            changed = split_block(block, selected, extra)
            if digest(changed) != fixed:
                sys.exit("Unexpected output. Nothing changed.")
            data[start:end] = changed
    if len(data)-len(source) > 30000:
        sys.exit("Insufficient spare space.")
    return bytes(data[:len(source)])


# Additional floor triangles use a fixed diagonal for both the lit surface
# and the shadow receiver. Each new triangle needs its own material reference.
ROOM = set(range(3,46)) - {22,23,24}
# (number of corners, starting corner). Some floor edges contain a
# midpoint. A fan from corner zero can have zero area or fold back on
# itself. These pivots keep all generated triangles facing upwards.
FANS = {25:(5,1),29:(5,0),30:(5,1),32:(6,2),34:(5,0),
        37:(5,1),39:(6,1),41:(5,0),42:(4,1),43:(5,4)}


# Keep the plaster, cornice, skirting and statue ledge on fixed
# diagonals as well. The two six-sided skirting panels have extra
# points along the bottom edge, so fan from the upper corner.
ROOM_WALLS = (set(range(47,61)) | set(range(77,95)) | set(range(97,109))
              | set(range(111,127)) | {128,129,130,132,133,134,136}
              | set(range(138,151)))
FANS.update({120:(6,0),122:(6,0)})
WALL_GROWTH = sum(FANS.get(i,(4,0))[0]-3 for i in ROOM_WALLS)


def room_faces(block, extra, reverse=False, walls=True):
    total, size = struct.unpack_from("<II",block)
    selected = ROOM if not walls or (reverse and total == 202) else ROOM | ROOM_WALLS
    p, m = 8, 8+size
    faces, materials = [], []
    for j in range(151):
        length = 5 + extra.get(j,0)
        mat = block[m:m+length]
        m += length
        materials.append(mat)
        if j not in selected:
            end = p+16+12*block[p+6]
            faces.append(block[p:end])
            p = end
            continue
        count, pivot = FANS.get(j,(4,0))
        header = block[p:p+16]
        if reverse:
            corners = [block[p+16:p+28],block[p+28:p+40]]
            for _ in range(count-2):
                corners.append(block[p+40:p+52])
                p += 52
            m += 5*(count-3)
            corners = corners[-pivot:]+corners[:-pivot]
            faces.append(header[:6]+bytes([count])+header[7:]+b"".join(corners))
        else:
            p += 16
            corners = [block[p+i*12:p+i*12+12] for i in range(count)]
            p += 12*count
            corners = corners[pivot:]+corners[:pivot]
            for b,c in zip(corners[1:],corners[2:]):
                faces.append(header[:6]+b"\x03"+header[7:]+corners[0]+b+c)
            materials.extend([mat[:5]]*(count-3))
    if p!=8+size or m!=len(block):
        sys.exit("Unexpected room layout.")
    body = b"".join(faces)
    return struct.pack("<II",len(faces),len(body))+body+b"".join(materials)

ROAD = {
    74, 76, 77, 78, 79, 80, 81, 82, 85, 86, 87, 88, 89, 90, 92, 93, 97, 101, 104, 105,
    106, 109, 112, 115, 119, 120, 123, 128, 129, 131, 133, 134, 137, 138, 139, 140, 141,
    142, 143, 144, 145, 146, 147, 150, 151, 153, 154, 157, 158, 159, 161, 163, 164, 168,
    169, 170, 171, 173, 174, 181, 182, 185, 187, 188, 189, 190, 192, 194, 201, 202, 204,
    207, 208, 209, 210, 211, 212, 237, 238, 241, 242, 243, 244, 252, 253, 274, 277, 278,
    280, 281, 285, 286, 288, 289, 293, 294, 299, 300, 301, 302, 303, 349, 350, 356, 374,
    375, 376, 394, 397, 408, 411, 414, 423, 425, 428, 429, 430, 433, 437, 439, 442, 446,
    460, 468, 475, 476, 486, 487, 497, 498, 503, 511, 512, 513, 523, 524, 538, 539, 542,
    549, 550, 561, 562, 563, 568, 569, 570, 573, 574, 575, 580, 581, 582, 585, 587, 591,
    594, 595, 596
}
# Coordinates are keyed by position, so adjacent triangles share the same
# paving grid even where the bricks formerly turned through 90 degrees.
# The opening meets three complete tile widths on the outdoor lane.
DOOR = {28:(0,1),29:(3,1),10:(-.19,2.67),11:(3.19,2.67),
        51:(-.62,6.52),52:(3.62,6.52)}
DOOR_OLD = {44:(91,92,46,45),45:(45,46,47,48)}
# Rows follow the curve. The narrow corners get a fraction of a tile.
DIP = {48:(0,-1),317:(1,-1),12:(-.85,-1),2:(-.29,0),49:(.56,0),
       315:(1,0),314:(2,0),86:(3,0),21:(-.85,1),50:(0,1),313:(1,1),
       312:(2,1),87:(2.35,1),310:(2,2),311:(1,2),88:(3,2),124:(3.85,2)}
DIP_OLD = {9:(358,357,355),10:(356,355,358),98:(14,15,16),99:(14,15,13),
           128:(118,119,182,117),129:(118,119,182,117),15:(356,355,358),
           60:(357,358,356),100:(13,16,14),165:(182,117,118),
           166:(15,13,14),167:(182,117,118),64:(357,358,356)}
# Index, UV count, face/material block length, material payloads, checksum
SURFACES = (
    (34,238,934493,{0:349711,2:87570,44:87566,46:349717,77:5649,138:43877},
     "a04462d1c24c29e188d5349950254849d80daa6ec77dd024d903bb2c3d34a41b",
     ROOM,DOOR,DOOR_OLD),
    (389,372,38679,{0:142},'325802d299749632e7deb9eaee52566774157704f32b69ce916886e606b98b53',ROAD,DIP,DIP_OLD),
)


def remap(block, first, coords, old, reverse):
    block = bytearray(block)
    slots = {key:first+i for i,key in enumerate(coords)}
    pos = 8
    for face in range(struct.unpack_from("<I",block)[0]):
        count = block[pos+6]
        if face in old:
            if len(old[face]) != count:
                sys.exit("Unexpected paving face.")
            for j, original in enumerate(old[face]):
                at = pos+16+12*j
                vertex, index = struct.unpack_from("<HH",block,at)
                new = slots[vertex]
                if index != (new if reverse else original):
                    sys.exit("Unexpected paving reference.")
                struct.pack_into("<H",block,at+2,original if reverse else new)
        pos += 16+12*count
    return bytes(block)


def surfaces(source, reverse):
    data = bytearray(source)
    for number, first, size, extra, checksum, selected, coords, old in SURFACES:
        tag = f"polyhedron-{number}".encode()+b"\0"
        if data.count(tag)!=1:
            sys.exit("Unexpected Rome mesh.")
        header = data.index(tag)+len(tag)
        nv, nu, nn = struct.unpack_from("<III",data,header)
        end_uv = header+12+12*nv+first*8
        uv = b"".join(struct.pack("<ff",*pair) for pair in coords.values())
        if reverse and nu == first:
            continue
        if nu != first + (len(coords) if reverse else 0):
            sys.exit("Unknown UV layout.")
        if reverse and data[end_uv:end_uv+len(uv)] != uv:
            sys.exit("Unexpected UV data.")
        at = end_uv+12*nn+(len(uv) if reverse else 0)
        if reverse:
            count = struct.unpack_from("<I",data,at)[0]
            length = size+45*(count-(151 if number==34 else 605))
            block = bytes(data[at:at+length])
            room = number==34 and selected
            joined = room_faces(block,extra,True) if room else join_block(block,selected,extra)
            plain = remap(joined,first,coords,old,True)
            rebuilt = room_faces(joined,extra, walls=count!=202) if room else split_block(joined,selected,extra)
            if digest(plain)!=checksum or rebuilt!=block:
                sys.exit("Cannot verify surface restoration.")
            data[at:at+length] = plain
            del data[end_uv:end_uv+len(uv)]
            struct.pack_into("<I",data,header+4,first)
        else:
            block = bytes(data[at:at+size])
            if digest(block)!=checksum:
                sys.exit(f"Unexpected mesh {number}. Nothing changed.")
            mapped = remap(block,first,coords,old,False)
            data[at:at+size] = room_faces(mapped,extra) if number==34 else split_block(mapped,selected,extra)
            data[end_uv:end_uv] = uv
            struct.pack_into("<I",data,header+4,first+len(coords))
    missing = len(source)-len(data)
    if missing > 0:
        data.extend(data[len(source)-618496-missing:len(source)-618496])
    elif missing < 0 and data[len(source):] != data[len(source)-618496:len(data)-618496]:
        sys.exit("Not enough duplicate padding.")
    return bytes(data[:len(source)])


# Face numbers here refer to the unsplit lane. Each side of a hole
# gets a common tile grid. At full depth the brick repeats four times.
WALLS = [
    ((8,73), {86:(0,0),123:(1,0),469:(1.03,1.4),382:(-.22,4)}),
    ((74,), {86:(1,0),87:(0,0),382:(.78,4),383:(.32,4)}),
    ((31,72), {87:(1,0),124:(0,0),383:(1.32,4),434:(.38,4)}),
    ((76,), {101:(0,0),136:(1.65,0),467:(0,3.65),454:(.49,3.65)}),
    ((77,83), {100:(0,0),101:(1,0),381:(.34,3.65),467:(1,3.65),452:(0,3.65)}),
    ((78,), {135:(-.58,0),100:(1,0),468:(.4,3.65),452:(1,3.65)}),
]


def faces_at(data, number):
    tag = f"polyhedron-{number}".encode()+b"\0"
    if data.count(tag)!=1:
        sys.exit("Missing or ambiguous geometry.")
    head = data.index(tag)+len(tag)
    nv, actual, nn = struct.unpack_from("<III",data,head)
    uv = head + 12 + 12*nv
    p = uv + 8*actual + 12*nn
    count, size = struct.unpack_from("<II",data,p)
    p += 8
    faces = []
    for _ in range(count):
        faces.append(p)
        p += 16+12*data[p+6]
    return head,uv,actual,faces,p


def corners(data,p):
    for j in range(data[p+6]):
        at = p+16+12*j
        yield at,struct.unpack_from("<H",data,at)[0]



def dip_walls(source, undo=False):
    data = bytearray(source)
    head,uv,actual,faces,end = faces_at(data,389)
    first = 389
    refs, slots = [], {}
    for indices,wall in WALLS:
        for j in indices:
            base = j+sum(i<j for i in ROAD)
            for p in faces[base:base+1+(j in ROAD)]:
                for at,key in corners(data,p):
                    refs.append((at+2,slots.setdefault(wall[key],first+len(slots))))
    original = (357, 358, 356, 13, 16, 15, 117, 118, 119, 117, 119, 182, 355, 356, 357, 117, 118, 119, 117, 118, 119, 117, 119, 182, 117, 118, 119, 117, 119, 182, 119, 117, 117, 117, 118, 119, 117, 119, 182)
    if len(refs)!=len(original) or actual!=first+(len(slots) if undo else 0):
        sys.exit("Unexpected dip wall layout.")
    payload = b"".join(struct.pack("<ff",*xy) for xy in slots)
    pos = uv+8*first
    if undo and (actual!=first+len(slots) or data[pos:pos+len(payload)]!=payload):
        sys.exit("Unrecognised texture coordinates. Nothing changed.")
    def field(at,before,after):
        if data[at:at+len(before)] != (after if undo else before):
            sys.exit(f"Unexpected surface at {at:#x}. Nothing changed.")
        data[at:at+len(before)] = before if undo else after
    for i,(at,index) in enumerate(refs):
        field(at,struct.pack("<H",original[i]),struct.pack("<H",index))
    if undo:
        del data[pos:pos+len(payload)]
    else:
        data[pos:pos] = payload
    struct.pack_into("<I",data,head+4,first if undo else first+len(slots))
    if undo:
        data.extend(data[len(data)-618496:len(source)-618496])
    elif data[len(source):]!=data[len(source)-618496:len(data)-618496]:
        sys.exit("Unexpected padding. Nothing changed.")
    return bytes(data[:len(source)])


# Original four triangles from the aligned doorway, including their colours.
BEAM = bytes.fromhex(
    "0000ff7f00000301d621cc40b06a57053300f20007000000333333ff3400f30007000000333333ff0b00f10007000000ffffffff"
    "0000ff7f00000301d621cc40b06a57053300f20007000000333333ff0b00f10007000000ffffffff0a00f00007002c11333333ff"
    "0000ff7f00000301d621cc40b06a57050a00f00007000000333333ff0b00f10007000000ffffffff1d00ef0024000000333333ff"
    "0000ff7f00000301d621cc40b06a57050a00f00007000000333333ff1d00ef0024000000333333ff1c00ee0025008f07ffffffff")



def lane_edge(data):
    # The threshold shares the lane material. Match the paving faces'
    # colours and normals at all four vertices, ignoring adjacent walls.
    head,uv,nu,faces,_ = faces_at(data,389)
    keys = (370,369,378,377)
    edge = {}
    for j in (122,123,286,287,288,289):
        for at,key in corners(data,faces[j]):
            if key in keys:
                index = struct.unpack_from("<H",data,at+4)[0]
                if index >= struct.unpack_from("<I",data,head+8)[0]:
                    sys.exit("Unexpected normal.")
                normal = struct.unpack_from("<3f",data,uv+8*nu+12*index)
                pair = (tuple(data[at+8:at+11][::-1]),normal)
                if edge.setdefault(key,pair)!=pair:
                    sys.exit("Inconsistent lane edge.")
    if set(edge)!=set(keys):
        sys.exit("Missing lane edge.")
    return tuple(zip(*(edge[k] for k in keys)))


def soft_beam(data, vertex, uv, normals):
    lane, lane_normals = lane_edge(data)
    # Hall colours compensate for the red lighting measured on the floor.
    match = {51:(45,21,22),52:(45,21,22),10:(31,20,20),11:(158,106,108),
             28:(132,76,72),29:(51,23,22)}
    # Use matching cuts along both axes, keeping the original diagonals.
    # The two extra thirds align the threshold with the three lane tiles.
    cuts = (0, .065, .14, .225, 1/3, 2/3, .775, .86, .935, 1)
    rows = ((51,52),(10,11),(28,29))
    original = {}
    for start in range(0,len(BEAM),52):
        for pos in range(start+16,start+52,12):
            a,b,c = struct.unpack_from("<3H",BEAM,pos)
            original[a] = (b,c,BEAM[pos+8])
    points, mapping, directions, body = (bytearray() for _ in range(4))
    cache = {}

    def smooth(t):
        t = min(1,max(0,t))
        return t*t*(3-2*t)

    def blend(a,b,t):
        return tuple(x+(y-x)*t for x,y in zip(a,b))

    def shade(u,v,value):
        # Fade into the reddish room floor at the near end and sides.
        # The left side receives more red light from the hall.
        near = smooth(v/.26)
        lateral = smooth(min(u,1-u)/.225)
        # Interpolate the two actual edges bordering each half of the
        # beam. The outer row belongs to the hall, the core to daylight.
        def rail(a,b,c):
            if v<=1:
                return blend(match[a],match[b],v)
            return blend(match[b],match[c],v-1)
        floor = blend(rail(51,10,28),rail(52,11,29),u)
        colour = blend(floor,(value,)*3,lateral*near)
        k = min(2,int(3*u))
        outside = blend(lane[k],lane[k+1],3*u-k)
        width = .35+.34*lateral
        colour = blend(colour,outside,smooth(1-(2-v)/width))
        weight = lateral*smooth(1-(2-v)/.225)
        r,g,b = colour
        colour = blend(colour,(r*.98,min(255,g*1.09),min(255,b*1.09)),weight)
        colour = blend(outside,colour,smooth((2-v)/.225))
        return bytes(round(x) for x in reversed(colour))+b"\xff"

    def node(row,i,j):
        key = (i,row*(len(cuts)-1)+j)
        if key in cache:
            return cache[key]
        u,t = cuts[i],cuts[j]
        a,b = rows[row]
        c,d = rows[row+1]
        weights = [(a,1-u),(b,u-t),(d,t)] if i>=j else [(a,1-t),(d,u),(c,t-u)]
        def interp(at,fmt,slot):
            values = []
            for n,w in weights:
                idx = n if slot is None else original[n][slot]
                values.append(struct.unpack_from(fmt,data,at+idx*struct.calcsize(fmt)))
            return tuple(sum(w*x for (_,w),x in zip(weights,axis)) for axis in zip(*values))
        corner = next((n for n,w in weights if w==1),None)
        if corner is not None:
            xyz = corner
            tex,norm,_ = original[corner]
        else:
            xyz,tex,norm = 160+len(points)//12,244+len(mapping)//8,84+len(directions)//12
            points.extend(struct.pack("<3f",*interp(vertex,"<3f",None)))
            mapping.extend(struct.pack("<2f",*interp(uv,"<2f",0)))
            directions.extend(struct.pack("<3f",*interp(normals,"<3f",1)))
        # Two flat nodes duplicate normal 7. Reuse their slots for
        # the threshold endpoints, leaving pillar normals 36/37 alone.
        if norm in (84,85):
            if directions[12*(norm-84):12*(norm-83)] != struct.pack("<3f",0,1,0):
                sys.exit("Unexpected floor normal.")
            norm = 7
        if row==1 and t>.775:
            if corner is not None:
                norm = 84 if corner==28 else 85
            k = min(2,int(3*u))
            lane = lane_normals
            edge = blend(lane[k],lane[k+1],3*u-k)
            direction = blend(edge,interp(normals,"<3f",1),smooth((1-t)/.225))
            struct.pack_into("<3f",directions,12*(norm-84),*direction)
        colour = shade(u,row+t,sum(w*original[n][2] for n,w in weights))
        cache[key] = struct.pack("<4H",xyz,tex,norm,0)+colour
        return cache[key]

    for row in range(2):
        for j in range(len(cuts)-1):
            for i in range(len(cuts)-1):
                a,b = node(row,i,j),node(row,i+1,j)
                c,d = node(row,i,j+1),node(row,i+1,j+1)
                for upper,tri in ((i>=j,a+b+d),(i>j,a+d+c)):
                    pos = (2*row+int(not upper))*52
                    body.extend(BEAM[pos:pos+16]+tri)
    return points,mapping,directions,body


def doorway(source,undo=False):
    data = bytearray(source)
    head,uv,nu,faces,end = faces_at(data,34)
    nv,_,nn = struct.unpack_from("<III",data,head)
    new_count, extra_faces = 184, 320
    growth = 0 if undo and len(faces)==522 else WALL_GROWTH
    face_count = 202 + growth
    body_size = 11680 + 40*growth
    counts = (160+new_count,244+new_count,84+new_count)
    if (nv,nu,nn,len(faces))!=(counts+(face_count+extra_faces,) if undo else (160,244,84,face_count)):
        sys.exit("Unexpected doorway geometry.")
    normals = uv+nu*8
    xyz,tex,dirs,body = soft_beam(data,head+12,uv,normals)
    if len(xyz)!=12*new_count or len(body)!=52*(4+extra_faces):
        sys.exit("Unexpected light grid.")
    def swap(at,old,new):
        a,b = (new,old) if undo else (old,new)
        if data[at:at+len(a)]!=a:
            sys.exit("Unexpected doorway data. Nothing changed.")
        data[at:at+len(a)] = b
    # Material 0x45d is embedded on the first lit triangle. Add only
    # references after its payload, keeping the floor's material unchanged.
    swap(end+525317,bytes.fromhex("015d040000")*3,bytes.fromhex("015d040000")*(3+extra_faces))
    swap(faces[93],BEAM,body)
    swap(faces[0]-8,struct.pack("<II",face_count,body_size),struct.pack("<II",face_count+extra_faces,body_size+52*extra_faces))
    swap(normals+84*12,b"",dirs)
    swap(uv+244*8,b"",tex)
    swap(head+12+160*12,b"",xyz)
    swap(head,struct.pack("<III",160,244,84),struct.pack("<III",*counts))
    if undo:
        data.extend(data[len(data)-618496:len(source)-618496])
    elif data[len(source):]!=data[len(source)-618496:len(data)-618496]:
        sys.exit("Not enough duplicate padding.")
    return bytes(data[:len(source)])


# Original UV values for the hall floor and the narrow threshold strip.
# The beam uses separate slots, so the surrounding brickwork can be
# aligned without changing any of the light grid's triangles.
HALL_UVS = (
    b"c${65PbkA-7{|BLmOrhnQOXXZ?4)e9!<xzS%hZH8DBEoZho9Psi1`WmbCAOt2Q3$+C<ki7WqaS{V9LosD=fu9+"
    b"8uGw_ic~j^yz*6Ki~IBWtYf1XOb<>>@VGUUFM$W6&ns+${yZxsJD@^kdZJKQjKW=y4wx~>?fUhfjIl|mc$!`e<"
    b"5KmFxd~5hn=)<t59I^NO(V92=z?mIxU&8P{d->Fh?@sP>kMLHRP3Uz6jhjtjdnMM#7<?9*DQ!A5eX{KhLv!-Yx"
    b"BUUF{e31nKm1jf$o*+L1o;-cM06{whGa8j`Rh4{;TLOpg0<guM8uOMp*Z{XOUhp1m(CdugO7K>OsafIW2WQE~e"
    b"ht$+Ni(|52}=`eWNCskfm7uE?xKI}}yabKPT9GR{tVqW;chprXnFJ@M$bWlS)56`DhJc{NfC%uI`2;3fss6Kk_"
    b"fJ8j{qYnC_KI_5%z`Fd`?f+i9H|xN9v7W3y{|EnTEIy;icgT0gcgS~{s@^Z}!F%x?@m<YE(jwGeuWc+@Xnn}0{"
    b"QwRTJNN"
)


def align_floor(source, undo=False):
    data = bytearray(source)
    head,uv,nu,faces,end = faces_at(data,34)
    slots = {}
    for p in faces[2:93]:
        for at,key in corners(data,p):
            idx = struct.unpack_from("<H",data,at+2)[0]
            slots.setdefault(idx,set()).add(key)
    for p in faces[:2]+faces[93:]:
        if any(struct.unpack_from("<H",data,at+2)[0] in slots for at,_ in corners(data,p)):
            sys.exit("Shared hall UV outside the floor. Nothing changed.")
    original = zlib.decompress(base64.b85decode(HALL_UVS))
    if len(original)!=len(slots)*8:
        sys.exit("Unexpected hall floor layout.")
    indices = sorted(slots)
    current = b"".join(data[uv+i*8:uv+i*8+8] for i in indices)
    # Rotate the hall pattern by half a turn and preserve the original
    # repeat spacing away from the door. Snap duplicate seam coordinates
    # to the exact UVs used by the light, including the two lip corners.
    anchors = dict(DOOR)
    anchors.update({153:(3,.982),158:(0,.982)})
    mapped = bytearray()
    for idx,(u,v) in zip(indices,struct.iter_unpack("<ff",original)):
        matches = {anchors[key] for key in slots[idx] if key in anchors}
        if len(matches)>1:
            sys.exit("Conflicting hall edge coordinates.")
        xy = next(iter(matches)) if matches else (1.981-u,10.33-v)
        mapped.extend(struct.pack("<ff",*xy))
    if current != (mapped if undo else original):
        sys.exit("Unexpected hall UVs. Nothing changed.")
    for j,i in enumerate(indices):
        data[uv+i*8:uv+i*8+8] = (original if undo else mapped)[8*j:8*j+8]
    return bytes(data)


def update(source, mode="apply"):
    if len(source)!=5750000:
        sys.exit("Expected the Plus level4.dat.")
    if faces_at(source,34)[2]==428:
        source = align_floor(source,True)
        source = doorway(source,True)
        source = dip_walls(source,True)
        source = surfaces(source,True)
    base = transform(source,mode=="original")
    if mode=="original":
        return base
    return align_floor(doorway(dip_walls(surfaces(base,False))))


if __name__ == "__main__":
    mode = sys.argv[2].lower() if len(sys.argv)==3 else "apply"
    if len(sys.argv) not in (2,3) or mode not in {"apply","original"}:
        sys.exit(__doc__)
    path = Path(sys.argv[1])/"level4.dat"
    source = path.read_bytes()
    result = update(source,mode)
    if update(result,mode)!=result or update(result,"original")!=update(source,"original"):
        sys.exit("Surface verification failed. Nothing changed.")
    if source!=result:
        with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as tmp:
            name = Path(tmp.name)
            tmp.write(result)
        try:
            os.replace(name,path)
        finally:
            name.unlink(missing_ok=True)
    print("Rome geometry:",mode)
