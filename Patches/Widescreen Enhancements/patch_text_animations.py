r"""Extend BOWL, STRIKE, SPARE and GUTTER vertically and OUT OF TIME horizontally.
  py patch_text_animations.py "C:\path\to\Data"           (standard, 90 keys)
  py patch_text_animations.py "C:\path\to\Data" 5         (tall, 95 keys)
  py patch_text_animations.py "C:\path\to\Data" original  (restore game data)

GUTTER and OUT OF TIME use their existing 120 and 90 keys in both modes.
The optional five opening keys let the S descend at its normal speed
while the other letters wait off screen. The whole word lands five keys
later. The bounce, pause, spin and exit retain their full durations.
The matching executable size field follows archive resizing.
"""
import re, sys, struct, pathlib, base64, zlib, hashlib, tempfile

if len(sys.argv) not in (2, 3):
    sys.exit(__doc__)
f = pathlib.Path(sys.argv[1]) / "common.dat"
mode = sys.argv[2].lower() if len(sys.argv) == 3 else "apply"
if mode not in ("apply", "5", "original"):
    sys.exit(__doc__)

# Each letter has its own track of 52-byte keys following its mesh.
# Height is at byte 40. Validate the original tracks separately from the lead-in.
LEAD = 5
original_size = f.stat().st_size

