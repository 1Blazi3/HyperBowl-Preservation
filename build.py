"""Build a portable HyperBowl folder using local game files."""
import argparse
import json
from pathlib import Path
import shutil
import struct
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, BadZipFile

ROOT = Path(__file__).resolve().parent
ENGINE = ROOT/'Builder'
sys.dont_write_bytecode = True
sys.path.insert(0, str(ENGINE))
from convert_assets import convert_assets
from banner import finish_banner
from executable import patch_image, verify
from sources import source, digest


WRAPPER = '8f711a0cadd8d9b74a5092c2cc2805a07c5ace9940d5acd5e2eaf8007c979b9f'
FIXES = (
    'patch_lobby_geometry.py', 'patch_classic_geometry.py',
    'patch_sf_bridge_mesh.py', 'patch_sf_sky_ship_paths.py',
    'patch_sf_truck_lighting.py', 'patch_sf_geometry.py',
    'patch_tokyo_train.py', 'patch_tokyo_geometry.py', 'patch_high_seas_geometry.py', 'patch_rome_geometry.py',
)
ENHANCEMENTS = (
    'patch_sf_gutter_signs.py', 'patch_sf_bridge.py', 'patch_sf_sky.py',
    'patch_tokyo_sky.py', 'patch_tokyo_crossroads.py', 'patch_tokyo_traffic.py',
    'patch_rome_sky.py', 'patch_rome_aqueduct.py', 'patch_yosemite_butterflies.py',
    'patch_classic_walls.py', 'patch_scoreboard.py', 'patch_ScreenTransition.py',
    'patch_text_animations.py', 'patch_trophy_disc.py',
)
PATCHES = ([Path('Fixes')/name for name in FIXES] +
           [Path('Widescreen Enhancements')/name for name in ENHANCEMENTS])


def check_inventory(data,record):
    expected = {name for name, *_ in record['files']}
    # Tokyo traffic installs separate animation files for each phase.
    two = {f'hbt{i:02}{phase}.gaf' for i in range(1,35) for phase in 'ab'}
    three = {f'hb3{i:02}{phase}.gaf' for i in range(1,35) for phase in 'abc'}
    actual = {p.name for p in data.iterdir() if p.is_file()}
    if actual not in (expected,expected|two,expected|three):
        raise ValueError('Incomplete or unexpected game data')
    scene = (data/'v5-tokyoscene6.enc').read_bytes().translate(bytes(range(255,-1,-1)))
    installed = actual-expected
    referenced = {row.split()[1].decode('ascii')+'.gaf' for row in scene.splitlines()
                  if row.split()[:1]==[b'anim_load'] and row.split()[1].startswith((b'hbt',b'hb3'))}
    if installed!=referenced or any(not (data/name).stat().st_size for name in installed):
        raise ValueError('Tokyo animations and scene references disagree')
    print(f'Checked {len(actual)} data files.',flush=True)


def title_logo(data):
    image = bytearray(data)
    finish_banner(image)
    pos = image.index(b'polyhedron-67\0', image.index(b'logo_start_v7v7')) + 11348
    if image[pos+349579:pos+349593] != b'hyperbowl_text':
        raise ValueError('Unexpected title texture')
    for width in (256,128,64,32,16,8):
        for y in range(width):
            for x in (0,width-1):
                image[pos+4*(y*width+x)+3] = 0
        pos += width*width*4
    return image


