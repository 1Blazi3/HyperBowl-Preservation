"""Convert the four Arcade lanes and merge their sound records."""
from pathlib import Path
from zlib import decompress
from geometry import convert_level
from executable import verify
from lane_scenes import high_seas_scene, plus_flythrough, san_francisco_scene, yosemite_scene
from sounds import merge_sounds



def convert(level, arcade_data):
    """Return unpadded geometry converted directly from the source DAT."""
    source=arcade_data/f'level{level}.dat'
    layout=Path(__file__).with_name('layouts')/f'arcade_level{level}.zlib'
    records=convert_level(source.read_bytes(),decompress(layout.read_bytes()))
    print(f'Converted {len(records):,} bytes from {source.name}',flush=True)
    return records

# Source checks cover transformed files. Direct copies are independently
# checked against the 203-file replay inventory before they are installed.
ARCADE_INPUTS = {
    # Shared audio
    'common.dat': '31450e75dedf27a5d571dd08ac47cbcd23addd6e194d2b84c6ba0df2bfa7a0b4',
    'v5-commonscenes.enc': '43d13c38b84f6e3248fbde7675a40056335dfff4dd5c271f3373c9536078bb99',
    # High Seas
    'level3.dat': '771ab6fffe80a29108405a49cd036f8f7a54077ad8b59329bd40a718e191a540',
    'v5-shipscene4.enc': '1b18a90f356f447f06032d8028262bda43ca21fc1293c1f475608decb7af9b12',
    # Yosemite
    'level5.dat': 'a9b2beda72ee5ad8863840600bac612809919a27f0b675ce8523216799144a19',
    'v5-forestscene3.enc': '5be9e5665ccfd0aa6c1de7298245d083d6c1c26973322db6e81fe4871b7efe75',
    'forest_start.gaf': '0574048dccc871ef0d2662839bc6c7f71a9b8389cc5a488c20e13fdc8b84ce77',
    # San Francisco
    'level4.dat': '3d5321f0d3120699c4b4e1dfca360ff8c7bc7178e20b0d50adfc7c12c0b53ce8',
    'v5-sanfranciscoscene5.enc': '064ed102f8dad2ae6be370f5a9998d14cc1dabc454d49c539a2b399156aee38b',
    's_f_start.gaf': 'a39817df34525f1dbcabf828c63fef6fd4a5d8d20a67c082856b4a477f16cd85',
    # Tokyo
    'level6.dat': '3b164be5d7ecb142307c505a86cebb933f099a0f61ae293087bcb1dbd6f25e10',
}
PLUS_INPUTS = {
    'common.dat': 'f2769cc5d904c659ca7a2616d4df41e216e9718f3bde27ca752cf890dba99c86',
    'v5-commonscenes.enc': 'e4d24b373c1b1bee40dbd5a458f9fb7d130b0895cb3ac82ce74d499aba6701d5',
}


def convert_assets(plus, arcade, converted, record):
    arc = arcade/'Data'
    stock = plus/'Data'
    for folder, inputs in ((arc, ARCADE_INPUTS), (stock, PLUS_INPUTS)):
        for name, digest in inputs.items():
            verify((folder/name).read_bytes(), digest, folder/name)

    # Read the Plus command strings for scene validation. Conversion itself
    # requires only the data files and our record maps and codecs.
    image=verify((plus/'Hyperbowl.exe').read_bytes(),record['stock'],plus/'Hyperbowl.exe')
    converted.mkdir()
    expected = {name: digest for name, kind, _, digest in record['files'] if kind == 'Converted'}

    def write(name, data):
        verify(data, expected[name], name)
        (converted/name).write_bytes(data)

    def geometry(label, arcade_slot, plus_slot, padded_size):
        print(f'[{label}] Arcade level{arcade_slot}.dat to Plus level{plus_slot}.dat', flush=True)
        records = convert(arcade_slot, arc)
        if len(records) > padded_size:
            raise ValueError(f'{label} exceeds the recorded Plus stream size')
        return records.ljust(padded_size, b'\0')

    print('[Shared sounds] Extract Arcade records and merge 70 missing IDs into Plus', flush=True)
    scene = 'v5-commonscenes.enc'
    archive, common_scene = merge_sounds((arc/'common.dat').read_bytes(),
                                        (arc/scene).read_bytes(), (stock/'common.dat').read_bytes(),
                                        (stock/scene).read_bytes())
    # The verified size must match the loading progress operand in the display setup.
    assert len(archive) == 73_122_758
    write('common.dat', archive)
    write(scene, common_scene)

    write('level1.dat', geometry('High Seas', 3, 1, 5_750_000))
    name = 'v5-shipscene4.enc'
    write(name, high_seas_scene((arc/name).read_bytes()))

    write('level2.dat', geometry('Yosemite', 5, 2, 5_750_000))
    write('v5-forestscene3.enc', yosemite_scene(image, arc, common_scene))
    write('forest_start.gaf', plus_flythrough((arc/'forest_start.gaf').read_bytes(), 30))

    write('level5.dat', geometry('San Francisco', 4, 5, 8_000_000))
    write('v5-sanfranciscoscene5.enc', san_francisco_scene(arc, common_scene))
    write('s_f_start.gaf', plus_flythrough((arc/'s_f_start.gaf').read_bytes(), 90))

    # Tokyo retains Arcade's lane number. Its ENC, animation and texture
    # files are direct copies listed in manifest.json, alongside other assets.
    write('level6.dat', geometry('Tokyo', 6, 6, 12_000_000))
    assert {path.name for path in converted.iterdir()} == expected.keys()