# BOWL: four letters, 120 keys each. Whole keys are embedded.
BOWL_DIGEST = "d86ee855e6ed9a431efc2d5e903aaacd58b290b9e46c4d88c3490dbb4ca36275"
BOWL_ORIGINAL = zlib.decompress(base64.b85decode(
    r'c-p<(d03Ry9>8&$#N7l@ffN;pi%W@6><q7nk+HcDN}z;*qM`|CxkL#O;l7Y0ilkx~=~V;*S!FXZxQGgP1+GhK;Krha'
    r'(skj!GmfLt+^6T;eV)rdKMpgWdC%{h_nbNB%)_XuMF?uY`}t$}oiSngE>3C%*P=IPzw}?8qssI@AD>T6!7H_S)L6AG'
    r'v885Mw6PsEk8~$vGqFM+o9%mwaXvq-QpctsI@p?;rH4wbsL|T@b~ZJ7$!<B+c#X-yCMUaBE;UVQZ((zIb^ta%maoHR'
    r'<?bYGQZ@6j*`sqFo2`4=u<<EZ$Mb>lGA(Re9rUqj8fSvd(6Lf%9-6selPY~5n;8y4*htJj!lpGQ5}U}twb+!6+k(yX'
    r'x;Si(EZB`raBUJc+QYubX0mxIZ|jkn*!a}uV&gZX2pj#_AF(mrTF%>gN)<Linbp`Ft^OxA5#KcMx@lg<rrr1|HW?SM'
    r'V`DSE2^)<eH?gVMbPJmYU){!Ll;It0E?RJtQO@gTQ_tI=%a6D97H{6CD@*vj<Ffr{Y<5&!#HKl*4x0;JHQ3xvK8;O|'
    r'(<y9DS`=gRU1$zAjrWdXqnq^|HdR@P*nHg<%hzJQG1wS9<ZGn7Ek4-1v`pY@*aW`r{oy4EHa9Ga@!J1E#7Ee)T9@EG'
    r';H;SE`{21zi-o?erN?EDiqT$HR%Nb_o}k=sKk8vF-0opsD0@_lf~>5{9P{s~JPWweQfj{_YO&miQIM5Y87G%WrRg1i'
    r'B2)Z(;j_n|mj7rv9Zo5Yg_w(%;yPj!EEKtQH_IfwrO(V`F_&A4e8ea`R{Y-GWIBvi8b9$G0~D_<MteWSHM^Uz^An{n'
    r'^iTKas5GA0ZrDUgJg}*ZnT3sqhYvQkA->ogy6J~adAUC}xg!FxNowOJ#bq8gZ8qHO{fXD@qJ*1@yS%Mq_s!*FLC^31'
    r'a=!&7&&EdWls7hGuX$lJK*Gmqg^4FN8&>c+WZCuU*d#|z!^YWrDxVWqxnr~X7N2`Pem`IT>3gtsa(3Rfq_+whq47zu'
    r'#iqS>A~wa^0yeMz%@mshegm;FipkBV#;{8Vo2*1bTWYkf8rV^@W4VBhy}lkc2PS9Ze2ljJVna>9qvhGubQnA4P?KQr'
    r'JvK}FbYNo~WspnFH^Hvh^wV33ja6POHa_DHViV?Gf=!!N12$g4zha|l&?}FcCa1yNi2Furs&!1T3CgtNW}!1S(XV@9'
    r'6LWtaHlqudVKcNa0-ODDG1%yRuo;^G?Ko`S%T2(h(lH5}wA2)AF8p=`n=vCYvH4Ud51Xv(MZ66@JBf|^)e3Ba`<=z+'
    r'Mn^3+$%*yYta)+?n;C<zVWZyAh|N;>TiApxYR0B{Y#TO38}4CqYVEJs{GxXsn+~T3d~A1d6Fj*Sn^+BQjQn`r)J=H1'
    r'X|3Y@V`jte1FH{Pv5{!r!DjV{8`!Lf<zxHG0zQYVPrQJQ&+F%~8L!Fb>uc|nVl(p}x!BC#m4?lu!{1@kB1yzXH*Om?'
    r'3;m+8@hlF(Cc)4X8{5m4*z~)j!|N8+hW8~=M-O4MVz(1EgXY>O_q0E32@$OIQstjXh|ykFR{8!@)~VdrKki{Jbo=Z>'
    r'rO7?{M0tMDM||yqEg^CvMnP6qWlHM4P@Yq4Sd(6m&~uI4h*6N0Rhc(5YLsT6np)xMj5%^6MnP6qWdbK?N}rj|jOm3}'
    r'Y6r=mCq_Y5R%KFx&6H;L@bJQ#Gp6!(6QjMXtTG>AinI}&4a&^J9n-KWm^Kre>Wkjk9GdCN%{f18goXatRG0=}Q|QRe'
    r'nk-(omHXymGjKR>w{$7*pEAAK*ko6~k4@{xv#_Zh;fc+;t23~fR?o*=_VB6Ld{pel+wHRJ|7!m9eZefW#P-^laRnXF'
    r'+?zBWn<bHE*f{pF#3ta04L12-NU@O?aZ^*n>lV`ZCN>h?(b$|e>W7WhkRS4?@tD#Jn}I(?*;2FIRItN+>fnRT-Fho*'
    r'>Ib*sd^UX;fQ?&qy$v-D0p-}d{I6_m=D8fe=Hud6Y?dU1V<YXFj*VBP5jGz0wprtRro>|7I;+fznkI+RY-(~B$K_B{'
    r'RP+!VzcSNY{J!8iADf9Oo3QcnPQga)jZ$oiG%jH?>V79Sm5qJ!@Eqc(jZMV**RbhIH^t_wOnYpi*1KS%Gu8{6n2mwh'
    r'3_BQtjn*gOyiXrSVPmjy9X6ld+KkO0t?k%IBs;NLkdcT@uwfE5W8Dv6^P|Z@Z2V6g#%5&iG=7gh$iQaxrYvkeD9gsC'
    r'X>TqzmP7OZ!hKMH&EXT=47tzEsSIvz{KnfL?nE9o_XhI*8F}FtHnzH%*et5zW1-?cA9E2KzUTMOx^J-wYyO7!PkKBy'
    r'j_0>w6YsGen_kABV>4%G7&bwXA7B&m#2K5i-sXJ06R*eTw*x(}$?&MbYs<ZsyRmuotOGW?X0OA047Iu8c%S9A?_InH'
    r')cW$U(iqi+3o|B+l7GG+MtfOVWxJVcD9-}Eb@CQMOVs7(fnpS7WmV>rQH4rlxN4}7Ic%!jh*6N0Rhht%Z!6C>68bN-'
    r'w`^W1H)0fIWmRTvbCS|zh`H$3J^hSCj6#MYx9;X*=uM@G7ITSr@|GJh3ek$({xFBk)RsOoC1Ng`tA@&-Cq|(}kz03j'
    r'`D=5fk&3z4^<OHlj~MNxirl)Jvn4Ll4sZ@D-vjE*!bW|NFE&0`{ISt0n}<zPpCD{D-I<R~Njk5aur~mk!cISII=kjz'
    r'll+@EHW6dIuz9=M6Ppy9_pn*8-$P2~x5l+Gc0Y%h7PR+g=E+$zY&>qgh0W=3OKf~xZLqm9Oo~mw5doX*lMdL_7&~Hf'
    r'U^_RuXC`4YEO8<>yN=so^Z5e{Y>N7tV56O(kIgy#0oa)DXw1js$NBHr#BcP)X41LJJZhZ%&sbA4qrB9Xnl+0I?Wl22'
    r'GsEU=)+^XJFG<Gvg!xz5;QLLt?ie*o`y1v^bI@=XHkC$A*l4{rJeL~F{Z7~zwS-|aCv+<|J|-#HJls=+&FJ(xY^vUC'
    r'$0jJRC!P;BzC0Kkm(}{%=xUo_v+%4PHmQ4^u?Y(I!sfBhd~9x5EXQW5BoZ6fOEK6O9NLV{rocFC-s!m;n*ke>u!*~y'
    r'f=z;1DmD$ynb-`p$it?!wFn!l<tMR8K3>7=R(=MXs_nJdNObD4nKbPZzelaF@_bJJg3XrxH?f)0avPiUr7hURY;40O'
    r'V&Xk)ykpw2shs^QHecm)vnYw1zJ0kdY31#<)$J}Hr=wc2`FG$QY*r89_w}pe`S{s?@Cr6%Up8PPJ<jK<a@Q(s49B11'
    r'>ySD8eL?TSG2RC8NBCIS^)26@*6qaR*mS;jdAW<PtD18b@;ULe8#WGaPT*^o%Nl$g^7UoB$7rbAiOuKjqp(red%kz}'
    r'jan=WQGD;080~#kd|#T(jB6RB+}F4FFc;bt|6`;0UG*BaqeW>HuPrx<Yuc+aduA<q;mqO1Gv4mGJU32vjw#JzF&8(*'
    r'b;KwvR`Gpl@_q26$4WC)-MsLOA|Ejdva%}krqxL4GZQLaBe&)0Ym3o7RK@qD$&A??8|e%E^QY(6GIKP|6`R$c&BSJq'
    r'jt@2m)3{mj+56a}q<Q{@>rBT+L&yCuw88WK`43@0kEj'))

