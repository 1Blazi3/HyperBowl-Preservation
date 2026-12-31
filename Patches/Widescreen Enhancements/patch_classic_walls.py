r"""Extend Classic's rear brick walls and roof trim for wide screens. Edits your own level3.dat.
  py patch_classic_walls.py "C:\path\to\Data"           (2.25x outer wall runs)
  py patch_classic_walls.py "C:\path\to\Data" 2         (double the outer runs)
  py patch_classic_walls.py "C:\path\to\Data" original  (restore the original walls)
The original fields are embedded. No backup is required."""
import sys, struct, pathlib, base64, zlib, math, hashlib, tempfile

f = pathlib.Path(sys.argv[1]) / "level3.dat"
size = sys.argv[2] if len(sys.argv) > 2 else "2.25"
try:
    k = 1.0 if size.lower() in ("original", "restore") else float(size)
except ValueError:
    sys.exit("Use a number or original. Nothing changed.")
# At 3x the lower right wall would reach past the player.
if not math.isfinite(k) or not 1 <= k <= 2.5:
    sys.exit("Outer wall scale must be between 1 and 2.5. Nothing changed.")

# Mesh length, bounds offset, SHA-256 of the original geometry and bounds,
# then compressed (relative offset, byte count, original bytes) entries.
# Textures between the mesh and bounds are deliberately excluded.
ORIGINAL = {

    225: (512, 532, "c16c3c8545775ec1b93c0a5d973100d739e976ff1b87ef0f77e5b32ac2f62f67",
        'c-m88U|`_cuv+G@@53ohQyxej_J9d2;&lTH<bVX$0R>Vw9&rQ-EC33yFfb@Mu7EKPz!(gS3=C|hmJAH_MI1mTOYB<z!w'
        'm?r4v<(pP)vl0fk9>i)Jz`N`G+rTN_B#{;5Pp<X8<F|Ezk'
    ),
    229: (980, 1030, "f6409468cfe366d9042898c49507145aa7cb66d2203225b8de62b26487f3a413",
        'c-qThU|`_c@<RG>Xv<8ePkSW}SAYbz0tMdkPXr6JfCTDNWWfTzmPj9-022Ud0SP<-3b4Ep^xXdj#CQc{d;u{Ovc32Jfi'
        'XfD85r0&`WP4-tzv*o7R`BGPFFx;3=IG485r(>#6aeWFagDkk25g%_R0X6EUSY9okN(w>KGds7-B$TBK#8%O#z9mwP0X'
        '4Tr>wHrvBIWFdGX4gAB-FxqK6ywtbv`Smk}D6U<+sx0g8s0D>n;Jp'
    ),
    253: (512, 88100, "c6ee0c969b3fc425e953f936d8816b2c4b8570cc062d296b62456d11b24bb1d1",
        'c-m88U|`@8IdkFAo6O^mzfSZydB6l17+SW21ad$E0ziRhna2-;1Qq}VSQr=<IIMs%4!{@;j0_BHrj`s0^+g;&Cd=Eoos'
        'JC%u@0D+N(3W=j0n_BmabigHl^Hlg1Nv_QOFqp5y>-i'
    ),
    188: (4540, 4765, "fa46baff3d63e929835918afe4ac9726c3baabd3ff035db92f39fc9df72ffd99",
        'c-lqLJxGE<9LMo14^gwUC<-zPiYObTFqEDr$~%R^L5v!LUJyZ&goJ2`CkwKvH-je2DSDyFA<{}HJX^xC!HB>hXv-yPDe'
        'Qm3liQaMe{Q(n2tr8v<`ZeRGfzGqMHZ34=uDO%#{mTe+7XNp_kzIMDgZobD^;A0k=7jxo8vJ5YNi)!O7c|bWpNI!MH9_'
        'luG$=RMusZ^iYF#|Gaa(EPaBz@Lvuqv4H}gsG0?{h9BRL;^wvE_esdPq#UXwqP=zBxOxFT4bJ&lHRNa;&+15ceT!wrJu'
        'mT~BP<~h|hbTutjzc-Ja!4wKl=u2g>GC}ciKEBeG{tS)k5F<X!);GBM1IPK)nEr;B7}0HWOi;k%@C2)|94?-1-MI<EyH'
        'bD4exOi3QOzGCaeMTo^Ge5Dlq-sw-}oWL*nN~CrfF;wr|Wmo!$&2ez454pK37IRk6kA!!=;RtpF2sU|We7&F7pQ63?8k'
        'Fi8(Knm}m6ABMys%Q}nIA!P8^tH>m5vEkWe{0sT|e5h#Zfc^pJXOrF'
    ),
    198: (980, 1030, "8ecd80f6e0729d26189fcee7ba3450633510c18cb39fa38f811d53eac40b5888",
        'c-qThU|`_cU+w0c@$s3{%rw)(6(E7<+HTH`)%Tnf7n>Yz0SQd12>}aaKlM610VV*_0up!v6kwV2W3&Am5F=~nX8SK71`'
        'pqU`#&&72qOanTYh!`Q-^B|kjc{S+2eEtB*wt-zn+2N4oD1So(L0A?6n62!})14Kqd?K^M2<LCa^lj1_p*0kQmS*ho*q'
        'U`gSx(gr?5{iKQ!NA7*1=V34U0^>zZe^y>NPhhdHcdE@o5rOp78eM|W'
    ),
    261: (4204, 4429, "23969a2dc774071cf6bbcdb5451bbeef21caa9eedf76c50d0802d6d3bb3c047b",
        'c-lqLODIH99LMp46Jjumngz1)7_O8qC5D;56fqG-ql6+ele=QZqeh8^@=lYK8A(!@G>e-@sC#e7!qP$>TQ=jdxFsRZUt'
        'M<JKArxH^Q$3*=vu8yu(4SM*NaA2(4gM>XhFC}nCtX`Q%SPa8w(*bf<YslhhT<LPT8#hCqfTQf_fj8xf~mW5bT%3@EKu'
        'Jya6}RNCt+L5ir|L3hf^NJ;LeMBzUKuWbvaJ(hx#@^Kd+rC;P`ukc;qq?t?B@qUGwV0C<EwaS1Ng9xPpsTrg|U(^v%vG'
        '>Q;P$e3BDMY$G&7Je-*wcuh1i9XX$d-ooBmbA@R4FXz=i;#mFH`?p%4g~*A)GUl<`!yBqn;94T_l{>tb$2@;{F@t1#d~'
        'OFFP@1ygNU|%QVm=jGrjay9%$!T(qdDpEW|ULJ>v7TyWK45XsKTc>X<bgey8{LiY#f7!y|<gn9c0p$Ei-0C9M>;B`%3s'
        '?LHwk7tfNG+`LQHWJ1zla8<FhEta!76#PP5ABSpkp2H6!wVU$'
    ),
    205: (4540, 4765, "135006f2b03655035b2f5f6334b2458ecbc64f29f470fe9a73a5c328151817ab",
        'c-r$|U|`_6dAh*aonOy6@oDVg2{3_U@e*Kx8z6zNSMr^GjxaeNt&cgZzz7rwSI>1`rf}P7^1O({86bf~w@l~q>l>YX8G'
        ';XQ013F>NOqn-rQ2znlJ{X2CXgB2DbBZ2yPc-wdLI@52?$nYI&WIB(Mj7o_^=E}fIT|b`N_vyPK7Tc4r_n}mU0w0zgff'
        'Ny!ceiVH1!*=l=rdL=OpPdxN;c4lsdd-*v$PEX)iHEDQ_}9C%<18yF)8#+U<RoPjZFI2ah%B!#|LpM2T^WU`oxRygkgi'
        'G^e`FzoO+0uqzeo8a^ZA;!W96q5#u*#H@Ap<po=keHkP1g9EKxVjdQSQt><9)#Etkk|{5c_6W8Z#i2mrC7LtVqW>Yhik'
        'ZjVqf-|SX#xk0GTXTRkIH7;Q@+$+hw4^m~sTjWO<m_eE1J9P>f~gap_BGEPOz*Uk`c?+wcR$nzplXF=e^{nJkg^GY{7Y'
        '0L47FGcbf^wg8zdHCyH%o-4$_Aft3;jni3RT<m>0|1c;BL9q{tsO+74oB_3Toy!'
    ),
    215: (620, 650, "d200979a3f4f71a9925ef61c16a2954173ca63a22516a6c6adccd27de5909eb4",
        'c-pgJU|`^B+mP?P|EHew3ZaO@9x#Ep8(Lt25RkzAT@%3qv5zJkPJju3w15O!fC4Pi)2`U}z!-Bt45JBu?bpB<Z-5N8Js'
        'AuPlRdwH#OiMKJLNC}#TXd=*E2Ab0GTX@faa|MiA@JOV(PRlAhCJBPCCDVsAFniVE6(Oi@l+BSceHHmb;CCVNZq$6UYw'
        'lxre)e3>o&D2b@4Iz0z^$FvyXIp#Ivw?4dIN?(0rZ'
    ),
    257: (4204, 4429, "ea78708744c238db544008649774a3c4049213bf866db51f85a5f07bd93cde2d",
        'c-lqLPbh<N9LMn=e$Btha1eG-lBq`=p7JMT-yF8GlRXz{9E8W799Sadpq1nNYt5fIIbcf;D@<v74umBs5{e54k;`oUq<'
        'p{X;r8y;uivkJ9}8nl@348{smu;nvz0KdLG0wyOmIcu?V5-8yArddvKmTL5IVRAd|kCs!)7z|6AZ!>v<@)UR3X6@ff5^'
        'q_-mW$_Pc<mA_z-kFk!Q)`k`Sk5S*@0!RaAWx4zoJNDy{<VC|wV>YHo=6G7qtpOuTvXWvyI66}Y(uxj`;clVi~MT6dhb'
        '|BzsjPb>VnHIekjan#LENc<dLP%#!SCpR|KY9=``DLR73YlGIY{%jvOWXt?_-`SyH?(Im>DS_9y4wH<8Gq+QOkRMd{F{'
        'p`N%xUGzGS-Vi$i2~Spp#oExs?-H#kI0-g#LVRkG0%;Tls)j|-Ex&G{oiJsRIVEIIEDVe)(DNaQ&OZE{<el`6+Ed8>OP'
        'BIKf3w;7XU5tHv-e?)9~j2Wv&R#YEu;VXBj^o6uO4Q2Hl!w=L&q|p'
    ),
}

