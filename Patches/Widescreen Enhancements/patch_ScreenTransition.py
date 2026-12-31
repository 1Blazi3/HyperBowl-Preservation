r"""Extend the screen transition while protecting the bordered portrait view.
  py patch_ScreenTransition_portrait.py "C:\path\to\Data"             (3x reach, 1 extra travel)
  py patch_ScreenTransition_portrait.py "C:\path\to\Data" 3 0.6      (3x reach, 0.6 extra travel)
  py patch_ScreenTransition_portrait.py "C:\path\to\Data" 3 0        (3x reach, stock motion)
  py patch_ScreenTransition_portrait.py "C:\path\to\Data" original   (restore geometry and motion)

Travel is added to the original pivot radius. A value of 1 doubles the
final radius. A reach of 1 by itself restores the original transition.
"""
import argparse, sys, struct, hashlib, pathlib, math, tempfile
from struct import pack, unpack_from, iter_unpack

parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument("data", type=pathlib.Path, help="Game Data directory")
parser.add_argument("reach", nargs="?", default="3", help="Blade reach of at least 1, or original")
parser.add_argument("travel", nargs="?", type=float, help="Extra opening travel of 0 or more (default 1)")
args = parser.parse_args()
f = args.data / "common.dat"
try:
    k = 1.0 if args.reach.lower() == "original" else float(args.reach)
except ValueError:
    parser.error("Use a reach of at least 1, or original.")
if not math.isfinite(k) or k < 1:
    parser.error("Reach must be finite and at least 1.")
travel = args.travel
if k == 1 and travel is not None:
    parser.error("Reach 1 restores the transition. Use 3 1 for 3x reach and 1 extra travel.")
if travel is None:
    travel = 0.0 if k == 1 else 1.0
if not math.isfinite(travel) or travel < 0:
    parser.error("Travel must be finite and non-negative.")
d = bytearray(f.read_bytes())
start = d.find(struct.pack("<I", 13) + b"wipe_eye_v1v1\0")
if start < 0:
    sys.exit("Transition model not found. Nothing changed.")