# STRIKE and SPARE store 90 original heights per letter. The lead-in is optional.
WORD_DIGEST = "3d1d0e9dc584c11388b6be894743653c578cb8e8fc86365ec48eef22b13fe1b5"
WORD_ORIGINAL = zlib.decompress(base64.b85decode(
    r'c-rmNYgEj69LI4LwcVS^%+$<(nrh?_XV*cUotgjt_npJhv8=P*>>^UTqg~4&5^<!kVdZX0t2;w7DWn|ppWnBvB9}e6'
    r'Gc2mLVW*?bEuq#t-?PWlr3bGk@8_TMaY>M2UaS;XpY%iXgTXjC)DzvU4j89@L_3yUpwZ_msL$*zG+}By)lCkj8v?Fb'
    r'0<}5|xv-Mg-hHmgY8=jPb9k(dmk03n*6-i#&y>QQ2NGCUD1wReec_6?04{yu1szs5xV+XGLI*iO1Uw@r@>_{cc#&Mr'
    r'ttK0W{6eG&tH^KPMG)<H0co=$*E=DKoB4DNyDdN2+??2C)_z-}o){Cx+FQRhtmvv3hx>_e%|TzBwLplkz7$~22p>%D'
    r'^unf0PrTdUj<!-)9NXuN&+44;YJMLrm%X45&poDb#@n<k`wY!EP)Um!1J#Etrh^hybdJiA3c3p{qi?xb?(GcLEKNJk'
    r'Mi(}*)t_x<I~R3n?CoRodYS@CK2?AzS^-hj3OF?`5XN)_!i~}(Xo(JnEL$+Vj90?kJSBK-Qi4>eg!;%}2zLsCL&Fs?'
    r'^%w(lw)%sxLIl~beW3QND};BvB@>LTBq{b+l58j;I_Gran5-uIv@bc2T^qS0@+P+Gxmn%WNKamkvuXSr^H_WPkd+-2'
    r'<H#H_s!)ttnFNm&OVBaG4~rc9v8Tx&*BPW(HA99S-V9b8VlZ)t99Jxo<J>Gc7R{97mPZU4l?;C4Aj83F{x~I5f+;>C'
    r'>|uoXRe={iSnr0idro*Iy^CJ+xIt5uwX|i`E?Ry#k=m}w=*Z^dmREXL3zHkd3VBzqxlzP9PHAJWzj(K|ckM$lbhaCK'
    r'9(qbdjh9H3sgewRvze^jJA)Vu3>hJ8<dRxhF5V>3WY<%EQTI*$bj;8E-}iqq+grc)x3Jw63d~)^c)giuEr&^s$7W(Y'
    r'J&n}XNXdfOQ=Ba+jO#J>sWMJn<aJNl`4f}!_&UDcY;XPEpFk(UkTMabs|MrrULiieBfuSIAJk`fV}rm8ty4Yl;b=D;'
    r'wbcbXBL`wq`~WP~yrlOZ|3zaO?$Bb>S-Sj872VC|(6~7%^l7n%#-t6TPnMNhI&S({V(NFPdeio@w+n08l?kb=Xi2%o'
    r'-aa<X_Zdj7VIb4Wz))5Wx##5Y$<hEYg({%Ns(`qZK)CQ{AdsLSXcGp(lkz~wxv2p6O#zT`gn>|v6x0$4w2$?L#I;_K'
    r'9q9rsZ@Nim_3uQWql7W$6LUxknZ9iliCW#pEiumH&W}oATQ)iKOWVTu>ctB4o=g#IZy&OG7C(G@M1pM+F)GFjvGUz-'
    r'-CNL0hYb6J){H(wWm#qPmj6cDbuNa!sFP5WYn|nLvD#vuwBJ17{C4(O_(4|KK7k#!dzjkZ`u#g?x)@SheIa0v09t?W'
    r'2EB(T%!_b?^*5Yheug7#bm}21KDQB@!Af?!HxTFTCc?{ikj!X33Hv&n90+qDN3n=2@D_0C`%6@@#f5x$!%?2Cn9ncw'
    r'$Ti#B|C#>BZjEZz61H&Makl7sCmR_i=A!z>aI>4DxP+Yxxyr*?T-8nkSG9cKfBFY~h<|P'))

