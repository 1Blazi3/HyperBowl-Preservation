r"""Tokyo bridge, tunnel, crossings, metro entrances and shop windows.

  py patch_tokyo_geometry.py "C:\path\to\Data"
  py patch_tokyo_geometry.py "C:\path\to\Data" original

Only level6.dat changes. Apply or restore independently of the other Tokyo patches.
"""
import hashlib
import math
import re
import os
from pathlib import Path
import struct
import sys
import tempfile


# Face table offset, original count, selected quads, inline material sizes,
# original length through material references and SHA-256.
ROAD = range(59, 113)
# Split the inner walls and tops of both bridge kerbs for projected shadows.
# Leave the short end caps intact.
KERBS = (*range(113, 135), *range(139, 188), *range(192, 229))

MESHES = {
    179: (12588, 229, (*ROAD, *KERBS),
          {0:151, 59:174955, 113:11111, 131:11114}, 225836,
          "411268e1fc7a4a4c376aeed4c50ede47869cf71c9788b57cd2755b23a223ed65"),
    455: (2696, 31, range(11, 26),
          {11:22035, 21:22035, 26:22026}, 70939,
          "32c0fd36d2e717f27f8bc8a05f399f965effb276c51fb9b516f88734e6906a92"),
}

# The first entrance defines four materials inline. The other five reuse them.
METRO = [i for i in range(72) if i not in
         (2,3,5,6,7,8,9,10,11,44,45,46,47,48,52,53,56,59)]
for number,digest in zip(range(1663,1724,12), (
        "2dcf70f870ca3118","138fa0755478a3b7","bb6ee1aae30ba136",
        "15f1a24fa2d6d612","9121cfc169514f6e","08cd61f299322830")):
    extra = {12:5651,48:22034,60:22035,65:22031} if number==1663 else {}
    MESHES[number] = (2264,72,METRO,extra,7528+sum(extra.values()),digest)

# Non-white road colours, keyed by position index. Keep the tunnel fade.
COLOURS = {
    68:0, 67:0, 285:0, 303:0, 235:0, 236:0, 78:0xffff00, 274:0xff8000,
    29:0x8dbf5b, 134:0x99ffff, 62:0x004c99, 162:0xff99cc, 84:0x8dbf5b,
    186:0x99ffff, 187:0xcc99ff, 106:0x734d99, 197:0x99ffff, 117:0x8dbf5b,
    139:0x734d99, 209:0x99ffff, 145:0x8dbf5b, 213:0xffff99,
    289:0xff6666, 292:0x99ffff, 319:0xff6666, 316:0x99ffff,
}


def check(ok):
    if not ok:
        raise ValueError("Unexpected Tokyo geometry. Nothing changed.")


def locate(data, number):
    tag = f"polyhedron-{number}".encode() + b"\0"
    check(data.count(tag) == 1)
    return data.index(tag) + len(tag)


def blend(samples):
    return 0xff000000 | sum(round(sum(((c >> shift) & 255)*weight
                                     for c,weight in samples)) << shift
                            for shift in (0,8,16))


def light_road(raw, faces, undo):
    # Filter along each edge and the centre line independently. Every
    # shared corner gets the same colour on both halves of the carriageway.
    columns = {}
    for face in faces:
        for pos in range(16,64,12):
            v = struct.unpack_from("<H",face,pos)[0]
            x,_,z = struct.unpack_from("<3f",raw,12+12*v)
            columns.setdefault(round(x,1),{})[v] = z
    colours = {v:0xff000000 | COLOURS.get(v,0xffffff) for col in columns.values() for v in col}
    if not undo:
        stock = colours.copy()
        for col in columns.values():
            line = sorted(col,key=col.get)
            for a,b,c in zip(line,line[1:],line[2:]):
                if -125 < col[b] < -9:
                    colours[b] = blend([(stock[a],.20),(stock[b],.60),(stock[c],.20)])
    for face in faces:
        for pos in range(16,64,12):
            v = struct.unpack_from("<H",face,pos)[0]
            struct.pack_into("<I",face,pos+8,colours[v])


def dither(material, undo):
    # Fixed, zero-mean pairs of grey offsets. The road texture is 128x256
    # followed by its mip levels. Leave alpha and the smallest levels alone.
    p = 58
    state = 179
    for width,amount in ((128,2),(64,1),(32,1)):
        for _ in range(width*width):
            state = (1664525*state + 1013904223) & 0xffffffff
            delta = ((state >> 16) % (2*amount+1) - amount) * (-1 if undo else 1)
            for channel in range(3):
                material[p+channel] += delta
                material[p+4+channel] -= delta
            p += 8


