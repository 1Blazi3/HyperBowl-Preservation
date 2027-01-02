r"""Extend Tokyo's three crossroads using the installed lane's own facades.

  py patch_tokyo_crossroads.py "C:\path\to\Data"
  py patch_tokyo_crossroads.py "C:\path\to\Data" original

The elevated highway follows the final shop wall. Its six highway GAFs
follow the deck. The right turns extend beyond the visible road without
adding vehicles or changing the number of animation keys.
Keep the original face and material order. The extensions and office
window alignment can be restored without a backup. Keep the geometry
script in Patches/Fixes to preserve its window fix when active.
"""
import argparse
import base64
import re
import zlib
import hashlib
import math
import tempfile
from pathlib import Path
from struct import pack, unpack_from, iter_unpack
import runpy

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


def office_edge(record, restore=False):
    """End the left office on the grey mullion without moving the shops."""
    nv,nu,nn = unpack_from('<3I',record)
    uv = 12+12*nv
    pos = uv+8*nu+12*nn+8
    # Two unused UV slots keep the other walls' shared coordinates intact.
    stock = bytes.fromhex('ce604e3fe48c633eddec5c3fe48c633e')
    # Both the window and roof textures have grey columns 119 to 121.
    u = 2+121.5/128
    trimmed = b''.join(pack('<f',u)+record[uv+8*i+4:uv+8*i+8] for i in (76,77))
    current = record[uv+8:uv+24]
    require(current in (stock,trimmed), 'Unexpected office UVs')
    result = bytearray(record)
    result[uv+8:uv+24] = stock if restore else trimmed
    rows = {14:76,15:87,20:87,21:111,26:76,27:153,32:153,36:153,39:153}
    for row in range(40):
        if row in rows:
            for j in (0,1):
                at = pos+16+12*(1+j)+2
                original = rows[row]+j
                expected = original if current==stock else 1+j
                require(unpack_from('<H',record,at)[0]==expected, 'Unexpected office edge')
                result[at:at+2] = pack('<H',original if restore else 1+j)
        pos += 16+12*record[pos+6]
    return bytes(result)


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
    if number==513 and extra:
        points = BRIDGE_POINTS
    raw = (pack('<3I',v,u,original_n)+points+record[uv:uv+8*u]
           +record[normals:normals+12*original_n]
           +pack('<2I',f,size-added)+record[faces+8:end-added]
           +record[end:length-28-extra*5]+bounds(list(iter_unpack('<3f',points)))
           +bytes.fromhex(radius))
    if number==716:
        raw = office_edge(raw, restore=True)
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

    # Sweep the exact right-hand profile along the street. The ledges
    # project beyond the windows, so each needs a top and an underside.
    wall = meshes[660]
    def shifted(vertex, offset):
        x,y,z = clock.points[vertex]
        return x+offset,y,z

    for k in range(11):
        left, right = 6.132*k, 6.132*(k+1)
        for row,lower,upper,mat in (
            (160,5,10,1398), (73,10,158,1146), (140,158,157,1306),
            (74,157,19,1146), (96,29,133,1146), (149,133,132,1306),
            (81,132,39,1146), (24,69,250,1146), (232,250,249,1404)
        ):
            header,cs = clock.rows[row]
            points = [shifted(lower,right), shifted(lower,left),
                      shifted(upper,left), shifted(upper,right)]
            if mat==1146:
                header = header[:6]+bytes([4])+header[7:]
                uv = [(0.1,0.9)]*4
            else:
                # Start the texture at the lower right corner of the band.
                first = next(j for j,t in enumerate(cs) if t[0]==lower)
                cs = cs[first:]+cs[:first]
                uv = [clock.coords[t[1]] for t in cs]
            wall.add(header,points,uv,[0xffffffff]*4,mat)

    # Repeat the final bay, retaining the two window depths. Snap the
    # outer corners to the same profile as the stone bands above and below.
    for k in range(22):
        bay = {}
        for edge,start,split in ((19,48,28),(29,38,18),(39,172,189),
                                 (49,166,188),(59,170,187),(69,171,186)):
            for vertex,offset in ((start,0),(split,2.129),(edge,3.066)):
                bay[vertex] = shifted(edge,3.066*k+offset)
        for row,mat in ((115,1396),(215,1402),(113,1394),(206,1400),
                        (137,1306),(138,1306),(98,1394),(200,1400),
                        (46,1146),(47,1146),(48,1146),(184,1400),
                        (56,1146),(57,1146),(58,1146),(192,1400)):
            header,cs = clock.rows[row]
            points = [bay[v] if v in bay else shifted(v,3.066*(k+1))
                      for v,*_ in cs]
            # Keep the recess sides in the clock mesh to stay within
            # the renderer's per-mesh vertex limit.
            target = clock if row in (46,47,48,184,56,57,58,192) else wall
            target.add(header,points,[clock.coords[t[1]] for t in cs],
                       [t[4] for t in cs],mat)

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
    for k in range(11):
        x = 26.78482+16.714*k
        for row,mat in ((13,1308),(1,1295)):
            panel(534,534,row,mat,x,x+16.714,shop_z)

    # Mitre both rails where the diagonal reaches the shop corner. The
    # straight span sits just behind the shop wall for its entire length.
    bridge = meshes[513]
    original = bridge.points[:]
    for i in (1,2,6,7,11,12,13,14,18):
        x,y,z = original[i]
        lateral = (z-PZ)*COS - (x-PX)*SIN
        bridge.points[i] = (PX-lateral*math.tan(ANGLE/2),y,PZ+lateral)
    bridge.points[8] = tuple((a+b)/2 for a,b in zip(bridge.points[5],bridge.points[7]))
    # Map each start corner to its matching corner on the new joint.
    pairs = {0:1,3:2,4:7,5:6,9:11,10:12,15:14,16:13,17:18}
    for j,(header,corners) in enumerate(bridge.rows):
        points, coords = [], []
        for vi,ui,*_ in corners:
            joint = pairs.get(vi,vi)
            x,y,z = bridge.points[joint]
            if vi==8:
                x,y,z = bridge.points[6]
                y = bridge.points[8][1]
                x = (x+END_X)/2
            elif vi not in pairs:
                x = END_X
            points.append((x,y,z))
            u,v = bridge.coords[ui]
            # Start at the existing texture phase on the diagonal.
            distance = (x-bridge.points[6 if vi==8 else joint][0])/SPAN
            shift = distance + (1 if vi in pairs else 0.5 if vi==8 else 0)
            if j>=3:
                u += shift*62.17075
            elif j in (1,2):
                v += shift*(9 if j==1 else -9)
            coords.append((u,v))
        if j in (3,4,6,8,9,10,11):
            nz = 32767 if unpack_from('<h',header,4)[0]>0 else -32767
            header = pack('<3h',0,0,nz)+header[6:]
        bridge.add(header,points,coords,[c[4] for c in corners],
                   1139 if j in (1,2) else 1292)


def patch(data, restore=False):
    require(len(data)==12000000, 'Unexpected level6.dat size')
    # Geometry splits two window faces on the facade we extend. Use its
    # validated inverse in memory, then put the split faces back before saving.
    offset = locate(data,1249)
    v,u,n = unpack_from('<3I',data,offset)
    count, = unpack_from('<I',data,offset+12+12*v+8*u+12*n)
    windows = None
    if (v,count) in ((109,94),(461,182)):
        helper = Path(__file__).resolve().parents[1]/'Fixes'/'patch_tokyo_geometry.py'
        require(helper.is_file(), 'Keep patch_tokyo_geometry.py in Patches/Fixes')
        windows = runpy.run_path(str(helper))['windows']
        data = bytearray(data)
        windows(data,True)
        data = bytes(data).ljust(12000000,b'\0')
    records = {i:extract(data,i) for i in BASE}
    meshes = {i:Mesh(r[2]) for i,r in records.items()}
    extend(meshes)
    result = bytearray(data)
    for i in sorted(BASE,key=lambda i:records[i][0],reverse=True):
        start,length,raw = records[i]
        edited = meshes[i].finish()
        existing = data[start:start+length]
        if i==716:
            existing = office_edge(existing, restore=True)
        require(existing in (raw,edited),
                f'Unrecognised edits to mesh {i}')
        if i==716:
            edited = office_edge(edited)
        result[start:start+length] = raw if restore else edited
    if windows:
        windows(result,False)
    require(not any(result[len(data):]), 'Not enough free Tokyo padding')
    return bytes(result[:len(data)]).ljust(len(data),b'\0')