d = bytearray(f.read_bytes())
offsets = {}
for n, (length, bounds, digest, encoded) in ORIGINAL.items():
    name = f"polyhedron-{n}".encode()
    tag = struct.pack("<I", len(name)) + name + b"\0"
    if d.count(tag) != 1:
        sys.exit(f"Expected one {name.decode()}. Nothing changed.")
    o = offsets[n] = d.index(tag) + len(tag)
    if o + bounds + 28 > len(d):
        sys.exit("Incomplete Classic data. Nothing changed.")
    raw = zlib.decompress(base64.b85decode(encoded))
    i = 0
    while i < len(raw):
        rel, count = struct.unpack_from("<IB", raw, i)
        i += 5
        d[o + rel:o + rel + count] = raw[i:i + count]
        i += count
    if hashlib.sha256(d[o:o + length] + d[o + bounds:o + bounds + 28]).hexdigest() != digest:
        sys.exit(f"Unexpected geometry in {name.decode()}. Nothing changed.")

def point(o, i):
    return struct.unpack_from("<3f", d, o + 12 + 12 * i)

def update_plane(p, pts):
    old = struct.unpack_from("<3h", d, p)
    normal = [0., 0., 0.]
    for (x, y, z), (a, b, c) in zip(pts, pts[1:] + pts[:1]):
        normal[0] += (y - b) * (z + c)
        normal[1] += (z - c) * (x + a)
        normal[2] += (x - a) * (y + b)
    length = math.hypot(*normal)
    if length > 1e-9:
        sign = 1 if sum(a*b for a, b in zip(normal, old)) > 0 else -1
        normal = [sign * v / length for v in normal]
        struct.pack_into("<3h", d, p, *(round(v * 32767) for v in normal))
        distance = sum(a*b for pt in pts for a, b in zip(normal, pt)) / len(pts)
        struct.pack_into("<f", d, p + 8, distance)

