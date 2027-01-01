r"""Fix lobby piston textures, divider visibility and ceiling geometry.

  py patch_lobby_geometry.py "C:\path\to\Data"
  py patch_lobby_geometry.py "C:\path\to\Data" original

Fixes corner shadows and triangulates the curved trim and metal ceiling.
Cable edge clamping is configured separately in HyperBowl.ini.
"""
import argparse
import math
import lzma
from pathlib import Path
import struct
import tempfile


# Four fixed diagonals cost 180 bytes including material references.
# Reuse identical UVs and normals on the two rear fans to keep the
# following scene records at their original addresses.
UV_ALIAS = {140:0, 141:2, 142:140, 143:141, 144:0, 145:2, 146:140, 147:141}
NORMAL_ALIAS = {26:1, 27:9, 28:5, 29:26, 30:21, 31:10, 32:25,
                33:1, 34:9, 35:5, 36:26, 37:21}
FAN_INDICES = bytes.fromhex("8d1c8d1d8d1b8d198d198d198d188d1e8d1c8d1c8d188e198f1a8d198e198f1a8d198e198f1a8d198e1b8f1a8d1b8e1d8f1a8d1d8e1c8f1a8d1c8e198f1a8d198e1c8f1a8d1c8e1c8f1a8d1c8e198f1a8d198e1c8f1a8d1c8e1c8f1a8d1c8e198f1a8d198e1c8f1a8d1c8e1e8f1a8d1e8e188f1a912391249122912091209120911f912591239123911f922093219120922093219120922093219120922293219122922493219124922393219123922093219120922393219123922393219123922093219120922393219123922393219123922093219120922393219123922593219125921f9321")
WALL = bytes.fromhex("01b4020000")
BLACK = bytes.fromhex("01a6020000")


def corners(data, result, original):
    start = data.index(b"floor_top_group\0")
    mesh = data.index(b"flattened\0", start) + 10
    counts = struct.unpack_from("<III", data, mesh)
    fixed = counts == (305, 142, 27)
    if not fixed and counts != (305, 148, 38):
        raise ValueError("Unexpected lobby wall mesh.")
    if fixed != original:
        return
    p = mesh + 12 + 305*12
    uv = [data[q:q+8] for q in range(p, p+8*counts[1], 8)]
    p += counts[1]*8
    normals = [data[q:q+12] for q in range(p, p+12*counts[2], 12)]
    p += counts[2]*12
    if original:
        uv = uv[:140] + [uv[UV_ALIAS[i]] for i in range(140,148)]
        normals = normals[:26] + [normals[NORMAL_ALIAS[i]] for i in range(26,38)]
    else:
        uv = uv[:140] + uv[142:144]
        normals = normals[:26] + [normals[29]]
    count, size = struct.unpack_from("<II", data, p)
    p += 8
    end = p + size
    faces = []
    for i in range(count):
        q = p + 16 + 12*data[p+6]
        faces.append(bytearray(data[p:q]))
        p = q
    if p != end or count != (314 if fixed else 310):
        raise ValueError("Unexpected corner layout.")
    # The wall material is embedded once, followed by references.
    mat = data.index(b"l_ball\0", end) + 73
    if data[mat:mat+5] != WALL:
        raise ValueError("Unexpected wall material.")
    stop = mat + 5*(33 if fixed else 29)
    expected = WALL*31 + BLACK*2 if fixed else WALL*29
    if data[mat:stop] != expected:
        raise ValueError("Unexpected lobby wall references.")
    if data[stop:stop+5] != bytes.fromhex("01b6020000"):
        raise ValueError("Unexpected wall material boundary.")
    if original:
        for i in range(256,260):
            a,b = faces[i:i+2]
            a[6] = 4
            face = a + b[-12:]
            if i in (257,259):
                face = face[:16] + face[-12:] + face[16:-12]
            faces[i:i+2] = [face]
    # The outer ceiling tiles meet at x=-41.37 and +41.36, then
    # straighten to +/-40. Project U by world X across both seams.
    # Two unused entries and two duplicates keep the UV table size fixed.
    for slot, same, uses in ((87,83,((209,3),(218,1))), (88,85,((210,0),))):
        for face, corner in uses:
            struct.pack_into("<H",faces[face],18+12*corner,slot if original else same)
    for face,corner,slot,source,edge in (
            (29,0,0,5,-40), (30,1,1,5,-30),
            (28,1,87,83,50), (45,0,88,85,40)):
        offset = 16+12*corner
        vertex, = struct.unpack_from("<H",faces[face],offset)
        x, = struct.unpack_from("<f",data,mesh+12+12*vertex)
        uv[slot] = uv[source] if original else struct.pack("<ff",(edge-x)/10,1)
        struct.pack_into("<H",faces[face],offset+2,2+corner if original else slot)
    if original:
        uv[140] = uv[144] = uv[5]
    refs = iter(FAN_INDICES)
    for face in faces[276:]:
        for q in range(16,len(face),12):
            u,n = next(refs),next(refs)
            if not original:
                u,n = UV_ALIAS.get(u,u),NORMAL_ALIAS.get(n,n)
            struct.pack_into("<HH",face,q+2,u,n)
    if not original:
        for i in range(259,255,-1):
            face = faces[i]
            # Mirror the diagonal so both corners have the same shading.
            if i in (257,259):
                face = face[:16] + face[28:] + face[16:28]
            face[6] = 3
            faces[i:i+1] = [face[:52],face[:28]+face[40:]]
    # The short returns of the arrow band coincide with the outer
    # dividers. Use the same black material as the lower returns.
    materials = bytearray(data[end:mat])
    first = materials.index(b"l_top_lights\0") + 79
    for index in (132,156):
        pos = first + 5*(index-131)
        arrow = bytes.fromhex("01b0020000")
        if materials[pos:pos+5] != (BLACK if fixed else arrow):
            raise ValueError("Unexpected upper wall material.")
        materials[pos:pos+5] = arrow if original else BLACK
    body = b"".join(faces)
    block = (struct.pack("<III",305,len(uv),len(normals)) +
             data[mesh+12:mesh+12+305*12] + b"".join(uv+normals) +
             struct.pack("<II",len(faces),len(body)) + body + materials +
             (WALL*29 if original else WALL*31 + BLACK*2))
    if len(block) != stop-mesh:
        raise ValueError("Wall mesh size changed.")
    result[mesh:stop] = block