# Highway centre line through the original two deck midpoints.
SPAN = math.hypot(55.7928276062,20.9460906982)
ANGLE = math.atan2(20.9460906982,55.7928276062)
COS,SIN = math.cos(ANGLE),math.sin(ANGLE)
PX,END_X = 26.9,210.0
PZ = -185.392578125 + (PX+24.1820812225)*SIN/COS
EASE = 7.0
NUMBER = re.compile(rb'-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?')
ROOT = re.compile(rb'(\(frame-number \d+;[^>]*?matrix\[\] <)([^>]+)(>\s*rst\[\] <)([^>]+)(>)')


def extend_right(x):
    # Both lanes share a distance mapping so passes stay in order.
    knots = ((41.,41.), (47.11,50.25), (52.75,59.75),
             (57.48,69.25), (61.10,78.75), (64.67,84.))
    for (a,b),(c,d) in zip(knots,knots[1:]):
        if x <= c:
            deck = b+(x-a)*(d-b)/(c-a)
            # Ramp up over the first eight units of the straight, then
            # hold the extra speed. Retrace the same mapping on return.
            distance = deck - 41.
            extra = distance**2 / 16. if distance < 8. else distance - 4.
            return deck + 0.30 * extra
    raise SystemExit('Unexpected highway turnaround')


def bend(matrix, rst):
    mat,rot = [list(map(float,NUMBER.findall(field))) for field in (matrix,rst)]
    x,z = mat[12]-PX,mat[14]-PZ
    along,side = x*COS+z*SIN,z*COS-x*SIN
    if along <= -EASE:
        return matrix,rst
    # Integrate the changing tangent over the bend. Rotate each lane
    # offset, the root matrix and the Euler heading by the same angle.
    t = min(1., (along+EASE)/(2*EASE))
    heading = math.atan2((1-t)*SIN,(1-t)*COS+t)
    advance = EASE*t*t if along<EASE else along
    x = PX + along*COS + advance*(1-COS) - side*math.sin(heading)
    z = PZ + (along-advance)*SIN + side*math.cos(heading)
    delta = ANGLE-heading
    c,s = math.cos(delta),math.sin(delta)
    changes = {12:x,14:z}
    for i in (0,4,8):
        changes[i] = mat[i]*c+mat[i+2]*s
        changes[i+2] = mat[i+2]*c-mat[i]*s

    pose = {1:rot[1]+math.degrees(delta),6:x,8:z}
    if x > 41:
        # Map the deck coordinates at the precision used by the animation.
        xyz = (extend_right(float('%.9g'%x)),mat[13],float('%.9g'%z))
        changes.update(enumerate(xyz,12))
        pose.update(enumerate(xyz,6))

    def edit(field, updates, start):
        hits = list(NUMBER.finditer(field))
        for i in sorted(updates,reverse=True):
            hit = hits[i]
            fmt = '%.7f' if x > 41 and start <= i < start+3 else '%.9g'
            field = field[:hit.start()]+(fmt%updates[i]).encode()+field[hit.end():]
        return field
    return edit(matrix,changes,12),edit(rst,pose,6)


def highway(raw, suffix, restore):
    digest, saved = ROUTES[suffix]
    roots = iter(zlib.decompress(base64.b85decode(saved)).split(b'\0'))
    def change(m):
        matrix,rst = next(roots),next(roots)
        if not matrix:
            return m[0]
        fixed = bend(matrix,rst)
        current = m[2],m[4]
        require(current in ((matrix,rst),fixed),
                'Unexpected highway transform')
        a,b = (matrix,rst) if restore else fixed
        return m[1]+a+m[3]+b+m[5]
    result,count = ROOT.subn(change,raw)
    require(count==100 and next(roots,None) is None,'Unexpected highway animation')
    if restore:
        require(hashlib.sha256(result).hexdigest()==digest,'Unexpected highway file')
    return result


BRIDGE_POINTS = zlib.decompress(base64.b85decode(
        b'c-l43u?qol6bJB><)*XSB$Gvkb8c`hv7pRKUCCm@%q>bvHnQ_S;3U@@SY$9s>ay4k7%sW*`(^tK-|x5gzL&Lglg7F=)#$n'
        b'n7;teBV@qa@{q-|2GDrC!oKV=@_5CcovfRx?*xdE4x+&dEclG8nP9*I)zZ)nNbZvG{*XUDvb9X$6&{-2Vgvv2?INxU@10#'
        b'bS_`d^V=h1Q4R$Zmj-Q#?z6{TuM+-WBjs;J@yZzzlm+@6cB-B4*FZ`eIUV<QibBysa<CX63p?8Dgq0i2hc4g'))

