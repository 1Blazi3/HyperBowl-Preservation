r"""Continue the Pins of Rome aqueduct for 32:9. Close HyperBowl first.

  py patch_rome_aqueduct.py "C:\path\to\Data"
  py patch_rome_aqueduct.py "C:\path\to\Data" original

Adds four curved bays on the left and three on the right, with the grass
slopes meeting the end piers.
"""
import hashlib
import math
from pathlib import Path
import struct
import sys
import tempfile

# Stock counts, bounds and SHA-256 of each complete mesh record.
STOCK = {
    305: (16, 33, 7, 9, 576, "e14bd3c1ab901cc29c5734c1ddde9dc1ac85e8410ef300be7c3b3e42",
          "c4eb46bcb60e0357d3af011c179f89f72f23541e372b98a7e9ec2433dfbab89c"),
    316: (92, 185, 89, 74, 4820, "c4b91442b6518741819f8e3f97814742c812df4196c73a41953a6542",
          "805242434c3b9e0199f61411d190a55ed4e9b010fb04c8fc6801f1a37a0bf2b6"),
    330: (92, 186, 110, 74, 4820, "805a13c2b651874198a042c1beb4bfc1c812df416f15afbf5dce3a42",
          "46b074c091a60259645048f0bd55e9cfa41f40d458fe8edb9679670ec2a004a8"),
}


def start(data, key):
    tag = f"polyhedron-{key}\0".encode()
    if data.count(tag) != 1:
        raise ValueError(f"Cannot locate Rome mesh {key}")
    return data.index(tag) + len(tag)


def triples(raw):
    return list(struct.iter_unpack("<3f", raw))


def pack(points):
    return b"".join(struct.pack("<3f", *v) for v in points)


