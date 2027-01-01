r"""High Seas wall shadows, stair landings and right island distance.
  py patch_high_seas_geometry.py "C:\path\to\Data"           (80 percent)
  py patch_high_seas_geometry.py "C:\path\to\Data" 60        (50 to 100 percent)
  py patch_high_seas_geometry.py "C:\path\to\Data" original  (restore all three fixes)
Only level1.dat changes.
"""
import argparse
import hashlib
from pathlib import Path
import struct
import zlib

WALL = b'\x01\x81\x04\0\0'
SIZE = 5750000
SAVE = 5700000
TAG = b'HSgeom01'


def triangles(data, start, anchors):
    count, length = struct.unpack_from('<II', data, start)
    p = start + 8
    out = []
    for i in range(count):
        head = data[p:p+16]
        n = head[6]
        end = p + 16 + 12*n
        if i in anchors:
            corners = [data[q:q+12] for q in range(p+16, end, 12)]
            k = anchors[i]
            corners = corners[k:] + corners[:k]
            for j in range(1, n-1):
                out.append(head[:6] + b'\x03' + head[7:] +
                           corners[0] + corners[j] + corners[j+1])
        else:
            out.append(data[p:end])
        p = end
    if p != start + 8 + length:
        raise ValueError('Invalid face table')
    return struct.pack('<II', len(out), sum(map(len, out))) + b''.join(out)


def position_island(source, scale):
    d = bytearray(source)
    # Restore only the two right panels, their bounds and placement matrices.
    for pos, data in [
        (369494, b'\x9e\x00+\xc3\xbe\xdd\xf3@\x00\x00\x00\x00\x9e\x00+\xc3)!<B\x00\x00\x00\x00{\xdbjC)!<B\x00\x00\x00\x00{\xdbjC\xbe\xdd\xf3@\x00\x00\x00\x00'),
        (369550, b'\x00\x00\x00\x00'),
        (369574, b'\x00\x00\x00\x00'),
        (369646, b'\x00\x00\x00\x00'),
        (457280, b'\x9e\x00+\xc3\xbe\xdd\xf3@\x00\x00\x00\x00{\xdbjC)!<B\x00\x00\x00\x009\x85oC'),
        (457348, b'\xfd\xd3\x91C'),
        (457364, b'\x1d\x91\xc0\xc1'),
        (457380, b'&\x94\x8a\xc4'),
        (458065, b'\xddO\xf8B\xbe\xdd\xf3@M\x86\xefB\xddO\xf8B)!<BM\x86\xefB)L\x1e\xc3)!<B\xf7\xfd\x1e\xc3)L\x1e\xc3\xbe\xdd\xf3@\xf7\xfd\x1e\xc3'),
        (458121, b'\x00\x00\x00\x00'),
        (458145, b'\x00\x00\x00\x00'),
        (458193, b'\xc1%\xfc\xbf'),
        (458254, b')L\x1e\xc3\xbe\xdd\xf3@\xf7\xfd\x1e\xc3\xddO\xf8B)!<BM\x86\xefB\x1f<eC'),
        (458330, b'|u*D'),
        (458346, b'\x1d\x91\xc0\xc1'),
        (458362, b'9\xc9m\xc4'),
    ]:
        d[pos:pos+len(data)] = data
    if hashlib.sha256(d[369462:458382]).hexdigest() != "4345daeeec2d350470c9689caebc0ecec499a38dc5961eddaa83ecbdd0bca361":
        raise ValueError("Unexpected mountain data. Nothing changed.")

    if scale != 1:
        for mesh, bounds, matrix, plane in [(369482, 457280, 457336, 369646), (458053, 458254, 458318, 458193)]:
            # Scale about the viewing origin to keep the angular size of the island.
            for offset in [mesh+12+i*4 for i in range(12)] + [bounds+i*4 for i in range(7)] + [matrix+12,matrix+28,matrix+44,plane]:
                value, = struct.unpack_from("<f", d, offset)
                struct.pack_into("<f", d, offset, value*scale)
            # Avoid sampling the transparent guard column at the shared peak.
            for uv in (1,4):
                struct.pack_into("<f", d, mesh+60+8*uv, 2.5/256)
    return bytes(d)


