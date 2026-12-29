"""tools/gfx_draw.py for happy_hud, plus font=hud: a 3 px wide, 9 px high pixel font (size = whole zoom).

    python -X utf8 tools/gfx_happy_hud.py [--only KEY]

The dive plates are 24 px wide; neither the game font nor Silkscreen fits "Culture" or "Science" there."""
import sys

from PIL import Image

import gfx_draw

# rows 0-8 are the capital height, 9-10 the descenders; x-height starts at row 2
GLYPHS = {
    "A": ".#. #.# #.# #.# ### #.# #.# #.# #.#",
    "C": ".## #.. #.. #.. #.. #.. #.. #.. .##",
    "D": "##. #.# #.# #.# #.# #.# #.# #.# ##.",
    "E": "### #.. #.. #.. ##. #.. #.. #.. ###",
    "F": "### #.. #.. #.. ##. #.. #.. #.. #..",
    "G": ".## #.. #.. #.. #.# #.# #.# #.# .##",
    "H": "#.# #.# #.# #.# ### #.# #.# #.# #.#",
    "I": "### .#. .#. .#. .#. .#. .#. .#. ###",
    "J": "..# ..# ..# ..# ..# ..# #.# #.# .#.",
    "L": "#.. #.. #.. #.. #.. #.. #.. #.. ###",
    "N": "#..# #..# ##.# ##.# #.## #.## #..# #..# #..#",
    "R": "##. #.# #.# #.# ##. #.# #.# #.# #.#",
    "S": ".## #.. #.. #.. .#. ..# ..# ..# ##.",
    "T": "### .#. .#. .#. .#. .#. .#. .#. .#.",
    "V": "#.# #.# #.# #.# #.# #.# #.# #.# .#.",
    "a": "... ... ##. ..# .## #.# #.# #.# .##",
    "c": ".. .. .# #. #. #. #. #. .#",
    "d": "..# ..# .## #.# #.# #.# #.# #.# .##",
    "e": "... ... .#. #.# #.# ### #.. #.. .##",
    "g": "... ... .## #.# #.# #.# #.# #.# .## ..# ##.",
    "h": "#.. #.. ##. #.# #.# #.# #.# #.# #.#",
    "i": "# . # # # # # # #",
    "k": "#.. #.. #.# #.# ##. ##. #.# #.# #.#",
    "l": "# # # # # # # # #",
    "m": "..... ..... ##.#. #.#.# #.#.# #.#.# #.#.# #.#.# #.#.#",
    "n": "... ... ##. #.# #.# #.# #.# #.# #.#",
    "o": "... ... .#. #.# #.# #.# #.# #.# .#.",
    "q": "... ... .## #.# #.# #.# #.# #.# .## ..# ..#",
    "r": ".. .. ## #. #. #. #. #. #.",
    "s": "... ... .## #.. #.. .#. ..# ..# ##.",
    "t": ".. #. ## #. #. #. #. #. .#",
    "u": "... ... #.# #.# #.# #.# #.# #.# .##",
    "v": "... ... #.# #.# #.# #.# #.# #.# .#.",
    "w": "..... ..... #...# #...# #.#.# #.#.# #.#.# #.#.# .#.#.",
    "y": "... ... #.# #.# #.# #.# #.# #.# .## ..# ##.",
    ":": ". . . # . . . # .",
    "/": "..# ..# ..# .#. .#. .#. #.. #.. #..",
}
SPACE = 3
base = gfx_draw.line_mask


def line_mask(line, o):
    if o["font"] != "hud":
        return base(line, o)
    cells = [GLYPHS[c].split() if c != " " else ["." * (SPACE - 2)] for c in line]
    mask = Image.new("L", (sum(len(g[0]) + 1 for g in cells) - 1, 11))
    x = 0
    for g in cells:
        for y, row in enumerate(g):
            for n, dot in enumerate(row):
                if dot == "#":
                    mask.putpixel((x + n, y), 255)
        x += len(g[0]) + 1
    size = int(o.get("size", 1))
    return mask.resize((mask.width * size, mask.height * size), Image.NEAREST)


if __name__ == "__main__":
    assert all(len({len(r) for r in g.split()}) == 1 and len(g.split()) in (9, 11) for g in GLYPHS.values())
    gfx_draw.line_mask = line_mask
    sys.exit(gfx_draw.main(["happy_hud", *sys.argv[1:]]))
