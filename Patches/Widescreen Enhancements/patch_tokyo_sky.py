r"""Extend Tokyo's sky, haze, water, waterfront lights and skyline in level6.dat.

  py patch_tokyo_sky.py "C:\path\to\Data"                  (apply defaults)
  py patch_tokyo_sky.py "C:\path\to\Data" 3.2 1.5 auto 0  (no extra buildings)
  py patch_tokyo_sky.py "C:\path\to\Data" 3.2 1.5 auto 175 195
  py patch_tokyo_sky.py "C:\path\to\Data" original         (restore stock scenery)

Arguments: sky width (3.2x), water width (1.5x), light strip extension per side,
left skyline reach (+175), right skyline reach (+195). A single reach sets both.
The lights follow the water unless given a numeric extension. To stretch the
water to the skybox walls, explicitly use auto for the water width.
The star field repeats across the front and joins both sides and the ceiling.
The reflected sky uses the same corner mapping.
The black waterfront extends 72 units inland even with no added buildings.
Skyline reach is in game units. Only complete groups are added.
"""
import sys, struct, pathlib, base64, zlib, math, random
f = pathlib.Path(sys.argv[1]) / "level6.dat"

# Exact original mesh bytes from the supplied clean DAT, compressed for readability.
ORIGINAL_MESHES = {
    'polyhedron-30': (
        'c-noEyGtuk5XNUW**r8pS1hg~hzKGGBE}b(v#=K}Ec^#VP_eWyh>b-S3(>+VVqqoR%e|r&LJVr-1`_T?#246!h0#Jp'
        '3kwTDIiA_wtfS}_!}<2i_nSF0Yy<$RL<B@!z6Nu1bAMxt?VCF4j@^`QPFVUU)x=}z(?9h&)Pb9no?o|gj_QI(w1CeV'
        '>!7}>Dc2|0?EAXol&;)XXUG1vbz;QlYcm(mE&I{OuFUZ0H5<tPj!oo$G5qd(nALjjx-uh8X){ze-aFK{!B8J8_G>HW'
        '+vZ?&nXTQ;YIve|YNKDn6YJnT)<qwl$SpKnvu0JZd=E227I%NdW6N=1jXyLEJ($ND$wSplo~h>2p~{j+;yh8=(t*kh'
        '&FD;rqbw~&EzNnt+<n>EL%kJh?FKNI#W-w4%)Bb&<V_$O3QV_eX7S4>f^!VcWuhgbf#~pudj)vH2Pe+1Lr?*B4bFog'
        'xxOON#SdRIekcdY$x+^mQJ@UK$x+^m35d#ylcT&BLua5oWq87#0{=m~PqFI@LWJz9gzUETT^k>HS#&Mrd}5;o?T4^C'
        'rvgRp`vqY<31|F&Dr@gXb#nnxxA2x?@iN~xj0}}-AIf_%67I_VZ{B$?hQ5dLlz9VxC8GK',
        False, bytes.fromhex('015904000030010000ffffffff000000')),
    'polyhedron-45': (
        'c-m!>Jxc>Y5QgWzllT!eSZQM+V!%R73@By~l>7z@t*jN%CJ1st&`JeC>wuL=3L$DE<_;3D5Mv`4gn(K|8f_$4>AJJt'
        't!q4(o9E`<nRjn*BLL9D!eCMVv?`6&<<d@~Fpa!WD3;wt&NDJg8qUwh0~O@4TCwbNMdm;=^%y0sjB~2n%@oGRTh^Y;'
        'XWZFd@b(WaZ)LsTi;s+!#vg#}p3`)FYtDYTJs?kg;8h3DxGwX$VPhZWrAF4q`uzQ=i#p`J;f#y#a4u%7W5&6d(Fb+$'
        'P0PbRtPkD9TtCQ>kxaeoNtXq|=b(Oh9U~KWG2&ctb^|uqKAtG-21*XV1on+-@GnX+C=E-jNvsPUr6HW)v&FLNGeC{1'
        'IRn-bg))fx|5>t!?5(uc9Ru)x06zl?=)RB1CTqf96aFEl2-c<ZQ}e^rLDKmdLb9M!^q3G8vlQr({JVeGmHXSTK}5V$'
        'p-r#>?P85ObO?WdFQ>^W`HLdo7lrM8&|`un{0#_+eigz(^9>FYOO*',
        False, bytes.fromhex('01590400000159040000015a04000001')),
    'polyhedron-51': (
        'c-noEJxjw-7=>?}+K*^kbrP2<2yVr}L2xJ}^*`uP1)UTH2NAkx20J+T@e6F1Itpg6lc^*rE>7JA2OY&(P~&}XZt!s7'
        '8hFV=nsah`-aE+{OYzC^8QC$z>E^)dgq3hObsfyN-URO+KKr*TWm~efak6U5ckI@8M=;mc-Gi5e!<p*(V&ao9`2bt+'
        'j-4?108<_x^7xP^fII=@2_TPPCa<$KR{L-o{aN?*ZtnEmyL{Xf{5ABvoAW)v-Gwdh^QtM>-Cyn(8&$!Bho}2q??^CX'
        'PL1v~quh7Ni2c(}iM7K@op_8-hR=n)&5G2m<PyIdlFOu#JTCV@JR$QElYchmh&-Ywex3m~fYZP!U<RE1<48O|&ak8>'
        '6Mn;QV<yb1>I<MpFVx`wR`q$%pciVeLsg#x4SJyl_d(YW*SDn}yFoA1;BM9L<6dxI*roYT|AuDArluEFpVpj<f~FT$'
        'pVFMAyrvhmKc+c<sKJhZ0Sob8=l',
        False, bytes.fromhex('01620400000c000000ffffffff000000')),
    'polyhedron-1310': (
        'c-noHyKWOf6o!xEICe<lkP9T3m|UT!h(v*8YXfh9Xb~MxKto{{w6sWwf|cME5T%#UA&Xbw1=3N2IdeHjA5);!dj8ot'
        '|2MP$?vBqy<gT8}dcN9t{H=cTdbacP$K~6XSC^)re;QI(sBx{{3+TxC*t_~_oS==9b%h$&#>qNzhVM2j;{<J-tSi*G'
        'Hcr-&^XUC|=LBt>tSi*GHcr-&)Bb$#!Z<-2C+i9|u8os*<UBig;hdn2lXZm}*TxCDk?{jN<@aR7^Pe%1alEc=zBbM^'
        'u|Hl+Vn4L0zRvaa*x53jrLpNO@=`yx(I2nZsf}!D(p=J{d1F7eX`XPsPHmif)TFhHVtww%Hq@u<b!yXkn!KJSucyiD'
        'Y4UoSyq-on=cA|hpL_}JujTWZ>Ci?k)4=ooAOO4iBdw{(u4vvNJGmoA($aRZSj-RQP?oYjl4IA$a^m_#PF<hMSwKWR'
        'R8l+ZJ=u4?CEKpoWZiW~*0dFQ*zeDmWz}_Cx~`X`<GQ7@n$~-8y`o=v(6W&Ey7Z$C{B6BQ)B7@Tt-q77Glcgoto=ZS'
        '?&m%5-gwWY|F#m0O%^@Ouk;U;U>>sQ;j<|HxAZU%S@iI^mVRbK7Cn4NO8-sSa}S?8vt%wJf1>|G_TNx~`N^V(xs>zo'
        'D#6CcqKCPZ^Y7?kV`S08T*~?Ro{>e*|K7jrvgKp^R+uGoDgB#DuradeVJ@Y=uLK(-iyr1u`Zx5jF|z1kE~TH}ELrq0'
        '<I;ak53A$;!Yr9f>0gzekC8<Wb1D5jS#b|p^e~sw-_=#x7+Lf%m(tJuk1Tqaarypp@8zD%ESXC=Klf|0=wUA9{M_To'
        'qKCPZ^Yed!EP9wrIY0kP$fAcC{{`jm<#7',
        False, bytes.fromhex('019b0600001b000000ffffffff010000')),
    'polyhedron-573': (
        'c-ox22Urz56Yzf!P_co6iXD3c3q@?4JsEpP#ol}Gy(3Z-0Tnw~5W6BEigeClR|R`l?DdKjdv9N6mswZu`~KhW``_o`'
        'nO|Zyn@J|gWU}Xew$$mS6wv8v=F{mGuRm%W(KUxPN%xWF2Tu?eIXb|WZe^r8qNmDNKe~upXDjSox3tP#Oz$&@_t#EQ'
        '*|1Kp@`=?JDtFmE&V+SFJuNLoR()b1KAz&is7zAjnJQa;xTf;sV+Db@`KszFuj&sf=hPeo)Mlr5^Hgp&C`je`PwNY$'
        'Z`+_p!r!_tZD*(Ij!e2ElkUi*J2L5xOu8eJ?sEA&-H}oEr%no!?#QG&GU<*?x+9bB$fP?m>5fdgBa`mPi4~t1NMGb8'
        'UOB8oh_9-9)=_I!cVyI^7<DH`-HB0mV$_`&b+@jYS3Xa7WEyv5)SVc0Cq~_gQFmh0ofvf|Cf$)qcVyBX*}u$F!!kn-'
        'TYtw_y7(*C(8)1}RRBL#_knvYRNawDcVyBXnRG`c-H}OmWYk?PpQk%A>5h!LWB(wN?#QG&GU<*?x+9bB$fP?m>5fdg'
        'Bj;B5ZrEKehov3zlNS9f$cEYFumM&5RoypL)2X^6lg%TO%_Eb|Ba_V|PpsZUWwLp>JlFk+lftAsGTA(Ge2oB=$>x#C'
        '=8?(fk;&$fNq1z@9hr1T&a7XWT`7~p4$bqI#(u2Mrqs@1{~Y|SyS4jAk#t8U-H}OmWYQg(bVnxLkx6&CeBQV(YW_te'
        '-H}OmEJL~@lkUi*J2L5xOu8eJ?#QG&GU<+d*v^H`^2lMEPx?#Uk~|pB{r%^E>)yNXbyas{vUz0E9hr1TCf$)qcjTe5'
        '&rNFiJl&BSEzB{juch$JVGS6SA>ENlcVyBXnRG`co44?~q3VuIx+9bB7G8J6R+VO|`ks1s?O(dDoNz_eedUA;s_w`%'
        '-;rs)Bh!3GM%|J3Ou8WJeygFvq&t?OaYwGNtIvp0cVe3F$TZ)PX}%+q?#QG&GU<*?x}#pCZ@~Ixs_ugZ2C2GVusWgY'
        'j!e2ElkUi*J2L5xOu8eZ?rQlw-H}Om<Q``AS$ZCm?#QG&GU<*?x+9bB$fP?m>5fdgBh$E}zG(A)o&VJR&YTQYcVyBX'
        'nQR`JY#y0x9+_+&nQR`pq}h1WoH`1V?#N{G$Yk@#Wb?>m^T?z-GU<*?x+9bB$fUchR|Oa5-ZY1e8x|zBx2nO;RnK8g'
        '^MC6e?0!Ji9hr1TCf$)qcVyBXnRG`c-R1Im<Bm+aBa`mPq&qU{j!e2ElkUi*J2L5xOu8eJ?#RPBmu5L7bJ(1?AgN<5'
        'E7s2@hkYm%tm=O6!WLC`WYQg(bVnxLkx6%C(jA#}m&@nrj!e2ElkUi*J2L5xOu8eJ?#QG&GU<*?x+9bBvMxT~4N~bG'
        'mN_?ADmCeqA*ogl3xDxj_d9o%|F(I~s?Bp&ZJx7g^PE+i=d9X1XVvDhe4g&es?Bp&ZJx7g^PE+i=d9X1XVvC8t2WPB'
        'wRz5}&2v_5p7ZG7r-oj9kL%(YqWZTP5h1GXLHT`D-H}Q6*JpgywGNrqI%HbwkZG+$M%`P~c7V57K2LYdC*6@3KB>pX'
        ')pP(8XIkqppVm5LTI-NWcVyBX+ex}3lkUi*J2L6}YS>EkEQ3tCo7gB-cVyE2bKDSBcVyBXnRG`c-H~aXm&@nrj!e2E'
        'ud=Prb~R9#bVnxLkx6%C(p`QwPj_r5>5fdgBa`mPRS%9ck-k+pyL<gP?y;t>s_w|7J2KfkGTA&b**r4Y{OF9Xs?8&p'
        'Ydy}iW|0F#@-nD9GL|QsM<$y`CYwhln@1+ykx6%C(jA#}M<(5ocYK;=3gBm%Y24;(Em>s3v&>7)e7D)}r0R}Lx+BxL'
        'Bh$De)3_s}?q!xZz#Pu#(-PNnd1FL<9iO_0#pcEsi0K@M&(gRf)3_tkxFeJ9$fP?m>5fdgBa`mP`t?C3Jj-;N7c99S'
        'sw`oC>RlU=bVnxLkx6%C(jA#}M<(5o$>x#i9EZHi`Hhjd0oR?FbVnxLkx6%C)cxwJwlbsc#Hc$l>Q0Qh6Ql0LQx-Y4'
        'AYS)ln`sC?#~mmfEO|+3COqTxIus<eK5)Z?XPoK_g5>^rIPyNDXNe#6es98a!Gz&KlE*rW4Dy!_Z_um!Po0#1G5V9l'
        '=u1<1WUL2$EoA%m?@Vso57~CgU+R4Nx(WS|+j0KV#Ga`p+@n{|_m_GXiZJ0GU9y_Lw555V3HPrShyA3iu5(See@)_N'
        'bN`TuCS2Pq-1C*^IKB(x6~q|FIMe&Jq0G!O@YVdWXdPaV{ms)epNUik8S`-tY8lI88OkTd{AusEn*6pZb+)dz@L!DO'
        'sSGjILyYBdEc`{jc1;|afsEsbjCM<mc1w(QON@3)jCM<mc1w(QON@3)jCM<mc1w(QON@3)jCM;*c8g4Qi%fQlOm>S*'
        'c8g4Qi%fP)O#M*nXq2J5U=BL|pMT%SMq+H|yNi|8_7gks{GR2^<Td9R&nFJ(`&iI2l}DyJalB|;FrU^gVq8~|X+O%{'
        '`beOCnHc>IV)VO+(f?G-a6g<F&m+WmMnk5vFy&)RfEeQy#B$swk1>8ljBz|-jGfZCa`f&Q>RyaYYY{T7MaZ-cBhxyJ'
        'OnW*q?e)mC9wO5^DVNV%Kapu&MW*!@nfg;(CeiJTS_YZwL8khV>AlF*9=Uv8JCUg$kV$uB>Jwz@2W098Wa<ZG>IY<;'
        'n`ARIPmyV!BGWuYrg@4?^AwrpDKgDdWSXbQG*6Lfo)V)CBa=OA=LIp9r@4$wa~YZDGBV9&WSYy!G?$TSE+f-iMy9!p'
        'Ommr-`il1MV(x|1_#`s*Ei&~vGK~c?#Xpg0KSic7MW%5_rhOTi;;zVKKXUmzyFw=0LnhlpCO?7d$93Rnj*IHoA(Kx?'
        '{t_|ykmO(e&E#_;lfO+&^^m_!Og<<1+iH2<Hu67_N8eG}hW*gwoC7qBQhYXIdM~bB#B}bX^CmIH0Vw`JOtBzhYBR-x'
        'h^fsK3sTGHwONj(<T1qxv}fnP&y{rMBBpoI8I73QMrSDMfAX=(|0E`#9GPOU$T-%s@BAKj>StU-sQ>9%I?E8#yXY+Q'
        'H<O=F?WFQ_9wesvk?Fm3uB84UrZ@xjr&@;hGd)XjHez}g#o36dZCa)nlr|=#jZsj0aPA<}oe|wb5z~DiGVW8v+Ium&'
        'Ga{z3raLBL8f&_fBE~g`m}28}Pee@m(!CNf-L=s@6fyND-P2L~>0NZssJ(YX#`rU}f#TK36w4*1_E7AXn8u4@#l+MG'
        'tdp4T6zCp=+D~^$#8f}sB@t75=q`zvbkQ>1v(UW*^*`MmP(Cr;B~d+8p6=0zX?*D(jhO6#?$OlpdG<s1O4JX;+B*o0'
        '!_yjqO!ZSdpP1T1@qglS(`U=|^!-v=BF3>M#x@W?Df>k&k8L2vc|?r!h#2RQT87UfVmY?J*?3!7iwXwj8mJA#*al*3'
        '12MLN7~4RMZ6L-r5MvwEGQ17M*aqZtd2Jw{8P6}&PV}GE*rS<^dhdp;#wznzeivu5F=TZ;;jG3#IjeC|&WlISQkiTU'
        'nd|{s$P`po<FuUB_$_BOuFF~7`#6(*5>uPiSTSdD?vH=z+jji#J62@Uml(?<lfKBLFEZ(iO!^`(%F`E_^hG9pk@b1{'
        'B9p$zq%Sh*i%j|=lfJ~%X3`hA+SJDCxtQ8)*pa2KSIE?6WLmF~DfWe&J2TfrOmh&K+KfzXMy56+Q=7H<GcWv}o5=Jm'
        'GS!Jp??N8iQ)vUTb9bd}$kb+J(gm4xM5eJrrhd?tiR$gAa<zuP_j+Wi6PezHTrsx3$_AU4CSqzcGU<X$IwDg)AX7hR'
        '-;3>`_af7Kk?Fn2^j>6oFEYIsncj;`??tBfB6kaYYM5Qc0Tv$9NxJE;47KeY;Bk<dWD59hh_-fskjeQZQynYzwXg#?'
        'dzwqvJWDfEF@DxIvyjpY*I<WB@wH`wg|wxT3wz?=0Ij!LNM7?@<aV~_`R(r3kh!9Vg)}w6Ugp!6%%!z1g_S<6Z7wC>'
        '(kVVzw|vsq5g+8WtMObj>EyjvG8anINsB5eb$apo-3lvp-s1Id>rz^I7jMs(T2?Z5<n7E|@?Cy*3vYj&DM~%LT(6HS'
        'pUUjb_5IrYy=f`ez2#;LssElECO@wG<#86$*z`10f{g=A{$(yjecopJQIzZ0*<A7p4KhU(cL3i>`J^6m7Mb3aaRA_T'
        'UU)gpWK)f|nb*1K`80W4kSk4JBy)T0&yXOQ*YIa+eAuS!7rf4TscABY@OMqzeM9CKybULL+mJi+woPpQLFUN87E;^9'
        'TQcWsXd!KI&5-$7mbsMuYM1g}2Xm?7wNRP;JLZ$t-13*X^-MFV)}qA<r|6_Zz7tJ2?vHlbN*~(HHQ~4$?w61by9b(Z'
        '+&BCvE={zIFyXkruTWg_?V4)BasNEtMjD=Z-Gt*lRA(dAd-cwg!^i#BS!?NI?mM~uvz!MXzb<oIUZzTyRGF{xXV02N'
        '$ehjVeB=_Sw3EN91I$(0&)e{6@kE&)@U}(lQTpKqug7QNO_}pIw2@2|jmjP!W+Rm?y+i4fR>h@}V^+vquUrX9S89pO'
        'x$jCyYb(!_**n@+YI;G52i}RZl^%8csO+JiN=SaK%w+qCtXx7`5vbT_Zl~f>g-?pz>UY{m+w#{`?AF6Z`Vy?zq<>Kx'
        '$xuPDs~3B0r4soRd%MMTsaHv{!_c3_rG~$h_+;Bk#U;Cjirt1yw2_8>t}b))d^S?i(n_7#=dGohoY6iXalXULpnZ1Z'
        'WtuscW@w*@{MmOpEB2Gy=Wt$Uc9ri2w9g&<U8xqY3}~N^cpD~Hd}=7p?K79RZTgibhFKMPU)9SNk2J|OY_f9zo$0Dr'
        '{^S?Ka9&STohxFvU4FKNkNfzjOQPA7;_NE7htEqdiW~2hXY+U)60<Le`Uf@Ge%`jPeiy{SH5J`|I%SKE{1xBhnenPP'
        'zvx$)=kq#0)z2^MRg2g8(YLsAhr;VD{<6HxzP!%YIm*1g%j=BXT1)1d4=;$}R+VI4U-zPT<)f`K$Io6Ay>Bc1`SHOe'
        '@k!z@`CT8oT@g(a-pf4q##M2!n=%&JO|!*aj>_Ee47ec9KAR<T%kvk+({18pj+k*#EHX7*@fAZaiS_m^RqV6G6|w7r'
        'If^~UUKO_vQ|xn0&1^B9*Eyq>1B_UFL3BNrW%A*D8+G!6c%xmMNi50zy2%&CEi=MR-}!jChFlVRM=v#XF5v)^tgnb)'
        'mdr7g=3~??`l|S4<V4eU-k(crWQ(mA+?DIs-MJw8Tbz;kdijgu_%;d3+&O$voNT77Aq}NVV#W0#GB<B@Ma-Y;BlE4y'
        'tK#*Nip_s_&K5H-D)VclpD6b4rIeX`K@wjy50<$^+hgKMOC`STd*HZO$17g(mr^pt$4RGTp52T42E~-NWpBt5oqQ&m'
        'fY1G-p`z#)KigD<uL)~jNaAtt0Fx76E51)YCc3WMXj;o{sqdrX;u_Cb(>!iV-*s7H#XgxPdu~gg_hpF=vu~PaaNV1K'
        '$`TtcRQfiH*J&NC_^A7Mokivc$m}@fnD}DVMrA$Zb-w5ntBi|TmYBbHrpyiYXNiwyDQiV<UT1@#8mvfF2PpR}OPu6f'
        'p0(zEK7UP?_;aNVo5$x%^ZS`%!|s-B5O4Df({T}seKC0P{P*3Ci4N^^4F!1lt=A=SYQLw3EZ$C2pePm#Qf$?g*Ll04'
        'V#5b{o%>hV$n4GQtku<0X2%TPPOC4n9aijqOw4Yr%#m1L=jA@i+`&2v#VNMhYJn)8oUGVzYMLYlKK-ebsdY>oTSBq<'
        '9ZQdkHSLtS5F3^$4jfuhd9NW$Jlj*5JCm1ZiMP5ddrH1sUvaqZn9T1z{KVt+56FD}Iro3It&_Q<d4L$U%unW{1DA?L'
        'Z_HFUWtmv?>IB7>o&}1Hyl$9Ya63PF-&ee0cFYvR*O1}PequqF1E!xvxDDU;6A$lNXF6VppJl%Ki@qU#CR;x4alMy{'
        'P43S$y)Vtz@Wf@}g6k7Z6M27jd>SYQbyDW0VXB`vFi06kn^ZsX<P>Fmdk^*(*PRWM*=uxw_$XG{JF=seisQYMeXUXM'
        'GV$gF#m+tREf;HFR>mlHl%E(|PZ^^SUZ?p6WsGW!_ZQ)ZGDa`v1c*f@D{Hl9>Qb@yjCaZz?b9-`(IRDB-dZjfx41qv'
        'MBzMr6(|;4`O+|++pt~cGI4arPlnZ8$Cgu;imA`d*%PjNw0(fMOlQr;@IJBs?k6^VUzUxs<$FO3KQZ)Pb=J57AD5@T'
        ';&*4o2CC%-ijhGtl{28UOx)Avlgt+5mx_I#n#=9%Sv)|z`m>nKMc(;|W8Rfj#=VK3*z2CMk1W08E5_eb=1x{!FEPEO'
        'GT)n5>Lm`Zq^uQ_d-oNeWh#5|<TeAu-d~T%oH%@tSa#BB#U9oU7G1a8QO2dz5b@zmWo~*m@DdxwDC?m^onB(2Tgp0V'
        'Ke?|cCMxTv!>j?~!VqO$wLdgSoNIPM@socJ7A;ySV|{DI5V5=UMANErybZigE6+Kmj(py|sNGBa7`N19R|wDheZ`RV'
        ';id}(xn45|h%INvnacBd>K!*oG`!6+ZR56-_=DG}zhxTC$7K(%bIsjXdFN;^aV%5(Nz<pE;(-B*pE<gGUop9l;wx^j'
        '93WQE+bMfc{XydBU&=hv%@{0RY^}_rl?8{0v4xa<-_Cc4IMtzol7Dxw=zdJu%j~=di7%%rd))lS1H?N^l)dk;JAYS>'
        'GT+Br_7d;SQ^xv<gO`}W>+D^VuYpU3h&OqiQQRI3yw0}Ai?b1Y@7S<tkQg^TKda6A#DdrPAmFRvG~YW0^Ew|t%Qb}X'
        'b*U|{bMAtthWlLiTf9z;;nST0-ggimw`ri>G2L8p)Tn-|pO^nKu!fqi<;t<{Y8hnAZ`-7dnoo@Rz3eMO<X9&;pBVEE'
        'AId?=dCqb^G1aeSdY1BusUG9xO6q&H+<u`gcz-m=WwdM`RZeCsqvhi-ezA;Q{pB)RzHd<smUiwhmm#J*ix<34=za>B'
        '?k}|Y4!k{79+}EG<n<47A*TVVUdU%3Hd4+4brPfsg_sgE_e+rK?C+(-YMv!XnKzYvJiTqA^yJfOnS+88r4p<6%A9sM'
        'Q40N$BJ-?ciIP;mj_gZBI3-BscDu?x#@FQu((SAcvhUI7eS%c+z+~AciSCgo&3+yt`zl^r5~Z^pcFI0XkrRp1(G7{R'
        'Z!_^0&v&e&#I<;xp4(hyUcl?TpV2`%*St%RF7BQz^A4{>$>*7}&e(2Flsb0YDf6z(MCt3sM48{+NR&!dJfrx@wGyO<'
        '1ux3nY;l4V|Kpa-i4PN`Inm18i8mxl54+}*=U2&qM9IHfQJKHQCQAM9m6Ey2(L`x##ga0&yqPFHc2s<LAKoW-Vio_;'
        'eM6$Opp7yI%XdzcmbSYlv;WHkX;-<^GA|EEkVY5HlsUa_f^^irr0nZ9=XFkZC@lNH(|Dbh%YGTqH?G3#ykhgzfIf2p'
        'UZ-pRYqBpri`VIN?v(6fFX451ryQ4k?<2fU^2rz8@l}0w3-J5x!yocfefySG{Z*eoY@WY*7C3#-Up*uEp7dAG4uPEM'
        'Op(pY&{<;-f0oW5-FTgJHi_czqBBcD-Ud3$c=NW=8OJ%wUp@N_U*oTyiFyw9SI<g63;U~QsA`dZ>e(v4yPtaI^1tq@'
        'p2d#b^i|JjKO6h0XSabn{nRtvbQ^#5taoyRzj_9o8s@K_4VT9Gt7k@wd%o&fvM<+#&X~@J{nWE(p=$o>nKW>|zj{`^'
        '$m^jqY{)5p^=!M8Go5*l@-lQ5p39%5GxB%dpLBMv!{0?`>Yls}bk@eU(HXp3j}Y~2e(_VVdS;Ic3RchZH>w1yXMFFo'
        'LF(CmdRUMe6WHMs^gC8CJV=cp=oSR2v4whvg4CFUf8k&?7U4KASdCGfe-W(4F8X?gs4)#>igjG(Whe&X%Acj!$QoWJ'
        '#Z2`4T@*_x!rMSG7BAj5ioG=Aby7@bA+M8SHM`~pt1+DOg@V=Cj%Qqu8uKYQKS+%QbsQF?#)u|+g{ZNk8y|wzn9|&3'
        '!D_5&c*S5f24!<1NR3U6Toa_mtUP)B6wB(y>!%o(9nYuO*I?criizFg?W9;)G;cq}(0sUF6k9`m-&Ck9$M??vOjP6i'
        '7@O_T-9pZ<^)^vzR{Wge%l(rmB`=#VbK0duDQlJDlZ@tT@`g(%<uMw|Ssc<rj_(<HnR~6`WS+sFb-4Ll=1RQIY@hma'
        'tZ!1`B*`tYgv^<|4fL(u#rc8K$<3etbuWNS?L?-S;YHpL6iY;=7$Y*p9+4@&jZATGWQvC)Q=A-`VxGtpk42`qC~^mV'
        'BlY{P++$lzC2p66ho4eK{e^k|V)?tByfVn7Z~i!63G?Ybg_xfG``$c1pYNnEGU<y<`XbZ)1v2T2O!^|zJqR-Ci%j|='
        'lfKB*9&B6X?r#ktMHC$yZ?Iy2Gq#z^Afq2h`V!+<e>kY@ac}P(krwzU<GXhJO4TO!M1-j99OA2T+ao^G7fIRoKk{cS'
        'M<{l(jz3E_gU=G<v&8spS#QM-M^{UdX2vUaXe^y1MP5;CwKTWSVFty9Cvy8V@1@vw!xxEC6?-LClX#!+-JfbIcXqrD'
        'o_TkLSBI@s?+~#K)c>sq2C4Ut$TVKaG>*tLzQ{E0$k?}J55zPUlz%-z(TmkikSHI^(A_06^#d~XCo+vSzKd)CnQQ}@'
        '?thWVmXPVb81*H_en{+aT;`3ue=fQx=agm-5+&0@Wj%@K{h3x+S!ZVReh%?e)*lDn|IX!<HR=Q(7rFz&cH$iAQM)Vz'
        'NTKo^`J0VX*Q;fasXY$qK5E<09;p4H=lxZ^kV#);>IY=%A7q-R^e$v<1C1A!p>af}@kOR_M<#nfCOeVK=h+XolNj4i'
        'a}eK4jPJ#<zPnfH2eb`h`W|WG`eo{OO33v65;A?)giPPu;<vc;?JhEX6N^m03qYpd{UOtDqmb$QE3A{g%R;8_wUDWu'
        ';p5h;?MGhv!$J98u6nX`-`PUu5@nL5k>}4U-x(H3mh1}7mwD&cB&k|jd710HPLf7PNb-5-;L{}a9CYwml5{1aihTBo'
        '=lLD$WXfERmoIY<l;7F$dWu@c$vlYH-!bgD%=!6yCk?GH_gf$5Wa-rU63Tb}ylqrJo}1|R5%~QuF@CE|jNdsE<L?OQ'
        'S)3#E-R83UN7Ve3TZ!uT)hV}*sJ!g{VU?Y$uTXhU#P9F12c|Al`F$1t-{nJmRNiIfEzvjITE;TO_$)EjNsRAO%kwr6'
        'SKNMBWo$F8^T@Oo(O8q+(mICu#F&qBAD_j!k86T_ZsltNt`*3*R^S>Uk11b6aBV@xwM7a(D%(H?KOe1{S4|%4qc@dx'
        '8-GWM>o%_En2+l@uJf`@@;Y(-N5=IZ_XT9!7jVCjZIAC4w0`0oq;(aU_H?c8*eA4hp^miPBGa>|FV%_sx|_1@MU+pF'
        'Ixbb#!>`r}QnPu=I_YViAf*mip!~+|%@L`{OyxeJdCn23^R8p^?_oo6KjnLq{M|3-h$~9Gs}wIIxwVwnnHBumdoju$'
        '*M`^W(CUTEFZsLNUMhRydfo=yQ?MS~Q>gvePSOjRbVvIn-O)D84*es97BPqPDb`2JOezm?JRkWUKc}y9Qh46`;YP|o'
        'Fk4w;U5Bia3PmexZ;;n2>F{x7O@7#BmDKyIzswGeR!LumD{FWwr&VgK1Lu@yUaSN8M{{LeZNtmNpZ1cu3V*iWw`7^G'
        '^E$&<D(mxN{;pRgly$ofZ^OFV%6fij!YXNLZis=}`JrL9;anb*?lc#WZ)^^dHqAT3sJvC|UX{l`@>BVnS51{^f5APJ'
        '_8nx}kC5s99hvqo+H>V~j5GZ%Uh8`xtKTefraee5pSL$5)1HM)dl~XtuJ5tDc53^9bf+}|*=|UnypB;B?fBxj6YKik'
        'GHG?kXUX><rhSBb4`TZN8z9qugljDAQ^@okFZo@>wBM26MNIo6`CY_C`ghBqcCP#ql<~Ljtp^6Gx*t8`D^)rctCqRE'
        'BU7BYKcCFD$F2b}=Krlb`5VNfJNYNX^bIpI>5h91>ApYDm%#oZAA`!1?&OmYlkUi*J2JMJ+Iiip9{jC)==tCNyl$0`'
        'G+<dFwM?xxZ&cepxbm{vCm#JjXZ&sR=;x5lBa_V|lW(T=*^ue~b3#6nJO??G%_Eb4g-kXtm(R0#WU_f=vU%ixY>SD1'
        '>x+A(I^Xm5O3J72opxFIsNX>$Q=Q24E@aXjnRG`c-H}OmWYQg(<~#Zxq&qU{j%7%9WYQg(bVvR$u~0JpZL|BzD%-_E'
        'nVD@^v*)9rsq5T~#vWnNea~H?{EZ9Hu%;yhFFydAo{nP0Zwv*0Ls9sgZ$GT4=gXdC4S-PtO2V+Yd!Xr%H7q@$H?*Bw'
        '0nWbJ3E#tZur<57!{*i1p~;x-u<OiWHg0Wa813f_EBbGRW(Uu*ZHrn%ZdfB&RB8*fyLFX)c+~=&au*5o_u|Ly3~VDw'
        '%I~!?LQa#MT5(wh=A&%cwi8tNxen%*%Li$q8+eWT%#QbT2eY>A;76y8Foku6r>3>A%Pv2hZ0Q0~JqN<3y{q6sZCgk!'
        'Qy0u8kAwo1SAf{M92Bsu0S|&E!n6%RU_ZDj+<xZ((%zYH$2t(c%&!ZFACv=oX(6-=2!PJ(Tp;j5Dfm8V2^{|E3-u2*'
        'gCVBkFkxW;RGR4n*5_M*drT2XIAnxE0~*7M+)d!yI+WdO+l1|BLm{bwZ^pin>tR@GALi3w03=nO%X(Mp4O`j=v+aet'
        '!yw<yY|fWXP$=O5^L)}4wuWUg|BD7#mwt|oXsws~jm8xJTzcu`zN(bsqRK27C}2Ly-VQ%lWXT4Q)aV`aukQlAm*s<|'
        ';ZCq-i#2Q;Umcz%l!jUT9N^^TO3=A|IoS86CRA%u3Uq}Vz@%!$;eO4=(Au^LWVAFu`FsVSfAw&1|Hq$wZ4#LA?Z+Az'
        '*vN@>nmhmuL5^%(?Ezr5A~3`A)*86Kw-ejYuQy1)Ix=S8TW<H>k9SSjW|Y`Y{KIyl)Q&s-Y4v<=<pjmM7Xd?6H^^ZH'
        'An~&+tooTBvTr&<vUL%tZ18~e2KiuPNe{U7)C|_|+6Yxw&t*?)g+u2T{>(md1Dx4Bft6Xk5voMaVN;<fE40@WUb}>4'
        '^bHGvW8FPihpS!TL%b8~xuydgYPCQ(S*QX-Ik>hJTX^GZbCTM8l%dm}889Curqg3ZIgJw2&t8VfX_T1$oZCoFqa0rO'
        'eG2x$jrIBTBp*9$&|^MI{KI@={L}WE_K)(k&xBVWB<G{V^y1OpavCM3u{||EzciwB@|b19c9Ep~u|u}YX_T1WXgDRO'
        'QDS<6`8zp{64MUDie_LMWvd!a(Eh`FHr%Q@Y%cwa4S!#Y@1d4ZqlFuMy!ecH?OF@zecG^JOT#i^W`}^+h9a!iP*1q%'
        'r(-8qb^t?YL`KtML2CZB!cOd$X9wu<#X(+I9H(?*SA^D(J)W^y6B)!jn!xtgW8idg2<tSUIh1h>U_KR^Lw1$LY(raj'
        'I681WJ5$gd!uqdbliZ!*Lg|C7fmwZcWwnQ0a;OU<CnT|lBORgo@I%aRZB6)Jc1itA{f=^Gw3XcdD2r!3W|bOM1gjUh'
        'EbstdYs$P})2^3<oMZP`#_%#Qd8!3e47P>y6U@MrQVfnSF9ILt6@!C;R<LfL73|()2dBnbLH-?ljoD}c0msV2wmue+'
        'V=4pwHow^IJJsOT%AYLjc4ctMeb3UrIl`ui?^%UUwc*6kXKahT8#uRm#(vs5!_3HgtV4-4FtwozyBfL{(nhytzGc=y'
        '`#PPNzs(wGRn>*L9DHPmdDseW?b)3%waGFlf4YRc{%jRoSpSS>@L@-H<{aAyX4_9^R$Cjwk5+-~Zm=VCe;2_Lr&Wh#'
        'oub&-Cza*-9#_WOh<$_-`(>Bkg=W|<D4nldWjhy^hYm5<*{%dzsC4QAGflIHvHAXCy&Y}9;@CIVpoA3+`(+99ewag|'
        'eKFXP{ex|ED+QiM-m$seD#DM|PuaO~HDKSAyDWBTJ?Pct3cK4r6s}J!&mN6fZMYWc2C?5#GV+&M49_}VHbk##0G~G&'
        'V!qyWq4TdgtnZ{6aA9f()^K2D=>B*dE6}MtEQ$zX_nb?@eA}I@kXt#pSuB$68*dLiiiNSCy5h24TVk5Z`w_}4cSEx^'
        'p#|i93FYTw$63BtMIflj8CLFPA(%N=Vy@N}AdX96aVztKOV6Y1^}(XBW6n`_V_#8NA9J4ly84T`-9OK6FDVKQrslA)'
        '@Hg!3{!gsUoE+Bql{viYd7ITQQUoGgFR@As?cj>jNu~=g592IM>}rJ?uy8~&n>92TY+I!mo=;qA=r+j(rUYeVv`tz7'
        '!7tMcGs-){>dQY39Si?&d&cz2_eOc0Mp<}IH2bi!5Y&B<%$la;hx8titohhtaB_GNsO@=~RU1$ojysrG3xgFjXn*ow'
        '?X#R)2B!UtSIbd*Z+@==euHAwcDtTm4)vW@8>ro+$BH}c4K_0zp_ToajJw{`Red`3++}z?tfs2h@vm<UhxS&3?jAXY'
        'hFz+FU1+>8rbjb|a^}oxEbh^0RZ@PBWkuyQN=#>Xy)<ANC8ph656Eehm>$|aKu)7vICBldxf;DPgt=cT0EN9*F{e6('
        'pu(3zg8T4e9_P=NQ)O7EbPvo&8JwKVDhGdM4NfI6*SjB>?qC}0=J`v0|IG!Z1e8fj?Tz>zl9c}=yoL$WC^2oQwOCH0'
        '#B{C4(Q+DPZVfY7GX65_*C{`IyI^7;27hNGzMYic)ot%Nc?|c&9AT@Ll!6|?QEHmTi^gYaL`5(g7paz`aS~oG1^e(4'
        '1{xO{r^h`V3^N<nf~I3GX0-B{td7&15~~ay9jdD1Q|<NzLsjdFaH{fS!~9ZJpxI1Y*4?rKlpJcszWlI<^rtSY_WRPX'
        ';Yw}R@~JJ@b@5`lhb17lX?s>KyBK`D>CLjU3d8a3v)ICn0#MIBgvIPB0FjNCvCS*Y|EHY~ud|(PA7lmx=f|+bBHvi4'
        '>~-u}V@r4upTPRG|G=ajacoz!m#omjBdq=753K0(qwGz-m+b33BlCFwi0wXblSQ7r!`5uS%CZx$ve7xuS(m8GOt|`('
        '`K~+7Y|DOU|M>8EVDpJJoGz;UPvdcahdJEon#dZZ7l!5aqgm;jwop0$4)*y|IXLrhBg?lj0N#k31iK<l1ltqk;Y{4U'
        'j0cy8L;vjh2K3onFKsXwca?yq$=40*))ocyXYP9!l>L{4N#=02Vn5a>?lW6u<If5fFoTXSX0U0UUo-57!ka~Tev{m{'
        'aj^;WQFbV}kM#+C&ahubRDHtQ4Bf%9hFxX*`fg%3C){K|C+udkonEqghj+{ULH$JivT(~mHmmAcwO`EoX0hT=jB39~'
        'tFu}9v3Rv#e9t^#W4G^D`=h?@3oE^No7yj*H(AJgHucZ-q$1GQEm-ZRdY9~=fb9~szlIg`g*olc8@=>}jm}Ya;Be(x'
        'hFM~NSh74#C>U-HXI2k3+~sH37Yz;?;%8gJhHq~S%SY*;%ak(gXw*mc^;By%WA+oaYxfWqXLnETuUT)m%Kbz#?s5&e'
        'zfist!dQid$62q&p{%UyDOPv>ZWjMEjYYesvyt&JY|@mo?ECVatl|DUZ10$GcI$R7>)B=%Ltn_edVp-RgDmGVOVJt<'
        'O(WRZMT@~Ud5o$0nxdwL=KQSf^f^Ok-3@YH2<h{4Enx1J=fck9U##8cS%z*KJ}}RXsfJ%Op0l3bKMec3-)C3LI<o$i'
        'F0m~gdoh>e*Vwq-o^0Hbi_GU^YZjJrQr1WO{7cq@WSxhuM$AV!xkC^;Tp*QQHLhZ&4T)?>P7t%qj%7#h`ZD_m@vKSW'
        'GIl94jg|YgjCGiu#x_<BW1Cm*VSNg(WlL|SvGR9gS?B&??6!Rd`_^P7+uH4dY=iCn?z4HfX0gJ?H|+BIVQl1g9n|aI'
        'g{79Xf`DSpShw!;VH`VYTIkfu^nHc}WS04racXf#pnf3z|4H{Z?l|$2Q90_5iub~Wj#-}=>Z31dkjDq*;qXo@H9U<y'
        'd$f?DJ#{gRl=Z-WPb}gs>yPs9cDil6!7jxQVM#qtvq{b8tL;Xg6@5->|2E5StWU)zsvZZoT0-3QYN|eI*Jne?{U1%F'
        'PZ5XZCY+Z=w^)eJhPQ;GQ|(L-SLCuGbz=0B17ENMv#pG4JKkqIb6e@}pQs_r5hiQ)Ph7A-lJe(tePh5hN=(<PBFSl#'
        'n7%g6M^2-}^s{-5<uuA8Kbted36a%$?!eGzv;1C<jaZ(*aGy$@ysSCyTO`q6!+ezWq@nCt@_JU}@?;kCCQ@!k-Inc)'
        'C^ygfVZ{1LQoe0%Zxg0bVtRP*XgQ4%)BVQXlG7+3%skILfw7yd(wSMSF06g$V+`j-@ZNiD-w#LD`QdA3o@CFKhUlRG'
        'bPKjRYZ}~3E|;;e|6bFU4KG;DF$Kknz4frGYFAVHnGcxj{w>B&-Lu)uC~M;(%lqusu@qs@!>cUwemh}D!?Wyb>>$I3'
        'q|+>`sH>rA!K19!_E<yYdXeE-E$5#kHX+%PjU9WKg&RK@q7(PCVFMi4WxFWW@jyxT+-o~)-@XRx>ac}%^XtVLrG&5&'
        'KlDtRu#W9;o5l<cLs_ujXx3}WGPdUDWM*LuWq20dcXJv0xo|OiReLeZiQdct4YSzdrW;s^+ap-${R8abx1kKC?_uLN'
        'bY<PkrL*P<otZ^+BEvIk%)KmD$+|Y1T=qJfebSCOdp%`4XX)52|1a$Oh-`zU*<=vDyJYNgzGXVuDx1BKiiwBoxk5yT'
        'a1*Y}&&=FRRn3mFIp;bW&)-R6xMnU$jbXm^Jq@<2cd}_uMZ?Vz>)9K(*9Lu;mGXS*^t78iPbyD-Y&>SWM~~^gh53G3'
        '$HgG;r(9O-yh~qZ;xYr~qwGGjH}jev!sg%U#wOkz#azd=V3Rt`V^2cIutw2+Sh1kxY@E9XOH2=EN8i?Bb3gBA6{GD~'
        '^}4BS))*aoJp43^Y?p1=v*i}+VTv(yyTIp0*#LuK*BE%bt$)VX0r@g2*=DhlS8T;WB^{yd8_9(0E)-f~8k%{C&2DXB'
        'vfjCu4Q}h0mg2LOU2gJI7(IBcs^6&=VFo-KlAb%FG7Sq#db2u0adxVAFsm}G4BLM?koAq#u~l^^vcXG%xm=&eu58pZ'
        'jG@)KRhfB>>cd`#G-W|!y%}`w!45TT!gdT@%t~G?&qi$G=gZ)Ntmaj|m(6%$xKJ>TJ$-I8tOk*78oJ)#HUA>p5;wr`'
        'EBXPmh$vzxwRSi(FR&ov!Gv?rb7S=uZ9m(vV=zqJ4`^SbeUAJuI`7c=jm~ov@1Xbx#i1xJHE>P_R4=55(LW`)Zr>Wd'
        '`yYp7x6bf&MHb{w@q$skPQtq3eW7CdBltFMJ%o3D48p68(083>i<U1+v>^Wq+k&#y)!nk(_%u$IFTbbBlG&V)W!<<-'
        'vfSqKP?p7=p3Ac4i}$L;I_LfRC8yinwJ@MGyH!w@shezMIkHA6S@xS%PL`Htm1P+dSVNY5>>OojzNMioi(7cBlIllE'
        '=U|FIP+W-Op%fpbcpb&H?zRlc@Eo*SjT<?S+K_S2a|KZRg5ni)ex~y$oomQnCjXfHI`UI!zo-3z_6g@Z6Aa<GeGEps'
        '4)D1A`3%QTj)wQm78@q?a1vA6nnS{>Y$4oxtzpU8X0pDo%?+wdb?zcyKFU)U++|sMqr3d?_O9!o%>wrpB}eXIOHUVQ'
        '(c?-aYZ{Zkg>Cf*h6lGFK;+3|2CoA5;8@e0hUv#|!Rw)O4Caa1P<UA_!`|4-K<h27GdTYbt>42?o-MzMP2Al<m6(t3'
        '#B~HEt|PRb(E4(@^?N<;JG2kczJvKFvEFr=Bjt4_E9-_lmLw^^{OWD;Sfj-Bf^`q%G)k-o&t-H@qjMSNqr~!l$?fI#'
        'cUn<eS^x4R=2KjU;usk7AxZh#SRKV-wXr#pl#hLZX_QYMm}I$X>~mSl{TZW|^|%x8NH}h_*MlVG`&EfBU>YT+uXa5v'
        'r%__M*5dDS8YQL+mw01DdE$Lb6Xuho{C-8Y%W0IDKG5ufoJNW1pJRW?X_RvPXG&$r^>c~+Sk(KDJZ>npegvko(gy0y'
        '!;590?7FjBMvwg)(n(VOxXN!#m_~`|^F@xyX_T0@>K`DdQDS=YwN`Q(CBFaC+|%;7qST(lF^%OjM;#YXP7J@O$LB~='
        '{>}V@446hKzi&ghoJNUh+$%7RGNgW0alVf&lyL6>!}i8xU|jY3pb8A-q=i=O$@`ifB(?b{3pagkz<iRF?><YC(<m{G'
        '@5MAqOk>;_(<mvPtBv!bePRCJabaz2SQ~HF+9k!KQBpk^2S)k&$qW;|mn7wPOo)`zC^79Y_oSRgiRt&v-^yu}m@Zzd'
        'Xa=TH(tQQWU&VS0$GzQzVV^yPoZKeDyPs`^*eVA3&!K!<IS>DB<FH1;r8m8Wx0_vsA0x}@QKockrpJ67A1oKJeW4zo'
        '>yflvkM(R=yGD=CqMrC3ntwEJg?{Vw8y8g3zd0AGx60P*@j0xkiTyl1)-~6;pPYy9!MgCh_$<Zi>5t;<*gll_PArdY'
        '_`Wb$ZWGprZN&OfUwj|xkMF1WF^$QOqnp^AH&(ECXgqta&j;;G?`6*R`Tu8pqjJD1cJs3iQtR$xzJ71nr0bhmiN;?U'
        '#XE|Pk7KDBztp(Lw9Jic-0A|*a+ELoTI&e&Ufqk83^~TiHJ&V=>&Wk~v9uwxblA;Ij_uiyky{y^udW6P?EZi_<~Vp7'
        '>*62EZYKq>0{QkbzeI0V_vmK!_x%s~jVRGyB>$28Q1VO3PbI&V{CSE`QoK@Uepj#ECs1M;l1_`?>M>U9pYmFkjT^j_'
        '%RSriRF)sQKa%C{tb4K~Kal)GlD+!dumf9zRX>s>okJ<UK=B!hb7A|m`wYsV4za4l_Myb~{cM!rf$c+y?ZfieK9tx#'
        'Ih}WYr}O;ZaSE(=R#;&VT95JlDDioeo60<vCDxDf?uT4i;`{OL2A?B|_0V~m&e!CxlmAZsJo)$J_mkgD{y(n6SO=Xe'
        'lPA|u_R-+#vJ|qa%JNvH%CfB3w~{Ppt*Id3xZ!go$<`@e{r7wz`_Rq{I!96a>HJUe0BjHKTO?6`t;BxWez3eO+s~>f'
        '%Qwv(<nrVHsUl0;{ncdo_c+n`(0E~eIPMfD#`mMd{y>TKp~U_`d%*Xh#Qs33eO|VszvkKBaW;xWQM`lhq3PbAz61FC'
        'zMJlY=^mEuT`AsA_c3%YK=&1>5ADM!aXcrjx+Lp^Y19uT>WdQFJ@JRNe4m1n?vLm`iSD`RUW)Dk(M}8Rx#2<kKiWG='
        'w0F5)K7UZ6y`#kWh3!ClM~U-~o=2JP-5ln2+zjV#-C=H?g8JP8eaC?JR*M~*srT|nJEgIRdDYZ=!<NU>SQ)4e2U{ev'
        'l*tb2y;zOS``8XsNjQ3TAA25M61*O5V+VqZsrO5C-;~mB4|_ek6ujLT!kXSSQ{&pE#8u2A(F_txu3{a_n?dWhE7`EB'
        'X5e-*m~C?V!B#vDW_ah{?2-?=FzPv@xG%+lPtIJ<Tz36r+q+L;HuY|*an8eK2eXg+&aibu2D1~J&ag$1J=y2W$JDqX'
        '#Sshn^kX}#oMY|!RA=ocZc*bPl1)vv`NURreWdmB@9#V4o}TXK>D)#4_H-{v=QFyuq<hT2zeAw!0q8r0LNBX9v*E?n'
        '?-**IFAu|Klv2NMxO~J8$^@2Ezk7JMu?VyXcTm5FDAw#3tCm<x{Z7KE;wRR!WnG}}D8{FrVDqOmfvY1kSP$#w>h~EK'
        '4}V*#rTX1Q#d+&lxmxXD01IHPnsolx_Z`D4Ok@+=cUQmvpzkH<dkXqqgub(&bLijq=5*gn_v~~ZO!w_{UrzVu^xXq}'
        '=RoIHI?vK~BH=-AS<_k0VD5B^1$=J|bdOE<)^mIP!|e7~gjM4lSjYNRpxo<U2D6qm|8>9m_`HEtsaQe1XC2dW2>V>b'
        'UcGM(>=MBGf3#8WUB%^V*q)0;z%^nmi}5X@-kZ`r>foqkw(q4SB#t=6z6|)p7S~Q^Lw5dR^zU?^+N|;ewz|qwM&;;U'
        '^?Tp9%%Hog-me}WW(8>9gW8+H%iEX#b>I5`dS8mM#BS3UFjwzXHviVrf5pM4wT@!ve}=Nxfoqvt(`{<}oZ{xwn=ECg'
        'R_y&(+`V)kU-s<5VYVmCgAJM{sq-?--oPea6WPH}RoI8DQ)>MGV1?%fr;pdwdx8Cp_8Hb!dc=NR>t=Yya{qOI@Yps|'
        '@EHDC^<!uqqwgVhWF)g|&+0<ACaLUc&APB_O&SX+TL)GyOlMt>*MffO>1^t#n$U4fIxFi^LtX#KUg*9b?<5XXt^lVR'
        'U1wjeR{*aTH`(@pijer|Hj6Q@1n1N5vHf)_L4j@$<uutDt+TZ5wolJyLw%Y;T&HWy=|U5z&91N|Rhz)Etryvg?Tz8U'
        'v2*P8{KhcT`3#%AyRmA=G>>UsODP}NO{p&YZ2q2Q`8&dbOWf}HydQD%4V(R{9xPe&hCS%o09HSJ!<zaxRObclW3;cK'
        '#C_v$iTgB`BRj2LK8+1^)`9<*6y}ksgP*sP*~G18FwrKNjZ4S}K_`-!^xPc$N++`p1uRv2r~QHUi?LrLScBZ6P-^Q|'
        'hTrO89J$c8A~3&SI7?_$1ZrAuWH}Xzz=P83S#S1xKG8lx_od6KuVBkM764qUqZ9JO``N2l!H1R*)+v;&J8J<WgF{)5'
        'ZRT=%(#m}5{!{SLK33N5EyMjRQva468M~j=>HAK-4;;|o09&&CHQNvw#XbeTXC?YZvvmhPup)u6%zFAqHsop?yK(5F'
        'Y}22|e^l>TY2U$kD&Dy+cj?aJZcA);8BgYWM`U8Lj;wJFkxdJ2!@}NY$bRMgW+Gc<7Qm(q-^UiG_%V#rKiJ^QdMrG^'
        'yss}|RU%^8sfZ=)dh$WG{@xPi?R`kyw<w+;+NlcLI&44N?puvHb=k)br_^A@4)0-?de&lgzPs4^N41!H(H(O7NZdAc'
        'zoYm*#k*^^@5_cKuVCMc4PY4ea=Jg5W%UbXSLcjizV55pq7q}7=d9JNkl92Qu3xR*3s5|c;&Zs3prklni-IOqQa(!G'
        'FPVCbt5JN7;%%6Z66+y}|Bm@LHXV}7ksMX(sGLu7br~ICK1xidB&EpZQ2rfHt&=}OPNT#$mcR1;qFf#&#dA?=&ktB`'
        '(ZFAFIh5LXC9SRa-6wqqD&Je%r^<c=N^P7G+l~1svD^vQ&vH4G`0uC(rcrL0y97>#-vD9zVtAXI4XG|mAnL&lNHHz}'
        '50@KI>D?00@4gNt%zdF#;p=er<r4TYCmV_!TLJ|wv%zKU5^#yW2J<|Z!DHJiFz-wt>~pyU<G(G1Yw4GvQRXt(G3*NX'
        '_YQ<LVOL=A%RuNDbp<|+Uk;VFTmk%kqRGN5u&rzm<m+<<d|KEGxK`lb_vdAW+E!&{*`r1oS>nHA9?7z{o#2DjCa7@D'
        '6ZT!+2z>{3gtal@FsMvtI5~I|_>b%Yg*R`40_QzpS?ne#U8<X$K5yS0(k5>Lm+bD)$72&LkJQ7-q)70n(G-fjjDXq?'
        'Js^LD?a;B80ITXpLhnlg99XgqPJ9#~?tBEW(*k^Rj)1he0?bX`sy;{gMal_KcJNm9-~ZRXSzu{jSU+$(^t2cR<(ziH'
        'm^S^O@{dSpeW?$ud$t{#_38t2*X@9lE`4A|yPa^nZyy--&rY}!(+3U=+64jDeW7UbE~xOW1GFu@4`y_43kfZv;7&|O'
        '*fV7x4FB97rkVD_iRgAP!DlZF?AR7+PuL4LtlGeXg?quhSZf%&cP|X?)(Q&V+zb6$Y=kod&cK7-n_=X`ld!nxCb(qG'
        '0@si0p=r}oP;c@!_&GWY&QyzlajlL+F~_ywmVFKm+*=KihtGg+(h4})^%88Y8Ul^$T~NoD?4w}TQm~(NS+x_gzc=rE'
        'z-V(*wZnJ47C|$o+t6X#eCS|z6M{-jhcjpH!Q^36p!A_T@T%B&STXz|wCOztuD81nndZZx>$iVkpXU$=zxNR8eD4Rg'
        'p-;f4RUfE2=P|_p>IdVGMnbom9+1*wyE@KfKhm8JuxUuRYDZgk9x&|OavQ{q!Z7(p3N&3`7=9f|fgxR^3}5HphR8d%'
        'P|7n2${n_avGtOmRhmCs?64Z*PX&U9v=XKq353vXE5U4!Kh&(V8miw2fxS&b;K5PeFQr3ZvUMg@c-#fvemf4g_jUo>'
        'OT7(!%3K2>%p3-GkB2R5brAC`PQ71nNGJ>^PR7BaxPnl2Xe`V)Zwsyv3xm(ufZz24(DP+Eh)6mB@lWibZkPSgs8BU1'
        '+;BexRds~eU3=hp#oAz|-v#R|E5o|udjNfa2a!AAh)p9X?-HrbhwYDhf%TU#FrM~;nd>(|*yG`F{mDA`dVdJi@m>S3'
        'e~pKhgV(^#pJQO{r&VyF{0xY>wh9{9PnF01V3P$<w#y1A?lu?3Jr05;dwszFco4YMTnyI+1j73Se|X~&2;1HKVE&~5'
        '*m5)w)*T7}yOzr!r@bFUe-mNJO@M0iGN5^JJ-CHr!Rtd_5ZiYp^xnP__S_7F0@nh-$y$Og<yxrg(Dn0O;73{%%zNDd'
        '`c;mBa~(Rtu_OC{&aZS{ojl;19@iL@xQ>uKvHpu5*O@98Kgkl$zbG*tgyr!b0%eQ4IkLoaw48oe3YI6QK&{-epnsVz'
        '>((K61FRL6!s5eg)pZTyIVd;et0GH`lgP0Y?iXp-J@3z3VcE}PaK?HERPmJ{Gu;OoJ_%Ce5EPd<{qzhZm8j8T>3u&a'
        '@aqPIRrG`77p}wj-1BhNp?Zsa1p*=6bQNqf0>Sg$H9#G4?FoKcLY4<t2SD}q+0c~5XJGspCB~(twFgv5`53>(G)hck'
        'd>hj!F^zF>Oryj!#^+ID+#d5uQa;A{F^v+_81Kh4N=)PZ0H#s;WsVUr#)NGqiG79nC=V|2lJikw8so^AMu};Rt6&=M'
        'K~Um&P@3!j(|F&6633O&`0vGU`^agOn7**Dft*H3u_jDY><QO&xt_e(9=-?r9wpii+7-$Jzw*htVE+G~`^VsU{R|e('
        'uBrEsbYJ`Ty*Axv)BQHxXVd-mf4kSdXm<e8-WcKi$H(BUuh=3vdM_+nDZ%q8k07!@r4|#{?}Rsnj>G*I_hHwCN-c60'
        'Z-d@`S&%*IF6<9?Xc0DcGnjszgs5s;pquk)IQ!rhoE~1e#hjk4Wqof)beE-}c4Ot<FSxoa$xhESxd_FQtF_Q)2Z3eG'
        'Renwhf@$-w0OdD`I1R(+)@aeehWjbiZbFkwOQ2=<TYzycd>-d9%6F?$Wa;C+RhEg7zOuYi&P$fzmHNZP=qE7E&I=l}'
        'dJYeAQ{m~5x-DKzGs2_wbz02YIRIjAJ_Y@z_OK)U1zaDK429}CwrCi<A9Ba0L7AF+AlWJd2JBi2>wGSQcYS|YW_=Yx'
        '4laRto326Mrd{D5>!*<B+zxi{dJad&hC;%p)!@-11S(El2Rmx`!=cgPP@%XFlzX@tw!NDNJ_8~Ezvp>&EfQvR9u14S'
        '?t<iXL!o`KJy32#e^_MP1GE;AKNQlnHSBm33vss1pi$^y2rTFVpKB$+OI=+^HYUNb4^?1(&s4x~M|Hj#VA(kcUe@LN'
        'QbS)T<*@<gR`Z4_nPFh-I2$ZIH$!@f$q<&k6{Z{<4%0_%hky3+HMwv!(0gc|rTmyK?l5)TLG}G-o$EvXO26ANr%X)<'
        '-+e@F&xY?6p+SS+?fQEi9eTVNRBDl~wwLUm<^%1Yv_FtNlfBcvO8YMD%cM8$C$w+VdL0()1EVglRr{rT%LVYg|L^|!'
        'S!V|H%=z6<6^c!O=aYW-*TLe0q5r~dYQK@+LH^zU@(0NeTU(Psy;}QKf6lstD@aZ;kkrr-dL20k*>=_7h5j($_n(V1'
        'kEs3#`77kV&^}4~Cix$Y&-lZpL4m5DLi<dc!@l5X_1kZG-S8O0->;y=-?faqeOi^2kH3GxG)he4?_)5H64UrQ8cd_a'
        'G=5Wt5`Pzj`6MYHe?Nq2l$gff7hxJDrtx=2m`1t#eqosLA`UW-n!~x7@v5Ijep$H_)-b8)5p}&J|Bd_$@;7LGq;-@0'
        '67pBbk0C#d{5100Xx*jXzmY#fzmFq-hxT#uhv@fp<S)_h@5rB`-{+CPMZe!8e~f<LNB$c99+3Q6`W+zox8w)W?-I%X'
        'qjL=Xev$k|`h6q$jr99R@-yl8k>rPxe?opL{oa!NS=y(_uchy6>3iFE>sGK4Ei%;aXeka)arwu_kqpn%;h#scRd+A4'
        'fEK~*$03pJ{2nC7Md<ru`X1T3%uqId#AWq6V2blo+@HSRrSEwuu1|4(`u>}~2d8)r#dqkQf$kmX9)j*AC_Y5riPLxE'
        '6fdHC4Z4q@`w5Cq(eG#I_cX>DCmF`*>31@8e?s>uS3e$*?@gxHie~c%+C%qCne1*)8+Z_t$rcZ>QGZ`Vzc<3Wu*J2?'
        'sK4`}`x&~gq5BuQkD=e|(C>G&_fvFV_4jwxBYtd^^HF;1yxo5uSRgE$Z<Vg)=+#cf<XKIHli4TI4zG4G9vRU{2p$}q'
        's(Z1>h~=^(GE<|Bb&YAen+tnK?@jwLYk~2FZhZ2}DC_j?v#J`?rg;e2EqkZG{V>J&R`)h}ccb0up@T{ojWK#5wnS|D'
        'jd6XA+jUh_{QWGAulv4EH#!Nzn?`Ta;}5zTQ*_Nz;(NInW9r4E8~5sk)%!~r{VrL^<!@f=YrOWoXL{N=4`D}mRpTz_'
        'UFl17<|%KhPBkVKOiD}r&`gM8j>a&@vgv`kz~mpc3yfzR&ZH)kb{7tvaW<~<ES_f485--ZDtg3Qx(V^-ZZgaHI&b5e'
        'Q?|x6=WGR(VFSa`!$yYbpR5>V#Bx|3%gSZW@G`ty*ic?(pj<{+sk2Fn|K%#gTPfvuor%0oA<7{tH6gQ+aHyt>@Xp~~'
        's+|95kr100la@NJxe%38S6F-5E<IEin*5{90^yohuk`d_4`KU+s>1HayV3)61ybIcPZeSVd7qrp3!%eG2!8D>jqy6S'
        'l$$I13U88mA9fOi*Arjs<16sK)74Ljf9@)TF5rEBLNCNLiqYRZ)YrIMS2M-W+EUoQpsF!_nTK#KwWt1V$*IPlx}V9r'
        '7VgqV)pazc7HuvhK1uNSQG9{%yKa7R*z~e`>^tnkvk_;SQ{RQIEbgK0hn#7nj2m+|=r>K>q?h~FocAs7FZtgu@xM&D'
        'j3AepxJe(K<0Pb*H4|3UTH*2Qz(VY=g!5VFJYrVY6A~}E3n3kg>Ax1AD?HK-Prhl_Prt*unvho8L%34DhyLB-slrFy'
        '$K)M_cIa1+u@%xs>4oT%2lTi0_Y-#Ns;4ZOVJ^JWztbB(=!I8bbM*<~jf4yxOF1;oMTl!1r#A-hKFldD1pJd<NYJ^b'
        '+*sX5xMkO0pVou-d7G-j-jRFt%XC&LZ`V!{jBSk`sSmkbHE|R+Pp_a~r(2i&<K2AWV#I~!36;2ANzTIBm3AKTm|k8a'
        'Xm!`xfZPwKY-P!9MjzH!v6(y@RP5@EEtNyt)92Zhk=s?1ygL7|)u?;>n<t#$c2(WQ`0n1@=5qd{MaI}YF&?RtxLw_^'
        'YvgvNm*+y81x9XH`aHWba=X&6*Of-QGIG1p8_)1Q8N%mUJ4@k^&IRqt$n8pR>>%4!dVD1}Ax-Cz693fI$n8qVv#WG&'
        'S3;g$8FwtMDx^)}bN@xJ^tbP(2#a-QDZ62JdX%N3kXpC7kW?!v?MHzHf{)H8IedJ%^yrOFLh=;8&e)$!J9OPyNGR$q'
        'oOC#us>_!9F=0gm>$J3z9>RX}x<b<Eq%_o@`jzJ!)qFFaU%*YCe`%vUgs7s9!h47JsR=o}Z+<un=Ler}F86cZvov4j'
        '`Td*qIG3LUk5b0xH_K}yj$z)j>GUigD<h4WCSU(Yd0rRQqhY-|)_?vPHFX;Qs9*Ce)_d69)p+EBn^C(~YoCo89M$|#'
        '4;O*kzA>>+V`J>0`oe|8^JxbI8W>|r*B9R3nwEaf;aut=GhXJOM!(lX-pAVZX!X+Ct=68k>wtC*)UJ)1`UP#DYsd89'
        'l?Fmg!}`Lj@{{y&`x^>}Yq|>I^ULYq4WE`CV_RQ1xVC|ioqa7W_EUW!@q@dd9n<)SuEzN4Zo*mJ*<>z_JS}tb@+Lw|'
        'zxu-Z#_RuBudpnYL8(5Q#_MV4CS3Bqn6i3F3FDdrw!&JMlE!rxO3KfMW)v4_e0_Bm$qC;S8`EVhN{!#l>lx!FZ1vvK'
        'OuHVgYf(yAn_?%d>}6w&E!sdxs^3KT<~c7dz721K(N%sIf3HCAjsL>iP}oh_X{wgW-zUEp-_QG1?yIeaN~!!$v1y*C'
        '<w#TI=6pWL``Y2xE*^1R`Mm1kZro<z`FxJV|8O;G?ekU3N&4ghO@*C9svF;Bz4b^hqZjsO)G~&#vc}V`Itot=qf<}l'
        'Poy8*+(6j0wVcuS<C64Prv^gwW+!7@Y{Rs;0lfZB?%0M@O?&<$W8Z0X5lEMSjroNoOMN`9SMOuopx+?d#-_QO{+M@v'
        'Gudj`jg9FWM)GIAj501a6mD*G6NG(kbrgHXekkDf|5+#1gX_)z%70(#y?))4QpVl=Y8u~{c(32k&R*CRQ{5Qv=PDek'
        '>tcMm;YnIbW>evS<S0Dc^C0bTU031AO*i8n@7*bA%SY}i{D<9Y_;4jYr*qtld%gFh9InjypMSG<zG%y9^FPAJ^mUB4'
        'GpU9V%N)*dG2R`0H!WpvQ{w?!C*gYU>uDdGeoWs`(q7nEyt>j?Xd8STJ@kr?r<J?#!>}M#yI=pkuPuJB)BpUi;E(-X'
        'TL$+m>No8=|KEI0TsNpZAFuTPG+tUe|G&wX=fZ!m`AvrMYJPBoq8<s)`5eCQYz*vL$arm3FJYCTc&fI1s;+rc;vC(m'
        'X2^@Zy_;#vM0?gtOU!T=;&K`qKYM>_ru(@_xTm|9sI~vU+WbHB|0<L4pXS0}dztF5YW-NP@A|jji}hgNYq*Kl57GJ_'
        'TAxJgw`ljozvhnGPVKosdlu08|5~44>*s5Id#yiD^~dTOBx%nn+Ovt)=h6B(THi+N&uD!Zt>2>cPqenG^})1$m)2j^'
        '`lwpJRO^ds{ZFmWsr56pW2E(;wLY`<?4Ug_XwL}RbAk3Op!NT?KEHM@YtJ&;^Gl-1z4^}x3x)e_@8cOOk!&DB7m-NM'
        ';(R!BsG|^;R0i`KQ+{}4m_B@JxIU-HC?n3bmrKSAM{}k0)hqb^Yh@>_J!5A~xXa&Z<szKEcj^!S@ZI!j`WQ>@8*FRv'
        'hfk~Zd$Y5ydB{G)C-*=6BCXG?^{cgZuJx(@o1JUt-QV`Fo-6<Ksnj{E^$oQ9ly*<l?wi^&|2KQ?|0`?#7VTM2dzR7q'
        'b$|FU|J|n&{*zCo^|iD<o7R`p`kdM}{N-z@`;>OA*7`i!HDBu^Y4?c#=2QJQ*7|1JJxlAqp>KWYm$Ptg@VVx^%|>eT'
        'fAayfzOnXfpe>_)Mtes1%g0XtPd>JmwLY!ZxBSCL)%a=JbGr6yuJy71@Y^-#bnV$(>*sI#<sd}YttVten*KPaYtQEX'
        ')$<F{2b~1pGv>natH<=wmi2^)wUva+5to`D`oP!aSB?HSgKN+4+B5s7^0V|YX7z>G?hS-T1s{3Dx;GFK7P$WrlhMXu'
        '4%~}M&08z}ICuCJurx-eISGEZEd*`6MH{Qp#%HwW7ip@L9$lQbzm<ca-5(Ez^K)65`og=@Q~!v`XyY~!y&R0u<?0Di'
        'G3k#ukG71qZQAl$JJil=?Yp!wA8mUQ=C~WN&+aX~>!DpUwQH<)UDd9)+BI1lThOlCyifFbeez$|d2Rdw^+bE{`^Unl'
        'jX!XG1zF!hQhMSFcOllTfpFjc{vR<1ZCoOD3b(`h{49KWTDms2sf}kI>D9=1c$<q55)quLJx6O}o7#A$_Iw>to%es4'
        'dcx6U>5tf^HlFF1W?__dakn%|N5u5#%Df*YI2g5Ob8XyG8}ro0Ip6l5nvU;1xVwSzZsWUYv0b=rFLF0({Z;LmZfmDX'
        '#>~2HgoE}6(>8V~V>~{qwQzPvr}Ut`g^kDDTM2vL?n!^|^X~tUb{0@l99<i(s;-{J-CaULaF-w(+}%C6yMzS7l0bqx'
        '0Ty?65+KMf?gS6+1o?<yAq3g^Yi7Eu-tFm{v*-NZIp5)CtDgJb(ys2Qu8umer9$|_?Y~Fu9kDlRf1L{96UHQnez*MV'
        'sObLT;S1ko*4_`|dicBdG%D(Nx$rgHaz~GA96xHyq(b4_^OlIl`^xY4^XRSli-gD2jEP#<HB0pIv^B!Vd>*!Ee*a9-'
        'KkqIUzN6-js5Kowjo$f7$?#jX+eU3HT_Ac_!Oz0CkNtTsuHkoA-(BuluIk|n?`Mv6|BLswXDin)f3!li@HvUoMX%ku'
        'ru>oTRl>)2P7sav!ut~JE5E%>iSRj>(?&mS__X|?`<22U{rWI!+JDKy_ZO`YzINf7sL|sL-+f<rj3*{)@u;lfTap$I'
        '-~D!16h0Hc`>ACabB0F^E+77DzPeFjEgQb4Oxf_2S61xZ+_zBp=30fqAFb~awR2g?a9{nLoO2@9voCz!HFaOoJ-+)3'
        '|2<%<V!r#&=w(Bfl@oTjZEs&vJbLT9!r@PcKHV$qaNB;crepNnrgNh<r`cTIy65xz*}g&C`%Nekek$Inz1#N}58oD6'
        'G<@yYH9kAqwte@~cK)efC5xVyG-LSG*-67^n`xt`mP{5sGj%GT9d6qqPq>{&=!V<6LMz<X!h1m9{jqQE|L)DVdxaft'
        '+dJ-TFH4>U%6oWUWxqZ5i@AHIMJ9`0J?)e5Z<mqqgVQQTFI$!)d}5|VQNj+l?JfJoc+6ff{P|D)q89bd8ohtZ=i%2!'
        'w~Si)U-sz3cPoeg()^dbFWU`_UU*_b`6<tm?A`gTnClu83co$}*50_}L7$VGC5hhOxkC7s0b63}E_o^D0pB(5{JyBi'
        'RUb#~53dmZ@`o2utMaUh+L!S2@EJu@Mvs}~iQafJfB2|yBl`HtV^JIP7YJW8CQJ0B&58DI&0HjW=bDnyvzyP}yQi60'
        'Z@0)7eKb|IsHo!Q!<WCz8GXC@?Q)xYit*mDWb}6?A&ELrLP+~z&u(&(;^_hZx6g8LLVSPqivPV7c{*D56!FI|ESp&W'
        '3)r#woWP?mWKy~CDJ{O7sTlNyOlpFDWAiTr-`Pq-U&wqa{$-YZY62t8PH^J+-#I^DUuY(<(&`C2o@IxNf5R-hk@z>h'
        'WmlTVNTMyA?An*5l8<j7m_$|@`a-6$_&1?tciY0qySbd?9A4MYHxx_~D-C_cV#L3REqnC|MpjMWB;AyLe!h`ll38i!'
        '3z_cX-=sEwkC7guIBEX$TR-1eFe&Vq!51>$h<}q?_K;DGe07hL!VjDK>ksR!uCP6pU0(cay3{2d>1!2EUMGLN&&S_1'
        'eg73m!?wgW%On0ZEIYU05B|qV`~yFK?&DDteIbLfy!Uz|JcQG+PaanA@jjhl&}Z)0i~#O}ujDjfPcBZ$K2iT&FZK7='
        '-#{VQ%*r=F*i9^ZtjOQkvd0O#sbycPOGuu1oQ$ek-_H*cObaUweIYYm*v&2b&rXEY5dE)S;_QBYuwYtQY3K`?3Bqn^'
        '*>wgHGFkNh^j}`~x8D%Kw6W6A7cvut-P*E;4flFWiuUh(qnn@qQZVi8z5%|FnI!DCmc22;>rM7ACz-zM?XUk^qMkcg'
        'Y3K`?$--_g$G<m1v^e#hE$-v7ov{6U^T%zNi*Ccbb_@Kbx7yVk;mgO#niD<!{SxOwj1gnOIdWKLN(PE?m9*A({&vB>'
        '&|lb%EPIS#8oKlmTR(My-TVFXs?e-urR@-QP0RjHFf}ZD6jgbg{3*fIvFBCrh0JJS*Oqm}2ph@C)3ZPL<3A~wdiI<N'
        'zL5D|*mZ%Yg8#$fPY9-gm4?2M`9awAE&InXM#>1jbCUp%b%wr>!MY?Q#v2pC$)dIs5Bhklv+csJZrR@orkYD#3SRUp'
        'PCHrs>LbC#qpHqKs+jM=*Ns^HlFNRH4Epkw-=L~4nPqzf&jsJ#4A#%(yRK1H{){fZmJf>YZY##gim>MgeEe8Ze`W1@'
        '682~IHA>_!ZP}fKUB<Gfb&m1gufxfh4F&!6H%>6+?S2Zrkoj8J<t%$my%=wSPMmCh(az707tH7OTn4_787Ay-``TL~'
        '#`{oAfL+&)^z&khB^B+t416IoT-X&X`&H%`Z@=N3ROmR)&rcLgWqU3IU&urVyOL#Biyz}%Em|O^cA)?KEb6?fJ(qzm'
        'WPF#hDw_7kHp8~WKI7waQq_NbJz%lbf3eSEEU1ZndDHM1@1L1C>6dz}zx}bze-L&lyPgG8(xorh`h_}8_3Kv@nnmpP'
        '6Lw+C&Lx;ami;m4JNfZ~DQ2aiFJwLwc2URt)!&+b7YU|>-TvSUnKHsIZrQEBiShoHo|DfH4Dy#B%Z$E|!Mfn0{oZ;x'
        '?RYrQejh_SRS^75;B!$G%XRDTRX;q7*uxUgj5T)odEeZW$z{wQ7rrvk;Omd?dY6u>YiC-juES}lx~8Y5YJHH3s_RHf'
        '>OPN!L*K(|C2C_#Gd{eGnEN3C{kT;8!1|5`>cUy}p9J#}4erOj@sWe7v6h{xahr{*IUp-l^GOz}`eSCQ+QT;=UV0N)'
        'r(qj>4rRhPFh1va{8%%eV(jSay*Hr0KT+^_MqgNW*v|b<h;^@6kS#g*t$#c$5dATi75{u;=d|qezI!mse(0O`Ej!;9'
        'LN1H>^x)`@etw}~KC#l!7c!50<+SXS^9b1~7RTGm7xVLrcwnvTOG97Cyc7TCw(M;a#2ThJCvTU(^^d2;g2`)-C-8;L'
        'd+~1`%kC{MfSogo`;=!>{rnQa<hRn$7c$92-Q~0Ie?-HijnB!=nCt%a%tBGm1+6sng^X{FUO;m__od~h!Q&anxv%fc'
        'blj)BwC+=I4#Zec6X(V;_rw?z*P~630@ovKbFus<*)98=_&1wNUvS31O=uRN!Tlf0f@Spe-*;j@tG^<^<2?+{12{h%'
        '6Lzv#<0qc$_`z|4v0#j!X#9q2#?BwF8EGumf6bBv)_+GuS}MCQz&$G7i;fWgrnKxx_B>*Nn13rj+!MGj5dTj>gYVxk'
        '79XFKD!)mny7x^?)qQj#3isqx-QOpm>i#yqW$$9oA}Wjdv%}a#{`u3_zJ;u`y}~Z&Qdih+{{BqW*vL!OILkxTnEjNh'
        '@t>Qj{_}|)_nR2+VKIZX_$siTz&^KCXlErVrYtUf(Kr9T7yYO4{6PEXHUke-oNbHc!16igUu4i1wn6Ov7kfRlMWki6'
        'V%se2jP~;k@oxsp-Xs3aMBI5SGx|aX>%w_Ib3`y{tTgPK*axSJe^YDt!-7d?rJ*lmW{7{&I_95w&o2AtzdV9TZ>6Cx'
        'WL6QC$H`-zp)X{xF5h|s?cZ{Gp#478v>&#)uP(=E*26xX82i}{_(H~~|AU4{P2_#`=Ow{?$;l&wvH0rm0}1x!qkZ*v'
        'y7@EzbEesX?O~<O5_V6U7xrMwo+|7i@XW#2{%?(k{(0a>k=EBrLtn^D6ZV&~{Q~+)=f(54-%OF#-@aD{U&u@sc0bVf'
        '^?%=Yw0$<ljJ}Y;vRL&;(ho`Rk00})CdQAvU4H{#E%IMK7eJZkLoD-vnG>S^HZVeZ+v^|jg-oPN{Z%b6!ry*TBCVH|'
        'hQ5%Q8>0R&X7q*3JeT_Weo>(QFdu4S{K&^x_4nuDh5q_GB<AmdR@y;f53=n2Trp8Rxc=_{yC-lR;;PS}FJz**ii=tG'
        'SMJ;}fBhZis?VS=WcKmk`tyAU+Gk_T=nEMvi?#kC$!})x$B+3?6XQqT?ti}TyZWqupv*5JmP^2#4^e+Fpv>qCnF~C)'
        '|CO2(-#>nzLz&SRG8aSCAI6Nnkh$bif0Ggg>JRgwCdPlsrT+f1`d>;@l{tl}Vo6{sCd>@3zcB}=`}H%Ms?6vMnRsS!'
        '{gt=+UnWzP8GRuW-wdul-?wmmHpYy;kioLp<Jb4yZXb{NP!r=v-r4_}L7AIEECqnc5~BWEK$+1OGFeT1|7#9qMqkL}'
        'cd0+$w}E{&#*Ds@Dd19nzVB%JcwfGuE}9sBY<|?s4iTKT-PzW^eoOEBorwj~G6*}&vNQUA|FP_J!ZsO}-yrFRZSwcu'
        'zG7}oZl(Pq>|~bR(!VB%-DXvbK9BZUeMDLcE8i~2w-fBuV2f4mpt2`8y<4KLzs#K>tqa(T!Cn-CN2V*-OEkW0{+`7n'
        '(+%vU8ecYl-{O(!4)!vQFK7J7^Z<Lg#+Q>vrYG1dG`^hWN2V9pD>c5H<wvGB*sC<YochT0(e#;B!Tpb}EE4E{t2KS@'
        'U$9@t(hsb8U!KqI*GFa#*l#qxoIEl+!2VC;%bIg&p|1mD4w*Gzzt#A1)?Z&p>j(B)jbA5^On<P~X?!``ADIDQuh;lG'
        'zT;Jwe2+P;dU&t@o&%YIU~ka)vg`l1Y1RGu$P5B|qsEt$M`keCn>4<hJTgPT-mLNE<dOLj>@6B!P9B+|U~kp<a`MQ0'
        '1@<<LFDJiBGiGtj{S$&;sTt?Uyb8gu(9AQ)ybQrF*UWRsya>TB)6BETJP*My)y(tAJPW}u(OhSc`8x!^SaY32=C2U^'
        'BF%LcnLlIkfoHatEPkt|&vB+~gX#G#ntqB53&C&Jj1y!i)0cmfW}L=iLhu`P^8_&75cR)7GfyEC6M|o_nJ1C?5Q1N)'
        'nWvF?AA(=2xlSPSE(E_ubDespxt7}3-vln#-(SG)tG#~u*Zef!lcN4L|87W&2D_!kub8oh{dtSi2PN_btsi!4m>mxN'
        '7@?on(r=;BM_;>K^dDOKyEW^dof<x{{xWE$f`Ro{3r#*;%lUry^*!(Jm?6Jkvk0kd*lER#*3vF&w2^iZqph?H8||cB'
        '$oN9q1&#L7E?{(!b{5i6`6N}O?fd<sqljbF`F#F3vXaI!t(nn8+D(n7(r#ijlXhdHxwIP@Eu`JhXesRmMk{F-C*@T+'
        'Nd;;9emC&#uS=IQn?H_|^nc7wJ3*gHdjR=E+HJ_6%sB=k^4a_*S=VjJMzx+I=ZNxqUbPbo{0?8{Kx#i<lk}0XB{2F*'
        'JHF9R+VPD3(hf5QNZVr!l(uOMQe`v-8!DzD(yl?il(z48^e!TfwI|Z}<7h)V$+WCSXVsoY7iniUx=K5f(M{SJjqcLU'
        'VDyl7dZVYbtC3#Pu1<Q#Y7gIY{N5D;^?8c^CF>g72HT)I`CHo_r|5d3%Dcg}ZLrOpd_q=M#+HbcbL~$hNVv4$TED{='
        'P8Z-4v60euLiU}sYmrgXu1UUC*IM6<BKW--1AJok4N>|dU6~qWgf@PRIWha(bqruxe80o`_LV%S5#Z0zveI_~Qcl`g'
        'NqK4iO2Zxc9;ttZzG5ohGp6Q+m(q?;{*ku9UrU?uf2HlQ`bAXPfZwF7l8iYStE%QFQccZUFt<7DB^eteV@}Ej6V)$='
        'sJW7SsjXLJlCYsf^~JATeZBX__~ZYle1K2FDjG_^l55O3U)pP>5tcsI<!SnyDdvT19sAnV6nwJOHXrWVmc>XTqWm^?'
        'ls}#<Kb8~AUzB_e{4nr4oTz^IjceaMMI)pgCd!*s#5-hgR=?gC=2X-7d?-?+wKJ!f7yQ?>NbewXx_QyE2b<H(msXw^'
        'qP~6m32v7P#9M%Vqvjzx!f*HNDds0S%&=Ax-hy<vw0-07h2X!d7T^m(zKoDBljYZ^S=jO$>94Oh5nVoTx^DMJe!dFm'
        'SGMx`ubbev5cqZWw~UZ41LQL;zrM0~r2Z*yS`mLL!9REysK3ob>CYo7&iQ1Rw6~CeU+<|%>lYnPixv#%FO+<wcN<ah'
        'Z?$+Iv%uy>9^bFo@qEu_k_Y&sHZSrWv3X%{0e&m!n<D<_qW%ZA5AX}@e8Ts9E1xgQF+|n>SQ%Gj(0K9iDyAKCcHYKJ'
        '!t8fQ+M92v{XR%lGa+*y?^$_k$%paE($2}NNv53ng@ae~pvlXcNv*Ujyn@unSTM#Uyt=fL@`@(W_|42)$$XrblXh}m'
        '$>bK3jMs3D9n0hqYw`TdpwaIK`q$!^FTSv;<twG{@A5b6#3PP8;q=Ce3I148@p|S5D=jszYsOf1dfv#4C!cvYHceTU'
        '5hK3*gVQD_M+JVf0G)WEE)uX{U#LOI;}OmO=5)ZMF9X*~QBK2R5{dd_F1}DhthOR%yx??~w{zfHFX}9jm6kx%d14n|'
        'sPQ%;P-kT`{phbV)WNn)A?)~?euedn4E9CrV}vY;X!)AcKF=EXd2Dm+V;Db{%c+ly!NXOXlh37%{WTPiu`piVRM&Ln'
        'H^3WoW<-Eb!>ThiFV>KD3tE#|Z)HhMo7qRtGj*SJLFQ{gFG{;Iy`)_eX6C=jv@`S!tT)awHI~jX-L>}+y%x~%{kBc7'
        'Gc_0AVD?=6jNH`nhv_YuhQ5%wPHr=ME_^5E(hp)Tyih#AAE9?-8u~)!2)QfmghJmC`ZqHN_!IP@WRBBE(jG$|GkY!_'
        'K%QvpFB@-ZzNPjY(n7XvIkT<or!UNQ=6}?k&%~QaJ~M9)^O5p}8o}+CR<08=@pQ00O;1$2W{9<R2^0M5#CG}r2lr)9'
        'r9GDXLG0_tar&or?RSKJNA0>jN=8Zh1{qE5wmeL~r~39+X~;Y$YpJb&h^~`=5AJ{KTp15NMD6SUL3)_RUQ4JkSB1`y'
        '*YC7!rlFpb{AlRMTrJrjs?gd@F?Hmai>7sh#;jdu*J%Q&bAu+5b}E`!+No(m?RxzhjVII47cyyRd@X;KdSn{<LMAN@'
        ')ACoSA=A(oGU+InYms=O&0dQ!+tpg{U#3j1)6f?(>8UC6IQ1`4BAJUcM%I5;>XmjjO11GLbAi5B_XzZZt1l;y%z64o'
        '+L`G)IcK1+mty_+Oq73Y<p7V&S^A%3GSRovMqf_-8}whQ+W(ET^U(jK{V9D*b@3x}jlPq1Ui#kES8)GR%vJh9+WBaV'
        'tFPexr<g0$EA9N0FgIVp{ZBEMDV5im0+cZ~U%om2rKtZq)_we0nn>2|d74<}D?*b<yD&|vt$$=L&}8a<lO}id72JOm'
        'bCITyb}^dL)mL!;Rm>%tO4`L~YFA%Q{tite$Hpz1LfW%QYH80QX|>}AncFm_v}ci2uD+ae_FbAzreQ3o8A;M>_3zOP'
        'G7WtpGnZtPw(tHox8SF52;BeOr<r6L`a)(N$!zG_|1r%W^F5+DrM-}RB=5NvkzCsNpU{tG8u~(JG5JKx|BvRDY3K`?'
        'CFD~r|CHvDY3K`?r6g}GUaSJ?ks<;95iL$t{3WFQ6DcX}ZKRZT{NAQnsp@~(q`jVGm-af6gX;UAV(!qK(%wKma`hG5'
        '{}pqW=92bC^0BKgCy&fM`iZnRk=(Ang8Q#x?$b}Dy_w{3_4WU+|JdX22`x=k`<IdSc2ZW_Ka<b2@uMdCLIz_A?!QX&'
        'DJ>`M9i+T#EJ15-^COSFA3VGHiL`$;b9=%p`;3`O+D;ys9OkFeK5gca4El1`A2K=3ydL{q;ZtTl4|nn9)X!@ckbFL~'
        'u(S`FMI>{`EU4x4nE5^S9(eSH%we;T=RI-fQ?dGL&Bz)`J0EEz?fj&HcK%4o>Z&y>_(G-tsi);ru-Y;WeIZkj)Y0<E'
        'Sq+(nzK|(IYKC~;U0tT3FJuanT3S9HE2@5rVkM+qij<UgX;MtfdsqSWn-wc4?axRdX_p~|wR{*WqJIB^SWxpbQe4Yp'
        '%n4X2X_q9WUCZL+kx9rtgWrD2xcUknfB(ono6Y=J+Plm*o^e*6{l$DOZ6}|@d;#NM`9fx=`BKa0G@r{ci@uQAVZQQ='
        'Cc5$ar)2V&f6KAB*?i_1YroTN{-xE=XFioY`a))-`G=NI&AJjb{<=xKBIz#e3Z#ejo;?-oN!0l3CGAS2x2vz<@voQ^'
        'tdF!SlfJILg2%sNlCyr&u0r~|`f|>{$RuL};5Vv)uD*hQ#~iJmld$ilU7P#>ze$cE`u?w&_-w4S>yUA-zJkY}V&bv!'
        '(ymJ;xcUm7e-snOCQ7>=ndIs#c>Yj~hfS7teKN(>m%Sf+(a-?DmJu?*K05;JUZ%2#gYD!O0<#G0KEQMh;tk2KwisXH'
        'D&XI6z2-{Dx5Bm~BfZPGvbO+ljwGafj7k5zRLRc|GwnU0UT+uE-d`%#f85@yD%PCB{?@Wz340{Py*(b9=Rp0y{Tu9|'
        'sz8)I2L65l>>t2x3i)@KxBTr|xK-f3CJR?-@gbk@JRJ3Vk8{tFifbR}qy@ee{5=}%mSE?D{QE!r=a1{cvaIr)FZEoK'
        '!1GFFXXDPjJRbV!lXih;grL(I`0wEFN5K9T?E1u6UX%Xzx~SjpEJ*tn?9ssA2YVLN``QQmI<WHra~JHq%voNOmYtT%'
        '?`sF}r@(Fs%w@2fxa{Mz`~6%<n+Nu0sPBy~u}o`S(a%o?{bgVe0Ok*{`v=8h$XMn>+5+1?73uw#>+7{V?AQ7f?9AZn'
        'Kd>`}XrolPUku8U8~1b?%Kjuo8zlr^*}$$2%v-Qqgz!}y_?lo>1LhgnRawx!Kl{i&LiuX0-VZ1)e?!<#OGx_<TGEWo'
        'd#KI7p;1ij?~j)D&vc)(_tO1L`8~jt-a)2|>pxmbY4XzQcRKc&sWi$s;z~qSxyr!4-3d(X=bgyZ-rz}0?K7Ut)Sl%j'
        'OznT3s-DZzX-w_Qp3c-B?-@+(7oQ2``;o=o@0eJ|_m<9LYLDk^wbz8sVQTMbBvboX=Q6b?cAoOf<}<ZdcY*pnjxALC'
        'g4iPU+Z<c0SiS_>ZmIV9Um3HG=e~8FD{I#B{BGHu&Dx#^#J<MW_1q)w>n~(JGi!Jr+2>1{H9Zeqd^z=zDQ#BsJhAMK'
        'W_8bF7hg^unNntD&!3jv!K~`}pNlWw^Y<%Wac7<=ho48Lq*=xDhh?`n6L_AIz%xJe<<u`~hI?LEX+_L(o>!LL#w_o7'
        'Y1wVfWS-~5-hUCBN2ah@#`D@f2gxk!`NzeVlSihIS<>^?vRj#-dH!|r<>ZkmXqNK)XW1>y(w;Xiz7kpOKeKRvuVmKq'
        'T$ATR)%RSLXFWCWT(Qq1G@0izQO{3(&#yiy6X3_0b3F@Oc=S8SoafnK)nBF$e?=T;3Fw#{#M=KvJ@)=5pN_rHDK9rX'
        '|5$cD&ONUzJ3lu)e_M6|?(zI(*#&u+=c#2E;_*EHv+Tk=zUPr;`})K~%f3nOL<}@NG-ta5{&$4hnMpnN-YZ{w-?Z#%'
        'Jh|tVWmo4ZJl8C{22bg^YS}e;D$f<mUMbdbPsMtt{5OI9rtQo@a!*%HKG?ML)#5|U%a&c6e`)?^*>(6(^OD>H_LbZN'
        '=4|&8W+hK?YfW0*{M_@51g^i8&5H6K)K|BE5%=fb$P_axc#2w#uO9xk+6sLQG9E?DdY^zEteZRVTQ_|upQ&f0kL12B'
        '4}C26Y8^A4Nc*_)KWU#Zo=W?q@rSfe8GlOqwDFg;e>MJ=_OSQAM+^{g3@Q_d!=%x$=WU;iBR$<O|Gv#QAnl)wgVO%l'
        'I3(@u#$jpiFpfxjr*Tx;zZl1~zhmB{m*swm-{@~l?P*IQV>&>SYWKmNqse3%`a&inO%8nQdHg2zNah?3V`}eRJZbNz'
        '@tIB^V@Cb`^a@k^2(L;zUA*lPi^VwJxGuBx+xvO-?2TTKaTcZ*Wk31PxTN+I8^1~WopD+1(>1P0`-5>++A+p8X?u<9'
        '(q8s@UPLz|0X=XrqqQG$0qj9sDC4M17s<arFcwSucVmgP9~w*5Z$ZW~^}CL-T>VC4tWdwV7%Qdyv6$ELe@H-^n0fqh'
        'j3Jr1+KZS)+Ve<OX%8~8Nqex7UD`v89Mb;M$SLii#z)fr%E%?{uZ@qTz4HCzh{mEm*cWN6{gGQ_j9bW7*sHir+T)C$'
        'WS;TH&(fY?Y?t;#V~4aS89Svt+4x1;Q;c1(XaCQL*P?%nKbO|pC;1BYL;fS}ZREB3ozeJL{eEb?QNINm|Eb^gjJN7{'
        'J>#9U=Ns>(y}<Y&?c-veAOF@vYveCt?e|Q^?cenlkmS;CWu%aHYa^w!+Zd^&-PTAg?WJO#XJWSdZdG6(Y%Aj_`29oL'
        'W67V=Zf^V~?H0!0(r#%y<7$6r>~Z-!Eg<*dJfsDw+MilT?bV@$wZE@Cp!ek3@ppQkDdquF{o;4|_h5a+pfAy<<+wgZ'
        'vud9YKcv|VH+^IlknFI(HSq3Hw#_B|=MALv-2+j3zhP~;-_XPBz~0YwT=#ry7Ht>S(|RT}n|2Sg&#T$OdxY7~hnDd#'
        '!tCcpPJTY^7}isschgn!n|L=rb4tW~fOQJ%6Z>3bS03~AC!GVD1BrJo>mp;>$l6Lfina;srSXg9!uVIP_R=0iI!OCB'
        ')>7ItX^XJ_n(}Vut)%`2);g@WODq_pli$mm$+RD7^RT}1tRtm~u{imIyiwR7>v`ZI-Z*TaWxwW4!tCdShe=auJNcKq'
        'Uf3XcK1}_vf%17`0~yyU)=(S&zr2=AJI8Cw_z&|sVfI-Y^I2Uj?=h>%*k17Je%`;Ijo0w=KKmG{>F)<_@ux7uW&A14'
        'Dpvf&+uN*aX%cTY^Yeg4Bnjf1nq?&4%&a8KKisSwrk?GVb;R$9rT>+EcD>N?t^a&Ff0GJ++dGnY7qW_B_PVgE`I)pc'
        'nWe)<Y5e-)`U>=IW(_MR?H8ncK+kv1gjqt`&CTKtzpA`_%#xDNY?cc11fIFXiUnhI^52+6rA`a8n8nA|#8{lq<o+-}'
        'mA;>vd8Pfp%qQ*pW*(=$<o`84k!k1)nR{k#t^R8>m&}L0khyDqtmXePb4Uh#A#=yf8Mc<V^RLY8l0jd{+%`Yb>OVI#'
        '`}6tw)eW9CVEgvM@odt*VP?_t&&-TcGnOx4uA7;({NHAJ$)hi1u9+FM{9k5T$)GP}uA1qz?f<8lTBe~dWUiQLq-{NK'
        'B>f}u`Oh=FV6w0iRz3a3jj)sUd~M$L*nh8Q@~~s}w;@b3?6~7u&_XMgZTy<N-`mQsOM8X6RoctV%^qD@e&SbU8u~(J'
        'nYmHR|IDw*H1vhcQggkQ-_C!NY3K`?CFVNMT21+P@Jliu`a)*0dD){I3%~Hw>i1`UM%oL^v(lb#{;G|C7eA?f{{~;k'
        '%rj4E<KNAXtKZ+j7cz6r6Iy-`KPnmYg-oP*O#VH_>WlrXzId7M@=Ud__vUWd{~DNkJa(U}Z|?QjeQ}K$CG$Az0{aa1'
        'zp3Un&s_Vv59StaU1Fa>U&u^0H)(n7Gw2JMN#+JEk9`JxAv4ij1AOeZSZppZ?S8hzTrGVeGr?Tzv9HNa{RQSsQ_e+v'
        'p0uy>NXd^i=KvpDf4;d2`mgeZ%ouYv^rhJP^URep4SgZ=gE>pf&ox)bH1vhc_vVk<`j0f1L;qdj%8WK=%D*=gy*b8f'
        '(mRa<XD&@K7eSv}Ec@IrGum8gf9rrpo00bS6wJM*E|$sWLg;_WFEU@5yS4lza{=@}<qMgi<}X@)qB$S>pYnywm*x&r'
        '*Ow-kA7mQ(LS~4$&D32ZvCm-tyTZ3f{ek9Ytv>b{^o7g-bEBmn%wwNHU&!<~*PFV&h<yfqA=A%Xt>v+wp)X|mnyX}8'
        'yznL&{dZP_rist|_rQb9iSqe*C3BK|u0GhDET7BInDBA&&to`!mFT+vdG>nqYtL@``zpdNMeW~3hRNSWN}9vv?<IfJ'
        'cM<=2Ih~$5(EnGOLp*z|w4&yh@;8#U=1}=t$aM27Phrb%*{=ynaE+6?bI1Cx1!v99p2PNepu#?6pCN8`@*J`3Cc-}I'
        'IH%EG*Yq$u%4-AWL%xy7b4<fWnC&HxzL04s^62=P=D()Rpf6+^m>uMG%|0jAz7|HAZzaFRyddrRW;@B(Gr!R4KQ`NV'
        '?6uql^R?vbnr)?K9g*j_<DAKo+XCOCdSqTU&)MH5Fk5?UySA`TS#~Xv=WHzAl>B+KrDP89i_#bRMZTul%5z#1%U<)i'
        'WY8}%HOv;CUt^tlYmyQczuIgrnT`C2dB#2`9Q-0*UF1KjiDib_O!`8<$W#+~bo>ajsbtU>GF3$$9pBw-;<;#_lMTL*'
        'sUq@Ru>08egp9h*$=yYP@5CK28+$I<--ZKU$m|n&&d1(wC7;K&GqcFwxxO$n$=}{8n>jr4dAv6;e~r!)V5XUwJ;mhj'
        'Ly9kEW|hAitrB^PShi`+f4TAo_)%sCPf06nov=$-b_p}1{0$3Zan7H2_$2wP?=JUB`;|##%(u-6rh2b1_Ffg=T57R%'
        'ZMw~4BtMidG<ADzZt?dr4H@+1yDs|w?sCn#$=^u^eIet!W;)-6wAWu}_!G&T<xi!3#r#9sSIz&K&V7|O|0{na)6f?('
        '*UZO`I#cnV=D*8)=nI+a=0h!iia(GH`a<T0c~Hxr;P)hRlJ7Sc)8KZ#W8Rl-;pC6=+mc6L$lNvWX!Vcs8<IK3Z%O-}'
        'c~>&`&70c#M+Rd-P4wmDkML`f!B|l9fqC83?a#uxz0MEG`s=_CYZ<Ittn=>tfR^#y8_4s#_&#aR<v(icW<8HG?Y)&7'
        '_#T<hw;q;bTdb`|YSy#JtmC_+?OPAK`Ev5etmQk^d?41tZoZs6GHdvDSx>(8usycXmy<_kHUCNG!}$PxIqMwrA)kl;'
        'tZgUXTG{sJTX)O%4ER=UoU8aInYNN|khX8#9MBJ}!Bw2G+ZmY^e4Vs?>t?(B=*!6?vz)Jxwr|~R^XSXTBeRsRl(uiJ'
        '?dHo_XFK?E*Li;gU*_oBhSbC~WWM1`wQYlG$PDL8v<#*pGmJ0RGMI+U*L;zd!8ByP;`6l(rXdr2y;Y3w8HM~k5ayJb'
        'e6E(kG-Q6{k=i!JG-PJ+Ia(b|LuNLgtz|F`nK^uxmccY+BKZt0gK5abo_}LAxSql}zayWlWjgZlu1qIBQOk7V<A510'
        'na+HymccY+y6`bt2Gfw~%74%@n1)O@K1w^bF%6mS{Ch2Pihn25ZkWR))0%&)jSbU~X~Rcq8B9Z_EsxMLn1)O{K0?c2'
        '8Zuw-Z?p`iA=93Jtz|F`nGSromRZFI%Cv!IFL_-G=L571rXf?F_t!F*hD<r$Ps?B$GG%#RErV&ul;M4}45lIT8SklO'
        'Fb$c~ytkIQ$$P-MrK4=0k9c=2gK5a*;@z|irXlk&@2VYhn1;+Jyo*)`(~!x{J8KzCL*`T7K^q&UA(Mx9(yqh)Fyq5H'
        'nhDhV4J4klpPFIX_eTCT6UsD`By#nI8o|FYCsyy6ktD9ZP$T#^=A>}`VKP@=s1f`db8_{L9Z5m#IzwNm5&Ro-Mq>Br'
        'gd~%+m$J-~xxuq&`DbQUbyg|Krp`SDU#JoM8*_GbMkLAM>I*f3e`C(6&ZHzCx%xtl;NO^YsWU;z$F9Cm!?}lx5~j{9'
        'CmwjOtf;ipkiuI1*39GDXVZ~l@LpO`EsqTL+4Q8it1l;y4EEU!q=f8C=*!6?gMBt5DJgmM<-89;2K#I#Qc5!D%c+kH'
        '_W#VJw6xJz&~KU0&#}*DBcDrV8LOZzKQh>7vy+OFM_<nJBZGZ52dN|(^ySn?2K#JIQrXp)lSc;o|3{>Xt1l;yOfr&N'
        '+PO$oS6@yZnLaF!I{%$jbM+N;Mgmbx3X)H~(?+UG`(si~|Bf~=DM<nKt{kc1>dU#ed_Su#)Aq4?@SbRW^$sMdqt)NS'
        'TBvswSxae`C9Q}$BcZjHM`jaiBkgjet*fs9Z>o3vAvTOTHR}xT?sk#(=cJ>fE=*Y$7$<5rAXDKz)oJif_H=EzkjJt#'
        'Br{z72A!S8B4ye|HW%J2o~Pa?C9}2t@&YjD*?eg?BMabt<#|N+91oduY@xK9lSQt+ochR|WsBAOm1K#lFDH-88Mait'
        '%S@KJ`f~Ef{K}TAYY|!D>MQ6OJ20o&N@=$ytK?jSzJi{Sv(4(PcD6;@Uy!ZRZb!Chd1OwopQPQM{Osz>89y?|*>-7n'
        'AUj-rIeBD`v7OTHNPcnk74(c8n4@f$v^$aAuD+Z+GDp}Rc$a*ytFNH*DuFq~qSQCyNHn~ozE{g5bCB&*--sjoU41#n'
        'FOE$dvpvZ%^}RN7MBDy2HgTNwBFCluJv*l5k->4+o1Ad<<>ZmUan^^NboJ%rk->4+mz;9-<!pasaGdocr-}XE5BhTI'
        'BZFhMKlwHA_kkpqub@3@?1Jk!9Yih$Z2x}zOVW1o$ly2~On!6q<>ZmUaXN%tcJ<}tk->5LCAs42%gG~y<8&yw>gvnM'
        'BZK4gD{{@%my<^Z$NVUE-PM<K{NdQfaXO6LkoMQ)x|T-<$NX?|)76)g$FYrLek8do?Fe#Pjd5>G#A>k?Ny`Ffap2g-'
        'ar!N}=jsbJnt223n%A8J`+bndG5a044`*rIbJcLR3-UOAN0A4vew{orIDSWy-(7t<d1P?>eor3C`xx|PpFMB$$lzRX'
        'fIU*{Q2y9&``-Wgfjp6O2WmL|{z(6l{9gXIw8xQWl3B@~t8azz7t)?hUuxsUIReM~c=C$azpbGLYX8Rm(ataE3+I6e'
        '<h84YlSc;Ufr;c_S6@yZ8Jq_ukvFcsoIEl(5A<jMx%zVQ$l#pPkG*yE<s9EQci=oQmAsSo6!KQfBZG6wH1ginmy^f2'
        '1LuJs36bv$&LlBf9vK|(vk0Ybz5?G$HfZyfR|D%q8jq?o$m7fNyvL9PRCgZhWRj4&)y;B}h^n(|5^LXgoI;XNRX0hc'
        'y@Dj8%2#qNkIXcZLfR`yN>^XbHQ`K>7V0L0wAYf1(q2Q-QQiF|GP6h~s?O%k4Ckq4arJ9`YngV~{M7%g>v<%vtmn-n'
        'ADmN~U)r@BonPo<Qdi%#KX4vt5jc0WC{^d-7NfDhL84+_O2S>+W+(X^&I7Fg=Y&?&)<5#tPQQ>!u6~_7GT2VLNM-O<'
        'Ma!=sRiVwRNqaY`4!&w=`8A{tv`u|!N0SE9jv{rnJTmJ@Luv0Lja+>>=d8P|u{uweHIepy(o~)2%^GQWWNx!&(mp_%'
        'yZUnS$lPKrq<xUIboCXq?+%!otd+D6k=Cxhg7)13bAz>!_F>Xiep>*2`M39q{-4zPF4<Aq5#F)xMAi3vI@8$iNUPt0'
        'uCp$ZIYzolopnYxs=fDxe8^v8-Klzay@$4(nC~j<DeV)aSDbicuCU(HK1uqx`f~EfTxNZ#I@he9t1o9i-$DArcpf0_'
        '(_|o3=cV=2^2p$L{*?@J_2uM|!SQ^C40iS9<dMO-;Vc>A>dVRF9Dw8bBKca{7sya8j||QYm&h<zU(WW!IRMA=Z)CXo'
        'ZU7sm<&nYhe3^XX>dVO^gX8%M8R6>7$s>c~`6`KU^<_U3ws~Z5Zg|Z{O8Xl5mfCA(^y^%Izu-Se#$%3=_DwQY@~hc6'
        '`S&+`y!7=CpAfVbP;<mY$s8w>)VxY2t2q)hP&;TpEbu4D6g9__sjhy5_TvI`l1x+A7&6_}SJ1OcV4AWS(r(6Py7~(G'
        '-X)m<<N8N+W;>as&VMH}wLCJvlG$o4MCQ2qa`MQWA(7I4K<2voa`MQWCG({HJDKn5E9g5DFc;vsenOV0^W(`PEsqS&'
        '5&t7gU41#*59b0L*H6hZ^_>#7RLdiS<N6P>+|`$pM+V3BpJaurub}G{FgTX~A}d{eIj`5q;JolRStV`s<>Ybv<CuLx'
        '*2}-IVH@=88enjoz9bu^jlP1`RlwjleML68`U+at0fXc8AF|oiSJ1i=7##D>*%nt{LEmYBv5n*OU$Rx&ugMnucN&1f'
        'ar%aAbM@uqk->5LANk4ESI{{;z~GpFOMZ6s74)437~42bW5_Sk{y=tUd1P?Rd&w?WU(WW!u^nri(%n>@y}C=wBZK3V'
        '(mk%eg7!cGgX5IZz3#r8dtiXUaca;gYCpe1UxD%Kk>eK`9P{1G=l~z-JELWvm4|pa-7o#3hI8%E!aO4Veq$b$<2Q^R'
        'llEG6T;>^Wo>1e+JgHxkz+8aiIvzbGZPY;Rp5|%oJc7P(yvL`%x@rXN<pKuBdjfjK)mPA7GGK7-Xu;09`f`o~oFj0&'
        'C!*)1osgc@^2p$LPfX9d`f~Ef;CN3$FSz=0^2p%ak(6F^_2uM0_`bL$$NN=jr=-`Uoq}H1^2m6}4XVC(chl9E^ZmmN'
        '^bS?$8Q!JpoWpxmcQ#={`a9I^LuqHHkElAg`LQ-;WD?US(#}Eu=jzMJBa?(am3B`0hpR6qk4#efr?fw!f4TZ{K2yZ@'
        'z`D&%UrGBD`hx2AzaWF{bc6l_-<W&t>NoISvj3T)|68!>sR7?;<4k?K&6IzqLjRqZ^~#mDzwxZvxe!eN=Ts(ioJXl*'
        '#`eUvDM8b~H`3C=x6{&T&qzid+o>c?&)ob5eWL^zY^PE*19S5g^o<f=u+2-;jLglKlgGBjwkb!mN~SE$tmToxb}mn|'
        'F*je%Irl%7U8cQZIiwv<b24>Sdp0eP%)jg-X@5?0x%vv)zYNT4_OY}p&`(@_1?^u3<{y?@+7;=iuD*h<Il#PPd8A#5'
        '=9S;LMPI&OL9FkR9`Ny%X+HSIXntw$qXn35pZH5wP^ML-g_zuDY!qg?dkkb=up-i~MvJ=oa`MPLXT_vlofdcX6|~P9'
        'n7>&GY1g17U3~@ZlLqD)E2T79X;)uCXBxwNfaAFq{fwzI`AchgWN<v!re$1xIeBDoJlCORU41!uWN>b%OUt?X3ffNy'
        'a{!L#hO~mT8_;kqj||QYjc7$zU(WW!IRM9V23ASh8CgXwj|`6I^sKV0FDH)-j^}i&imR_Ly)hA8#Y#QZmB1bdWN<ux'
        '%&NNj6050*(=nWu?h`nR9vPe)a<OWzzV^{~5xIo^ca;MCI#$nhoQAXd^6%?e18w<{!EsuiHB{{azMMQVI8Mv4My|e`'
        'JTf>=%d*C<zMMQVIOfZ+Ca%7m{TIhJj?*t_Q)#!OO|(2RI8NKsX0E=RJTf>=JJ9B?zMMQVIOaRj7OuXWJdSM~r(J0q'
        'X?LNmv^+96=DX3huD+b>RAd@cHBP(JcCNmh`p7h)YMl0<U%2`T+D{2gQ>w;kPukwqmv8*<6Z~)E1N*6vX+}FpyBF=~'
        '>Wh%~5hE$5-oaS{`ze8GPCH4vH|^}|tB{yKYEYA=Tod5aur4yK1??)oIo^kMbM=K9JA|(@V*T7`bf7G0S$CP%imEZ+'
        'kM@vuU)mGCciv0;jdSE%Q#Jnk)84Lrojfvas2cwRXdhQ!mG<3gS!o}qwR@)syxR&)TdKzYK-$;Uml(-4kId%uSjQfL'
        '_gsO&@jr<6bM@uqk-_mlnD%$|<>ZmU@jrwPaP?*LM=c&19RFX^fv&!s`pDp1GL#N-^=0oPvCk~}hPIYz3u!(>eS2sR'
        'bKWP~=U4qi^UHiA=wPP45wuHv`^Nt*d4nFRW1TrjhRQR=7m%;ync&Ch*M@VC(XFrc2hK?$5%MhgqhzEy-=2PJIDfBS'
        'n%_FJ1blBL-x=zB^-=0updz+-f|;D$dWVIKmiaKw2lRVG_pHN1e~{m;FzFci?TCYPEPTh|L&TLBgN79ktN{wqafbTd'
        '!gxb{hhc)Wedja9h<dwFD4>J+GSG>J`VPe;Y0p@nyuB~B)=z%%pAT1<PBzrH>ZeHiES(D9%JzTvi6&c@|3F}VoMou_'
        'dA6a}RLV}rW*Ls}MoAu-#&nLM)^u}ReK~n#8qr8Yttlg2eOYI3$!~@sQ=ZN>)V=FmS6|saZcrduf0I5PbbfzeeqLp$'
        'xp%d+bFnq*yW4E7v_FFUzPpnTqAcTb<@1*X`DS#T`i=x!@9LM5x&CwUzj_kjk->Js`bS^Ry6}<>>N^%>qoIDoQ+95)'
        'LCYg^iEJ{|o`FrSzMMQV`^aWP?M>S3>dV;|+R>ASx+a`5)cR1_W!OnAk4zhS+EDA$)2_apJTk56uc}|MUtN7Ud1PAA'
        'Glp89pK<jy_*#zqdqiJsJM#Aaz%^OrOUuqm`*X0@vvaO~t+NK@H|uKBdxp9`-iP{Ab~ScS%bybep?-s>T>Z|c?50fR'
        'aq`H#CXB1+`^?pslSd{YHMsgsz;N|t_eJ|#nP~~<>iuR@+O3(gTQMG_Z-3J=If=*BdzkULdcRZIeONrM`zGcVmVm4G'
        'AQMWvGgJ0f$b)`S&l%Sgl8CE4%gP?b5_9!_gR(2pncp|c#p%Yp6An1}$s`F^d!CcJ`gQ7eCK+6HQ2#rYLEA1pNk-Lw'
        'NG7h{NmTatEF;(Mh2)>ewAm~-SMN}N%I$meS7sh9kIWpFSK66LKFOmm=QF%WmS6QHQb6X*ZxqyOA~Tm2Qgu!WbNf96'
        '^yU2BZv!jB)ptRQa`nB?VygZ~amjDuCAj?_!vb28>-HiY<fSBYn3R_GcgAOuna|2d`!Fxdb-zuX<K@(MEqQsaz9SmW'
        '?KRdl@;SGkWxVDUq~0N3k?Ve&M1CQw#MSS$m8CEA>x?V2S%urb-}W)9N`4WmCT&iubNjd4-ewJ%Kc!hy+Ck?}vRW|4'
        'YRmY4GwR5{5BI*0m=q)KB_HMpVwSMFT&)S}x%zV6b8TV`RX<>@xq8pL4Oj1fx8%Bed1P>Y!ubY$IiDrte6@|WRq>N{'
        'uJc&Xw+MjwiG9J<d-m;JeK~n#er6rGde6V3t1l;y%y!m^t8)fA%Q{D2LEj<(W(VuS)tL!hC6B(GJTg03H)&@h-MKn5'
        'p{thvh4qlkF4mK)Gbeg+b$&!XEsxA@)|;y{FZytG=0q<ozlZge%wE=yt1~<Lb9Mg40IoYT0yWVWG8l`KN6jcUkgIb-'
        '2D!%Kj31e3HrRC?fWDmLXCE;8*$}SIN%@ki^HVt2Ju^ATT5$Dl@^G%s1Nerka{|8B^2i)!Be*)7Ai~v`GyaQgq)fZS'
        'zUAs{gzvaIGhr0hosG1N{ovYXD;Z<74E9;<n`Mo$TILiR$JINy<JCIQn4oRjdu$?C-vpn;)%%T;)w+aC(ee-2RGEgp'
        'kQqg$Y5CvTbeV>}kQq&8X!(b1rc6U$$b3(J<ht{S9<f<6ANoQD*9gu!M;`MHGiGbsX(gM()%%W-Qm2<OS6j{}Y@SSe'
        '%;p2XK=R|sLauxN@PBNPWS+3aT)nfXm<eQwR{tqmD$~#xG84%%E&m5wF4O*GE4X^+a3!pzS7~`<Fc#EAU(Px3E!!y5'
        '{$iWB+8?zU?vb`=_203rGVMLvCciNmkN(8fUag<CJZhpZWH1&dkD4FYcCPlV?NIA)h{f6G*0P<h%u(YPEfd3b!CG&('
        '>?ga7J=!>t@v^-#W`jma9(_4^WQY;1?nUW74*L|fJT>+!#yFtjqzBc#6+NVlA2rbzG8l`qpP{B<99HW~cEmN7pz|)t'
        'QQ0=9*)g@gG>*rK!F;)m6LDfN->1e&uG@!!4Cc#YoQe~J`SKd4;}jd_%V+!=CkFH7H_m98cI2!~Th7i&JGpT_P7LNt'
        'W?YC9gZYvg7vscWz9hz_I5C(nvGH4+7|fT*xEv=2^CdK{Xqn99s%)P*?3&D1(YPKb2J=-gZp4Yfe4iUP<HTUTaN|~-'
        '7|d7RxE&`3^OZC1XvYsSn6IpHSIcB0_aw8E-Iw`l7!S0uA%pp<8^6bi!F<(>hjC&sUsdB#oEXek#dsVi2J=-mp2Ug4'
        'e3gv<X&GF9J!a2kzAna#I5C*7tMM{U4Cd=*ywdgqWH4WM<DWR`V7?y4>o_r(ucz^EoMOX#y^J?nogc`5vVG>Uw=&<i'
        '#=AH%m~W)<UK<-Sm@mTk5GNhXH^PXC6NCA_F}!hNFyC;4m~mk+-!Ow}&*nW$nEEyeGi1K82G{B!gZai7W}I{|-w%c-'
        'PCA(Hdm}7P4CWhc#ETPy`9>M><HTUT?~DYd?)}@BJfTcm#S*FSL>P(HcUMRf>GwHLs{OtX=0kp^kxUyiGMI0bkvvWe'
        '=38x~h!cbP))*<{#9+R)Myfb5m~WktTH6oto@5bABlGPu(rR^(!F<t1x;QbIFUm+CCkFHFH8RAhJeY5fkugp>m~Xd{'
        'DNYRL3%*BG4Bmg@z3hG?vl$l#^Bpj<#EHRt2aT-SdP4^D9Wt`TNeA;CHnPWw!F)%I9C3;b^Toc0kIht~IptV*#XeHs'
        '5ioLTV?ze>T{k{9<D!H4t{I=iNeA;?HFC#^!F*SYPvaCD=DTd<iIWcI`_0I!WvbGA@_Pa6SbmxBsZk(K4Ced8C>SRO'
        '^ZjWQiW7tR{xS;3iNSn-8%5&8V7_NYQEmGmgZZ8t#iY%weRzkH6^i!12ghrgiI{aC&TE<6vN>NJ^c(sSi%AA)$@v;?'
        'GYR=xZu?5i*Kvd4cPtHhZPXz@pHyfPD=mT0Ol;Yv@SBvy{@wq&#Uv4oyjK<sll(ev^GOA7`(;+lhh@x)Pb_#lw)ldl'
        'mK_$N%qe|5wV7I`&7>0i2kY-?1^<q^^JxWdr==3S&7>2&Y5B@1cu%Z4<Fd{?5Pv+uCt!A6tmAfFB!T#y^%qa%vzZhk'
        'Uwq3>BmBO%Vo5Fh#!z=YwczcvG=jI847`aMX8B6bo0{>M-8a{a{5z50Z*}wU`#{Z<yuPf<w7h|=mo&Vgj79YAk=K%P'
        'IycqVejYW`3f^Wi3f``>41%{~vA>bIH0NXgJBA5J->@#$_bXqR=RBP)JE3{r)5)@XvwmTn9N$i@x2mU~e<|{HB=$be'
        'eqr4$yAA6r?To^2cg=Uu*RWf1uhUxgT-tTmGildlH;vfmp(%bLWAYulV$6_sadv>JJp~7~?>Mgloz<3(??38Uarx}}'
        '5SPUhwGZOFX8^JGs<Pf;1FUiuVSU27+TZkLR{2lK_=z3=Je&9LLFp;^DXf>Qzo~-nrm4RbcKt<0dRMZvvY!uSX{7y?'
        'tUs^!l=po^-55^qR>~Q8Uy==nJ(Sa6Z{>7pFJ{A}y*c7yycjR1`^I*T4!m!t_%y(O1bj~5gU-4zRQp{qRQp{uxH<#F'
        'FjX6q_YrkO{NropwBF;n1$*#fU~isR+7+Pu_WWb_|Fls4Ds&n!)4`WM{uhSw{oGKoJTvY{`=xPL&$BhMonEr_>bWJ`'
        'pq>x0)g1RWvXPwryS07Az~15;au0D4s$!`G^-_`DHuUciD*YFrUkUUpJM^j0e`DzvvGo1@9P}%Lex(rle}iv~r7~Nq'
        'p2M+qT7A?kMwMn2b_Zh7*Z(un{~PqHfPU2w`o%!MIOtae{VK8a1A9}SogRH4@b0zZvjSfO`063z{|n~7w=n-zXKMV^'
        'U?$c7?x^^`fUg03%~*Ww__IR%Ss?zJ5Pyvj@xNzb^4v^}r6$Bui+QMXpS-P)nwjZsITmU$H7;tx_;>1m0G;>jK2`h!'
        'Y1f9h2&wDe8@_jbKtD5m0DJpy8j4YI)ndOJ&NEnT{Ub2{orU@D49tH=Vg7T@Ump5QzW4B)sOw~1sUIn>rO&nHUk%r}'
        'HS8r^b6-fl9$Xil`p=2VcZ0ZJKkG`rkwN?oqVgRj&*gg`_2IgV`p)<l!u-1q=HIn2|1JtK|9aUi+0HT0&LyB<lw`M|'
        '|9$ZK`k!$&(EjPI>!0sklXUdBZ0C~fgtSY9xPFuX%^1+!1?|7y(2u{=RQXN?*WypuH`4x$jnL{F(Ek|pzt3R&e-dK+'
        'rvd%cp#K@@mky!NK%atsY0&>HgnnAkPXqd;LBCW8eG2*n^h<$$=@9zqEKOfKr={~jbDp94&oCJOvDa_J2vg^OSbZVT'
        'e++4tvgSXx>wkW#bP7OS<bZWeb~ayI{#S6#`v<Q7+2Q)1BgFMTAL!=?{p_HhErk9*p#K{5vw?p05c+vRGap4w)&5yS'
        'wEt`H{V&9l6|Vo;LR|mzfPP-k&kFikLg@bs`for#3+QJJq5mo9=K=jJpr1K}{u|K$5A-vGeiqQT?|<$4zh^{gnskqx'
        '3yZVeYF!5NpOe3C^J30_M)m>|rPh@;e=5>tA3Bp~1sApFPhl5htJQhhY>hh4Eu!VSH{$-K#JXks0`D~LmcFkOrBjrt'
        'xQehn+WMPnw4>@bm@laM4X3?2+uZ07G=EI(eeOWu3~qJ(T1wRQYapzj2838Y{R!8PKj8W?0OqfOA=ZCSf&UZufxr)P'
        'ng8tgmqPqYApSuR|G*IO{}1$^g8m@T9~?q|3Ft2d{lTC=D1`nK(EK0FvxAwMmxsh!|Hal{Ow|3)B8X)O!&vn9KaWBG'
        '3Fr?2{Vzl4F9Q9Au>SiJ^oNAd?+VwyPH_F}2<wk-u>ROQe6=_2eNJ~~I^ln}HLJb;65}KrtiQ6u`YVgQ{yG)>{3e^R'
        'ny9^0Yt*;njJ4|9hsHXhe}_l$lbPbDuroxx+jExa=ASlppAoSQAnCc{)2a8d;QqnM4<PC}%NU~8|5Ks<r@(WWpzpUp'
        '{SSls9}e~3$FctN&Hv}(9}m3y0DW!;^#3N%{~L$s|Cga`S0Lubz&CN+zoP!npue5C^Nm92UjhBApx;Ove{B7qK=Wr3'
        '1H5|v(=f#SA8KBM=SK~JZxoA<t-lTQe<JRDgAn@HK>s@EH_*l(SpS{1^f$rvcQaAXuL{HSt3n~}KW>2jP0%j{`h`Q3'
        'e<SE`0{uduUoeFJP0+su`UOG1Pze1EMES;83c~uQK&<so?D^*w_`VIX6oCF$Fhu`b5BeKGzX0gx53&Bb4f=OLKR@Uf'
        '2%*0Y^w)!ae$dYsLjMlv-v#}Apr0S~Gk<$J*&ky4G;rM?{^!4A<@^`v9SC#5SKw=Ci1}|h<Xge4`8P6B@M`}3I>hta'
        'fkfqNOVqXKYw-IOQ}g=7do#WLM{&C3r}uvS1aSRI0oSjTaQ%uO>-rTt{uFTiN(k4lL~#8|8SDBLxPGth8@PVYBkDQT'
        'T&Tb45dX9g*YAh0es~1yhiR~Wm>z5W;Cw$u@ehHY4*U$@6Z`hyi}-sD2*f`Z)*q1&{|tzKdWiTRfNzXt2CV;PhFJfh'
        '<{X%dXF~s-5#suD5A+{^{!GySF@*jc(4P(ZKZ5?u5c>B){~qZ72>P=^=+6fIS)e})^nY}jKiaP0{<C9h!kDQA{BYoh'
        'g^2$o{<Z{dJ`DKbA@~!(pJeX(--L+27L>m>#Q#kk^^b%83Fgj^2%%pa^y`5B2yOh%@3JcXICJMCLg?24{kotZp^ZOw'
        '`HzDBG3L&X4542a^y`8CNNxPF%YOv)k1}`u+YtKoK)*idf2)aq@Tle9QJFct=lv*fwhPSvHDUg*1@nK?5cB^Hu9&5)'
        'zP!%#W)0MP3#NYkw-jPq26fR3>Y_K4#d-b93imGw$Q@wrf-k-PPS%vDcc&YuZ{f0r>RXnqNznD{*rB8c{m-w7TBj9<'
        'xuhq=-viclPW{S;@?FbNvD7r05w$<Qx%U2V2gJV};_nXe_XrVxNr=A$^rapUfA<jaZwLLKLBAX5cMqXo3iL~Yes|FC'
        '7E9mx?!5B-6U5S$HG^21YxPTmW+{T2sxNg7F@O97`rAOi3+Q(Zq5m1^mj?Z=px-6L{IL!6w}O6W(C-pLzYOSq2Krq<'
        'zcc6$$vnk7c{r!%e@pD=i^2R+9OjP_Fn<&cF@KaZ(h$X@ly-6BGos$bDWi?Qh~0mL@4`@)FQEUl3(<dfF{Swn^xt;S'
        'f4^X9wBLo^4g4<PzW}~{EIzP)JZi;X82W!9h`&9=|3!%YzX$YpgMNF^@8HnK`YQzb1wp?9=(i7{zZZOCEFG9?zm81b'
        'eyCXh`d>%re;q>f|0vMk3;G>Fzf%bP0-&EC^gDrm#}MN`8uX(;zZ2-U456PN^z(s!OVIBG`p)NX@qx)=U;o5dXbVi6'
        '5ZAxi5Putpzb(W+CszEi`HW^t;8Uq@2(#4EzRP3xKU}|5h4NQ}YxyK7|HKgWe;Ug6EA-ikz)y0lpM1}c+F1HkK))(+'
        '=O={F{}uGlfc^w+{ISbl8T6|VcYb_`{(lDa&w~DVZTzwID}jDx;?9o?QU0@_e-8A=Y2%NrUlH^x5qExUi1MEU{qvwd'
        'RvUk8{R*I8k+}0?LX`hJ=wAT+F`D?>d~@Gh;322oHg2h4J^xp~a~f;pnNn@YT4_&?_4{XR{rtdZGuFT}d-eNeWC%V7'
        '@OgpHV<<kSq4?>Y8+)^E<upOF*@5?GZC=Eg1NfZ4XR>*bXT_ia-ufpw-I26vkbY(;e-=ZPKf9riKQHj8pB?n`h2TE|'
        '{!`#{1D^}{+9kSq(@*5|>Z&J!`47tf5%9Ty&j96LU9Z0P+&oS@o<9<#pApKR3Cf={MEsuu|B<Ht^Mv3(2L2P^PecEi'
        '1pTK%{JY*}V*Di8VED&RdMN+Lz)u3c8d2r{JM%*Clu?{+P7)KOpB~De0m`2%MEsus|FNe2a|7S|%_VOc5&t*q1M#N-'
        'J^|?0gz+~l#P~@Fd<xJX2IW5$f=>l}V&IcN{HY=Sd|MiL^N9Yl@qY*Xd_1WCRKTYOJ`DQbz!TlP`zCPOb>yQU{diFR'
        '_)z~TL)3p_;88y%=qC!nrvW}G@X3Hr3;fmzy}Z*-aGI-I*}%ESQ2sQ)rv=`G@~52F$Xjy@r%k8M2-5dJ`NN?6sYAq{'
        '6!<in`cD#zkA3}02YhnimqY*g8v0M;k+-~mzUGv*cognm2}1eP0sl4dZDIWN8nw{7_#UT?R&K4})aOus6Uv`9MER2g'
        'pH5T%$$+04cFB8KtbcnaP3B+!76-l<=of+U*Dl2PDGPjY&~FFj|0M)p68Q4KheQ0OApT2rt9XCw#Oa$#PyNr&ia`CB'
        '1ilpTg`xjVDBj9jVGyU|E}I9P`bD7pMWOyngsA`Wz@vT%&@UH)F9Uo<;OAiff%@ANam)KhJWgla_`-iSZ~-WP8Q|OE'
        '{we5xe|D<v-Cmc|A!l~^>#sEE7lQH^hVqvR5&!4Fm)6vOIPi4`_3-v7&S}|<-}&`F1HK^W7Xtm#A@nN%{~73)2K~=N'
        'jDOUx0DMK@%K$%o_(JcY%;Nr~aXNqe1)=^?zYOpNp#S9_dCyzg!)f*hUH$D>6ZD%w`Ln|K>lI@BR06&x==Xy5UlxL|'
        '4SW^gt3v#Bp!^l*)$zU*{ipnkeSve{q5QRhuLFEzDF4X`y}c`a?Votu0jGWwD1TFE|5_p1zY6fEUkmgrhv4f1Uk&)`'
        'z}EwQ-HBe_mSX;h*CWh7e>8&f*9E>F@C~8--M7^CdOCBOBEho*PW?tu{>D)LIw9h(27Fyj{Z|da*9X1^@H?UZ^o0KN'
        '{Pi{OdU5@zS}Sn<XaMD}4}4GHi^Kf0;obu8?BSgLzCOu8r+xz{e?usLy%6!&0KUGa{;LC@bo8A><;3`%wfUxh{Cxp@'
        '3&}@%n@e6?|A24s-NiI1#r%7&%r*b>pLW1E2YxJ3{7|UBrE@QMuGSIjr|3ZcZz=gmZ+nQp1H|7->PLDXPWU_it74ok'
        'sP?&^Zx8w{LB9pW{{_U~{n#d2eITdJh8zl<O%M7VLBA8|w*mdfo1Pj6J93)P+~DUsf_`hzZw2}tLbP9Z;5&eRd(iI@'
        'g6{-;SKzw<-x>H<x7(Aa!^HLT(wV^7{!so-z;_0|EtKDR{pbw(U4VZK{r^j7|M;(-d;5y<lVHyIz_$rNzccV(0>6-;'
        'e(dsh0R8U3cZ2vlhN!<@z_$Z_DCn;Yas9yY(-Zg}px-`(K8~MWIDY_-{kKZy4atUy_FH!GfWQ9w06*B`eS293S-j8g'
        'jrT7J-o(!>>c3TzlLrF(9~D0c_<2O}(?XPg81TIz{%KHuk3#T$f&T{h5m5eq5dW;Yzr|ZF*1vg=t@Ot~#NvH%_65El'
        '@LyWIFHd;!`-wJ)@&Dz4!1@pMhd}uUL;dv$(SF|mkNSN;e|QMKKkyO2j|6@I@Zp0Buph+wq1pTL{`iMN`TGMu0Qj$<'
        '{3kjkHFt^i%dYu99B}Fnh4Oz1<?k0F{s`dvYwCYQ2!0^&-vU1m`p;D8KkFi%c{9c5^t;<7{MWCqq5K1Zp9=gKqRKyc'
        '_y{sYT>qj@+}rQe{~F5w6_kHKi1qWgzz@{a|486x4j<uNBJO{$)}86U|D6W>c;LqYKNa{%5u@HU75CqyOOnq6??0>t'
        'M)5~r{ahr(`1=m{slXS3`kNnupAP(J;J=6XXF&XKI_2;--@@s((w+SL1mLFwKLhxQz&9LJ(L479r}cZM3eukd{CMD}'
        'h3J2yHTu(l9~GkgX9E8N@MD1g5$CVs)xC!%i1p*t&3=9o@H2t`5%|f#->aL`TYMg;o%7BL(w_wUL{0rW<NraUkM;k3'
        'i29oa{8->`K>sNW{U=lWi{2(9IX%<%XyCgoz|R7{Fz}m+;=j&3#yfBnr|B~83(}v0zdvZ|-&y{#8hxz)F~G;%p6pFI'
        'n$z<M_WJonz|R4GHt-99&;I<p_l_w4V}96re|9x6ir+>Q-yp>JTL=6?;2S{wT@S%827V3jt0Dd+5dZ5<g}mA3bGrD`'
        'se$)DfL{#!65!_oKkQgT?}mw@{x7Tx(vQUFKfo^v(f`(H^cMlYHUz&E_*KBK1b!LtQzkU@-W2ms_*zfk{1D)m0>2FS'
        '`M^({ThRMP%zsCJZyKaO5BRy7`VTrkMWc`Pzd8iJ9QYN$uY&$lKi2c#E8ZvK`qS{tg(&~~f50yXzCQ3r;r_SBs43oc'
        ';`;aDNxuqC{RP0!*VMl={uLU1tpAmG|C6v}ifkh|ZLqn&fBmx__-z*Ndw()LT`TPpOh12Y0Dd><?*aXdpg*M8qqJ2A'
        'aGEtiOTYe47Vp#90Q^Saf3|pEo~@bcXYmf@^v6D}4mkCHg7~)?D*p8$>TfsjsJ|ZccZJ|L0lydcDBw2(-@cQP;Fwr{'
        'F6f@yAOChJ|0du!1HS{xf49!%WO>E<zxuiw2b}ubq5MBX`8S4$e=qQxH1)qH1iuCNXyEq&zZLi~!|Tw=V*Q!+O{9PQ'
        'xf9C21^BJN{{rRDFes9566^nAWB=Xn)ZYo^-vQ;{9OC*H4g3~O{YQl;|5o7l;rxrwzhbT5O_Ecr-&>7K;E(?oDF0UA'
        'ivw>`RsK$+GR5Q<^_QZ+9zTB;^pDH+`zh}+xqd(8J!9bfwb`3c=pXJ=+0UN={uuBcs`xq~uAfJNKZDO7A^x=?_;bJ?'
        '2L2G#|9Oai_1xyKXV&4g?W;ilKOygbPI=D(e;)Xg^8W9Xcfy4CZ*LakG)cyk2b}sRp!~<7{?3NzKZk)w{j;EdBm{o}'
        '_=CV70RAHI>5iv*`g4Cy&0~S@_ML+AUjY6h@TZ~tO*Zd&MmutPV!_Y@PW@9*{*zGt^C9~GLEtZF>i<v({u1!}f&T#g'
        'r#AGTsjrJaKQ69csrpU!$Nwvo{}S-EfzL$M{qOoa$se}<O7#EwGY&ZQe}(d&hVoww5&wSRFKO!k0Pu~5pAU-^*Z)lQ'
        '3i+@9w}Ag0_y@q>1it);S}BJ9!)cZUr~UW8H-Ucud}RvzhoJr*b-He}5bLia`QG{U9|C_H_&cEg2=_k>x@|^^_1~Ho'
        'D=GxePgDFu;C~1HR*3%p8}K)A{|vO>;t=!4UEr?)e;xGi;rg@q4&vK?QFm{}!29pO-v$02@K1ohS~nppD(*iMefTIy'
        '|1t27fWH%>|6J4PWBp$Z!QU7B$IL$SR`IW({&GP5Wr+VkTmv}0`Jip!`~%RxFL>Km4&Vz=#rMx_l78a;^I@?jLHhp#'
        '{U@6G4|;z^qmT7}Jp_;A=Q8MD0seLf9>>pbz+cw%-<!8Lcr%Lo-*TPn1<p1H{;lA1S@HiT_>V061^#~YYP@%XsQ>H*'
        'T3hG$!TBeGx0%9JJ%6hx+Ak;5oSz5$3;g|Bw4cqq3^9IQ2|fq2&%IUrUr_#kMEu#UJli)_@HP_nzn%(d0_V30KAV;H'
        'O7OO?e*|wc?**ULvMV3!?mZ^%f1CeUDoFpG;B8-T1#j2o%Mk7NH<TasUqbxPLh!EzpM}}y3#;<~0sOy$&urxxGNHLQ'
        ')k#k0O&RE)|2_ylla=;b@V2ji1#dGkg3oB#E$5c?mfp%~(TSHTIQ2gWK9j7owX)8z{)5h6f%2n1*8g82%Kt|28JK;J'
        'vnu~O82=SS|4DD<X*6=S_djv}dw6XR|L>n(!Kbs*-UvP|vzfI#4YSX+RQesn{qIR}{VO+S-siTy&3FZ$TGrWGo{FjZ'
        'PpK*YQz$>``|96j{s{H_gHJKzS!dQR=ToK4&1vQ~>&#QroNm6c?D8>$m}2~XeQKwF|6(h1irLU&TAEYM`qXBoNt+A4'
        '0o6Qz0R0u9ZwP)XQT#TC{zyx|wa{;DF|CAtLx{hD^fldVq|sji`YS=734RMv{8oqlH<o@Iq2JVES_}Qg5Pu`-Yr5G)'
        'qrVdLSAjki{AQx~Et>joEA(&Dz;B~%gnm<qzlroU-MpdEuORd{*}g%)9G@obihR1ck*M=$9%tfoOUbeR_2c(~A7kbF'
        'LGa(xz;m84f*)(yqXj=+qd%0N^VmAy^Yflbmd<E?!86gazv35Vo}lxKg#HXG-))Hh7R3KV=+BRRelm?&8F+tXyr{n}'
        'R=!1|{zh9d|4;Bg0N+`o|3v89zHfp4P0)WV_<2^IcY;1ZIqh}$m0y3b(0@q-*SYaRzl+qICN+Kh3yppr=s%@|{(4KN'
        'q~O<C_NRik^JM$>bTXfQ@jv(Y^~VYQW>(rDp?}fpOGNaad-j>zf*+*OzasSII!)-y_k@JLWJLeFr{S*xe+~E;!4GuN'
        'x6e;sV!eO6P{iNdN*gEQZ$^XlV+3#ens6`DJ7qYh&EAaj@4uNL^dqgbc|w1-)&BDZKi{&a3x1&{{<+Y9XNdkg#j5k^'
        'qW?~|>`3Up2WVjYRy-dVza2#U-L16tBL0U~Uw9<+A6tKaDD=B&^jAasuMzRDB{nn7Tw~df1izYSo}UZeX4XRg{ax^@'
        'h|;%xow4F?c`gutM-hKdi|HWZ?@pC|H|cA-*@L>@|Ez`h*Ma^6!LKBWw_~yE@32*WorHdGi|HuzdqVs@q_62_FHQZe'
        '1N{x4e_!w`h~if|^iNv)orQj1i|Hivdqe!aq_62_AC3M7&|fd~ms>jb1iy?Zeubv|U4(vri|;J-`$GJ-<~_mpqp{!r'
        'tJ-#=zyEI$d<!dWtKer@eg1>s=U9J#FZkh__;<qi{RPJFd%@ex2f@$L@V@}R3;1`y$JUP>|7H<?ODk=Qh`$95)_)fw'
        '{#~HI8}#35`PllKgub1&S?IT<!STP1#XH{L1^qps|DTqRt-lfUHwk^kDE>d-2aj6j{YI=mzpK&Quir}OAF|Tw3jG6C'
        '`_~ivVaskQ_@kQoyDs>}R@x20+jc^6{gCfpi245@bw5Ahg^2$@`<f}@-*0Iq68u5wYr3g@{}SfkQ)2$L?ZoB<&q!;`'
        'Brz{~z9q5Wzngyc2mkmvD)fJ~m?J{JI<=W;W;N++x_Met{+2>N!t&i7^gH}tUuPa%MUlsGX6;3(4H60nV3pQZ?V{|W'
        'M&-T}AYfP_fC>Qwv63iYBnOEH1_(qHOgIwG01?pQdRY$=l5i+$g)<3>P=c;eB8LSF<WRGK{PXrZ^ZGaMn+N^=>#FHb'
        'e}CU!_sqQMneK<{zm%uq`oF+%{jH|>PZEDW;+L4)A^v-<yT^YN@k`7{5dTO^nA|@{xozdSUIO)NNWYr&+d*G6Lxboa'
        'fxc)ShJKXG`1RXCKguxvzajk^(hnv5_CfRyLtol1C;j%MA4>Z6{sF03%9=J{vBM{0{0`B_QZRl8>+zS0@jpnHlQ8}V'
        '8uFKf_~qD4ihmaMe=_=ih#~$;#2=}TRUrNdt=Sdv50(F7X_3Ex{ePe@_wNeQ??U<Oiu}zt{C`CS<^Kfnor&)fkbisq'
        'a;}cQ3h@uq$0`wjq|5m8-#JMCpCJ9?q#s85orCoMN$US9=nr!lzkXN{{o|y6jPyH^epnFwYSKSR<1dW#I|b1{M*2rd'
        'za!~)3Zh>_`qiZ0iS#>?e&G83bKnQ)W50vHCI4Ro{w?`09q|1v)B5{Utt(o|I(vWoKhyYs0P*)X+`meopR13RLO))Y'
        'ujBlir_0xH{;e|Tm(u;SjP9S;z^`)K%5&S2{V$@lekt@tvkdxix?E59&z5|^{x76oO8OjseUSTi8T3VSAKkwjNWVVF'
        '?}xplUqbpEe?t)cef0ZbKj}9b`GEajNPjQsbNr1#^!Jng0n%?W@-6j?NWYl$IsPW%?e*`cyDDpQd73kS@h*6ovseON'
        '<}&#Ce+$OH%nJnS^Zdt~q+h4}zkjYm|6RlQok#I!fzQ_U7K2}*%Wo_H@1MMc@!s=el=bhra3_CR;DuQVewmJQ8TcGs'
        'UJPE^ve&<V)=OFMjsMm0zZASMtp5&pnX`Eh{8EE|)}KfI-y;9P=6^EC|03`!b-hgRYjk-&`G2NQocGFHWgRTfbo?&@'
        'FU<Skm+LsQ!RP66CU|LUS4^}wJYHFz9y1*NeelAtKIeZK_#Er*`v<Xp2Kj%R{B!;T`32;EA^5e{o!752@;|K258mB4'
        'e<~;V&Yy+gg~<WGTE|&}>v!&5uAfa0Zt$jLD9cLo&41+B^Jki2ea?S2_&kGu)?YyW=aYZVf8woLXZ>yS0$==_z{{M='
        'YVi5)Go%0cvk2$kI)gsX-)toPeWV}k`Evv1KNtKKU2hfmjk>&^@^7zyx7Xi#4#YX}=Ykie0DOUt^8@gkba@qcX)CQF'
        '&Kr@YtOtHt<nRUHg<<_X@G|GL*`B{N_-FkM<UgPM2b;fINB&pZ^AEb-3h>)>c`bN(uCv#_C-qiVeDiJR`mqwcFk8TX'
        'q~qKQ{zF|}0bbhbuxX;R{&ssxFUS8D@H=!pTYnejf2S^gV9$RTu0OWEFzd+wdh&1Qf2YC!8uGs!{3n)w{&BY@^OFAl'
        'x7WXSXrru#);~Jm4=o2T%r<-eRr(+2pNHljrLDxQt=<_ADr<e0T;Klr;Dup*JO3Z+@>cMLhW=;$HROLS`M2{gZROru'
        '>+C<VEynlzF-7fCpXs)f)oxYfJ~MdK9{0JVP<?91e=_(Y_nF84{;X2@-=B2_zsHdOSLnYX=YTKO^<D#iK$l-u{`Xhk'
        'j*WKqpNMWd&WV2xcwy#(->c(H1HWIFUjr{~+3VlG%vM(8hbay}7rZd6p9H={ms7zP8}iTkuaN(l<Ua{~iQ)H49QmIO'
        '{tNdvvqzP=zolEQfA4rxS$~O6bl#uN1~1GT;1B6I&w=0PwpHl1)es-!>_3ru`mc`vbnpi?lL-FvyW~F&`uh$36Tu6U'
        'K>lAQ|D6A^X^Gyv3S||x{m$WE2mhsR`&IB?$$0`^+D!+4&@ld91uslI=_inWBKXe@`H!dkv;J)GlGixJ>)*F}2VH>w'
        '!87mBe;vGdc>}!k#cc4>R`<;F-eZ3#t2Uw7dH*{Wyv(^x1ut`PA?UwycV4VeeQn79RPcx0IVbx5hx~_tFE^ZjGsypB'
        '@W*w%Sn!p){G#IZ@8i5}F@D-EdB_<*lfer!4*XFa=XmfZbU7Bhv{jj%<eh^4kIg*gTYn8+7}lQxUgjKQz#lR6KkLsR'
        '|1XjMDd0`>m($7rB=A+b-bC=H<e5RWT>riU*N^m<k{$n(zzZ`0e1(qlS@1QwJQ2LKHEU0d_x46*^^6+p@Dsob!}^^6'
        '@!(Gw`k(culm8dVKj%M?e}Viz5B{_}=jl-=-FelP>)-9~r*iM}-9MfOFU)h`ztM3X17Gd7Rp_?$@r4cESy{>|sa@po'
        '&w&?)^*R5~Lchk~pY>lL|I^4n=f5zkF67Nixc;rr_wD}x{;YoI83q25t~V0=FS<Mi{25)R-{Nn>cH;a^EY5eXzhl75'
        'v60|^ao>4*)CKpwYN3+%s(JaRTdycqR!(}XZ~r~;7j?aVf&Wg|8x8&Mb$K}S&+9tj+0AXXS1GG1FVwgHHh5u1fS0zS'
        'z>Ak>z>CK-M|WEbmn-Xwf{%Rr-+}*G*NX=KA6@Th@IUBsB=}mne|~c5p2-Eu>K2>h@X_Ff83tb38V+7!9t~c++_8TL'
        'c&Rst`fnih-w5y*4dZtRjo(P{5@!VXI$a)0<2Ul$lvc~$QPv-S+vD4R54<o>gBQ=Ez@O9Q2=H|V{h_2E0lv=t=E9?X'
        'bieEH>qq}q?>%Jyf5fOVM?V6*Fr&bW=5+A#U5AD7WBPt$5a|yGf8PCO!{heFU}gUPXC!zTv;8Um-&6iuLErTLegNt7'
        '`7;8%^x425`u&OL^M}Xp0OD^v^l4}#`mcOvv6H_iz+ctx%=?1B?tTm5QUBHDC&6FVby7oax3Lx}t8=mM{ppk7<yb%P'
        '!dwP_#eFYdsN}tTVEp~S3-eFP-!97EW$0fq<gYvV?*qPG*Xs?wNtYiX|2JdK-j}vnSrb>UbmH#=UYKz3*L0kZgKyB~'
        '-r%LJGkq?Gw8!~B=j;xL4+k#{>-PmOxqJfrRfB)l?@s>zLH_%Kzi#mVF!}EV{#RYEC-@t>+>QL-O6&2bj=27fzNdo|'
        'e=qRDJO;i|$N4DuW?k+HUfTL80e7|{WgVI{&EX#dFAVE*{vQY5VDQiS50n2#$Uo=*j{P6W|5M;^y5IbG)Nk&$M1KFr'
        '7dCmf-@^U({?*R?=PB^Q^Z@@q9cMbOAM#z%74Xv5?-?1bB60s)a>IB3>j7RE*5~{`3clIkpY{Jv{=1QX&j0@b$IaKc',
        False, bytes.fromhex('01590400000159040000015904000001')),
    'polyhedron-2280': (
        'c-muUU|?VcViq8-dCBaQen!o4_wn-wFKt@v2x4!Cvadef24;iQfY=~4RZw<-h|r<SP&GbKHb^gs&42+K>=87AZF5%G'
        '-sP<Dery;f2cltYW}vPEP!s>xvoLG`x(C8zWcdFdC<X+K3`}q~69Y4x%?$J{TulQ5*!LGUEj|d*jnKme<S{Zp*sMS`'
        'ObnQ2fouoq2l*YOpBcqYgj<mHvj9~wL)nZ@>_AJwL=`X&V8IRwQdm%ff*k-22cSs',
        True, bytes.fromhex('2c0859420000000000000000000f0000')),
    'polyhedron-2284': (
        'c-muUU|?VcViq9&EvJ4k{fwI9)iv`EE?mDI%)SU^+m*F~*&sFcKsHDXvpj^ollRNP1yD7cfozaCNH0j70S+4M8884y'
        '41%rC3fnuM72b~x!{k6TjLi(xeE@38|9TdN8$kC!c#I7H{{zK<fRTX-&Sqj@hO?Q0zJ;;>*E4{9{|4wU5Q`0{A8h7-'
        'kP0RwJqZ0QK=sUUH6RmM7#x6p2kB!*vY!b_KPym%i2+kTqZ2#O$zY-i7zeOm2L&B0s6oLF0FT<8d;',
        True, bytes.fromhex('5eab2642000000000000000000100000')),
    'polyhedron-2288': (
        'c-muUU|?VcViq9oc=ht2$72=8>t8n>1hM(w><6<eZf!?l!_>go&sm?q)qvPAy&yINR?uLNiWwNJ&kFBH!}dtDJ(}2l'
        'W}uz}P}Ba`voL_%1K}|;{QnOW0|G_{CODgkff>$b2KpAp{$I}k_C3h`AQm%{ekLUStUwti1_+x4sGb?h2H6hM5ArX>'
        'c7%R5pbka`O#Mtq_A}bB12ut(Di%Z(AO|VPYXDDps-p',
        True, bytes.fromhex('d96f3d42000000000000000000120000')),
    'polyhedron-2292': (
        'c-muUU|?VcViq9oohE;Xt60Txw!-RzAohyLZD4j=9~%lArUu4dZg3Z_2E>Nx1+f{hf(Cn3%)nrMR(L-ewnw7v(Zu#M'
        '1N9sL;{WvwVAq4}2eFtL7#aTm2Z{p$69W^R%?gxZVt}w&fa;l{YzD9yEDRw3K-`AV&xoX-38(|cW(Mkqu^}#CVF39T'
        'q8p)~4XB@y0n>gaB>jx`>_AOmB9a9W1;{}PavA_V@Rra',
        True, bytes.fromhex('5b815642000000000000000000060000')),
    'polyhedron-2296': (
        'c-muUU|?VcViq87ohf_B<FSgP{N6tYLF^+Fw}II;6IoE$Ff}mtj5P5>Ff|}HOfQJdfE6^@qhbaI>$Af9(Xc%dZI33l'
        'pBbp<0MxYq^(+h^_ds}z4FCTF#ejg3feFrLVqk`|nSs8AvH#aIfPD{gKZwPQq@M{%KPym%i2=f90jg()vO%_k^n?5h'
        'u^pkG4XA^W0aHH{lKqS}>_AOmqKX9(1;{}P@)`h<jhlS',
        True, bytes.fromhex('cdd66c42000000000000000000120000')),
    'polyhedron-2300': (
        'c-muUU|?VcViq8tD|Y2z`WZFHn%&xm5~XDhf!I}0wq02(m<>{64`hSXEQGS(y$*$|c?D!Igqi~qXMlqSdj<>u5`$pt'
        'v%>Z+XNC7;!!S7z4P!F{bsvD5^1q&ip#kU~2#=BB|9_wu5HK<@!P!g<%y2d{(6=!5|9S?n?|Xr62C>+H`oU)Y2dQ8}'
        '(u2^?0#wfoR|7JEg~1W%caT12B>S0=^s@qGm>4kiGdi&YoeU<bfN=l|c2Lm4f*KU;0Bzuy+y',
        True, bytes.fromhex('158d8842000000000000000000100000')),
    'polyhedron-2308': (
        'c-muUU|?VcViq7SQBXRRen!pl>YDin+YCa$?2AygU0Exb4N_wdWP{X{LD@TbzZ`6Zs@V)=mqE<|i8H`KgFOQV0Et1c'
        '^;uzi=d;55v0<1Th=#G5fw~VsP5EEX!te;_9te+-;s1Z27!WWrFu~bO49svgGtjp%_WybYu<r|iZU(W~fcn8^{s*aG'
        'LehiK&jM7>3|9j(frY^d=y#AlW+eNWko2<xWtbQ+^)ouL1Dy;es(^6-3wBV@!GanT>;PdOm|p',
        True, bytes.fromhex('59b57d42000000000000000000100000')),
    'polyhedron-2324': (
        'c-muUU|?VcViq7?czoZ%EgRJwZP;TEf!O7&%fRdj+j~&hFf}l?J%1To4TufX3t}^11r7G7n1R9itnhv`Y>!0SqlxWj'
        '2I@HgHSK>r3j@eK5FR7L|NlTSAYf!*g0q<znBi<@pl@O9|Md)D--Fx_VlgA>XF}4?3Y1}DfUsGB>Y1TzknJG-Apb&a'
        'N9bn*>R@ER)X#)uKcg!<P!pJ_VnIX!a*%?&1^{x|mZ<',
        True, bytes.fromhex('39538a42000000000000000000100000')),
    'polyhedron-2332': (
        'c-muUU|?VcViq8lIK}0Z)~)I&S90zkh;6g$Fqo}yNg0KWtOmpucVajMQv+hd^n%z7SV4n5DrR7?J}bN*4cjBp_Gn`J'
        'nSpu^Ku!B!&%yw54}{0a@c%zh3<ww*nBZ(C24*;$8R%QMng#~2?}2VU1Yt2k%me~9pngUMm{|z@3`qJxwuAT}|3Yj>'
        '*pIBA6{w$y0p=DY`)$~Pn!rRA3nB`TgB0X70FaA|^8',
        True, bytes.fromhex('5dec6542000000000000000000120000')),
    'polyhedron-2336': (
        'c-muUU|?VcViq9YZ*At3)~)JT&-m#eh#euk7R)~G?2p1mRs&*hJ)Ct2rUt}@=>@SFu!07ARLsC&eO7os8n#EG?a{>c'
        'GXwP;fSUHdo`nJA9te+-;s1Z27!WWrFu~bO49svgGtjqiH4O}4-vixz2*P57m<a@IK>dsiFtZT)8IbgYYzOf{{)O0%'
        'upe1JD^NcZ1I#T*_S>)nHGzpL7DN;v2Pw#F0BSptWd',
        True, bytes.fromhex('8f73a242000000000000000000120000')),
    'polyhedron-2344': (
        'c-muUU|?VeViq8NcstE8ty|S`wnF?N5c~S|)nGP5-BJ`bvKkQEz`Yf&2E>Nx1&d<^4fd!Q1RNY7Y!J=BV0~72KN_}2'
        'qV3Vd_A>+Z9Dthszn+Bw>{c*fWcdFdC<X+K3`}q~69Y4x%?$KCTulQ5I5dEMI0#`eLd*mLHlTh+2AEl_a6JqRY)I_?'
        '^&nj!|3hp?*pIBA6=**b1I#T*_S*ns142}>Afg00h(TTh02_0e*Z',
        True, bytes.fromhex('dc039242000000000000000000130000')),
    'polyhedron-2348': (
        'c-muUU|?VcViq7iByjYQ$72=8>t8n>1hFsJ9sslV_Uu4m!_>go&sm?q)qvPAy&yINR?uLNiWwNJ&kFBH!}dtDJ(}2l'
        'W}uz}P}Ba`voL_%1K}|;{QnOW0|G_{CODgkff>$b2KpAp{$I}k_C3h`AQm%{ekLUStUwti1_+x4sGb?h2H6hM5ArX>'
        'c7%R5pbka`O#Mtq_A}bB12ut(Di%Z(AO|VPYXBnzr{4',
        True, bytes.fromhex('0eb3d242000000000000000000130000')),
    'polyhedron-2352': (
        'c-muUU|?VcViq9Y7Wn88SFwuYY=zYaLF^Tg+raEiXRo5LVQOIP<py`*YCvq5UJ#oBD`>Ds#S9GAXNC8pVS6On9!+dN'
        'Gf>X~ApT#^0Cqjdeh`b9fsx_=f1o%JFflN}*{nbrCI$$b1*o1G%4PtY!NLIY55#Q<{ftQZnSeTAY-XT-7#rdO76y=i'
        'A-WOz*?{^P88Gc<LekG@&kocCCL&o7QGgtzAg2KUUOb@4',
        True, bytes.fromhex('2365ed42000000000000000000060000')),
    'polyhedron-2360': (
        'c-muUU|?VcViq8tExhs2mW^tT)>k(i1hLCmmx0;S`<I}wVQOG(&!>;zYCvq5UJ#oBD`>Ds#S9GAXNC8pVS6On9!+dN'
        'Gf>X~sA>P}Sr|a>f$$g^{{IJx0RbZe6P(S&zzk<I1APl)|F35N`yS+e5Q`Z}KNFIER-g<M1BA^2RL=}$gKP)s2l*Fb'
        'J3>DjPzNIerhX<Q`x#x?fttWX6$>H?kb@NDH2|z)pGN',
        True, bytes.fromhex('2484be42000000000000000000100000')),
    'polyhedron-2364': (
        'c-muUU|?VcViq9oYVSUjen!o4_wn-wr}r-bv$sRpSD$VJvq5S=?A=K001=@>lc8#SfNYpKAaMo^&|r_C5p3JD!uAel'
        'h4*8_FgXwnV>1JF9e|qnzn+ERBG5e$9wWp5|3EPyU}Ru|vzZu};cRB0Z(;2J^$cL&gWL>au>tjf&HN8i!H8843(zcP'
        'xEhcNEDRvOgY+?@*on~33RJ_yfT^F+i5+MSn5Y8A0W8=9puq?Wb^sI6q!<',
        True, bytes.fromhex('e0c1b942000000000000000000100000')),
    'polyhedron-2368': (
        'c-muUU|?VcViq8Nu7AKO{fwI9)iv`E-dA4^W?zJ|?aErgY>*mzARDCSDU`jF_X}LjW+)q^7sO_Og9dvB3;+^?VC%EO'
        '_HJi|_hZ8_IS>tFGXr%WfSU5Zo`qo>&^-_yBg6myKrtX-WMG1`nHZSiY-XTu;c6Nfz`h5%`4B`mLO&Z&KO+N#%?i}d'
        '!~io3p&w*BNWVGI?;!omNcx$O>_^tm0#wfoWivXl11$v;Rlqoa1sy0zVL=TFb^uOeo3{',
        True, bytes.fromhex('a561cc42000000000000000000100000')),
    'polyhedron-2372': (
        'c-muUU|?VcViq7)ojJ?N<FSh4^{*Qbg4q0T_Ji4)vddA}$ZA0B=d4fQYCvq5UJ#oBD`>Ds#S9GAXNC8pVS6On9!+dN'
        'Gf>X~sA>P}Sr|a>f$$g^{{IJx0RbZe6P(S&zzk<I1APlu)4%}sJ<!dEAS_0RnLxk>)X&HOGYg@g0ZBi|b`T%rUx@7p'
        '`;qmt0`)U7z}$jlzYRN36PT!CK|}#^kb=Ah07+w;O8',
        True, bytes.fromhex('e6f8b642000000000000000000130000')),
    'polyhedron-2376': (
        'c-muUU|?VcViq92yspxTt60Txw!-RzAohyLZD4j@bSDZMSq+H2+~6);4TufX3t}^11r7G7n1R9itnhv`Y>!0SqlxWj'
        '2I@Hg#EcCLVAlifJOp7ef^GN@1Z)gUU>=Cg$iNJwA#9K;1RF@#voL`C192N8T#gZ_AI4@v($9>d|9?HmJdl4Ox)J)3'
        '?Pmq*XJUYvh0xDv&kocCCL&o7QGgtzAg2KU3G0^3',
        True, bytes.fromhex('d9ed9a42000000000000000000060000')),
    'polyhedron-2384': (
        'c-muUU|?VcViq8t%+=zQen!o4j=JO_3Dz($dlr;!SJnz<gVfjq*>jNCd=buYHC#|ONH2)Z00#~B3>W|;2EkTmh3y^A'
        '3h&2;VR9fE#%2cUJ^(f4e?1GsM4)>hJVu89|AAsaz{tP^XEQM{!`aM0-@?^2Fo1mzbn_vIZiId|pngUM2%8nCpNRox'
        '7D7MBc94E6px;6InUVA}A=!_tp9QF%8OmmKVh36ZCaQpO01G-$kivo&6zl*PwuPh',
        True, bytes.fromhex('3d98a742000000000000000000100000')),
    'polyhedron-2392': (
        'c-muUU|?VcViq9Qo{-{{en!pl>YDin#T$&k?2AygU0Exb4N_wdWM4&M@8tb*P#UUcGn5U|3t}_CL4!R51^|gcu=QDC'
        'dxx{a`>|n|9EgUonSr_wKu!5y&%$sR=pG1<k>US;pcoJ^GBCl}ObpC$HZ#z-a5W7KVBhmM7#)J>M(Ae)>Stttuvvln'
        'nHXSZA@qZ62kEy0`W>X78A(4AlKsf~S%B)9p=?GccA%wTq6!!XuwVxTDJ*zF!43d2DU)R',
        True, bytes.fromhex('cdc68542000000000000000000100000')),
    'polyhedron-2400': (
        'c-muUU|?VcViq7i&$#B0$72=8TVgDSK<r0ar@(Asv!y6(m>L+{Z=E1q4TufX3t}^11r7G7n1R9itnhv`Y>!0SqlxWj'
        '2I@HgHSK>r3j@eK5FR7L|NlTSAYf!*g0q<znBi<@pl@O9|Md)D--Fx_VlgA>XF}4?3Y1}DfUsGB>Y1Tz28Mt2ApH-4'
        '{)O0%(9Z_c!N`EAp9#r+MjLjZCNNROf`|g-AO(310A6&I{Q',
        True, bytes.fromhex('e882c142000000000000000000130000')),
    'polyhedron-2412': (
        'c-muUU|?VcViq7)N;!7O<FSh4K}nrMAoh`o+rVtu2Rl*NFf}mtNkvz<8W0<%7sO`33L5NDF$073S>gR?*dB?tM-$u6'
        '4AgS~YTEyL76y=eAUsBf|NntvK)}er1ZOibFvHo*K;OdH|LYmRz6ZG<#9~I$&xE9(6)3~R0AaHL)iXocAlpIuLH>o<'
        'j?m8r)WOJrsh<hSenuO1pe8U;#e#?e<RArk4FJm7n;`',
        True, bytes.fromhex('272ee242000000000000000000130000')),
    'polyhedron-2416': (
        'c-muUU|?VcViq8_6Yn^b)~)Jz{p-eqAokU#+raEXwQ>|TObv|vob?G@4TufX3t}^11r7G7n1R9itnhv`Y>!0SqlxWj'
        '2I@HgHSK>r3j@eK5FR7L|NlTSAYf!*g0q<znBi<@pl@O9|Md)D--Fx_VlgA>XF}4?3Y1}DfUsGB>Y1TzknJG-Apb&a'
        'N9bn*>R@ER)X#)uKcfvhP!pJ_VnIX!a*%?&1^}6?qB8',
        True, bytes.fromhex('68789a42000000000000000000130000')),
    'polyhedron-2420': (
        'c-muUU|?VcViq92xF_XMTDPiWJ>#c?AokU#+raEoTf9-&Ff}mt*27tcU}`{Ym|hT@0V`;*N5u>b)@OzHqhWg_+8#}8'
        'KQmCz0jO#J>sc5;?t$<a8UFtViU9#50~4Ih#J~(^GXs4KWB;#b0Q(-~eh`ZpNk0>kepa9i69a_J0#wfoWrJ)7=?D22'
        'Vmm@V8&C%$1Ezi^B>Nd{*nyhBL=_7n3Xp>o<TU_T^rY_',
        True, bytes.fromhex('4825aa42000000000000000000130000')),
    'polyhedron-2424': (
        'c-muUU|?VeViq9&CO^|Dty|SmaL<>6Aolg^tHJDFi<hFXk=20MEQ&dYU}`{Ym|hT@0V`;*N5vrE-~eHRXa)xBv%>q)'
        'ussrOk0!RC8K~y~)b#)LEDRv`L3oS||NjHUfPj&K3C?C>V1~1qfxd^UX<z_{2G9?OAS_0RnLxk>)X&HOGm90jhk=0&'
        'iT%GGqzmMKi0ugbk@d3z?Pp?uxdq978(?feh$<FDlpqH&$ZG)qwVmD',
        True, bytes.fromhex('ede5cf42000000000000000000130000')),
    'polyhedron-2304': (
        'c-muUU|?VcViq8N(U^L$K3>w%s-OQ5h@G(IAeeox#1YKy=Trr=L25v3_j?n-?9eQkLrv>z!D^O0F$9Z)*dTERtf0Xj'
        '6*DmCN_p)6mL;*D*~88b#16`qum`aZA9mi?BP?LQ@1E~|5ZgdlU_Xe>4AgS~h@Y%sU<glSVF<m^e~<y}4@R&J|AByw'
        'feFk5u^Abdfi#2-QUznPl`$~18L}`OdwJs^#BGdlIYyv<7@G-6KQoekAXyJG59D8nZiIeh`&ohdnHXSZA@noavja7O'
        'iAZ1^z=9MMjIdw_MF9ZDL7J%'
        , True, bytes.fromhex('213f5442000000000000000000060000')),
    'polyhedron-2312': (
        'c-rG&U|?VcViq8-nQeaPZlQ;xBh!k5AhvAiIxu_9O>HoHrO6dA8>9xrzVpcu%y!=K8q5Z%0kPL^@ddN*x9$hCL25v3'
        '2CSgL9u+e%?0xROfBRYC{YFkDb|ALRSz&t+d%a!BJ`fuu24aKMfY@vxQy3W-{ueMX$l0(kJnr#41TmYD;s1Z2I1n&0'
        'Fu~bO49svgGtlR7HT?_>j}EgiyqJ>Y!~hNxMxaWF94k;i6O_#c6lH|6*})+PVFT@J0O<ny7wlJduqv1w6Ox?>`&oeM'
        'VRp#b08Qv;VGwlocL3>QMshzBl73d849qRa`X3zzg#inLmYt&my8UcG9WXaDBH7P?<bNPp58{L34ib6@`;qk{+s}j?'
        'ey;35P1uMkU?9O#0w{&RQWPk40RU_C>Zt'
        , True, bytes.fromhex('7d1d7342000000000000000000100000')),
    'polyhedron-2316': (
        'c-n1JF%H5o47Ag<VMR!Y2Qcvkkg75<@gSCV;URp0FH|rhu`w~i#K0SZoz$&c8p+Mo_T_9R697obEZO&SEOzf@@toT$'
        '<JamI@MCf6VaXA^KTq2n#=;dWIWW4ayl(*O`>Y;VuJ(N3t1~_Y<7vLMz_rCc1n<d53&FJ5K+@ubIu{%ml?AGG3t=Wm'
        'nK70U-!wQQFE-eP$q64TW>LQv_BlWmGfK15x0Ej$zKp6oOGb&R-za`c5vfJ<S)KVb^FRHJ7*aDTedzVi6<FZAi_`1$'
        'HDBu+#m9{!(%9!<yVs>(3*XcaVPoCn'
        , True, bytes.fromhex('e1c04242000000000000000000120000')),
    'polyhedron-2320': (
        'c-muUU|?VcViq9&<<a2i@mR%i<srpGAoh`o+raFdeH+2-QwC~aHb@PKU3D`L%<fFJI#j=D1z63p%XVOK5E~@UfE6^@'
        'qhbbzx&_+%{m%;TubcaBABb&rR@ffIzC8b(9heOi1F^wsfNW-<o&!L<T#SL?XDtiEzFWdjyBHb%|7QT=|Nj{onBZ(C'
        '24*;$8R%OWo4pBS1`ETqmhA@_z~R6MHU%Wd2Gq~U05c1rp8-ifkgNysLH>o<j<6qDKPyl_69ddG2>pyU>_AOmq6!!X'
        'upk8mBP`fKQ2+pS1EQY'
        , True, bytes.fromhex('b7bb6342000000000000000000120000')),
    'polyhedron-2340': (
        'c-n1|y$!-J5Jo@$#U%wZFa<~sVim*?NGLQ^Y(a-;*dQc5bw)r;VeaDCaUxE-_}TLF<!lSUQfkWQ;?y3ltL^7<YnZ$4'
        '(evHzCmi=g{+eAI_b^A78GqyKrpZy3fq4Yh?`1tpmyK?=Rx5H|!|A@#;QtFV0q<#zLO>>#P>B_FAK6#vZ-e_`QkgF^'
        '-@wo;utotjFjr@v`w!JezaT>(`YQP{t1mY68sT%)<CEl9%&q+ZczmDy'
        , True, bytes.fromhex('cc6ba542000000000000000000130000')),
    'polyhedron-2356': (
        'c-muUU|?VcViq7?bmPDwwk64qHxEBK*l%(J%yvC-0L<olv>40=so@8*L2ANsPk`AM4@e$zI(Z+ghV3x>A&@voFG!pL'
        '4jSwkFaSslf)C7FX}9XE@O~?9doTvE=g(ic56nL+Y!70C)PUF^F=n9d13>&=mw}<MoQ0t^vJ`3;Bg6myKye^oWMG1`'
        'nHZSiY-XTuVeG<kppHu{3=cErgY~lk^@9LNjsZzOGm?H5pnhh!n*a5n&=Upv9i)#L$$lmz{j5M4CI(FXj85!82Y`tx'
        'U>tyg5f*f?paumy0B%mC0s'
        , True, bytes.fromhex('aa6aed42000000000000000000100000')),
    'polyhedron-2380': (
        'c-muUU|?VcVipkX-sa@-SjAC(@1KJp_K}I(z--RblTg^mYC!B6Y2t@qYCvq5UJ#oBD`>Ds#S9GAXNC8pVS6On9!+dN'
        'Gf>X~sA>P}Sr|a>f$$g^{{IJx0RbZe6P(S&zzk<I1APlu)4%}sJ<!dEAS_0RnLxk>)X&HOGYg@g0ZBi|b`T%rUx@7p'
        '`;qmt0`)U7z}$jlzYRN36PT!CK|}#^kb=Ah0B_-yD*'
        , True, bytes.fromhex('795aab42000000000000000000130000')),
    'polyhedron-2388': (
        'c-rG&U|?VcViq9Iu+MU;kC$|`>gPWMVkc}l2xhNvDh9LrIaR@IkQxx1#UusHUiQQg%m%3eu@4$VgV~{3GGI1H4T#Nv'
        '6*SnRVg?2SDUba>vLyC1d)V25*umKn_8|6&!_ND9g$3*n-t*lLVjBqy><6(yZf9U*VEEO^z)*FLg<;)vUa(y(KtX08'
        '{T~Qe8JK_&!e#@CGD6wxV4p+SPu4IngeS5vuq|l<>t_e6g6Uy`>j9bi|38EcvIWLwD`Q}2Gh|`dQmo(v@f#ytjuEII'
        '#%4m&&y1v>f#F|0$h>%9*g<q7^dsBP3e*qt3loxlMjLjZCVMy$3G^B){6X;oi$_qL0sv0|sH*'
        , True, bytes.fromhex('a1c09a42000000000000000000060000')),
    'polyhedron-2396': (
        'c-rG&U|?VcViq74>?v~cOjmYvWLj|$#J+rfHkkd$w+_r+X>tY32B`tDH=1OC+0Hv&gV`W8Aojze7%=;O>wYjBqz1%h'
        'zzQ1dQ85F<uIKLix11H;Z|YQH2V&ct6}AVlm)n)>1F=D3AT~%1hz)YT10w^&{{jXEIU5#+d#m-FAZ9Z%{QnOW2LeV0'
        'CODgkff>$b2KpSXrk{b~(P0*bn~OycF@VE_5vUR(#|qTX1ZA@UMH!)Nc5ui+*g*RlK)Qhb1^bm9tO_Q_gk&eeeiop5'
        'm>rJ}gZ#k4ut3!25W0RgpnjO0j7a(!klYU>>p^@_*h74e@ISJCR-k^EUzm{n@5&C;gho^W{RfLgP~^fA11Mnt0HbBk'
        'wE'
        , True, bytes.fromhex('212d8f42000000000000000000100000')),
    'polyhedron-2404': (
        'c-muUU|?VcViq9g&RToO<FSh4%0r5WK<pzEw}IKSB^H9&rwr7<Y>*ldd$s>!Fnif$J1`rh2E>+LxE{>zOtm`1fE6^@'
        'qhbbz#s%8@gU$-?Z=U;ZABb&pR@ffIzBd1z9f%DQ1F=DBKx}59o&!L<T#SL?XDthZ;`A7(U5pI>|1$vb|No2(OmH?6'
        '12de>4D>CG{j-*VA@U^)!-^aIVExQU`k9dQvjSz97$9sGpnhg38%WlJLJ#C$i0ugdY(O2144C?vknCr)VFzjg6IH-C'
        '00kW^NMXSaiUI(gK%~Y'
        , True, bytes.fromhex('40ffcb42000000000000000000130000')),
    'polyhedron-2408': (
        'c-n1JF%H5o5W7p#7O5MI>?}NiA%agKvCx+=vN0gRj9^7bNIa;VQ(b$Fn(A67wc|L+jED-UAoce1-R-*CUh2~mcwd|o'
        '{?+RdR*vHP^4oKORjXJzG})RsE~3q6@yIHgZ_LIXC1znL+ar>|8$Fh%ZDmwiNsd4PF33x-!%q0h>1GIoY~9)hJ&QuI'
        '6TM=e>A49cS(ASdz3)9;?^(*IuBA#luX=8vlKo2lRbuHsXFLc0Abj;edgyT$K;Eq18NJPK^>Bw?&g_-@+x=tXPbNPf'
        'Bn!uC`eko|y-|N`der6'
        , True, bytes.fromhex('9dbc5842000000000000000000100000')),
    'polyhedron-2428': (
        'c-n1JF%H5o47AfUu(L9-u(N~I(uHTR@dy^WF!2Ny1~wLcP{E22W1my(q)tplBsbT@mvhb;1Hg#FQhYA==k7FLpJ&@A'
        '<F>td{F+{Wu;d6{Y>qL9v2X=T4*VT;@f$qKGGLwomhVY3h(gW9V6Aa{Du$D~g9WZN{2_E5t<gX*5gW)N&d3SDo>5z%'
        '+AHuLA!UZWocN~4j#jb9Bk!c}v1S(C{{h}-RC`8gCVfl!qR}0KDtpT)Q}r9g&moVsSa6Zg>ddDeR6~7745=B3pYH4w'
        '<_auuFN1qYU-NTP6n&%o!xg=(zn{HLuT8%m?$j5-U*&!'
        , True, bytes.fromhex('fb66e142000000000000000000130000')),
}

