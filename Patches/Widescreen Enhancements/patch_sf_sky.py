r"""Enlarge the San Francisco sky backdrop for wide screens. Edits your own level5.dat.
  py patch_sf_sky.py "C:\path\to\Data"            (5.5x as wide, 3x as tall)
  py patch_sf_sky.py "C:\path\to\Data" 6 1.8      (other width and height)
  py patch_sf_sky.py "C:\path\to\Data" original   (restore original sky)
The sky repeats horizontally. The top and bottom reflect outwards
to preserve cloud scale through the middle. Original mesh data is embedded."""
import sys, struct, pathlib, base64, zlib, math
f = pathlib.Path(sys.argv[1]) / "level5.dat"

# Exact original mesh bytes from the supplied clean DAT, compressed for readability.
ORIGINAL_MESHES = {
    'polyhedron-2604': (
        'c-nQ9y;9U*6owD5yCV39e;Ad2>}?#W5=T;4tXDx{$1S*5KrLQ^z0$}qBPoOTK|#fgov!C>^2Wz+b~p1)UUI(Y$(Ofb'
        '*UVn{>iPQe@<VleaJBEzetui(^2znyx$^hxy?yK{m7Qg-ejgrn9_8>ThX;E~<?tX^!^_jR@+gN#IXu`?Du)NTdUtvH'
        'LmuVuD2E4oO6Bk%SHBLA&gD@Kk8*ghr&JCPa`oxps`Ds^M>#y$Q!0l?`TyUjxTuG@?!Jn68uyF3ZlBka=bw+WBL0qh'
        'GanW$*JZ8tS>7;a4O374)|%qXn|H?h>s(9hlr!bc*(c}C_3WQ(n0{N%FW0+tMtytp4Q5~auL@shBOASryK*ewbJpGq'
        'J<FVVGiVIskG<|a&uz`dV}ItqHCwj@Yx0imPUi2kY`kqdHs9uyf93}9bdlMz?V0>jH;AE&%%*M4<TJm-&_!m$HfHiq'
        '`~+g?BC~FrHaCNRY^xo!>NfSqF4;@UKXQX+bdg~%DgV$7n$bmuy`=mDzcizZ40}oW`+fq==pw_8Q~sW<bh8z=sWW!T'
        'UQ+(98#JSf40}oWJ8sa7E;8&T<!}3?8C_)9OUmE!6KF;k8FrlVOMYp#>^61AF4;@U-?YVUMi&|OlJbi-=w@`0VJ|6v'
        '!%wLhU1Zox$`Aa%yk>NfVaF-o^9D5Q+w#;d*-OeV_!nqK7a8`F^7Gd3W^|EZFTwl)Kj#L`=pw^j()Wi!GrGvI<G+pO'
        'ZfF',
        bytes.fromhex('01ca0500001a000000ffffffff010000')),
}

# Locate each mesh independently:
def mesh_bounds(data, name):
    tag = struct.pack("<I", len(name)) + name.encode() + b"\0"
    if data.count(tag) != 1:
        sys.exit(f"{name} not found exactly once. Nothing changed.")
    start = data.index(tag) + len(tag)
    nv, nuv, nn = struct.unpack_from("<III", data, start)
    F = start + 12 + 12 * nv + 8 * nuv + 12 * nn
    nf, size = struct.unpack_from("<II", data, F)
    end = F + 8 + size
    if end > len(data) or nf > size // 16:
        sys.exit(f"{name}: invalid face block. Nothing changed.")
    p = F + 8
    for _ in range(nf):
        p += 16 + 12 * data[p + 6]
    if p != end:
        sys.exit(f"{name}: invalid face sizes. Nothing changed.")
    return start, end, (nv, nuv, nn, nf, size)


