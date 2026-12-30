"""Compare the two release builders on identical inputs before publishing."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
for name in ('exe','plus','arcade','wrapper'):
    parser.add_argument(name, type=Path)
parser.add_argument('--portable', type=Path, help='Also compare against a portable release ZIP')
args = parser.parse_args()
inputs = [p.resolve() for p in (args.plus,args.arcade,args.wrapper)]
if inputs[0] == inputs[1] == Path(inputs[0].anchor):
    parser.error('Both sources must be available at once for automated testing.')


def inventory(folder):
    return {p.relative_to(folder) for p in folder.rglob('*') if p.is_file()}


with TemporaryDirectory(prefix='HyperBowl-parity-') as temp:
    a, b = Path(temp)/'Python', Path(temp)/'Standalone'
    # Use the same entry point as Build.cmd with the active Python interpreter.
    subprocess.run([sys.executable,root/'build.py',*inputs,a],check=True)
    subprocess.run([args.exe.resolve(),'--build',*inputs,b],check=True)
    left, right = inventory(a), inventory(b)
    changed = {name for name in left & right if (a/name).read_bytes() != (b/name).read_bytes()}
    differences = (left ^ right) | changed
    if differences or not left:
        raise SystemExit('Builder outputs differ or are empty. Check ' +
                         ', '.join(map(str,sorted(differences))))
    print(f'Both builders produced {len(left)} identical files.')
    if args.portable:
        subprocess.run([sys.executable,root/'Optional/compare_release.py',a,args.portable],check=True)
