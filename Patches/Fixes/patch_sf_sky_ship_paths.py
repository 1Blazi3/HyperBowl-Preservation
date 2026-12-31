r"""Continue the SF sky ships past the bridge using their existing idle frames
  causing blackdots/lines in the bridge.

  py patch_sf_sky_ship_paths.py "C:\path\to\Data"
  py patch_sf_sky_ship_paths.py "C:\path\to\Data" original

Only level5.dat is edited. No change to the ship count, models or loop time.
"""
import hashlib
import math
import os
from pathlib import Path
import struct
import sys
import tempfile

# Relative to the sky_ships root so the bridge extension can move this tree.
# Each formation has twelve staggered starts. The last one finishes at key 29.
NODES = (2608,4904,7500,9979,12278,14877,17356,19655,22254,24733,27032,29631,
         34057,36355,38953,41434,43735,46336,48817,51118,53719,56200,58501,61102)
STARTS = (0,1,2,4,5,6,8,9,10,12,13,15)
KEY = struct.Struct('<12fI')
ORIGINAL = 'af917385b26b274b4951a25768b6e4a7ddbd4c4ca08ce2f8a0efc782ffedcdb8'


def flight(core, start):
    # Keep all 15 moving keys byte-for-byte. The player interpolates 29
    # intervals, so the final key must coincide with the first.
    ring = [None]*29
    for i, key in enumerate(core):
        ring[(start+i)%29] = key
    first, second = map(KEY.unpack, core[:2])
    last, prev = map(KEY.unpack, core[-1:-3:-1])
    pos = list(last[9:12])
    speed = math.dist(pos,prev[9:12])
    heading = math.atan2(last[8], last[2])
    pitch = math.asin(last[5])

    # Steer towards the right edge, then past the camera. Keep the two
    # formations on their own grades and smoothly build up departure speed.
    for i in range(1,11):
        t = i/10
        blend = t*t*(3-2*t)
        yaw = heading + (math.radians(58)-heading)*blend
        angle = pitch*(1-.65*blend)
        c,s = math.cos(yaw), math.sin(yaw)
        v,h = math.sin(angle), math.cos(angle)
        forward = (c*h,v,s*h)
        step = speed + (34-speed)*blend
        pos = [x+step*y for x,y in zip(pos,forward)]
        ring[(start+14+i)%29] = KEY.pack(s,-c*v,c*h, 0,h,v, -c,-s*v,s*h, *pos,1)

    # Cross underneath the scene so the loop never cuts backwards across
    # the sky. Approach the first key along its original incoming velocity.
    def approach(n):
        return [x+n*(x-y) for x,y in zip(first[9:12],second[9:12])]
    back = approach(3)
    ring[(start+25)%29] = KEY.pack(*last[:9],pos[0],-180,pos[2],1)
    ring[(start+26)%29] = KEY.pack(*first[:9],back[0],-180,back[2],1)
    for n in (2,1):
        ring[(start-n)%29] = KEY.pack(*first[:9],*approach(n),1)
    return b''.join(ring+[ring[0]])


def patch(raw, restore=False):
    tag = struct.pack('<I',9)+b'sky_ships\0'
    if len(raw)!=8_000_000 or raw.count(tag)!=1:
        sys.exit('Expected the converted San Francisco level5.dat.')
    root = raw.index(tag)+len(tag)
    data = bytearray(raw)
    # Every stock hold uses the exact last pose, including rotation. This
    # lets us reconstruct the original without external files or a backup.
    digest = hashlib.sha256()
    for index, delta in enumerate(NODES):
        p = root+delta+279
        if (raw[p-8:p]!=struct.pack('<II',1,30) or
                raw[p+1560:p+1568]!=struct.pack('<If',30,15)):
            sys.exit('Unexpected sky ship controller. Nothing changed.')
        current = raw[p:p+1560]
        start = STARTS[index%12]
        core = [current[i*52:i*52+52] for i in range(start,start+15)]
        original = core[-1]*start+b''.join(core)+core[-1]*(15-start)
        digest.update(original)
        updated = flight(core,start)
        if current not in (original,updated):
            sys.exit('An existing sky ship path was modified. Nothing changed.')
        data[p:p+1560] = original if restore else updated
    if digest.hexdigest()!=ORIGINAL:
        sys.exit('Unrecognised SF sky ship animation. Nothing changed.')
    return bytes(data)


def main():
    if len(sys.argv) not in (2,3) or (len(sys.argv)==3 and sys.argv[2].lower()!='original'):
        sys.exit(__doc__)
    path = Path(sys.argv[1])/'level5.dat'
    raw = path.read_bytes()
    restore = len(sys.argv)==3
    result = patch(raw, restore)
    if result==raw:
        print('Sky ships already in requested state.')
        return
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as handle:
        temp = Path(handle.name)
    try:
        temp.write_bytes(result)
        if path.read_bytes()!=raw:
            sys.exit('Level changed during patching. Nothing replaced.')
        os.replace(temp,path)
    finally:
        temp.unlink(missing_ok=True)
    print('Original sky ships restored.' if restore else 'Extended both SF sky ship formations.')


if __name__=='__main__':
    main()
