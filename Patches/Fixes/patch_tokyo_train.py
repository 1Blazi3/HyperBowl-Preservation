r"""Correct a single reversed frame on Tokyo's lead bridge train carriage.

  py patch_tokyo_train.py "C:\path\to\Data"           (apply the train fix)
  py patch_tokyo_train.py "C:\path\to\Data" original  (restore original rotation)

The patch updates the 36-byte rotation matrix for frame 59 in level6.dat.
Restoring puts back the original rotation. Other level edits stay intact.
"""
import argparse
import os
from pathlib import Path
import tempfile

def rotation(raw, suffix, frame):
    # Skyline extensions can move the whole train record in level6.dat.
    tag = b'2to_train_bridge' + suffix + bytes(1)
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
    if current == target:
        print('Already in requested state.')
        return
    with tempfile.NamedTemporaryFile(dir=args.data, delete=False) as f:
        tmp = Path(f.name)
    try:
        tmp.write_bytes(raw[:offset] + target + raw[offset+36:])
        if path.read_bytes() != raw:
            raise SystemExit('Level changed while patching. Please retry.')
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)
    print('Restored original rotation.' if target == ORIGINAL else 'Corrected train rotation.')


if __name__ == '__main__':
    main()
