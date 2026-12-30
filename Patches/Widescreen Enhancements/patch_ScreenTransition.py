r"""Extend the aperture screen transition outwards for wide screens. Edits your own common.dat.
  py patch_ScreenTransition.py "C:\path\to\Data"        (blades reach 3x as far)
  py patch_ScreenTransition.py "C:\path\to\Data" 3 1.35    (reach and extra opening travel)
  py patch_ScreenTransition.py "C:\path\to\Data" original  (restore original aperture)
Safe to run again. Original aperture values are embedded; no backup is required."""
import sys, struct, hashlib, pathlib, cmath, itertools, math
f = pathlib.Path(sys.argv[1]) / "common.dat"
size = sys.argv[2] if len(sys.argv) > 2 else "3"
k = 1.0 if size.lower() == "original" else float(size)
if not math.isfinite(k) or k < 1:
    sys.exit("Size must be at least 1.")
d = bytearray(f.read_bytes())
start = d.find(struct.pack("<I", 13) + b"wipe_eye_v1v1\0")
if start < 0:
    sys.exit("Transition model not found. Nothing changed.")
NAMES = ["polyhedron-%d" % n for n in (10, 32, 48, 66, 82, 98, 114, 130)]  # the eight blades
OFF = (0.0029, 0.0771)  # centre of the aperture, seen from the first blade, is -OFF
# outer corners of the first blade, at their original positions
ORIGINAL = {7: (0.0, 0.0), 16: (0.0, 0.0), 36: (0.0, 0.0), 15: (0.0016, -0.0008),
            6: (0.0537, -0.0246), 31: (0.0537, -0.0246), 37: (0.0537, -0.0246), 32: (0.0527, -0.0242)}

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

def blade(name):
    tag = struct.pack("<I", len(name)) + name.encode() + b"\0"
    at = d.find(tag, start)
    if at < 0 or at - start > 600000:
        sys.exit(f"{name} not found. Nothing changed.")
    o = at + len(tag)
    nv, nuv, nn = struct.unpack_from("<III", d, o)
    if (nv, nuv, nn) != (44, 64, 29):
        sys.exit(f"{name} is not the expected blade. Nothing changed.")
    return o, nv, nuv, nn

# Reconstruct only the original aperture fields in memory. Validate the rest
# of each blade before writing anything; other assets may differ or move.
source = bytearray(d)
for name in NAMES:
    o, _, _, _ = blade(name)
    length, expected_hash, fields = ORIGINAL_MESH[name]
    for offset, original_hex in fields:
        original = bytes.fromhex(original_hex)
        source[o + offset:o + offset + len(original)] = original
    if hashlib.sha256(source[o:o + length]).hexdigest() != expected_hash:
        sys.exit(f"{name}: incompatible or modified mesh. Nothing changed.")

# The eight group tracks contain 60 transforms each. Move the entire
# group (including its decoration) outward only during the last 12 keys.
travel = float(sys.argv[3]) if len(sys.argv) > 3 else 1.35
if not math.isfinite(travel) or not 0 <= travel <= 4:
    sys.exit("Opening travel must be between 0 and 4.")