# Original root transforms for the affected keys only.
ROUTES = {
    'a': ('9559bf7a48b83288891e72daaeb8fae8ba74f218931461cb492324709dd7ba85',
        b'c-oy>Taw!_4$SwS!WXcLARYv3&XfCJVH<i<6vgb0lT?iz6A+ttG@A40&%a*(`82Pzux2C6jvv$Ko0iI2Y<>6hxqbC3OJ=H'
        b'B{(dQaD85aLR<R=6N6#gvHCZ%gN#*!r>$F>wZK<Ug3l`<1l7->OY*BTq;rHkB=ku)#u{q_x-}<o{2Gu`#!Pg53{r&pSXMM'
        b')~-_O4c|2%QwjK2*mnoE%pFtk|BwIsigv4v|kJRQ*+E}J=8JXMoyCo-qoZV~fhS!+HYKb~Heq$K%-1>dn;68V7(F>t9%Nq'
        b'AL!__KQ7Ua~&x_4a4(WB`#A<#ItJRRQq`qP&o}=c@5sD?+}IGE14o&TcO+xjIwkSbTHatr2{biu3L1aXM^LPKac&LYf7S;'
        b'sH_4WQzYqaFaXEp*%uoW_N%}5%zka!j(;50!K^Emdc5WEs2VxJOO1l2lo#6%7Mx0w8umjM4~id55J1YaJ*~cMqrD|j!9C)'
        b'kRWbSa;}L-`7|~BM8$H-?sCBb*lqN{5yP37<0$G;XC%QB>9*MsDw{Q4;KGe|P#T}z5~YRWo402#fYI1bP#icovSEu9UrJE'
        b'|@_9ia^CEc^Dl@}RP)f?B>Q!X2*PLXy#k42uOITbhJG=eHbwRnKT5eSkpQ3D(vyOxrY&auR_NVE$IW_a#s9VX@ZZuOh9py'
        b'0W8(zMG9u8%Z!bvT^9{ynraYBl<X$|AM*B%B(%#>vJ$HyDv%m)g2fmcU{;-EiPmMkbq5=lw~M@fePFthvsMslj6e0AT1He'
        b'#c!utf;Z!e>%sv@<j=_E%gsTLs~YMA&npb=a*yMI$^p-HN~R!ik%tAoLPotaSxN7ecKdB%YzSqMD5$nHqjTqJ;_PW(Oor6'
        b'{T&I6l+t-B7TGl>S+S8aNo}V3CUp#;GxD?GTy$~`s`7G7uRatf##*GAMUXDVhP7i0SdAJWydIXiLR1dQLz7h?TO3ObO#KO'
        b'Ah9T}zGrzw%4erx4hj0D#hGuwz)=<C!b_}tFJo9*D^rqK+WCAUlN?R`cB%kYGM$A40H8BD2QJ_0h~WZqgUTuhULQxx#OxC'
        b'j0L``7QTeJmQSz6<l7o((g@q$AkPP|`%3+P7<TEJij!NsbM+H%)331pxe>DWc1q)IVpKQ2Lve=%`=c|i@@i-4@$kg-`8jy'
        b'9Q2ipM+SQF0p|86ed+tS|fv#!Q>=^oL%6tq!ky9+jroI#N84>V<^Q>%lGgCT<8oiTx$hZ@CW238nO8vaE%ba|a<zKuC7c0'
        b'pOAwX}AAdt3z78b_|Tqr-=AMGXs6WS_3>3;rvLN&-o%IN>TWUiiO&nz<PO1@<OQLE(z@9OVLtAfbJ!of8f(5x*eC6QFi;6'
        b';q;B-$$IzZI2T=lwpRuJwHY?%xz6gL3sct;0-2%m1y*lJeXB-isX6H)tTiHGQ|Vo0~ib(^g>nvj5u*aRuR;ah~LY~ZVroC'
        b'h-&pCfG)337EdS;-N8EIMJ^JLDiTL>!h+Gy<Dm-jx76`uGqF2BC92Op@WnPv4fExA-gC8>$s1Ub)g(Bf2`;-q00T#uK*|B'
        b'k<+z`UYs`^Q7jCmz0#{F(8)PVhyW0tk5{~S%j&R_bWdzOC@(7!#io0O2?j=!`Usc;{X>YjSJg9<Xq}WZ-Ku8v}s(ZD?o<V'
        b'nX%;u+dMq7nMQT56WMRe717?>nfq-&HzEfb85X;xr&dl5u2oV%V;aQS_zM#;fnZs`qniW!;CzJme*9Ym8|ae#VJA`X<$ip'
        b'G3oYWnBT?_UEUPNUp6LL5XQ9akL>`kJI2ks%w<WEwckLCwKTzlwIXbK8R|ON63!aS<#|jG8eyM>=h&u38-AqM)2!jdahgS'
        b'=XBT8Ocrr(%(o4$Pf&O!wDf(9QW1W%YvRns4O$Za<hi;L&sBe<WqJ!-S&AHlLZ0&`vx>7G(VLmh@e3s^}q?$vD(@%Vvt*j'
        b'>7WWtO^?K<QmIib*%R4s1chtm-E6;gjF))4a?cKogHS>ACMSSHK-{e30yMKS(2_tPyfgto&|2+9noam4(lEU2td%DLuvtU'
        b'j%z~-T4l(I++BavEPY@jH<U!CMEv+(}QU*ob#U#)U32p?5DwT-Gfx<SiJJ6C8f!pZ#8S=R3ug<<%+F9;*UNEmDm)vWBYT~'
        b'!kN8$-!AD;fy%5$R?X>^Isn4mL{t0a^o%-&MlDp?uzfaSGH9_9oj6QZIYRq}M&6V|A6;IiBae(QvAX(kx)AWM{0GqI&$X2'
        b'AFq`ckblBxW<aPZfzJyIhhpNFdH^gb9chI$83Qu7*?)9Qa*YJ&c7$oQYOBtlphIHAac9(ot;)B=youlps--Rc5eI$1v5#G'
        b'=}o%V?H*q`qYrn+wnRp1XLFFG*$(o7;H5;e0czr<Q0y?QfT)`5-_A)L25kqaNyK1{t)*=nUz|v=3tB)8eat@R0Tu80rRq;'
        b'%;U0S2*}Lt0}@a<NWy1%z|92$VVpOp)VS2km2c!dlwExj)=qO#o~n7>g|)`(Qz@{_P+uNGDW(x_nLAE+RbVAb5fo7UXiVu'
        b'@<wbv;*nPl~<J<}#R2ElqnEqc{32y9o4SzpJU~q}aoOf7@wYXMO*+6N0K0#4Qi94axA)0wR{#Ht>)c7qZodm5Baf{0dTI1'
        b'*6V#=$Jf#z6{rkK`G%@KEUrSh-lnr3Zp`k68uiPk+Mxc^mES1T3s1SUfsUs6o043tD;NGGPpPEFLyP!R?(z=b4TCDhru<V'
        b'hgxwk(7kR6W}Vn%3pBhK8UleH7zrsg)5E?ojut0Y0OMNQC}6AE0GB`%58xH$9m4lC5I)A+S=>;hCY`qI+5;ZOVo^u8Eu`3'
        b'hQQW)ovWOR>!D!Iep&T6?O2a{^kjnGwRLn2S5~J)m=(Mnn0<mXt^G3HJ6vWyNT%mG8v*4Ze>oL5vM#X9R>9fL06l*8}vC0'
        b'!V~FvGZuG{XmEVu(ztwbF<k5v?;9laO1FlJK+%BsRQHg9$YBvO7{NR=mZ3;Avpmwy(8#i1@@oQP9nMWLkQYnTUTTH*e{k+'
        b'0F1xkp4B#VtX+(|NCqc&nTE3raluUH~mZhO{t%tHhgIfrw4RKLbg@)q5)ba=#@cDziu0o)L3)=5gqHAq$x+i@Q2BA#XPRI'
        b'h`eu_jKmn7pE?cK^yDU3k9BqIDg)ENF3HSAd08-7mV2Y0`#Sh+m58R1;U+kCe&RKk$hl`ka>O40DQnh+7VE>Ctfjf8~5kT'
        b'nVQ-5M@<1OkisC4-$#pNb8I%H2s-*ibq38eOk*Ku0bS3=^Jgzm0;_O2eixv;04aVE+XUtHJd'),
    'b': ('615ab13691b07ddb48a2dbed9c0cec445e515f81110213e1c9b728d39a12aada',
        b'c-pO6TaM&54BYRWVlL2z9()OXp1uDSQnW2umSt@cWPriW%(h9pL=}rA|Mk;-g)PMxf@b^_@Lg2Nh{S*W{`}Q{^b<Eunl+{'
        b'0ANz^;c-~Uc81nB=nSH*C=GRJMCcpHSbGV3YV+tYv(3S#IB3#OOGtFtw`ThBYf6Ph@@%Kl6KB}8VllWtsa*W0B*RMZUIlg'
        b'GW)9csoI>-0d_zY2#7NS%EGAgWPcJKayBUyNXqq}wtJ>sBS=E64IV_}N9;;=_41%C|ryq`V)`Tbo-c|K{9tdfN5lM1ovtP'
        b'*5H5fqEQ?ng4qhQe4B!Wm2OQ_-U0pBz$-2=Eq4R%-X2{pM*S6XUBC0_Pm|RmXn^Mnz`gpAVLkQ4IMkhXIyV=qD~Y2nviUE'
        b'F6`mYxbe7pcG5w3XGS%F`~wIWX^CO-lAAYdLq*$9f66cbjz9Vx6d1u%x#l=$`(vAv+p<{gKeTAmY?L?CGB}8z$`;gkV%$='
        b'qE%=Jt30I+-B17&O9Lit!cwpu-hnxSeazPit5tF7QVti9Zp2xQZ{?1Xql7>e7iY1QV<~6J6yWY9LtD1MPG(PBmXRm0fL%('
        b'`Mi~@xiPOhS8)5acY6Hel5s6X&Q^q$MIpaBqIc1WDO_z7XCV>f1h_?rD%FIj+8k8Wm4;MOXrhsS@JKq5CoZ=jtMdTSYf?X'
        b'+Ep#i8Gqs*}>APY*`?WPz^RTn%{<ADGoXil8~%9wb#E(?m0gzr@^VKYkIh7vrd7vBL+^eqas@ZTCWrZ{Dqb?6B^9FQTm%E'
        b'>|$X6%S<oYd0AzyZq^N|XgON36Vo2CzD<Xu6amFadi78&3PR6(E~{WyM9dAXq4Eu=qv+qhqxMJd+|#fmwx~;gY}~A`KU|W'
        b'K*h1s62_K>rDasnjk|K$ehtoam3LsWUi!R7TO|7LPzUwpZ%G%0>g-=%!L~=Xm*@;22wPNx}8>1WtHdq>;L&0Gz^|vq9m&#'
        b'1?Z^QyxlpErh}<!yDOk0dLyqEjhuujX#HTHbc9-5MuMX6TSztr>y)nD#f(0??+7U#5L*}Ynn)v|8thSm>%iY9E*V^yI#{5'
        b'FmF7ZO3Y2lM3mK3{NrJnJ@eP+F9JEw`T5_5>k!fki-I=k$xTITY5Qrc`PE=U%8I(_mR&j~05z3|kU*3-YP=Ko>6Nt!(<$?'
        b'(P9T3mSJrbHr;jZyPnr6~f?VRxvRG#Hn^=6lL?0Wc9P`fF8!Rmkt+crfRi$>q-zE1%WC`(*mqPQbiVcPQ+aVMxKWh)mdP%'
        b'~%>vlRs>#5-eF@=76-g%|GXf?=VvNMWjww45U(pd|<>x=R@p21FrWoNfq}=|m(jD#$;F+Ki&EW+#}e0zX0V-e5)-DnMPP1'
        b'nm_Vb2jO800p5O`5l%c8m0h)s6W+rpYy4yqkr;t?>;<9z61c2C>q5{=mLp@ffLZD4LoK_=|xe$27ZE~(B+VS4U}XBO7LHg'
        b'nzt*5xX&pIYzILwDt@qrrhd}I11D@0nh%=GFwX}y(G>d!O|b~;oJ>Oif~wVZ@V=8uz?Oeq{u(a&?7-@s)`qlC-vQb&=r|I'
        b'(GHL_2%k`8Ymv-wxbW50vh|uX3TFmKmQUI&K4`3ktAwje`1bEDV0dm@95ZELoYuf@^!I}P$yi;6iG<XI<G@SdQPdZNeC||'
        b'Fh!9d6`9IQhHR0ASPJ1Q6=0!BN40)|(#!5J#6xDQZpYhaxu6%>mF<VI8Rhnxvwuht3#Nr192I||?lNsZ;R6gVTuSt@<b5f'
        b'fxFE+Y3Ob>ZoMJW;Vt++)})#r=k~PxBvdD_8??_V158VOfTrcvB=!uWkOurcX8#7+_2^Oz{;zfI%Xt(-iGp6`#RyX(>5|V'
        b'<^1md?FJJUH!JI0G3irmt&LAn=J3scQH(su-&|vsi@hMLswxZE*4ymBGyI)wg~ObQ&4<>gF?Uj%%Fnau^1I<wCJRdQQ1yZ'
        b'`m7@=s4@;bE@_c)xe^#61!5@iX-bGcUG^!8(TXwhlKy#ESS6Z_R44%KmCL(9jisrrB`8XbB~a(yAS7nH#UOr$!^I4cEwrJ'
        b'kOZ((tzv^MkDtaz;{tX6uH1g`-V56b3GZv2tm1_3F!tbFc*g#T35jM*Y4C!5D-kvm<av59Vw+GLA>EE2;Tu>2cIK~Q2mv;'
        b'mQ=Hgx>w<jRC$tZSmpMe2uGjIelpPldFr1(5yfAYpxX=Zi~`X732o68HfbD2w9jM6#gOWFc|)X-uoKVoIKmq60Z$GI|&5T'
        b'TVxqJcb7fEe;RX$xK!j?|`dl(I%S)GhW|m@58d>=`a<j&F0hIL8-p8^Jer;o|j;L?JFsu05P<e!`JQxje3x^{M(}0&G0Eb'
        b'nJTlGPnfgav3?m-TbC-Mxk2dMfAVMow{2vSTFAn7BI%q`FLn7KEijfz-9`B;dAA19RUFh5@BTNJg%B}tjpqc2s7d~$^{6z'
        b'z^OwfCTRW3`eV0me)fq^#HJEw8F_|{6JziE!KS1CbjoyHItCse9>M}`rrZq>l%&Fpxt%iY?p0`0>-eavI8!r^bKz@uzz&l'
        b'adt6{@s$8QVn2a!HF75F%o)?kN^2V2+*YZA1Cdhh=I{0h?)ztgruuV9~RR`$O>UF>oJ!r08mZ87@uW!fU5IPkGcuG8H9do'
        b'hUb#$ma3K+BBXNMXN=8xsFdwgX``!q?t6nUr%*L)<g8>^FVrvug9x`Vsq0@aE{)_-J@F7nJ=s_1@j2Nc8&&&}k3K}oLmt~'
        b'lYtiFaHYoJTa2UxK(qKW;8nOZ)WMAuECY{Q+R8KoU2j3Z7}ke&UJ~*s;i=hum;ie(~8Cp=Vx|7OZb)R>AU_+Oh~o*jvrO1'
        b'Kc=n@%iZ$nIo3Zi|D~x4@LW&BQT1?3hZGXP6;s4U44si`ivf!t6Akh@3>&Z#zDZGoL7M-W)(ySX6*|V98*kZL%b2;V0Whv'
        b'iJ>k^df!$@C~Qfn*VG2GKIQW$4^s*x=HNa;FLCq3;Z0zB>*-X%Yv4m|qJuL1c}p#GOnfWmSP6Z%bKt}i&kuqjQlvNYlDqJ'
        b'M%e$F(M#J92kr!3huTT0s2sTtyk<p4|q5dEkX<<;%Y34v<@<GxVBE(+Kf!_l^VJX<KnlDDiY!6fUzu0-#l|$T70y}Lc%#V'
        b'ZLh;bv8o12GsI52mdH?tlIRxzIrR>qk)U(XCdsq-!bl?c;Fok7l15*S#Z$jl24so@|5a8wX-CE_ma)8QoVQSJ8gd3X<d#u'
        b'_Gmh>dAO_jz92o(oPQ<gXe@*v-d3!L-ctG`0K{s1VwoF@H}d=+vfw&yWw=KZrIM?3ma6QX}mzpWy6E<+QZAjL)}?U}f}O;'
        b'+*<KOSyPfayVbLLCxc!mR)P>hEB2{C+qC}qxZNENT3$gUsgI1!C4Aa(_FxS=5fpjW8pR*xY^8aPG1Y>EC#EloK9bt_31|l'
        b'R&hAIckdRwll$QSOT3$(<g|qMpxE6{w{z&lj9A3|{tc?s{VD'),
    'c': ('5fba902cd692d2c7661a944b68f7f9a54047174fbe71b220e2ef4c02011b0641',
        b'c-pO6S&}3x4(#taMP4AokkA5F=Xv+P!nnv-2!f>Flufm@Syy(1K#mrdlYjoqe*W|7e$tkeO;b|*Gritvt65!@+wVWG+r#g'
        b'?6(&nb{(09I#q+d@B&J;Aljj?qIoVRl)kQu}_R9`0v258AX~jF7R9G?=va$(@QLOv(`ty31jg<<S{qrs_tFV}qUc6DMM(Y'
        b'2({iki<^CNA)*RMZ+Tj%Eq6h4<C9Z*!0+RTG3)nr!dfs=2QoD#u#O5bq$SbOuvSyiPTKwZlYZ{@TVBA|bFK)33p_yLq`nh'
        b'l>GII#ktI61;&hST{V72DkZ{`}4K1RM8Cd_j{-BAYsz_JjBa!};dj?C8303EOi&_ZQpCn^6%xJP#vqIAzUyaE@NCtUR4G$'
        b'x^%v0Ak~rmjKri{>YUmwsFZ?^CAE~)@XAUOV#${?-m{25#HQtq1)zZ%N5aoW(k~0iF4L=`en1sQeTLI#K|Kb%LA2_-6tr>'
        b'ZmL{PP}mBI{_5<zR|m_Z=f0Jiig3S0jS^r|Zl{mL6Tm(_{iT(sqZMi7r<+ui^SnyRCPlN<zDm}NdXVL7l|0PJR!U}s-+ub'
        b'%qQfg1b&gR{Z+rJm9VvU9JyJX&luOjYm)Yh-lnvEMQJTnRdB3vzfCQ1rMe2!3N{%y|VUkh&$zk?@gaRYC2+J>s9L5mA!bH'
        b'yed9+(}#6&lVu5#PDp%mwOKvFg(c66bZ4S3EH2TqRi_`&Ik$akv`K$H@C%T*zYRxPQ{gT%Q|Nqhzgqv9ryP0SHFjOiAA)A'
        b'k7ImmKlHu~i(V-L@`UwbF%%Q4-^50x!fqTSe<Zh&Vc!c$p&d-R=VsH*!?A0}z8rPBLwoj*>*0<78s3jQ&)-)OJ)eJPuocl'
        b'4?yT9-k+>B}YI|{y2;3t*K$>OvtkX6WWl0?vWqxFzS$tw<u992opeMPfV7kAFv>x6Amu#rLJO$lKp?KneW@HgWad|Dha*t'
        b'zC%zt&s_VW`F0dWl%Rv0JzZTG8eGK=k-9h!KgxPV@*<9>l@rt_9!+!v0g}HW3bcITm+#IV-p(XA`xXbo!q3z|SI~Md{a6f'
        b'Si_hf1b}C9{81&b>R{VF0Fv%(6zfR*|W%!8=TaF^A2R0@;@AZF=gX`7N@Uu*&09nRRm4e{D1p*}n1ZZVnB4KIi=`DI-0TV'
        b'rfwJJGane9=cBbxiwE|7Y~4o*Dt|1hQ-C_GqQtB=E?BN8b5ii5m2JJkCclwk(~{IOWhjXeVpq=rY&h-zI3<YHPOSB59JaA'
        b'CWMPZbGoCmXg%@N!NS=+!uLtBd5=P1zRBmgvBwTkuJ(M6>6i-BmPQzbYhWw98yt*8nILm}l|UtX07i>F?9mYM}{4s5sz)a'
        b'zd0qN2f#4TQ_%%b-8P-sg!aM>M2UQHL!F7*?=ntP~Eam_MH)ue2@Ktg9m@?DHz%!66i##6h?#1h|7wSFpHk0<ry@HfP7_D'
        b'28W<u3}5g2yQArm(b;Ay-RvAg0!WIm-Af2X3i8pC#sTcRm5HO8B5cnXz-T1XKJqX8JYO9RKS%6?n0I3^xC#5iO%3$sZhp5'
        b'ibCU(r|H%yy3tY;aGO0l{u&YWYOwY*cMX2xA7(oy9#L5xq-J(x926_m~?Tj=W@>7g~E`aoJG_riaK>tx`qzMyzNmC-Zvi$'
        b'Ss|MN3ZyU4n66%vEZz>Tt>(YdV+>>olZ%-)ox?;1`Rdsnb$Ondut{gNZJ7W@sw@rHl}(X_7GLeEN#kM24b6r3n?Air$W34'
        b'UpJBHkc0bMg)oWiRu#3}J#yu86~=i^0Sf@?WzR+ZC^-hp2TeIc6Lb3q}vQZ5`sFqB38QB*T!Lxec~}gmOR<JvoD!%2d%>*'
        b'qv#89*$j*poCYSb5;`6^m1|)2$P5#h&GEj`B)2ni6A38mA-S)5qNxr*)Zv#$ruXR$y6{18RGMkgdy}ntCiNQK^mqBxHLNx'
        b'`6QRxiF~M|I;)x>Nk-w@feGe+u&7!VGVyNg9rCLmdUChqh=_(>Bs6L_7zy<X6KCMr6wW3DDn^SoFlrJ=OH)V|b|;D;X4cY'
        b'6!hqcBuXNAz&B5-Ivx2FVEQ3H3qSa0L0$*^Y<9MC~^{bVM#FsEg>80*+sq-QJ?+V}f=3w_Zqo7og50ix=h244ZlM(guZ9r'
        b'L=c{+;f*mCA{6w|v+uP8!7gH+NL!jP+~+t&c!ZJ}Ox3^H<5!fwsy#NMW>QD?zy$ER8W#_B?C<b~J?Z8x{B3&jE=#&kAWS$'
        b'#@;44R6fbZLB0@urfuA#V#-?Pz!0FVw}=(8m@uc(kfSyS&#eI8HwZ+7JiE**Yg&8gz_1ny+bXNsnm|Sx+cHm?m-AG0pj<;'
        b'it&wnWD8G8Xty0c&@)lhyK;O;nDL@WwqXqEa+doCw&a$9Jf2OWLO!Qs5WA`?B%1WHVELt^9EQg2INz@Lw!Zf7ELSB=3_2i'
        b't{AWVkZihDpBTg#$2#oaFtGKK4f=WYls}S9YbH(Ig5n+O-AuDtTApY&*e??OL`HE@mdfwMyYAi5^yq#Fz;VHO-($5%p}S^'
        b'dv2&q$5G>40MiB&P!K{By-3S)uUwL}HIvRdfz4q*oi_Y=c-O;$sLdNWluEd6w(TUq&VxUo%+nn0H%4|wN|8lj9=V;uAe-r'
        b'WFoiRL)W{Yd#J@orUM@YcCL%z{ba2J%10}})>bV*d)Q)$4(A2j;VLlSGM(`K-;Jd+wSKCdS*P)$77`2}bKo#S0M+ofE`l>'
        b'+f%HvO1u_f|m$KbMxnx+6Ad85kjJxwrU_;MLa!+`l`X{GfvY6#<W#Dkj$qrbSb9mbPc`;J%_8+`;B)%3V>7&?>21>;W_vn'
        b'$>D<{}@Ao$6Z*h`4p(mC7%QtA}G_H;)QlE*BvS1x8lNpuDKn9RB5A>RnU@yBQJ%#)k0Gh2P*odR^jFi)7w0TBy`GrU6CpL'
        b'RZia~t9NHFlm|q8ay=D}bKP;`tTC{u3?h_!)XD1}9V4f<>$x4N`0`1{jUwhy=w!1od}VkBOe=~PFp26^zuzQo?)_4MK~t#'
        b'RoP7<RkFBPRy4Z=xx!{NhXhCZs_pe0|uGYHY3ak~fYCbaxUw8nS52R{I=2K;SWqB%v;j0@L3Bfp6e=%OYZ?BGqpPCHRz+p'
        b'53k2Fl`^3eRyX?-qjF75m)b?d*#@sa2'),
    'd': ('f408ca6b24354c3b7be26b2143226da2e3be9ce37157b2013b6364f05efedb41',
        b'c-o~}TXN($4&3iKMO~m207!sf_&k08D{O*#Q4}T5_PWCnZCe7!Bp!)m{qyO*zO*D2O;z)U7Q%N;TB_Cf>F4uL|7`r7+cPx'
        b'z>-X~NXn1&7Y#|p<`I8qR&5}P~HeJjU=Wz1#`Oj*GnHI}Z(rTqGVEg|0#m>)v{{Cy&IJRO+r2E!lr;6>(a7c>_8&UrAt!='
        b'4aUUDYk<nfysu7|md?W9_AUZ3pUjtJ%@8L`%5=P9=COXh66L-_SYl%37~eEnk;7D@Rd3wt%z^5<KA+5*<Eyq)j<<Iit?e('
        b'pfw_t`p}xKf$H#7nBFlv)m$bdlm@>Cczx38rQZcvebQ50nm{!z+mvXXY$Jc+}$c#3(H!nW^Z8k*L@5DNA)NR^zv~xO+7`0'
        b'R{VHIYCKIZ2xnHUEaK!9rs-pV&PIQ%S(%~XYJDqyQPFAohH|-mHQ?wr|hXq5f(f0c079{{FC$SZ9x`m@t3pT%<)nrTRW{f'
        b'xE)@~vf%uRUX~wW$0pt3BUMEr6>#{zSVF?+2T?$R70wR-&F&o*BsN#^0~RsotbcX--K&G;apz_6N`4JbjqJDVm-9!I=cM!'
        b'Vf3<SoXw_up*e1J5nit5tWY?5yUm$BDvy>kT<Zdo6?nw}U+vy)phgUR8oS>Lq)?OAZoQ|{Sg$cpzQ3gL|OF>E}Lv>WEILx'
        b'&;UNL#IdxHd#DV~phScwYGY=#L+kaL0A9TE<ViY0wSWH*Kg&ca+o)<-+1BPP1!XegJZqk+~`cSw9u7S!b2vH{N-N#ImWZN'
        b'=%1$g|ZOAj*WcQu2<7YgMN@50WCzPI3f^pyX2V@`T84OqXbxwna$qa>N72R&khiS$bZoc^4walua~31hFq@2w*g*08}YQy'
        b'_z8MZ1;vpF)k==J0J#=LQ}>BJis9|#mR)Pv~YE_n|4$)Ja$`vl4~UtkM+sU<p>DMpQNmM>GfE-F!F52gcoFBDUl!8Vbr0L'
        b'ON$a!N0<OAyJPZd`UVREnsA6|=cI5E$2%)^i$*@4xO{6=Ez~WW2g<iImq8SZiRg+<@AVFiW}<XmKB!(va%2w}j9H<QB3Ql'
        b'!<r8#;BXSWyDRX&1=GpQ94AzcB$LW>52~?yyqJCOuWoeHRAJ8N)J1^?~49#v2Z-YW3Qd-muj_-+t9-{TyDBujl?Ci8yPDO'
        b'zYgFvTN{Fx%C5=FMuDK>A0@7Rc?D4DurV_AKg`M*yx=c}XPdr_qTIgf#z9jR~~We5znqVegp-M(A8?-m`?jW=e2B`X)rX_'
        b'_J!DUknNZ{cDky+pxg3;BW4!KJmO!R3epnuL0~lEvr^Anks(7Zx$_w-!^V=7@4)kJtc}NgOlNq@KQ+p5P)bcG9Gpag;h+v'
        b'PHss-C;pz$C+Dwfn_sgOSER@9hJ`Eorq;kB@NB7qD7apo=QS<P2PG8P^k-8b}p^8t5#P2eN20EG=T^Or%F8`B9K>~WeWPA'
        b'lGKx_YqT-(C!+rCti`cquT^%OI<I%Cj<ZDRysY1003+WH6o?L*MJcjH4+^~tnlUOq8cX&kvi@v&h71B==dm$$fN=0%%xd5'
        b'3yQArm{uyA--HaU*1sF{hyNMwQ$1xW}UaU+usuWRssy_Jtw2l0WeIBolhVSF}&f+^M0Ypa1ZJQeC&A0h%WwuSpnrk}6tq9'
        b'&Zzfu%C>Z&AR*hX5v@QBTtAm*X6nD2q!Ilap^&`o62tFWPR#5qz7*>5W=Sp_i6dbu$y4E#=0*7;`n|53tzQN=L%_G(WtpU'
        b'XX%aB{A~(hYr_(S(ZVn=IDsr6rU^DRRnUyWhL82zCc)>jHxXHMNtcMFG#C^@k`1$tQX>gg1k#Gllof@I>)JfTm9Ifx1_wR'
        b'0N!nLNr=cuYDSZ=;9$hJPTo~Jv2daXaL)jo!c?>QgF~p*YJScsF2ROX@{zNYr`ur9L*cy9lSWa_%Chf)y+&SL>WFcgP=wL'
        b'`2i({UYL5x0IFRs&#|)^Q%FRJ96Pka-R0PV@GA;Ea*%Zl<*i;20u)@EWPo`PQm+CbgmGyj_&su74bQZ~oV<2gA?oW?Lr28'
        b'}9}&)H#S(%RM$anBZVcI&43q33pdLO)P&8C0xEUoN%v=Y#H4I!}i+j+Jg44BX6<TF+o`Ujbc%m(0_I1xEDu8`@M-h4+l=k'
        b'G-tM3GnkYCEoY7H}&gKP6HES^5^T$kg?K?8y=mb_Em3Ee@fZo(qe8g9w~VfZXr9+>W<;fb<Hn8@@jGEoUA|CO+KygAst4?'
        b'8G#+=X&lsklY-UxY<mJXqoUH0ivUxo^}lGH}09<ezDo(pAWa)-;H9<i+$<FkqTI9{z4D`VpEvl;u?n=)K;>fEd*5re#1pK'
        b'4g+m5kbCNO$eP;KnPH3(R(litC3Cv;LY+~UlgkQpwsk4D2V!y6%Ju<?X+7`fL^^`No~g9J8RI`O<g=)j?)zI!_rBISv^ro'
        b'y`Dyr>Z$>NonRy`Knhx!HYMwh$gA1Az*rJQcsU?}0FyB^%+4_GHk3~_O>rY3@~EcmmfHD&$WvOM>^+W%gjTHen$5v8p)Q<'
        b'JLgY|6L;h$A08-JK`hwY^YEa6%Eb?Y}q8Me+M@$}vVuX<Q2f?U9gx7RxX^;+ZE|OpLqSacwTitZ+0)y8(F4(h+4(rD?FL!'
        b'DYC<EHcrWVD0BLIncw4$$v+&9JL(eOkqa!Z(Hk0Ds&MsGR-MbHN2s%Nwigo5;j%WjRM-b2LNWwhSwh)ZbLG$^ETCeSiZu>'
        b'g7{iu0}&SZppu#3;IO2`Tn>vEa?oWQ0QGyW~S>0)fJr&$f-!h^XyuzT-e5t<sC8vYHD{4v?M7K16kH@AWs{qBPV5j1sjcv'
        b'q&Imsnwv0yFJW_k?NR4s{2C$el|V927D63-Z4d^JhmIA>78dm;j7(^Czj_quKJ&ql+9dlsSH+iN=}{M5gc4Jv=|w0AK<FL'
        b'^TvQ$*IUmfrC2E6xc0>7H!}STrvK_@rmLX&L8m|F@K6<JAyI?q3mDHa4`KL2WKwyPoHlb67cZ#Ivc5dH9dSZ4!?;`q#VnL'
        b'P>8?7!0Lxks+aylG3L@Ds)qri=Omcd&JVOTKUnfvtJef8uXt6a~wx4t#g#{nYc+)3VW6|rN<kv&SJzd`UJ`1X49@H{q%z1'
        b'H)Ai=c;@u^Q>O7y1U8YX<J@-OttH%C*o3YP_^Du?Sxp5FNf+YdQ5N%yf5+&c-qhR<d%6c)kl;rii%tKV_@f=UYsF%M!}DW'
        b'sQAmS7xica|Gc@nM`4I=H8lr_u9f_znyXSmL?{LI8ud@5R&NlPh(Kkj0an(@~@ywFMI(<wv>Uu(p;BXcN2AwY#6-13rSq^'
        b'YGabZW78Nbb+lmeHgKou#OOA+X#ngx?Pvu3-p`apZ@|X?a{*'),
    'e': ('b47af7598204e255f9191d7743d4d9fc35a625e9eff0d9bc8543fdc65e386f1f',
        b'c-pO6TXO8S4m{s?72d$8KoT#O*OUEkAq`1GQ51(xoa?GoY@Z=OHt}dQ{pZhr`}*Hk_eEQgtVy%uTl#v@R*RVKKYf4QK3X^'
        b'OlBDQguS8!7pDr8cY)NeY&2vRF_NtqaYB@jGyBwBe-Kv@9^2J*w;mlvJq`HZ?S~&gw`h)*fO=Jl>@h`1mPvAtbg0nJy`~9'
        b'_V@ci%l2fN=-OiGqQ)?p&qX8Yx>5;hY~>*>y=xKxW@e1K%P729R2D#r(Vm&2M;HqBDgZR@;|B+eHkq&a!Xf4yvnB$a?9Z='
        b'MQK!S?Kd$;$2o61F(l1qoN2a<W}GP3)fC-k7|6L);YhMVuVg@|G)tEN-?APDkMJD>5g!?LKW<l<OOn7jKIA%yI@w&Nv|cF'
        b'~f!X43nkV2`I+J>xD_FMTKXeq)jYmr3)0@C>c{;fO49HdoOJE2BkS2F_Enz{tNe;7X*Xjr-li#7PgX|n2;DHj_gKyS1PmY'
        b'SsH$#qM2~}`GN(oYb`Ta3`vmHR2wW2ve`BH=L9;<*=AZTpQv<Bhb5A><czeu?cM;S7H_ZsWW=3N-80BHGf9dSiL0@l!2<8'
        b'c7w?<Be*FHy%@ZV}Y}K!_o4w)$(-YI_>_eDbD+jwH4zi)zrP}saVuOMrV6C)<5gZ;@lFq%X&%7}CJTgk{o`CJhIidbdcB-'
        b'3l#Kk)(@@6hv)5nlFEk!sX3d%bsI)@_`jyN)G`F2_OUJH6eE2@I3q<(}%gevM(BoOL@m&n{_0a+S;K*E_Sqrx>v$jEh;D7'
        b'tY%c$Y3usyWi&bDkWwY$NnNI<e~=j-Vrcv2)yezw@#cDz`L=POfrbB3nZJNMHhr?kYBgWNG*TiC9U|r%yyYRmREX7m3j?y'
        b'&E1+j*f+vt+)Ll=I|@-69a*b=&I-ajHg@}84ihKB}P$5N2`dtLJDWk^KM$foJx=<KW?58*tkUcaPzOrTr94xWv}&v*Cz(#'
        b'=-M*uABmV6%YZ$JdKg{8!0H@9X*mK?YZVtHtj>V>Z25@{YJaJw4H@y2$n9U>|LeYXG(8?4;UZu@!yc<f3UwiXUVRj&G!KG'
        b'>ndeap0@QQS_fbK1aBsgl>9uq;{49L&*>tbiWiv2A9!~0@JxG~<(g#*nCkF?ylQYL-^H?+O+`&~05nS5H@e1-*lh({1c+='
        b'}Lh~-+ruw?(}-R}qsh`ed=?|a!s1;JIn!ymO22Tr<IVc4vj5)lU=6_wayHhQwBrR@ng;8~pC{k-C|Hm%oyqDVq|x0bM*q|'
        b'fu%>oSMMT&l3|ec|qPga%zhGvevCeT+^x6L*yXZ5O0rr`j*19g<#cCut};!Kx;}tSrxfF|V~nO~Gi8rZgD0j#hav$io{Lv'
        b'(kI2n8I=xLxE2T5my>2&E=D8Cs34h@AJM1F12;bim;%B8)=|mD)W6VLj*?@|4b{FjwT?X{7|t5l8Ry!oQDsiN9aM8_V^K;'
        b'S2Fo3d`^2Y&t$=<ByXfHzvK8?WBR)jBGgH<sFT-Fg85a<tsx}|qw5zYN5|wi&8wB+88CZMynvxpXSm45kQUf3?g^Tb;Ajy'
        b'%hb@6?HP(hmb2uUbTClf}e&c0Jrb#aD3F7Krk4_taD5>l<jj9t;YdX>|EYBc;<WMgXg2}RK{Z;?DmX3y>0uMnOxQ~+Hk(h'
        b'AP(0}60oUKed?b6Qo|5qLp%Dp-U{bm+87Ge^W%B@+UCh{4*3w>-i2Z;nUy>h3J$#fdbV1Ed=j!i|Y)nH<%vsd(>b61l~A%'
        b'g%A#IX>U$k~ZPwlqA`gAxi5cfh1dGM!zZbY(?mv_gY+X*HYVg-CW-i}?~?mmbudjyV;4AGKSDc)*b4{q&Lw6Q^{_WY7)4*'
        b'n=gr?lgIlQY*tVMaZBCb~0IU$UGm2J#xg%I#?3wabl6rxE$t?(xDxCQ-qq+5f)IEgyy05TLm$KR?(*Zm@XmEQPYG1=v{W='
        b'jPItfEDcXIA@B>=E{|~3JdG9x-Wc6TJ6s&B+O&Lz<*<fU338L=9WI^Iv3=)VJo0kiJ}6ZU#(TvJInmLlLl;4}lu#p3i^07'
        b'9LGxa^nTSGyxKDa1B<cb2Z$zQCa<DrBVVhU#C|EhAJ?V7RT@^C0%lAkz9{Q9CSGJyqt$0hgBz6qXx#Zu>`Tf$H-LbRBgq}'
        b'$UeGd9X$+wg0X2|$5pYvB%p88G!$6~rJ6pYE{vN?(*LKsr)MLeX0e6<jGPGcyrNYq^43UTlCsR4rG=`f6=m!cMRj|r#-hE'
        b'wiQAKDdWs9pF1l?7j)D(6efPn9RdBxS9AKsiD4tn+$c85M!@O(G`qk54RbV`v_PCc?+(dY2<AxWD?iRE$%4*M|w?iUcSK>'
        b'a0}&3KE<uHGz1*<g?ueBA{r7I`#%cVG_?-GX?-WDDQ;S&u2K)BFriA@HNHbZ3|E)3?w;1%I_|pDgmT2G@^Sd;|CDkj%CEm'
        b'x4*+_yqpw+Ql9tOAjBY-nH;n>{eUHd2IAt{)CU({ey0XqO9#8p!wcilOhz@st>jxxe3?bFVv>2OSQ?s$f(GfnSkr@?BaUT'
        b'G9`=uhtb3}0C8RzRU#WtpJ*)=Hz}@>>7wjBAQ=^0mK8m+s_cvWISCq`XB|;a(+>2ol|5_;GzfR*|Wq2YBf}SB<TO240V*Y'
        b'o5(5)R!Kg%VBHZbHbNQKKFmZ5&fgWWt37G@@687baW&KLPmF_Q^TH3;-NJoo6ObKp`j87@NLv;~O-l^|KuIXaim*E2*FQv'
        b'0@f6#E)4%qIpI(?Rhq^D({?(gLyRhhU5nL(>Q7rRfPSAy>ScX{da-MxA$3L5WHIn>^-^oydN|<*<c@vB$<6mCoUlHpMdv`'
        b'Frc-Y<D$UZ}%$Ccq$1&&JMj03>mJDRtjnqgUyc|a_MR&lM!LKYDx!VCY|bJm^m}#{QfUGVkmJ=WhDWf_FnNs8p9Yjb+vQ+'
        b'q}#Ys9SR{V?D|drwgj>qW1$~##j`;~E9#S#{rAte>6PgjIuHkoUm~J|>*@SynrnuQj&`8efdj8p#KRia;t5tgHyN=x9p^K'
        b'=CI}C#DP9pUc-0OV)OFAZZekE#AL}lC;Pn@8Qqu`-WqK+c?rPvAkTFkt57-y}ekEVYg&NOPm+I<aD}o-PM6pXVY%ZVUd~k'
        b'ZVQON@BYE=j167NphX@<A}-NniHYk-{i!$AMp^i(8cz^Io<2H9y^cjB=RWi@rkAZ;T>7Ra2|karBl^Frow`V@dL*yV>Ffi'
        b'tyvUiJqe6rP5RhQNLN6-o_Z_2;s)@^k8Ie*@NczZU'),
    'f': ('3d7ab5dc4b4c3ef8e5308bc110974974d532a666004f2f4e60bf162052653adc',
        b'c-pO6S(4*A4(#tag)d+R7i^3=&%6H>CZUC*D2n~2V%*VDRSpv*l0X7T`Oly6^`B4oilJ~8j*;<e{Cs1mg_SvPfB$@LAO4n'
        b'LIZ2H4&$oV(e?A4Gm{T!-=eeRYM<H6NO0<8n-*#A(DHMr`E7s)5l&N4Nu|SC=`My7&KcBCK%*m3-KVSPug~iC}lS8s9iS?'
        b'ha{%i->U$mX~`t#>+`}{nC!uw>@0hMZGnRyUmjUu(4IBBR!Q%rC^#W$RGYu_AlVP>i)P}jD@suF{x1oZC?aHwjgCr}i)2;'
        b'Mz$$_#+~<`O<8xSbs-Kj!iO=WnJb*r?W&FKCLzBvVJ@aS?AYw3T<Wqw5+Xj;Gqr=f^8Sk`bStyAe1X3zs7}M=w`ao=yrCG'
        b'VKB&Wyv!y0j@;+qbpG)WGh_DA^>)4DQG5%RgUZLHXYVb4l32s?eHm-is)}y0%u~(rSNw97NlgVA4EaSQ9T~*fy&D66BJ~3'
        b's@WPSSu7F%>h8OxgXPh44OXL3?vKb$0YY}WeIy<M_UY{}tvnsANFyy5PbTAB(r^5{Rt|QDkFt|lPEl?L)WDi@y}2nt6JCd'
        b'#E7Duqd^nBR%f^?_F{;jMgMnp0@620(`?eGkhzq&*9`dKTZw;gr%Sn&jwj(4Q$SX%Xe%a11AlzaNlkCia)7TdD_@p?ed?^'
        b'^H4}0!Wzl3SI&jTk;DdN?r!ML(Toj8Cz0t@V9?7JGuVv59X_4Bj@N?~M2(rx8^#}OmkX0@KX{pb{`XsuUOkP>4BLi$0>XF'
        b'(X^A~b;Cx#+AWEbTrZQAvuUpNI&lC7rhwplDIbPL8duK>5t7ygU1ZrI~YHs$#y@?z@htfctQZ%(se$<L3m|8(&IDxZ>=vk'
        b'aLit7=IYG5^+jXRF-xhuw=hCEl2WKRg`vmsUe)TXwGM-l#nZ$h%yhAZ)eTdN@hQ>-S>Qg!W85EM$zSI$&E*oXAOE6hvci^'
        b'%w*`oEGR;7i=V%x(qfMR9{7Mu)k>64fQ%|@E&nske(!5X)6bMCo@m1vD|)Ze6YaNFyctWG7L=8hr>9wpqTuuCsSumaA_3%'
        b'{GwSh~9k`HU2#iG_9JU0%Rjs=962q2HVny7e&lsYZOpLEkh+z4HH9*yjh(zdbg8^!_6`N+r%JdVL5(NQ9CoG(lr*{TAM<o'
        b'?>B^_<BF|4L{WDav*q_kMfdLYwnIs$`+j13Lc{rIR4pz)R@&S55nH^KrkNE3~zq7orp^0v<en5F3nGTE|FvJ)D@El;UK!H'
        b')>KHhy5HKq;$8hj(ChW0<ONSG6=;x-Fkg7@<-a-@+XshuSR-7iTdvJ3b0+Aya|7hYV&fi|k~kv&QV*@&p#J3;M(sF=!+Z7'
        b'_+;?t*fFJC>=1-yeU}Va#-`qKq!9Hpy{@KcILQ1$@hD8%0%Vwph>7)+oc@Pn4!pk=aFKR@)Vkt<ry?+<k4Q9&;V34it;Nq'
        b'?beQ_$Kgy6Zq&`yK0u(Ap)5BtMOlKYxz5>iVP)bdM-S8%0~niVDlYsBKiksL@N@h|AD{2pi|H|CeYol2taCTtt<2oaNbK6'
        b'$2gE`)n<@~>0zpBpq7jjBn64I~ept&0dMGPmXP|eRKBXFHC7Et_#O{zbp$3`(skb9LH3AG&A*PKQFx^|67LAqVpFjVf*F*'
        b'`!pewx+Ci5;HXGfb^O|2X7RTNaYn(z;M355&8F54xAo%@dXiZ^v)_u!Dg-~j4od_$|O<x;|+@oYsq*O+-qBumQ^eFqU*I('
        b'-L{o=!yxRAry!w$89sWwlxhEhNI-8v7g&4|(yn>6m#?H8NMdA07%LC+g@GzB7xL-VK%H^%{xc3TC0dH?FH)X6hg~STBUY>'
        b'i~F~no!-)A#|DP#Ja-gu!W0uO$mK$lLpT{#{z`6BGkP>!Vz#=<0dFl*_)J87KF0Pn{q`cC_GgKS7v9LAo)ywX@a0urn#;R'
        b'r2u_`bTN~0M;kZ1fpVBbwS>~jd_vMT9U);Cn22Rmd(fWs<Da2jFHKaA41_#3T$MyeGDT%&d7>hs9dre@;R4{L&S8;!#KkG'
        b'L<NnLuw9Y}<ZGjLB-SrtJ-Hy-Z7QKxr4{8vaiDI479#I)&A19$9f@~7I$gRHgrL%pvJJAr)AY*2^G(@X@DN}awT2kVjT__'
        b'U0r_W)HycIttgMP>7Amj~JydRx|%Mmwj$*!Yq+=3?&qNxZVVV7%FU&f$U!%s*|G$+0o7u!{c_48U3ql2xdPym!LFh=F_j>'
        b'%yzdAkqo?~qUWZJ$yBTEM6enFEUQl|MN^DvKvD8Xz_oa%NXWHq;jZ<=ya8k%SduEte#z5i{SER$v%_=POpwQy`sf@wDo+h'
        b'B4o3(Gf2FrsHsqNcU(OX8r<=z&cdGNg%9ERzeqp$r)LSpSU$>Ix|#OcAxU2mIM*1sgDWM97N_{Xw&`DyW!Dq*O9s2InTS!'
        b'dNn3)!-xNid`2f1Mkdk_fjp=Q=M`z4)qbZ8wWXusr<*<?CL4|@7zOXbkUut5;(sB*uWU|aBFG9AN=4H{@LUe5{VTV-wWI0'
        b'LZ&#ipjYoufZo>>0#Sc#N8E$1}GTk8fEYqcLAQ1BObO;*-+HH<^L^0RvYL4HHp~KBS;+>LMzvq+ju*jdJ-g6MLbL}KCmxk'
        b'jZkEZBP*f73%@n)j>#(3|BC$ON;<J@LGkP+()6_->9Pwx2YEHML?mFBaXA|JGAZx`<Sjfg;UgMg^x0{~RtmJR09Bg98Kl('
        b'6a#AW@&41vz=kITr~Rrf0eas!EP6QXtW2nR*E}fq(;XuN488S-hKjnbW?PIV?7<5P2@i=h}9J22}#%D$$@>VdN_<SfD=%p'
        b'ia_8;phd|FN!KIe;zF>%QI+v+PZ`gbOEVOA4EY5$fY)5803#YE=yo`YiRj3`uN*$X?s4q?v%;(v;Oe@MBsW%kE(`8QKb_I'
        b'FsPx2_xi0UoGx_Rtm}TYJk^IFHeNcIY?(3dFrn$eovy(Ye1kx8UI-_LIV{HaDPnG!bnQA$u+Tvv*`@nziRV|ql{!%wJg3_'
        b'u)B_p+#!CU+;d#?F#14Ye%Jd8wXTZo8G|;W*W7?KWXbJj>1c}7xA6MAy_B@%)A6s0q(zWr34t7ExIeskz{GP1KCG)Jfu)!'
        b'BD_W2*lgf?jo&cgCkZo^kc_(~=SR#JbbDz>Gg;iu$-{#mPy-@Fkki5|itYOl^~@7mD6*3kY73tO)f'),
}

def atomic(path, content):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        f.write(content)
    try:
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def commit(changes):
    done = []
    try:
        for path,old,new in changes:
            require(path.read_bytes()==old,'Tokyo changed during patching')
            if old != new:
                atomic(path,new)
                done.append((path,old))
    except (OSError,SystemExit):
        for path,old in reversed(done):
            atomic(path,old)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data',type=Path)
    parser.add_argument('mode',nargs='?',choices=['original'])
    args = parser.parse_args()
    path = args.data/'level6.dat'
    source = path.read_bytes()
    result = patch(source,bool(args.mode))
    changes = []
    for suffix in ROUTES:
        route = args.data/f'k_tokyo_highway_animation_{suffix}.gaf'
        raw = route.read_bytes()
        stock = highway(raw,suffix,True)
        changes.append((route,raw,stock if args.mode else highway(stock,suffix,False)))
    commit(changes+[(path,source,result)])
    print('Tokyo crossroads:', 'original' if args.mode else 'extended')


if __name__=='__main__':
    main()