def edits(data):
    for a,b,h in ((870772,897092,'ac10659e358194844790'),
                  (897092,1938543,'76a5398680552a6b1283'),
                  (2702506,2704830,'cbaa46ed4bd1533c737e')):
        if hashlib.sha256(data[a:b]).hexdigest()[:20] != h:
            raise ValueError(f'Unexpected High Seas data at {a}')
    # Fixed diagonals for shaded inner walls. Anchor long faces opposite
    # subdivided edges so their intermediate vertices stay in the mesh.
    hull = {}
    p = 870780
    extra = [0, 0]
    for i in range(407):
        n = data[p+6]
        colours = data[p+24:p+16+n*12:12]
        if (246 <= i < 347 or 365 <= i < 378) and n > 3 and len(set(colours)) > 1:
            hull[i] = {284:1, 285:1, 287:0, 295:1, 369:0, 370:1}.get(i, 0)
            extra[int(i >= 365)] += n-3
        p += 16 + 12*n
    # Each run references the same material. Keep its definition unique.
    yield 870772, 897092, triangles(data, 870772, hull)
    yield 1784765, 1784765, WALL*extra[0]
    yield 1806952, 1806952, WALL*extra[1]
    stairs = {2:11, 3:2, 16:11, 17:2}
    # Match both top treads to the adjoining deck strip (face 364).
    # Positions and stored plane distances are distinct in the source.
    height = data[857884:857888]
    plane = data[894396:894400]
    top = data[2703290:2703294]
    for offset in (2701198, 2701210, 2701354, 2701366,
                   2701486, 2701498, 2701642, 2701654):
        if data[offset:offset+4] != top:
            raise ValueError('Unexpected stair height')
        yield offset, offset+4, height
    mesh = bytearray(data)
    for offset in (2703290, 2704378):
        mesh[offset:offset+4] = plane
    yield 2702506, 2704690, triangles(bytes(mesh), 2702506, stairs)
    for end in (2704735, 2704805):
        yield end, end, WALL*18
    yield 2704846, 2704850, height  # stair bounding box


def update(data, restore=False, distance=80):
    if not 50 <= distance <= 100:
        raise ValueError('Use an island distance from 50 to 100 percent.')
    if len(data) != SIZE:
        raise ValueError('Expected High Seas level1.dat')
    # Store only displaced records in unused trailing zeros.
    if data[SAVE:SAVE+8] == TAG:
        saved = zlib.decompress(data[SAVE+8:])
        result = bytearray(data[:SAVE])
        while saved:
            pos, size, old = struct.unpack_from('<III', saved)
            result[pos:pos+size] = saved[12:12+old]
            saved = saved[12+old:]
        data = bytes(result).ljust(SIZE, b'\0')
    data = position_island(data, 1 if restore else distance / 100)
    changes = list(edits(data))
    if restore:
        return data
    result = bytearray(data)
    # Undo in ascending order so offsets always refer to original records.
    saved = b''.join(struct.pack('<III', a, len(new), b-a) + data[a:b]
                     for a,b,new in changes)
    for a,b,new in reversed(changes):
        result[a:b] = new
    payload = TAG + zlib.compress(saved)
    if any(result[SAVE:]) or SAVE + len(payload) > SIZE:
        raise ValueError('No free High Seas padding')
    return (bytes(result[:SAVE]) + payload).ljust(SIZE, b'\0')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data', type=Path)
    parser.add_argument('distance', nargs='?', default='80',
                        help='Island distance in percent (50 to 100), or original to restore all fixes')
    args = parser.parse_args()
    path = args.data / 'level1.dat'
    source = path.read_bytes()
    restore = args.distance.lower() in ('original', 'restore')
    try:
        distance = 100 if restore else float(args.distance)
        patched = update(source, restore, distance)
    except ValueError as error:
        parser.error(str(error))
    if source != patched:
        path.write_bytes(patched)
    print('High Seas geometry restored.' if restore else
          f'High Seas geometry applied with island distance {distance:g}%.')
