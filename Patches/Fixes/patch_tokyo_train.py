r"""Fix Tokyo bridge train rotation and prevent overlapping carriages.

  py patch_tokyo_train.py "C:\path\to\Data"           (apply the train fix)
  py patch_tokyo_train.py "C:\path\to\Data" original  (restore original train)

The outbound lead carriage turns correctly at frame 59. A fixed two-frame delay
compresses the train on slower sections, so the following cars use distance
along the route instead. The loop length and reset timing stay intact.
Both trains drop 9 units beneath the track bed during each carriage return.
"""
import argparse
import os
import base64
import math
import struct
import zlib
from pathlib import Path
import tempfile

def rotation(raw, suffix, frame, train=b'2'):
    # Skyline extensions can move the whole train record in level6.dat.
    tag = train + b'to_train_bridge' + suffix + bytes(1)
    if raw.count(tag) != 1:
        raise SystemExit('Unexpected train model. No changes made.')
    base = raw.index(tag) + len(tag)
    if int.from_bytes(raw[base+275:base+279], 'little') != 60:
        raise SystemExit('Unexpected train animation. No changes made.')
    return base + 279 + 52*frame



ORIGINAL = bytes.fromhex(
    '0000803f00000080000000000000000083fc7f3f7d01293c000000807d0129bc83fc7f3f')
FIXED = bytes.fromhex(
    '000080bf000000000000000000000000364e7e3f4a3febbd000000804a3febbd364e7ebf')


# Each original follower repeats the lead route two frames later per car.
# Preserve the exporter rounding differences in Y/Z for byte-exact restore.
ROUNDING = zlib.decompress(base64.b64decode(
    b"eJztkcsJAzEMRN+uifcUXEFwJ5sm0n8r2UMkGAaL3EMERh57pNEH4AQGsAMN2MIfcd/s3vlYF6z+Ef/3wDPwKwJvlmcXzdSozGubgduizuQ2iU1T/rD8T9PJ9yH5Uke11b8lZgT/iHpXM81etG6fyZA4Pfqnp1vfiU+Zu/5rr6u4yuu+Kfat/NRd7WVlznPsvsqbWPdN7FvjMF6l797z+zwdzy99eJ5qP3/jZ+0CvcUF0Q=="))


INCOMING_ROUNDING = zlib.decompress(base64.b64decode(
    b"eJxjZIAANgb8gJEADQPyOOT5oTQzmn3sUJoJjebDIc6EZi66+idM+PUxodmPzkcXJ+QuYvXBwuU/AX2MBMKHGY1G"
    b"14cuPgqGNyAU/+jpCRcYzd8MWN010PkbAEk9BdE="))

CARS = (b'_1', b'_2', b'_3', b'')


# Unmodified lead heights at the first and last route keys.
END_HEIGHTS = {b'1': (5.416943073272705, 11.929048538208008), b'2': (12.082435607910156, 4.9388322830200195)}


def lowered(pair):
    y, z = struct.unpack('<ff', pair)
    return struct.pack('<ff', y - 9.0, z)


def space_train(raw, restore, train, start, rounding):
    result = bytearray(raw)
    lead = rotation(raw, b'_1', 0, train)
    # Unroll the route at the off-screen reset, never across the jump.
    route = [raw[lead+52*(i%60)+40:lead+52*(i%60)+48] for i in range(start, start + 60)]
    # Reconstruct the surface route before computing distances on repeat runs.
    for i, height in zip((0, 59), END_HEIGHTS[train]):
        surface = struct.pack('<f', height) + route[i][4:]
        if route[i] not in (surface, lowered(surface)):
            raise SystemExit('Unexpected lead height. No changes made.')
        route[i] = surface
        pos = lead + 52*((start+i) % 60) + 40
        result[pos:pos+8] = surface if restore else lowered(surface)
    points = [struct.unpack('<ff', pair) for pair in route]
    distances = [0.0]
    for a, b in zip(points, points[1:]):
        distances.append(distances[-1] + math.dist(a, b))
    if not all(1.5 < b-a < 2.3 for a, b in zip(distances, distances[1:])):
        raise SystemExit('Unexpected train route. No changes made.')

    for car, suffix in enumerate(CARS[1:], 1):
        base = rotation(raw, suffix, 0, train)
        for frame in range(60):
            i = (frame - start - 2*car) % 60
            k = ((car-1)*60 + frame)*8
            original = bytes(a ^ b for a, b in zip(route[i], rounding[k:k+8]))
            # Body length 4.43 plus clearance for the inside corners.
            # Continue the first/last tangent while cars wrap separately.
            d = distances[min(i+2*car, 59)] - car*4.53
            d += max(0, i+2*car-59)*(distances[-1]-distances[-2])
            segment = 0
            while segment < 58 and distances[segment+1] < d:
                segment += 1
            fraction = (d-distances[segment])/(distances[segment+1]-distances[segment])
            pair = zip(points[segment], points[segment+1])
            fixed = struct.pack('<ff', *(a + fraction*(b-a) for a, b in pair))
            pos = base + frame*52 + 40
            target = lowered(fixed) if i in (0, 59) else fixed
            if raw[pos:pos+8] not in (original, target):
                raise SystemExit('Unexpected carriage position. No changes made.')
            result[pos:pos+8] = original if restore else target
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('data', type=Path)
    parser.add_argument('mode', choices=('fix', 'original'), default='fix', nargs='?')
    args = parser.parse_args()
    path = args.data / 'level6.dat'
    raw = path.read_bytes()
    offset = rotation(raw, b'_1', 59)
    others = (rotation(raw, b'_2', 1), rotation(raw, b'_3', 3), rotation(raw, b'', 5))
    current = raw[offset:offset+36]
    # Other carriages reach this point on frames 1, 3 and 5 respectively.
    if (len(raw) != 12_000_000 or
            current not in (ORIGINAL, FIXED) or
            any(raw[i:i+36] != FIXED for i in others)):
        raise SystemExit('Unexpected train data. No changes made.')
    target = ORIGINAL if args.mode == 'original' else FIXED
    restore = args.mode == 'original'
    result = space_train(raw, restore, b'1', 0, INCOMING_ROUNDING)
    result = space_train(result, restore, b'2', 20, ROUNDING)
    # Incoming car 3 briefly doubles its turn at the loop boundary.
    turn = rotation(raw, b'_3', 59, b'1')
    source = rotation(raw, b'_1', 55, b'1')
    stock = bytes.fromhex("0000803f00000000000000000000000050f87b3f1ffb34be000000001ffb343e50f87b3f")
    aligned = raw[source:source+36]
    if raw[turn:turn+36] not in (stock, aligned):
        raise SystemExit('Unexpected incoming rotation. No changes made.')
    result[turn:turn+36] = stock if restore else aligned
    result[offset:offset+36] = target
    if raw == result:
        print('Already in requested state.')
        return
    with tempfile.NamedTemporaryFile(dir=args.data, delete=False) as f:
        tmp = Path(f.name)
    try:
        tmp.write_bytes(result)
        if path.read_bytes() != raw:
            raise SystemExit('Level changed while patching. Please retry.')
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)
    print('Restored original train.' if target == ORIGINAL else 'Corrected both trains, including spacing and hidden resets.')


if __name__ == '__main__':
    main()
