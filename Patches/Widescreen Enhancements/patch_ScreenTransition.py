r"""Extend the screen transition with a smooth opening.
  py patch_ScreenTransition.py "C:\path\to\Data"             (3x reach, 1 extra travel)
  py patch_ScreenTransition.py "C:\path\to\Data" 3 0.6      (3x reach, 0.6 extra travel)
  py patch_ScreenTransition.py "C:\path\to\Data" 3 0        (3x reach, stock motion)
  py patch_ScreenTransition.py "C:\path\to\Data" original   (restore geometry and motion)

The extensions follow the last edge of each blade and curve around the iris.
All eight blades gain extra travel gradually over opening keys 53-60.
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
# SHA-256 of each unmodified blade mesh.
MESH_DIGESTS = {
    "polyhedron-10": "e502bd41ef1859e978a4a2c54c1a52b4e9699a4777dfbe960fae28d1de67a915",
    "polyhedron-32": "ff3ab615175f60e346fb0651f80487d45249b086fb2efa8d4007ef0ca32d31aa",
    "polyhedron-48": "186769b649b30b9f54438342896d9023117340af1e3d780d7f4ebac76711a001",
    "polyhedron-66": "5b16de47d8b1066bc4343f13b351f3981b2794b175fd96ddd87ed951bae110f1",
    "polyhedron-82": "24b2a353e6d4d5246cb5ecc3ab027130761fe7cc793b17da248fe880d872f7db",
    "polyhedron-98": "f95c5c00aee569003792c06503eef20c779fda9318a84d453ca15f1d67d0d4af",
    "polyhedron-114": "c5b5c43e50bbeba7102c10ed22b8056b2ec5067b456bcbec97a1fa13ee8009c7",
    "polyhedron-130": "0b67aea74c844a02a65d449159dc108034d9b437c25b79dd268e94c120bfc7ce",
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
    limit = 47761 if name == NAMES[0] else 3880
    vertices, textures, normals = unpack_from("<3I", d, o)
    rings = (vertices-44)//8
    require(0 <= rings <= 5 and (vertices,textures,normals)==(44+8*rings,64+14*rings,29))
    # Each ring adds eight points, fourteen UVs and seven quads.
    # The extension has one end cap. Each face has a five-byte material ref.
    faces = 7*rings + int(bool(rings))
    size = limit + 28 + 208*rings + 69*faces
    raw = d[o:o+size]
    require(len(raw)==size)
    box = bytes.fromhex(BLADES[name][1])
    if rings:
        tex = 540 + 96*rings
        norm = tex + 512 + 112*rings
        table = norm + 348
        first = table + 8
        end = first + 2292
        require(unpack_from("<2I",raw,table)==(36+faces,2292+64*faces))
        require(raw[-28:]==bounds(list(iter_unpack("<3f",raw[12:tex]))))
        base = bytearray(pack("<3I",44,64,29)+raw[12:540]+raw[tex:tex+512]
                         +raw[norm:table]+pack("<2I",36,2292)
                         +raw[first:end]+raw[end+64*faces:-28-5*faces]+box)
    else:
        base = raw
        require(base[-28:]==box)
    require(len(base)==limit+28 and hashlib.sha256(base[:3700]).hexdigest()==MESH_DIGESTS[name])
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

def extend(name, base, ref_mesh):
    # Keep every original surface. Start the extension at the original rim.
    points = list(iter_unpack("<3f",base[12:540]))
    uv = list(iter_unpack("<2f",base[540:1052]))
    right = (2,31,32,41) if name=="polyhedron-66" else (6,31,32,37)
    left = (3,15,16,40) if name=="polyhedron-66" else (7,15,16,36)
    # Work in the closed iris frame. Use one seam and its 45-degree
    # copy so adjacent blades stay together even at large reach.
    # Read the same reference blade for every seam to avoid magnifying
    # small differences in the exported vertices as the radius grows.
    # Closed pivot of the reference blade at key 49.
    pivot = complex(*unpack_from("<2f",bytes.fromhex("08903e3bc1e39d3d")))
    edge = complex(*unpack_from("<2f",ref_mesh,12+16*12))
    rim = pivot + edge
    tangent = edge - complex(*unpack_from("<2f",ref_mesh,12+17*12))
    slope = tangent/rim
    bend = math.atan2(slope.imag,slope.real)
    turn = BLADES[name][0]*math.pi/4
    orientation = complex(math.cos(turn),math.sin(turn))
    eighth = complex(1,-1)/math.sqrt(2)
    # Equal radius ratios and equal turns form a faceted spiral. Solve
    # for the turn that makes the first chord collinear with the last
    # stock edge. Continue the final heading past 3x to avoid curling back.
    rings = min(5, math.ceil(5*math.log(k,3)))
    ratio = min(k,3)**(1/rings)
    step = bend - math.asin(math.sin(bend)/ratio)
    layers = [{i:i for i in left+right}]
    for n in range(1,rings+1):
        angle = n*step
        rotation = complex(math.cos(angle),math.sin(angle))
        tip = rim*rotation*ratio**n
        if n == rings and k > 3:
            heading = tangent/abs(tangent)*rotation
            along = (tip.conjugate()*heading).real
            tip += heading*(math.hypot(along,abs(rim)*math.sqrt((k-3)*(k+3)))-along)
        shift = (tip-rim)*orientation
        far = {}
        for group,origin,delta in ((left,16,shift),(right,31,shift*eighth)):
            centre = complex(*points[origin][:2])
            for i in group:
                x,y,z = points[i]
                xy = centre + delta + (complex(x,y)-centre)*rotation
                far[i] = len(points)
                pt = struct.unpack("<3f",pack("<3f",xy.real,xy.imag,z))
                require(pt != points[layers[-1][i]])
                points.append(pt)
        layers.append(far)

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
        previous = row.copy()
        for near,far in zip(layers,layers[1:]):
            if len(hit)==4 and far is not layers[-1]:
                continue
            refs += pack("<BI",1,material)
            if len(hit)==4:
                panel = [(far[i],*c) for i,*c in row]
            else:
                a = next(j for j in hit if (j+1)%4 in hit)
                b = (a+1)%4
                panel = [previous[b],previous[a]]
                for j, other in ((a,(a-1)%4),(b,(b+1)%4)):
                    i,t,*attrs = row[j]
                    h,r = row[other][:2]
                    delta = complex(*points[far[i]][:2])-complex(*points[near[i]][:2])
                    value = complex(*uv[previous[j][1]])
                    if {row[a][0],row[b][0]} == {15,32}:
                        # Continue the planar metal texture from the front.
                        x,y,z = [complex(*points[c[0]][:2]) for c in row[:3]]
                        l,m,n = [complex(*uv[c[1]]) for c in row[:3]]
                        det = cross(y-x,z-x)
                        require(abs(det)>1e-12)
                        value += (cross(delta,z-x)*(m-l)+cross(y-x,delta)*(n-l))/det
                    else:
                        # Continue the original repeat rate along the bevels.
                        value += (complex(*uv[t])-complex(*uv[r]))*abs(delta)/math.dist(points[i],points[h])
                    panel.append((far[i],len(uv),*attrs))
                    uv.append((value.real,value.imag))
                previous[a],previous[b] = panel[2:]
            plane(header,[points[c[0]] for c in panel])
            extra += header + b"".join(pack("<4HI",*c) for c in panel)

    faces = 7*rings+1
    require(len(uv)==64+14*rings and len(extra)==64*faces and len(refs)==5*faces)
    return (pack("<3I",len(points),len(uv),29) + base[12:540]
            + b"".join(pack("<3f",*pt) for pt in points[44:])
            + base[540:1052] + b"".join(pack("<2f",*t) for t in uv[64:])
            + base[1052:1400] + pack("<2I",36+faces,2292+len(extra)) + base[1408:3700]
            + extra + base[3700:-28] + refs + bounds(points))


# Each group has 60 keys. Its track ends just before its blade mesh.
# Original positions for opening keys 53-60 and digests of the restored tracks.
OPENING_KEYS = 8
EXIT_KEYS = {
    "polyhedron-10": (
        "9a0e6888aab5e2aa01694cbf82061a9613854fb9d9a5a83eddeb2f94cfdfcafa",
        "04903e3bc0e39d3d04903e3bc0e39d3d08903e3bc0e39d3d02903e3bbfe39d3dff8f3e3bc1e39d3d02903e3bc0e39d3d00903e3bc0e39d3d00903e3bc0e39d3d"),
    "polyhedron-32": (
        "051f4baf291fdbda6aaa6f1c810a17b475b395384d4e23f7290ee36c8d926731",
        "00b6673d80de563d01b6673d80de563d02b6673d80de563d00b6673d7fde563d01b6673d81de563d00b6673d80de563d01b6673d80de563d00b6673d80de563d"),
    "polyhedron-48": (
        "61b660ddae8c9ed66f2d59b05ff67aaa19aeac01352e89684f02a8773a48823f",
        "00df563d67b667bd01df563d68b667bd01df563d69b667bd00df563d67b667bd01df563d69b667bd01df563d66b667bd01df563d67b667bd00df563d68b667bd"),
    "polyhedron-66": (
        "a4a7d84bbd96b1f845a4c6c5861c61cb8302d15ed0db283cded570848cd2f7e8",
        "f4983ebb81e39dbd00993ebb81e39dbd00993ebb80e39dbdfe983ebb7fe39dbdff983ebb80e39dbd00993ebb80e39dbd01993ebb80e39dbd00993ebb80e39dbd"),
    "polyhedron-82": (
        "96f7ea4120710882a0037aa9dabdef8b9acb730e81f7987973c76e007ace5359",
        "00b667bd80de56bd01b667bd80de56bd02b667bd80de56bd00b667bd7fde56bd01b667bd81de56bd00b667bd80de56bd01b667bd80de56bd00b667bd80de56bd"),
    "polyhedron-98": (
        "1a3c214bea2d320b6ca15250c45720e50cff37058b87a41cdbe3872431fa804b",
        "81e39dbdf4983e3b81e39dbd00993e3b80e39dbd00993e3b80e39dbdfa983e3b80e39dbdff983e3b81e39dbdfe983e3b80e39dbd01993e3b80e39dbd00993e3b"),
    "polyhedron-114": (
        "abc0b4ec5ed41c33dd5aa967140dc117d417bf1b2b99058da8db53bc2d8307e6",
        "80de56bd00b6673d80de56bdffb5673d80de56bd00b6673d80de56bdffb5673d81de56bd01b6673d82de56bdfeb5673d81de56bd00b6673d80de56bd00b6673d"),
    "polyhedron-130": (
        "f3d57e4ba67afcdbba342230da824e7cca1ccfd9286ef4f76be9b26c8c349998",
        "81e39d3df4983ebb81e39d3d00993ebb80e39d3d00993ebb80e39d3dfa983ebb80e39d3dff983ebb81e39d3dfe983ebb80e39d3d01993ebb80e39d3d00993ebb"),
}

def extend_exit(name, mesh):
    # The group moves the blade and its trim together. Locate its keys
    # relative to the mesh so other assets may be resized independently.
    track = mesh - len(name) - 3196
    require(unpack_from("<I", d, track-4)[0] == 60)
    keys = d[track:track+60*52]
    digest, saved = EXIT_KEYS[name]
    xy = bytes.fromhex(saved)
    positions = [52*i + 36 for i in range(60 - OPENING_KEYS, 60)]
    for j, pos in enumerate(positions):
        keys[pos:pos+8] = xy[8*j:8*j+8]
    require(hashlib.sha256(keys).hexdigest() == digest)

    # Apply the same quadratic acceleration to all blades over the final eight keys.
    for step, pos in enumerate(positions, 1):
        if travel:
            t = step / OPENING_KEYS
            factor = 1 + travel * t**2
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
        if name == NAMES[0]:
            reference = base
        new = base if k==1 else extend(name,base,reference)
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
    print(f"All eight blades accelerate over the final {OPENING_KEYS} opening keys.")