def rebuild(raw, number, undo):
    start,count,selected,extra,_,_ = MESHES[number]
    n,size = struct.unpack_from("<II",raw,start)
    check(n == count + (len(selected) if undo else 0))
    p = start+8
    mat = p+size
    faces,materials = [],[]
    for i in range(count):
        length = 16+12*raw[p+6]
        face = bytearray(raw[p:p+length])
        p += length
        end = mat+5+extra.get(i,0)
        ref = bytearray(raw[mat:end])
        check(ref[0]==1)
        mat = end
        if undo and i in selected:
            check(length==52 and raw[p:p+40]==face[:28]+face[40:52])
            check(raw[mat:mat+5]==ref[:5])
            face[6] = 4
            face.extend(raw[p+40:p+52])
            mat += 5
            p += 52
        faces.append(face)
        materials.append(ref)
    check(p==start+8+size and mat==len(raw))
    if number==179:
        light_road(raw,[faces[i] for i in ROAD],undo)
        dither(materials[59],undo)
    if not undo:
        # Preserve winding, planes, normals and UVs. Duplicate just the
        # reference when the first triangle defines an inline texture.
        for i in reversed(selected):
            face = faces[i]
            check(face[6]==4)
            face[6] = 3
            faces[i:i+1] = [face[:52],face[:28]+face[40:64]]
            materials.insert(i+1,materials[i][:5])
    body = b"".join(faces)
    return raw[:start]+struct.pack("<II",len(faces),len(body))+body+b"".join(materials)


def crossings(data, restore):
    # Two road panels meet one crossing edge. Match the extra centre
    # vertex to the lighting interpolated between the crossing corners.
    # Other approaches already agree and keep their original colours.
    o = locate(data,573)
    nv,nu,nn = struct.unpack_from("<3I",data,o)
    p = o+12+12*nv+8*nu+12*nn
    check(struct.unpack_from("<I",data,p)[0]==1410)
    p += 8
    joins = {471:(302,281,0xffff6b6b), 451:(261,262,0xffff0000),
             483:(176,155,0xffffffff), 487:(158,179,0xffffffff),
             457:(135,136,0xffffffff)}
    def point(v):
        return struct.unpack_from("<3f",data,o+12+12*v)
    ends = {}
    hits = set()
    # The central asphalt is a 2x2 grid. Its five internal samples must
    # continue the gradients from the four surrounding crossings.
    middle = {455:(0xffffffff,(177,178)),456:(0xffffffff,(156,157)),
              484:(0xffffffff,(177,156)),486:(0xffffffff,(178,157)),
              485:(0xff99ccff,(177,178,156,157))}
    # The road midpoint sits above the long crossing edge. Keep one
    # float step of clearance so the narrow filler retains its winding.
    fraction = (point(471)[2]-point(302)[2])/(point(281)[2]-point(302)[2])
    y = point(302)[1]+fraction*(point(281)[1]-point(302)[1])+2**-18
    at = o+12+12*471+4
    check(data[at:at+4] in (struct.pack('<f',point(302)[1]),struct.pack('<f',y)))
    struct.pack_into('<f',data,at,point(302)[1] if restore else y)
    for i in range(660):
        n = data[p+6]
        for offset in range(p+16,p+16+12*n,12):
            v,colour = struct.unpack_from("<H6xI",data,offset)
            if 182<=i<=189:
                ends[v] = colour
            if 341<=i<=344 and v in middle:
                old,indices = middle[v]
                target = blend([(ends[k],1/len(indices)) for k in indices])
                check(colour in (old,target))
                struct.pack_into("<I",data,offset+8,old if restore else target)
            if i in (207,210,214,217,224,233,242,243,252,253,659) and v in joins:
                a,b,stock = joins[v]
                line = [y-x for x,y in zip(point(a),point(b))]
                t = sum((y-x)*z for x,y,z in zip(point(a),point(v),line))/sum(z*z for z in line)
                check(.49<t<.51)
                target = blend([(ends[a],1-t),(ends[b],t)])
                check(colour in (stock,target))
                struct.pack_into("<I",data,offset+8,stock if restore else target)
                hits.add((i,v))
        p += 16+12*n
    check(len(hits)==11)


def bridge_shadows(data,restore):
    # Each animated vehicle carries a separate flat shadow. Raise only
    # that plane in local space, leaving wheels and collision untouched.
    start = data.index(b'k_tokyo_car_bridge_e_3\0')
    end = data.index(b'k_tokyo_car_z\0',start)
    matches = list(re.finditer(rb'polyhedron-(3203|3207|3541|3694)\0',data[start:end]))
    check(len(matches)==12)
    for hit in matches:
        o = start+hit.end()
        height = .045 if hit[1]==b'3694' else .022
        nv,nu,nn = struct.unpack_from('<III',data,o)
        check((nv,nu)==(8,1) and nn in (2,3))
        face = o+12+96+8+12*nn+8
        check(struct.unpack_from('<II',data,face-8)==(6,384))
        def edit(at,old,new):
            check(data[at:at+4] in (struct.pack('<f',old),struct.pack('<f',new)))
            struct.pack_into('<f',data,at,old if restore else new)
        for j in range(8):
            edit(o+16+12*j,0,height)
        for j in range(6):
            sign = -1.0 if j==4 else 1.0
            edit(face+64*j+8,sign*0.0,sign*height)
        bounds = face+384+30
        edit(bounds+4,0,height)
        edit(bounds+16,0,height)
        radius = {b'3203':1.6392271518707275,b'3694':3.5988237857818604}.get(hit[1],1.515897512435913)
        edit(bounds+24,radius,math.hypot(radius,height))


