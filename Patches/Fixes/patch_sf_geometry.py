r"""San Francisco street, wall and building geometry.
  py patch_sf_geometry.py "C:\path\to\Data"
  py patch_sf_geometry.py "C:\path\to\Data" original

Fix flickering shadows on roads, pavements and buildings. Align the
crossroads textures and keep the first hillside backdrop level with the
walls. Only level5.dat changes. Use original to restore the converted mesh.
"""
import base64, hashlib, os, struct, sys, tempfile, zlib
from pathlib import Path

def street(buf, faces, uv):
    # Use the wall's own upper corners for the skyline. Drop the two
    # low vertices which folded each end of the polygon back on itself.
    for i in (6,13):
        faces[i][16:40] = b''
        faces[i][6] = 6

    # Map all four junctions with U running across the downhill road.
    # The transverse rails in the painting are one texel off centre.
    for i in (107,108,109,110):
        f = faces[i]
        ids = [struct.unpack_from('<H',f,j)[0] for j in range(16,64,12)]
        xyz = [struct.unpack_from('<3f',buf,768+12*a) for a in ids]
        mid = sum(z for x,y,z in xyz)/4
        for j,(x,y,z) in enumerate(xyz):
            slot = 325+int(x>0)+2*int(z<mid)
            struct.pack_into('<ff',buf,uv+8*slot,float(x>0),float(z<mid))
            struct.pack_into('<H',f,18+12*j,slot)
    # Match the repeat boundary on the long road to the junction edge.
    for i in (44,45,48,49,53,57,58,26):
        for j in ((18,42) if i==26 else (18,30)):
            slot = struct.unpack_from('<H',faces[i],j)[0]
            p = uv+8*slot+4
            struct.pack_into('<f',buf,p,round(struct.unpack_from('<f',buf,p)[0]))
    # Give side streets their own UV slots so other tiles stay unchanged.
    for i in (70,71,81,82,91,92,101,102):
        for j in (0,1) if i%2==0 else (2,3):
            struct.pack_into('<H',faces[i],18+12*j,329+(j%2 if i%2==0 else 3-j))
            struct.pack_into('<ff',buf,uv+8*(329+(j%2 if i%2==0 else 3-j)),float(j%2) if i%2==0 else float(3-j),-4.)
    # Reuse actual road texels at the four joins. Preserve the fine rails.
    road, tile = 149675,237649
    for k in range(128):
        for depth in range(min(10,k+1,128-k)):
            w = (1-depth/10)**2*(1+depth/5)
            for x,y,row in ((k,depth,depth),(k,127-depth,127-depth),
                            (depth,k,depth),(127-depth,k,127-depth)):
                for c in range(3):
                    p = tile+512*y+4*x+c
                    q = road+512*row+4*k+c
                    buf[p] = round(buf[p]*(1-w)+buf[q]*w)

    # The supplied smaller levels contain the neighbouring grass bitmap.
    for p in (road,tile):
        for n in (128,64,32,16,8,4):
            dest = p+4*n*n
            for y in range(0,n,2):
                for x in range(0,n,2):
                    for c in range(4):
                        a = p+4*(y*n+x)+c
                        b = a+4*n
                        buf[dest] = (buf[a]+buf[a+4]+buf[b]+buf[b+4]+2)//4
                        dest += 1
            p += 4*n*n



    # Spread the abrupt single-corner lighting change across the next
    # road section. Both sides of each shared edge use the same colour.
    shade = {532:0xffc2b6b6,541:0xffc2b6b6,556:0xffbfbfbf,517:0xffbfbfbf,
             596:0xffc4c4c4,477:0xffc4c4c4}
    for face in faces[67:107]:
        for j in range(16,len(face),12):
            vertex = struct.unpack_from('<H',face,j)[0]
            if vertex in shade:
                struct.pack_into('<I',face,j+8,shade[vertex])

# Store repeated UV pairs and normals once. The extra street triangles
# use the space freed in the two Chinatown meshes before the bridge.
UV_SAVINGS = {756:117,638971:180,1702539:210}
def mesh(buf,h,selected,removed,extra,reverse):
    nv,nt,nn = struct.unpack_from('<III',buf,h)
    uv = h+12+nv*12
    start = uv+nt*8
    normals = [bytes(buf[start+12*i:start+12*i+12]) for i in range(nn)]
    p = start+nn*12
    count,size = struct.unpack_from('<II',buf,p)
    p += 8
    faces = []
    for i in range(count):
        end = p+16+12*buf[p+6]
        faces.append(buf[p:end])
        p = end
    if reverse:
        for i in removed:
            normals.insert(i,bytes(12))
    else:
        if h==756:
            street(buf,faces,uv)
        keep = [n for i,n in enumerate(normals) if i not in removed]
        index = {n:i for i,n in enumerate(keep)}
        for f in faces:
            for j in range(20,len(f),12):
                n = struct.unpack_from('<H',f,j)[0]
                if n!=65535:
                    struct.pack_into('<H',f,j,index[normals[n]])
        normals = keep
    # Reuse identical UV pairs to keep added triangles within the mesh.
    savings = UV_SAVINGS.get(h,0)
    if savings:
        if reverse:
            coords = buf[uv:start]+bytes(savings*8)
            nt += savings
        else:
            pairs = [bytes(buf[i:i+8]) for i in range(uv,start,8)]
            unique = list(dict.fromkeys(pairs))
            ids = {pair:i for i,pair in enumerate(unique)}
            for f in faces:
                for j in range(18,len(f),12):
                    n = struct.unpack_from('<H',f,j)[0]
                    if n!=65535:
                        struct.pack_into('<H',f,j,ids[pairs[n]])
            nt -= savings
            if len(unique)>nt:
                raise ValueError('Too many texture coordinates')
            coords = b''.join(unique).ljust(nt*8,b'\0')
        struct.pack_into('<I',buf,h+4,nt)
        start = uv
    else:
        coords = b''
    result = []
    mats = []
    it = iter(faces)
    for i in range(count-len(selected) if reverse else count):
        f = next(it)
        end = p+5+extra.get(i,0)
        mat = buf[p:end]
        p = end
        mats.append(mat)
        if reverse and h==756 and i in (6,13):
            f[16:16] = bytes(24)
            f[6] = 8
        if i in selected:
            if reverse:
                f += next(it)[40:52]
                f[6] = 4
                p += 5
            else:
                if f[6]!=4 or mat[0]!=1:
                    raise ValueError('Unexpected face')
                f[6] = 3
                result.append(f[:52])
                f = f[:28]+f[40:]
                mats.append(mat[:5])
        result.append(f)
    body = b''.join(result)
    out = coords+b''.join(normals)+struct.pack('<II',len(result),len(body))+body+b''.join(mats)
    struct.pack_into('<I',buf,h+8,len(normals))
    buf[start:p] = out
    if reverse and h==756:
        for q in (149675,237649):
            buf[q+65536:q+87376] = buf[390780:412620]




