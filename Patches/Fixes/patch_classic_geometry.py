r"""Stabilise Classic's large pillars, stone posts, alcove shading and scrolling water.

  py patch_classic_geometry.py "C:\path\to\Data"
  py patch_classic_geometry.py "C:\path\to\Data" original

Only level3.dat changes. Fixed triangles keep the same diagonal as the
camera moves. Each corner retains its UV, normal and lighting values.
"""
import hashlib
import os
from pathlib import Path
import struct
import sys
import tempfile
import zlib


# Face table start, material table end and original table digest.
TABLES = (
    (1179900, 1181585, "cb9a392e188b6eaea373e360e07020ad29746633859e04818c060bb6aaa1c3cf"),
    (1182956, 1184641, "21f1cf5afb1405ca57456a42185d349803668bc5ef3703f05252382ea3b17a7f"),
    (2219146, 2221383, "5f21ba2f975e1650a804d0a31802130fb8d9cc8777a53205bce3a82a25107be2"),
    (2222981, 2225218, "b27fce6fd786626bc31d5efb796ecf28876526a4bfad021172c4c0547080ddfe"),
    (2226809, 2250568, "d6561553fb52310e744c082b9dbbe4843c816bb82e9c45cb32a5c80a1d87a870"),
    (2359578, 2375693, "19630182a4c718037108dd67820550bc00a22e366a1e5cdab31503031bb84ce8"),
    (2471977, 2488092, "d73d34241ff26d180c88df995a1a55fb7b873d0eba161e0c3c062cd3b26c7a2a"),
)
# Space after the last scene record. Compress the displaced padding and
# original face tables here for exact restoration without a separate file.
START, END = 3257000, 3299000
PADDING = "9f4021ca9979aa302d97627a87a3f6cb2ee1b884301d563f413c1fcee7eeb023"
SIDES = set(range(73)) | set(range(122, 165)) | set(range(197, 223))
# Only the vertical stone faces on each pair of tapered pillars.
REAR = set(range(9)) - {4}
FRONT = set(range(17)) - {12}
WATER = range(25)


def split(block, selected):
    count, size = struct.unpack_from("<II", block)
    p, mat = 8, 8 + size
    faces, materials = [], []
    for i in range(count):
        head = block[p:p+16]
        n = head[6]
        p += 16
        corners = [block[q:q+12] for q in range(p, p + 12*n, 12)]
        p += 12*n
        # The first water material includes the texture itself.
        end = mat + 5 + (22026 if selected is WATER and i == 0 else 0)
        material = block[mat:end]
        mat = end
        materials.append(material)
        if i in selected:
            triangle = head[:6] + b'\x03' + head[7:]
            for j in range(1, n-1):
                faces.append(triangle + corners[0] + corners[j] + corners[j+1])
                if j > 1:
                    materials.append(material[:5])
        else:
            faces.append(head + b''.join(corners))
    if p != 8 + size or mat != len(block) or len(faces) != len(materials):
        raise ValueError("Unexpected Classic face layout.")
    body = b''.join(faces)
    return struct.pack("<II", len(faces), len(body)) + body + b''.join(materials)


def update(source, restore=False):
    if len(source) != 3400000:
        raise ValueError("Expected Classic level3.dat.")
    # The first rear pillar gains eight faces.
    fixed = struct.unpack_from("<I", source, TABLES[0][0])[0] == 25 + len(REAR)
    if fixed:
        length = struct.unpack_from("<I", source, END-4)[0]
        if not 0 < length <= END-START-4:
            raise ValueError("Invalid Classic restore data.")
        saved = zlib.decompress(source[END-4-length:END-4])
        padding, saved = saved[:END-START], saved[END-START:]
    else:
        padding = source[START:END]
    if hashlib.sha256(padding).hexdigest() != PADDING:
        raise ValueError("Unrecognised Classic padding.")

    original = bytearray(source)
    changes = []
    growth = 0
    groups = (REAR, REAR, FRONT, FRONT, WATER, SIDES, SIDES)
    for (start, end, digest), selected in zip(TABLES, groups):
        water = selected is WATER
        # Leave the embedded water texture out of the restore data.
        length = 1608 if water else end-start
        if fixed:
            block, saved = saved[:length], saved[length:]
            if water:
                # 50 triangle records and their 8-byte table header.
                material = start + 8 + 50*52
                block += original[material:material+22031] + original[material:material+5]*24
        else:
            block = source[start:end]
        if hashlib.sha256(block).hexdigest() != digest:
            raise ValueError("Unexpected Classic mesh or material.")
        changed = split(block, selected)
        if fixed:
            if original[start:start+len(changed)] != changed:
                raise ValueError("Classic mesh changed since patching.")
            original[start:start+len(changed)] = block
        changes.append((start, end, changed, block[:length]))
        growth += len(changed) - len(block)

    if fixed:
        original[START:END-growth] = padding
    if restore:
        return bytes(original)
    packed = zlib.compress(padding + b''.join(c[3] for c in changes))
    packed += struct.pack("<I", len(packed))
    if len(packed) + growth > END-START:
        raise ValueError("Insufficient Classic padding.")
    original[START:END] = packed.rjust(END-START-growth, b'\0')
    for start, end, changed, _ in reversed(changes):
        original[start:end] = changed
    return bytes(original)


if __name__ == "__main__":
    if len(sys.argv) != 2 and not (len(sys.argv) == 3 and sys.argv[2].lower() == "original"):
        sys.exit(__doc__)
    path = Path(sys.argv[1]) / "level3.dat"
    restore = len(sys.argv) == 3
    source = path.read_bytes()
    result = update(source, restore)
    if update(result, restore) != result or update(result, True) != update(source, True):
        sys.exit("Classic verification failed. Nothing changed.")
    if source != result:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
            name = Path(tmp.name)
            tmp.write(result)
        try:
            os.replace(name, path)
        finally:
            name.unlink(missing_ok=True)
    print("Classic geometry restored." if restore else "Classic geometry patched.")
