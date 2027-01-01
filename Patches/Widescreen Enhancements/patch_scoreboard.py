r"""Extend the post-roll scoreboard bars for displays up to 32:9.

  py patch_scoreboard.py "C:\path\to\Data"
  py patch_scoreboard.py "C:\path\to\Data" original

Move only the outer ends of the left rail, right sleeve and inner rod.
The panel, joints and animation keys keep their original positions.
"""
import math
from pathlib import Path
import struct
import sys


# Extra length per side in model units, including room for the sliding panel.
EXTRA = 2.5


def patch(data, restore=False):
    def check(offset, fmt, expected):
        if data[offset:offset + struct.calcsize(fmt)] != struct.pack(fmt, *expected):
            raise ValueError(f"Unexpected scoreboard data at {offset}. Nothing changed.")

    def edit(offset, stock, wide):
        current = data[offset:offset + 4]
        if current not in (struct.pack('<f', stock), struct.pack('<f', wide)):
            raise ValueError(f"Unexpected scoreboard value at {offset}. Nothing changed.")
        struct.pack_into('<f', data, offset, stock if restore else wide)

    for player, base in enumerate((1799, 1872, 1939, 2006), 1):
        # Player four's sleeve has 30 extra texture coordinates.
        uv = 101 if player == 4 else 71

        def extend(number, counts, next_node, ring, plane, x, radius):
            name = f"polyhedron-{number}\0".encode()
            start = data.index(name) + len(name)
            check(start, '<3I', counts)
            # Seven bounds floats precede the next node's 13-byte header.
            bounds = data.index(f"{player}{next_node}\0".encode(), start) - 41
            end = x + math.copysign(EXTRA, x)
            for vertex in ring:
                edit(start + 12 + 12 * vertex, x, end)
            edit(start + plane, abs(x), abs(end))
            edit(bounds + (0 if x < 0 else 12), x, end)
            edit(bounds + 24, radius, math.sqrt(radius**2 - x**2 + end**2))

        extend(base, (50, uv, 40), 'pisten_a2', range(10), 2388 + 8 * uv,
               0.76320481300354, 0.7644080519676208)
        extend(base + 12, (25, 46, 20), 'tab', range(5, 10), 1256,
               -1.2376489639282227, 1.2387094497680664)
        extend(base + 44, (46, 71, 46), 'rotsolid', range(10), 3564,
               0.825535774230957, 0.825659453868866)


if __name__ == '__main__':
    if len(sys.argv) != 2 and not (len(sys.argv) == 3 and sys.argv[2].lower() == 'original'):
        sys.exit(__doc__)
    path = Path(sys.argv[1]) / 'common.dat'
    restore = len(sys.argv) == 3
    try:
        data = bytearray(path.read_bytes())
        patch(data, restore)
        path.write_bytes(data)
    except (OSError, ValueError) as error:
        sys.exit(str(error))
    print("Scoreboard bars restored." if restore else "Scoreboard bars extended for 32:9.")