class Mesh:
    def __init__(self, data, key):
        p = self.start = start(data, key)
        n, u, r, f, size, bounds, digest = STOCK[key]
        nv, nu, nn = struct.unpack_from("<3I", data, p)
        uv = p + 12 + nv*12
        normal = uv + nu*8
        header = normal + nn*12
        nf, length = struct.unpack_from("<II", data, header)
        faces = header + 8
        mat = faces + length
        self.end = mat + 5*nf + 28
        self.face_count = f
        self.vertices = triples(data[p+12:p+12+n*12])
        self.uv = data[uv:normal]
        self.normals = triples(data[normal:normal+r*12])
        self.faces = data[faces:faces+size]
        self.materials = data[mat:mat+5*f]
        self.stock = self.encode(bytes.fromhex(bounds))
        if hashlib.sha256(self.stock).hexdigest() != digest:
            raise ValueError(f"Unexpected Rome mesh {key}")

    def encode(self, bounds=None):
        if bounds is None:
            axes = list(zip(*self.vertices))
            bounds = struct.pack("<7f", *map(min, axes), *map(max, axes),
                                 max(math.hypot(*v) for v in self.vertices))
        return (struct.pack("<3I", len(self.vertices), len(self.uv)//8, len(self.normals))
                + pack(self.vertices) + self.uv + pack(self.normals)
                + struct.pack("<II", len(self.materials)//5, len(self.faces))
                + self.faces + self.materials + bounds)

    def extend(self, angle, offsets, side=None, compact=False):
        # Share UVs and one rotated normal table across parallel copies.
        c, s = math.cos(angle), math.sin(angle)

        def rotate(x, y, z):
            return c*x-s*z, y, s*x+c*z

        n, _, r = struct.unpack_from("<3I", self.stock)
        f = self.face_count
        normals = len(self.normals)
        if not compact:
            self.normals.extend([rotate(*v) for v in self.normals[:r]])
        for step, (dx, dz) in enumerate(offsets):
            vertex_ids, normal_ids = {}, {}
            base = len(self.vertices)
            if not compact:
                for x, y, z in self.vertices[:n]:
                    x, y, z = rotate(x, y, z)
                    self.vertices.append((x+dx, y, z+dz))
            p = 0
            for j in range(f):
                end = p + 16 + 12*self.faces[p+6]
                face = bytearray(self.faces[p:end])
                p = end
                # Complete only the open side of the existing end pier.
                if step == 0 and side is not None and j not in side:
                    continue
                if compact:
                    # End caps sit inside the piers. Join the narrow front
                    # lip directly to the barrel vault and its two feet.
                    # The two vault meshes store their lip faces in different orders.
                    if j in (0, 1, 2, 3, 5, 6, 18, 19, 20, 21, 49) or (
                            25 <= j <= 48 and struct.unpack_from("<H", face, 16)[0] >= 17):
                        continue
                    # The nine intermediate corners on the straight cornice
                    # edge are collinear and share the same texture slope.
                    if j == 11:
                        face = face[:16+4*12]
                        face[6] = 4
                x, y, z, count, flags, dist = struct.unpack_from("<3hBBf", face)
                x, y, z = rotate(x, y, z)
                struct.pack_into("<3hBBf", face, 0, round(x), round(y), round(z),
                                 count, flags, dist + (x*dx+z*dz)/32767)
                for at in range(16, len(face), 12):
                    vi, ui, ni = struct.unpack_from("<3H", face, at)
                    if compact:
                        # Front rim 47..63 is aligned with vault row 17..33.
                        if 17 <= vi <= 33:
                            vi += 30
                        if vi not in vertex_ids:
                            vertex_ids[vi] = len(self.vertices)
                            vx, vy, vz = rotate(*self.vertices[vi])
                            self.vertices.append((vx+dx, vy, vz+dz))
                        vi = vertex_ids[vi]
                        if ni != 65535:
                            if ni not in normal_ids:
                                normal_ids[ni] = len(self.normals)
                                self.normals.append(rotate(*self.normals[ni]))
                            ni = normal_ids[ni]
                    else:
                        vi += base
                        if ni != 65535:
                            ni += normals
                    struct.pack_into("<3H", face, at, vi, ui, ni)
                self.faces += face
                self.materials += self.materials[5*j:5*j+5]


def heading(a, b):
    return math.atan2(b[2]-a[2], b[0]-a[0])


def curve(arch, pier, angle, x, z, sign):
    # Work along the centre of the masonry. The pier fronts are 5.22
    # units ahead of that line. Bisect adjacent spans at each joint.
    def direction(a):
        return complex(math.cos(a), math.sin(a))

    def offset(target, pivot, turn):
        delta = target - pivot*direction(turn)
        return [(delta.real, delta.imag)]

    v = pier.vertices
    front = complex(v[0][0]+v[3][0], v[0][2]+v[3][2])/2
    pier_angle = heading(v[0], v[3])
    v = arch.vertices
    centre = [(min(axis)+max(axis))/2 for axis in zip(*v)]
    pivot = complex(centre[0], centre[2])
    arch_angle = heading(v[0], v[1])
    joint = complex(x, z) - 5.22j*direction(angle)
    turn = angle - pier_angle
    pier.extend(turn, offset(complex(x, z), front, turn),
                range(6, 9) if sign < 0 else range(3, 6))
    bend = math.radians(7)
    for i in range(4 if sign < 0 else 3):
        tangent = angle - (i + .5)*bend
        span = sign*15*direction(tangent)
        turn = tangent - arch_angle
        arch.extend(turn, offset(joint+span/2, pivot, turn), compact=True)
        joint += span
        facing = angle - (i+1)*bend
        turn = facing - pier_angle
        pier.extend(turn, offset(joint+5.22j*direction(facing), front, turn))


def grass(out, restore):
    # Only move the two ridges beside the aqueduct. Taper back to the
    # untouched slopes at z +/-31.5. Match the top and bottom gradients
    # so each of the four grass quads stays planar.
    p = start(out, 488)
    if struct.unpack_from("<3I", out, p) != (100, 95, 114):
        raise ValueError("Unexpected Rome hillside")
    base = p + 12
    points = triples(out[base:base+1200])

    def edit(at, stock, changed):
        if out[at:at+len(stock)] not in (stock, changed):
            raise ValueError("Unexpected grass geometry")
        out[at:at+len(stock)] = stock if restore else changed

    for top, foot, crest, top_hex, foot_hex in (
            (54, 72, 105.0, "1815b842", "43aaa042"),
            (63, 81, -102.5, "1715b8c2", "3baaa0c2")):
        slope = (crest - points[top+1][0])/abs(points[top+1][2])
        low = points[foot+1][0] + slope*abs(points[foot+1][2])
        for i, x, raw in ((top, crest, top_hex), (foot, low, foot_hex)):
            points[i] = (x, *points[i][1:])
            edit(base+12*i, bytes.fromhex(raw), struct.pack("<f", x))

    planes = {80: "e0834916e3150400a503a9c2", 81: "e08349161dea0400a603a9c2",
              89: "207c49161dea0400a103a9c2", 90: "207c4916e3150400a103a9c2"}
    q = base + 1200 + 95*8 + 114*12 + 8
    for j in range(91):
        if j in planes:
            a, b, c = [points[struct.unpack_from("<H", out, q+16+12*i)[0]]
                       for i in range(3)]
            u = [x-y for x, y in zip(c, a)]
            v = [x-y for x, y in zip(b, a)]
            normal = [u[i-2]*v[i-1]-u[i-1]*v[i-2] for i in range(3)]
            length = math.copysign(math.hypot(*normal), normal[1])
            normal = [x/length for x in normal]
            dist = sum(x*y for x, y in zip(normal, a))
            plane = struct.pack("<3hBBf", *(round(x*32767) for x in normal), 4, 0, dist)
            edit(q, bytes.fromhex(planes[j]), plane)
        q += 16 + 12*out[q+6]


def update(data, restore=False):
    if len(data) != 5750000:
        raise ValueError("Expected Plus level4.dat")
    meshes = {key: Mesh(data, key) for key in STOCK}
    pier = meshes[305]
    for sign, key, end in [(-1, 330, 303), (1, 316, 307)]:
        arch = meshes[key]
        pos = start(data, end)
        edge = triples(data[pos+12:pos+12+13*12])
        angle = heading(edge[0], edge[3])
        x0 = (edge[0][0]+edge[3][0])/2
        z0 = (edge[0][2]+edge[3][2])/2

        curve(arch, pier, angle, x0, z0, sign)

    out = bytearray(data)
    grass(out, restore)
    for mesh in reversed(list(meshes.values())):
        expanded = mesh.encode()
        if data[mesh.start:mesh.end] not in (mesh.stock, expanded):
            raise ValueError("Unrecognised aqueduct geometry")
        out[mesh.start:mesh.end] = mesh.stock if restore else expanded

    # The DAT ends in a duplicate texture fragment. Keep the exact file size.
    size = len(data)
    if len(out) > size and out[size:] != out[size-618496:len(out)-618496]:
        raise ValueError("Insufficient duplicate padding")
    if len(out) < size:
        out.extend(out[len(out)-618496:size-618496])
    return bytes(out[:size])


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3) or (len(sys.argv) == 3 and sys.argv[2].lower() != "original"):
        sys.exit(__doc__)
    path = Path(sys.argv[1]) / "level4.dat"
    source = path.read_bytes()
    restore = len(sys.argv) == 3
    result = update(source, restore)
    if update(result, restore) != result or update(result, True) != update(source, True):
        sys.exit("Aqueduct verification failed. Nothing changed.")
    if source != result:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
            name = Path(temp.name)
            temp.write(result)
        try:
            name.replace(path)
        finally:
            name.unlink(missing_ok=True)
    print("Rome aqueduct:", "original" if restore else "four curved bays left, three right, grass aligned")