PLANS = [
    (2873712,
     b'flattened\x00\x0b\x04\x00\x00y\x05\x00\x00',
     434267,
     434267,
     [336, 649, 650, 651, 652, 653, 654, 655, 656, 657, 658, 659, 660, 661, 662, 673, 724, 726, 727, 732, 733, 734, 736, 738, 739, 744, 748, 749, 750, 783, 784, 803],
     [559, 561, 564, 565, 566, 567, 568, 569, 570, 571, 572, 574, 576, 577, 580, 581, 590, 591, 592, 602, 604, 605, 606, 607, 608, 643, 672, 673, 675, 680, 683, 685, 688, 689, 690, 697, 698, 700, 702, 705, 707, 708, 710, 711, 713, 717, 719, 720, 721, 722, 723, 724, 725, 726, 727, 728, 729, 730, 734, 738, 740, 744, 746, 752, 755, 757, 765, 769, 770, 772, 773, 774, 775, 780, 781, 782, 783, 784, 786, 787, 788, 789, 790, 791, 794, 799, 825, 826, 830, 832, 833, 834, 835, 836, 838, 839, 841, 842, 843, 845, 857, 859, 860, 861, 862, 863, 864, 865, 871, 874, 877, 878, 880, 882, 885, 886, 887, 888, 889, 890],
     {34: 22027, 98: 22034, 100: 5645, 102: 5644, 156: 135, 337: 22027, 365: 5645, 459: 22031, 467: 22031, 472: 5646, 487: 22031, 488: 5644, 492: 137, 501: 22027, 776: 134, 802: 22034, 805: 22034, 870: 22032, 913: 87563},
     '731c3feed68c8bfa2e30779b2e8d273f211715f222832e9f572acb7bfb096a3f',
     'b16ae142082ca7a34ec4917d9d704d36bf751813319824837b0e8619e4499cdf',
     b'c-rmVd9+p4eE{I|)L4f&G1Lh}t1`qGtwgL0_lQPm<CL|ki?|F}jfqpS8bw{kRMfb9f^{f@Oc9wSJ_nRpxkrVdwzgPZDmY+Q!~s;$'
     b'J_jTk`=F-X@Ad8LdG`&x2jBPCZ{2%-`|PvNKKqRK+#~@20000000000000000000000000000000001>wOerJ(dn>c*ip0YI6MnK'
     b'e`N2Tn?9enx>p*@{iNs6P1B70i;;!(k6yVczHZm+iuYdAy|8r93E70SQ@ZH#e#NCjPRPd3+$a6;m376%#~+ui>b<J)n~t5crJo$1'
     b'P5t$Oh4Dl8&6ch^K6|uNpW-{ec&E7dsN=E^*1TW5_n_{@r2}iqIk8i%x-B}XUt#IlHDxZ?r`G2mKCrH^_~e@MPgzxb_u+R6i~H1+'
     b'Gx_~Oto{>j-Zx$PPR)F)dT*>xy0p5cK2--6o4d_dZFg>Q`oON)!d-f&w_LY#Hgj6{^u}kl`%|24j9an~tXlHZ!t_C#>Qk#dAKS5S'
     b'I%8(nY{|#R6-Nx+Ih{GFrf#opm)(?YpU%9mdpdm7j_KENwlQAVv3ELSUf1l6zGoF|S*_FDi+ZJ%N#%ms<9lXWqxsr4*3R#ZxG>EI'
     b'XT>`|Zr|W-<h3u(EIghZGk?Rku8ximBW~HL@VhZf7JYHqHMOSs&F~4ucg{X98++{7=zPbv8(Vnyj`Ok!caJa3Iqt}G;z#?XRlTZ;'
     b'H{G#)`rM!&WnZ53t0vp7e|`N8h55<+1)p7TWp>?bN#Tt*2dC9nRM#4Nhd;Gr_T-KI)9l}iwdOngjUBTmhW5|0rNwA{o_=CLde3!T'
     b'vX#3J?iYT(eEQ49|D1JJ`uVD>ic|mcp!CW6`lmO{-lo=k$4tMgSULKp!h0WFn67+eP<DNC{les{uWC&*?URGjCmuW|8-ChOx%L-N'
     b'zw%V!_GI@3@6WoZ)_R%wLig;8<eG(#UwTaX^vb6SA10S9c>lqR(r4!Ub$WN7{n9l*y0G8WbEX!?ez{lrSo^-|)HPEIV-MUrdu+G9'
     b'X}FBbx-KiepZtCAHTzzeF57QeaaD3|?=_t-OlME*nT|}__nCWMuk@}5Mi<6iJ+Aof!RM#5C-uxeO+M{C_h-Gb4M$&{eR1y}7CrRZ'
     b'VY$}tyj_mUCSKGfn=)>4uIcCWJ2IQtrAt=z+xu#@)vT(+3r`Ilkc}I#Pp<u4<smy{&wX@i_DP4KwdOnL+9R_`oexN-teM=XefR7~'
     b'du9_4>5@MD<gDm&JyLx{cF*dXX^wcfm}k3dDxcl@X>s09jw-%3>C9Z?_Uu95&nAxFFP-(BS%taR_R1#i(IuOH_4HcH_1cm%3o~Za'
     b'?Dv1#J6%8Es_d5SzFk~)%PGZhteAUguk4;b)U4~SQySd1qYmhp-8rRwHgaOS^sfIJT^PT1T;bh6JHJ++4EyT3#TRE|lfC;acwm05'
     b'dWQWo?6)I7YnR=5WBY8>>JHh0ZbxU6?>iv7ZKvA`Pyha@!kA>trtN6u#6fB0+?xt3e!e2QPT$)8t-`n;jw>v`V_<{V-Kb?9(mOw@'
     b'S;lGY>`xnD<dk;lo&VN89ra0v^y@g=80YHSV|!*B&o$-_=~b)EU-<O-;_p|SovuFVg5q5ZYsR{BYR0;5=chIM;!V@n<fX|UuibQ>'
     b'vToSgK7Wd@f4rh^tZt*KJ8X(;KC3ma=gxVqxcbHO)BD#~EgJPvhiua{)7qu;hRuC+&bN+C=WKgqt!1g1X45jZmVUB)<;#VYlV2}B'
     b'`}v8r>ND;BgVH61CB@&~-y>ad{qn+$1G;6C-rPT(Ht68&$*h0&>|Z^*Xk%M^y}q&~;}#dztiB+-wQ85b*zeUGKm1e8@x!?Bg(h3x'
     b'uh-GqVITDQrfKS~$GX$h?0=8mIL(|LYu3+K-_IT$wy;m0byU;O(y#kZR;v7s$7acOU-cPt?Oy5BPY%r1e{X&9!On-J&s09WXu-}$'
     b'XU`5fDP2B$VDa{WyJz8YP5))rbkTPGii@W7O^pm~Pq#>1*AE*xpPvNrF+n__M9$zKJ|l=vE|C*<!XtvXXAqy8v(7IC@fA69cGRV4'
     b'gjoM+ABoE;S04q4>sdxl>=@;Y5;+6Q$SFtv$T8P3C34P;<n-4)fGx!5L3~&cZ>adcxL+gp2ZPJVzo%l$JeR2}Z1b*>IPb-!aGjmo'
     b'$oiiZDYveUt*Fia+~!=b9m>dw^~Gc>+?HFjCnIBdDPIQh?{emR9EsNjadi_f+b_%LH(?##jMN#}ygmrx)taMCSe;{kLi1VQMAK}v'
     b'dmHFiP2tVRvB8%)+w6lJ#~E*x$bT!6<9Gz1^ttAnk!jw`Ip&r#&VCg+zkQ*FmcKg3u~puOddqpRy3mB{ueyx7tc#TOUK#7+%Sc_S'
     b'+sL-ixrK6?GQX7jE1GsXXsh0g>~oSb#<sUKXR@W<i-~!0GmMcVDw;0miJWCU9+~dDN&WXx>slV<FD;|~VNP{9_auUx_sYl*b3SV1'
     b'I)69F-?bHO7wwvOIvTglHJ2A1*Rd6-j_fm@uE_UX&E__u1?o1wqV?vqbX(-LYb(8n)0~cNp&X#?Zu7<hfTUGj&uP~}*M?|Vo9)mB'
     b'm#Z~hKiVZ{TUJ+m^R?va7Fw<zIr_+VTUmc?*GjKzwkzZMeYNYK-{@y0z6*cX_IE*ic_gOsw#_+R`!aHp9Pf7NWEHR(`+R53K^t>k'
     b'B>s65?~hyBIW07w4x3@w&JW^$C?h8+<DGqMIXX4tarc&FRuJDC#197XLnZPb2;$L^vSyXYAGev8-#e@tzCB#fgyrthN|$$!$o_B7'
     b'r2cn-9IT5#gFUDTwip*^0-zpaa!fNW**eZg_e$!2*ROLC+}{KM000ut)&ebTUL$hvNa}w^h|S~O<eQ(9`z*<KFQb3b@cS2cN9yvK'
     b'Rr9|p>_6+ZGFZsN%gA4`ZT)4HlfNR8zh>Kfzc~!^!<>#ef3w&l^50_}%E<3f#{Ww9h~(^-<olobB$Bg78UI<oM<d?_w0q<kza;1L'
     b'ihJh#E#%>mviz<a0002sfAq~UO_vhirIE72oNY?v?;9y=o1FRGBcE?mMq6|*Bd25JT`ui&UjOPCiTBKT{cuPmzkSa4Jq(G&Va{bG'
     b'@~;fyOLD|@U9y?;PfzN9-$fW7QbxZxBywH1u8Sk{?2+@`3+G45>XdW)?HnnqOBvU%VQUkPnM0HM-;wj}oa6tHNX~9$>_2wP`Hrzp'
     b'Ire28a~>OX%2BVn_KB1gYnQtAj+8Yd=lI_}QdZvm$03oj^5$P0DJyUO&`4RA<a}S#&>a2O`<|N5-jVySJ#yxBiF{ty+d;e`h}V?J'
     b'38z~d#D9!TQ&;#7mji=%StPFO=A{1r=Y22IW~T-5EhWnR+ob;YEmf7V{$39rEP1(%hfH3rsK2bFjCWSQT1I|YXaAoDBqjdi=H_6G'
     b'SX9xt|G|02c+(<oi>$wJoee0p9}aR(iS&y_CD!HI$nnOS$ni;2iyixHh#b?DIu3ffjN_oD6mB#BYWryu{xOIrMLxf}ME<Ff>0)K&'
     b't;^L(!{7IOY8ms~C-PkCevxTtzVR<M{;qAt`TroP|NTs1zbZAB4T$V>PL9l@u9GA2sgb&rI{rB}N4cfue{5v?J2mJ0Psvdi0BCK('
     b'^Ot#LoWF!Qd9NRYIX{RTbCfD8{BA(xn4_F!c|ORwtVI5r9Ou%d&Y$z-l*)fKQr6p%Yw}5n-<7>x#xoM#BF_jNoijg{(<kzIU5DkU'
     b'bB~<&2)mV$e_P~Ocx$<ScEVPEo#S7E_|QndT;2-mIUrb1uLbdsORT?<k(@9d&_e6~^vFHJ@V?;S68UEY^}IcZN0(9mZjBtX4hrJW'
     b'gLr+C@0!c;LHsvCJS>QdIol#!f6wP^i%ToM`JO{k;yU%EIdfhK;sb*CKen(jWJwV3ABkIo@Hpu5X58*ii)?E@&bdv#9>m|tncr9g'
     b'llq_aIW6)$LsH_urA~{~c}A&iI&!>sbBUbgk(@Ik`?RJuJTi7y<*fhBk(}9)WvOd*5Wkbu|E$iwCGua7wB@0Z{<o#MKB@nip3@@R'
     b'LR}LhWnCP(kCK#lR_OG|w)j9ZF8`sCIDDS!nP!~-!;#~F6C>Ng|2ucBs6URLtClh5PYrS=wa~F*IL}yI*JF|C9*e}K=9#Cgx*iI?'
     b'yDx|z%-Lp>gLmo-&zW;)Fx`ZT`aiF0LL+mkBKb{`GqQ}F(CA2C{pXzL3l9h1-4L1ojh+i2hfgc&kCzAWI(-SCq}z;>Y-QF(ju~Qc'
     b'T`xt>4Yvt?yubgp`SMp(H2j=1Jl71%dL?ImShujwuSCkND{Pw$k(}i@^TV95UN7Zb{xy-hlv@7Dk?%$aZ80Ke{)otV(XA!&t0FlQ'
     b'$~ZTzYJ=nVJwcsEwNU-T^%VXt^cQ993$KWj8}^?|OXOb~>2r^4TmOByQvGLY8(jaRBI`fw*I^%-7R0~WrtK~7<ecNer;+bAM8>$h'
     b'Zq0cus-er$)UIk^TvufS<IPe3$};jRTTy;v+rOOryxMv`Nvrv9^2*5PV{+z?X@mKdIohJK8OPtvozK>-vI)1p%FVp}jnV%bY<`Y7'
     b'Z~M=0WdF-k$Hp#KQ|ABx00000000000000000000000000000000000000000000000000000000000000000000000000000000'
     b'0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000'
     b'0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000'
     b'0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000'
     b'000000000000000000000000000000uvPnS0}_Fu'
),
    (1702539,
     b'flattened\x00\x85\x04\x00\x00\xd9\x02\x00\x00',
     312880,
     308800,
     [78, 95, 120, 121, 122, 129, 169, 173, 605, 608, 610, 613, 659, 660, 679, 843, 853, 856, 857, 858, 870, 871, 1192, 1194],
     [35, 36, 37, 40, 46, 47, 50, 52, 53, 54, 57, 58, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80, 81, 83, 94, 96, 97, 102, 103, 105, 106, 109, 110, 111, 112, 114, 116, 117, 118, 119, 120, 147, 148, 149, 150, 151, 152, 153, 154, 155, 158, 159, 160, 161, 162, 163, 164, 176, 181, 186, 194, 209, 218, 221, 222, 223, 224, 225, 226, 227, 228, 230, 231, 232, 233, 234, 235, 236, 237, 238, 239, 241, 242, 243, 244, 245, 246, 247, 248, 249, 250, 253, 254, 255, 256, 257, 258, 259, 260, 261, 262, 263, 264, 265, 266, 267, 268, 269, 270, 271, 272, 273, 274, 275, 286, 296, 297, 298, 300, 303, 304, 305, 307, 308, 309, 310, 311, 312, 317, 318, 319, 320, 321, 322, 323, 324, 325, 326, 327, 329, 330, 331, 332, 333, 334, 335, 336, 337, 338, 339, 340, 341, 342, 343, 344, 345, 348, 351, 358, 359, 361, 362, 363, 364, 365, 366, 367, 368, 369, 372, 374, 375, 377, 378, 380, 382, 383, 384, 386, 387, 388, 469, 470, 471, 478, 484, 486, 489, 490, 492, 493, 494, 496, 498, 501, 507, 512, 516, 525, 527, 534, 537, 547, 548, 550, 551, 554, 556, 558, 559, 560, 561, 562, 564, 566, 568, 570, 571, 572, 573, 574, 575, 576, 577, 579, 580, 581, 582, 584, 586, 587, 588, 589, 590, 591, 592, 593, 597, 598, 600, 613, 614, 620, 622, 626, 627, 630, 661, 664, 665, 666, 667, 674, 675, 678, 679, 680, 681, 682, 687, 688, 689, 690, 696, 697, 699, 702, 703, 707, 708, 709, 710, 711, 715, 716, 717, 718, 721, 722],
     {0: 22031, 15: 22033, 135: 43879, 590: 132, 659: 43883, 664: 43876, 866: 22026, 931: 136},
     'c67f543c527d751eb8cc4e024064a17d7444a244060ad4aa4671ef0039af26a6',
     '6d38aee0ef1befee99978cbb9ce62cc8f248eb3c1208f2528e6a4f3b28eabaf2',
     b'c-rlq33yD``^V3{S2DE*NmIKjN>NK1`Xf3MRZ1ypYiUrsR#nyVPmsBjgrt^OirU4#1+})8N@9zK#7=9gz4oQ3J(>U9k!0SP%(-r6'
     b'C~d!==kc6(?mgf0zGpx8P7;g(0000000000000000000000000000000000000000_%BefqCr=GWV}bc?-)CICokL4Kw|xy6=uc1'
     b'5Lm0t#o5p%j8$Kon_cLWhgDg9orNbc*7EDZY)@!W_H(_etnlC>tZB`Ap0CZy#d@FqK(~9mz}_x&KzO)RVgoPaV9Rg+Pxt!1Akk31'
     b'o-V_uV)sZrATRWb(3#$t7rb`qWZjP1Z?o@$Td}s)-)1e$v*pk|rI|;kajaI^SJ>s|0l{y~n9DvX*k2evcR3riqWI8-uM}ey-_9%4'
     b'{J1#l+`nKr`@aROZ`okxmv<$*y46d!ZtqfI=fKZd#hAr{NB>;9NuwESd;KTYZ%Gl>;<vf%#~N#e`!RW0_v&+nA-y`W=^H+jk9SKl'
     b'hb(U`m+v*#yfyj+OKSd$T<olm&?f1ie4$Kt`D(Y$VSYX0j6FU$X1Wp7%y{AFv0;@S-j?$=?JCFDh>)92>}Xyz@l|8*Ukohm)If9N'
     b'a|YJCt+!Bmji+f!pD)vL#dw>VMw{6DW$joYVUqC1fdb~Q%a#*<C|gP{e7QQi5<A26?Y=Us`u)_fYF%dt+m4kmH4mC8lz8MTyxh7t'
     b'i)3%HHtPzr8lSzz8cfZ_9`4)1M&5Xtg^aGn<}Ck{U2Z)+yj-8#Eb-uLVfhO85L$fFR~(=3m=HDOkFeSOHVAKhlVG}`&n?{D)>8gl'
     b'dYoR|nJV;tt))EV)GyX_x{qFnO>SjP2W@X9mwJ?6SX|}*<ex88X7%#;1^ZoFA_oVS5bl3GLVmx;r=G2vmSe@X++rWzdYm?n`^{LS'
     b'_U~!eA9xAtSDsJ%_S0+fr1xsF@>e%9dCD#Mo1c;epH<#+;nzPCO7A<yx|J_(9M|Esu%VlJ7-P=lHC2!3&%D><7tZ%hU|n}CGo4<%'
     b'pI!86Zr=JsF&1<BhWz^dDe}}GL(C0JuVCVpHu9Y4iL7tu@1lP2=@Wc<($%QIE7RnGxBt)FaLnA`1G=~F#m${2ZzwasZ1{4k{8Ps_'
     b'<ix@`*je#_+<N^2x$Zm5<hSHDp*f>ImLn$Y4E=O-Gr4Ys2BABAK9bk$Ss?ehUc&6TeV%;FFQ56ZW%K0dKZ==$GzkwKU-f^cdizU;'
     b'RyNc&%@3aun$oed>ElmFgf33inGC+uLJe=0HO;)<Hgw@9ex|bGIyqwDo8~^NmddBgRyL1XxKKXRx`28A-C6R&=t5@i-3M5KnnC7+'
     b'vktK#O9q>NczKO6U}1B4TbX#{)FofaZw`M`JXxohd?|-PeCy*%vi{o#!mD>*m9P3nhjy*sLH3IKT0Xa4X7@U@kgtZwEKkZ>dBq>O'
     b'&G#G4k|T!unsXkXC+B!Mr#ax|HR5j-UX^<^D;j#cXplVHe`fFw{}ytI(S78=1~RLjqp$3D?;BQnO;34KU72m%__aKzMkr&$zL5)W'
     b'?$1Jw4v;_G(w8N8_mPj62xcKM9?Y*fW21gPz*fK6!@Rrv1!m6oxp}?OiygjDg)QqOvUtC@*kxgUs4ibw)6lSuEdOqi_1rd0Dx|N@'
     b'zBpUMbKB^gEV9~7dDfDRa@0>J<g~9w%Nqusl|NfFnC;1VOCGl%Ngm&C5-Zl>qP%$P&#c6$mGaGs>sZ|piSl0wMVbFMW6fLcmt@I#'
     b'2bl|<Nnm5<H82L;*vz(<ADsGaJriqvD>SuinT>4bk_N`RGrwi?=B_k0*0*6z-W?fUh^=RHnjRJw-XF{EEc=}uY(JfKI&NkUetlQ?'
     b'>!aQ*aCu#!cg}4>+0E|>#pm~7XL7wO<O)a(`|J0{!kyMN!rCOHu>s{xLWht#p|QTLO%F^-p*iyuWqaoM7>ngEz#9Iz&^W5%nXt1}'
     b'#nAgVE3wPoc|)oeU&-ceXgIiL?1``{jZY6Qcx5dcRW2>mdr<|`*nzR3O$v32>Qdwe8}{x;^28~H*h<})wArnSv4>F?j6b(E%L|A6'
     b'B8R+tSN^N-efjrNo8+LWuga5>w#lu3o-TKuzkw|&(Jt(WZU!s9!y|0#(hY3pYca-sL)Wv{%^wM-A*F?m?-yXTzFQ+-t671~nq7yT'
     b'I=-5X5A_w+e=<%kRie4jCbgt6EGUN%l6pZlE{hb}*2!h6dm>6$ee--+jVhlD<z^0NJL(4shrezRzA17id;O1{lFy}N=F$BS`*7Dm'
     b'cKL3kFtx)%*6mI?X{}d1*4489o31Aby%#@XWqa=sX55^t>k?Rt4WCd>SJ%5HQ`&dx)(?auvE|I?_Wo?_uzbF;THpD?m=TACRteF;'
     b'a%|VIO~0=b&UU?Lif`^ETw7OMUbp{$LY`TF%4-_U6ZF+)r0rb$yX@PglIfLoYgwtf>rKNZhqI&QqS-t8H_SDouZEezLfGUSud&6K'
     b'&I|J^b=Q^1mm(yuY!<fd%3|a6sbg50Z?G&69~0Ir<%(SCR5f;}WQd$=ePH;*g$?9GL07^PA2pF#-F8F%sChwN;!(<@)ArNyNq@Z*'
     b'nt!LfV&o?gBY&ADPb^qAJpWW5<Km!%@US`E<k<5~!lTExmXrS~6@GqAE@RQdmr`^6RL*!P{+o!qJqsC+rcOv*U#6yUd9$+NP1n{m'
     b'4y*NQM2)W+7(ZCtDIzFu9b?hcW5VZokC*38DkRnD@q_$IRPBh5?hTc@UYHa<^Q}j60q-v&&elzpKd)Fzx-{o&-GCYQ#pY3cblpm9'
     b'@K_Yr(pWdhEWUgt$QW=TLdx~f%sdO4Oebp&4X#;hThzfz23gsItK~OY)86I|);+oX^%L^DiAV0;P0SUdq)j5r2s1iXH_sCfu@QY^'
     b'L*EnMl@GKi6IL+kSJu!}nYC$LO<u4rguN86V{_V<xL5kEB>6%vKXz$G4q4t5l={`At87%sqp2-dwhBMyC78Z#a*>s4CyA>+>mh#_'
     b'G&Xh1f{SeVFDa=NR`>-s>hEFxtd57gy;&o3twO%?uVIz$-KpF?IHF6rd&U#9S@_Bd<`Etz*{r-KlX7+__CRJWe(f&T>i37Bq{nqV'
     b'JiFYEmrqxDQ&3WmpgEp>E?<zp$=NHcXRW>Rfcd|q{dOu@?o=*ES{Ktvx#6{TY1<y05JomU;<0vZvM?;~Eb)(+1hHF_IH|bb7IAB8'
     b'AF095YjtOmy@W@L*MtmQxK%jpb;_7Gx>4G>O8$|$v=7p*^!JosJJpUQmY8IGyT*4y!)CLL-#0nKUe8%sh<NY^%h6iL<TnRPY}gE8'
     b'|0i9g_uK9e3cb-o{L#2sXgXk;l>5|5;oQzq(obzV$!)uyGF1@<$xZSsFzv41QTCpF%yjdMCh}(U9n&}#Ag`#AWEzyCtGpv=m+7Mi'
     b'W#!!+3!BB|uj_LD9H3L$qin+ZD5Vbr5~ti#J}c?VHMd#MTS~v@xOT!k_O_WB0^VZFem&31?oT#txb~Xv{kYYp+4sA!zh>MK6Z0OG'
     b'tAFAjUb;uB5b*G?9EaJ^%(Uf}d!lk(NxQx|K=^e|q%<~Wo-k=|sOWKVsrCBh8GVEaul^~Plx~PqCXW_(Bn1n-lJ1Bj3I+@R+w-kx'
     b'7<)_XT`*i6)!jpvf5biUz#NnK=dnM;hF4AEsx6bn@_&ZtZdLhCOx2fVMZ$K8Q|s4a0p450<2`G!_ddHS8g-S}qK-SnOUpgk@q#DC'
     b'eyggmo9oY8(_wdaiPsXn*sh*;bBx^4n8l7P%zFLc&&JOU(kb)euZVuSHm~-Tlh>^<mH();Zt0B4rZOw~$V$G1M!RI?{_CIrA@7K-'
     b'#x|Uj*`ZF6W~F_UR9u!vZn-0edF{t#S<J;T;VZv?NzjenAYA!jh0!Cfj=4~Q2&1Aq(0G+mDgXM6!$!q#wF*BPs~>M+jtJRp9JjWb'
     b'IplgD;hp^X%^%9X5p||lja>HOePhlEt3)M@yzrw(T-C<%`7=AsO};6}diu0vUj?0$+g7ccwy}5)w(C&Ow5e?dvn^wyA9_@65gfN}'
     b'e5x?*6DG}SmR5MH2U~Z$XIjaJ_1T!SwT06xSUy^0XP8I%{PK~7%UH`h1?0FB{n?0woN}!90JeWcE;%`I2pfAn$XL5ux3Je^RvUZ1'
     b'UoGuI-==bi@KBgPv%cJXZ+*{0=Z_eJ2M%E~1}7LB7oX0Gn@b1364H$=_~_Trz+U5p*0Bde+f8dFY@Jjwc-olxZ1tvPA?v$uOuK*6'
     b'!+65ng(V&d4DtHlygX&`dO6@u8MAMkH>+Iga+;Ff`mu3X&w1aZ^{Fy2t#L}MS?Ja!ZQuuA%G*a=HV56iEVN$z3A_L4_aRDJG@!K6'
     b'E3#hL>dAwQpFeoRTrz2u{KdhoY2Q@*P5yk{r)i$Q_Gf2Dls6CGa!lTHGuoUMe95S!t4{ATD%bbsT4P)hFwOjCqj2NIFWxb~w5XAB'
     b'%Y)ITF<ZRYYyQ(rBQ9PxE?8StJi*q6tc%MZs>H9PciL}b6~A2&rPO1^qC%11^?gG(Dy&_YsoZB~pP8pkzGIG9b=6nR4pGu8omv<-'
     b'HrpLO>t0WzqB~hW)tI5rS#+ei*YpZP-oIL~miH<O%ICE!wh7~Nc<PqMk2j8g<!h$DJHncJRT*jA|Eq7<rzzpayf?;~3U~4r@--;V'
     b'PV@_qD^A^O>Q?MfTJPzXO<zS`4pZ(=tTJ3U={Y3au%mfec+W@S)4v&(=C|uJR<giXVaoMEi>}J$hBg$!dbS&^+^?T!r(EwsHDRmI'
     b'ChPTLhGv76RH>h$E12|q>WcMWg{_)3D74v}Le_pA-LSa1Vr+={OWjTLUq5y<hm31#?mt#wmFl%mQ^vZI7Ozm+sLZE;yt%F8f6=WW'
     b'*7-F0z!K~H`Z>BkJG`qgQ_g-FX~jEdgtTu9Thp$Vwds|V9_*JA-wPk?-6`zqn_H(`SLW;5i(S~Y&pQZ;Zev8epyWI9##&jKS3^>2'
     b'>6G;Ds$_kKPTdRv*B)i2`g%<a%5^2(HD$8(dclK9nQ6v#CEb}=>wmYe$%fKqIWQwtuF-!t*vtgwUdF$S&(}On@ydNARX!{BwluS~'
     b'93{;tdl);Jpx8=U(Hw8RucXSgQaJ(xo91SQp)2d_Z&Y3vpromTlHXC%4=ay+$1xUn{waPJ3o`>V(pWLj8kdsN`YWGleI3il$WN~;'
     b'^`Lo_&r13*IalCKpOX5ZFY*NT`LKZA>yBrjQcoq{?6mNAYWMR9Y$ScCPbs1c+`Uk**PA^9Ph799_r0bIeB%#)eSh{+ppW0%`ZB-g'
     b'3|v^EoPO)hoPitnmC;XIpDR!dDz10zC)&QsXXX0MN9K51Z{@QRpK?FOyr7P9T}hR^#-F?ba}+<X|9p3zz_!PB>kri|9C&78VZ)}6'
     b'd;>?_&1<L{>l4_hozCFZzChsck8bOga+LBM+gjF*uhTEJOhVpb12faP4Hm>7oV7ks`P^oWw;>}{u9sQ%&8D}yj!%#hV-u8Axvr#2'
     b'Im&&%=}R*88R_ePzF{plBhAn$pOyO=dL>o#%5^2p_?!{f$tKg|6`hhQ`5VS9-{_MVZcUZ@N~)Bn+*dvi?EPAtl3z*tC6!E2uAer}'
     b'v*t_dKgpUZ<twRDo^oF)FGGL7XeC4aP7|!Da$iZuH5pi^!{*wC)2qi@(<UdzSySb{;z!YEw1ZMkforp^sp4O`KDfne@k*-1rTA5@'
     b'XQWE`cNX7^S3Xx=JhRTIcS7}p^N+R0w<Rvx`nk^hC~JD^y=m4|DM!&Mdd0s||BQH*c2uq_?Wm;6XLsi%Z@#JJE6DP1Qm!j$c66@f'
     b'J7n%{ohM4Fe0E&N-V;t*KP#zYnQDIM^^En@F^-Ju*{P4(eJz@dJX;slH$*O}U<i|qnd!@`mg*HdBW>_QK0`|E0=@EC(PX5`y;+?)'
     b'So0|Nm3-N)uVbtk?d=$MMt}TnHXAb1?DTKOdQI2yr#XIHjf<|^OH*a*JX2D<!GG}?cVw=9uh7L1(|&H;@y)mNyGnL6%)DK(*0}bM'
     b'uPgU?+8^`0w_eGAJn@#^ofwwXs~&%ig}yy+i@zaS@QELp;vFA3(c8ewA34F>pyY}2@UhD?FW%pvlrz6!b%Rot)vjl;x24;4t8>eo'
     b'->AAZPwYnj_$Zx^wfvFeyyJO!s4sfmE)R)8sgE^g!N)+$r{(b4f!3GiS<*1w-sEqvt2?Rh{P)x2+2kL8U}<;5_id-dO;|QL?m++U'
     b'h6zok#0}3iRZsKKGKa04tpC3Kl(+-27G1unaf<dp-|lv8NbB{y#;_8%67!PxtK0P#jhWUfyXD*U#W?3<kG3uC3$-yEnc{6w%E|0s'
     b'$$o4c=wm6<(*DEqO|_d}Lt7Ly3=>{4jPNKJ&zp}UIv0#r@(jIIz(D6Ro#V>AVFfICS`{>4C3JD@6|NpXW_go$<_+>U#C2?Hm@%?='
     b'+>nF$4NI=n(|<Xh=`R-zi9c5-#L#mv({DQVZrp~NjSb`46^Y;Hd3t?vYTJPC8WoA(RIhRTw9yp|bE5nVLuy6E#a(V{h)FIUH!NrV'
     b'_@Uo_8#iaDpJ8gF3fw*#zAArwOr;WWaebN^&Q-Da3S#=$p!f8Pr`6Sexti(Ey&YoM{@`G(aovl=Z>ZMTu%WsohK@zze^31?Ah<@9'
     b'Uh%8=k1%@~Vj5e@x!UxF7!OeoE%RchWiHIJUx&5e&bnls=gQoCMr&H+<mbO;X1gyqd*btIpUBaV$3|3cA49ZcS)Wf?*5?SzHOp90'
     b'w9)r1_sIBB@<gt)^y?zazp3f{YqtEe<cZvA$roeEXZaVo+uNXM?bd&@<({P+MK^M4dikji<y-P7<ygy(NiW}WKkEKt+gkqA^zu_5'
     b'?<E;^%-mm;dXIkWD>}DNyyG5ZE#H!dj!&ijN|__0ExOT<V^Fk_BhuTafTesdOZmGk_o6J<Ca1@5iC3w=HU6oO_Z}tB$O-9jJgNOB'
     b'KW;Z`49Xs+)X_3FMvhI7A*WA#^ux#Xjhyan+t-x)8GESZTC~pRaodhd*DH0mTvI+<>uAXnl{3BkvFUn?t>lUJ@UhxTUOGOl^*s7`'
     b'k5>B9TKDPcV<XA?aa?mOx{Z(bU!@(a<xhUxm)7_nJ|07nd(-1jwcI~vxj)pteQ5m8Yi?>e-#(LhO6K6ab?GrQt!`)2{KNdF=#NBq'
     b'j~_l|3io+|=CSr!%Hw%PecA1OGc5T>caNX&y5*cS++vTl*so2Aqi1G1&XqA^ookl+^B%0I6`SfGADg>+w%4>j&9e18x!QB{dfqvF'
     b'ex3Al^>)j10kP+8OwVI^R-ks~vqL<2j!?1f#z0bfId!UY`@${;4SBfnzmsn7v|Kl&+er@fqUCQVvC(If4(ZxO{_$5Hq}EbwrCr?_'
     b'=hW9zn_rxI**zPQc2L#|>z*>*+peu>Y(qB|wAu;VKC&xQ8Ryn@&$8z6`imQ9lJmOLF{8`})n{8vp2+C*x#KX`GRrsEmrv&!onOjc'
     b'V%=*z?DsNyJ#!7W<fmFZSpe|Qg`P#}nU<bopZc@OSofYytY<vsoG{(KoXD~1XOEmJ=i#yG=V9fnIyHSgOtr5geeR&^9(@<&xK3Kn'
     b'x(@57mUC2Q3}*M*+1g(zkDocReLkF?-X<DjP}<JgkE8#FXG~7}Sf4SJy(y>9Q;UJukGwtcZ+(B|Q9XX1M|FeAbNKq0j^*NG-w!Zs'
     b'Jy0*s?!DsH8ga4R0}PX!mN)R;wK~qn$RtbqPPFew>oaD`<7dn#z6({(DH-i%d3IN{)@QT{kM-8Jk{q6qCEJ{$*Oj^{b(|;JpIfF4'
     b'DH8Wx?^g}$eySVKi=Xz(kv`qymG`mAdu4k5|0y_j<AnmDhMxVHo<6q@TQ*rg{EI1i<^4H*=C$+XVQUlGKAF$d4mQ;esgo=I*JEwt'
     b'wsmf1cb)cQOq9j07hqU?wyu71$8rYc`jP|n^z^!8{26hszWSbFOuZ6@`Tk|&R`0dgbxIh<3@NA2?wD8FZFu`BdZpd|DeuAP^QQ98'
     b'+Aq;=?l0s$hC6Exofo{h;B?+i^p0oXZy|nrGsBFQZ|fsZ<l(lt(`O}Rts`p!@4HTS_oGZ-8pcNE+B?xZp4z;1+nw>2xh9w&pQSR+'
     b'1DSJY^yBw$8Rsas<~V(Bm7G6&(!SvKqhvcHWtOAyyhPs#^PZjE84p^@;nkhDhR`v<_xy%XGSjXi6d^Xv!`D|7B&TIjO+^)bc_Djt'
     b'R()YN_1P=S5pTiwi5hPeeI7yQv@EL0qoU6z<ZxOR)#Ovr(>|wVQB4)WmGM)=X`Za(hjGSFNvC5>d;9r1&ErU3QfDu__R~3S7e{oY'
     b'p0q4#(>z)FkJuu|_EcFp=92cCEjYjK$b63GOBXb=1-01Tc%t4BdTgyt?3ajLNToembIPKcqAL2@oU)2?VsWGpC*KW@?MP8hSz7fk'
     b'amv!FKg?1y?W1f*roD^(l4&QfEt<wNwR5TX{Eh8*>Yw`A%=U2gyVwB|v(5Hp$(eR#Vmm@Lzma?ui0!MQ-^~1-#!}g?EPt-vmt7_K'
     b'sC|i)wO6J6lAXp<!OrH#Pa~^g7nhBKD*acGvu+jSj0Hz(Xwdj-^zZA!n9s*4ORL_OQ<hf!d14<Tc7BfS2+t4QH)^TqYjJE(7kt*z'
     b'=#$oS6R~T$Q0Mb5v|0Xa+Kz1E#FC#=mn`QdVjpy2%-rCVrB$!R=M5M7|DU4YPS)uy#Lmx-W!iq^x+5oveU?2UWj!E1w9Pp^$9Cit'
     b'$NzSY?Fg;sSz^~9b*A;t>i?M2_Vcr|k3F+FM`J!^*H6cs*2R(1#10@feL5+w;=co@EUNKQ(FbtK^5MkdNO4X+tz+JYQ`QZQ?O&2p'
     b'R(_5C>3N8rllBrjMdh60$vID|oh|p1vt?zr+o_+uDn4m!H0Cno)KpvLY)3Ww$<sv{JKJByf3nk9sLwKXPc8P8A?HSWdp{}bxJvug'
     b'b{b0=PF)-+!Ldb^KJ(<{)2in^JFA^%O1P>2gV>XZ{V{u+?9+X-U1w2a%q29GrPfZO#<O}u@?OJ}<;k?03pV>BVr%uO^?gT0a@wK('
     b'e-pH6>XUa#e=rZOhUTMsH9s^Ss;R=ts+<E~b*fj>(0o*{78}h+`$|ni^HKdIR!Y-2c4bV9*&N?m$5$=Q<15tZe67L;sI+ZgqVMl?'
     b'O>krq$8O2`I9)rkQi0gz?RHrkE!c}o7h<<3c3Y0ErteJbUc~OLqHoVBt2d`CN4j##>cxr6kzN{nc4k1!`0vi?m+mV1^4ToQkxrbl'
     b'sK%&q{B(Cg|KH{|Yn5q#$p#bK)-MlObFN;}uxAud@h`ECMDr=JTM&I^6@3q)89?l|MBnxq#{cBAUjfzj?@aVviM}&w|6VHk?nK{-'
     b'=#50*^_j(AOepX4yUu)q?Sqe?R{uJg_C+!lFOxbyAbp%w-#F7QDtwt~7Zy4YeMy!0eTiL+*yI^q@Kw=MO<||Ddi@7w+JBPkUP2ub'
     b'|5qw{M)aMDz68<xYWkj!&XPPD-(Li2e1Aa4`9(6fFOvu!SWa#Hc6L6t^4ay1+Bhvt+Qzm|Z6lg3B#$G><a_i7tO%)>?T1JX2-Q{e'
     b'K2H1NHYw|Xz<+=7B`ZesK1A<N@)TBS{~{!xj@UU!xds*gC7sTv+pIdt!~cHXhqO6eGZvBdk5!!~zQj*?Vpnk5FRr}HP<x(AC9#<W'
     b'=hq(!+McJ399zx*U!?52g7fP;1#SD3z?sWh_c_<}b%?$^(RU*HIx6}uL|=#K>kxhC7r6cvH0Zml=m!yfd!p}3^n+gD`n#v^#{!+s'
     b'*?x9*1(g!|5IfX`lQPxxbwU3&Czij9zMNRJ5k%&hKbf<&$((D+)P5d_YPvhs*H)Ro{zT(%cfAF%JFCRs*=b!`+PyR4&mVd(h|IZ`'
     b'<e4dmoL{r<pH$P?X}Pqltoz3Y#J0shnArX7-oH4;-=5fhMBkp+gH-(2A$EPDDep9vr#*i?Ic0sxDJyIHJJ;~+tnJ5~wqHw5o~+}K'
     b'XZtz5?#g!z?tVv+&jr1^-;rqj&OTo@f7a8L_&rtkFF!I)J|Ol0vVZkZ(bwmU#ZQU8ql*3mvVV3V`zL+RG2j{Q-|dOskLY`3`#p<m'
     b'{>u}6eWLHE@ja2d{sW1=0@2g=RG&UG{{R5+&t)BR{?m0y#NO#<xvuE9bIQ_6lE$AJ<gt@emYSd4#2!ZM9V&WyFOg$UQqd3N_}`&X'
     b'znfE+M2+z$WwS17^&iHGIT6$Jh2<!*>Cf4n;9Pfv{tWU~4YngZKL<4Gk8|p>l~b11`fqi?{|OiL;Q2!PCRu~+NV1#bUyIMJZu(Dl'
     b'q5kg1kMWQ5C(fTZf4=DFPn>_A@A(J&@AKV%-JQSgjz4$X@862M`xl;HwXNUou0QVX-v9vcPo)X5KVbAXgKac)vs_p7A8^Xj%3e-c'
     b'T4~5B%aM<X-G<noa;`I#-}>k2PpIg5emZE>x6x3S4$rXuTI&2Mrs)gIC&X@`!FHs<3#9+V1^x4`KX|^-zFDimc7&IYK9_88LBG}o'
     b'eFGQbZ=fN5SL(k(<NH^D^C!-qIDbB`^C!+fFHZc}fB*jd*WLN+?)Y=J{r;_J-M`#jKR<cS^A`XBz(12PVvpurk8rbGSM<DC+^v^Z'
     b'A~gD^_oA5dzaSpYwEdmC85}!-Y5Pm%QJiws^iiC;%;1!zR{wAfb#Ww|Q<nsddhmRq^JFMzTn$yxkJMlf&^UgFx}YD*sS7U_t@YQc'
     b'=e5}Yje78Wp?xz%gY5{t_p=6DO+Q3KxoY~69L*3H>hEs+TJ-?uPn<t-{(N5NPn>_A@A(J&@4s{Zb$9*M%Cl;Jt>e#K+?~HqbNzK?'
     b'|8aNy1ONc=&m@BU*|~6H7bbR?;9j||=xHnwF6aw$>ZSSlk<%8A#Bl1Vwf<2W^g1E??Hr|1Pc<<b%6i)M*HUL!`XBr~n1t-vYWnZo'
     b')SI57{=28>|GQ@xKX`%0KYOz6$QQ)^%I<${(f0n7=jRJo^n&wPzHp)be{$-jHU0=rSperxoIi2?d{NGyIR8A~^AGml7jyp&|BpPs'
     b'J=OkmVg5bu_49ep-~Tpi*r?3*TgBF7+R^0tXqEHFMxt58eiUrwHq5ktB4uUuA5Qd<g00+dGwpbl@e|EX6a53?zYXy}f~%jv4rbmP'
     b'$1afi$B_Cr<Lajq%{X>Ru$4PG)1GKIM;!fA{aL|Q?zl`lhBf8t|04f8<t@ATo09nbxcY@evyfdU_C>+=mn1K!=noUkQDUEPYBSBh'
     b'{r4-;|HjqNBli}tKLy+MLxSx$@eYx3bx5Tw8?nS*O6(t0=F+rm+H*NJQ~3!WEw&@wICe*k{}X$5{cHWduLg7C>a9^Tn4{^au`N1j'
     b')O6z5oi*w^YS5_FIaWBIIc6IPd&#=8&o<tLv)pk#LP*KHS6Z;Gk-ow$qQA}6cjuJVO0fOUpdHCNnpJP}IYPKV^cRT!U9SG3a4+-T'
     b'6|yc|AwI7Q{Qsr2D!J22aNhoE{}cTr65DuT8>!1SQkRBY|9i-P&7>EiNX*fKt&SU2^btfKPV{j^KUCnye~-k!lf?fgiGPQ{AAgt0'
     b'_&ZI;-)S;_E^+nONu6n&X9Zim&XKmrI(}(8+w2y^ZYOMWL4T3xudBpAn#3PL;vcFpelziZkNDp~{HLhs4-@@iqCY|OCsg$Jh~7-}'
     b'hc)Vta{T|QNq>x->nyG8bj<H3d9sdQx_-Rtbk0p;w^aPoITKF&hZFyCD*ox5q3hpm;{Q*s{+vL^lFdG=vgXj${G1D#vl=yYZRG7u'
     b'?F4Q5E*x8{-WC6}J+Ct7_BqwLP4^kve%A$O?XR`|YUdulPv?E^TAlg&7M#8r!PzI(&NEcc>&vID=f&AV<Cq&EtRr)H9a+!TkoD|{'
     b'%6gbg^vObY{a+Un1$X-2{rdm6^;O-}mnQe7vZTyUUy!|FgrMztf;awSRL75P-)b({_RZGBJ}2<s*|g%UQ?od+uq^-Qv2%^q_2as*'
     b'i;Vx#<UAEk;%}pJ9<|MyMdWNcmb`xn6)vdge<OO^^|9<e(ce?i?<M*J#Q#B}->0HKP4o|l{sGaSR?$Bo`XfYtl;|I*=noM6MWVkz'
     b'^aoY+Hk+^a;p&$%TmQ$BcS9q{`b*d4tomz$v-dRi<1d*XKj|m?y};I%OW6?>{cnQvy}<c9qpb1MvUYJ|Nz^odmvY`&sjWZm>fK$x'
     b'_|P+Whzli9O(PfdR8!dnJ=Mes+VVBx)H&`Me&<z*l)c;qKdXtRp5UH;9%|*%m@9E&S*<ay<t}L4B~Zwo4L$S#yeRzF$3NB&?0?W>'
     b'{{z_np2zsb{_)SQKh}TfvHt-)|NS@jAMAfG=K7n!{u}#80()|uUt~Q1&yxi9?B{R7zj*&o$fo^oTR)yv{h|MF=mGdAuV4T4_4B{J'
     b'f4Iv6vNxx=pr1?hGX?kj^H3`{g;N&Q%+(lI3d_F6J#Gp%pSi`|nRZTbOQx+8x2fnE(KDjoP4p=)=o!)T<EQuR%X&o0;{W`Zj^w*3'
     b'JR<t-MBhQs5`PgAOJB)mmzC7o-&XcY;&TIOa~<gmN6JdJy4lBXvnxxFG`2r&vqw(bD69Svr~gu1(5DbRt^alv{Z@{DTf3<H-_5Ci'
     b'2SH2w+qd6VPW$cVuPhSJ9xmAI9pw5AV)N%E9g6~;Bg7U}#wESS(?1Ojt!F8&{(y?!)*huuJ8AdNh<;nP^+iPL(^i+8Vg<q0F2AVg'
     b'sm~k4=OfatiO;N`?e#l|{uiP@s8PR-=o2;izo8-iM=E+-n+s%|+!R}r_OHNQzfW@8&p%W1t9T^adJm$RDeZAVzlZ2|vh3@3k}>Wt'
     b'@W=lz#J06l5z>Bwcu-~jBoh146USxN{_`h(c9QnrL;CNC%2~)jMprdrm*ZS_<SkCVw>0XtXv#fjy+OirDgfZ$$8@s0_>pz4Jh9)F'
     b'+$+}=J&k3$n0-Bs-_HgAZ*$thk*d;@?FuS-`fRh8*!wxxwff)frhYFcMm0UHr`Gr@Xz;%u)AWU9D>+*pBG>nEY)5|Q*n2egKP~$Z'
     b'rz|!7Ax>R*ajDgRA1D6bHO9Y>6Z0MnGwi?ru>Du-{`su-?|<U@>B{=y?*7Yr&gDH9J0gisew*pYXXM^MVt=Kg=}qqSB6iQGJT_?A'
     b'v~B}c{0!u1^1Co^YO82o;>6JX1(+ZEIC1}^u?;#&+0PfGQA6`}aG|Z*5lt=?J?~yiDf?~MQsZ3MLNx1D+S)|!l_dI(Dt@+bG$s{4'
     b'tw_H7lJl4yq4_>0b`=#3%~w*RrYEP~B_(a+jn-SO-CmZQ_sJHOcBA=PX>7L%9E}<!IsK#7ZoILmHWvaob(K{##W|YtD(&_YXU^=?'
     b'sG(~^OT6b*WiV-<L6Y-vsFeT}4R4GT7hl}A$@PMb9Ul_U*cYJP21(i9_j8bY9+LC*HOqNaa&G6>sPWXeFVK9QH14M~Uw={CeoE^q'
     b'OWO8&ny;TmjZSiY&P)-t?Ipc6we>u5=LcdhRcW<(oP27U1?1iw$#y=TCxuAbG`4g23C(`A#de+CyDGgzV(ZUs>vQDZaiX~@@#jLS'
     b'WIGd_lirkU*ZHxXlRhRIn|^`RLgH&am29!KBlY2*wa=5Xj}xDBq*f{#n|(s+N%XxmY0h!<S?go7&k*~#^jWqw=T+O97pJz^sGX{!'
     b'*+|CnRWkn1XpHTu<b3RAou?s^vpJ{L&v8!O)aKkg&is2C8eYERDw?Hk#&$xZhCg=rnlmo+=^5$CJ{_U!(>Y?FkzP_+t8BJe<G8ku'
     b'&9>*AS3QY^Jm+)Tn^N}Q@4WOMeJ+{s49~42Mfd#llC-@W94S8e9gf;NReF|Fd;X!C08!iXHhr$9dach{0UCcwvOMQKsw?kDKhxOO'
     b'gEc;%^2!T%hGUPmL3z<Vy;|Io#{T)cD9?E}E{P0)r@o(}J^-*R@4WkKTyOhxzPm6z<@K8Sd0Eo-eMt+^`MaxkH2&OnfaJU^1E(xC'
     b'J$*N+<CLqW=f(UE)&efH&3SDZ@B+7=PRd?g9Ldem=OAOwN7UASv@EL0>w<q?y&TEQ@tH%TfAI9?5ACzOoUx>J{N|PZp8k_K{x4~K'
     b'=JDWsPee73#O${puUw|`-N_?P%$M+7l<o2NNYwWI-HST^N^0!?f%G>7CFk~F6@8%OysW_*=MU8ca>l%%@i(LgbLyhQ`v1%jIDMwm'
     b'*nd<L$XP$1W&h>l_)O#2YWjQ}jn?1r7d6DfRDOPdr_ZNR?<qaGUarJ1y5L{rTvzk&slj%o{Y0!E-~~l=bNzae;?L*8{1Y{-U!wHS'
     b'>pxF7_YbY>AFrKCaBQvnUx}x<|CRWU?0^3!W`F;a+}!`DPY>*W;9s);X<fgb_x{6s&!cty=e@t8^V$>hmxD}NDU{fQ#A%}KTcssp'
     b'_VsOuewqvVF+|@+<^2mSo8}us>?JO||69T->*@OE*Pm(nma!k_jnhEU_Re5{m{ZEWKDQ=4&(8|Ure7tg>23A^Vy_^YRg%sHz0F>w'
     b'@$DPme{OCGeTk+Iu}6!x@1MfNnkxEO(Yd}R(FbVsZ!2rGW{q>7+BG&ijQDqC6uC2;V@Ilt^HJh{$)>4EY}@y|k>Vmv{@*9HtRvYp'
     b'ks|+lZmR!~<f<!C|1~w~>0beeA(}{1NA3RiYpQ>kIFpQxWuh&X??qcI`y{^Jd7n=wWyKI5+V!+8`2Ek<+hUF(b#a96)20a{b#Wv{'
     b'<i#>mbQX&v?-R{rVow#F{~k|Pz3n_TS+xBfhpEK=L8{?`{~AQ^=YrnPO?^H$<EQ@l&#4nc+h1s&D2|hC*T<2z^b)oF1ocGGdAY9X'
     b'y@-CClzlyo-(9`Vh4`J1<*f6kV5Xm?qHm@>j@V;K9!JKB&VLJ&&da5${+;I=M|_SYvACu$=z`wYP5;{3&z=>egm_{Hb6YT2vT1@P'
     b'dY#%f|G`o`x2ztLb30fHCO(Qu&U`pBTeRg{M(V$qcwa24>1{rjiME&*+m%)9nYHU|a%UMQX7%`2i0<gSaw6VH>}W|%KSr|YZ8<lJ'
     b'wx2(YmWoQ*_g|Fg`M;aFhO4*5wN5PRg8pTqk9HycXcGSzu6~{9{3lD>iJ#lf|0=(`wUj)YuOphDM4RRZa$T$cABcXbOL|*eYI?es'
     b'@yp_mKfdO3$ypmYvXb1{#j!W5_+Kd|h&GJ}v3rU({S6oV-yr&)F6a~7^iSjW(4?n-aVbUeAo>J1fBveAr0pKh=CfV2<x3*=P7-mF'
     b's5Q3i`?vRF(`*;jG&E-Cb#Ww-<f}~VD^emEvt7AfuSm|vNuszzw3VAEX5YUT@xQ|beOIFQQqd=p@wkK7UYhEk$XO3IbLNjDC&<0y'
     b'#6C*wgPQfW-*i4I+DcH@+cd|;&xqb;9~6&@eEnzAljG<APT>hsw!MF?^|xt~NnN}&{*)B}000000000000000000000000000000'
     b'0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000'
     b'0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000'
     b'0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000'
     b'0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000'
     b'0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000'
     b'00000000000000000000000000000000000000000000000000000000000000000000000000000000000000Dyb^KfPqdg8'
),
    (638971,
     b'flattened\x00\xe5\x02\x00\x00\xe6\x01\x00\x00',
     1062821,
     1060421,
     [1, 15, 16, 20, 87, 89, 90, 96, 106, 124, 133, 173, 480, 495, 497, 511, 512, 527, 528, 538, 539, 540, 541, 542],
     [46, 48, 49, 51, 53, 54, 55, 56, 57, 58, 59, 60, 62, 63, 64, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 92, 96, 105, 107, 108, 110, 112, 114, 115, 116, 117, 120, 121, 122, 123, 124, 126, 127, 129, 130, 132, 133, 134, 135, 139, 140, 141, 144, 145, 146, 147, 148, 150, 151, 152, 153, 154, 155, 156, 157, 158, 159, 161, 162, 163, 164, 165, 169, 170, 171, 172, 173, 176, 177, 178, 183, 184, 185, 186, 187, 188, 189, 190, 191, 192, 193, 194, 195, 196, 197, 269, 310, 311, 313, 316, 317, 318, 319, 320, 321, 322, 323, 324, 326, 327, 328, 329, 330, 332, 333, 334, 335, 336, 337, 346, 349, 351, 352, 353, 354, 355, 356, 357, 360, 361, 362, 363, 364, 365, 366, 367, 369, 384, 394, 395, 396, 397, 398, 399, 404, 410, 411, 412, 413, 415, 416, 422, 423, 424, 425, 426, 427, 428, 429],
     {0: 22029, 2: 5650, 4: 5649, 10: 134, 14: 43878, 15: 43887, 22: 22034, 31: 43883, 35: 22042, 39: 134, 84: 43875, 85: 137, 87: 43878, 91: 43874, 92: 138, 96: 22033, 139: 137, 173: 22034, 181: 22048, 208: 22037, 218: 139, 491: 22034, 495: 22034, 510: 22036, 511: 22029, 529: 22027, 533: 22025, 537: 132, 538: 22034, 541: 22029, 542: 22034, 543: 43873, 548: 87562, 549: 43874, 554: 87565, 560: 22028, 573: 22031, 579: 43873, 591: 22028, 615: 136},
     '0207767c00a4b4bde358e44b139aa0d01b006f6d2fddd935689982cbc20d47ea',
     'f6801ea23f8779738afffbdca664224d68010c7319cdd7870cda656ec368877c',
     b'c-rmV3z$`9p*Qfg_9p1)Q7ljk?}mz)LINJkU@#Oj6!C(FDPB?`hKrXZAek8qXT0R?h=_PZ)AJ=^qU9|G8PYOKK{GGq6+2}ndE`^`'
     b'=x4$=Ya_GY8D}lm?14Pi@Ao|OtatDI{@>fW?6qfxA&LM100000007{BkAZi8vA$n)>)HM8+q3j|v-7)^wwqqL$=b)`Hmkoc8Zt8}'
     b'*L8{NHj7uiy)K(Pj?X*3<`+xvKl`&IJ{ui4;=yR|d7p2py|g%C!YlE<|2Z_;`uVM*LvDHCW8Yl(dc61Gy}NXpS&T-k_;tM5qgzJD'
     b'9X~2MY2%aPZ~o%-Lek!;T~^gEeW$TD+1~QEL*8B$t?GQi!f)0de(R(0Gu!v9{mpHU&N%d^hn4ys|4eoLeZ!`&=`ridDA|5t;av?&'
     b'k6N*2RM+3d$+pYgr6EUGzHv&;_VXJXmUTb4X2i{h#Do7<6(#M?z3kJq$>RqP8&><s{6l6OcK@NJ`kjY%j*DAg9Tnc0QQCg|#B)o}'
     b'pFXjs@TETtDGr!?d&72*ZCmWQ;`(z2{&w-qx`)<G-{O|dXP(vTZ!?p1Jg9Ei%w7JpbMfMbPMtpahBJ#N|Kg<LUVpm1P}gPq(!74M'
     b'bj!0&7;(bPM^-=l_CaGFD!j4n__LCBmiAqG)+u-XvGCnq-#u$xI|I*XEOw19j>h-<OL3=FJ>!3y*T1kTdgSeR>WpaF-G8YaGH^)!'
     b'&kIl2_WQ!EQL?S>Rb9XA?t^N!>T^}pG{2hU^)Joew|>`!y`$6T{NF;ns1P0d&1VZej_eUN_1UoJkUgWmKlxFd%&*%qm&Uy|?-ljx'
     b'IluI{shv`LM>QN#dc4!tH?-J}7%`%>P1-4K_Z(PEwtHPNpcp>?_#;Qu?*GKkqGw+`ruN`P2i5m_Y1g>(oG#JPn?4oSG}J~{+_qQE'
     b'RlTmNOX^NPXnHi}wig>ljv5&qHS@^g^wXzDO-oixo=?_j<d~7sr#?QX@R{3pj3z!kDH^zVakR(6KGA^dZi_m<)Fs+!$ZpZC123z6'
     b'>Fqz&jl1j{^~v#ByZEg5l&`;78uzAG$I&LcTpaIw$F9)<PYf+RKl1g*3d6s=ytGYT@3&jOXzc1gMV-%YD9vxL5qHGN<Kb1yOOKBl'
     b'_IT-Wug|VsrzxG^Dm@-C@R8Ev9{+x2>G7zIM-`4e;Mv01-Nx1r{lu>dz3$(oFl5xh@z~$~IqH9Lzrx1XeY`lN%aBfozdWK?xbnhc'
     b'*TI_<`+R<f!fB7aR@|b?7KLrc&y7F#`YrJZoBmfkYLlbl&-J`D9&*64xaYl}so(9c-tnltN7e89#^8qN6LnEi@6;_$t^eARryBnJ'
     b'vn^_q*H<31d2QVmb#+Pob=y78+dUpvS6w(``Kn@a9*=(M*_p*tH%ZRD__TW`$J_O~vasWc-!FWr=H5;p`*K5}dfS!7>T6#rj6Z&S'
     b'p?YX_Vau8;3Y+bJN%YA_E{(R??CNOJ4=2`le&%EK#|${8KEAwjbox7I#AhDyt>~odPmV|a?ucmf`)0+pXT2RK<2m9BkHx19J0;$2'
     b'{(`mJJ9?L%kAHYkX<O`nVSLmNj*MzgoLbr@<2m}5zl%4$wrf1~bMM5-^<bCAo$I$LPOsVRh6VAk#@;nwyY}dYdyc=S^!VlDUoJgP'
     b'+SzFAMsd<kvhB3<*75dt>=5r?w_n`*x!vMEfB9jupW@B`Fst<Z@XrsA4t?^`PRD-i*yxxaKHF)p<pZL_5B^PI<Iip!eeqk13&)@L'
     b'^=ONuW_KDrVRSTo`n#PrUT}U~TU%QgQhQ%%JE$-yDoiRAs>f~~^*^qEVaj*kj*{m`&OSQoQPrdHrM-to-5W3ObnwK7qthGDC?0&t'
     b'z0t-8Y+S5)X-)LmH8&M|*ZrX3(`)7w`%LQ-?KpVHV(rYDsQ=Od#i<{k8Vz2xZ*ikj&yP30ZKL?eSAG}wo4seUuBCDJeWTCX@%JBI'
     b'dVTL7EGlhxyLdtA`4Qbm)Sp&!TK&PDmo+5iRkwF-NFIOllW#P9bM6`S)k9Y{)b_8f?>gn;naS%Lb>FB|ujizmakBrb#x<6XgGXMe'
     b'tx4vyeC7!?N!?@}il6*Wr*OO9jGq?<cN!dx?(|&Y_$^mN`>eh@+P>ShrR(|d>BH+gf4y^QdqV9C(bv2GSKNR8fWqh>d@ug`pMGCB'
     b'`0!=%w$Z%8^zQG*-yZx<q4%^SqvX8U>Y-0X`%T%e*lXxlqiv^bTRe5uX;F{8=N3nN_wcCC-ZvK?U3OD6cFs2nk6nCYwB49%3R5Re'
     b'jjE4YSy-{A_N~(U)S9kw(*GNKzcKxVDKFF|*W0B3vzK2zJ$e56`Gx7p`Fc<1ZECiD;HsG`{?B&tLC-u`7<a(S@r0dUDIE3m6LC%F'
     b')rBehOo@_pSoYh8Y6f;6*f6^0x%l+)uN8Kmw0ku1i2p7wnLemCu3uf3tX;DG!bSTOx1P0CAzAM|_E=c>_9x#d9(d94_?Y@<qp7q0'
     b'Ut!APw~I|{(CJ@(c5d;&Szj)GZ2URJk@Frcj$2V3joV{f;nFP|YxkVKXZ-BS(`!rD&`;FW4&Hoe(;CdH?fc2T_5CLFi+33JnW+Dh'
     b'cgFj?x_7kgH@1x?51AY-IcMM6<huXVq@8P%_w=UoH9Gj7hoUq4oEc3RHX-Wy-@8Q9Mof#wJa$T)tV43WNUnRsZvIN?z4y8A>`;3`'
     b'-MqS{^D=tj#(8nyCmwF7>(Y1iyM_I0lh>2&3sZi*I(hyRQ+8PWwNJfMo3u0SU!ST?9*=x^L44r+`)7>Xe|FsK$z5i=c-$$a?IVAC'
     b'xF*^Dy!z>yuRii*mwm4LLLsS_?1QAgWPc?4>-zcse%9Lkabaz;Ka%zP%LCQ#cK>|$c+HgBcjLXfMn~K~viQ|mPc|g)k4fEi+ot#5'
     b'hCbWhJTtleC10a2dbYG}x*pVTK5_GC?6rUHbkd4H#$UQ?NPN^`PsV4xSzGM3`DM}a!Nb3^DmwM;Yv0~(O<k9|+G{%>U)$%HJ`KAK'
     b'9XTWEr|JDT{?@r~&fId)rNyRtcilYV=7DRX+JQ~?5`%uRbm*Wrul?)5hM#pFbYFDeKCeIW+Q2{8js4=9DQgBkw&FKmynN2Afh$K;'
     b'4{U0;D#@<<N**U)zgqaqLBF}}ut76ksvGp<X+Iv6wAplw4O$V`4NhK9wn_aJ@rw5zuP8lE>NUN$m-6ejkIa9#lux!z_cx{b$+lGg'
     b'?t`k5uhmm)nzvW=+NxAewn-aFx#>QrdAsiUWE(}-mfB0UNqbGpUD_t|UpKeqhYYW3dY^yaTw8zDy|t!s-5P}BOrC%2-ovZvwuq{d'
     b'?ZS(08g%2ey_>huZ`KT2+xIO$jiR6IyLLQ3**AH-w(Y@9+Y$S&?SI6+$>VkF+<HtSk9)jo{v$Um8Mo@srR~>7Jzd%^EiNr>AD{JD'
     b'Y5VZp<)v+@jrYc#d~LtFad6X}Z{ynW)HTm1c|Pp3b-&?!lU%r;lgCli_q}=b-FIC->vHSbXsWk#ZJoNMZLV)d|7p*!do8Q2tork3'
     b'-7x6JB?|^6+vGe*o?Ewl@s^VZJ-_|)1C!T3XnaYX(*ADRCj0!t{Wqyfwm;Z=*Q$$e+O)JyUT=MT=Us<nyV;sPrQ>DYwsqaM_G^3B'
     b'c|+9Oe)Tm=+p4$j`K+<7d#&|#W!=~F#~jzZ|C0UH)_zQ0Z}0JwXI`ye57)oa^-8W!Yuk!ioImT1n@aolodWVW<;nq7Pc8oSUMnZ|'
     b'Zw#NmXHx&t^U3RBIjoaplILg59nd0s`C;7}Pk*Re<M1zcZw%{%&nJ(Q=aaUF5A9xhe$3(Bs>1qVogeQxpz)#;pI!3XxND2PlI(uV'
     b'x>Y6F*(16&e(5*est(z&d*j5d_bSzopWLLym}ku?x4H1ytCnm#dhU|{8Zo9SZNB09gk!t#_j8tPbK=}3e_1xBF{~4gIc@IYe8YCa'
     b'Ifmm;8)w+>rQLUE-1VWY2A#3pkgCgP4`}Q;^uaq9pV2>c-?dk=rlm2D?3SyYg==c74*X<~y|3Txuzfc4F&wUWyN}^h-`huXS{}p6'
     b'emZS=x5lxDc1u0x!*WtTIS!NhmmkrsR8H0`ZOm!)lXB8;Qcmh5Yo62zkMp#1Ej+GT)JbW-BjaiBG1KO8dusp2Jo~i8d33~k^Bvl9'
     b'zR6co-u{5@smDOtT7`Y3Ub}*R!(%2qPMX`9(DFD8pC9tvl}lD%Jf`vOXXh?S>nrWLnx@4y^S$fa;?wf=mAd{xI~^HY+B$^gaBSf*'
     b'lQxFrTA5rk`~G3hptL%D&gs|K`NkhF*<qLM8h`)Y{-yG;zirc^->`nqhxThcZc?|Z!DB8O^obE;8k6g7a@}=@0PEMQ^|KfMqRaF_'
     b'#ZFVItj0gKF<X3X$;sQ^u;i*+tE+bZ;;6=?{950~m*n{zk#^r6Uh~8E_pnabW_Z65zIQjj@4R;}k-U$$zIO`myTWqvm6VhFjpQpS'
     b'C-(?x_h3n#<oTq}@LnaXpS+fgA$cyX{)XOP;hLn?X&zhCd|R(oIG48W)52^xukc<a`AW)vdj85mdB)jh`>ob3t=|^yq}=m|_r@QU'
     b'^DaD={;vJL_t_!oH|<_MJdcw5y;6DP+H!k7W45@?tfzA%^|MdP_|uO6^);Tfev|!MTIZ%?GrWJ^VgK^ADBKrqUAvOH>u=8&gK`{{'
     b'yQDndTKHP$pj=4lqqRaxTg8+*@6T`Cp?sXW7Ug!kSCo(BoAVog2>th1kK^z0cNzbn7Udqf&Y$k>JQrI_tJgi}`M*zar5F%A|8GHg'
     b'KxV#dV9-`oi|5k~h;|A3+$L9_y9f2Ef_(pI=jL+nj9K@Hx;B@$X!`wta=E&>yiqhRHUGtwa_<&n%o>0D+G=gf9DRN|cmLb8yZ?@k'
     b'Kg|D2Q11G7%Ww0c_TM|&EoiG>uzq_4<zA`z!-LF5L0i3}uLbQ^XY}7YsMjaxvr|y+lQI9U!C1xxV>vqLW9N+i+jlIrc3My#8>~~9'
     b'nUa~`G#Gyrj6ZL_SBLT)o&P_3etlkl<o_}Af3Hk$eabtZKGMgw<3au(E5Atx^WkTbu0eVCAiqb>@t+cuPYd!BGV;|y=3j&Iwi%f-'
     b'f_meE@(C4uj_#7{b9Db4_q0_x_w%Q7jB9<5fA`??+TqcW!RMHxf_9J2HU8a#@=npo&E;L9F>OA-RrJ-=c6Ul?clT&?bGc8(xWdn#'
     b'dju;JmV0OP-y@pTT;4g_H7NJa_4#&eN_k4o&xh@IQqFo`t)T5Nb8-dwFf(R7&iU95j-?V~I@H#b;Fz5q9LsZq@_8A@^^{;=j17*('
     b'3!+1V{H_`K@@tnw)0)elilztosj2zrg4e=vP6@`+kkNlbaLzmzl+TMM25n8s7=IM3-?72^jSt$2a^}bX1LaT3l|L`Ftte<KU0S{K'
     b'a$eUy>iH?bF&iG|&!x2W{`|z0b0Kej*Wmm=G&ukB=8q2gpISlx;kg`M7p7Hk{h1V8f1;en@6K)Ri`l_-ac*Y+hX&(6y4~}i8)VK4'
     b'+6u3Kvor44rnI;(I6ByW;rV}TuKkyuAD=Tnx`O=ZHt%aLXmS0?n{R*r8}7d9&?sv2JNkKrna@>_|6I;b3~8!T=8{$Kb1CCLH2V7s'
     b'kNM*&$RC&Ur_E`?Ouq{9{c_%y_DkvWxDMXecGPJppK9~!U%_XQw9hYNE69&cnM+o^lTyZi+J~_IzY5AXRFDrdKd&GkW*(>@|3J!I'
     b'vg-XjW&FST5Z3>DLHYU$@?qwu739Or!xiKoPMJ$qy`QFx|9c<8`u{AY{9)wJuONSZ&i>EOG3K9buvLC7ez3XxW;{12hjr5PkH*h8'
     b'mzT#s4a)iQM+V2)VZrlZd5`FtjPF0ReI>a!rQF)Gl>AdEeZ0T_mvglBaz_5uApeIT|5lJ+l#%~ikbgbMzY^qMP0c?Q)O#*k7_@a$'
     b'(ALU~{98f(M?wDDAfJByye_D>EEwkl!JO~S$ai%A$$z-{w0g^O-hFg5|3GwC(AH0aw(bhrT9lFhNsvD;$X^`fFU-jQF*wfe3eJl~'
     b'LH@Oj{L?}Ie+>G6Ey&-IkuRTre-6&y7lX{Q=*JoP*Mt672mQYr<o}wHUmeW<_F(=$4)X72<gW|*e?92`uR;EIx$Zvm983TE@^7VF'
     b'i?7dl{JxU%Ua+#w>+<{Ff8xu6^2@<}L3oc)9?KK)H5IJIWx-go@(n@$=^!5-%XJy=Mb8KI>VtN#3Xah^xyJwBDdoJ!!t#{zM<xG6'
     b'u+JZjFU+<6>vR3&+n)zEv^!GDc`f`1&iU?~bH2Ns>zDOf*w%sy#+H>?kW$XOZx`ek=j@#Myg#X5pM9ofvhuT2@_B!|AZ?ym`MD{5'
     b'F3EY!Ey*$FB{}<_o6_f!oc%9p=Xvta>h7G^%8st#!V22jQ2T9R1?PPw`Gp<4K6Z317F00iyqSd^ob$pQYo7PLFVFi+-nF@-g8n;t'
     b'j{>w$__qZnSCF6f5ufw8ob}R7uArZ373`16Irl+YW?atu-L(D}RB(^IAm^CJRd8QFIi;=H6^way1@G^(JNRB5<|pRdPZM*@b6f@Q'
     b')#EDYe_T7ylYdqdbDsATJJ`>(3fh{uf##ew&v`lepPMs3w}Y9Eu0<u^515xy&fE693g$eoga5)Jt<TvN%z17F-?zy-W?=o88@FA~'
     b'{XLWTqc`VyIp;htZr}Q4y%x4LJ8u8jvNE$%>gC<HlcNtF=d=p$(QBf7V-EYAob&!-c8+mQtKhR#P0mc(JhSpODShVM&vWAs9&^@y'
     b'P8;X!xc$d--ZB5P3y<vu9lX}$y$<JXYu*OhZ&~x4n4|wnKATR?nVGmA*P@co^Ajuho>V1sPRobq>bRWO*NGK;uW53Q?;+&v-}fNk'
     b'@9XB^{JW`wYvUCk!Fz&mo;Sz&>Qz!FZEY{l*=Jb3F(Y$%O1-@EyfH_gGjis`dJA)o`KBD>&+0R+tr<Dj`No|0ZZlH)S&(zi3sU;L'
     b'J*C{*?J4=N&pR{n3sc5?d(M1Xz1w{*$aS1vk@I-2#1(P-+q!WB?YFFXF3K^^J9Fmq9)n@#o_PJO#XULCo3P%ZoMXN-Wz3aaD;A}c'
     b'8*{E%+L-Uj+5hb+ecn^SK5KNXfer56;5=JX!8!N(NANs-CvJQGS@qInty$Q1*w)!O`&^SVb9PF-H96;bb&hdfoiiVnugW>*cT)1#'
     b'R50gja*jEz-sL&xc}+^@s+^yN!nXb=D6h=O|4)u}{%c15s+2LW%$fh6lzJ<@SEmZsDeGGK*AA}X>v8+r`s)VTZ?ES(2h#e#JZHX='
     b'^DgaJtz<1$=DcpC)w`mCF<+5$&R3-L`ASN;wO4Yi^Q$?pHCLqc`D)JoU(GpY+R{B(v3uiT&5!Pnho-LOTk!{%AIR7fd&I{yzq(^k'
     b'uUAmsA>Jjmg$ILIei@W^j4x<@R29snwH@Q0&9C*3cWN%*7KdX@AODW=^yXIw#oq|}%$qOIzgIBN9dhT(<?5jSZv^AoBXj+G2J8Q3'
     b'F#dA67_7_t`~OBT|MK%;KI|iF{OS2ObN1h}g7x1i$RE@0e9JK(6O4JMHrMt2{T~(_f92<I3(mQ``@esXxh?)mkRO`S|IncS!%~j_'
     b'uVmzh1^Ekt{9(EJ@96p4az71?+nU#)%<-q~%VD|JKi#oGYGws3gqh<i$cLG)R*(-f$Hw{U9hWlaV?TuV;!#1Lbrtj<W`<Od4>S8!'
     b'kPkDX;(Yanq|ABL23!A;QGIjU)xqcM2^rsq_|M>#15-wy^_Q^^Z)aPrO$x?5Avz}*|3#^(1LN{*2gl{P9TJpB$7kovUzC!s&&Zd{'
     b'2M6Vr`C%30hXwiX<jmJsF#mJnw)5pWqcir|fkE4q<PQn@AKl`Z`A(brrM1z)@f?mN?Qe^|KR+xbAC|NF|4xt})@CL<U*DneZzyT!'
     b'Z+MKJ8U1VA{`{BYaz5i)5ch4aH!Zklu8B`8UnAnlaeBU7o)(mA;;BKtCL_Nn=)Z5!|Ktw#Uz4-{a@*5`Igbqz6SA(QLEF=VIgbt2'
     b'azZe#to+eIdH*0YAzqYg{6`1n{d12$ZT<4)!{2rc>xJzeosmB=$5>8`D#=fY^W-}^{<O@ug7Vai{M7h}=2y>(%fCZ2F8nRj%zU|g'
     b'R`{Evacx}A9}u@ce^ZdJ&B)&rjQ@yW{0HRBr}dw2{%Q552K|TQdjDPStmfAm;vdFs?aQp=zb?o$1a0Ndm&+~lv*LXDwDJEi$j^%N'
     b'jlb<<c|uSp>-sSvPMcTOJK%q$ygDoAJ$sm+6}La1x6h8Y-QKxGso&)eze`-7^SArzgJWPuT<+)cpnOG~)qhy8+*aQHTaG`>|3{oJ'
     b'ANHR%|Mc;<>?fRmzMnFj+v1abdHm-D<x4a2m&WBg^>c&FyqrI|KDWicaw(r_X9w+O^&kFq->ZZ2W#JkJ<tw7B{~N5_|HZ+%a9&Wp'
     b'pvCit#Od?;;I+6k<NDPyAFfN7k8=IXuJ9+t7Y5~vGx8V4XO`C@u8zy?mdA2+JSk4kw|$*#Xpyh3AU`R{PpBY&W(UV#9pukU&EFF4'
     b'^WgdK2hU%ZvHsr=?z69pza5v`E%$kLi@UMb`L_GHC1|&@{I`Sr^a}Ff_`h92{#!x*%v|~J1?9U^e%rCNyW;XY{i3-1v&`?u<^QSV'
     b'dl}!?N$cnPL0jL8>na$3eK4-&737z<Ij{Wra9z^ppZ1&fi&M(2Esn>;<?_jKx!v;jLKejL#_9RC%PsRKSCBtB$d9QYe{Yb#sDk{M'
     b'T=Tyr<u{hEPuZ`nT_2ARj?)>z^{0IOyE9|`()&L-Xt%n8d^oO3`mb(tUitGgg8cZ5^Z%q^&Bn)VomcZSum9!D{GhG7;<m^5zPtLA'
     b'xrF^^{Y93R`ICb2m&@7twE2$@@+ZaV`SI}wkAHl|`EyBdow^`czh{D<KQ7Mo^T)+4uH}~mZB>$gCdglq>-=BT;`$r@{PdCv@{5D~'
     b'GZp09o@3O;|Bey0`R@Y4JO1NyeV707xLhy%os)-y@{@6T{>dQ!czo^$w)Ot}?Lj_@+RmRFZ>aqGT+81F<rjnUV?p_upu8f=T9<Gi'
     b'T^G!&+<*Rcy)J6+et9tdeslR(LA_^!=bwqMOU*x%n!hf}^Lq`I_4&d1{C(!jFO6>ve&_3jV9m>SW>3UF$~ga`;Qwg}+kGKu_trSQ'
     b'|8n{M7RStwg8tM0J!Z>3%jMUiaQrV+kiRw8{L}Mo*J<t7!D~Mc%5&oK|C#qx#%IZ}&!^(B-SQpWvY@Tj=A`Cth|A+jzZ(q4zpTYt'
     b'l*jy3(AN9&HwC{7RPN`&Ad@x!U#I*o(Ss@TYVF0~wN*j+&A9xxs{a@-s35-}$luZK{Jp{7^?b2{{_jnxlRtk)P$z5rcLe!6+C6>%'
     b'0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000'
     b'0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000'
     b'0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000'
     b'0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000'
     b'0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000'
     b'0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000'
     b'0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000'
     b'0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000'
     b'0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000'
     b'0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000'
     b'0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000'
     b'0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000'
     b'00000000000001h55fNjEe>v&'
),
    (756,
     b'flattened\x00\xcd\x02\x00\x00',
     637142,
     643622,
     [32, 34, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 70, 71, 72, 73, 80, 81, 82, 83, 90, 91, 92, 93, 100, 101, 102, 103, 107, 108, 109, 110, 250, 253, 266, 272, 295, 296, 298, 299, 355, 356, 357, 358, 359, 360, 361, 362, 363, 364, 365, 366, 367, 368, 369, 370, 380, 381, 382, 383, 384, 385, 386, 387, 388, 389, 390, 391, 401, 402, 403, 404, 405, 406, 407, 408, 409, 410, 411, 412, 413, 414, 415, 416, 417, 418, 419, 420, 421, 422, 423, 424, 434, 435, 436, 437, 438, 439, 440, 441, 442, 443, 444, 445, 455, 456, 457, 458, 459, 460, 461, 462, 463, 464, 465, 466, 467, 468, 469, 470, 471, 472, 473, 474, 475, 476, 477, 478, 479, 489, 490, 491, 492, 493, 494, 495, 496, 497, 498, 499, 500, 510, 511, 512, 513, 514, 515, 516, 517, 518, 519, 520, 530, 531, 532, 533, 534, 535, 536, 537, 538, 539, 540, 541, 551, 552, 553, 554, 555, 556, 557, 560, 562, 564, 566, 568, 570, 572, 574, 596, 598, 600, 602, 604, 606, 608, 610, 615, 616, 617, 618, 619, 620, 621, 622, 623, 624, 625, 626, 627, 628, 629, 630, 631, 638, 639, 644, 647, 651, 652, 653, 657, 658, 659],
     [37, 40, 56, 58, 59, 60, 61, 62, 63, 64, 66, 67, 78, 79, 88, 90, 91, 126, 128, 129, 133, 134, 135, 148, 158, 183, 184, 193, 194, 195, 196, 203, 204, 205, 206, 218, 220, 222, 227, 230, 233, 234, 241, 242, 243, 245, 246, 247, 248, 249, 250, 252, 253, 258, 261, 262, 264, 267, 268, 269, 275, 278, 279, 282, 283, 284, 288, 292, 293, 294, 296, 297, 299, 301, 303, 304, 306, 307, 308, 309, 310, 311, 312, 313, 314, 317, 318, 319, 320, 321, 322, 323, 324, 325, 326, 327, 331, 333, 335, 336, 337, 338, 339, 340, 341, 342, 343, 344, 345, 346, 347, 348, 350, 351, 352, 353, 354, 355, 356, 357, 358, 359, 360, 363, 364, 369, 370, 372, 375, 378, 380, 381, 384, 387, 388, 389, 390, 391, 393, 395, 396, 397, 398, 399, 400, 401, 402, 403, 405, 406, 407, 408, 409, 410, 414, 415, 416, 417, 418, 419, 423, 424, 432, 433, 434, 436, 441, 447, 449, 450, 453, 454, 455, 456, 457, 458, 459, 460, 461, 462, 463, 468, 469, 470, 475, 476, 479, 480, 487, 495, 496, 497, 498, 499, 500, 501, 502, 503, 504, 505, 506, 507, 508, 509, 510, 511, 512, 513, 514, 515, 516, 517, 518, 522, 523, 531, 532, 533],
     {0: 139, 1: 87565, 25: 87564, 107: 87575, 111: 87562, 222: 139, 301: 2913, 311: 22032, 321: 22023, 632: 87570, 648: 87567, 660: 141},
     '1ea68479864449f71dc791ef63dd5846b3aff4a699851adac3ff31efe9d924c4',
     'a4ebe217710f85899335f8d6dfb97b2f881870ea9acc8b9b8b12c584ac70e740',
     b'c-rlq2bdMr`Tx)C!Y)YfO+Zvcng~b}*bA0ef&@*htHy?cqF6vcq{LYAr2Q<2QLw~VVk{swRM<sP5Y$*=jWy9&qES>-Kw$s#9Xz}5'
     b'-JQ8ySSi>4=d;f|=j@$%=al#KHqHS6000000000000000006+&WLBM<3w2q$zkXfg->dX{%LYTrWcFWCI?bE9|KhLSoodZ<U#ab^'
     b'Ic(QXY3AVzTBVsUFWM*Hn%}Oi@2vUo>SpDpC@jb;H}(5n7u88KXO1W=H$_?Pukx+AYD8p2rk-08G)ptTyRBEbDgJnL+j8@Ul_wQE'
     b'@vL(%@B49Z#hLl8X4#^k=M(3<;RpV-;FMFwM{?7@Xi{#9uEXo4nQd$LO*03!tdVB!@m|AnQ|~$Zt->_(y?QIt%$we+Rc=P_`7%{*'
     b'>i70njwv_A1q=61GtX)FLEue2H>m!UG_&Ng!NKo7Ij-C+UNOd5^R`2GO*4Ph`_sUhS3W+y+>|><7qoQV)cgPU<blzBnfm{RRee_L'
     b'e$B70S--)Yux`WeFR!`!+iBBwJ#x|d`fJ~sSbFS9t7ZQ6=0Q=qd-a09Meq5n#ih~v8_)fF<e#<g{x|x6Wy3Dh^#8s;X&#vm&bV-j'
     b'em|yHw<-F+#^tw1>HFw|u8f|)^0+JA{v8jPR^y$#^?N^X<D_8^+%x&QLynp{;=3azKmXYalbU^U_XRH=zRSdO+SFb5!iwT)gMQs*'
     b'y`De)i$m5g`o$#$m)w0-*|cR(O?<A+b!97ezIxj4CN5apwZnm~jhnIlFM0C|mv)@9{->p{1>GCpy?*iBArp65xV-GZ;<nSip1r2*'
     b'!Py5+>~x!3e_Lt2X{V3=s;t9<#S^>S`cm0djq|3J{^sAoAvevNSp3UQ!RrGTPQ3S>J!+P`-F@11rO(#<^4rCcJBK%ZWZH{UZ&};?'
     b'e~(Xm?EjuxyXVr2r%$Z=M%m;`KgiqR?2%<hzIocEG9T^s`ekxo_eY+!y6mzpoiCHW^Z(FhdeIG6m+jc$chiUcrt`YrzrS+Tqy@d#'
     b'>Hf}(zghcW>Etq*XFYvF*#!@jmg&CC7M~wcHoVQi^|R+5yXv<4i`Rd)>u*+dJiPAu!bjJa$!v4<{;OU(>9FYk8&(&u-+%C>)7u?-'
     b'i0g3YRnte!{JgN)t$&*SkCWz2*K>CtxoY}3H@99@=YQSH+J4ldY{1&H%GMloK-r%z?OYb=f4{b6$NgbM;Y0VoHT{)S>$#&Rd@y}t'
     b'(=P7roz5!jdvKdVnHStzRCw2|zrW~`7SpH6Jm$gC6R-VnqLV)Uv1(2Y#n0Ij|M;EaOQzy)_p?jB>lr*!SpRpO*LSVisIc`Rzs_s;'
     b'Zkd}j^X)RFlTLdb9;KU|uURlfzrVWwD^Yp)=;iIE>;IoEomr;zxX;VYU6aq=D(rXo%s{{2cHYe3-4kwd^IF~({N}Kqx&_}pxL)Rj'
     b'UQMI)e#5F}t5v=nbooQ;Ri5a+o`3k-2iE_o=5%-Ps-g?^+`c1LM(MR^=(!gu9%Ozo{A9Ph`I>bKx6H4~CKUF)ciuY1i_DAPFK}l)'
     b'e9^k|>)%y)>)jWv>-X~f=>D!x+!@_JvGK@2_w)ZSzrf$$_r1fT@XD0Ciof5S`kz3io>zR&>G4gWOg;Z)VWC_1pD)~wPYiN1YOHoO'
     b'p1!cGX5P&cRc}1~%zT&HxqI0yhwL--^!rO5xv}K-sWOK*uRFBIEl*xN?Cz=4o_uY`yeHm!W5{oY?7e<O-vg%YdD5iygZFsL?eg7l'
     b'xA)P<O?$h|WVh3Kw@<xp;&J&`?!CtSyx`1W{o_Zu|J&t=;QiaD1<&8VV^DV0rO|V*y!VG`_na}-9ozo$X%`-PbujnPNmJ+E{oCM-'
     b'7mu2{;>5dy-fulH^(Q4OgY#+~H}&SxJ%buQA360O|GqBo?0N4^S#{B*yqPo3o+5XK1bYuTb>Uuve$%XdWOjV1M(I06ol<9Aed^$D'
     b'=Zr5}w(BD$GWEMRPpQ`-)#}BS(R0mjm{tD2%*H!*UUcYyfzki>E&rnEzF{>M$vmTf`^eONZ$3P;IF)zcucGJAe)I71|7BkC=RZZi'
     b'>;E=4_e#Ay;L^yvcg|IdzB#K`bl;o5DV~`6{FtTD^R>R4v*_gAH~e4p^@P;rHQbO^{q{{Q9{-1wH@{suF?D9)-y-v`^Oi*B`^UW('
     b'nR;I46T|NxGP`ME>R&yZ4SA)`^8*z>G8JDkKYV}R$egqKwA8@&4=8$I-7~57C2I%!=WBj7E#<EpR=w5VUjFwBNB(({{`cmjB?m6j'
     b'@7^3#|Lf>?Z#HW(J(BZg%fK!ALvxq9Vz;Lr)Biu6yY#WI&)X?A?Bu5&`@^62N<Ca-S@iqF+m}cGf4qFzV|tICb9GCL^xX4vXBO!>'
     b'nf|_>*LxP6zC3zPrrc?C$MWdD+?9Fx<DU*ze92V&$y9vGRQ$?Re9OGz+e;(!qi@cM%saY|jLe>|c8$z&!GDTmUO#?hk-sl}$sKP>'
     b'FS;*N&&!m&Og-=Qr|0F4Ou1|IKWojjA&L{3ZP%uvaL7F8?B0XdJ~=vaM`n|6#zmL6pT6JmMY3P{?^%&~@<o?KrreXv8>0@4o_%be'
     b'dC~88)#?@fzqtS4$b6(ur^vkdjW&__yE_|3=D5i<BQt;9%1G{|*>6YYt%IJ5%$r8^ip+g4uNj$7-*|82Pw!t^_PNUgg?&;F1bs@U'
     b'yXpOso|*A%lhW`?$;`ztep>(2lDB&tpIW%r;3E6G!u&wZF#I()g#Yb#j!TuDT2^A8e_(8%(rfZtq?WW^QZ#RuUZppzZkt-rZb8wL'
     b'3-&8n{J=h`8yB}rnfIjSh47go|4b;G^0M1Z*JJynd|1LT7RANMmO$~de%X}NrNatJ?C-B1`1-=N?@dl!^?u`$hnDs&op*1~)Ph<I'
     b'7LqHsPk#StoszZBO-`-ozhYsM9_QV3?}D<S(^6NDx_V*OY2(!?sY@2rDEVW<`U~AXq3q>N7k>GtFBYyDdO_;G`+JpaZ}A{MfARU*'
     b'sk`gny;c2o?-hHd9)7le>ch)VC68>ZtP9KZIVbi=-S>;$B`TM_eM`H0&wsk79{JhcsmJ<1wlK7pdi$fFJyNvn#sgEoy4{stGoVFE'
     b'_9tiTSMmdfH>!WWuZv2(edYx-i$410sMNKGU0V{`OT2x1(9!%u`<LE(M$goY%bTR7=SQaOU3%9WT~oh*rcRna=hyCEdi#`4sTE_+'
     b'F4>&;*;pEg%A%fAQ(yh{%fU&{+;G?pB_A$4H8pGatfJ6f<n2FX*)sp$eyMqf^orUfp_$VENxCy_vy^S8MgA-e{Z{n7Kfkvx{B}_4'
     b'&hA}P57l~TVQ4S)_9}U&c8}D<v-_9Ww6v*ViTr$A=;xD?(_4(+qpOPUzV}bkdlo)AD0SCmT~qVs-@7ohmwLO+7uC^Am?l$kY0`4d'
     b'MPYbHhvD7f+L9ag3FH61Q&Y3AOiml&^F`+QBLDm~zYX7WUika+KV_B9!{>`O<@qolrF=e`*Q{6S?q=Ont8bZDGWYc!sRw`7H#K8e'
     b')3o<2{MDc+?05g^u7#n!)Z5eES*L&MuEK7q2jA?I7T$-7`=$Q+bf?tUgT_~Bdw)B5Lh9FFUQ{&yxqhiXAKoE#P0=+~o+-OxYU;I7'
     b'uMH00U+Uj)-Fmd<z|=jjc28Z^|Ej^Ez0}+1*9@Pp6F$?lZ_%T5!r!0ko|-W~{C!=&)U{u=Og-5A!6MrpPK>MP`jvXWS%2Dah4xZ!'
     b'kDmW|_{_oA6v_V|Ejums`Z2FZ_7&%yotisuPSHcZ44+>XKEK!av}Y>!Dg5)BT5j0iZJ#AAPhGoL>7O2Iky^TbNl|D|dAp6D&|X>|'
     b'S9<<|@R@?8k)K~_a760&qw7ZgeDmw#)UUtIOGVFr5kBAU!L)vpEkics!|7>#Cja|qe>gK$`uCEeD8JviN2+AUqLNDexbi;B-EF&<'
     b'&iQta)E}1oUiOr?-+y=S)U3&EQl-Bwk-gO0@9NmC^xj52Q<uGcY2^RU2aZiWxc7sR{h#|Ele%<q%~bjGe=I4oeL&kc%oP8=FIk=b'
     b'vW=Ida?h5PS(K}Z&)9sOR>u{EWzijBS@g=RB3nLZ^7FjGVLesaFO^Lh^+4?~Y-M|;X1Jz%`*6PGezEtA=R$Y#o2F)59ft3@@cQ0f'
     b'xo+~$r~O_#{QdiP+VV5X7jK36qJ6K@89kbo&ir4q)D@{lrB|KVr1Z+aG)m3<S@V?je`F8)>hs^|m-c%YCnY{kD#c-Wc^J91EOe_+'
     b'=vL3rtv5oqeipiQM(EZ<p<9E$ck7_=oezBf{(+%=alcg7d3;Xz{-5<Kjq2#{^N7u-w!BI!mrVJYRUL6fztTB(?~%IlmPT8=Z=N*v'
     b'k~BtP^X%rh<;$*W_Qgu$`eL?Tv-MYEJcoL@eL|<y7r#Hd#O5{I2Da_wur5oL*JX$HPx;?%`y@=~DU;4qKAneYGG)?a%BRUq4f~8f'
     b';d>T`?-?1s=d|!WPlxa6-aHlcH8#@T+thY%#xm#oXOil^>ZZxKF})x1{bjADrSAI8oeNb~U481+Mc4iJ+M*9fo|c+*@T{Wi&b=-w'
     b'yWIQJQeVFN#e#cI+#_}WL3^d1eREie9S4Zs6OOmc?mv6s0}Vp|ez#X@m0L9+w3m8&r8ahX-DKN-YE$`iXxo7{UCn#BXKMb3Vf$c3'
     b'%Y`=WCFR*@oMhJ7sX4FQQxv6{rD2*mu~Dhj*X5Tt80`KwE%m2{Eu*lke`8AO;{9r5m45#CX}zMg?@Ug8IPt@U-_2h$_`5qUNZq!w'
     b';}+@LE`M#=;I$1dOwE|xq~!XWW)CXsFfDb<YkyhztCqhSyz0>jsWqQY%HZzYpoy_JGWPZfzb8H4Vw0Y)%){<)<@Qozzr#E;C-^id'
     b'|2_Di+<rxn96tN5S?2dMjD57bxuP}T?kTrlYo56y)9R_TcP%#d3dSb5T^TEXhI^~rKFL)Ca<X}TlCe*4x5b8ObO!gV8`E4_urW8R'
     b'KhjwitaKlSH_Jkv3chu_xea!OJ>D-#I<VoGoWbvtT)vTi%GjSZZro;caC73j?o3FF*O=hmVeEG%{65R&ne>xq(p5ohTDmhKjm^n2'
     b'?cM3#t;iGZX%mLW%YT2=Jr-2_{#r#3*ex=$$*$P<Ci(Z;U{Mg~cBXhv_wR*4#k(#v{`yCTys|1bEsS+fB&4xb32%DLq}N3z9jB+i'
     b'3GNy5u4fY5aIyZVjLmE5`F!`-d^b7EJe*YijCN0&a6GwDH>^LZ#`~g#GWDI<@@{mNWoM~-*QAYp`4#!7T~Lva+(yfis&&h|3F+@`'
     b'li&X7;_||sM&b^WE3YxnTx-ghS?&?@`_gjzjW(~iRwi!_%ulYn-i-}|m3i0=$gjxHo%7@3uWEk&%!F^X$!mWMD&95D<md6mzthd{'
     b'2Pfw9JA#Vxcx_OT?^YU#uZ{h8!TII?y&gQ9s7otv-<xiCvG$c|_GC9^howPzk0Q9k*gxK={r741CxUqU$HpHUw^tdlFmZdW3CAoG'
     b'2iFGARir&*x4+NI5C>NUHwG2$wjQpct<^I_Thg}sdc?k~GBwTnW*hre8QjSWQn4~Mvy`bH^p2I!<TvY|D}sJm#zAjm@0nFxUt?tQ'
     b'jEwbvCV8tL`>v|~>>capnpualM?#pB!&wr1R5AJ+v@|kr266Vv91(n8Za*rR9mKusL1V9sy*DqxZv9x9sqS@SA5)<lH`3UX+n9Oo'
     b'MPnZu`!4H7WeVKM#(rk(yQ~{k-5+4=Df6xY#y&8Ed@A8x*4`;mzP{^h>|JAJ?7J%Syjv1f*elvkH@f>`?N$BX+1PuSFn2cgt{LLL'
     b'i?Q#T;Qx+^@<rj={|bBCSeZ=mw^vv*R@mPNDrEj@?Du2{e|uwZYr@jT*hgjv|HxRGJU7$WZ^)qknXxkU-Rul*&NlWL<@R&j@y32^'
     b'hBSM!v7cz(HP+Zq%;0{!OwxO+x_@G<Ogs02u|J<d{!wFpI9A5KtE&I6H})INyQUcXv@FY<cp3Yys`6h374~OLI(^aDpAVAL%*n=X'
     b'%h}Un%ipT<>w^k=MPK<6_olJGy~WCmUx&3$h5deGzsK00&(i%)M&|>JJ-N)j#4Rx4e8lKty0KrB=>GMtXZgML#=g$<@fT<4@7sG;'
     b'W~s41nL+-^1ery~{&)uY5_gH|-&E8eeT~d6k^P{9;-*5@ntN-E%sHn1ImhUzGS3>B=ZxL{{&WWScQyB{pO+-qE0grx(gb^DlAhZu'
     b'!Ctk_N|IS;?28lSZ+Csm?>*uAo3K1vZeNu_-rln^-x&MK4D$A#m04lzUuKZE_f{mhzan~O$dDm1^7fvUnPTeyb4*=aHT^#nRM?lA'
     b'H2<uzC%eC^xwos4>5*nn4!^x;W%{PsljZF_D>E?7o-A+gS(zd;CR&t1ey$r>e(z<I{$4ik`q(|4C~xnj%T(C^lR@6zvoi0c*^}k%'
     b'JuCBJnmt+G-m@}inYP#%*C|o{_ij|hxQA)WH8<~Sp22;4&&sq)vnR{jdsb$*G<&kVy=P^*rrDF_?L8~Ahx@y+FHe+TZpM)BH1^xV'
     b'+Q@UATc4Q!?L8}Vtvj*Y&8uC9MEC7ID|3S@Hg0su;C{tDD>KWT6uxWVz=2V^Y@H$fR@}2PjZIs&p=l#m<|22ov0rc6Qp22oSDxE5'
     b'L;HKr1es#<dzTFIU5vfhv`hDhwO4Jw#y^+--fZ2s{nw+6y>FuYqF{Bo{mtMzS21I<+Stny<=-@8Q}38@qQ}g9@!J{Zg&#8Qw};*Q'
     b'pdu|-w7>pp+I3aO{vR^(j~JQd#=bOBzEO~8><x^4m!QJl-X+U7PIy;)WB(?Dd>vz-v>EO<Pk2{$?vF5iw!@A6NK>vImZAI`VeE$+'
     b'`;o?em`i4yadU#P+qtTV8RVCk`HhLDpEu6^+dT8f4Eo=%+}=2NJXWunbY4IB)X0CAL1vkeX&mcjWg3Swl@;=z#=2Qmro_mU7@7GQ'
     b'{I=RW_nmpy>J095GV<2m(!8r>2KlRv%+;~)svjhel_jN*an8=?x(xEugN@54&wr)+|6^lsm6iX~<FA#mx63mATE@yWGILw?Gt4oi'
     b'%eRaTOD6e73G!B^aYp$?!N%q9$ROV-A<eXm4P#aL*Rqgbl&Jq2X=7j&*h$$8%a*Dw-zXvf*fiHTL;7nJJQi$R{<TE;31<FzvYD5j'
     b'=(^@t<fYE}$@y=9kr`-YD&!|*ke}cN8}|pAcMUM_8kj+TpphSJ<og);0U7+C<fiq1*9`7=Htu)b<oHXLpORN0KRGYE_@88CD&#Z!'
     b'e}Hknk9pSw^R7vG$?_HVCc5*D%xM{9rWl#ijLgWq<n~2H985OPO-x)Xq&(Qz<kNO0pSH^|4t}ALztH62#u?nP&y6!~UTEGsE-N<!'
     b'W4H2|{W&hypEWZ2xs8!&k`PZVH$%Qj?A%jT|BtJt|Hmc7`MB6P%3i*%k*}Mj|LdA}HP6!j?Tt)}O^&~DrcE;;u|0KAkSu>tg8b9A'
     b'9iC-><DaI#@V3jQzcJ3pB=;BY$PoVc_F=mJGr6B6pIv_?o4UTnk63<$+s){IXVc#tX!@JIGxRri&O&}*u)T(VoLN6O!PPZ&=wg$8'
     b'mS%{*g{Hs#h{-><nf!BohV*-fasLXFf37#_|F#V7Ut!|^4&(luEc^R+W|4p9xa`Io?lkV-k)`|9%fIRFUlDBjc*hk9<!3+BHn~1S'
     b'`fq34UueRAy-EKUXV8CL(>`ry+<(S|e{lx?w{!9G%Z&UpE<69XGycEW_<#Cll)uAG`Yqmq<5edZ{f*w_@v3n~W`Y|VR4@H)j{lS5'
     b'Z;Xk*;lZZsZ@SUnte|@7XIX~u4>9G>5R?Cg825(++i(51Ul#t~Z!`R#Z`=<y!~eS*`TPw2A8-6W-uVA0<Nrf~O_v{K<d4b_{&vRy'
     b'?Tr81#r8$Am(SY_`2r(fVC3^M#NQDK;XlNLe^`d_*EjCxCHTJ}gZmd6_s=%&7aR8v4z^tSFE;KM8~2Yi?jM;U{hVmzk2Uf?H}Xep'
     b'LH|!Q?q6u!KiIfGA%pvQ3F#*<%k*=kasLS8{;(|dS5U3=(<ta{?8g{;S7ZMygZwcG_ETfuRaM^Frx|;TAa3rgs=Sps-q;%jaqn_f'
     b'=3C?K1qt>azW&M2LVouw-Oo>`KdS5g{~!I|f^DLI!jC-i+phhd)c+c8>fbRz_2h?Fv;R80n(kLO{F~!`@edgOE!TfWetVVQ*7>h`'
     b'>32keeQU}8u<^hBmLJs}|3&`CDnHtce~t~RCqH^K<WI;_evBDE9=;jl&%=K}`Ql*9#D8_=w`BZV`Rc}BQu-af8SWQn6@Ske`?7@h'
     b'j&qsTomHIUQ9rQj37eSllO`F)Us@RXyMhY&r-Hb#n5y!38Tl4Q-maJKlhyc9y8C_1GyO8i|I5f9ZNlF>%k|zz8~J}3`OnNVy)($~'
     b'o`w5IXOQn1drn4UbB<f14D0o+-|CxpH8wJh%-IpyyWb=BnauLm{hnFIU%v$T-dXD3hQFVY@3$HL@15ZP=GBb<CRw`Q!^k(zQvW>?'
     b'+;5)c+WDTb@n_E$oSo7A=CSVEGfHM>48L8w-#qpl!_4kCie1N_?tZ5I8cmFR{CSMoyWeCp!rvpo{cOV@pMJ7;zjuQEvUR^-Z2n1i'
     b'zr_|?H(mX8+tppSUcGhq)m`_$t@nMT>+I@{`s;_6@05^c;^Q@w{?c{+ajY)3H}|W%?`B)?7pwk$x9Z7P-~U@<{4LY`yPdzc^4ZPb'
     b'Z~O84>a8Em{q?6?YWyU-_0!vL__xmb@AUqstry#v{%hl4)8!jywSFO4zD1V(_aylpjeN5#<;R=;cWWcRV+Q&0rvHC_5I_EqeBMBQ'
     b'+TQzkd#3s8>dH?@keQL?_)B%=v&l1={GYCKtCwab{zn8`-~AD|zumZhR`Pjo!OaQsXJzI8`oU<E=WkAMKY9IWHf^R68N+YgA06xF'
     b'mUaJ(ZS1}c{~6oB{TXiK;XiPTxnF(%Uu@#<;%yLrN$%ggmE51ajl*x<pS%s+f5vUx{V73q<?k~tP9|LA8f<#`JuR#9cfux)1^m$U'
     b'7w&Hj_uFg(_d6PU+ilQ(?Go#k%<?l_T%8l1Bef0MUk!q|uvC@5D2SKe)y{ElLH*nM=b|9aO<NabAO23UVcB}=w@p^#$I0?TgSdBX'
     b'J^x$xhX%O6wcY>KHgNw*<Np5zaek@HJ;pxI*zZlSS9Sl%gz)bZ#QEiici&~<{yslq_otikce-)&jcpMA>A|LkKV5$8Cd*g9{hp2f'
     b'Uf+W5j}5Amezs2dx0d_2C6wP=(*4^K!hc9s<@c6r{|(Km|GIVDABy{1-Tk(1>$rb|asN8w<_*R^Y74r5T|)Rr#`-1u_<KF8^LDqK'
     b'{@TZerK<d8ru=^;i0^;=bqls1ZTsP}AkIzOmZ&QKijn`dk(ueXPXFiE#{KJ!`!~k=<%f6wdZYjNJkuz6dMoAM>s_3iTh{%g@NWzE'
     b'w?+8x$-@2RS+;-gad9$@g1>LZ_{ram{IlDj{rD{Im)n!Smv-1DuI1X^!oRKcm%L_iRaW0(PIiBWBmHg-_b&@J?*7~i<=^!Q?U%X6'
     b'eo2sJ{TVBhss5;b`{9Oa)t|ZV{`K41{b1wu_l+6S&+SJ3x3O#18U@MUyP4>oH0NG_louba^YfD3|80W%cK)mN7R<la{hN&Y9kQCg'
     b's=oU-CAh!d#rb9Hx&MTV^UIcX-<F?G#M-mZKTA#iS-ctb$C_%ozu2y^-wgLp4C4G!)&1fG_n$HDFU!*XV&i^stY0#>Uy6;tmSx#~'
     b'DNYFgjmCabkX`tTW6$i&9RA{j@ShaK#YOh=);=u5_)W3tzZIMQ+cMLC%jEx~65JnV?AN>G{bR+k-{?y3S1#KO{q5nhiNADrlEPoz'
     b'^%Hw+gYmPYTsHN`mUF*vtY5ax`jx)h!2Lb8LHu{w2I;R$g8O@B75?h(A5C}Prn!q_{gOHUj*2a_>=~Jv<F8%9_dhl#{n&Fkr(|gV'
     b'j1M;6{u#9y<6l#Z{j_b6e@@G4{6D$<SFtZ|^ZM_0{-oPBn7`^~+yC2O{Gy9-zt=Vhf3F~$_)p(+m=ykjLG|MQ<Sm%~Z%T0gWMhAE'
     b'E4hDDtefFn;1+cM<^=a|%F6xpJ?mEHqb%1S+VFqw;?Dy3D1*G+bN*3+`z<rbf0VFi{i7`1Z<*l!6G1ln*VEm%@^1!l@2V>Qgy}z9'
     b'H{Xo4XZC-~1pjZ2{Kqak|F_KIEQpp_#($^Hke_Yh?~~1t|0LloiB4I{|I)ZW+r;@TS?Pa5;x|OQ1lf%rE-~(}Fm8@9{vVs=_(vDx'
     b'e)}xlf6BPOB#3jfQE+CK?zd0)hU(K9(%*9lXMUY&+`l!;`u~~OGZ!+~|I3a0&joRAHVPJG(ErBIY{(q{FB$ij$GX`lcw{TJe_o1p'
     b'vr%yW792lsl`#Hze^%{}^zhf;jPSo@+;0`cw?9T^NdNV-2!EFh<L_@6_umTQ+uzxSznzQw=1%tde<LCMQ!<3VT^8YA=Bn5Ky3r-?'
     b'|L>dduIFR>!asETE&2R|6U{TvXX*Zh)pWma5byqpo8kZ2=9y!+VEpw>I6v~(&G5gSOMBEj^TK9?|M=Ls{LJzzjr(I`zboQ?;PZPL'
     b'88_>jeNv6n^6%I!=>E+K`g<X(@~gV;FL&{0UfB08`4P(}J+~w+{zeCzE<ZZ>;p9))4EeFa_T&G}iT~}%|0ir?`O#ZU|9=cx8+*n1'
     b'n?uc+yY`IUs`9(XzH6wF$t=Hf?7PzCKXcjnzj+S&f0D7EY2>r}{+5;bV{k-*e2Wb7M<mEM%2K{Tj{D!rpKs)ka@m}pZDnj)7@Bte'
     b'^ighmbsqo#000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000'
     b'0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000'
     b'0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000'
     b'0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000'
     b'000000000000000000000000000000006c-x^?U3_S|z%SG#s?S6Eo+nlx$R^78WBiWMu|*I$1fT`O0vbl-gQO=SM>fB$n$n>KY{'
     b'eDQ@_vu2IkVTT=Dg9Z)Uph1INty;BQjT$vv5CqY?t*K{Z+TW}_KR>_RPwm^ckN&TGKb1;F|9jKR_~$&aZsezjJ3mN{lO(?t6cj{P'
     b'^XAQ6{rdGof3}N$@7%ew8#r*F`|!gLU8`2D+<*ZCqW|qX`t<4JzWVB`C=MmNdd+HAw{G3?`-=NG_dRmg$FF_1JUpQv*R5L@-P3b='
     b'ce7^AB2zljB^}k?p|(5gth3zU!Gm4De*Gf978Mn_i4!Nfz4zWb(zo1_e&tuabM4x-(e=qEpSaIH`^<g*`RCF7FTeaUa;r|AI?+2?'
     b'v}ob#)vM>)wr#sny~N>l9+!S>dPvfl(uKnBpOw8_HVggx=abTq;zhcX{u?)L99^PEj~=c|moBbdyLPTqr%sVS^nYdjH)_-<icjSw'
     b'<u~avDGq!Z_vu~n+OT26$o<M`K+h}BN=K_#ua0ym-N-+ZReo*Ox>=-e`Qhh3|G7KxzyqUuQ>ILDr<`(%JK~5V+#Y-E5xKAD^_+C9'
     b'YyJB5?$b{{jnad3FaPUzxhMVma$u*Oc5-dnv~fG`xMNz_y<aP*Ta^iw(?(o6@n+>Rp|b958B+QAqQZPv5G8_Oqxs+aQ{|9#OL45Y'
     b'm+q9-6-Q$C-FJ7p?Y5iSWtUx|I8{DVI;gCFm9q-7@}=DH`j<QU-KRf)*>tRYEH@Olty{NFiz}rGJu7{zTD2-NRn{ndsytWPk-y}J'
     b'Z@>N44IMhv9eU`Yk=~X6yLa#Ix_0gA{`t>;MtW4)rLsWsss}1xN?Urr(t+M5|0zsLS9;&1Nt0spl+90-%e>0>eSJ|`CaxT?`NiLt'
     b'sd)8rse<~hPTK~qZh`z$5b3`l$a8rGd9G$bdb#6*s%cX1^LbBxlRkX<P<iLed|mQO|Ni~c{I4=X=|%ced8v4=S+izh{;wQ9ufq-<'
     b'Iz)Q$c}IC%<&rP|%gV~4GC*$Vl3wJd(yRO=oxSqPD^Xrm8dcs^y4E}NyvjD^X+5jDOyQKi^<L$9>0R!~|KEN0U8F<(FL$O+o$5x6'
     b'7~#f@8IxF_Cgpz{{<u0gE`F^1#@<y>uZ>GhnCcofZ|GXrZ5`GJfos{mmTTLlX&COhRnldg4ipD^r*xq>^7WkZg!JyyfRA(Qf5nmF'
     b'QhC?wMsXgOFTB6y59wTClRlKcR0d3*JUP;tmy<u_C#6m4MCG;o*PvE|NT0ftPE_ZsjQ43!&%W}?t5KP)cNEsx5bl;OTSod-`c}G8'
     b'eWEhO*Ig=OR0jHXh1``J#l^+$u)_|E(x}fHo1*iie2`RD#JwZ#U6H$W+q=oF`?xckcX4Od?e6N<tLt_>ccj}TyvEe+7F$16t`CIL'
     b'fb=NcDV~JtMV0Nndi9FpSI?-fw*FU|knR<4l2zWX>|R`)`LL^fCB3U`J^%dk)7v)RKO?(zp*$U>f!ejAbfC+p0hRR~J9dn8uKfS%'
     b'tFOAZ-+ntPo0NupnWV5OO~}vEvDdlE7KP8JH(ioZS)n>Z=~HQSd!tUxwytCURc@Dl@4Fs@R=T=*HQXu9JGrq<I=b$IKh63*QCSk|'
     b'&xczmeifgJ6Xh+L$}1Mdr{YL5dPey-Q+u{DN*g0bj*Qyw(u>U#(!1X0)0EGv@~3ns|M)gU$DKPydf$2HoufADfBy5Is89FNM;}FL'
     b'MDOtFNM(eV^OxSO-+Wq;8**D=Qu(K=Z{NP#o&F08+PZ<gK8ddSb(%zVeo^1g-GE*nyI!>$W&Iw-jmj{ehlNbVv-GPxB2$;e=NGT5'
     b'P0_ut=aolwseN9#o#5MnJ{{<iKkMafa98<P<%0Te|N7Uz+&}*D5BK`(uSfsC_uhN%-~ax1lor&sP#E+cU3zDb7nJ|+{cihevde!8'
     b'qb|vBZv;VmSFd(h*B3T*ZQ9lj|Ids5Z&0VHt6ii0CcVqHF}-eN_i01<vvNJ;#||p@akEA5RT-iyuH9I<-R#|0o|WEJ*Q*_;dO>O7'
     b'<Bva%ev{rm_~3)+8P#L@U3~`Sai71lMd6l=Z<}my)XZz|+P4e+m%kxQ`FU+!+je1o3<|25wt^~G<#x`d>N}3|{Fvpt^qk6Y)!Dx7'
     b'F1s$3<I=zCa*bR0HlE4@l`nEfd3k%)C1h7lNyoaRd-c`dfB*gH^5eS7_tL-a`~JP!u4>c7^@AXHP#GlMs|-+kP&)ScUE_KBU+q3!'
     b'|NZZOqdc!?eY<{RW3I4$Bi*U~S3XwzRCb@w)y`92UV4}QRUY{MyzfieF*wN0@?V$l6H5Oo*QH~X@hSt9=lxi}>Ib#mb?I5v{Ym2~'
     b'kQ@2mkLxP0tL&HV)xJ|-Uv}x(w^e;x&zJwczXG|df9X_tS$SJ!y!wwVnzo3_0p0g={C*x^eK^VZd4<jCtHO3N<`tIv(xv+QejHfi'
     b'l*<2p99sWttV-p9#(Fi*=*s~=e+IeT2GE#{*R3DV(Ri)O__NPG+nsyvxo*^`QBhj(>qJy$=$TC!|AFnV{Fe@+GC!QhYuU0*lonJD'
     b'Xue9nD-CFzN9jXzOh+DhWHisH^#EGeAbCH}3At7FORv(Q=Hm`J=pgr#pZp}6Lp<Ps16<FZJ)<=Ms`HgLG#|9rUVFLm<HtvH_*%<?'
     b'{&N@UUhRIZ`O>`X;fEjY_S<j2NdNopyKgi{CmmmK!3A#IxN+{BbIysL(fqLH?=_F-#{n4w&OOwx*QGTH(xvkEuDk9UtwYip4P9EN'
     b'qx`S7pwf%l3aSTuo8R{XX#?hN{qN@j)#lf{p2qt$-|yD|DS!KUW51@w&u#lL0LWead!%paUuC-bdwxBmA0tq^Uu%>!7U<V_#jR0-'
     b'+-d{bwE%wohHuZQkEgQVmkpX1(p-S%1T{~vJ<sJs_W57sxL=dv_YU~FLFIzhfM`vSH>H2g7fAn%|K%>ePWNLu8q@V{I$eHTKy$->'
     b'znA8Ov<5`$ge1=xVD2K_`*mEZ-~F0&)$=OzH3zIbue`3cVbZ(GfAtI1PSDzc%~`7m+eh8+*9mI9m)83Db)hQXwU_VR&)<#mx7L43'
     b'*V6wRZ@dxp6QzHZ3rXwvVf)6<<M=&m>eoy6(y7XMt@VBP-FKt*zS@1-*QfuL7F141|4Jw7BY?~4HDJ=e>Ulp8taSjo)aGBle7XDk'
     b'-~aBOdg>|n^2;wrd&9Ip#P18%*db#8x!LyDelP7u)0nQxbnVU2nt$#0dF!pWqP;&FAJkls_AN>G+RNU%ckf8=Dle1<SOb!qZGW}l'
     b'{hn>j?MnaJ^P@3frHf~td8T~7pW1>d^VM!pogll$2bB(J|GAu=|5qKL{+;T6=~ZLEN)zf6NcT!B>JO;>r{DCf(tzKiivDwV>|bp;'
     b'jq$7AR~uhr|LWsw4}jW;y6@Ks`8I+tH&iD0{eX~LsD0=60&2WpX+Y!pYTqmWYoC|O0KYz1d0lmc)`3a?>N6_M_%T4pz5MUj`%1Td'
     b'EwILSG#0G0KGfe+TF_X(#((s?)`9!7A=*Fs{oY~7z40HF<(kJ+AKusN(yhjU)ecbk{+GY}#od1U?e1@X`<t6HXO27Om}A_}e)hBI'
     b'Tp;Z=SD6sE-xRk0cAwgGXPj|Hw8rPBKmBQ>+goqF)s>W#MA!WJ^UL>p_;bAcc>&7%o3hsww$D01I`rkZuM4DWuXn#M-JeBe+j{6e'
     b'_samkzQfN2`E$p-dFP#Xx;yT;BU<-6WXKSA@WBU1>p-<$OmhT&k2tuTTmR?xdTBmSV|t4hFLw9ccb~iGo_pNQH{Tr9{eG<1pWUaj'
     b'LNcuT%l)$7p9`jTpZfFa+eyEw1AO~W>-=>dkj98LFRU>D%@r~4oBL(I^e>(Ib6xbm^smdGBc$<uodK-!Uishm_59o+V?Vj8e~s<='
     b'vzj%w>(2vKUYA{IL-PUpUvmO}t)OiyF#em{ZGZLkHSVuAzs7Vl-Y>nY4p92gr8z;r|5IgyOn<%|XF%kx{_U8qKmSGbfX0JW|Emu0'
     b'XM;Wd_~Y)`XP<Siz4lr(SFAEY{Q$oX0CKPWFa2w7-|zo<^UXJ-IsWIKdoEh<v1G{-_w>_GyQNE)M(e(GCZNuO(;8r<39Soc4Nz|9'
     b'fAs;C&o$?#v483KrI%ic*8S+x`VZ{|)ILG=5&gPBe||RPZu?K|clG}?m*>xG_1}k3`%is6>0En(l?MDbK>QhC?ET37vtOh~f3BDM'
     b'0?O0=d~%se3##X(dtc7mbHHf(<!=7>`#7azjRB}0Q2$S+#sbs^^n1W$s*JFv?*~Hep8X~Ls}JbM^>pcf^#Obt@8=2pI$t~XL;iO;'
     b'z5mCb^W*Kx_ja7m>)ns_*fZtPz03JEz|y&I3)*iORsPnM-y3Mh`_O-GBb{13`@HSv{O#}lY%p~1est&m+4aDFT;Hb)U+%Nc^T)de'
     b'+@1m9>wC2Ubk(WfBD#9l3cnRutF^1YLrYh?ZkzD?IIY9)Bh-w(l?J)m2P}wm*q~m`NT;>y>l-L-T(A1g++GbDx_Ub_a-)Xc@6H%{'
     b'uRHPh1#bKie|7u!_@^uGw9Iu+l||pjsncM`=pB$_x({{Mr}mDa4nKC?2CR0+?)3Law`UymP^4?=e9ZoH-I@E{>rNjs*PVQ9Nu>V+'
     b'y1ibme|;NC`mdMA7(lM;Upkd;rT-ItxzLT;XP!IfsJq=Uy`FFf?Ebntru$NN_-;?R9;t6!hrQOifxSO*eQP%iznj;x{Chc&Lw*17'
     b'`&RWs-Sw^2FiZoVxt;s23%_&sl{;dW<?gsHkGY|HyyK4AbBQ~r(=%?u&d<5?c6{2M+$#JwV&m|epM!UB1>wAZMg32^Fb7+I;a~V|'
     b'z92m7r=VT<jk6lAsGz26y7w1u<eu-kGrGL!&g%M#D-2cZul(>^xNTcDaVL-2$(`11r>OqdH`4U2JjlKBU%FEr-m(8`H+Gj7+)<;$'
     b'^IaRB=^D0c;%e8d6_yb}n*Q}I<ks!#xb|nB<WB0|p+f(8%me2d%Cpj)bl7dc$8J)~BDeE-C%Pt0cXT_n4!_wO-j~kD?evTrzthuh'
     b'?9Q*c)4RXzj@|vAZkNIDhH|T-`d{BhR9yl&R{s}nsQ>$g-!>iG=RdAn&-cS`-+tnb2<!b3JHO)2>#*FNx6^a3xc3uopU$tl;T@N{'
     b'bHg^`m@d1!y#}suH5$|<5?$_(|7onJcI^V!tM6*pX<#dNY{z%pFM7P@_V4_*JG$p%?)3e`e&9a$x>FCi-5omoSU2pn16`v5|8sc_'
     b'Y7l`ru6uvgsaxn;^llQi0lK*%#|(Do9e<x2dEBjT(s6gXu|pnkXAYg~PTKF!?x%<T!j0;*yBl1%nh5-ntpC`sx3it=IcSYLKHTdy'
     b'wA)_p;6opElZzj9C+%P2YSn8Vjtz!mzzv$Y+6`K}S_SRP&x*6-#^7@D3_yS8W1Cj(UE{XlIZq91xw^IUU9CE;!?s=1v~Ss~tdQ>g'
     b'H>Uai?~mi#Pg?7vbsyRXpfz7w6X4T@Jts)dOZWaP0NrQpcka&pY5re&m+8;^@aO;A`9c4EFwF<*IqBYi|C94ya=ZMu-vHB9`8*eu'
     b'|NgrmetoE42d*@bN~O^Mk6<6DZwuIOddjXf;5rjbXMt&tkoE#=?YH)P>HJXke&v1{;Me>5Z~FNE{eEDb1EzBURR?IDu<Cr30et`C'
     b'$FT>*ulcrX!F9Ha^si@>M*Q9or3e3gSe+3|`!Dy;|CIi{>GiMk-_<s>-viNo)d?#9^}oIY%R2Df-v6QYp4xrB58&<U2l#J&D{c5Q'
     b'pErCbw&Ho!|L8w=(}4dDtjclq>;0IZ|Nh&OB}=1y;Mx!V!V51%--7VxMQKm4WYK?a>R#oy>hL~&`b6z|o%8h0JMTniJm^~wI`>28'
     b'KIqan0hTRW7M&5S^M7^8uJVI6fXm6fKRUa`>r?q!XMZS<OaD3x?y<)ni_(Vrc`}t&R7UuIqBDC&AUDeZ-{(`?-q-OO2li*Zsf?HY'
     b'W%_S{sNB$ZAJ_-va(@4(Kl{_4`J=wR^sc_2+Ie2b(!J^k>0Ne>`=NjLqge|e{j2=fIRN_RpUQdtu6}<1{{73_2+IHJ|EVrexq$v%'
     b'PLKWiZ@wz8N8kJl^S{mlQ(d5bpZa%d>v!nTAxZ}-E2Mjs14=V~UJ!D3|EK>Bi1esFy~g_0rq?*%tXZ?%%$YNzGl6fp<(BB||D%pN'
     b'%AIn`DQ@!Q$<cTq`gb|G_gn3}F=NKKsZ*y$di}*Oe&LQi_E<M}?p$}%O*gp(3l?zxKj;5Pmp>au{e6E<2;cs8KZ^N(f0mDQt2$k6'
     b'0h!YKBab}d9)0xDs7%m#@H!JvXF+N`fX<CmdZGN!-Fbi2^&0!pSf9pt^_?HDZ<YTl3)Bu!-_Xw$`tf2vP7Jx*{`2Lx^eDZm%vag2'
     b'@m_uVL1R5?`)fSN*Y`60`Y+1=+^+vE(y8*g#(vb--+lMpqx1hY-lKf4drC9Xzwa}k|J=_1YWs=2{Jco7%IE4A`0+k{_gVjI+()Ly'
     b'15{4<wE>X(?SDTHpfNs`0cz7p$I`jRft1&yvw*_iecRCQ2_XOfIKBbq*8=%;A^mF}Kxcw$F8KN9pO4Ol*LUI7E>PK^bAdGvKpMzR'
     b'z5BU;ecMHKz1H{YyRRAt_TPfgJh0~f^=$y91N9d)J}lF(1!oPY%gOnFmE$V^)sOe{|N7p8=KYlpl-K=!0KeW>`13)1`=9)uyJ^6G'
     b'-`nfZ@B7kNp#L76+63<V`C@+#sD9UTejXTd53fVj^>$CN^sR3`Xui+S1N*TawE_Kkppx_JfFL*fe}htk%J*@qtoPr8P`+0Cz|RZ%'
     b'y?$Qjk!(0N#5VwQfB&yP=U;Vz+5~=IpW24{-JTOH8O{Cs^}*Erx!wQQ8Xmuo!?y{9^1d$pu6jV<2=i&guNeUMqgVsz#{iX|?Y97A'
     b'S6$%00j9L#*L<<>=f^b$s50H}1@Yem(z-9{UZ#Hc-~CeEpfbU?8zJ|<1LyOz?5h8j7NmRi12jIQd4cHcmsTyKd#VpKCIIe7u?EDq'
     b'1vS3!=lC`Lf9k2Hy3<cTJz6iOdP4bLb%OM7=Z_$FzyBm%OaJ~`Z|Vo0eDcX|<j9dxzTa)P-J*K`xZ{p<`|rQMJM6H-+=(Zi7|joO'
     b'S;#Gv*Hxb@A4|XEFBtERJo3osyUty^c8$`7^0wxA^$qyp!-u<J!-lzi_uV(r{|P6Y;JP*K7VQhtGmv{@Kg!$EzvlAJJMTO<ZrnI`'
     b'_~C~~bNreMQeAMs0SCCB{NyKYzy0=eha7T9H0S5feo@;%?L_u}=4RRN_k1aT>znS<r}DUTu5w<N{|>y;icGByQk%h_8^#*2-0u7N'
     b'cAsDOtuo)A^Pu^k6)RRmbHRQd$nOjF>%bZR&FwlsbNOr6u8s8Q_w`HP`X0RIgS9_gZ9?f^X+)Qw^XD6|Kc4X)KkutcX+r5hX8^5P'
     b'vnE;};OF`EtljgE?sI?qN9DfS0y5RNSDF9qx8J%|t5!vMysWG&?aXj{E-d=bZIsXbzAwKPL}k5S|E0X|b+2cY7QD`B`{jP#SKaUP'
     b'v~;`Sdl0o<i{>q&GapqJ_;Vh0Pj!RRi(UUk`!9FvevRMx^<Dlq_50Po)Ahv{UqtnSU-PFjKy85UzWXk1T>!Y8o&)gvdA#Y*`;`8_'
     b'{`%|ky<w^s)c;evP-Vxatp8Ga@@vd~h;Ns~^<}I3O|-&-dam8~-?M7pE?oPR*EVOqZ>4&BQ{uPsx7;=F<J*9m^Hu*}I`jKKRTr%M'
     b'dZnvXSgU*upj`uO*9G{q1^sV+{g~Pr{(Sk(*`wgkEUH}Y=zqT+X>-y-VfeALrY-A5SNpcL!!!`Cbu4V^nzgFy+O(~m6J>dyetn`i'
     b'j*DNb8=FoPXa0Owzs_4@yjt&}`9IACX#c0uhQ|L?S15hxvikt-JH3wl8KHh}iPn>8>{#>4*`819zCWwNr#Gc3zjwKEnIOOU^@*F>'
     b'H)&A6rt8<>Be#2_RjyI<22sA(|D7AIb`6_-x!vnu;a1#gJYV}VZ1`>d@t4m-ZB@RRGe5NtP`_)9hyK^vFzHKWzRCi>XF%n@+JZja'
     b'DDM4QLa!se)29LXZ`7z!(WP{h&A6oZzyAh}f49aSmHsU9ll-h_eEQpzx#^mD`L6M}@LY>=O<c2D;aF$*{lgA@I=H>NzUOvp|7}j_'
     b'|E#mla%Y}-X0&J1>fgs_<#N=I-~0UH$AbO3Kb8MWmo9aS7B7nCi1fezPK2KKYlZDuA$|?9E<b<h*O00#>D#ZbJNMjkvl^4KYZ4Vc'
     b'<$0w!xubf@hEKmKt?KgO*;rkfR=?<LxI6CPTJ0Eyqn^@Feb@P%QSP*s-P}%H+oqj$>C<;oTO?CGmZ|>T@WKu4v7~lSrZc>Beyiqk'
     b'G?!Poj<ofnFSo7kh1P&657nw&t9;#$_5<n64_zO8@If^GuXjifKJ5047^NTS+>a&tG*+ih&1h~}^G9C)K0a)F!JbR(<3aD1{{3Dg'
     b'y;JGU#-GBkImx6kY3W;6<$O`zMv1<0E4lorEui08w+_$0Ja3dcrDw+~daIm%HdvC!L*v>bmGz%#T-B#J8)x1wQ(;&9s%-UZGVB%C'
     b'mh$27`A2amyY#-(PCG?=0uTJ@fo{Zz5z+jh?rV%dep$P2ZF#w`|0A8Z*-$_G{O@(|+X&LV+LDtdO)3v-QoPvkTmSiVWzQb;_x)Mq'
     b'mBZ}yU%6hf=`O#L+VZ3CUDt3e+SPOCHtW7o{j_)OvubPGvLiPCZ=_DNVY9ka*wwaH-uB;fv3cH(?Nwg;r_0x^8t>D%kM9Hcv)`4t'
     b'rEB#C^}PCi`d@N-#$Ni(_Vs*w!=D@C&kgWx#>(*!*LL%1NaefaE6d66elK!d{?~6l?3Mc`Uf-4VAKrC!3&V6=zfGc^;(ps$-y<%('
     b'*}OMS-r6gFzh^_awn6WHY|rc5$GzfHI%(aeb!3-bk3atSD37WhQC;u%{3#u1Jiyn%QTy@xaUy@&H0AqaJ}vtC!k6nd{*&5%Hcq8q'
     b'rE|aksB--IXEOEwDwiw%O2z0u@?+TdZ=K&d<M&f-8(?F7PkVn;^dI-XEmM;2`|>6#BWo6v_nmwmQd>{;h4ifcna=gn+P<Mfhq`_C'
     b'*(Yl6`|tj!{MNHdBfbq`+mMyV0xJ6<QyIUpbno90r+07KGCt{B2bKL+u9F1)`*ESlaasAD8#@a<F1&I2_hnR4ThZe8-p1|0_3@y*'
     b'=F5ML-THc2Z7Jn@e~y=5`yu^n&9Bz^=>h-%00000000000000000000000000000000000000000000000000000000000000000'
     b'0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000'
     b'0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000'
     b'0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000'
     b'0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000'
     b'0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000'
     b'0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000'
     b'0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000'
     b'00000000000000000000000000000000000000000DvvT{{ttYL%#'
),
]