# Split the bent lintel and sill along the existing window corners.
WINDOWS = {
    39: ('db7fed05cc00090086a405c100000000','e64b5281ac5d87cd',
         [(0,1,2),(0,2,3),(3,4,5),(3,5,6),(3,6,7),(3,7,8),(3,8,0)]),
    46: ('fe7f0000cb000e0043c807c100000000','dd6e4d04ed1f29cf',
         [(0,1,2),(0,2,3),(0,3,4),(0,4,13),(13,4,5),(13,5,12),
          (12,5,6),(12,6,11),(11,6,7),(11,7,10),(10,7,8),(10,8,9)])
}


def windows(data,restore):
    o = locate(data,1249)
    nv,nu,nn = struct.unpack_from('<III',data,o)
    start = o+12+12*nv+8*nu+12*nn
    count,size = struct.unpack_from('<II',data,start)
    base = {109:77,461:165}.get(nv)
    check(base is not None and count in (base,base+17))
    fixed = count!=base
    pos = start+8
    mat = pos+size
    faces,refs = [],[]
    for j in range(base):
        if j not in WINDOWS:
            stop = pos+16+12*data[pos+6]
            faces.append(data[pos:stop])
            refs.append(data[mat:mat+5])
            pos,mat = stop,mat+5
            continue
        header,digest,triangles = WINDOWS[j]
        header = bytes.fromhex(header)
        ref = data[mat:mat+5]
        check(ref==struct.pack('<BI',1,1127))
        corners = [None]*header[6]
        if fixed:
            for k,indices in enumerate(triangles):
                for r,index in enumerate(indices):
                    at = pos+52*k+16+12*r
                    corners[index] = data[at:at+12]
        else:
            corners = [data[pos+16+12*k:pos+28+12*k] for k in range(header[6])]
        stock = header+b''.join(corners)
        check(hashlib.sha256(stock).hexdigest().startswith(digest))
        parts = []
        for indices in triangles:
            points = [struct.unpack_from('<3f',data,o+12+12*struct.unpack_from('<H',corners[k])[0])
                      for k in indices]
            a,b = [[x-y for x,y in zip(t,points[0])] for t in points[1:]]
            normal = [b[k-2]*a[k-1]-b[k-1]*a[k-2] for k in range(3)]
            normal = [x/math.hypot(*normal) for x in normal]
            check(normal[0]>.9)
            distance = sum(x*y for x,y in zip(normal,points[0]))
            plane = struct.pack('<3hBBf',*(round(x*32767) for x in normal),3,0,distance)
            parts.append(plane+header[12:]+b''.join(corners[k] for k in indices))
        current = b''.join(parts) if fixed else stock
        check(data[pos:pos+len(current)]==current)
        pos += len(current)
        mat += 5*(len(parts) if fixed else 1)
        chosen = [stock] if restore else parts
        faces.extend(chosen)
        refs.extend([ref]*len(chosen))
    check(pos==start+8+size)
    body = b''.join(faces)
    data[start:mat] = struct.pack('<II',len(faces),len(body))+body+b''.join(refs)


def patch(source, restore=False):
    check(len(source)==12000000)
    data = bytearray(source)
    crossings(data,restore)
    windows(data,restore)
    bridge_shadows(data,restore)
    for number,(start,count,selected,_,length,digest) in MESHES.items():
        o = locate(data,number)
        split = struct.unpack_from("<I",data,o+start)[0] != count
        end = o+length+(45*len(selected) if split else 0)
        block = bytes(data[o:end])
        stock = rebuild(block,number,True) if split else block
        check(hashlib.sha256(stock).hexdigest().startswith(digest))
        edited = rebuild(stock,number,False)
        check(not split or block==edited)
        data[o:end] = stock if restore else edited
    check(not any(data[len(source):]))
    return bytes(data[:len(source)]).ljust(len(source),b"\0")


if __name__=="__main__":
    if len(sys.argv)!=2 and not (len(sys.argv)==3 and sys.argv[2].lower()=="original"):
        sys.exit(__doc__)
    path = Path(sys.argv[1])/"level6.dat"
    source = path.read_bytes()
    restore = len(sys.argv)==3
    result = patch(source,restore)
    check(patch(result,restore)==result and patch(result,True)==patch(source,True))
    if source!=result:
        with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as tmp:
            name = Path(tmp.name)
            tmp.write(result)
        try:
            check(path.read_bytes()==source)
            os.replace(name,path)
        finally:
            name.unlink(missing_ok=True)
    print("Tokyo geometry restored." if restore else "Tokyo geometry patched.")