# Original plane distances for reversible backface-culling repairs.
# Each entry holds the face number and its little-endian float bytes.
PLANES = {
    115: "a0a5c73d",
    116: "00acb13a",
    117: "b7583041",
    118: "00000000",
    119: "b6cc6641",
    120: "8067353f",
    121: "f0d9b63d",
    122: "00931c3c",
    123: "b7583041",
    124: "00000000",
    125: "b6cc6641",
    126: "8067353f",
    263: "00a6c73d",
    264: "00a0b13a",
    265: "b8583041",
    266: "00000000",
    267: "b6cc6641",
    268: "8067353f",
    269: "00dab63d",
    270: "00901c3c",
    271: "b8583041",
    272: "00000000",
    273: "b6cc6641",
    274: "8067353f",
    411: "00a6c73d",
    412: "00a0b13a",
    413: "b8583041",
    414: "00000000",
    415: "b6cc6641",
    416: "8067353f",
    417: "00dab63d",
    418: "00901c3c",
    419: "b8583041",
    420: "00000000",
    421: "b6cc6641",
    422: "8067353f",
    559: "00a6c73d",
    560: "0080b13a",
    561: "b8583041",
    562: "00000000",
    563: "b6cc6641",
    564: "8067353f",
    707: "ff6b4a3d",
    708: "ff6b4a3d",
    709: "b758b040",
    710: "b858b040",
    711: "6e07ba40",
    712: "7b1f1541",
    713: "00dab63d",
    714: "00901c3c",
    715: "b8583041",
    716: "00000000",
    717: "b6cc6641",
    718: "8067353f",
    1003: "006c4a3d",
    1004: "006c4a3d",
    1005: "b858b040",
    1006: "b758b040",
    1007: "7607ba40",
    1008: "791f1541",
    1184: "1a2b92bf",
    1185: "5ebe90bf",
    1186: "56be90bf",
    1187: "58be90bf",
    1188: "5ebe90bf",
    1189: "60be90bf",
    1190: "55be90bf",
    1191: "58be90bf",
    1192: "62be90bf",
    1193: "192b92bf",
    1194: "3674bf3f",
    1195: "7c96bd3f",
    1196: "7c96bd3f",
    1197: "7b96bd3f",
    1198: "7b96bd3f",
    1199: "7b96bd3f",
    1200: "7c96bd3f",
    1201: "7b96bd3f",
    1202: "7c96bd3f",
    1203: "3674bf3f",
    1204: "1fc94f3f",
    1205: "ddda783f",
    1207: "73962f40",
    1210: "74962f40",
    1212: "deda783f",
    1213: "1fc94f3f",
    1222: "4fe02d40",
    1223: "52e02d40",
    1224: "53e02d40",
    1225: "4fe02d40",
    1226: "4ee02d40",
    1227: "52e02d40",
    1228: "52e02d40",
    1229: "4ee02d40",
    1238: "c212743f",
    1239: "c212743f",
    1240: "c212743f",
    1241: "c112743f",
    1242: "c012743f",
    1243: "c112743f",
    1244: "c212743f",
    1245: "c112743f",
    1246: "07cb4b3f",
    1247: "09cb4b3f",
    1248: "09cb4b3f",
    1249: "08cb4b3f",
    1250: "07cb4b3f",
    1251: "0acb4b3f",
    1252: "0acb4b3f",
    1253: "08cb4b3f",
    1254: "1fc94f3f",
    1255: "07cb4b3f",
    1256: "08cb4b3f",
    1257: "09cb4b3f",
    1258: "07cb4b3f",
    1259: "07cb4b3f",
    1260: "09cb4b3f",
    1261: "09cb4b3f",
    1262: "07cb4b3f",
    1263: "1ec94f3f",
    1269: "3222263f",
    1270: "e793903f",
    1271: "24ffa23f",
    1272: "3222263f",
    1273: "24ffa23f",
    1274: "e793903f",
    1275: "a009853f",
    1276: "a009853f",
    1280: "b0a1193d",
    1281: "f8da193d",
    1289: "a009853f",
    1290: "a009853f",
    1294: "24ffa23f",
    1295: "24ffa23f",
    1299: "7e79af3f",
    1300: "b9d2a2bf",
    1305: "c36cae3f",
    1306: "fec5a1bf",
    1314: "23ffa23f",
    1315: "7cfdda3f",
    1317: "7cfdda3f",
    1318: "23ffa23f",
    1322: "0906bc3f",
    1324: "b355ef3f",
    1326: "0906bc3f",
    1328: "b355ef3f",
}