NAMES = ["polyhedron-%d" % n for n in (10, 32, 48, 66, 82, 98, 114, 130)]  # the eight blades
# Original bytes of fields modified by the aperture patch, relative to each blade.
# Each entry also records the mesh length and SHA-256 of the original mesh.
# Hex preserves exact float bits, including signed zero.
ORIGINAL_MESH = {
    "polyhedron-10": (3700,
        "e502bd41ef1859e978a4a2c54c1a52b4e9699a4777dfbe960fae28d1de67a915", [
            (0x0054, "68cd5b3d00d1c9bc"),
            (0x0060, "00001035000000b5"),
            (0x00c0, "c812d63a639d44ba"),
            (0x00cc, "00001035000000b5"),
            (0x0180, "68cd5b3d00d1c9bc"),
            (0x018c, "0802583d1e55c6bc"),
            (0x01bc, "00001035000000b5"),
            (0x01c8, "68cd5b3d00d1c9bc"),
            (0x0224, "e4933e3ebe1ffc3e"),
            (0x022c, "dd7da33e3a2d1f3f"),
            (0x0580, "0358e7ea815a"),
            (0x0588, "3be1243d"),
            (0x06c0, "d9b2b0d0815a"),
            (0x06c8, "f36639ba"),
            (0x0840, "787c29e20000"),
            (0x0848, "70456d3d"),
            (0x0880, "663552740000"),
            (0x0888, "f86960b4"),
            (0x08c0, "e49217bd0000"),
            (0x08c8, "565d5fb4"),
            (0x0ac0, "00000000ff7f"),
            (0x0ac8, "00000000"),
            (0x0c74, "e49217bd0000"),
            (0x0c7c, "585d5fb4"),
            (0x0cb4, "787c29e20000"),
            (0x0cbc, "72456d3d"),
        ]),
    "polyhedron-32": (3700,
        "ff3ab615175f60e346fb0651f80487d45249b086fb2efa8d4007ef0ca32d31aa", [
            (0x0054, "0023a83c80c762bd"),
            (0x0060, "0000000000000000"),
            (0x00c0, "f1b2233a36cbdcba"),
            (0x00cc, "0000000000000000"),
            (0x0180, "0023a83c80c762bd"),
            (0x018c, "f53ba53c4cdd5ebd"),
            (0x01bc, "0000000000000000"),
            (0x01c8, "0023a83c80c762bd"),
            (0x0224, "c825c23e2f5d163f"),
            (0x022c, "0c6e193f3d441c3f"),
            (0x0680, "4f2fd9b2815a"),
            (0x0688, "92e1243d"),
            (0x07c0, "fda71a15815a"),
            (0x07c8, "225d39ba"),
            (0x0880, "e842e3920000"),
            (0x0888, "e7456d3d"),
            (0x08c0, "03787d2c0000"),
            (0x08c8, "00648eaf"),
            (0x0900, "8983d71d0000"),
            (0x0908, "00000000"),
            (0x0bb4, "00000000ff7f"),
            (0x0bbc, "00000000"),
            (0x0c34, "8983d71d0000"),
            (0x0c3c, "00000000"),
            (0x0c74, "e842e3920000"),
            (0x0c7c, "e7456d3d"),
        ]),
    "polyhedron-48": (3700,
        "186769b649b30b9f54438342896d9023117340af1e3d780d7f4ebac76711a001", [
            (0x0054, "00c862bd3022a8bc"),
            (0x0060, "000000b50000d034"),
            (0x00c0, "36dbdcbaf29823ba"),
            (0x00cc, "000000b50000d034"),
            (0x0180, "00c862bd3022a8bc"),
            (0x018c, "ccdd5ebd253ba5bc"),
            (0x01bc, "000000b50000d034"),
            (0x01c8, "00c862bd3022a8bc"),
            (0x0224, "91263d3fa287d43e"),
            (0x022c, "2d47453f00ac823e"),
            (0x0680, "d9b2b1d0815a"),
            (0x0688, "b9e1243d"),
            (0x07c0, "1a150358815a"),
            (0x07c8, "885039ba"),
            (0x0940, "e39218bd0000"),
            (0x0948, "1d466d3d"),
            (0x0980, "7d2cfd870000"),
            (0x0988, "8c130eb5"),
            (0x09c0, "d71d777c0000"),
            (0x09c8, "c4948e34"),
            (0x0bb4, "00000000ff7f"),
            (0x0bbc, "00000000"),
            (0x0c34, "d71d777c0000"),
            (0x0c3c, "c2948e34"),
            (0x0c74, "e39218bd0000"),
            (0x0c7c, "1d466d3d"),
        ]),
    "polyhedron-66": (3700,
        "5b16de47d8b1066bc4343f13b351f3981b2794b175fd96ddd87ed951bae110f1", [
            (0x0024, "d8cc5bbd00d0c93c"),
            (0x0030, "0000000000000000"),
            (0x00c0, "9a00d6ba397d443a"),
            (0x00cc, "0000000000000000"),
            (0x0180, "d8cc5bbd00d0c93c"),
            (0x018c, "780158bd1e54c63c"),
            (0x01ec, "0000000000000000"),
            (0x01f8, "d8cc5bbd00d0c93c"),
            (0x026c, "e0db313f88c87e3e"),
            (0x0274, "eac10f3f38a6f43d"),
            (0x0580, "fda71915815a"),
            (0x0588, "c9e0243d"),
            (0x07c0, "274d502f815a"),
            (0x07c8, "235d39ba"),
            (0x09c0, "8983d71d0000"),
            (0x09c8, "d0446d3d"),
            (0x0a00, "9acaae8b0000"),
            (0x0a08, "50131430"),
            (0x0a40, "1d6de9420000"),
            (0x0a48, "00000000"),
            (0x0ac0, "00000000fe7f"),
            (0x0ac8, "00000000"),
            (0x0cf4, "1d6de9420000"),
            (0x0cfc, "00000000"),
            (0x0d34, "8983d71d0000"),
            (0x0d3c, "cf446d3d"),
        ]),
    "polyhedron-82": (3700,
        "24b2a353e6d4d5246cb5ecc3ab027130761fe7cc793b17da248fe880d872f7db", [
            (0x0054, "0023a8bc80c7623d"),
            (0x0060, "0000000000000000"),
            (0x00c0, "f1b223ba36cbdc3a"),
            (0x00cc, "0000000000000000"),
            (0x0180, "0023a8bc80c7623d"),
            (0x018c, "f53ba5bc4cdd5e3d"),
            (0x01bc, "0000000000000000"),
            (0x01c8, "0023a8bc80c7623d"),
            (0x0224, "fc6d003f20931d3e"),
            (0x022c, "a825903ee8f6053e"),
            (0x0680, "b1d0274d815a"),
            (0x0688, "92e1243d"),
            (0x07c0, "0358e6ea815a"),
            (0x07c8, "225d39ba"),
            (0x0940, "18bd1d6d0000"),
            (0x0948, "e7456d3d"),
            (0x0980, "fd8783d30000"),
            (0x0988, "00648eaf"),
            (0x09c0, "777c29e20000"),
            (0x09c8, "00000000"),
            (0x0ac0, "00000000ff7f"),
            (0x0ac8, "00000000"),
            (0x0cb4, "777c29e20000"),
            (0x0cbc, "00000000"),
            (0x0cf4, "18bd1d6d0000"),
            (0x0cfc, "e7456d3d"),
        ]),
    "polyhedron-98": (3700,
        "f95c5c00aee569003792c06503eef20c779fda9318a84d453ca15f1d67d0d4af", [
            (0x0054, "00d0c93cd8cc5b3d"),
            (0x0060, "0000000000000000"),
            (0x00c0, "637d443ac800d63a"),
            (0x00cc, "0000000000000000"),
            (0x0180, "00d0c93cd8cc5b3d"),
            (0x018c, "1e54c63c7801583d"),
            (0x01bc, "0000000000000000"),
            (0x01c8, "00d0c93cd8cc5b3d"),
            (0x0224, "dcbfc13dacb8903e"),
            (0x023c, "51a18b3e98603e3e"),
            (0x0580, "19150358815a"),
            (0x0588, "c4e0243d"),
            (0x07c0, "502fd9b2815a"),
            (0x07c8, "145d39ba"),
            (0x08c0, "d71d787c0000"),
            (0x08c8, "c6446d3d"),
            (0x0900, "ae8b66350000"),
            (0x0908, "50131430"),
            (0x0940, "e942e4920000"),
            (0x0948, "00000000"),
            (0x0bb4, "00000000ff7f"),
            (0x0bbc, "00000000"),
            (0x0c74, "e942e4920000"),
            (0x0c7c, "00000000"),
            (0x0cb4, "d71d787c0000"),
            (0x0cbc, "c8446d3d"),
        ]),
    "polyhedron-114": (3700,
        "c5b5c43e50bbeba7102c10ed22b8056b2ec5067b456bcbec97a1fa13ee8009c7", [
            (0x0054, "80c7623d0023a83c"),
            (0x0060, "0000000000000000"),
            (0x00c0, "36cbdc3af1b2233a"),
            (0x00cc, "0000000000000000"),
            (0x0180, "80c7623d0023a83c"),
            (0x018c, "4cdd5e3df53ba53c"),
            (0x01bc, "0000000000000000"),
            (0x01c8, "80c7623d0023a83c"),
            (0x0224, "5669113e3cfca63e"),
            (0x022c, "cccde13dded7f83e"),
            (0x0680, "274d4f2f815a"),
            (0x0688, "92e1243d"),
            (0x07c0, "e6eafda7815a"),
            (0x07c8, "225d39ba"),
            (0x0880, "1d6de8420000"),
            (0x0888, "e7456d3d"),
            (0x08c0, "83d303780000"),
            (0x08c8, "00648eaf"),
            (0x0900, "29e289830000"),
            (0x0908, "00000080"),
            (0x0bb4, "00000000ff7f"),
            (0x0bbc, "00000000"),
            (0x0c74, "29e289830000"),
            (0x0c7c, "00000080"),
            (0x0cb4, "1d6de8420000"),
            (0x0cbc, "e7456d3d"),
        ]),
    "polyhedron-130": (3700,
        "0b67aea74c844a02a65d449159dc108034d9b437c25b79dd268e94c120bfc7ce", [
            (0x0054, "00d0c9bcd8cc5bbd"),
            (0x0060, "0000000000000000"),
            (0x00c0, "637d44bac800d6ba"),
            (0x00cc, "0000000000000000"),
            (0x0180, "00d0c9bcd8cc5bbd"),
            (0x018c, "1e54c6bc780158bd"),
            (0x01bc, "0000000000000000"),
            (0x01c8, "00d0c9bcd8cc5bbd"),
            (0x0234, "37b01b3fd1290e3f"),
            (0x023c, "e448493f42cbea3e"),
            (0x0680, "e7eafda7815a"),
            (0x0688, "c5e0243d"),
            (0x07c0, "b0d0274d815a"),
            (0x07c8, "145d39ba"),
            (0x0800, "29e288830000"),
            (0x0808, "c6446d3d"),
            (0x0840, "52749aca0000"),
            (0x0848, "50131430"),
            (0x0880, "17bd1c6d0000"),
            (0x0888, "00000000"),
            (0x0bb4, "00000000ff7f"),
            (0x0bbc, "00000000"),
            (0x0c74, "17bd1c6d0000"),
            (0x0c7c, "00000000"),
            (0x0cb4, "29e288830000"),
            (0x0cbc, "c8446d3d"),
        ]),
}