def extend(n, start, end, dx, dz):
    o = offsets[n]
    nv, nu, nn = struct.unpack_from("<III", d, o)
    if nv == 9:
        moved = {2, 5, 8}
    elif nv == 56:
        moved = {5, 11, 17, 23, 29, 35, 42, 43, 44, 45, 46, 47}
    else:  # Last two cross sections of the roof trim
        start, end = nv - 8, nv - 4
        moved = set(range(end, nv))
    uv = o + 12 + nv * 12
    p = uv + nu * 8 + nn * 12
    count, = struct.unpack_from("<I", d, p)
    p += 8
    faces = []
    indices = {}
    for _ in range(count):
        corners = [struct.unpack_from("<HH", d, p + 16 + j * 12) for j in range(d[p + 6])]
        indices.update(corners)
        faces.append((p, corners))
        p += 16 + 12 * len(corners)
    if p != o + ORIGINAL[n][0]:
        sys.exit("Unexpected Classic faces. Nothing changed.")

    # Keep the horizontal repeat rate of each material.
    def u(j):
        return struct.unpack_from("<f", d, uv + 8 * j)[0]
    x, _, z = point(o, start)
    a, _, c = point(o, end)
    du = (u(indices[end]) - u(indices[start])) * math.hypot(dx, dz) / math.hypot(a-x, c-z)
    shifts = {j: du for _, face in faces for i, j in face if i in moved}
    if n == 215:
        # Upper right trim tapers. Each long edge has its own U spacing.
        # The four far corners pair with the four near corners in order.
        for i in moved:
            near, far = indices[i - 4], indices[i]
            x, _, z = point(o, i - 4)
            a, _, c = point(o, i)
            before = math.hypot(a - x, c - z)
            after = math.hypot(a + dx - x, c + dz - z)
            shifts[far] = (u(far) - u(near)) * (after / before - 1)
    for j, shift in shifts.items():
        struct.pack_into("<f", d, uv + 8 * j, u(j) + shift)
    for i in moved:
        x, y, z = point(o, i)
        struct.pack_into("<3f", d, o + 12 + i * 12, x + dx, y, z + dz)
    pts = [point(o, i) for i in range(nv)]
    for p, face in faces:
        if any(i in moved for i, j in face):
            update_plane(p, [pts[i] for i, j in face])
    box = [fn(axis) for fn in (min, max) for axis in zip(*pts)]
    struct.pack_into("<7f", d, o + ORIGINAL[n][1], *box, max(math.hypot(*pt) for pt in pts))

if k != 1:
    # Left beyond the bend, lower right, upper right.
    for wall, trim, shadow, start, end in ((225,229,253,1,2), (188,198,261,0,5), (205,215,257,0,5)):
        x, _, z = point(offsets[wall], start)
        a, _, c = point(offsets[wall], end)
        for n in (wall, trim, shadow):
            extend(n, start, end, (a-x)*(k-1), (c-z)*(k-1))

with tempfile.NamedTemporaryFile(dir=f.parent, delete=False) as tmp:
    tmp.write(d)
pathlib.Path(tmp.name).replace(f)
print(f"Classic rear walls set to {k:g}x reach.")