def visibility(data, result, vertices, faces, original):
    for index, saved in PLANES.items():
        corner = faces[index]
        normal = struct.unpack_from("<hhh", data, corner-16)
        vertex, = struct.unpack_from("<H", data, corner)
        point = struct.unpack_from("<fff", data, vertices+12*vertex)
        distance = sum(n*x for n,x in zip(normal,point))/32767
        fixed = struct.pack("<f", distance)
        stock = bytes.fromhex(saved)
        if data[corner-8:corner-4] not in (stock, fixed):
            raise ValueError(f"Unexpected plane on face {index}.")
        result[corner-8:corner-4] = stock if original else fixed


# The lobby ceiling has two materials, each embedded at its first face.
# Preserve both texture records and repeat only their five-byte references.
def triangulate(points):
    def area(a,b,c):
        x,y = points[a]
        u,v = points[b]
        s,t = points[c]
        return (u-x)*(t-y)-(v-y)*(s-x)

    ring = [i for i,p in enumerate(points) if p != points[i-1]]
    sign = 1 if sum(area(0,i,i+1) for i in range(1,len(points)-1)) > 0 else -1
    while len(ring)>3:
        ears = []
        for j,b in enumerate(ring):
            a,c = ring[j-1],ring[(j+1)%len(ring)]
            size = sign*area(a,b,c)
            if size <= 1e-9:
                continue
            if any(min(sign*area(a,b,p), sign*area(b,c,p), sign*area(c,a,p)) >= -1e-10
                   for p in ring if p not in (a,b,c)):
                continue
            ears.append((size,j,(a,b,c)))
        if not ears:
            raise ValueError("Invalid ceiling outline.")
        _,j,triangle = max(ears)
        yield triangle
        ring.pop(j)
    if sign*area(*ring) <= 1e-10:
        raise ValueError("Degenerate ceiling triangle.")
    yield tuple(ring)


