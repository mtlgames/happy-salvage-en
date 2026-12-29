"""Draw happy_menus: gfx_draw plus clear=tile:KEY:x0,x1 (textured plates are refilled with columns x0..x1 of the same
rows of the Japanese image KEY, mirrored back and forth).

    python -X utf8 tools/gfx_happy_menus.py [--only KEY,KEY]
"""
import sys

import numpy as np
from PIL import Image

import gfx
import gfx_draw

plain_clear = gfx_draw.clear


def clear(image, rect, o, original):
    how = o.get("clear", "")
    if not how.startswith("tile:"):
        return plain_clear(image, rect, o, original)
    _, key, span = how.split(":")
    x0, x1 = map(int, span.split(","))
    x, y, w, h = rect
    source = np.array(Image.open(gfx.JP / f"{key}.png").convert("RGBA"))[y:y + h, x0:x1]
    strip = np.concatenate([source, source[:, ::-1]], 1)
    a = np.array(image)
    a[y:y + h, x:x + w] = np.tile(strip, (1, w // strip.shape[1] + 1, 1))[:, :w]
    return Image.fromarray(a)


if __name__ == "__main__":
    gfx_draw.clear = clear
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else ()
    sys.exit(gfx_draw.draw("happy_menus", only) > 0)