# Blade orientation in eighth-turns, original bounding box and radius.
BLADES = {
    "polyhedron-10": (0, "80903ebbc0869fbda6c194bc68cd5b3d000000b5000000000e9ca83d"),
    "polyhedron-32": (7, "00b667bd801298bda6c194bc0023a83c00000000000000004c9ca83d"),
    "polyhedron-48": (5, "c01298bd3022a8bca6c194bc000000b568b6673d000000009a9ca83d"),
    "polyhedron-66": (4, "d8cc5bbd00000000a6c194bc80983e3b80869f3d00000000be9ba83d"),
    "polyhedron-82": (3, "0023a8bc00000000a6c194bc00b6673d8012983d000000004c9ca83d"),
    "polyhedron-98": (2, "0000000080983ebba6c194bc80869f3dd8cc5b3d00000000bd9ba83d"),
    "polyhedron-114": (1, "0000000000b667bda6c194bc8012983d0023a83c000000004c9ca83d"),
    "polyhedron-130": (6, "80869fbdd8cc5bbda6c194bc0000000080993e3b00000000be9ba83d"),
}

def require(ok):
    if not ok:
        sys.exit("Unexpected transition mesh. Nothing changed.")

def bounds(points):
    box = [fn(a) for fn in (min,max) for a in zip(*points)]
    return pack("<7f", *box, max(math.hypot(*p) for p in points))

