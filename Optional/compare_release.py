"""Compare an unpacked game with a portable release without modifying either."""
import argparse
from zipfile import ZipFile
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('game', type=Path)
parser.add_argument('portable', type=Path)
args = parser.parse_args()
actual = {p.relative_to(args.game).as_posix(): p for p in args.game.rglob('*') if p.is_file()}
with ZipFile(args.portable) as z:
    expected = {n.removeprefix('HyperBowl/'): n for n in z.namelist() if not n.endswith('/')}
    if 'Hyperbowl.exe' not in expected:
        raise SystemExit('Expected the HyperBowl portable release ZIP.')
    differences = False
    for name in sorted(expected.keys() | actual.keys()):
        if name not in actual:
            print('Missing', name)
        elif name not in expected:
            print('Extra', name)
        elif actual[name].read_bytes() != z.read(expected[name]):
            print('Changed', name)
        else:
            continue
        differences = True
    if differences:
        raise SystemExit(1)
    print(f'All {len(expected)} files match byte for byte.')
