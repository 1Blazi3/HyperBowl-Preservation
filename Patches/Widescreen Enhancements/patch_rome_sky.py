r"""Extend the sky in Pins of Rome. Close HyperBowl before editing level4.dat.

  py patch_rome_sky.py "C:\path\to\Data"           (apply defaults)
  py patch_rome_sky.py "C:\path\to\Data" 3 2.5 1.5 2  (double cloud coverage)
  py patch_rome_sky.py "C:\path\to\Data" 3 2.5 1.5 1  (original cloud height)
  py patch_rome_sky.py "C:\path\to\Data" original  (restore stock scenery)

Arguments in order: width (3x), disc radius (2.5x), skybox height (1.5x),
cloud coverage (1.5x, range 1 to 3). The clouds retain their original scale.
Extra coverage reflects the texture upwards from each layer's upper edge.
The original sun and gradient stay fixed. The disc extension continues
the colour of the original rim.
"""
import sys, struct, pathlib, base64, zlib, math, tempfile

if not 2 <= len(sys.argv) <= 6:
    sys.exit(__doc__)
f = pathlib.Path(sys.argv[1]) / "level4.dat"

# Exact original mesh bytes from the supplied clean DAT, compressed for readability.
ORIGINAL_MESHES = {
    'polyhedron-500': (
        'c-n1~yG{Z@6owD5%l#S~3oU3YNHl0dK_Q@c>kT9(>J#_^R1jlnEbOd|RAg!Fs0;~gjE`VrVR!%%Nla`U&zZ9a2Jj@q'
        'd^_|1|D4$kX#mLJuyOq4?%m7PkLpACu{RkFhQeQ?K~)$v2L`+2Vz&CZ`=s^4q!%W=!R||AJOF5Ey)fy8NpG<Ge)cxp'
        '+`7_wVbTkeUKr-8Rqi^uvdoTV0Ghjw<E=ZgUZH22d7t!7iS<s2b^5u&&zvR2dAcg}GqDO~9R0QD+ijYKy}tU5?^n&4'
        '!}T3Lw>8a+P>7%Tw`svf@urv0*6k?7Ab@KMD+Y0}JWfGcYl)MP0zayV7yS`T<{hOti`n!fAc0(%`jz1iL)3F9#aX7O'
        'ra2Bt@Iij={C4h6`-2d~b@qfHjQt-OcR7byU&sIYZGB!{?{QYm@a)5^ug;3uzxXXYMX3v|<E#_I6Fep6JJxN}zjxi%'
        'en0+0lqzaZ075i3XLn%__r<m7_u*R-4`(fV?CDoo_5;3I@pxHF9=;>jAB&=t5d',
        bytes.fromhex('010105000014000000ffffffff010000')),
    'polyhedron-504': (
        'c-n=MzfQw25XP@<(!U`oGZQNlQpMUJC>wJ(Ru&|du1I8Lf+t|<MjnC+(GdowPDQ)}6Vq{bUoNsxBpgNl+5W!so$WCZ'
        '?aCj?|FzhxZ}!reAl)ysnje<g%z3-m)U5i;kGoUXJFDJV_0Fn)K6!d^y|e0_Rqt&2pU2l)U$N;cHhsn3-rvrrL`D9&'
        'y~w>U%Y$6!wLhD!ZC-oKC&xP0UdPavQ|QYnbUN1ca*DXV4-w+&SmO|VM@PB*tBP07Xhp?E?lVKJwGD0+i7g)P&*Owr'
        'YRO<Snb3}W?TS;%YR+gZ)G;1WA`~fekNUy`;|}$Rd1TzCSU59oNfhQCW7%2QVsa!gnCG!_U$SFq&=B!$WO-_SL)noz'
        'H4pZNA32%7%GLbz*FTW_JTJt8A0GHoce5Y4p+>}lA0GH|hRyyib!BB3oEHVPpnl}lTz@Po=B{}Vi-KC<M_$c-oU`2>'
        'BNhd<{D1zq%P6>G3TlBLc{TfS|JT90pr97`kyo=HZ{{j^OBB=sKWc>k7lJ)Cf&',
        bytes.fromhex('01010500000101050000010105000001')),
    'polyhedron-508': (
        'c-n=Oy>1gh5XZ;%IsS;_k9^rlgG56lkSI(VkXQ-s4UmF}kQ-hA8d|$Rlpyg66d(vxR7BwfT!qBL06`Fn95ef$^^NU|'
        'a@Oho-kIO*?9A?N6H%MrZGI20zDS#$3t#^}eGrR&e()w%9b0XDf=-Q3YS`4oOoKm}xm0`hVb;D9Sk?z(YvpYE{@bRH'
        'DdQ%7{LYNGOm6BQ8-Kqp^^cEKKgyoHJ<>R=FNZj!kFY^Y%zrwU>Zy$%_u>9)_o+X;nSXa2#&=xz`W<h_7vn^eq4=@B'
        '7RFcg8~Bg<6}$M!M90x?@{`{i-`5<!@=bn4yDr$CoLszwlqQMspZW^N{=w$h|CRbX6Vv@*+i&%=@d9UZ@QnI9<L@<('
        'Cn1i>Au%~568rY!;~n{L)*>}>Vcg6$%~9t~!n|hOnLOP<{wyJ@(j+43W4E_g?NNhzJeKiOrYdz+uTshTir%7#D*O{I'
        'V`b+5DBq<TEz?j;S%p?;Q#Im3gNL5y*Vs~~rpB&QOXoz~y=oDkjr06h*lUeCo>}5Zb>-Wff290?Rn73H<9z-WTediF'
        'vDKK~P#$s5=Q~`~CB8+(7IB<`@`zi+mnOvj`CNIv$u;lrTw<$|{1)@?vu>Wjqfd>6{vq!9{4&?9q4h7ZF3t46h|k8t'
        '%N-$no!8vw3grD??B6Eq_8C0tR9UDW;-1epNIWCczy6oJ{vJ{O<!8UfiF7a`x&QM1fkFM7xAOXd-{94+&hdxJBTx7t'
        'e`v(DJk~hR<D6vX{6Hfv81Q?rjA!%5`2mCefk9vIdcDr4YJH9m^P_$hbN=pmjkuN{74kSI`=<Wj5qD(xY+RH-^4vG)'
        'cVx~V7|p+0)IaoTWcL5*IKO|upnh55{=q)QJXk*%<Zt&+R(O8wIYs{P!@8hxezKYS<3#Td%VYm7?jPJA+06YJczaIK'
        'fB4ybf%_BsKR{Y6R{',
        bytes.fromhex('01fd04000001fd04000001fd04000001')),
    'polyhedron-490': (
        'c-nQE3s_WD*T)x%SJ1p)5xh{8cwt6R24x1BBX~u{3+Wsc#ncqdTjrbjK~d%<$wUS6Qig@0rG=Sta)x1cp_Qfds-$JT'
        'n!c!&Wol+A@7`yvGj0YxpJ$%E&YAW5@3q(7=YNKt(g9#O|GdvXH;y#02N!mCC%0AE>Mj2Er#^nkJzd0hKYPc|i`^%9'
        'Y)QEj-|XHgcWyhCwW_=pKQN-o{dRkmJ-zOH{9#j-`^ye0YZ_P)Kf~{|`&vhp9XeMYf8a#1yQ-7Qf}-5<>s&9ncXn3U'
        '%a@$-DTlhd@9{V_(j8w^HoNpU9#1-39)F^uaa<OU%}p!fZBfVL4s&+On)C6U{Q?FTbIqHluEn?Y4;Z|f&y_miPJC{{'
        '@wl11hRS$9`_@KH;^y+&!g>7_&(AI`<~5&t;SuHV$KBk=4>_2#U$AoH;{;EK5(i6D8Y+<^4tgp+bFeLaJ$ComKRh$P'
        '=kb%t_OFwgvMzr+SZH|e;D^UFWlsdD>}>09o_}5V!!sn7*MB+R(=p|sXU`;+RUJF#dFWJvXW#;rjhlbgQ&8B$y==M4'
        '!oEJ{`D41-Zhb~&>A&TBV!H0Nubr#1=lXQ>9NKrq-f+Cinp?IE9%E^s4DPS8(Ib-W@5VGx{%WJLQQbZE7eBsY554JN'
        'OKc65p1t<k*%=25F$F7qGR*c~9tW$OwnQ1yyPJDPmV=#KFiZLJTCOMcB?q&F4OY6p638O+9jtfb#!B$YL2Sw=4tDfv'
        'mVF~kWJOmU?9%BbWqayPWGjRDo~CX0JeD<x?H$Ye|4kz{b8{fOvQlO1gL|`#dU>AP+f{a;bqrf&3Uyz3Ph|z&d$Vs#'
        '*W0h}QJMd_MyzOABPBFXWq&@i-Lq@<0Og;hd@VUm%Yv?rQM3e=MSYWH@Ab<VrK*+6zP{H;`Dp$CMf<_QGD8L{KW8*j'
        'GK(GT@Z4F-jx+1+i*g*S!M4px=+Un34XT5^w{*SII>_k>p5|bOuFq3uFN|P4mOEJftsaW~+jKT<mxFzmoNM2mv5Gm*'
        'J6Pu>8_Vuyu447O@|vShdA|8Eon@q|?0mkN1w0qQ5_z3X@}{%B(N52sr7F92Z4t}d9O^FpH$QLNr?cSSi|z3hD%(_G'
        'W<O63SB4!{*%!&DJYRTbD}L)$cH_#%va2_<l(&*q_GnbDJ??gvGNz@<)>idU(!ZFk{CdK{0x!=~@@9oAy?Fma7Oz*1'
        'H#=beW}$=m4d11V+1S<n@K6VPEN-jvQQr#BKf@jDYX9ezpOWnCy;%;HxXY|u@1Dgz&*eQ?wbTCW%}s1UrGtGKrIlU3'
        'wTb<Qud7ea4Npi|78^20WtZ9wW1l<hEchLjE$y?CO&eX|`HI(HRq!$!e=O7;c12~Okt^8`{zvWOFRQGu+c37wVpX)y'
        'Rn~p~4Nw2POl4a>e~u1oW#vz9RH`3W*@-81+HLbTDmg7wc6_s0N#B;KbUo%^YfR58^AfB|$~p%d9lKR22t8`gpNjE2'
        '6pNg6o->i>2zEZPvgTxIF1ZF#+p|=gsQE{#S*+!gqqvsEe2tIuH6E{cu=Z|z?Y($Uf~hBaq+W?0uHZdfSXr~T*QB0{'
        'y(p%=0KP{jU&B2D`e(_$7z>bT!z&yY2PN9XeH_!Q;=UNg^`4?4{aTEaN8ex6uYZbeZWGsH#QdH%%<rjRi;uWAVy<f='
        'eeZY12lcW^FI&GZU$jlX79-U|`bGM6_QgZ`wHR@Za?&c-uP016rC*DY>ZkcH>eoT#zw6gx6xVUt7mtW*F=BlHVr`;7'
        'IHp;}DEdM7_0jl<bsN2){2DzH>k^|_59#Qms2{m<eH8VQzCMcj#3<@QJ%A!!gQyF~G^-dzU36a`MK0d&sgI&A%GXCx'
        '7v^Q_qo|8?^ikA>T)94qx=3FiMO|VPb)g<W1g}Zdg=3mkjG`{OuaBZGyx&tFMO~C%qfYsL1f5;vv-MHbOZxgK>P5YB'
        'eH8W5y!t5W6{DzEjM3R?PBHE+DstlWMJLtgiqL!8(?#{UaDIGljBCyt_v4InE7xh%ZLGssud#lk9}oJIW|jMA^fP2='
        'AI(u*Y+=<IHfKkRwx#b;%Ml)TykXMby3Z`7Jigz+thF(hS;~0)e!5B9)a7%FTjbm`X+?jz^_-;Nqcl^yOFFxcvl%gE'
        '`u*&UX3c#!SC6A^nY85=ydQZiLQB3?Xz}nkqLo>DeIx3(`KpiBYGI`wFK%kq4h_WnLCa0rsMW{y_=77ZZE3DskALmi'
        'PYX}|OxK*x=M9;H^{m?6PrGrhRF5~^Hfbx@d-VL<7kX=FZhT_-l*a{^P1?u~xW+H@BDJ9Y-&tHdUUb%^nTC4w`wJFE'
        'Xg>}8K(BKKpLazItjBZLtmW^yfb(`RYr9^@b&a3gPfHB@P>%zCH)$`lLY*BBvo`C_em(B{tx0>WKIXsrRbOr9Cr5RC'
        '*9DW-uNv1?KCzG1I`%t#Um6FRwV?r@>iMO=nY6sWa4kPwGHE9sLY*#^ChhB^rTYC9H%;1{JJ^R2znHYdQ5fI#H*3@E'
        'm_MzaS<4%SaiyPGYw;rH+~d8vd;x2SX=2s__h3#S-)napoHzNpNpp3=K3KmuX=A!#Jet>VAO&?kXk^xUgrQD<uIZnJ'
        'I*;))u>D)i>G-orJMF^$Tn4jtz8v+3^EGyiL-vKcCT$I!z4_mmwB!!RUg3K^Xg%H^!q+u&yGy^HdEcZB?SMK*IooqT'
        '>NL?z+J=Q#!{tADPi|rSX$jx!Us3ZMKX3crM9n2U=h=F-*Cnr4&iS&LS-aAj)mnQ$o_{(C*C_X47T>#b``op9GUvQW'
        '`=EVUt^UloX40l)dTO14|F3Vi_-D=8AEPr)<&<Q09#Asl-H9c4eEKQp%Q>4D>?paPxuxX4K0QDGUPbJGqjH?Df4Zbb'
        '|9foS5&Ll5znx(rb875`qyBd1kMAyVt$k|7KzUzU<hz`Sv+b^&lMP++9+m#5r7NrTP3MJ4;WhT_N~bxt<&H0{@I!!A'
        '-n*Tp%WY-ZeXZ7K9<j>%=;?H}#BwIwQson;zuHBMF79nP!Q-~t3G4fF|8VZlNp#73m;J{!=Z3vYY<JH@4V3pTNonAG'
        '<Jb^epEe;i_U@+tK&{}raEs=%cV!=*cgFSG>FoSxN{zkCIJm;)w<E@RFKpCdd5>i8l|5PZTiIh}UzNR7_D|U}WuKJ2'
        'QT9XG17+Wny-xNw+0$enTX8ka73d6hy*lkX=Zg*7X@gUXOZZw`^4jJ8+*vvy=3vvd;_SKPo^;t8W}Wm^7h7)l5Zgm{'
        'cgF7h{t26@_<QHUv~w|A6HGSOzG#=<8+j!c(-zwNo9(w&zTvd485!z2xHH^!DMWEat`4=GyU|`-`{@vC)tNcYl_^VI'
        '5xdN;t1JJGJ^4<gt>W@X+v)|)tsf_}t#MyIGx8ZL%89Z5y1*XWa^4D;%*y9;leMMGm4DN@?m)OpKF^=5>Narn{V^p+'
        '`5NW(pB1LWv|gO<niJ2Q^7AroZ)fX2<I-K{%MUo^=WBc325Z(yyX&uhZE8G^S!;r9eHVS?JR1~ci@sp7wzYw)War~G'
        'p5@hj6Krz=y1SOCiw4L&mwVL{8e3;%1v%3{eAXrR*};D=%xMqc5B0z=(;rSJJCqhJCpMS|PeKv@uA2Xw%j0(`9tO)`'
        '9K}Q78AyiudfXX~Ro~C>hwQVHnc$JB*8e@p<98??4o|~wVo)nej{ypFKJpCmGBbzAg~W`2rSLXPfCpL;dR!bbcK5y%'
        'e`xaOM!Vnzvx}J7Jbnuj^mrsJfdWt^twcR$)r;R=I@urYH<_aI$V}9~o5kZdY0gow7<NLuq_w-Xh=+iyx*qS}@ja^E'
        'KV+upc~9_o2MpEYBv=G*K*Mnlv?ewX@wy{f`_CQlhbg;0(0ODmIx~~U+n_o_#G_#$Y$pb_ut&F#`u%u&gFp12QlRrP'
        'lg8tGV#dHzu$36p!uZig|8BTvl|Otv_Kv=OnVG@k*C}r-EPy<UWvyTM4vPJAJ5_!EW<WY@rthZncnihJFduSjXtggB'
        '@e$(dry@U{&$)^6QhB_Q;&C8O7Ba~&4`$Q-4~cgsA)m_6v%yT`aSk!#IWgC(B~D3!8_!=Ai2YkRcdFh$!MsMyR35(y'
        'P2)v80cP>lAdgxG|5L`vyZ#VRwngWW!MrIv-azq0c!IAQW7NVkT0r&NMqvGd$)-G&$LlFhfth^QkU=dxqi4@oRStdH'
        'AKG><(0Q40@c3n79)~no3n}nG3;B}jO8xwv%bBd#KbbSDiJ8aabufvZ`BCr+@snT%tbwU|yt<@K<%u+Z=sN4LK0nSm'
        'S^o~TCe>oF7CfVc)q(o@5BI|L_lFqhPkbVXCvB>iUrLOq<!L&jyNQ37_(T}tWfEXGe^Tye;GC)asY7NGOcz?!GQW>_'
        'WN@A#FpQscWKv)n?-??vRg+&tyv!*4*`M#-|Eb>nm$eMO9`VQ^Z|5F0&wFO3c+a1#W%O?n@yH+_&%H0+duCPd`Iohf'
        '`QIcS8RQ4U5E$%zW*q#PsjX%3UlETC@^PT>KX#4he=>jSYHJz%b>amxi+CH@`AIcAV-i30542|c@F$5!26-#@?ipUs'
        '5~r@VmcgGQ9vS3g`7@I0^~@B0YHDj4{1M_~`RY@NAH-KbmGYAK8*iFdYrI#>*uS~NBZK@vu+bY!yfc#Ntx{9Vm_Lnp'
        'WRQ;mD?Lf#oi&zsy|$LYZzdiY<Sh`(SBiNfU<^IUHMI<WJMqXM9}R=}N{#pbXmXF5TE_ZM6ORn?17IM%eZ_BvByy~p'
        'TE_fu6EB#t#0xJOLwUk8k|nKiKKv`hhe8-vM?Q+bheuJK@S-G&WnF`RmG~%#<_z+YFo3%e<_TXJ>D3zH)$)D*kU_p5'
        'cfw(mCwygi9a;uoMm#deoB407M9LGsGPDk@-PHj){~PhhAa8<5{xo5p@Rfu*w2b-P#3O@z1oY!iGv*0j8B&Lq!M{$t'
        'U?Pa`3ufp`d9oMDzGj@CeBzNoz7Lq759P^TBx@P`%fustd~aS!Z^{$CVyi>TsDA_T$ROW~SJI2}th{1t9a;vTO*}Hl'
        'hx1CpDNp!HY#mw#zm|ApknhPW=}CFQR|eIgRp|5lB7^*6ypqQ#Px#8fI<$=WpC=v}<R9ggJW6@OS7PeWGWZPQkwHF;'
        'R}w~f!dEPHXc_!G;*mlA5njn7lqY;8x(+Sl{7)br8RQ@4l{`#&!dC{=p=Hd!l6Yj07hV!7c}D*_w2c10MSLs%+p8Y&'
        'J$NNOC{K7%6veWx!Iu)>gMZV5`0mghx>26+l}N8vv{%ch{}A!WAm0tTLI~vvU+GtemNEZc;*mkVD+EIq$`ig~u0zY1'
        'e<$(CARhuj(3$dtubAr4+U@iEQD%an6Lh2)eWkXR!GA`)%yfYc(4J!1i)1Z>f1h}n34(UemSWk9WG#b#gLs+g3~it_'
        '#j+QnR?=XZUr)Tubb?mUl49A5Pz(Q-_kI5(gWq+87Vr?o=qnhbR!x2@@iNl^nnN>+(N}6~75cpYWTrg?LIB0+E48(Z'
        '`ClVmX4*khXhJdiN^LD)|CX7y&=?v~jJ{G^%iwc}mzg%u5E@X7zEWGu_x&X^t%3htOfmXOZ7tvVWd^+jWAu#LTE_g_'
        'hzIfCg8;v5$+Nmsj9ye**Z2M1l4luA3lMIAG5QKJ=utKKO~lL0L)=M%DMnvGM%MD3UuK$fCkdh$eFYg=%Xj@U(~LVw'
        'CyLQmkdd_teSUw+OdxlX4iuxWAR}uT_2&^UGXdO5+EI+Yf{d(X@H>c?nWo%H+E9$Xf{d)S+vohrOcU-TttducK}Oc{'
        '<z=QZcajzq%f2FO`R<?0G~!OuoMPEmWG#cwC0=G4awiF-SoRfJtI)^4WTpXklBN{Pz9MVw_BlT?<IkO>F~zd4$XbOy'
        '??0KT&z+<p#j>x+TE_fah?kjq+)4Z?mVHImD)i~U%=n=b=&|f8vX<}fN12hmMD`3>3+r#C_pem<5Agbj7?yc!0eHr{'
        'F8u%Zutxy@^7b3xS?}Hftni)#faknt3Sg!8d;<KR_pAeCc%K`9Oz$%Y@VxhV26(~i4FFkQp8<H$>sbIVdHoMy6~+Gp'
        'Ox<62',
        bytes.fromhex('01fd04000073000000ffffffff010000')),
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


# In this Plus mesh the material block contains the sky ramp and sun.
# The bounding box and radius immediately follow that block.
def disc_bounds(data, end):
    pos = end + 22612
    if (pos + 28 > len(data) or data[pos-16:pos] != bytes.fromhex(
            "000000c9c9c9c10000803f0000803f00")):
        sys.exit("Unexpected Rome disc material block. Nothing changed.")
    return pos

def bounds(points):
    box = [fn(axis) for fn in (min, max) for axis in zip(*points)]
    return struct.pack("<7f", *box, max(math.hypot(*pt) for pt in points))

def save(data):
    if data == f.read_bytes():
        return
    with tempfile.NamedTemporaryFile(dir=f.parent, delete=False) as tmp:
        path = pathlib.Path(tmp.name)
        try:
            tmp.write(data)
        except BaseException:
            tmp.close()
            path.unlink()
            raise
    try:
        path.replace(f)
    finally:
        path.unlink(missing_ok=True)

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
        if name == "polyhedron-490":
            pos = disc_bounds(data, end)
            stock = bounds(list(struct.iter_unpack("<3f", original[12:12+12*ov])))
            current = bounds(list(struct.iter_unpack("<3f", data[start+12:start+12+12*ov])))
            if data[pos:pos+28] not in (stock, current):
                sys.exit("Unexpected sky disc bounds. Nothing changed.")
            data[pos:pos+28] = stock
        data[start:end] = original
    return data

d = bytearray(f.read_bytes())
restore_meshes(d)
if len(sys.argv) > 2 and sys.argv[2].lower() in ("original", "restore"):
    save(d)
    print("Original sky meshes restored.")
    sys.exit(0)

k = float(sys.argv[2]) if len(sys.argv) > 2 else 3.0
DISC = float(sys.argv[3]) if len(sys.argv) > 3 else 2.5
height = float(sys.argv[4]) if len(sys.argv) > 4 else 1.5
cloud = float(sys.argv[5]) if len(sys.argv) > 5 else 1.5
if not all(math.isfinite(v) and v >= 1 for v in (k, DISC, height, cloud)):
    sys.exit("Width, disc size, skybox height and cloud coverage must be at least 1.")
if cloud > 3:
    sys.exit("The three cloud mesh bands support up to 3x coverage. Nothing changed.")
for name, half in ((b"polyhedron-500", 1169), (b"polyhedron-504", 1724), (b"polyhedron-508", 1169)):
    tag = struct.pack("<I", len(name)) + name + b"\0"
    if d.count(tag) != 1:
        sys.exit(f"{name.decode()} not found exactly once. Nothing changed.")
    o = d.index(tag) + len(tag)
    nv, nuv, nn = struct.unpack_from("<III", d, o)
    V = o + 12
    UV = V + 12 * nv
    xs = [struct.unpack_from("<f", d, V + 12 * i)[0] for i in range(nv)]
    if abs(max(xs) - half) > 2 or abs(min(xs) + half) > 2:
        sys.exit(f"{name.decode()} is not the original size. Nothing changed.")
    for i, x in enumerate(xs):
        struct.pack_into("<f", d, V + 12 * i, x * k)
    if name == b"polyhedron-508":
        # The material is a vertical colour ramp. Keep the stock ramp
        # below the old roof and carry its last colour up to the new roof.
        ys = [struct.unpack_from("<f", d, V + 12*i + 4)[0] for i in range(nv)]
        floor, roof = min(ys), max(ys)
        new_roof = floor + (roof-floor)*height
        if height != 1:
            for i, y in enumerate(ys):
                # Floor coordinates differ by a few floating-point units.
                if y > floor + 0.01:
                    struct.pack_into("<f", d, V + 12*i + 4, new_roof if y > roof - 0.01 else roof)
            vs = [struct.unpack_from("<f", d, UV + 8*i + 4)[0] for i in range(nuv)]
            for i, value in enumerate(vs):
                if value > 0.001:
                    struct.pack_into("<f", d, UV + 8*i + 4, max(vs))

        p = UV + 8 * nuv + 12 * nn
        nf, size = struct.unpack_from("<II", d, p)
        p += 8
        for _ in range(nf):
            nx, ny, nz = struct.unpack_from("<3h", d, p)
            if nx and not ny and not nz:
                dist = struct.unpack_from("<f", d, p + 8)[0]
                struct.pack_into("<f", d, p + 8, dist * k)
            elif ny < 0 and height != 1:
                struct.pack_into("<f", d, p + 8, -new_roof)
            p += 16 + 12 * d[p + 6]
        continue

    # Use each cloud vertex's actual horizontal displacement. UV entry 0
    # is unused and the rear layer starts at U=0.2 rather than zero.
    if nv != 16 or nuv != 17:
        sys.exit("Unexpected cloud grid. Nothing changed.")
    # Four vertex rows allow three bands. Reflect at the top rather than
    # wrapping the opaque edge onto the transparent one. Keep a four-texel
    # filtering margin where possible. Each band uses one UV unit per
    # original sheet height, including when travelling back down the image.
    ys = [struct.unpack_from("<f", d, V + 12*i + 4)[0] for i in range(nv)]
    base, span = min(ys), max(ys) - min(ys)
    guard = min(4/256, (3-cloud)/5)
    top = 1 - guard
    bottom = 2*top - guard
    if cloud <= bottom:
        rows = ((cloud, 2*top-cloud), (top, top), (0.5, 0.5), (0, 0))
    else:
        rows = ((cloud, guard+cloud-bottom), (bottom, guard), (top, top), (0, 0))
    p = UV + 8*nuv + 12*nn
    nf = struct.unpack_from("<I", d, p)[0]
    p += 8
    mapping = {}
    for _ in range(nf):
        count = d[p+6]
        for j in range(count):
            vertex, index = struct.unpack_from("<HH", d, p+16+12*j)
            if mapping.setdefault(index, vertex) != vertex:
                sys.exit("Unexpected shared cloud UV. Nothing changed.")
        p += 16 + 12*count
    if set(mapping) != set(range(1,17)):
        sys.exit("Unexpected cloud texture coordinates. Nothing changed.")
    for index, vertex in mapping.items():
        pos = UV + 8*index
        u, v = struct.unpack_from("<2f", d, pos)
        u += 2*xs[vertex]*(k-1)/(max(xs)-min(xs))
        if cloud != 1:
            y, v = rows[vertex // 4]
            struct.pack_into("<f", d, V + 12*vertex + 4, base + span*y)
            # Drift the reflected portions in opposite directions on the
            # two layers. Adjacent faces still sample the same join.
            u += (0.12 if name == b"polyhedron-500" else -0.12) * max(0, y-top)
        struct.pack_into("<2f", d, pos, u, v)

# The original disc has four visible gradient bands and a nearly
# zero-width skirt. Only the skirt becomes wider. Its 18 spare vertices
# run in the opposite order to the original rim.
if DISC != 1:
    o, end, counts = mesh_bounds(d, "polyhedron-490")
    if counts != (108, 120, 174, 91, 5992):
        sys.exit("Unexpected sky disc. Nothing changed.")
    V = o + 12
    F = end - 5992
    points = list(struct.iter_unpack("<3f", d[V:V+108*12]))
    centre = [sum(axis)/18 for axis in zip(*points[:18])]
    for i in range(72, 90):
        outer = 179 - i
        if math.dist(points[i], points[outer]) > 0.001:
            sys.exit("Unexpected sky disc rim. Nothing changed.")
        # Extend in the plane of the slightly tilted disc.
        xyz = [a + (b-a)*DISC for a,b in zip(centre, points[i])]
        at = V + 12*outer
        struct.pack_into("<3f", d, at, *xyz)
        points[outer] = struct.unpack_from("<3f", d, at)
        if points[outer] == points[i]:
            sys.exit("Disc extension below mesh precision. Nothing changed.")

    # Faces 18..35 supply the exact edge UVs, colours and normals.
    # Continue each edge radially at constant V. Reuse the same UV index
    # on both ends of each spoke so there is no new gradient or wrap.
    for sector in range(18):
        target = F + sector*64
        source = target + 18*64
        left = d[source+52:source+64]
        right = d[source+40:source+52]
        face = bytearray(d[source:source+16] + left + right + right + left)
        for corner in (2, 3):
            at = 16 + 12*corner
            i, = struct.unpack_from("<H", face, at)
            struct.pack_into("<H", face, at, 179-i)
        d[target:target+64] = face

    pos = disc_bounds(d, end)
    d[pos:pos+28] = bounds(points)

save(d)
print(f"Rome sky set to {k:g}x width, {DISC:g}x disc, {height:g}x height, {cloud:g}x cloud coverage.")
