r"""Correct the game clock while keeping the classic pace by default.

  py patch_game_clock.py "C:\path\to\Data"           (apply classic timing by default)
  py patch_game_clock.py "C:\path\to\Data" classic   (1.06x speed)
  py patch_game_clock.py "C:\path\to\Data" realtime  (1.00x speed)
  py patch_game_clock.py "C:\path\to\Data" original  (restore the original clock code)

The original game subtracts elapsed time in seconds from a timestamp in
milliseconds, then rounds down. This can add an extra millisecond to each
game update. At 60 updates per second, the clock advances 10.60 seconds
in 10 real seconds. At higher update rates, it runs even faster.

Both fixes save the millisecond timestamp directly. Classic keeps the
10.60-second pace even at higher update rates. Realtime advances the
clock by 10 seconds in 10 real seconds.
"""
import argparse
from pathlib import Path
from struct import pack, unpack_from


# File offset of timestamp update, saved tick stack offset, object register,
# distance back to the elapsed milliseconds -> seconds multiplication.
SITES = (
    (0xA773, 8, 6, 35), (0xA803, 8, 6, 35), (0xBBA5, 52, 5, 35),
    (0xD191, 24, 5, 31), (0x103D2, 44, 5, 35), (0x109EB, 20, 3, 31),
    (0x10B49, 24, 6, 35), (0x10EA7, 28, 6, 35), (0x110CB, 28, 6, 31),
    (0x112FE, 16, 6, 35), (0x1150E, 16, 7, 35), (0x12723, 8, 6, 35),
    (0x12A88, 24, 7, 31), (0x12BCD, 20, 6, 35), (0x12C30, 16, 6, 35),
    (0x136E5, 20, 6, 35), (0x1404B, 24, 7, 35),
)
MODES = ('classic', 'realtime', 'original')


def variants(pos, stack, reg):
    multiply = bytes.fromhex('d8 0d 0c 94 4a 00')
    # The original truncates a millisecond timestamp minus fractional seconds.
    original = (bytes([0xdb, 0x44, 0x24, stack, 0xd8, 0xa0 + reg])
                + pack('<I', 0x1008) + b'\xe8' + pack('<i', 0x90f74 - (pos + 15)))
    # Both fixed modes save the actual tick via mov eax, [esp + stack].
    load = bytes([0x8b, 0x44, 0x24, stack])
    # Jump over a local float so only this clock uses the faster conversion.
    classic = load + b'\xeb\x09' + pack('<f', 0.00106) + b'\x90' * 5
    return {
        'original': (multiply, original),
        'realtime': (multiply, load + b'\x90' * 11),
        'classic': (b'\xd8\x0d' + pack('<I', 0x400000 + pos + 6), classic),
    }


def patch_clock(source, mode='classic'):
    image = bytearray(source)
    if len(image) < 0xA9410 or image[0xA940C:0xA9410] != pack('<f', 0.001):
        raise ValueError('Unexpected Plus clock constant')
    pe = unpack_from('<I', image, 0x3c)[0]
    if image[pe:pe+4] != b'PE\0\0' or image[pe+52:pe+56] != pack('<I', 0x400000):
        raise ValueError('Unexpected Plus image base')
    for pos, stack, reg, distance in SITES:
        start = pos - distance
        choices = variants(pos, stack, reg)
        current = (image[start:start+6], image[pos:pos+15])
        if current not in choices.values():
            raise ValueError(f'Unknown clock code at {pos:#x}')
        image[start:start+6], image[pos:pos+15] = choices[mode]
    return image


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('game', type=Path, help='Game folder, Data folder or Hyperbowl.exe')
    parser.add_argument('mode', choices=MODES, nargs='?', default='classic')
    args = parser.parse_args()
    exe = args.game.resolve()
    if exe.is_dir():
        exe = (exe.parent if exe.name.lower() == 'data' else exe) / 'Hyperbowl.exe'
    try:
        source = exe.read_bytes()
        result = patch_clock(source, args.mode)
        if result != source:
            exe.write_bytes(result)
        print(f'Game clock set to {args.mode} in {exe}')
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