def restore_meshes(data):
    # Restore only the mesh records owned by this patch, not the entire DAT.
    # The following bytes identify the unchanged record boundary.
    for name, (encoded, boundary) in ORIGINAL_MESHES.items():
        original = zlib.decompress(base64.b85decode(encoded))
        start, end, counts = mesh_bounds(data, name)
        ov, ou, on = struct.unpack_from("<III", original)
        F = 12 + 12 * ov + 8 * ou + 12 * on
        of, os = struct.unpack_from("<II", original, F)
        valid = counts == (ov, ou, on, of, os)
        if not valid or data[end:end + len(boundary)] != boundary:
            sys.exit(f"{name}: incompatible mesh. Nothing changed.")
        data[start:end] = original
    return data

d = bytearray(f.read_bytes())
restore_meshes(d)
if len(sys.argv) > 2 and sys.argv[2].lower() in ("original", "restore"):
    f.write_bytes(d)
    print("Original sky meshes restored.")
    sys.exit(0)

k = float(sys.argv[2]) if len(sys.argv) > 2 else 5.5
h = float(sys.argv[3]) if len(sys.argv) > 3 else 3.0
if not all(math.isfinite(v) and v >= 1 for v in (k, h)):
    sys.exit("Width and height must be at least 1.")
tag = struct.pack("<I", 15) + b"polyhedron-2604\0"
if d.count(tag) != 1:
    sys.exit("Sky mesh not found exactly once. Nothing changed.")
o = d.index(tag) + len(tag)
nv, nuv, nn = struct.unpack_from("<III", d, o)
V = o + 12
UV = V + 12 * nv
xs = [struct.unpack_from("<f", d, V + 12 * i)[0] for i in range(nv)]
if nv != 36 or abs(max(xs) - 925) > 1 or abs(min(xs) + 925) > 1:
    sys.exit("Sky mesh is not the original size. Nothing changed.")
# The backdrop is a 6 by 6 grid. Read its corner indices so shared
# texture coordinates always meet, even as the game scrolls the clouds.
F = UV + 8 * nuv + 12 * nn
nf, size = struct.unpack_from("<II", d, F)
corners = {}
p = F + 8
for _ in range(nf):
    count = d[p + 6]
    for j in range(count):
        vertex, tex = struct.unpack_from("<HH", d, p + 16 + 12*j)
        if corners.setdefault(vertex, tex) != tex:
            sys.exit("Unexpected sky texture seam. Nothing changed.")
    p += 16 + 12 * count
if (nf != 25 or nuv != 37 or set(corners) != set(range(36))
        or set(corners.values()) != set(range(1, 37))):
    sys.exit("Unexpected sky grid. Nothing changed.")

# Keep the original height per texture tile. Place the two inner joins
# just inside the bitmap to avoid filtering across its mismatched edges.
height = 2 * struct.unpack_from("<f", d, V + 4)[0]
guard = 4 / 256
for i, x in enumerate(xs):
    offset = UV + 8 * corners[i]
    u, v = struct.unpack_from("<2f", d, offset)
    u = 0.5 + (u - 0.5) * k
    struct.pack_into("<f", d, V + 12*i, x * k)
    if h > 1:
        row, column = divmod(i, 6)
        inset = guard + (0, 2, 1, 3, 0, 2)[column] / 256
        if row in (0, 5):
            # Fold each end back into its own clouds. A small shear
            # breaks up the reflection without shifting the join itself.
            side = 1 if row == 0 else -1
            y = side * h / 2
            join = side * (0.5 - inset)
            depth = min(abs(y - join), 1 - 2*inset)
            v = 0.5 + join - side * depth
            u += side * depth * 0.22
        elif row in (1, 4):
            # Stagger the fold slightly so it doesn't form a straight band.
            v = 1 - inset if row == 1 else inset
            y = v - 0.5
        else:
            y = v - 0.5
        struct.pack_into("<f", d, V + 12*i + 4, y * height)
    struct.pack_into("<2f", d, offset, u, v)

f.write_bytes(d)
print(f"Sky set to {k:g}x width, {h:g}x height.")