d = bytearray(f.read_bytes())

# Mesh number, vertex count and byte distance from mesh header to first key.
# These distances are local to each letter, independent of the archive layout.
BOWL_LETTERS = (
    (354, 224, 22816),
    (356, 216, 21864),
    (358, 180, 18211),
    (360, 118, 11997),
)
WORD_LETTERS = (
    (1078, 124, 14105),
    (1080, 200, 22062),
    (1082, 76, 8631),
    (1084, 156, 17531),
    (1086, 128, 14711),
    (1088, 212, 23188),  # STRIKE S
    (1097, 216, 22928),  # SPARE S
    (1099, 216, 23241),
    (1101, 140, 15660),
    (1103, 212, 22548),
    (1105, 152, 17227),
)

locations = {}
for match in re.finditer(rb"polyhedron-([0-9]{3,4})\x00", d):
    if match.start() >= 4 and struct.unpack_from("<I", d, match.start()-4)[0] == len(match[0])-1:
        locations.setdefault(int(match[1]), []).append(match.end())

# Each word and all its letters share the same playback range.
word_starts = {}
def word_track(start):
    count = struct.unpack_from("<I", d, start-4)[0]
    end = start + count*52
    if (count not in (90, 90+LEAD) or end+33 > len(d)
            or struct.unpack_from("<I", d, end)[0] != count
            or struct.unpack_from("<I", d, end+29)[0] != count-1):
        sys.exit("Unexpected text animation range. Nothing changed.")
    body = end - 90*52
    word_starts[body] = start
    return body

