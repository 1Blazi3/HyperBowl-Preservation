r"""Fix distorted geometry on the San Francisco bridge in HyperBowl Plus.

  py patch_sf_bridge_mesh.py "C:\path\to\Data"           (apply the fix by default)
  py patch_sf_bridge_mesh.py "C:\path\to\Data" apply     (split the bridge into three meshes)
  py patch_sf_bridge_mesh.py "C:\path\to\Data" original  (restore the single mesh)

The Arcade bridge has 1,824 vertices in a single mesh. Plus can transform
up to 1,575 vertices per mesh. Exceeding that limit can cause parts of
the bridge to stretch across the screen.

The patch splits the bridge in level5.dat into three meshes with 544, 841
and 494 vertices. Each fits within the Plus limit. The pieces share some
vertices along their edges, so the bridge keeps its original shape.

Keep bridge_layout.zlib beside this script. If you use the widescreen
bridge extension (patch_sf_bridge.py), apply it after this fix and undo
it before restoring the single mesh. The extension also controls traffic.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import tempfile
import zlib

COUNT, START = 2015812, 2016135
END = (2219667, 2220009)
TAIL = (7574985, 7575327)
HASH = ('d0c8fcb65d3ce23d1bdf020186444bcb3be9b2caeec2cf710d274e6a0ba5c60b',
        '054c61d3e85ab255e5930141467c218c8cdab8e6c319fdae7925d869f50ad39c')
PARTS = ((1222,500,52495), (1231,553,2900), (1233,408,2040))
TOTALS = (1824,1714,1253)
SIZES = (12,8,12)
WORD = struct.Struct('<I')
BOUNDS = bytes.fromhex('7d06e3c240b4f3bf24c6aac112f6c2422877084359fc33421c521443')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def layout():
    # Original indices, attributes absent from all three pieces, and the
    # exact shared-object references affected by adding the two mesh IDs.
    raw = Path(__file__).with_name('bridge_layout.zlib').read_bytes()
    require(hashlib.sha256(raw).hexdigest() ==
            '33038fe1061ff65594294dc5f092c4bda094e2b79fbedca583e08f8d1c1f0cb5',
            'Wrong bridge layout file.')
    return json.loads(zlib.decompress(raw))


def read_mesh(data, start):
    counts = struct.unpack_from('<3I', data, start+30)
    p = start+42
    arrays = []
    for count,size in zip(counts,SIZES):
        arrays.append([data[i:i+size] for i in range(p,p+count*size,size)])
        p += count*size
    count,length = struct.unpack_from('<II',data,p)
    p += 8
    faces = []
    for _ in range(count):
        stop = p+16+12*data[p+6]
        faces.append(data[p:stop])
        p = stop
    require(sum(map(len,faces))==length,'Invalid bridge face list.')
    return arrays,faces,p


def remap(face, maps):
    out = bytearray(face)
    for pos in range(16,len(face),12):
        for axis,idx in enumerate(struct.unpack_from('<3H',face,pos)):
            if idx!=65535:
                struct.pack_into('<H',out,pos+2*axis,maps[axis][idx])
    return out


def serialize(header,arrays,faces,materials,bounds,trailer):
    body = b''.join(faces)
    return (header+struct.pack('<3I',*map(len,arrays))+
            b''.join(b''.join(row) for row in arrays)+
            struct.pack('<II',len(faces),len(body))+body+materials+bounds+trailer)


def split(data, plan):
    arrays,faces,p = read_mesh(data,START)
    result = bytearray()
    first = 0
    for (index,count,length),ids in zip(PARTS,plan['parts'],strict=True):
        selected = [[row[i] for i in order] for row,order in zip(arrays,ids)]
        local = [{old:new for new,old in enumerate(order)} for order in ids]
        subset = [remap(f,local) for f in faces[first:first+count]]
        vertices = [struct.unpack('<3f',v) for v in selected[0]]
        box = [fn(axis) for fn in (min,max) for axis in zip(*vertices)]
        bounds = struct.pack('<7f',*box,max(math.hypot(*v) for v in vertices))
        header = data[START:START+8]+WORD.pack(index)+data[START+12:START+30]
        result += serialize(header,selected,subset,data[p:p+length],bounds,data[END[0]-331:END[0]])
        first += count
        p += length
    require(p+359==END[0] and first==len(faces),'Bridge boundary mismatch.')
    return result


def merge(data, plan):
    arrays = [[None]*n for n in TOTALS]
    for row,missing in zip(arrays,plan['unused']):
        for idx,raw in missing:
            row[idx] = bytes.fromhex(raw)
    faces,materials = [],bytearray()
    p = START
    for (_,count,length),ids in zip(PARTS,plan['parts'],strict=True):
        part,subset,p = read_mesh(data,p)
        require(len(subset)==count,'Unexpected bridge piece.')
        for row,values,order in zip(arrays,part,ids):
            for idx,value in zip(order,values,strict=True):
                row[idx] = value
        faces.extend(remap(f,ids) for f in subset)
        materials += data[p:p+length]
        p += length+359
    require(p==END[1],'Bridge boundary mismatch.')
    return serialize(data[START:START+30],arrays,faces,materials,BOUNDS,data[p-331:p])


def references(data,plan,restore):
    # Work in single-mesh offsets on both paths. The later records move by
    # 342 bytes, but only the verified reference words within them change.
    for pos,original in plan['refs']:
        shifted = original+1+(original>=1232)
        before,after = (shifted,original) if restore else (original,shifted)
        require(WORD.unpack_from(data,pos)[0]==before,f'Unexpected resource reference at {pos}.')
        WORD.pack_into(data,pos,after)


def patch(raw, restore=False):
    require(len(raw)==8000000 and raw[COUNT+8:COUNT+15]==b'bridge\0','Expected converted level5.dat.')
    count = WORD.unpack_from(raw,COUNT)[0]
    require(count in (1,3),'Unexpected bridge group.')
    current = int(count==3)
    target = int(not restore)
    if current and WORD.unpack_from(raw,2118297)[0]==1017:
        if restore:
            raise ValueError('Restore Widescreen Enhancements/patch_sf_bridge.py with original first.')
        return raw
    require(hashlib.sha256(raw[START:END[current]]).hexdigest()==HASH[current],
            'Unknown bridge edits. Nothing changed.')
    if current==target:
        return raw
    plan = layout()
    data = bytearray(raw)
    if not restore:
        require(not any(raw[TAIL[0]:TAIL[1]]),'Bridge requires 342 bytes of free padding.')
        references(data,plan,False)
    bridge = merge(data,plan) if restore else split(data,plan)
    # Keep all other level edits, including any bytes beyond the padding used.
    data[START:TAIL[1]] = bridge+data[END[current]:TAIL[current]]+bytes(TAIL[1]-TAIL[target])
    WORD.pack_into(data,COUNT,1 if restore else 3)
    if restore:
        references(data,plan,True)
    require(len(data)==len(raw) and hashlib.sha256(data[START:END[target]]).hexdigest()==HASH[target],
            'Bridge verification failed.')
    return bytes(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('data',type=Path)
    parser.add_argument('mode',choices=('apply','original'),nargs='?',default='apply')
    args = parser.parse_args()
    path = args.data/'level5.dat'
    raw = path.read_bytes()
    try:
        result = patch(raw,args.mode=='original')
    except ValueError as exc:
        raise SystemExit(str(exc))
    if result==raw:
        print('Bridge mesh fix already in requested state.')
        return
    with tempfile.NamedTemporaryFile(dir=args.data,delete=False) as tmp:
        pending = Path(tmp.name)
    try:
        pending.write_bytes(result)
        if path.read_bytes()!=raw:
            raise SystemExit('Level changed during patching. Please retry.')
        os.replace(pending,path)
    finally:
        pending.unlink(missing_ok=True)
    print('Bridge mesh fix restored.' if args.mode=='original' else 'Bridge mesh fix applied.')


if __name__=='__main__':
    main()
