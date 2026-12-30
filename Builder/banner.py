"""Finish the player's exposed left end using the stock right-hand profile."""
import hashlib
import struct
from geometry import parse

def finish_banner(data):
    start = data.index(b'polyhedron-1104\0',data.index(b'name_wing_v1v1_pc\0')) + 16
    mesh = parse(data,start,True)
    end = mesh['end']
    if hashlib.sha256(data[start:end]).hexdigest() != '8832d67d927f51403462c3118ed3a6a1260788a6ebe1882ddc4e21238aa95dfa':
        raise ValueError('Unexpected player banner')
    v = list(struct.iter_unpack('<3f',mesh['V']))
    uv = list(struct.iter_unpack('<2f',mesh['UV']))
    normals = list(struct.iter_unpack('<3f',mesh['N']))
    def reflected(p):
        return (v[4][0]+v[14][0]-p[0],p[1],p[2])
    # Outer top, shoulder, bottom, then the inset rim in the same order.
    right = [v[i] for i in (4,0,3,12,9,10)]
    vertices = right + list(map(reflected,right)) + [v[5],v[2],reflected(v[2]),v[1]]
    n = [normals[i] for i in (5,3,2,12,10,9)]
    n += [(-x,y,z) for x,y,z in n] + [normals[4],normals[1],normals[0]]
    # Keep the original front texture continuous across the face.
    for i in (9,10,11):
        x,y,_ = vertices[i]
        u = (x-v[13][0])/(v[12][0]-v[13][0])
        t = (v[13][1]-y)/(v[13][1]-v[11][1])
        uv.append(tuple(uv[16][k]+u*(uv[17][k]-uv[16][k])+t*(uv[19][k]-uv[16][k]) for k in range(2)))
    # Compact unused texture slots so the restored walls fit the stock size.
    used = {0:0,18:1}
    faces = []
    def face(source,indices,tex,mirror=False):
        header,_ = mesh['faces'][source]
        x,y,z = struct.unpack_from('<3h',header)
        if mirror:x=-x
        dist = sum(a*b for a,b in zip((x,y,z),vertices[indices[0]]))/32767
        row = struct.pack('<3hHf',x,y,z,len(indices),dist)+header[12:]
        for i,j in zip(indices,tex,strict=True):
            normal = {14:13,15:14}.get(i,i)
            row += struct.pack('<HHH',i,used.setdefault(j,len(used)),normal)+b'\xff'*6
        faces.append(row)
    edge = [3,4,5,11,10,9]
    tex = [17,22,23,26,25,24]
    # Keep 13 faces. Each consumes a material record after the face block.
    # Split each horizontal strip so straight ends also stay non-degenerate.
    for ids in ((0,1,5),(1,4,5),(1,2,4),(2,3,4)):
        face(0,[edge[j] for j in ids],[tex[j] for j in ids])
    face(11,[9,6,0,3],[20,21,14,15])
    face(12,[2,8,11,5],[10,11,12,13])
    for source,indices,coords in [(9,[1,2,5,4],[6,7,8,9]),(10,[0,1,4,3],[14,6,9,15])]:
        face(source,indices,coords)
        face(source,[i+6 for i in indices[::-1]],coords[::-1],True)
    face(6,[13,14,8,2],[2,5,5,2])
    # Stock vertical and sloping walls behind the right bevel.
    face(7,[12,15,1,0],[3,1,1,3])
    face(8,[15,13,2,1],[1,2,2,1])
    uv = [uv[i] for i in used]
    def pack(rows):
        return b''.join(struct.pack('<'+'f'*len(row),*row) for row in rows)
    body = b''.join(faces)
    out = struct.pack('<III',len(vertices),len(uv),len(n))+pack(vertices)+pack(uv)+pack(n)
    out += struct.pack('<II',len(faces),len(body))+body
    if len(out)!=end-start:raise ValueError('Banner length changed')
    if len(faces)!=len(mesh['faces']):raise ValueError('Banner material count changed')
    refs = data.index(b'n_chrome_name\0',end)+0x50
    if data[refs:refs+60]!=b'\x01\xca\x00\x00\x00'*12 or data[refs+101:refs+113]!=b'name_wing_a\0':
        raise ValueError('Unexpected banner material table')
    data[start:end]=out