for name in (b"strike_text", b"spare_text"):
    tag = struct.pack("<I",len(name)) + name + b"\0"
    if d.count(tag) != 1:
        sys.exit("Expected one " + name.decode() + " group. Nothing changed.")
    group = word_track(d.index(tag) + len(tag) + 279)
    identity = struct.pack("<12fI", 1,0,0, 0,1,0, 0,0,1, 0,0,0, 1)
    if d[group:group+90*52] != identity*90:
        sys.exit("Unexpected text group motion. Nothing changed.")

def locate(letters, keys):
    meshes, tracks = [], []
    for number, vertices, distance in letters:
        hits = locations.get(number, [])
        if len(hits) != 1:
            sys.exit(f"Expected one polyhedron-{number}. Nothing changed.")
        mesh = hits[0]
        track = mesh + distance
        if letters is WORD_LETTERS:
            track = word_track(track)
        if (track + 52*keys > len(d)
                or struct.unpack_from("<I", d, mesh)[0] != vertices
                or (keys == 120 and struct.unpack_from("<I", d, track-4)[0] != keys)):
            sys.exit(f"Invalid letter record {number}. Nothing changed.")
        meshes.append(mesh)
        tracks.append(track)
    return meshes, tracks

BOWL_MESHES, BOWL_TRACKS = locate(BOWL_LETTERS, 120)
WORD_MESHES, WORD_TRACKS = locate(WORD_LETTERS, 90)

def check(tracks, count, digest, label):
    keys = b"".join(d[o + 52 * i:o + 52 * i + 40] + d[o + 52 * i + 44:o + 52 * i + 52]
                    for o in tracks for i in range(count))
    if hashlib.sha256(keys).hexdigest() != digest:
        sys.exit(label + " animation not where expected. Nothing changed.")

def write_heights(o, heights):
    for i, v in enumerate(heights):
        struct.pack_into("<f", d, o + 52 * i + 40, v)

check(BOWL_TRACKS, 120, BOWL_DIGEST, "BOWL")
check(WORD_TRACKS, 90, WORD_DIGEST, "STRIKE/SPARE")

# The first 35 original keys have no rotation. Test the nearest edge of each
# letter against the 70 degree vertical field, including mesh depth.
# At exit use the full XY radius to cover every angle of the spinning text.

