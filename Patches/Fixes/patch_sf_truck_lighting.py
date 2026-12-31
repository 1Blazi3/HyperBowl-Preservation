r"""Adjust the two SF bridge truck materials in the converted Plus level5.dat.
  This fixes the lighting as the appear too dark otherwise

  py patch_sf_truck_lighting.py "C:\path\to\Data"           (0.15 fill)
  py patch_sf_truck_lighting.py "C:\path\to\Data" 0.10      (less fill)
  py patch_sf_truck_lighting.py "C:\path\to\Data" original  (stock lighting)
"""
import os
from pathlib import Path
import struct
import sys
import tempfile

# Plus loads the second material colour into +0x6c. Its lighting routine
# starts with that RGB and adds scene light. Move part of the diffuse
# response into the base so a surface at unit illumination stays at 0.8.
COLOURS = struct.Struct('<8f')


def colours(fill):
    return COLOURS.pack(*([0.8-fill]*3), 1, *([fill]*3), 1)


def patch(raw, fill):
    if len(raw) != 8_000_000:
        sys.exit('Expected a converted SF level5.dat.')
    data = bytearray(raw)
    for mesh, name in ((b'polyhedron-4448', b's_truck'), (b'polyhedron-4453', b's_truck_2')):
        tag = struct.pack('<I', len(name)) + name + b'\0'
        model = mesh + b'\0' + struct.pack('<3I', 14, 8, 6)
        start = raw.find(model)
        if raw.count(tag) != 1 or start < 0 or raw.index(tag) != start + 44866:
            sys.exit('Unexpected SF truck material layout. Nothing changed.')
        pos = raw.index(tag) + len(tag)
        old = COLOURS.unpack_from(raw, pos)
        if not (0 <= old[4] <= 0.401 and old[3] == old[7] == 1 and
                old[0] == old[1] == old[2] and old[4] == old[5] == old[6] and
                abs(old[0] + old[4] - 0.8) < 1e-6):
            sys.exit('Unrecognised truck lighting. Nothing changed.')
        data[pos:pos+COLOURS.size] = colours(fill)
    return bytes(data)


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    arg = sys.argv[2].lower() if len(sys.argv) == 3 else '0.15'
    try:
        fill = 0 if arg == 'original' else float(arg)
    except ValueError:
        sys.exit(__doc__)
    if not 0 <= fill <= 0.4:
        sys.exit('Use a fill from 0 to 0.4 or original.')
    path = Path(sys.argv[1]) / 'level5.dat'
    raw = path.read_bytes()
    result = patch(raw, fill)
    if result == raw:
        print('Truck lighting already in requested state.')
        return
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as handle:
        temp = Path(handle.name)
    try:
        temp.write_bytes(result)
        if path.read_bytes() != raw:
            sys.exit('level5.dat changed during patching. Nothing replaced.')
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)
    print(f'SF truck fill set to {fill:g}.' if fill else 'Original truck lighting restored.')


if __name__ == '__main__':
    main()