def recover(name, o):
    length, digest, fields = ORIGINAL_MESH[name]
    limit = 47761 if name == NAMES[0] else 3880
    shape = unpack_from("<3I", d, o)
    require(shape in ((44,64,29),(52,78,29)))
    added = shape[0] == 52
    size = limit + 28 + (760 if added else 0)
    raw = d[o:o+size]
    require(len(raw)==size)
    box = bytes.fromhex(BLADES[name][1])
    if added:
        require(unpack_from("<2I",raw,1608)==(44,2804))
        require(raw[-28:]==bounds(list(iter_unpack("<3f",raw[12:636]))))
        base = bytearray(pack("<3I",44,64,29)+raw[12:540]+raw[636:1148]
                         +raw[1260:1608]+pack("<2I",36,2292)
                         +raw[1616:3908]+raw[4420:-68]+box)
    else:
        base = raw
        require(base[-28:]==box)
        for pos, encoded in fields:
            value = bytes.fromhex(encoded)
            base[pos:pos+len(value)] = value
    require(len(base)==limit+28 and hashlib.sha256(base[:length]).hexdigest()==digest)
    return size, base

def cross(a,b):
    return (a.conjugate()*b).imag

def plane(header, pts):
    normal = [0.,0.,0.]
    for (x,y,z),(a,b,c) in zip(pts,pts[1:]+pts[:1]):
        normal[0] += (y-b)*(z+c)
        normal[1] += (z-c)*(x+a)
        normal[2] += (x-a)*(y+b)
    original_normal = unpack_from("<3h",header)
    length = math.copysign(math.hypot(*normal),sum(a*b for a,b in zip(normal,original_normal)))
    require(abs(length)>1e-15)
    unit = [q/length for q in normal]
    distance = sum(sum(a*b for a,b in zip(unit,pt)) for pt in pts)/4
    header[:6] = pack("<3h",*(round(q*32767) for q in unit))
    header[8:12] = pack("<f",distance)

