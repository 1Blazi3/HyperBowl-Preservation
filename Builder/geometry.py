"""Decode compressed data, read meshes and translate Arcade geometry."""
import struct,re

def lzss(src,outlen):
    win=bytearray(b' '*4096); r=0xFEE; out=bytearray(); i=0; flags=0
    n=len(src)
    while True:
        flags>>=1
        if not flags&0x100:
            if i>=n: break
            flags=src[i]|0xFF00; i+=1
        if flags&1:
            if i>=n: break
            c=src[i]; i+=1; out.append(c); win[r]=c; r=(r+1)&4095
        else:
            if i+1>=n: break
            a,b=src[i],src[i+1]; i+=2
            p=a|((b&0xF0)<<4)
            for k in range((b&15)+3):
                c=win[(p+k)&4095]; out.append(c); win[r]=c; r=(r+1)&4095
    return bytes(out)

U=lambda d,o:struct.unpack_from('<I',d,o)[0]
def parse(d,o,plus):
    """o = offset of the first count, just after the name"""
    a,b,c=struct.unpack_from('<III',d,o); o+=12
    if not(a<60000 and b<200000 and c<200000): raise ValueError
    V=UV=N=b''
    q={}
    if max(12*a,8*b,12*c)>1:
        V=d[o:o+12*a];o+=12*a
        if plus: UV=d[o:o+8*b];o+=8*b;N=d[o:o+12*c];o+=12*c
        else:
            out=[]
            for cnt in (2*b,3*c):
                tag,nb=U(d,o),U(d,o+4); lo,hi=struct.unpack_from('<ff',d,o+8); o+=16
                if nb!=2*cnt: raise ValueError(f'block {tag} {nb} {cnt}')
                q.setdefault('tags',set()).add(tag)
                v=struct.unpack_from(f'<{cnt}H',d,o); o+=nb
                out.append(struct.pack(f'<{cnt}f',*[lo+x*(hi-lo)/65535 for x in v])); q.setdefault('rng',[]).append(hi-lo)
            UV,N=out
    nf,fb=U(d,o),U(d,o+4);o+=8
    if nf>200000 or fb>len(d): raise ValueError
    F=d[o:o+fb];o+=fb; p=0;H=16 if plus else 28; faces=[]
    for i in range(nf):
        k=F[p+6] if plus else U(F,p); faces.append((F[p:p+H],F[p+H:p+H+12*k]));p+=H+12*k
    if p!=fb: raise ValueError('face size')
    return dict(n=(a,b,c),V=V,UV=UV,N=N,faces=faces,end=o,q=q)
def meshes(d,plus):
    out=[];fails=[]
    for m in re.finditer(rb'[A-Za-z_][A-Za-z0-9_\-. ]*\x00',d):
        s=m.start();n=len(m.group())-1
        if U(d,s-4)!=n: continue
        try:
            r=parse(d,m.end(),plus)
            if r['faces']: r['name']=m.group()[:-1].decode();r['at']=m.end();out.append(r)
        except Exception as e: fails.append((m.group(),str(e)[:30]))
    return out,fails

# Record categories understood by the converter. The layout maps contain
# these two enum values plus a byte count per read. All asset data is read
# from the matching local Arcade DAT at build time.
OTHER, ROOT, TREE, GROUP, OBJECT, MESH, BLOCK, BITMAP = range(8)
NORMAL, ANIMATION, REFERENCE, EXTRA_TEXTURE_BYTE = range(4)
_LAYOUT_ROW = struct.Struct('<BBI')