TRACKS = {
    1: (3801, "9a0e6888aab5e2aa01694cbf82061a9613854fb9d9a5a83eddeb2f94cfdfcafa", "08903e3bc1e39d3df88f3e3bc1e39d3d08903e3bc0e39d3df88f3e3bc1e39d3d04903e3bc0e39d3d04903e3bc0e39d3d08903e3bc0e39d3d02903e3bbfe39d3dff8f3e3bc1e39d3d02903e3bc0e39d3d00903e3bc0e39d3d00903e3bc0e39d3d"),
    2: (413172, "051f4baf291fdbda6aaa6f1c810a17b475b395384d4e23f7290ee36c8d926731", "01b6673d80de563d00b6673d80de563d00b6673d80de563d00b6673d80de563d00b6673d80de563d01b6673d80de563d02b6673d80de563d00b6673d7fde563d01b6673d81de563d00b6673d80de563d01b6673d80de563d00b6673d80de563d"),
    4: (428752, "61b660ddae8c9ed66f2d59b05ff67aaa19aeac01352e89684f02a8773a48823f", "00df563d69b667bd00df563d68b667bd00df563d68b667bd00df563d6bb667bd00df563d67b667bd01df563d68b667bd01df563d69b667bd00df563d67b667bd01df563d69b667bd01df563d66b667bd01df563d67b667bd00df563d68b667bd"),
    5: (444231, "a4a7d84bbd96b1f845a4c6c5861c61cb8302d15ed0db283cded570848cd2f7e8", "18993ebb80e39dbd00993ebb80e39dbd00993ebb80e39dbd00993ebb80e39dbdf4983ebb81e39dbd00993ebb81e39dbd00993ebb80e39dbdfe983ebb7fe39dbdff983ebb80e39dbd00993ebb80e39dbd01993ebb80e39dbd00993ebb80e39dbd"),
    6: (460000, "96f7ea4120710882a0037aa9dabdef8b9acb730e81f7987973c76e007ace5359", "01b667bd80de56bd00b667bd80de56bd00b667bd80de56bd00b667bd80de56bd00b667bd80de56bd01b667bd80de56bd02b667bd80de56bd00b667bd7fde56bd01b667bd81de56bd00b667bd80de56bd01b667bd80de56bd00b667bd80de56bd"),
    7: (475580, "1a3c214bea2d320b6ca15250c45720e50cff37058b87a41cdbe3872431fa804b", "80e39dbd18993e3b80e39dbd08993e3b80e39dbd00993e3b7fe39dbd08993e3b81e39dbdf4983e3b81e39dbd00993e3b80e39dbd00993e3b80e39dbdfa983e3b80e39dbdff983e3b81e39dbdfe983e3b80e39dbd01993e3b80e39dbd00993e3b"),
    8: (491261, "abc0b4ec5ed41c33dd5aa967140dc117d417bf1b2b99058da8db53bc2d8307e6", "80de56bd01b6673d80de56bd00b6673d80de56bd00b6673d7fde56bd02b6673d80de56bd00b6673d80de56bdffb5673d80de56bd00b6673d80de56bdffb5673d81de56bd01b6673d82de56bdfeb5673d81de56bd00b6673d80de56bd00b6673d"),
    3: (506698, "f3d57e4ba67afcdbba342230da824e7cca1ccfd9286ef4f76be9b26c8c349998", "80e39d3d18993ebb80e39d3d08993ebb80e39d3d00993ebb7fe39d3d08993ebb81e39d3df4983ebb81e39d3d00993ebb80e39d3d00993ebb80e39d3dfa983ebb80e39d3dff983ebb81e39d3dfe983ebb80e39d3d01993ebb80e39d3d00993ebb"),
}
for number, (offset, digest, saved) in TRACKS.items():
    p = start + offset
    if d[p-287:p-280] != f"{number}_group".encode():
        sys.exit("Unexpected aperture group. Nothing changed.")
    original = bytes.fromhex(saved)
    for j in range(12):
        pos = p + (48+j)*52 + 36
        d[pos:pos+8] = original[j*8:j*8+8]
    if hashlib.sha256(d[p:p+60*52]).hexdigest() != digest:
        sys.exit("Unknown aperture animation. Nothing changed.")
    if k != 1 and travel:
        for j in range(12):
            pos = p + (48+j)*52 + 36
            x, y = struct.unpack_from("<2f", d, pos)
            factor = 1 + travel * ((j+1)/12)**2
            struct.pack_into("<2f", d, pos, x*factor, y*factor)

# Restore exact bytes rather than recomputing floats at 1x.
if k == 1:
    for name in NAMES:
        o, _, _, _ = blade(name)
        _, _, fields = ORIGINAL_MESH[name]
        for offset, original_hex in fields:
            original = bytes.fromhex(original_hex)
            d[o + offset:o + offset + len(original)] = original
    f.write_bytes(d)
    print("Original aperture restored.")
    sys.exit(0)

def points(o):
    return [complex(*struct.unpack_from("<2f", source, o + 12 + 12 * i)) for i in range(44)]

