r"""High Seas right island distance to fix clipping issue.
  py patch_high_seas_island.py "C:\path\to\Data"             (80 percent distance)
  py patch_high_seas_island.py "C:\path\to\Data" 60          (move closer)
  py patch_high_seas_island.py "C:\path\to\Data" original    (stock island geometry and texture)
"""
import base64, hashlib, pathlib, sys, zlib, struct
f = pathlib.Path(sys.argv[1]) / "level1.dat"
size = sys.argv[2] if len(sys.argv) > 2 else "80"
try:
    scale = 1 if size.lower() in ("original", "restore") else float(size)/100
except ValueError:
    sys.exit("Use a distance percentage or original.")
if not .5 <= scale <= 1:
    sys.exit("Use 50 to 100 percent. Nothing changed.")

original = zlib.decompress(base64.b85decode(
    "c-muNpfUJQTQF+=sQIJjkD5Pf{;2t*=8u{`YW}GCqvnqk^Z&l4rTPDUT<N2o`M+MAS)Q&;EA#(8-&PxBAizi?^M79H"
    "v=?Pzq*ed!`_Wuw7TWb6zaNShW29aG^y97=QQGx?e?466D@c?6^}j!#pFg^}rObqj7X5c%dS5@GJU7usgqa581HT?`"
    "tqn4f<>z8&qTcw!@27V@{`>Xj@grcURM<h%I~B(_{#<O%UUY6tOI}V6dZ<vt{C{_=<#~;RZN#~`FhYe2=Kp)rtI5Q`"
    "#KJ_I@t?nsCmXTQY<%hO$8+sQtkfO9`upSEyC45RA@k|>o=H(ktQ3!r{rmg(AC&py&5eEYTUwS}`1t+RnVD&hiky^="
    "zy14sd;j_^7eD?5rNn!y8WNn;#l&=?`)1aMs&O%qGrsrd&p!m`>&2OA&c+rollEMD_~3Aru?Qpya>^=+u#qx;_y<uN"
    "fBXvM`~%zZ_szycpeq>}ITamavopP=naCZV{0VXT=Lbg@Pn^H++O>lRuRVNtZBMroA5;Mo8z(0V`Qx9TfewFpY4d~}"
    "FKrohr|4)`*VydrSVws_Dvhr`x_f9rO{9e!52*ZLVr69lxtEQJYU8(^nQj`wY>YG;AC~53Vi*Mj2JGue1SA%;qv}W1"
    "4<q$INmBpgRy7Ig|6WK`WFcPt-|d>fQkiJ=-<BzW@;g!Lf85=%C{BQZu=;=RfB*dO?ogr<H>`%ltN!0fx7s9Ya}lKS"
    "2cP<X*Q^=PD;})s|NZ>=@Bi;7t1K|9se07*{Pp+${(n2%7ZJ5;Uxf}Amh!L;9JJs60h<~Bp48|{yY(#15CYavoV?hp"
    "!0LbBA8am<>FMoT)?)*%f?4p^l~I#{tt$owMn-}SX9!?prfvD(zaIy{5hp`K{O@I~;%~w^F~$Er*=x$cfGYlP|JEsf"
    "+@OfukJLN<_kArtEZp{k`2VgoZa5IB6R(Mg%2`u<t=#>9c?T^O;EL?S_mKdS3kb7+^+4J0FZS6o-2eCQ>g@#!^g(9&"
    "D5=65tPkFU0Yo7%2V5_hR3C55!0`V2_XCTAF7*KbNX})^"
))
d = bytearray(f.read_bytes())
tag = b"polyhedron-1012\0"
start = d.find(tag) + 294
end = start + 87382
if d.count(tag) != 1 or end > len(d) or b"s_mount_plate_v1" not in d[end:end+512]:
    sys.exit("High Seas island texture not found. Nothing changed.")

# Only the first 96 columns of opacity and their smaller mip levels can change.
levels = []
p = start
for level in range(7):
    w, h = 256 >> level, 64 >> level
    levels.append((p, w, h))
    for y in range(h):
        n = (96 * w + 255) // 256
        a = p + 4*w*y + 3
        d[a:a+4*n:4] = original[:n]
        original = original[n:]
    p += 4*w*h
if hashlib.sha256(d[start:end]).hexdigest() != "38336e4436762c9caa4ea1bbfeae06114d1c62d81af9635e3ad44eddaf78d333":
    sys.exit("Unexpected island texture. Nothing changed.")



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
    sys.exit("Unexpected mountain data. Nothing changed.")

if scale != 1:
    for mesh, bounds, matrix, plane in [(369482, 457280, 457336, 369646), (458053, 458254, 458318, 458193)]:
        # Scale about the viewing origin to keep the angular size of the island.
        for offset in [mesh+12+i*4 for i in range(12)] + [bounds+i*4 for i in range(7)] + [matrix+12,matrix+28,matrix+44,plane]:
            value, = struct.unpack_from("<f", d, offset)
            struct.pack_into("<f", d, offset, value*scale)
        # Avoid sampling the transparent guard column at the shared peak.
        for uv in (1,4):
            struct.pack_into("<f", d, mesh+60+8*uv, 2.5/256)
f.write_bytes(d)
print(f"High Seas right island distance set to {scale:.0%}.")
