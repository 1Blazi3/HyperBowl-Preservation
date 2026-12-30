"""Read known installation media into temporary folders without launching setup."""
import hashlib
import shutil
import os
from pathlib import Path
import struct
import subprocess
import zipfile

from convert_assets import ARCADE_INPUTS, PLUS_INPUTS

ARCADE_CD_ROM = 'e0f8cdc85e0634ec5af50c8d743ed93c8f7dfd2a0a9412e0f380226ef63973b7'
ISOS = {
    'Arcade': {ARCADE_CD_ROM, 'ab476086cff0b1e30f2ad0883deab6418303961aa20f3aa13375ca47d327b49e'},
    'Plus': {'3ba253851fdbb2d3ac72ed1e0a8904ab777d7b3f2f0a4d3658337938037c921e',
             '364617de763db942ede44174aeb19c0fef78fe1ce65a97d15893cce0934456bf'},
}
DOWNLOAD = '96acad36cda37311e884b0f3446d4bc988d2ba0c4507d9dad896a2e2e0a3f859'


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024), b''):
            h.update(block)
    return h.hexdigest()


def cabinet(data):
    # The 111d bootstrapper embeds an MSI structured storage file.
    # Follow the cabinet's sector chain, including extended FAT pages.
    start = data.index(b'MSCF')
    base = data.rindex(bytes.fromhex('d0cf11e0a1b11ae1'), 0, start)
    def words(offset, count):
        return struct.unpack_from('<%dI' % count, data, offset)
    def sector(n):
        return base + (n + 1) * 512
    count = words(base+44, 1)[0]
    pages = list(words(base+76, 109))
    page, more = words(base+68, 2)
    for _ in range(more):
        row = words(sector(page), 128)
        pages.extend(row[:-1])
        page = row[-1]
    fat = [x for page in pages[:count] for x in words(sector(page),128)]
    n = (start-base)//512 - 1
    size = words(start+8, 1)[0]
    result = bytearray()
    while len(result) < size:
        result.extend(data[sector(n):sector(n)+512])
        n = fat[n]
    return result[:size]


def windows_tool(name, *args):
    tool = Path(os.environ['SystemRoot'])/'System32'/name
    if not tool.is_file():
        raise ValueError(f'{name} is missing. Try the installed folder or ZIP instead.')
    subprocess.run([tool, *args], check=True, stdout=subprocess.DEVNULL,
                   stderr=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW)


def download(path, work, required):
    if digest(path) != DOWNLOAD:
        raise ValueError('Expected HyperSetup-111d.exe. UpdateCD and hb-sp2fix are not full installers.')
    cab = work/'arcade.cab'
    cab.write_bytes(cabinet(path.read_bytes()))
    files = work/'cabinet'
    files.mkdir()
    windows_tool('expand.exe', '-F:*', cab, files)
    # MSI uses shortened identifiers. Match by content, including identical copies.
    by_hash = {digest(p):p for p in files.iterdir() if p.is_file()}
    dest = work/'Arcade'
    (dest/'Data').mkdir(parents=True)
    for name, expected in required.items():
        if expected not in by_hash:
            raise ValueError(f'Download is missing {name}')
        (dest/name).write_bytes(by_hash[expected].read_bytes())
    return dest


def source(path, edition, work, record):
    print(f'Checking {edition} input  {path}', flush=True)
    arcade = edition == 'Arcade'
    required = {rel:h for _, kind, rel, h in record['files'] if kind == edition}
    required.update({'Data/'+n:h for n,h in (ARCADE_INPUTS if arcade else PLUS_INPUTS).items()})
    if not arcade:
        required['Hyperbowl.exe'] = record['stock']
    if path.is_dir():
        folder = path.parent if path.name.lower() == 'data' else path
        # Optical discs and mounted images expose the same directory trees.
        paths = ('HyperSrc','program files/HyperSrc','HyperDist','hypercd/HyperDist') if arcade else ('Games/HyperBowl','PLUS!/Games/HyperBowl')
        if not (folder/'Data/common.dat').is_file():
            folder = next((path/sub for sub in paths if (path/sub/'Data/common.dat').is_file()), None)
            if folder is None:
                raise ValueError(f'No {edition} game data found in {path}. Check the disc or game folder.')
        if path == Path(path.anchor):
            # Cache only required files so the drive can be reused for disc two.
            cached = work/edition
            (cached/'Data').mkdir(parents=True)
            for name in required:
                shutil.copyfile(folder/name, cached/name)
            folder = cached
    elif not path.is_file():
        raise ValueError(f'Cannot find {edition} source {path}')
    elif path.suffix.lower() == '.zip':
        folder = work/edition
        (folder/'Data').mkdir(parents=True)
        with zipfile.ZipFile(path) as z:
            prefix = 'hypercd/HyperDist/' if arcade else 'PLUS!/Games/HyperBowl/'
            members = {n.lower():n for n in z.namelist()}
            for name in required:
                entry = members.get((prefix+name).lower())
                if not entry:
                    raise ValueError(f'{edition} ZIP needs {prefix}{name}')
                (folder/name).write_bytes(z.read(entry))
    elif path.suffix.lower() == '.iso':
        checksum = digest(path)
        if checksum not in ISOS[edition]:
            raise ValueError(f'Unrecognised {edition} disc. Try the game folder from the disc.')
        sub = 'program files/HyperSrc' if arcade else 'Games/HyperBowl'
        if checksum == ARCADE_CD_ROM:
            sub = 'HyperSrc'
        windows_tool('tar.exe', '-xf', path, '-C', work, sub+'/Data' if arcade else sub)
        folder = work/sub
    elif arcade and path.suffix.lower() == '.exe':
        folder = download(path, work, required)
    else:
        raise ValueError(f'Unsupported {edition} input. See README.md for compatible files.')
    for name, expected in required.items():
        if not (folder/name).is_file() or digest(folder/name) != expected:
            raise ValueError(f'{edition} file missing or wrong version: {name} in {folder}')
    return folder