def convert_level(source, layout):
    """Translate the records and return the unpadded Plus DAT stream."""
    # Shared object indexes differ between the two common scene archives.
    common={198:63,202:218,740:778,745:1016}
    U=lambda b:int.from_bytes(b,'little')
    W=lambda v:struct.pack('<I',v)

    def ref(b):
        index=U(b)
        return W(index+1112-829) if index>=829 else W(common[index])

    def plane(header,corner):
        distance=struct.unpack_from('<f',header,20)[0]
        normal=struct.unpack_from('<3f',header,4)
        index=struct.unpack_from('<H',corner)[0]
        vertex=struct.unpack_from('<3f',vertices,12*index)
        recomputed=sum(a*b for a,b in zip(normal,vertex))
        return header[20:24] if abs(distance-recomputed)<.05 else struct.pack('<f',recomputed)

    R=[]
    position=0
    vertices=b''
    for kind,event,length in _LAYOUT_ROW.iter_unpack(layout):
        end=position+length
        if kind>BITMAP or event>EXTRA_TEXTURE_BYTE or not length or end>len(source):
            raise ValueError('Invalid Arcade level record map')
        R.append((kind,event,source[position:end]))
        position=end
    if any(source[position:]):
        raise ValueError('Arcade level record map leaves unread data')
    out=bytearray()
    i=0; ctx=None; xbyte=None; prev=b''
    while i<len(R):
        f,e,b=R[i]
        if f!=BLOCK: ctx=f
        if f==ROOT: out+=W(b[0]) if len(b)==1 else b
        elif e==ANIMATION:                 # animation track
            lo=struct.unpack('<3f',R[i+1][2]); hi=struct.unpack('<3f',R[i+2][2]); n=U(R[i+3][2])
            out+=b+W(n)
            for k in range(n):
                q=struct.unpack_from('<4h',R[i+4+k][2]); t=struct.unpack_from('<3H',R[i+4+k][2],8)
                w,x,y,z=[v/32767 for v in q]; d=(w*w+x*x+y*y+z*z)**.5; w,x,y,z=w/d,x/d,y/d,z/d
                m=[1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y),2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x),2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)]
                pos=[lo[c]+t[c]/32767*(hi[c]-lo[c]) for c in range(3)]
                out+=struct.pack('<12fI',*m,*pos,1)
            i+=4+n                        # now at the unused word
            n2,dur,fl=R[i+1][2],R[i+2][2],R[i+3][2][0]
            out+=n2+dur+bytes([fl>>7&1,fl>>6&1]); i+=3
        elif f==TREE: out+=W(b[0])
        elif f==GROUP: out+=bytes(24+1+4+1)+W(U(b))
        elif f==OBJECT and len(b)==1:
            has=b[0]>>7&1; x=b[0]>>6&1; out+=W(has)
            if has: xbyte=x
            else: out.append(x)
        elif f==OBJECT: out+=ref(b)
        elif e==REFERENCE: out+=ref(b)
        elif f==BLOCK:                      # compressed block: tag, size, data
            _,_,nb=R[i+1]; _,_,data=R[i+2]; i+=2
            if ctx==MESH:
                lo,hi=struct.unpack_from('<ff',data); v=struct.unpack_from(f'<{U(nb)//2}H',data,8)
                out+=struct.pack(f'<{len(v)}f',*[lo+t*(hi-lo)/65535 for t in v])
            else:
                a=U(b); n,_=struct.unpack_from('<II',data); comp=data[8]
                out+=lzss(data[a:],n) if comp else data[a:]
        elif f==BITMAP and e==EXTRA_TEXTURE_BYTE: pass
        elif f==MESH and i>3 and len(b)>=12 and len(b)%12==0 and len(R[i-3][2])==4 and 12*U(R[i-3][2])==len(b):
            vertices=b; out+=b
        elif f==MESH and i+1<len(R) and len(b)==4 and len(R[i+1][2])==4 and i+2<len(R) and len(R[i+2][2])==U(R[i+1][2])>=28:
            nf,fb=U(b),U(R[i+1][2]); F=R[i+2][2]; i+=2
            out+=W(nf)+W(fb-12*nf); p=0
            for _ in range(nf):
                k=U(F[p:p+4]); h=F[p:p+28]; c=F[p+28:p+28+12*k]; p+=28+12*k
                out+=struct.pack('<3h',*[int(v*32767) for v in struct.unpack_from('<3f',h,4)])+bytes([k,h[16]])+plane(h,c)+bytes(4)+c
            assert p==fb
        elif f==MESH and len(b)==4 and len(prev)==12 and len(R[i-2][2])==12:
            out+=b+bytes(8)
            # the flag byte follows the whole mesh
            out.append(xbyte)
        else: out+=b
        prev=b; i+=1
    return bytes(out)