def ceiling_faces(table, vertices):
    p = 8
    groups = [[],[]]
    for i in range(812):
        head = table[p:p+16]
        n = head[6]
        p += 16
        corners = [table[j:j+12] for j in range(p,p+12*n,12)]
        p += 12*n
        wall = i < 512
        out = groups[0 if wall else 1]
        if n <= 3:
            out.append(head+b''.join(corners))
            continue
        xyz = [vertices[struct.unpack_from("<H",c)[0]] for c in corners]
        if wall:
            # Project onto the trim's horizontal tangent and height.
            nx,_,nz = struct.unpack_from("<hhh",head)
            points = [((x*nz-z*nx)/32767,round(y,3)) for x,y,z in xyz]
        else:
            points = [(x,z) for x,y,z in xyz]
        for tri in triangulate(points):
            h = bytearray(head)
            h[6] = 3
            if wall:
                # The curved lower edge can leave the original plane.
                a,b,c = [xyz[j] for j in tri]
                u,v,w = (x-y for x,y in zip(b,a))
                r,s,t = (x-y for x,y in zip(c,a))
                normal = (w*s-v*t,u*t-w*r,v*r-u*s)
                scale = 32767 / math.hypot(*normal)
                packed = [round(x*scale) for x in normal]
                if sum(x*y for x,y in zip(packed,struct.unpack_from("<hhh",head))) < 0:
                    packed = [-x for x in packed]
                struct.pack_into("<hhh",h,0,*packed)
                struct.pack_into("<f",h,8,sum(x*y for x,y in zip(packed,a))/32767)
            out.append(bytes(h)+b''.join(corners[j] for j in tri))
    if p != len(table):
        raise ValueError("Unexpected ceiling table.")
    return groups


def ceiling(data, result, original):
    at = data.index(b"polyhedron-636\0") + 15
    if struct.unpack_from("<III",data,at) != (1155,2381,1743):
        raise ValueError("Unexpected ceiling mesh.")
    start = at+12+1155*12+2381*8+1743*12
    count,size = struct.unpack_from("<II",data,start)
    end = start+8+size
    # Unused data following the final scene. Store the displaced bytes and
    # original faces here to keep the DAT and executable sizes unchanged.
    limit = len(data)
    tag = b"LobbyCeiling"
    if count != 812:
        pos = data.rfind(tag, start, limit)
        if pos < 0:
            raise ValueError("Unknown ceiling layout.")
        if not original:
            return
        saved = lzma.LZMADecompressor().decompress(data[pos+len(tag)+4:limit])
        length, = struct.unpack_from("<I",saved,4)
        table = saved[:8+length]
        padding = saved[8+length:]
        nwall, = struct.unpack_from("<I",data,pos+len(tag))
        first = end+5654
        metal = first+5*(nwall-1)
        mats = (data[end:first]+data[first:first+5]*511+
                data[metal:metal+349711]+data[metal:metal+5]*299)
        stop = end+len(mats)+5*(count-812)
        block = table+mats+data[stop:pos]+padding
        if len(block)!=limit-start:
            raise ValueError("Invalid ceiling restoration.")
        result[start:limit] = block
        return
    if original:
        return
    table = data[start:end]
    vertices = list(struct.iter_unpack("<fff",data[at+12:at+12+1155*12]))
    walls, panels = ceiling_faces(table,vertices)
    body = b''.join(walls+panels)
    first = end+5654
    metal = first+511*5
    last = metal+349711
    stop = last+299*5
    if data[first:metal]!=data[end:end+5]*511 or data[last:stop]!=data[metal:metal+5]*299:
        raise ValueError("Unexpected ceiling materials.")
    mats = (data[end:first]+data[end:end+5]*(len(walls)-1)+
            data[metal:last]+data[metal:metal+5]*(len(panels)-1))
    block = struct.pack("<II",len(walls)+len(panels),len(body))+body+mats
    grow = len(block)-(stop-start)
    pad = data.index(b"DIBUTTON_SKIING_SPECIAL1\0",stop)
    saved = tag+struct.pack("<I",len(walls))+lzma.compress(table+data[pad:limit])
    if pad+grow+len(saved)>limit:
        raise ValueError("Insufficient ceiling padding.")
    result[start:limit] = block+data[stop:pad]+saved.ljust(limit-pad-grow,b"\0")


