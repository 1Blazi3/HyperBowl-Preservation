r"""Extend Tokyo's three crossroads using the installed lane's own facades.

  py patch_tokyo_crossroads.py "C:\path\to\Data"
  py patch_tokyo_crossroads.py "C:\path\to\Data" original

Only append geometry to existing meshes. Keep all original faces and material
definitions in order so the additions can be removed without a backup.
"""
import argparse
import hashlib
import math
import os
from pathlib import Path
from struct import pack, unpack_from, iter_unpack
from tempfile import NamedTemporaryFile

# Mesh: vertices, UVs, faces, record bytes through radius, original radius,
# SHA-256 prefix. Inline material definitions vary in size between buildings.
BASE = {
    653: (294,564,237,127077,'b322b742','cba95b35f2455f14'),
    679: (102,138,75,8187,'e07ab442','9c87324bdcf02a25'),
    660: (8,2,6,622,'12b9bb42','ddcb14d78173b365'),
    785: (24,1,19,1823,'6fcefc42','b0fc842ba91530c3'),
    1249: (109,80,77,8521,'abd30a43','6e2d4fa5bfeff0f9'),
    1236: (48,80,44,135967,'4c1a0643','07cd6d39882834d0'),
    716: (61,214,42,49545,'d3a63243','90aba1054796d79d'),
    501: (68,121,66,20957,'12094f43','f36eb95bb73008fd'),
    534: (22,31,15,1763,'09b92f43','15789d8340230d88'),
    513: (28,43,12,23756,'c31a3d43','17ef5179db8c4769'),
    748: (195,408,155,16887,'64ee0343','e7fa012ed4303795'),
}


def require(ok, message):
    if not ok:
        raise SystemExit(message + '. Nothing changed.')


def bounds(points):
    return pack('<6f', *(f(axis) for f in (min,max) for axis in zip(*points)))


def locate(data, number):
    name = f'polyhedron-{number}'.encode()
    tag = pack('<I',len(name)) + name + b'\0'
    require(data.count(tag)==1, f'Unexpected Tokyo mesh {number}')
    return data.index(tag)+len(tag)


def extract(data, number):
    """Separate appended arrays and recover the exact input for verification."""
    start = locate(data, number)
    nv,nu,nn = unpack_from('<3I',data,start)
    uv = 12+12*nv
    normals = uv+8*nu
    faces = normals+12*nn
    require(faces<500000 and start+faces+8<len(data), 'Invalid mesh header')
    nf,size = unpack_from('<2I',data,start+faces)
    v,u,f,length,radius,digest = BASE[number]
    extra = nf-f
    if number==748:
        # The office copy shares the UV table, but has its own transformed
        # positions, normals and face planes. Its materials are all references.
        copies = 2 if extra else 1
        require((nv,nu,nn,nf)==(v*copies,u,13*copies,f*copies) and size%copies==0,
                'Unexpected office geometry')
        original_n = 13
        added = size-size//copies
    else:
        corners = nv-v
        require(0<=extra<=400 and 3*extra<=corners<=4*extra and nu-u==corners,
                f'Unexpected geometry in mesh {number}')
        original_n = nn
        added = extra*16+corners*12
    length += (nv-v)*12+(nu-u)*8+(nn-original_n)*12+added+extra*5
    record = data[start:start+length]
    end = faces+8+size
    points = record[12:12+12*v]
    require(added<=size and end<=length-28, 'Invalid face block')
    raw = (pack('<3I',v,u,original_n)+points+record[uv:uv+8*u]
           +record[normals:normals+12*original_n]
           +pack('<2I',f,size-added)+record[faces+8:end-added]
           +record[end:length-28-extra*5]+bounds(list(iter_unpack('<3f',points)))
           +bytes.fromhex(radius))
    require(hashlib.sha256(raw).hexdigest()[:16]==digest, f'Unsupported Tokyo mesh {number}')
    return start,length,raw