def patch(raw,restore=False):
    buf = bytearray(raw)
    # Expand from the back, restore from the front. The house mesh
    # follows the optional bridge extension and is located by its tag.
    current = hashlib.sha256(buf[756:756+PLANS[-1][3]]).hexdigest()==PLANS[-1][8]
    if current==restore:
        for h,tag,length,size,selected,removed,extra,original,fixed,delta in (reversed(PLANS) if restore else PLANS):
            if h>2015419:
                if buf.count(tag)!=1:
                    raise ValueError('Missing or ambiguous house mesh')
                h=buf.index(tag)+10
            before,after=(size,length) if restore else (length,size)
            if hashlib.sha256(buf[h:h+before]).hexdigest()!=(fixed if restore else original):
                raise ValueError('Unexpected San Francisco geometry. Nothing changed.')
            mesh(buf,h,selected,removed,extra,restore)
            if restore:
                for i,x in enumerate(zlib.decompress(base64.b85decode(delta)),h):
                    buf[i]^=x
            if hashlib.sha256(buf[h:h+after]).hexdigest()!=(original if restore else fixed):
                raise ValueError('Geometry verification failed.')
    if len(buf)!=len(raw):
        raise ValueError('File size mismatch.')
    offset=0
    for h,tag,length,size,selected,removed,extra,original,fixed,delta in reversed(PLANS):
        pos=buf.index(tag)+10 if h>2015419 else h+offset
        if hashlib.sha256(buf[pos:pos+(length if restore else size)]).hexdigest()!=(original if restore else fixed):
            raise ValueError('Unexpected mesh layout. Nothing changed.')
        if not restore:
            offset+=size-length
    return bytes(buf)

def main():
    if len(sys.argv) not in (2,3) or (len(sys.argv)==3 and sys.argv[2].lower()!='original'):
        sys.exit(__doc__)
    path = Path(sys.argv[1])/'level5.dat'
    raw = path.read_bytes()
    result = patch(raw,len(sys.argv)==3)
    if result==raw:
        print('San Francisco geometry already in requested state.')
        return
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as tmp:
        pending = Path(tmp.name)
    try:
        pending.write_bytes(result)
        os.replace(pending,path)
    finally:
        pending.unlink(missing_ok=True)
    print('San Francisco geometry '+('restored.' if len(sys.argv)==3 else 'patched.'))


if __name__=='__main__':
    main()
