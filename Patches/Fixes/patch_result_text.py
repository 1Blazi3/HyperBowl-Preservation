r"""Enable Arcade's GUTTER and OUT OF TIME result animations in Plus.

  py patch_result_text.py "D:\Games\HyperBowl"
  py patch_result_text.py "D:\Games\HyperBowl" original

Both groups are already loaded by v5-commonscenes.enc. Use the same
zero-score flag as the result sound routine and keep Plus playback timing.
"""
import argparse
from pathlib import Path
from struct import pack


def relative(target, following):
    return pack('<i', target - following)


# File offsets equal RVAs in the supported Plus code section.
# The 15 bytes following the sound routine's ret 4 are alignment padding.
ZERO = 0x107c1
SELECT = 0x1087f
PUSH = 0x10898
SKIP = 0x10aa4
ORIGINAL = bytes.fromhex('83f8fd741083f8fe0f851702000068da000000eb0568db000000')

# EAX is zero. A clear gutter flag sets carry, selecting 222 instead of 221.
ZERO_CODE = (bytes.fromhex('80 bb a4 0f 00 00 01 14 dd e9')
             + relative(PUSH, ZERO + 14) + b'\x90')
# Map -3 and -2 to 0 and 1. The unsigned check rejects every other
# nonzero result. Flip bit zero to select Spare (219) or Strike (218).
SELECT_CODE = (bytes.fromhex('85 c0 0f 84') + relative(ZERO, SELECT + 8)
               + bytes.fromhex('83 c0 03 83 f8 01 0f 87') + relative(SKIP, SELECT + 20)
               + bytes.fromhex('34 01 04 da 90 50'))


def patch_result_text(image, enabled=True):
    if (image[ZERO-3:ZERO] != bytes.fromhex('c20400')
            or image[0x10655:0x1065b] != bytes.fromhex('8a85a40f0000')
            or image[0x10899:0x1089e] != bytes.fromhex('e892ce0100')):
        raise ValueError('Unexpected Plus result routines. Nothing changed.')
    original = (b'\x90' * 15, ORIGINAL)
    patched = (ZERO_CODE, SELECT_CODE)
    current = (image[ZERO:ZERO+15], image[SELECT:PUSH+1])
    if current not in (original, patched):
        raise ValueError('Unknown result animation code. Nothing changed.')
    out = bytearray(image)
    out[ZERO:ZERO+15], out[SELECT:PUSH+1] = patched if enabled else original
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('game', type=Path)
    parser.add_argument('mode', nargs='?', choices=('apply', 'original'), default='apply')
    args = parser.parse_args()
    exe = args.game / 'Hyperbowl.exe' if args.game.is_dir() else args.game
    before = exe.read_bytes()
    after = patch_result_text(before, args.mode == 'apply')
    if before != after:
        exe.write_bytes(after)
    print('Result animations set to', args.mode)