class Mesh:
    def __init__(self, raw):
        self.raw = raw
        self.v,self.u,self.n = unpack_from('<3I',raw)
        self.uv = 12+12*self.v
        self.normals = self.uv+8*self.u
        self.faces = self.normals+12*self.n
        self.count,self.size = unpack_from('<2I',raw,self.faces)
        self.points = list(iter_unpack('<3f',raw[12:self.uv]))
        self.coords = list(iter_unpack('<2f',raw[self.uv:self.normals]))
        self.rows = []
        p = self.faces+8
        for _ in range(self.count):
            end = p+16+12*raw[p+6]
            self.rows.append((raw[p:p+16],list(iter_unpack('<4HI',raw[p+16:end]))))
            p = end
        self.end = p
        self.added = bytearray()
        self.refs = bytearray()
        self.extra_normals = bytearray()

    def add(self, header, points, coords, colours, material):
        face = bytearray(header)
        normal = unpack_from('<3h',face)
        distance = sum(a*b for a,b in zip(normal,points[0]))/32767
        face[8:12] = pack('<f',distance)
        for point,uv,colour in zip(points,coords,colours):
            face += pack('<4HI',len(self.points),len(self.coords),65535,0,colour)
            self.points.append(point)
            self.coords.append(uv)
        self.added += face
        self.refs += pack('<BI',1,material)

    def finish(self):
        require(len(self.points)<=1575, 'Too many vertices')
        radius = max(math.hypot(*p) for p in self.points)
        return (pack('<3I',len(self.points),len(self.coords),self.n+len(self.extra_normals)//12)
                +b''.join(pack('<3f',*p) for p in self.points)
                +b''.join(pack('<2f',*uv) for uv in self.coords)
                +self.raw[self.normals:self.faces]+self.extra_normals
                +pack('<2I',self.count+len(self.refs)//5,self.size+len(self.added))
                +self.raw[self.faces+8:self.end]+self.added
                +self.raw[self.end:-28]+self.refs+bounds(self.points)+pack('<f',radius))


def extend(meshes):
    def panel(target, donor, row, material, left, right, z, slope=0, height=None):
        # Use the donor's corner order, UV orientation and baked vertex colours.
        source = meshes[donor]
        header,corners = source.rows[row]
        vertices = [source.points[c[0]] for c in corners]
        # Trim intermediate points on the original window surrounds.
        if len(vertices)>4:
            xs,ys,_ = zip(*vertices)
            corners = [min(corners,key=lambda c: math.dist(source.points[c[0]][:2],xy))
                       for xy in ((min(xs),min(ys)),(min(xs),max(ys)),
                                  (max(xs),max(ys)),(max(xs),min(ys)))]
            vertices = [source.points[c[0]] for c in corners]
            header = header[:6]+bytes([4])+header[7:]
        mid = sum(x for x,y,t in vertices)/4
        low,high = (f(y for x,y,t in vertices) for f in (min,max))
        bottom,top = height or (round(low,3),round(high,3))
        # Adjacent clock-building mouldings differ by a millimetre.
        if donor==653 and row==115:
            top = 4.095
        points = []
        for x,y,t in vertices:
            px = left if x<mid else right
            py = bottom if y<(low+high)/2 else top
            points.append((px,py,z+(px-left)*slope))
        scale = 32767/math.hypot(1,slope)
        header = pack('<3h',round(-slope*scale),0,round(scale))+header[6:]
        meshes[target].add(header,points,[source.coords[c[1]] for c in corners],
                           [c[4] for c in corners],material)

    # First crossing. Place a shopfront and five storeys just in front of
    # the dark wall. All referenced materials are loaded before this mesh.
    for k in range(5):
        right = -12.797-14*k
        left = right-14
        panel(679,716,34,1384,left,right,-80.37,height=(0.39,1.717))
        panel(679,716,6,1138,left,right,-80.37)
        # Fit the five rows and cornice to the original wall's roofline.
        roof = max(y for x,y,z in meshes[679].points[:meshes[679].v])
        step = (roof-0.38-2.127)/5
        for floor,row in enumerate((14,15,20,21,26)):
            panel(679,716,row,1363,left,right,-80.37,
                  height=(2.127+floor*step,2.127+(floor+1)*step))
        panel(679,716,6,1138,left,right,-80.37,height=(roof-0.38,roof))

    # Face the black arch above the subway with the adjacent stone band
    # and window row. The subway signs stand in front, towards negative X.
    clock = meshes[653]
    for row,mat,lo,hi in ((147,1306,2.463,3.021),(116,1396,3.021,4.099)):
        header,cs = clock.rows[row]
        points = []
        for vi,*_ in cs:
            _,y,z = clock.points[vi]
            points.append((8.46,lo if y<(lo+hi)/2 else hi,
                           -89.155 if z < -85.6 else -87.407))
        clock.add(header,points,[clock.coords[t[1]] for t in cs],[t[4] for t in cs],mat)

    # Finish the exposed jamb at the left edge of the subway window.
    # The outside looks towards -X, the inside of the recess towards +Z.
    for low,high,mat in ((0.327,3.021,1306),(3.021,4.099,1402)):
        points = [(8.46,low,-89.369),(8.46,high,-89.369),
                  (8.46,high,-89.155),(8.46,low,-89.155)]
        clock.add(clock.rows[121][0],points,[(0,0),(0,1),(1,1),(1,0)],
                  [0xffffffff]*4,mat)
    panel(653,653,123,1400,8.46,8.625,-89.15,height=(0.327,2.464))

    # Continue the clock building in pairs of window bays with stone piers.
    for k in range(11):
        x = 17.265+6.132*k
        for row,mat in ((160,1398),(140,1306),(149,1306),(137,1306)):
            panel(660,653,row,mat,x,x+6.132,-81.39)
        # Match the projecting cornice and its shadowed underside.
        left = 17.25652+6.132*k
        right = left+6.132
        panel(660,653,232,1404,left,right,-81.2583)
        lip = [(left,12.178,-81.39),(left,12.178,-81.2583),
               (right,12.178,-81.2583),(right,12.178,-81.39)]
        meshes[660].add(pack('<3hBBfI',0,-32767,0,4,0,0,0),lip,
                        [(0.1,0.9)]*4,[0xffffffff]*4,1146)
        for a in (x,x+3.066):
            for row,mat in ((115,1396),(113,1394),(98,1394)):
                panel(660,653,row,mat,a,a+2.129,-81.39)
            for row,mat in ((215,1402),(206,1400),(200,1400)):
                panel(660,653,row,mat,a+2.129,a+3.066,-81.39)

    # Continue the original ground-floor stone pillars across the orange
    # display windows, including the first two bays on the original facade.
    for k in range(-2,22):
        centre = 17.265+3.066*k+2.598
        panel(660,653,123,1306,centre-0.30,centre+0.30,-81.34)

    # Middle crossing. Carry the brickwork outwards and replace the blank
    # white shop windows with the illuminated pair beside them.
    for k in range(6):
        x = -21.098-10.281*k
        for row,mat in ((29,1660),(16,1660),(35,1113),(42,1662)):
            panel(1236,1236,row,mat,x-10.281,x,-120.612)
    # Repeat the illuminated vertical window stack from the recessed corner.
    for k in range(7):
        centre = -16.0-10.281*k
        panel(1236,1236,34,1583,centre-0.635,centre+0.635,-120.56)
    for k in range(22):
        x = -13.214-3.14*k
        for row,mat in ((5,1370),(6,1370),(35,1127),(42,1127)):
            panel(1249,1249,row,mat,x-3.14,x,-119.93)
    # Alternate stone offices and blue glass blocks. The first office
    # covers the stock blank wall; vary the roofline further down the street.
    for k in range(5):
        x = 13.685+14*k
        if k%2==0:
            for row in (34,6,14,15,20,21,26,27,32,39):
                mat = {34:1384,6:1138,39:1523}.get(row,1363)
                panel(785,716,row,mat,x,x+14,-120.94)
        else:
            for bay in range(3):
                a = x+14*bay/3
                for row in (0,1,11,12,2,3,136,139,142,145,148,151,154):
                    mat = 1373 if row<6 else 1365 if row<13 else 1375
                    panel(785,748,row,mat,a,a+14/3,-120.94)

    # Close the missing shop bay under the last office's overhang.
    # A short grey return separates the two buildings. The existing
    # shop texture contains five repeats, so sample just one pane here.
    # Match the adjoining grey pier's texture coordinates and orientation.
    panel(716,716,0,1138,-25.862,-25.45,-159.702)
    office = meshes[716]
    panel(716,716,34,1384,-25.45,-24.395,-159.702)
    for k in range(-4,0):
        u,v = office.coords[k]
        office.coords[k] = (u,1.0 if v>0 else 0.0)

    # Use the complete recessed-window office beside Sony. Rotate it a
    # quarter turn so its long wall follows the cross street and its short
    # wall faces Sony. The original upper window strip ends at X = -23.5.
    block = meshes[748]
    # Align the rear wall with Sony, clear of the crossing and its pavement.
    rear = max(x for x,y,z in block.points)
    edge = max(z for x,y,z in block.points)
    block.points.extend([(z-edge-23.5,y,rear-x-141.13) for x,y,z in block.points])
    for x,y,z in iter_unpack('<3f',block.raw[block.normals:block.faces]):
        block.extra_normals += pack('<3f',z,y,-x)
    for header,corners in block.rows:
        x,y,z = unpack_from('<3h',header)
        normal = (z,y,-x)
        point = block.points[block.v+corners[0][0]]
        dist = sum(a*b for a,b in zip(normal,point))/32767
        block.added += pack('<3h',*normal)+header[6:8]+pack('<f',dist)+header[12:]
        for vi,ui,ni,flags,colour in corners:
            if ni!=65535:
                ni += block.n
            block.added += pack('<4HI',vi+block.v,ui,ni,flags,colour)
    block.refs += block.raw[block.end:-28]

    # Low shops and two upper floors leave the tower visible above them.
    # Recess the glass to the same depth as the divider. Close the
    # underside of the overhang back to the original office soffit.
    soffit = [(-25.862,1.717,-159.033),(-81.914,1.717,-159.033),
              (-81.914,1.717,-159.702),(-24.395,1.717,-159.702)]
    office.add(pack('<3hBBfI',0,-32767,0,4,0,0,0),soffit[::-1],
               [(0.55,0.222),(0.448,0.117),(0.444,0.123),(0.534,0.216)][::-1],
               [0xffffffff]*4,1138)
    for k in range(12):
        right = -25.862-4.671*k
        left = right-4.671
        panel(716,716,34,1384,left,right,-159.702)
        panel(716,716,6,1138,left,right,-159.033)
        panel(716,748,0,1373,left,right,-159.033,height=(2.127,2.987))
        panel(716,716,6,1138,left,right,-159.033,height=(2.987,3.237))
        panel(716,748,1,1373,left,right,-159.033,height=(3.237,4.097))
        panel(716,716,6,1138,left,right,-159.033,height=(4.097,4.42))

    # Keep one office behind the low shops and leave a gap for the tower.
    # Wrap each floor around both ends so it also reads from the approach.
    def floor_band(left,right,z,low,high,donor,row,mat,depth=4.5):
        panel(716,donor,row,mat,left,right,z,height=(low,high))
        source = meshes[donor]
        header,corners = source.rows[row]
        min_x = min(source.points[t[0]][0] for t in corners)
        min_y = min(source.points[t[0]][1] for t in corners)
        for x,side in ((left,-1),(right,1)):
            points,uv,colours = [],[],[]
            for vi,ui,_,_,_ in corners:
                vx,vy,_ = source.points[vi]
                at_back = (vx>min_x+0.01)==(side>0)
                points.append((x,low if vy<min_y+0.01 else high,z-depth if at_back else z))
                u,v = source.coords[ui]
                if donor==716 and mat in (1363,1523):
                    u = round(u/3)
                uv.append((u,v))
                colours.append(0xffaaaaaa)
            office.add(pack('<3h',side*32767,0,0)+header[6:],points,uv,colours,mat)

    for row in (34,6,14,15,20,21,26,27,32,39):
        heights = [office.points[t[0]][1] for t in office.rows[row][1]]
        floor_band(-62.5,-51.5,-165.5,min(heights),max(heights),
                   716,row,{34:1384,6:1138,39:1523}.get(row,1363))
    # Turn both static frontages parallel to the cross street at their ends.
    for k in range(9):
        x = 31.48787+8.158*k
        for row,mat in ((30,1262),(33,1262),(44,1262),(53,1264),(58,1264),(64,1266)):
            # The foot of the original ground floor is slightly inset.
            left = 31.44193 if k==0 and row==64 else x
            panel(501,501,row,mat,left,x+8.158,-171.96742)
    shop_z = -163.38908
    for k in range(5):
        x = 26.78482+16.714*k
        for row,mat in ((13,1308),(1,1295)):
            panel(534,534,row,mat,x,x+16.714,shop_z)

    # The highway vehicles reach X=62.2. Follow their route until the
    # near rail reaches X=66, then turn the empty span parallel to the road.
    bridge = meshes[513]
    a,b,_,near = (bridge.points[c[0]] for c in bridge.rows[0][1])
    dx,dz = a[0]-b[0],a[2]-b[2]
    split = (66-near[0])/dx
    for tail in (False,True):
        for j,(header,corners) in enumerate(bridge.rows):
            # The fascia hides the underside. Avoid depth conflicts where
            # the dark horizontal face would intersect its front edge.
            if j==0:
                continue
            points,coords = [],[]
            for vi,ui,*_ in corners:
                x,y,z = bridge.points[vi]
                t = round(2*((x-b[0])*dx+(z-b[2])*dz)/(dx*dx+dz*dz))/2
                start,end = (split,1.35) if tail else (0,split)
                along = start+t*(end-start)
                points.append((x+dx*(1+along-t),y,z+dz*(1+min(along,split)-t)))
                u,v = bridge.coords[ui]
                if j>=3:
                    u += (along-t)*62.17075
                elif j in (1,2):
                    v += (along-t)*(9 if j==1 else -9)
                coords.append((u,v))
            if tail and j in (3,4,6,8,9,10,11):
                nz = 32767 if unpack_from('<h',header,4)[0]>0 else -32767
                header = pack('<3h',0,0,nz)+header[6:]
            bridge.add(header,points,coords,[c[4] for c in corners],
                       1139 if j in (1,2) else 1292)
            if j==9:
                # The bridge emerges from the shopfront before the original
                # span ends. Cover that section too, with room for low views.
                edge = points[:2]
                if not tail:
                    x,y,z = edge[1]
                    edge[1] = (x+(shop_z-z)*dx/dz,y,shop_z)
                for i in (1,0):
                    x,y,z = edge[i]
                    drop = 0.16 + 0.05*(z-shop_z)
                    edge.append((x,y-drop,z))
                uv = [coords[i] for i in (0,1,1,0)]
                colours = [corners[i][4] for i in (0,1,1,0)]
                normal = (0,0,32767) if tail else (-11516,0,30676)
                face = pack('<3hB',*normal,len(edge))+header[7:]
                bridge.add(face,edge,uv,colours,1292)


def patch(data, restore=False):
    require(len(data)==12000000, 'Unexpected level6.dat size')
    records = {i:extract(data,i) for i in BASE}
    meshes = {i:Mesh(r[2]) for i,r in records.items()}
    extend(meshes)
    result = bytearray(data)
    for i in sorted(BASE,key=lambda i:records[i][0],reverse=True):
        start,length,raw = records[i]
        edited = meshes[i].finish()
        existing = data[start:start+length]
        require(existing in (raw,edited),
                f'Unrecognised edits to mesh {i}')
        result[start:start+length] = raw if restore else edited
    require(not any(result[len(data):]), 'Not enough free Tokyo padding')
    return bytes(result[:len(data)]).ljust(len(data),b'\0')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data',type=Path)
    parser.add_argument('mode',nargs='?',choices=['original'])
    args = parser.parse_args()
    path = args.data/'level6.dat'
    source = path.read_bytes()
    result = patch(source,bool(args.mode))
    if result!=source:
        with NamedTemporaryFile(dir=path.parent,delete=False) as tmp:
            temp = Path(tmp.name)
            tmp.write(result)
        try:
            require(path.read_bytes()==source,'Tokyo changed during patching')
            os.replace(temp,path)
        finally:
            temp.unlink(missing_ok=True)
    print('Tokyo crossroads:', 'original' if args.mode else 'extended')


if __name__=='__main__':
    main()

