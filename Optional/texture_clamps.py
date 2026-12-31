"""Print candidate TextureClamps entries for transparent Plus DAT bitmaps."""
import argparse
from pathlib import Path
import re
import struct


def entries(path, axis):
    data = path.read_bytes()
    # Plus bitmap header: record marker, ID, alpha flag, name fragments,
    # dimensions, aspect ratio, mip settings and texture flags.
    for hit in re.finditer(rb'\x01\0\0\0....\x01....\0{4}....', data, re.S):
        pos = hit.end()
        if pos+24 > len(data):
            continue
        width,height,aspect = struct.unpack_from('<IIf', data, pos)
        if not (0 < width <= 4096 and 0 < height <= 4096):
            continue
        if abs(aspect-width/height) > 0.0001:
            continue
        pixels = data[pos+24:pos+24+4*width*height]
        if len(pixels) != 4*width*height or min(pixels[3::4]) == 255:
            continue
        fingerprint = 2166136261
        for value in pixels:
            fingerprint = ((fingerprint ^ value)*16777619) & 0xffffffff
        index = struct.unpack_from('<I', data, hit.start()+4)[0]
        yield f'{path.stem} bitmap {index} = {width}x{height}  {fingerprint:08x}  {axis}'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('files', type=Path, nargs='+')
    parser.add_argument('--axis', choices=['U','V','UV'], default='V',
                        help='Direction to print for each candidate (default V)')
    args = parser.parse_args()
    for path in args.files:
        for line in entries(path, args.axis):
            print(line)