def build(plus, arcade, wrapper, output, swap=None, *, clock='classic'):
    if not __debug__:
        raise ValueError('Run Python without -O so all conversion checks are active.')
    if output.exists():
        raise ValueError(f'Choose a new output folder. Already exists: {output}')
    if any(output.is_relative_to(p.parent if p.name.lower() == 'data' else p)
           for p in (plus,arcade) if p.is_dir()):
        raise ValueError('Choose an output folder outside the source games.')
    if not wrapper.is_file() or digest(wrapper) != WRAPPER:
        raise ValueError('Please supply the original dgVoodoo2_87_8.zip file.')
    record = json.loads((ENGINE/'manifest.json').read_text())
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent, prefix='hb-build-') as temp:
        work = Path(temp)
        same_disc = plus == arcade == Path(plus.anchor)
        plus = source(plus, 'Plus', work, record)
        if same_disc:
            if swap is None:
                input('Insert the Arcade disc, then press Enter.')
            else:
                swap()
        arcade = source(arcade, 'Arcade', work, record)
        converted = work/'Converted'
        convert_assets(plus, arcade, converted, record)
        roots = {'Plus':plus, 'Arcade':arcade, 'Converted':converted}
        game = work/'Game'
        data = game/'Data'
        data.mkdir(parents=True)
        print('Preparing game files and display settings', flush=True)
        exe = patch_image(plus, record, len(record['stages']))
        for name, kind, rel, expected in record['files']:
            if name != Path(name).name:
                raise ValueError(f'Invalid output name {name}')
            raw = verify((roots[kind]/rel).read_bytes(), expected, rel)
            if name.lower() == 'common.dat':
                raw = title_logo(raw)
                if len(raw) != struct.unpack_from('<I',exe,0x14af9)[0]:
                    raise ValueError('Unexpected loading progress size')
            (data/name).write_bytes(raw)
        for name in ('BowlSettings.dll','HyperBowl.ini','dgVoodoo.conf'):
            shutil.copyfile(ENGINE/'Runtime'/name, game/name)
        with ZipFile(wrapper) as z:
            for name in ('D3DImm.dll','DDraw.dll'):
                (game/name).write_bytes(z.read('MS/x86/'+name))
        for patch in PATCHES:
            # Run the bundled scripts without a separate Python installation.
            previous = sys.argv
            try:
                script = ROOT/'Patches'/patch
                print(f'Applying {patch}',flush=True)
                sys.argv = [str(script), str(data)]
                runpy.run_path(str(script), run_name='__main__')
            except SystemExit as exc:
                if exc.code not in (None, 0):
                    raise ValueError(f'{patch}: {exc}') from exc
            finally:
                sys.argv = previous
        check_inventory(data,record)
        print('Mixing lobby sound previews', flush=True)
        runpy.run_path(str(ROOT/'Builder'/'lobby_sounds.py'))['apply'](data)
        print(f'Applying game clock ({clock})', flush=True)
        timing = runpy.run_path(str(ROOT/'Patches'/'Fixes'/'patch_game_clock.py'))
        image = timing['patch_clock'](exe, clock)
        print('Enabling Arcade gutter and timeout animations', flush=True)
        results = runpy.run_path(str(ROOT/'Patches'/'Fixes'/'patch_result_text.py'))
        image = results['patch_result_text'](image)
        print('Installing six-lane attract mode', flush=True)
        attract = runpy.run_path(str(ENGINE/'attract.py'))
        attract['prepare'](data)
        image = attract['patch_image'](image, data)
        struct.pack_into('<I', image, 0x14af9, (data/'common.dat').stat().st_size)
        (game/'Hyperbowl.exe').write_bytes(image)
        game.rename(output)
    print(f'Build complete. Run {output/"Hyperbowl.exe"}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plus', nargs='?', help='Plus game folder, ZIP or ISO')
    parser.add_argument('arcade', nargs='?', help='Arcade folder, ZIP, ISO or HyperSetup-111d.exe')
    parser.add_argument('wrapper', nargs='?', help='dgVoodoo2_87_8.zip')
    parser.add_argument('output', nargs='?', help='New game folder')
    parser.add_argument('--clock', choices=('classic', 'realtime', 'original'),
                        default='classic', help='Classic 1.06x (default), real time 1.00x or unmodified')
    args = parser.parse_args()
    def ask(value, prompt, default=None):
        if value is None:
            value = input(prompt+' > ').strip().strip('"').strip("'")
        if not value and not default:
            raise ValueError('No path supplied.')
        return Path(value or default).resolve()
    plus = ask(args.plus, 'Plus game folder, ZIP or ISO')
    arcade = ask(args.arcade, 'Arcade folder, ISO, ZIP or HyperSetup-111d.exe')
    local = ROOT/'dgVoodoo2_87_8.zip'
    wrapper = ask(args.wrapper or (local if local.is_file() else None), 'dgVoodoo2_87_8.zip')
    output = ask(args.output, f'New output folder (Enter for {ROOT/"HyperBowl"})', ROOT/'HyperBowl')
    build(plus, arcade, wrapper, output, clock=args.clock)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, BadZipFile, subprocess.CalledProcessError, EOFError, AssertionError) as exc:
        sys.exit(f'Build failed: {exc or "Input validation failed. Check the game versions."}')
