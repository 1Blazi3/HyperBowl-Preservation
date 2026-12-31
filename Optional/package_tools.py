"""Package only the builder files. Never include input media or built games."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import argparse

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('output', type=Path)
args = parser.parse_args()
files = ['LICENSE','README.md','Builder/README.md','Build.cmd','build.py','builder_gui.py','Optional/package_gui.py','Builder/manifest.json',
         'Patches/README.md','Optional/README.md','Optional/compare_release.py','Optional/check_parity.py',
         'Optional/texture_clamps.py','Optional/package_tools.py','Optional/SettingsDLL/build_menu.cmd']
for mask in ('Builder/*.py','Builder/layouts/*.zlib','Patches/*/patch_*.py','Patches/Fixes/*.zlib',
             'Optional/SettingsDLL/*.cpp','Optional/SettingsDLL/*.h'):
    files.extend(sorted(p.relative_to(root).as_posix() for p in root.glob(mask)))
files.extend('Builder/Runtime/'+name for name in ('HyperBowl.ini','dgVoodoo.conf','BowlSettings.dll'))
with ZipFile(args.output, 'x', compression=ZIP_DEFLATED) as out:
    for name in files:
        out.write(root/name, name)
print(f'Packaged {len(files)} files in {args.output}')