def extend(name, base):
    # Keep every original surface. Start the extension at the original rim.
    points = list(iter_unpack("<3f",base[12:540]))
    uv = list(iter_unpack("<2f",base[540:1052]))
    angle = BLADES[name][0]*math.pi/4
    turn = complex(math.cos(angle),math.sin(angle))
    right = (2,31,32,41) if name=="polyhedron-66" else (6,31,32,37)
    left = (3,15,16,40) if name=="polyhedron-66" else (7,15,16,36)
    far = {}
    for group, offset in ((left,complex(.0029,.0771)),(right,complex(.0566,.0525))):
        delta = turn * offset * (k-1)
        for i in group:
            x,y,z = points[i]
            far[i] = len(points)
            pt = struct.unpack("<3f",pack("<3f",x+delta.real,y+delta.imag,z))
            require(pt != points[i])
            points.append(pt)

    extra, refs = bytearray(), bytearray()
    pos = 1408
    for _ in range(36):
        header = base[pos:pos+16]
        stop = pos + 16 + 12*header[6]
        row = list(iter_unpack("<4HI",base[pos+16:stop]))
        pos = stop
        hit = [j for j,c in enumerate(row) if c[0] in far]
        if not hit:
            continue
        require(len(row)==4 and len(hit) in (2,4))
        material = {bytes.fromhex("90adbd00"):262, bytes.fromhex("7042b700"):209}[bytes(header[12:])]
        refs += pack("<BI",1,material)
        if len(hit)==4:
            panel = [(far[i],*c) for i,*c in row]
        else:
            a = next(j for j in hit if (j+1)%4 in hit)
            b = (a+1)%4
            panel = [row[b],row[a]]
            for j, other in ((a,(a-1)%4),(b,(b+1)%4)):
                i,t,*attrs = row[j]
                h,r = row[other][:2]
                delta = complex(*points[far[i]][:2])-complex(*points[i][:2])
                value = complex(*uv[t])
                if {row[a][0],row[b][0]} == {15,32}:
                    # Continue the planar metal texture from the front.
                    x,y,z = [complex(*points[c[0]][:2]) for c in row[:3]]
                    l,m,n = [complex(*uv[c[1]]) for c in row[:3]]
                    det = cross(y-x,z-x)
                    require(abs(det)>1e-12)
                    value += (cross(delta,z-x)*(m-l)+cross(y-x,delta)*(n-l))/det
                else:
                    # Continue the original repeat rate along the bevels.
                    value += (value-complex(*uv[r]))*abs(delta)/math.dist(points[i],points[h])
                panel.append((far[i],len(uv),*attrs))
                uv.append((value.real,value.imag))
        plane(header,[points[c[0]] for c in panel])
        extra += header + b"".join(pack("<4HI",*c) for c in panel)

    require(len(uv)==78 and len(extra)==512 and len(refs)==40)
    return (pack("<3I",52,78,29) + base[12:540]
            + b"".join(pack("<3f",*pt) for pt in points[44:])
            + base[540:1052] + b"".join(pack("<2f",*t) for t in uv[64:])
            + base[1052:1400] + pack("<2I",44,2804) + base[1408:3700]
            + extra + base[3700:-28] + refs + bounds(points))


# Each group has 60 keys. Its track ends just before its blade mesh.
# Exact XY pairs for keys 49-60, with a digest of the full restored track.
EXIT_KEYS = {
    "polyhedron-10": (
        "9a0e6888aab5e2aa01694cbf82061a9613854fb9d9a5a83eddeb2f94cfdfcafa",
        "08903e3bc1e39d3df88f3e3bc1e39d3d08903e3bc0e39d3df88f3e3bc1e39d3d04903e3bc0e39d3d04903e3bc0e39d3d"
        "08903e3bc0e39d3d02903e3bbfe39d3dff8f3e3bc1e39d3d02903e3bc0e39d3d00903e3bc0e39d3d00903e3bc0e39d3d"),
    "polyhedron-32": (
        "051f4baf291fdbda6aaa6f1c810a17b475b395384d4e23f7290ee36c8d926731",
        "01b6673d80de563d00b6673d80de563d00b6673d80de563d00b6673d80de563d00b6673d80de563d01b6673d80de563d"
        "02b6673d80de563d00b6673d7fde563d01b6673d81de563d00b6673d80de563d01b6673d80de563d00b6673d80de563d"),
    "polyhedron-48": (
        "61b660ddae8c9ed66f2d59b05ff67aaa19aeac01352e89684f02a8773a48823f",
        "00df563d69b667bd00df563d68b667bd00df563d68b667bd00df563d6bb667bd00df563d67b667bd01df563d68b667bd"
        "01df563d69b667bd00df563d67b667bd01df563d69b667bd01df563d66b667bd01df563d67b667bd00df563d68b667bd"),
    "polyhedron-66": (
        "a4a7d84bbd96b1f845a4c6c5861c61cb8302d15ed0db283cded570848cd2f7e8",
        "18993ebb80e39dbd00993ebb80e39dbd00993ebb80e39dbd00993ebb80e39dbdf4983ebb81e39dbd00993ebb81e39dbd"
        "00993ebb80e39dbdfe983ebb7fe39dbdff983ebb80e39dbd00993ebb80e39dbd01993ebb80e39dbd00993ebb80e39dbd"),
    "polyhedron-82": (
        "96f7ea4120710882a0037aa9dabdef8b9acb730e81f7987973c76e007ace5359",
        "01b667bd80de56bd00b667bd80de56bd00b667bd80de56bd00b667bd80de56bd00b667bd80de56bd01b667bd80de56bd"
        "02b667bd80de56bd00b667bd7fde56bd01b667bd81de56bd00b667bd80de56bd01b667bd80de56bd00b667bd80de56bd"),
    "polyhedron-98": (
        "1a3c214bea2d320b6ca15250c45720e50cff37058b87a41cdbe3872431fa804b",
        "80e39dbd18993e3b80e39dbd08993e3b80e39dbd00993e3b7fe39dbd08993e3b81e39dbdf4983e3b81e39dbd00993e3b"
        "80e39dbd00993e3b80e39dbdfa983e3b80e39dbdff983e3b81e39dbdfe983e3b80e39dbd01993e3b80e39dbd00993e3b"),
    "polyhedron-114": (
        "abc0b4ec5ed41c33dd5aa967140dc117d417bf1b2b99058da8db53bc2d8307e6",
        "80de56bd01b6673d80de56bd00b6673d80de56bd00b6673d7fde56bd02b6673d80de56bd00b6673d80de56bdffb5673d"
        "80de56bd00b6673d80de56bdffb5673d81de56bd01b6673d82de56bdfeb5673d81de56bd00b6673d80de56bd00b6673d"),
    "polyhedron-130": (
        "f3d57e4ba67afcdbba342230da824e7cca1ccfd9286ef4f76be9b26c8c349998",
        "80e39d3d18993ebb80e39d3d08993ebb80e39d3d00993ebb7fe39d3d08993ebb81e39d3df4983ebb81e39d3d00993ebb"
        "80e39d3d00993ebb80e39d3dfa983ebb80e39d3dff983ebb81e39d3dfe983ebb80e39d3d01993ebb80e39d3d00993ebb"),
}