def adjust(track, mesh, y, bowl):
    if mode == "original":
        return
    count = struct.unpack_from("<I", d, mesh)[0]
    if not 1 <= count <= 512:
        sys.exit("Unexpected letter mesh. Nothing changed.")
    points = list(struct.iter_unpack("<3f", d[mesh+12:mesh+12+12*count]))
    depth = 0.05 if bowl else 0.55
    z = max(abs(struct.unpack_from("<f", d, track+52*i+44)[0]) for i in range(120 if bowl else 35))
    side = 1 if y[0] > 0 else -1
    def limit(p):
        return 0.700208 * (depth + z + abs(p[2])) + 0.002 * depth

    edge = max(limit(p) - side*p[1] for p in points)
    first = next((i for i in range(35) if side*y[i] <= edge), 35)
    # Keep BOTH keys of the segment crossing the screen edge unchanged.
    stop = first - 1
    extra = max(0, (0.065 if bowl else 0.90) - abs(y[0]))
    for i in range(stop):
        t = 1 - i/stop
        y[i] += side * extra * t*t*(3-2*t)

    if bowl:
        top = max(limit(p) + (p[0]**2 + p[1]**2)**0.5 for p in points)
        last = max(i for i in range(80,120) if y[i] <= top)
        speed = max(y[i+1]-y[i] for i in range(80,119))
        # Leave the first fully clear key untouched as well.
        for i in range(last+2, 120):
            y[i] = max(y[i], y[last+1] + speed*(i-last-1))

for n, o in enumerate(BOWL_TRACKS):
    y = [struct.unpack_from("<f", BOWL_ORIGINAL, 6240*n + 52*i + 40)[0]
         for i in range(120)]
    adjust(o, BOWL_MESHES[n], y, True)
    write_heights(o, y)

approaches = {}
for n, o in enumerate(WORD_TRACKS):
    y = list(struct.unpack_from("<90f", WORD_ORIGINAL, 360*n))
    if WORD_LETTERS[n][0] in (1088, 1097):
        step = y[0] - y[1]
        approaches[o] = [y[0] + i*step for i in range(LEAD, 0, -1)]
        if mode != "5":
            adjust(o, WORD_MESHES[n], y, False)
    else:
        adjust(o, WORD_MESHES[n], y, False)
        approaches[o] = [0.90 if y[0] > 0 else -0.90] * LEAD
    write_heights(o, y)


# Group-relative track starts survive changes to earlier objects in common.dat.
# Each row gives the track, first/last unchanged keys and the two clear keys.
# GUTTER letters are stored in T,T,E,R,G,U order. OUT, OF and TIME each
# move as a group. Leave their child letters and all rotations untouched.
GUTTER = (
    (20507, 15, 98, 5, 111),
    (40728, 19, 102, 8, 113),
    (61927, 23, 107, 11, 116),
    (90186, 28, 111, 14, 118),
    (115975, 7, 89, 1, 105),
    (138477, 12, 93, 3, 108),
)
TIMEOUT = (
    (5351, 23, 60, 1, 81),
    (75751, 28, 65, 4, 85),
    (125263, 33, 70, 7, 88),
)
GUTTER_HASH = "bbc6b181590923e66365ffbbba57bb599a18e2b432b5f96e94753ecae98c7075"
TIMEOUT_HASH = "497bbec7d3ce669acdb89f12e138c100298c95cc43903369f271d025fa2d2bc9"

