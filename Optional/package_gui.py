"""Create the single-file Windows GUI with the current patch defaults."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parents[1]
with TemporaryDirectory() as work:
    args = [sys.executable,'-m','PyInstaller','--onefile','--windowed','--noupx',
            '--name','HyperBowl Builder','--paths',str(root/'Builder'),
            '--distpath',str(root.parent),'--specpath',work,'--workpath',work,
            '--hidden-import','cmath','--hidden-import','base64']
    for name in ('Builder/Runtime','Builder/layouts','Patches','Builder/manifest.json'):
        dest = {'Builder/manifest.json':'Builder', 'Builder/layouts':'layouts'}.get(name, name)
        args.extend(['--add-data',str(root/name)+';'+dest])
    subprocess.run(args+[str(root/'builder_gui.py')],check=True)
