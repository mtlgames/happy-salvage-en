"""Draw gfx/otakara_buttons.tsv: gfx_draw.py plus `clear=bluewhite`, which turns the blue letters and halo into the
burst's white and leaves the tan edge and green key alone (inpainting smears the edge into the burst).

    python -X utf8 tools/gfx_otakara_buttons.py
"""
import sys

import numpy as np
from PIL import Image

import gfx_draw

shared_clear = gfx_draw.clear


def clear(image, rect, o, original):
    if o.get("clear") != "bluewhite":
        return shared_clear(image, rect, o, original)
    x, y, w, h = rect
    a = np.array(image)
    part = a[y:y + h, x:x + w]
    part[part[..., 2].astype(int) - part[..., 0] > 3] = (255, 255, 255, 255)
    return Image.fromarray(a)


gfx_draw.clear = clear
sys.exit(gfx_draw.main(["otakara_buttons"]))