# Original Y (letters) and XY (word groups) outside the unchanged ranges.
RESULT_EDGES = zlib.decompress(base64.b85decode(
    b'c-pnodrVVj7{_rgM$n2J$uty&s8M5em~b;o&<DB;ZU&25FL9b}UZOCKE-a{FK?=)YBXkSV8s;QHttcWoMxEl|0g9'
    b's5a#_@RL7*_O7ZBPa7dyIaJny??BiX>HCwcP8Ie(sSez6ik8v8$|+dmASB=v!?#0p0WjZkDWfH0*F(kIlw;eIV@&'
    b'(vd<{2?|rv|~!26~9o~QIkD@!jI1}(cpaHGe7f{zR100?T31EHyk?g8+Zgh0{<P2a45AFYzN9=UivLu8-5S{jjgz'
    b'4iv@iYcJ!G$gfU_l#s#@mrk9L;djbUM%iOLGC#(r|z^o_>sQiqOqcK49n{^QTWexl=SBoXaI;=nY0Mq2{xU<ZPqE'
    b'b70i3ibM<HXI`!~eRZ{etvWp2f#ADj~oH;yZniC$oY^Wdw1F0kRAAP@AcR%O2M;<w65iFM5cHvNlY#nXt&zjh-SK'
    b'CWP2=xAHmoD{Y`yVS*2?H$#x`T__0FLAIm{Ru|vIft7c$y|D#9dc%xrYcG082C!P~#5rNE*LDt>ApPe(Rk=lFE*^'
    b's3&K|h3y%UthO)y>mEBt=r20SUOfG1O{G3&e@4}{*w-XtSN#G3JNRu8V7*oUP@`d``2UV07P{(4S+^$Y1<`4idGS'
    b'x5%_kxxd5a!H%;9qIJTAiWnQlPMALq$X|yDN?*kn(9Kyg6KKSR$ub?4p+s9&r+L6|Jhebz5IJJSDr{-*&0ULTDr<'
    b'd%uk3X9bJ=`j~LVPHhDslMs5Z*`C*KXEO_J~gLG42L}B85viNBvxo?%6G}%8TtK@0q_CO^mF3%+w%utj1X&1>Asx'
    b'q=IqlSIg>tBoP5u{@opTjyvzEe)#?<gg82aCwl?x)DXv}2@fIEP&J`8VWhi-HW%enzgm`Z4KKB_oeMSWbFP3MP{`'
    b'%pzyhipY+#0qPVVZD745Ka(28QTCp<m-L1ZQs}l&$0at_v7w!H>{`q^7DTg-$KPiiJ07!+!M9mQkr(UuZ4c`hE@K'
    b'_PcCe1_>sZHQyyJVkV+`-u#yf809Xol)dj8+X>v;Q&*O%Snq)~gkG{zp!@jd4AJr0er$EyF>qh~kkxQXvEkMD6k-'
    b'{VHUM>XGLAm8ImzQ@aakI8(G=23gxHfoOxdB;1vW8A1c{@v$KK$P*P'
))


