r"""Outline the two San Francisco gutter signs, or restore their opaque textures.

  py patch_sf_gutter_signs.py "C:\path\to\Data"
  py patch_sf_gutter_signs.py "C:\path\to\Data" original

Find the named textures independently of the bridge and traffic layout.
"""
import argparse
import hashlib
import math
import os
from pathlib import Path
import struct
import tempfile

# Input and output hashes cover just the flags, texture header and mip chain.
SIGNS = {
    b's_gutter_r': ('7ceb492c069bd82681e2ea47c79fac207d71a7f13a6d5bb31bda6690fdd71586',
                    'b138df6fb11e1472bcefd2e0aeeb0fb7e609450fd0b52bb6ebb3a512d1ccf9be'),
    b's_gutter_l': ('fc64158e95b1912ddd8a6a30602897c391436edf40da0b8c70be03783ae081c2',
                    'a71d749be8d5fb66ed8ae65a8e0002df1ded12998f5c3967233cb8e30dd0da50')
}


def patch(raw,restore=False):
    if len(raw)!=8000000:
        raise ValueError('Expected converted San Francisco level5.dat.')
    out=bytearray(raw)
    for name,hashes in SIGNS.items():
        tag=name+b'\0'
        offset=raw.find(tag)-21936
        if offset<0 or raw.count(tag)!=1:
            raise ValueError('Missing or ambiguous gutter sign.')
        start=offset+37
        end=start+21840
        digest=hashlib.sha256(raw[offset:end]).hexdigest()
        if digest not in hashes:
            raise ValueError('Unknown gutter texture. Nothing changed.')
        if digest==hashes[not restore]:
            continue
        if restore:
            out[offset]=0
            out[start+3:end:4]=bytes([255])*5460
            # The outline operation changes one RGB column on each sign.
            inner,body,last=(125,204,150) if name==b's_gutter_r' else (2,155,115)
            for y in range(2,30):
                pos=start+512*y+4*inner
                out[pos:pos+3]=bytes([body if y<29 else last])*3
        else:
            outline(raw,out,offset,name)
        if hashlib.sha256(out[offset:end]).hexdigest()!=hashes[not restore]:
            raise ValueError('Gutter sign verification failed.')
    return bytes(out)


def write_gutter_alpha(output,start,rows):
    # Derive each binary-alpha mip from coverage of the full-size silhouette.
    pos=start
    for scale in (1,2,4,8,16,32):
        for y in range(0,32,scale):
            for x in range(0,128,scale):
                coverage=sum(max(0,min(x+scale,b)-max(x,a)) for a,b in rows[y:y+scale])
                guard=x in (0,128-scale)
                output[pos+3]=255 if not guard and coverage*2>=scale*scale else 0
                pos+=4
    assert pos==start+21840


def outline(original,out,offset,name):
    out[offset]=1  # texture flag as used on SF trees and wire
    start=offset+37
    pixels=original[start:start+16384]
    assert set(original[start+3:start+21840:4])=={255}
    # Both signs have one continuous light panel per scanline. Keep every
    # pixel between its edges, even the very dark ink of the lettering.
    panel=[]
    for y in range(32):
        row=pixels[y*512:(y+1)*512:4]
        light=[x for x,v in enumerate(row) if v>=108]
        panel.append((min(light),max(light)+1) if light else (0,0))
    assert all(right-left>85 for left,right in panel[2:30])
    assert panel[:2]+panel[-2:]==[(0,0)]*4
    rear_on_right=name==b's_gutter_r'
    assert (panel[2][0]-panel[15][0]>20)==rear_on_right
    assert (panel[15][1]-panel[2][1]>20)==(not rear_on_right)
    # The straight edges already have two black texels in the source.
    # Keep the two-texel reach on axis-aligned edges. Include the nearest
    # diagonal neighbours too, so the stair-stepped slope reads as thick.
    rows=[]
    edge,inner=(127,125) if rear_on_right else (0,2)
    for y in range(32):
        spans=[]
        for row in range(max(0,y-2),min(32,y+3)):
            first,last=panel[row]
            if first<last:
                reach=math.isqrt(5-(row-y)**2)
                spans.append((first-reach,last+reach))
        left=max(1,min(a for a,_ in spans))
        right=min(127,max(b for _,b in spans))
        # Shift the rear black edge one texel inwards. Copy the original
        # black into the exposed inner column to keep a two-texel border
        # while leaving a transparent guard against wraparound filtering.
        line=start+y*512
        out[line+4*inner:line+4*inner+3]=original[line+4*edge:line+4*edge+3]
        rows.append((left,127) if rear_on_right else (1,right))
    write_gutter_alpha(out,start,rows)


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
        print('Gutter sign enhancement already in requested state.')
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
    print('Gutter sign enhancement restored.' if args.mode=='original' else 'Gutter sign enhancement applied.')


if __name__=='__main__':
    main()
