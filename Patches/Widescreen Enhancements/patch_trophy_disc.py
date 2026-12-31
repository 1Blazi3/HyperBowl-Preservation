r"""Widen the backdrop behind the trophy for very wide screens. Edits your own common.dat.
  py patch_trophy_disc.py "C:\path\to\Data"            (1.5x radius)
  py patch_trophy_disc.py "C:\path\to\Data" 2          (choose 1 to 3)
  py patch_trophy_disc.py "C:\path\to\Data" original   (restore)
The two original surfaces are preserved. A new ring continues the slope,
angular pattern and radial texture density. This increases the file size."""
import sys, struct, pathlib, base64, zlib, hashlib, math, tempfile

if len(sys.argv) not in (2, 3):
    sys.exit(__doc__)
f = pathlib.Path(sys.argv[1]) / "common.dat"
arg = sys.argv[2].lower() if len(sys.argv) > 2 else "1.5"
try:
    k = 1.0 if arg == "original" else float(arg)
except ValueError:
    sys.exit("Use a number or original. Nothing changed.")
if not math.isfinite(k) or not 1 <= k <= 3:
    sys.exit("Disc size must be between 1 and 3. Nothing changed.")

from struct import pack, unpack_from

# Object ID, mesh number, bounds offset, rim UV indices, digest and original rim data.
MESHES = (
    (1091, 1239, 21832, (99, 100, 101, 102, 103, 104, 107, 108, 110, 112, 114, 116, 118, 120, 122, 124, 126, 127, 128, 129),
     "583612d30b5e195f8f3b8b3226a8b67d0a3fd8bbba35b7ecf87f1126ed67796b",
      r'c-rf9wK>edV6ek6O5N$sD}%#4CmWnV>=H|X!&5jvf!Up|dk(qtC_97LYmPD<^31e!wga-~A7yd^v8{pZCf7YqzCb'
      r'k=Kz4zpfHO$11;k8eA)uKSU~_Dofp%HI#5qqk90IY+f$Ez$KY`g3f#$gIC?5u~cLB}!%CtNTGJg`#ULPPEWN$UlJ'
      r'sv<cAot_}-8l=W7v_EypqU^x1B1f>YGR<<4}<J?ic&uW@(0M@AbVWyIyeIWQ-^Gp'),
    (1094, 1243, 53706, (99, 100, 101, 102, 103, 104, 107, 108, 110, 112, 114, 116, 118, 120, 122, 124, 126, 127, 128, 129),
     "97b7ecdfdad0c08e269d4671fe7f70e7a5cfe0d33f9a98d9a959fa5f9f4790e4",
      r'c-rf9wK>edV6ek6O5N$sD}%#4CmWnV>=H|X!&5jvf!Up|dk(qtC_97LYmPD<^31e!wga-~A7yd^v8{pZCf7YqzCb'
      r'k=Kz4zpfHO$11;k8eA)uKSU~_Dofp%HI#5qqk90IY+f$Ez$KY`g3f#$gIC?5u~cLB}!%CtNTGJg`#ULPPEWN$UlJ'
      r'sv<cAot_}-8l=W7v_EypqU^x0|UbWYGR<<4}<J?ic&uW@(0M@AbVWyIyeIW|7mBI'),
)

# 18 positions, 2 new UVs per quad, 18 quads and 18 material references.
EXTRA = 18 * (12 + 16 + 64 + 5)

def require(ok):
    if not ok:
        sys.exit("Unrecognised trophy mesh. Nothing changed.")