def extend_results():
    cursor = 0
    # Allow for the 70 degree field at depth 0.55, the group offset,
    # letter depth and mesh edges. Use 1.66 vertically at 9:21 (4:3
    # reference width) and 2.06 horizontally at 32:9.
    for name, rows, length, target, digest in (
            (b"gutter", GUTTER, 120, -1.66, GUTTER_HASH),
            (b"out_of_time", TIMEOUT, 90, 2.06, TIMEOUT_HASH)):
        tag = struct.pack("<I", len(name)) + name + b"\0"
        if d.count(tag) != 1:
            sys.exit(f"Expected one {name.decode()} group. Nothing changed.")
        base = d.index(tag) + 4
        coord = 40 if rows is GUTTER else 36
        original = hashlib.sha256()
        for offset, first, last, start, finish in rows:
            o = base + offset
            end = o + length * 52
            if (struct.unpack_from("<I", d, o-4)[0] != length or
                    struct.unpack_from("<I", d, end)[0] != length or
                    struct.unpack_from("<I", d, end+29)[0] != length-1):
                sys.exit("Unexpected result playback range. Nothing changed.")
            stock = d[o:end]
            for i in (*range(first), *range(last+1, length)):
                at = i*52 + coord
                stock[at:i*52+44] = RESULT_EDGES[cursor:cursor+44-coord]
                cursor += 44-coord
            original.update(stock)
            extended = stock.copy()
            for join, clear, direction in ((first, start, -1), (last, finish, 1)):
                if rows is TIMEOUT and direction < 0:
                    # Fade only the extra distance, keeping the original
                    # deceleration as the word approaches the centre.
                    # OF and TIME have parked keys before their first slide.
                    slide = next(i for i in range(first)
                                 if struct.unpack_from("<f", stock, i*52+40)[0] == 0.0)
                    def slide_x(i):
                        key = max(slide, i)
                        x = struct.unpack_from("<f", stock, key*52+36)[0]
                        if i < slide:
                            dx = struct.unpack_from("<f", stock, (slide+1)*52+36)[0] - x
                            x += (i-slide)*dx
                        return x

                    distance = target + slide_x(start)
                    for i in range(first):
                        key = max(i, start)
                        u = (first-key)/(first-start)
                        x = slide_x(key) - distance*u**4
                        struct.pack_into("<2f", extended, i*52+36, x, 0.0)
                    continue
                # Match the adjacent step at the join, then accelerate out
                # into the margins. Hold beyond the edge on any spare keys.
                at = join*52 + coord
                anchor = struct.unpack_from("<f", stock, at)[0]
                step = anchor - struct.unpack_from("<f", stock, at-direction*52)[0]
                span = abs(clear-join)
                extra = direction*target - anchor - span*step
                if rows is TIMEOUT:
                    # Continue the existing exit speed and acceleration.
                    # Supply the remaining distance gradually towards the right.
                    previous = struct.unpack_from("<f", stock, at-52)[0]
                    accel = step - (previous - struct.unpack_from("<f", stock, at-104)[0])
                    extra -= accel*span*(span+1)/2
                    for i in range(join+1, length):
                        t = min(i-join, span)
                        value = anchor + step*t + accel*t*(t+1)/2 + extra*(t/span)**3
                        struct.pack_into("<f", extended, i*52+36, value)
                    continue
                for i in range(join+direction, -1 if direction < 0 else length, direction):
                    t = min(abs(i-join), span)
                    weight = t*(t-1)/(span*(span-1)) * (2-t/span)
                    value = anchor + step*t + extra*weight
                    struct.pack_into("<f", extended, i*52+coord, value)
            if d[o:end] not in (stock, extended):
                sys.exit("Unrecognised result travel. Nothing changed.")
            d[o:end] = stock if mode == "original" else extended
        if original.hexdigest() != digest:
            sys.exit(f"Unexpected {name.decode()} animation. Nothing changed.")
    if cursor != len(RESULT_EDGES):
        sys.exit("Incomplete result animation data. Nothing changed.")

extend_results()

# Work backwards so resizing a track cannot move any pending offsets.
count = 90 + LEAD if mode == "5" else 90
for body, start in sorted(word_starts.items(), reverse=True):
    prefix = d[body:body+52] * LEAD
    for i, height in enumerate(approaches.get(body, ())):
        struct.pack_into("<f", prefix, i*52+40, height)
    if start != body and d[start:body] != prefix:
        sys.exit("Unexpected text lead-in. Nothing changed.")
    end = body + 90*52
    struct.pack_into("<I", d, start-4, count)
    struct.pack_into("<I", d, end, count)
    struct.pack_into("<I", d, end+29, count-1)
    d[start:body] = prefix if count > 90 else b""

def replace(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(data)
    pathlib.Path(tmp.name).replace(path)

exe = f.parent.parent / "Hyperbowl.exe"
if len(d) != original_size and exe.is_file():
    image = bytearray(exe.read_bytes())
    offset = 0x14af9
    if (image[offset-3:offset] != bytes.fromhex("6a0168")
            or image[offset+4:offset+8] != bytes.fromhex("6a015368")
            or image[offset:offset+4] != struct.pack("<I", original_size)):
        sys.exit("Executable does not match common.dat. Nothing changed.")
    struct.pack_into("<I", image, offset, len(d))
    replace(exe, image)
    try:
        replace(f, d)
    except OSError:
        struct.pack_into("<I", image, offset, original_size)
        replace(exe, image)
        raise
elif d != f.read_bytes():
    replace(f, d)
if mode == "original":
    print("Text animations restored.")
else:
    print(f"Text animations applied. STRIKE and SPARE use {count} keys ({mode}).")