def upper_walls(data, restore):
    """Fix the shading diagonal on the three grid panels at each end."""
    mesh = data.index(b"flattened\0", data.index(b"floor_top_group\0")) + 10
    v,u,n = struct.unpack_from("<III",data,mesh)
    start = mesh+12+12*v+8*u+12*n
    count,size = struct.unpack_from("<II",data,start)
    if count != (320 if restore else 314):
        return data
    pos = start+8
    for _ in range(6):
        pos += 16+12*data[pos+6]
    panels = []
    for i in range(6,12):
        if restore:
            h = bytearray(data[pos:pos+16])
            h[6] = 4
            corners = data[pos+16:pos+52]+data[pos+92:pos+104]
            pos += 104
            if i in (6,10):
                corners = corners[-12:]+corners[:-12]
            panels.append(h+corners)
        else:
            h = bytearray(data[pos:pos+16])
            if h[6]!=4:
                raise ValueError("Unexpected grid panel.")
            h[6] = 3
            corners = data[pos+16:pos+64]
            pos += 64
            # Connect each dark corner to its opposite vertex.
            if i in (6,10):
                corners = corners[12:]+corners[:12]
            panels.extend((h+corners[:36],h+corners[:12]+corners[24:]))
    first = pos-(624 if restore else 384)
    end = start+8+size
    mat = data.index(b"l_grid_top\0",end)+77
    ref = data[end:end+5]
    if data[mat:mat+60]!=ref*12:
        raise ValueError("Unexpected grid references.")
    delta = -6 if restore else 6
    block = (struct.pack("<II",count+delta,size+40*delta)+data[start+8:first]+
             b"".join(panels)+data[pos:mat]+ref*(12+delta))
    result = bytearray(data)
    result[start:mat+60] = block
    # The ceiling restoration record is followed by unused zero padding.
    if restore:
        result.extend(bytes(270))
    else:
        if any(result[-270:]):
            raise ValueError("Insufficient lobby padding.")
        del result[-270:]
    return result


def patch(data, original=False):
    if original:
        data = upper_walls(data, True)
    signature = b"flattened\0" + struct.pack("<III", 1575, 1953, 1439)
    if data.count(signature) != 1:
        raise ValueError("Expected one lobby divider mesh.")
    pos = data.index(signature) + len(signature) + 1575*12 + 1953*8 + 1439*12
    count, size = struct.unpack_from("<II", data, pos)
    if count != 1332:
        raise ValueError("Unexpected lobby face count.")
    pos += 8
    end = pos + size
    faces = []
    for _ in range(count):
        faces.append(pos + 16)
        pos += 16 + 12 * data[pos + 6]
    if pos != end:
        raise ValueError("Unexpected lobby face layout.")

    result = bytearray(data)
    for base in range(130, count, 148):
        # Keep the joins with the bevels intact. Map the rear edge to
        # the opposite edge of the front panel, preserving vertical UVs.
        front = faces[base + 2]
        for side, rear, edge in ((base, (0, 1), (3, 2)), (base + 4, (3, 2), (0, 1))):
            start = faces[side]
            if data[start - 10] != 4 or data[front - 10] != 4:
                raise ValueError("Expected four corners per panel.")
            for corner, ref in zip(rear, edge):
                offset = start + 12*corner + 2
                near = start + 12*(3-corner) + 2
                source = front + 12*ref + 2
                old = data[near:near+2]
                new = data[source:source+2]
                if data[offset:offset+2] not in (old, new):
                    raise ValueError(f"Unexpected UV on face {side}.")
                result[offset:offset+2] = old if original else new
    corners(data, result, original)
    visibility(data, result, data.index(signature)+len(signature), faces, original)
    ceiling(data, result, original)
    return result if original else upper_walls(result, False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("mode", nargs="?", choices=["fix", "original"], default="fix")
    args = parser.parse_args()
    path = args.directory / "common.dat"
    data = path.read_bytes()
    result = patch(data, args.mode == "original")
    if result != data:
        with tempfile.TemporaryDirectory(dir=path.parent) as folder:
            temp = Path(folder) / path.name
            temp.write_bytes(result)
            temp.replace(path)
    print(f"Lobby geometry ({args.mode}): {path}")