def original(data, offset, length, indices, digest, encoded):
    nv, nu, nn = unpack_from("<3I", data, offset)
    require((nv, nu) in ((108, 147), (126, 183)) and nn in (149, 74))
    added = EXTRA if nv == 126 else 0
    size = length + 28 + added
    record = data[offset:offset + size]
    uv = 12 + nv * 12
    normals = uv + nu * 8
    faces = normals + nn * 12
    count, span = unpack_from("<2I", record, faces)
    require((count, span) == ((109, 7144) if added else (91, 5992)))
    end = faces + 8 + span
    base = bytearray(pack("<3I", 108, 147, nn))
    base += record[12:1308] + record[uv:uv + 147*8] + record[normals:faces]
    base += pack("<2I", 91, 5992) + record[faces+8:faces+6000]
    base += record[end:len(record)-28-(90 if added else 0)]
    raw = zlib.decompress(base64.b85decode(encoded))
    base[1092:1308] = raw[:216]
    for i, index in enumerate(indices):
        pos = 1308 + 8*index + 4
        base[pos:pos+4] = raw[216+4*i:220+4*i]
    base += raw[-28:]
    require(hashlib.sha256(base).hexdigest() == digest)
    return base, size

def extend(base, scale):
    if scale == 1:
        return base
    nn = unpack_from("<I", base, 8)[0]
    normals = 1308 + 147*8
    faces = normals + nn*12
    end = faces + 6000
    points = list(struct.iter_unpack("<3f", base[12:1308]))
    uvs = list(struct.iter_unpack("<2f", base[1308:normals]))
    extra_faces = bytearray()
    factors = {}
    for i in range(90, 108):
        a, b = points[i-18], points[i]
        radius = math.hypot(*b[:2])
        t = (scale-1)*radius / (radius-math.hypot(*a[:2]))
        factors[i] = t
        point = tuple(y + t*(y-x) for x,y in zip(a,b))
        points.append(struct.unpack("<3f", pack("<3f", *point)))
        require(points[-1] != b)

    # The central polygon occupies 232 bytes. The next 18 faces form the rim.
    # Each extension shares the actual edge vertices and UVs of its donor.
    # Reuse the original plane, normals, colour and material on the same slope.
    for j in range(18):
        pos = faces + 8 + 232 + 64*j
        corners = list(struct.iter_unpack("<4HI", base[pos+16:pos+64]))
        extra_faces += base[pos:pos+16] + base[pos+52:pos+64] + base[pos+40:pos+52]
        for inner, outer in ((1,2), (0,3)):
            v, uv, normal, flags, colour = corners[outer]
            require(v == corners[inner][0]+18 and v in factors)
            u, edge = uvs[uv]
            inside = uvs[corners[inner][1]][1]
            extra_faces += pack("<4HI", v+18, len(uvs), normal, flags, colour)
            uvs.append((u, edge + factors[v]*(edge-inside)))
    box = [fn(axis) for fn in (min,max) for axis in zip(*points)]
    radius = max(math.hypot(*p) for p in points)
    result = (pack("<3I",126,183,nn) + b"".join(pack("<3f",*p) for p in points)
              + b"".join(pack("<2f",*uv) for uv in uvs) + base[normals:faces]
              + pack("<2I",109,7144) + base[faces+8:end] + extra_faces
              + base[end:-28] + base[-33:-28]*18 + pack("<7f",*box,radius))
    require(len(result) == len(base)+EXTRA)
    return result

data = bytearray(f.read_bytes())
# Match the object as well as its name because another model also uses
# polyhedron-1243. Locate each layer in the current file after any resize.
for object_id, number, length, indices, digest, encoded in MESHES:
    name = f"polyhedron-{number}".encode()
    tag = pack("<3I", object_id, 2, len(name)) + name + b"\0"
    at = data.find(tag)
    require(at >= 0 and data.find(tag, at + 1) < 0)
    pos = at + len(tag)
    require(len(data) >= pos + length + 28)
    raw, size = original(data, pos, length, indices, digest, encoded)
    replacement = extend(raw, k)
    data[pos:pos+size] = replacement

with tempfile.NamedTemporaryFile(dir=f.parent, delete=False) as tmp:
    tmp.write(data)
pathlib.Path(tmp.name).replace(f)
print(f"Trophy backdrop set to {k:g}x radius.")