first = points(blade(NAMES[0])[0])
RIM = {i: complex(*xy) for i, xy in ORIGINAL.items()}
for name in NAMES:
    o, nv, nuv, nn = blade(name)
    V = o + 12
    # Restore original UVs so repeated runs never accumulate changes.
    UV = V + 12 * nv
    d[UV:UV + 8 * nuv] = source[UV:UV + 8 * nuv]
    mine = points(o)
    # each blade is the first one turned in 45 degree steps (and sometimes shifted)
    best = (0, 1, 0)
    for step in range(8):
        turn = cmath.exp(1j * cmath.pi / 4 * step)
        for anchor in mine:
            shift = anchor - turn * first[14]
            hits = sum(min(abs(turn * a + shift - b) for b in mine) < 0.0012 for a in first)
            if hits > best[0]:
                best = (hits, turn, shift)
    hits, turn, shift = best
    if hits < 40:
        sys.exit(f"{name} does not match the first blade. Nothing changed.")
    changed = set()
    for i, v in enumerate(mine):
        back = (v - shift) / turn  # where this corner is on the first blade
        for j, rim in RIM.items():
            if abs(back - rim) < (0.0004 if rim else 0.0006):
                base = 0j if j in (7, 16, 36, 15) else RIM[31]
                new = v + turn * (base + complex(*OFF)) * (k - 1)
                struct.pack_into("<2f", d, V + 12 * i, new.real, new.imag)
                changed.add(i)
                break
    if len(changed) < 6:
        sys.exit(f"{name}: outer corners not found. Nothing changed.")
    pts = [struct.unpack_from("<3f", d, V + 12 * i) for i in range(nv)]
    p = V + 12 * nv + 8 * nuv + 12 * nn
    nf = struct.unpack_from("<I", d, p)[0]
    p += 8
    uv_updates = {}
    faces = []
    for _ in range(nf):  # refresh the culling planes of faces that changed
        count = d[p + 6]
        ix = [struct.unpack_from("<H", d, p + 16 + 12 * j)[0] for j in range(count)]
        # Each face corner stores its vertex index followed by its UV index.
        corners = [struct.unpack_from("<2H", source, p + 16 + 12 * j) for j in range(count)]
        old = struct.unpack_from("<3h", source, p)
        front = old in ((0, 0, 32767), (0, 0, 32766))
        faces.append((front, corners))

        # Extend the original planar texture mapping along with the front face.
        if k != 1 and front and set(ix) & changed:
            def determinant(triangle):
                a, b, c = [mine[i] for i, _ in triangle]
                ab, ac = b - a, c - a
                return ab.real * ac.imag - ab.imag * ac.real

            # Use the least degenerate triangle as the original UV basis.
            triangle = max(itertools.combinations(corners, 3),
                           key=lambda tri: abs(determinant(tri)))
            det = determinant(triangle)
            if abs(det) < 1e-12:
                sys.exit(f"{name}: degenerate UV basis. Nothing changed.")
            a, b, c = [mine[i] for i, _ in triangle]
            ua, ub, uc = [complex(*struct.unpack_from("<2f", source, UV + 8 * j))
                          for _, j in triangle]
            ab, ac = b - a, c - a
            for i, j in corners:
                if i not in changed:
                    continue
                delta = complex(*pts[i][:2]) - mine[i]
                s = (delta.real * ac.imag - delta.imag * ac.real) / det
                t = (ab.real * delta.imag - ab.imag * delta.real) / det
                original_uv = complex(*struct.unpack_from("<2f", source, UV + 8 * j))
                new_uv = original_uv + s * (ub - ua) + t * (uc - ua)
                if j in uv_updates and abs(uv_updates[j] - new_uv) > 1e-5:
                    sys.exit(f"{name}: conflicting UV updates. Nothing changed.")
                uv_updates[j] = new_uv

        # Restore original planes before recalculating them.
        d[p:p + 6] = source[p:p + 6]
        d[p + 8:p + 12] = source[p + 8:p + 12]
        if k != 1 and set(ix) & changed:
            new = [0.0, 0.0, 0.0]
            for i, j in zip(ix, ix[1:] + ix[:1]):
                (x1, y1, z1), (x2, y2, z2) = pts[i], pts[j]
                new[0] += (y1 - y2) * (z1 + z2)
                new[1] += (z1 - z2) * (x1 + x2)
                new[2] += (x1 - x2) * (y1 + y2)
            length = sum(v * v for v in new) ** 0.5
            if length > 1e-9:
                sign = 1 if sum(a * b for a, b in zip(new, old)) > 0 else -1
                new = [sign * v / length for v in new]
                struct.pack_into("<3h", d, p, *(round(v * 32767) for v in new))
                struct.pack_into("<f", d, p + 8, sum(a * b for i in ix for a, b in zip(new, pts[i])) / count)
        p += 16 + 12 * count
    # Do not change UVs shared with stationary vertices or other surfaces.
    for front, corners in faces:
        for i, j in corners:
            if j in uv_updates and (i not in changed or not front):
                sys.exit(f"{name}: UV shared with another surface. Nothing changed.")
    for j, uv in uv_updates.items():
        struct.pack_into("<2f", d, UV + 8 * j, uv.real, uv.imag)
f.write_bytes(d)
print(f"All eight transition blades set to {k:g}x reach.")