# Locate each mesh independently:
def mesh_bounds(data, name, building=False):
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
    if building:
        for _ in range(nf):
            end += 5 if data[end] else 1
        end += 24  # bounding box
    return start, end, (nv, nuv, nn, nf, size)


def preserve_crossings(data, start, original):
    """Keep the road height and corner lighting shared with Tokyo geometry."""
    def faces(buf, offset):
        v,u,n = struct.unpack_from("<3I",buf,offset)
        pos = offset+12+12*v+8*u+12*n
        if struct.unpack_from("<I",buf,pos)[0] != 1410:
            sys.exit("Unexpected Tokyo road layout. Nothing changed.")
        return pos+8

    target = bytearray(original)
    height = 12+12*471+4
    target[height:height+4] = data[start+height:start+height+4]
    src, dst = faces(data,start), faces(target,0)
    for row in range(660):
        count = target[dst+6]
        if data[src+6] != count:
            sys.exit("Unexpected Tokyo road face. Nothing changed.")
        if row in (207,210,214,217,224,233,242,243,252,253,341,342,343,344,659):
            for k in range(24,16+12*count,12):
                target[dst+k:dst+k+4] = data[src+k:src+k+4]
        src += 16+12*count
        dst += 16+12*count
    return target


def restore_meshes(data):
    # Restore only the mesh records owned by this patch, not the entire DAT.
    # The following bytes identify the unchanged record boundary.
    for name, (encoded, building, boundary) in ORIGINAL_MESHES.items():
        original = zlib.decompress(base64.b85decode(encoded))
        start, end, counts = mesh_bounds(data, name, building)
        nv, nuv, nn, nf, size = counts
        ov, ou, on = struct.unpack_from("<III", original)
        F = 12 + 12 * ov + 8 * ou + 12 * on
        of, os = struct.unpack_from("<II", original, F)
        if building:
            valid = (nv % ov == 0 and 1 <= nv // ov <= 20 and
                     (nn == on or (name in MIRROR and nv > ov and nn == 2*on)) and
                     (nuv, nf, size) == (ou, of * (nv // ov), os * (nv // ov)))
        elif name == "polyhedron-573":
            valid = (nv in (ov, ov + 21) and (nn, nf, size) == (on, of, os)
                     and ou <= nuv <= ou + 65535)
        else:
            valid = counts == (ov, ou, on, of, os)
        if not valid or data[end:end + len(boundary)] != boundary:
            sys.exit(f"{name}: incompatible mesh. Nothing changed.")
        if name == "polyhedron-573":
            original = preserve_crossings(data, start, original)
        data[start:end] = original
    return data

# All mesh insertions happen in memory. Only replace the DAT once complete.
def save():
    import tempfile
    with tempfile.NamedTemporaryFile(dir=f.parent, delete=False) as tmp:
        path = pathlib.Path(tmp.name)
    try:
        path.write_bytes(d)
        if f.read_bytes() != source:
            sys.exit("level6.dat changed during patching. Nothing replaced.")
        path.replace(f)
    finally:
        path.unlink(missing_ok=True)


# Two towers and their elevated connector, also reflected for the right bank.
LINKED = (2348, 2352, 2356)
MIRROR = {f"polyhedron-{n}" for n in LINKED}
source = f.read_bytes()
d = bytearray(source)
if len(d) != 12000000:
    sys.exit("Unexpected DAT size; cannot safely restore Tokyo padding. Nothing changed.")
original_size = len(d)
restore_meshes(d)
# Added geometry uses zero padding at the end of the file.
# Reclaim that padding when removing the added records.
if len(d) > original_size:
    sys.exit("Unexpected restored size. Nothing changed.")
d.extend(b"\0" * (original_size - len(d)))
if len(sys.argv) > 2 and sys.argv[2].lower() in ("original", "restore"):
    save()
    print("Original sky meshes restored.")
    sys.exit(0)

def half_width(number):
    start, _, counts = mesh_bounds(d, f"polyhedron-{number}")
    return max(struct.unpack_from("<f", d, start+12+12*i)[0] for i in range(counts[0]))


sky = float(sys.argv[2]) if len(sys.argv) > 2 else 3.2
water_half = half_width(1310)
water = 1.5
if len(sys.argv) > 3:
    water = sky * half_width(30) / water_half if sys.argv[3].lower() == "auto" else float(sys.argv[3])
edge = water * water_half
extra = None
if len(sys.argv) > 4 and sys.argv[4].lower() != "auto":
    extra = float(sys.argv[4])
left = float(sys.argv[5]) if len(sys.argv) > 5 else 175.0
right = float(sys.argv[6]) if len(sys.argv) > 6 else (left if len(sys.argv) > 5 else 195.0)
if not all(math.isfinite(v) and v >= 1 for v in (sky, water)):
    sys.exit("Sky and water width must be at least 1.")

if extra is not None and (not math.isfinite(extra) or extra < 0):
    sys.exit("Strip extension must be at least 0.")

if not (0 <= left <= 500 and 0 <= right <= 500):
    sys.exit("Skyline reach must be 0 to 500.")

def repeat_sky(name, vertex_start, uv_start, xs, scale):
    # The sky and its reflection have separate UV indices at each join.
    # Share the actual UV values across each edge, including the far corners.
    reflected = name == "polyhedron-45"
    if reflected:
        front = {7:3, 4:5, 6:2, 5:1, 8:4}
        sides = {7:14, 6:15, 1:16, 0:17, 4:13, 5:12, 2:11, 3:10}
        cap = {6:7, 5:8, 1:6, 2:9}
    else:
        front = {7:1, 4:16, 6:2, 5:15, 8:17, 10:3}
        sides = {7:12, 6:11, 1:14, 0:13, 4:9, 5:10, 2:7, 3:8}
        cap = {6:4, 5:19, 1:5, 2:18, 11:6}

    def point(i):
        return struct.unpack_from("<3f", d, vertex_start + 12*i)

    def uv(i):
        return complex(*struct.unpack_from("<2f", d, uv_start + 8*i))

    def put(i, value):
        struct.pack_into("<2f", d, uv_start + 8*i, value.real, value.imag)

    # Keep the front centred at world X = 0. The stars are rotated, so
    # horizontal travel changes both texture coordinates.
    across = (uv(front[4]) - uv(front[7])) / (max(xs) - min(xs))
    for vertex, index in front.items():
        put(index, uv(index) + across * (xs[vertex] * (scale - 1)))
    mapped = {vertex: uv(index) for vertex, index in front.items()}

    # Depth is shared by the roof and the side walls. Split its UV direction
    # between them so the side quads keep area and the roof stays continuous.
    depth = math.dist(point(6), point(1))
    rise = (mapped[6] - mapped[7]) * (depth / math.dist(point(6), point(7)))
    outward = across * depth
    for sign, top, base, far_top, far_base in ((-1,6,7,1,0), (1,5,4,2,3)):
        step = (rise + sign*outward) / math.sqrt(2)
        mapped[far_top] = mapped[top] + step
        mapped[far_base] = mapped[base] + step

    if not reflected:
        # Preserve the existing ceiling centre and front-facing triangle.
        mapped[11] = (mapped[6] + mapped[5] + rise) / 2
    for surface in (sides, cap):
        for vertex, index in surface.items():
            put(index, mapped[vertex])


MESHES = (("polyhedron-30", 544, sky), ("polyhedron-45", 544, sky),
          ("polyhedron-51", 554, sky), ("polyhedron-1310", 197, water))
for name, half, k in MESHES:
    tag = struct.pack("<I", len(name)) + name.encode() + b"\0"
    if d.count(tag) != 1:
        sys.exit(f"{name} not found exactly once. Nothing changed.")
    o = d.index(tag) + len(tag)
    nv, nuv, nn = struct.unpack_from("<III", d, o)
    V = o + 12
    UV = V + 12 * nv
    xs = [struct.unpack_from("<f", d, V + 12 * i)[0] for i in range(nv)]
    if abs(max(xs) - half) > 2 or abs(min(xs) + half) > 2:
        sys.exit(f"{name} is not the original size. Nothing changed.")
    for i, x in enumerate(xs):
        struct.pack_into("<f", d, V + 12 * i, x * k)
    p = UV + 8 * nuv + 12 * nn
    nf = struct.unpack_from("<I", d, p)[0]
    p += 8
    for _ in range(nf):  # side walls: move their culling planes too
        nx, ny, nz = struct.unpack_from("<3h", d, p)
        if nx and not ny and not nz:
            dist = struct.unpack_from("<f", d, p + 8)[0]
            struct.pack_into("<f", d, p + 8, dist * k)
        p += 16 + 12 * d[p + 6]
    if name in ("polyhedron-30", "polyhedron-45") and k != 1:
        repeat_sky(name, V, UV, xs, k)
    if name == "polyhedron-1310":  # repeat the water instead of stretching it
        us = [struct.unpack_from("<f", d, UV + 8 * i)[0] for i in range(nuv)]
        mid = (min(us) + max(us)) / 2
        for i, u in enumerate(us):
            struct.pack_into("<f", d, UV + 8 * i, mid + (u - mid) * k)
# City-light strip: part of the town ground mesh. Move its two ends outwards.
tag = struct.pack("<I", 14) + b"polyhedron-573\0"
if d.count(tag) != 1:
    sys.exit("polyhedron-573 not found exactly once. Nothing changed.")
o = d.index(tag) + len(tag)
nv, nuv, nn = struct.unpack_from("<III", d, o)
V = o + 12
UV = V + 12 * nv
pts = [struct.unpack_from("<3f", d, V + 12 * i) for i in range(nv)]
uvs = [struct.unpack_from("<2f", d, UV + 8 * i) for i in range(nuv)]
move = {}
for i, (x, y, z) in enumerate(pts):
    if -36.5 <= z <= 0.5 and (abs(x + 162) < 1 or abs(x - 172) < 1):
        # The stock strip is asymmetric. Solve each end independently.
        move[i] = math.copysign(edge, x) - x if extra is None else math.copysign(extra, x)
if nv != 1528 or not move:
    sys.exit("polyhedron-573 is not the expected mesh. Nothing changed.")
p = UV + 8 * nuv + 12 * nn
nf = struct.unpack_from("<I", d, p)[0]
p += 8
faces = []
for _ in range(nf):
    count = d[p + 6]
    corners = [struct.unpack_from("<HH", d, p + 16 + 12 * j) for j in range(count)]
    faces.append((p, corners))
    p += 16 + 12 * count
added = bytearray()  # new texture positions: the old ones are shared between faces
slots = {}
for at, corners in faces:
    xs = [pts[a][0] for a, _ in corners]
    if max(xs) - min(xs) <= 1:
        continue
    us = [uvs[b][0] for _, b in corners]
    mx, mu = sum(xs) / len(xs), sum(us) / len(us)
    rate = sum((x - mx) * (u - mu) for x, u in zip(xs, us)) / sum((x - mx) ** 2 for x in xs)
    if abs(rate) < 1e-6:
        continue
    for j, (a, b) in enumerate(corners):
        if a in move:  # repeat the texture along the new length
            entry = struct.pack("<2f", uvs[b][0] + rate * move[a], uvs[b][1])
            if entry not in slots:
                slots[entry] = nuv + len(added) // 8
                added += entry
            struct.pack_into("<H", d, at + 16 + 12 * j + 2, slots[entry])
for at, corners in faces:
    dx = [move[a] for a, _ in corners if a in move]
    nx = struct.unpack_from("<h", d, at)[0] / 32767
    if len(dx) == len(corners) and nx:  # end faces: move their culling plane
        dist = struct.unpack_from("<f", d, at + 8)[0]
        struct.pack_into("<f", d, at + 8, dist + nx * dx[0])
for i, dx in move.items():
    struct.pack_into("<f", d, V + 12 * i, pts[i][0] + dx)
struct.pack_into("<I", d, o + 4, nuv + len(added) // 8)
d[UV + 8 * nuv:UV + 8 * nuv] = added  # done last, because it shifts what follows
if added:
    if any(d[-len(added):]):
        sys.exit("Not enough padding for the strip. Nothing changed.")
    del d[-len(added):]  # the file ends in zero padding, so keep its original size
# Keep the waterfront flat under the last row of buildings (Z = -66.64).
# The rear vertices also belong to streets and the tunnel. Give only the
# black surface its own rear edge, leaving the central opening untouched.
def extend_waterfront():
    start, _, counts = mesh_bounds(d, "polyhedron-573")
    vertices, texcoords, normals, _, _ = counts
    vertex_start = start + 12
    uv_start = vertex_start + 12 * vertices
    face = uv_start + 8 * texcoords + 12 * normals + 8
    rear = bytearray()
    # The two banks use front corners 415..424 and 425..435 respectively.
    for index in range(415, 436):
        x, y, z = struct.unpack_from("<3f", d, vertex_start + 12 * index)
        if abs(z + 14.402) > 0.001 or abs(y - 50.142) > 0.001:
            sys.exit("Unexpected Tokyo waterfront edge. Nothing changed.")
        rear += struct.pack("<3f", x, y, -72.0)

    for index in range(135):
        count = d[face + 6]
        if 112 <= index <= 120 or 125 <= index <= 134:
            first = index - 112 if index <= 120 else 10 + index - 125
            corners = [struct.unpack_from("<H", d, face + 16 + 12*j)[0]
                       for j in range(count)]
            if corners != [357+first, 358+first, 416+first, 415+first]:
                sys.exit("Unexpected Tokyo waterfront faces. Nothing changed.")
            # Horizontal face with upward normal and original material/UVs.
            struct.pack_into("<3h", d, face, 0, 32767, 0)
            struct.pack_into("<f", d, face + 8, struct.unpack_from("<f", rear, 12*first + 4)[0])
            struct.pack_into("<H", d, face + 16, vertices + first)
            struct.pack_into("<H", d, face + 28, vertices + first + 1)
        face += 16 + 12 * count

    if any(d[-len(rear):]):
        sys.exit("Not enough padding for the waterfront. Nothing changed.")
    d[uv_start:uv_start] = rear
    del d[-len(rear):]
    struct.pack_into("<I", d, start, vertices + len(rear)//12)


extend_waterfront()

# Keep original group spacing, orientation and depth, including the
# angled tower on its low podium and the recessed waterfront blocks.
# A group moves as one unit, so a reach limit cannot split a walkway.
DISTRICTS = {
    -1: ((2308, 2312, 2420), (2360, 2364, 2400, 2404), LINKED,
         (2284, 2288, 2304), (2292, 2296, 2300), (2340, 2416),
         (2360, 2428), (2352, 2412), (2308, 2312), (2288, 2324)),
     1: ((2372, 2368, 2424), LINKED, (2316, 2280, 2320),
         (2392, 2396, 2376, 2384, 2388), (2332, 2408, 2336), (2344, 2316, 2280),
         (2376, 2380, 2384), (2372,), (2280, 2320), (2372, 2368), (2392, 2396)),
}


def span(number):
    start, _, counts = mesh_bounds(d, f"polyhedron-{number}", True)
    xs = [struct.unpack_from("<f", d, start + 12 + i*12)[0] for i in range(counts[0])]
    return min(xs), max(xs)


def skyline():
    edges = {-1: -span(2352)[0], 1: span(2368)[1]}
    buildings = {n for groups in DISTRICTS.values() for group in groups for n in group}
    spans = {n: span(n) for n in buildings}
    copies = {}
    for side, groups in DISTRICTS.items():
        reach = left if side < 0 else right
        rng = random.Random(317 + side)
        cursor = 0.0
        deck = []
        while cursor < reach:
            if not deck:
                deck = list(reversed(groups))
            group = deck.pop()
            mirror = group == LINKED and side > 0
            lo = min(spans[n][0] for n in group)
            hi = max(spans[n][1] for n in group)
            if mirror:
                lo, hi = -hi, -lo
            near = cursor + rng.uniform(1.0, 3.6)
            if near + hi-lo > reach:
                # Fill small remaining gaps with a single original tower.
                n = 2348 if side < 0 else 2372
                lo, hi = spans[n]
                if near + hi-lo > reach:
                    break
                group, mirror = (n,), False
            cursor = near + hi-lo
            dx = side * (edges[side] + near) - (lo if side > 0 else hi)
            tall = rng.uniform(0.87, 1.21)
            for n in group:
                copies.setdefault(f"polyhedron-{n}", []).append((dx, tall, mirror))
    return copies


copies = skyline()
for name, offsets in copies.items():
    tag = struct.pack("<I", len(name)) + name.encode() + b"\0"
    if d.count(tag) != 1:
        sys.exit(f"{name} not found exactly once. Nothing changed.")
    if len(offsets) >= 20:
        sys.exit("Too many copies for a reversible mesh. Nothing changed.")
    start = d.index(tag) + len(tag)
    nv, nuv, nn = struct.unpack_from("<III", d, start)
    V = start + 12
    N = V + 12 * nv + 8 * nuv
    F = N + 12 * nn
    nf, size = struct.unpack_from("<II", d, F)
    verts = [struct.unpack_from("<3f", d, V + 12 * i) for i in range(nv)]
    end_faces = F + 8 + size
    q = end_faces
    for _ in range(nf):  # one material entry per face, all pointing at existing materials
        q += 5 if d[q] else 1
    box = list(struct.unpack_from("<6f", d, q))
    real = [min(v[i] for v in verts) for i in range(3)] + [max(v[i] for v in verts) for i in range(3)]
    if not (7 <= nv <= 8 and 3 <= nf <= 7) or any(abs(a - b) > 0.1 for a, b in zip(box, real)):
        sys.exit(f"{name} is not the expected building. Nothing changed.")
    new_verts, new_faces = bytearray(), bytearray()
    normals = bytearray()
    if any(mirror for _, _, mirror in offsets):
        for x, y, z in struct.iter_unpack("<3f", d[N:F]):
            normals += struct.pack("<3f", -x, y, z)
    for n, (dx, tall, mirror) in enumerate(offsets, 1):
        # Scale every part about the same street level, including raised pieces.
        points = [((-x if mirror else x)+dx, 10.3+(y-10.3)*tall, z) for x, y, z in verts]
        new_verts += b"".join(struct.pack("<3f", *point) for point in points)
        for axis in range(3):
            box[axis] = min(box[axis], min(pt[axis] for pt in points))
            box[axis+3] = max(box[axis+3], max(pt[axis] for pt in points))
        block = bytearray(d[F + 8:end_faces])
        p = 0
        for _ in range(nf):
            count = block[p + 6]
            # Reflect the winding, plane and lighting normals as a set.
            if mirror:
                nx = struct.unpack_from("<h", block, p)[0]
                struct.pack_into("<h", block, p, -nx)
                corners = [block[i:i+12] for i in range(p+16, p+16+12*count, 12)]
                block[p+16:p+16+12*count] = b"".join(reversed(corners))
            normal = struct.unpack_from("<3h", block, p)
            first = struct.unpack_from("<H", block, p+16)[0]
            dist = sum(a*b for a, b in zip(normal, points[first])) / 32767
            struct.pack_into("<f", block, p+8, dist)
            for j in range(count):
                c = p + 16 + 12*j
                vertex, uv, normal_id = struct.unpack_from("<3H", block, c)
                if mirror and normal_id != 65535:
                    normal_id += nn
                struct.pack_into("<3H", block, c, vertex + nv*n, uv, normal_id)
            p += 16 + 12*count
        new_faces += block
    struct.pack_into("<6f", d, q, *box)
    materials = bytes(d[end_faces:q]) * len(offsets)
    # insert from the back so that the earlier positions stay valid
    d[q:q] = materials
    d[end_faces:end_faces] = new_faces
    struct.pack_into("<II", d, F, nf * (len(offsets) + 1), size * (len(offsets) + 1))
    d[F:F] = normals
    struct.pack_into("<I", d, start+8, nn + len(normals)//12)
    d[V + 12 * nv:V + 12 * nv] = new_verts
    struct.pack_into("<I", d, start, nv * (len(offsets) + 1))
    grown = len(normals) + len(new_verts) + len(new_faces) + len(materials)
    if any(d[-grown:]):
        sys.exit("Not enough spare space at the end of the file. Nothing changed.")
    del d[-grown:]
save()
strip = "to water edges" if extra is None else f"+{extra:g}"
print(f"Tokyo sky {sky:g}x, water {water:g}x, strip {strip}, skyline +{left:g}/+{right:g} "
      f"({sum(map(len, copies.values()))} added skyline pieces).")