# Number of original keys to preserve per opposite pair. Each includes
# the first fully clear key in the 422 x 563 projection model, so the
# interpolated segment crossing the border keeps its original speed.
HOLD = dict(zip(NAMES, (57, 58, 55, 57, 58, 54, 55, 54)))

def extend_exit(name, mesh):
    # The group moves the blade and its trim together. Locate its keys
    # relative to the mesh so other assets may be resized independently.
    track = mesh - len(name) - 3196
    require(unpack_from("<I", d, track-4)[0] == 60)
    keys = d[track:track+60*52]
    digest, saved = EXIT_KEYS[name]
    xy = bytes.fromhex(saved)
    positions = [52*i + 36 for i in range(48, 60)]
    for j, pos in enumerate(positions):
        keys[pos:pos+8] = xy[8*j:8*j+8]
    require(hashlib.sha256(keys).hexdigest() == digest)

    # Keep the original motion until this pair clears the border.
    # Mostly linear travel limits the size of the last step on wide screens.
    hold = HOLD[name]
    for i, pos in enumerate(positions, 48):
        if travel and i >= hold:
            t = (i + 1 - hold) / (60 - hold)
            factor = 1 + travel * t * (0.7 + 0.3*t)
            x, y = unpack_from("<2f", keys, pos)
            keys[pos:pos+8] = pack("<2f", x*factor, y*factor)
        d[track+pos:track+pos+8] = keys[pos:pos+8]

edits = []
for name in NAMES:
    tag = pack("<I",len(name)) + name.encode() + b"\0"
    at = d.find(tag,start,start+600000)
    require(at >= 0)
    o = at + len(tag)
    size, base = recover(name,o)
    try:
        extend_exit(name,o)
        new = base if k==1 else extend(name,base)
    except OverflowError:
        parser.error("Reach or travel exceeds the file's numeric range. Nothing changed.")
    edits.append((o,size,new))
for o,size,new in reversed(edits):
    d[o:o+size] = new

changed = d != f.read_bytes()
if changed:
    with tempfile.NamedTemporaryFile(dir=f.parent,delete=False) as tmp:
        tmp.write(d)
    pathlib.Path(tmp.name).replace(f)
print(f"{'Updated' if changed else 'Already set, no changes to'} {f.resolve()}")
print(f"Blade reach {k:g}x | Extra travel {travel:g} | Final pivot radius {1+travel:g}x")
if k == 1:
    print("Original blade geometry and motion restored.")
elif travel == 0:
    print("Original opening motion retained.")
else:
    print("Portrait timing active. All eight blades use the selected travel.")
