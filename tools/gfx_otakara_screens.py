"""Draw group otakara_screens: rebuild the background under the Japanese (which gfx_draw's clear= can't do:
gingham, shared artwork, masked inpaint), then letter it with gfx_draw from gfx/otakara_screens.tsv.

    python -X utf8 tools/gfx_otakara_screens.py [--only KEY,KEY]
"""
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from PIL import Image, ImageDraw, ImageFilter

import gfx
import gfx_draw as d

GROUP = "otakara_screens"
SIGN = "128,12,416,170"
# the old sign's halo, and the banner and two bolts beside it that stay
HALO = [(130, 86), (148, 66), (202, 61), (227, 24), (282, 17), (302, 25), (326, 46), (342, 80), (357, 88), (431, 93),
        (516, 86), (537, 104), (533, 177), (468, 177), (378, 175), (298, 172), (228, 160), (148, 153), (131, 134)]
KEEP = [[(550, 141), (640, 141), (640, 192), (503, 192), (503, 185)],
        [(590, 17), (596, 21), (561, 57), (580, 62), (521, 108), (512, 100), (536, 70), (510, 68)],
        [(78, 200), (119, 152), (96, 148), (145, 112), (152, 130), (131, 150), (146, 154)]]


def rects_mask(rows, shape):
    m = np.zeros(shape, bool)
    for row in rows:
        for rect in row["rects"].split():
            x, y, w, h = map(int, rect.split(","))
            m[y:y + h, x:x + w] = True
    return m


def inpaint(a, hole):
    """Fill the hole from its surroundings, one ring a pass."""
    pixels, known = a[..., :3].astype(float), ~hole
    pixels[hole] = 0
    h, w = hole.shape
    while not known.all():
        k, v = np.pad(known, 1), np.pad(pixels * known[..., None], ((1, 1), (1, 1), (0, 0)))
        near, total = np.zeros(known.shape), np.zeros(pixels.shape)
        for dy, dx in ((0, 1), (2, 1), (1, 0), (1, 2)):
            cut = np.s_[dy:dy + h, dx:dx + w]
            near += k[cut]
            total += v[cut] * k[cut][..., None]
        fresh = ~known & (near > 0)
        pixels[fresh] = total[fresh] / near[fresh][:, None]
        known = known | fresh
    a[..., :3] = pixels.round()


def patch_inpaint(a, hole, avoid, r=4, reach=50):
    """Fill the hole with the best-matching 9x9 pieces from nearby, so artwork keeps its edges and grain."""
    n = 2 * r + 1
    pixels = np.pad(a[..., :3].astype(np.float32), ((r, r), (r, r), (0, 0)), "edge")
    known = np.pad(~hole & ~avoid, r)  # what may be copied from
    patches = sliding_window_view(pixels, (n, n), (0, 1))  # [y, x, channel, n, n], indexed by top-left
    whole = sliding_window_view(known, (n, n)).all((2, 3))
    todo = np.pad(hole, r)
    while todo.any():
        total = np.pad(~todo, ((r + 1, r), (r + 1, r))).cumsum(0, np.int32).cumsum(1, np.int32)
        have = total[n:, n:] - total[:-n, n:] - total[n:, :-n] + total[:-n, :-n]  # known pixels round each one
        y, x = np.unravel_index(np.where(todo, have, -1).argmax(), todo.shape)  # the best surrounded pixel
        top, left = y - r, x - r
        window = np.s_[top:top + n, left:left + n]
        span = reach
        while True:  # a wide hole has no whole patch close by
            near = np.s_[max(0, top - span):top + span, max(0, left - span):left + span]
            ys, xs = np.nonzero(whole[near])
            if len(ys):
                break
            span *= 2
        ys, xs = ys + near[0].start, xs + near[1].start
        weight = (~todo[window]).astype(np.float32)
        best = (((patches[ys, xs] - np.moveaxis(pixels[window], 2, 0)) ** 2).sum(1) * weight).sum((1, 2)).argmin()
        source = np.s_[ys[best]:ys[best] + n, xs[best]:xs[best] + n]
        fill = todo[window].copy()
        pixels[window][fill] = pixels[source][fill]
        todo[window] = False
    a[..., :3] = pixels[r:-r, r:-r].round()


def dilate(mask, n):
    return np.asarray(d.grow(Image.fromarray(mask.astype(np.uint8) * 255), n)) > 0


def gingham(a, rows):
    """The 16 px check repeats exactly: each phase is the median of a strip with nothing on it."""
    strip = a[rows]
    tile = np.array([[np.median(strip[(np.arange(rows.start, rows.stop) % 16) == y][:, x::16].reshape(-1, 4), 0)
                      for x in range(16)] for y in range(16)])
    return np.tile(tile, (30, 40, 1)).round().astype(np.uint8)


def polygon(points):
    m = Image.new("L", (640, 480))
    ImageDraw.Draw(m).polygon(points, fill=255)
    return np.asarray(m) > 0


def schoolyard(images):
    """YG01-04 share one backdrop: take each pixel from the images that have no lettering there."""
    stack = np.stack([np.array(i).astype(float) for i in images])
    for n, a in enumerate(stack):
        r, g, b = a[..., 0], a[..., 1], a[..., 2]
        ink = dilate(r + g + b < 280, 3) | dilate((r - g > 90) & (b - g > 20), 6)
        stack[n][ink] = np.nan
    empty = np.isnan(stack).all(0)[..., 0]
    out = np.nan_to_num(np.nanmedian(np.where(empty[None, ..., None], 0, stack), 0))
    out[..., 3] = 255
    out = out.round().astype(np.uint8)
    inpaint(out, empty)
    return out


def background(key, a, rows, images):
    area = rects_mask(rows, a.shape[:2])
    r, g, b = (a[..., n].astype(int) for n in range(3))
    out = a.copy()
    if key == "o_titleff":
        sign = polygon(HALO)
        sign = dilate(sign, 3)
        for points in KEEP:
            sign &= ~polygon(points)
        copy = rects_mask([x for x in rows if x["rects"] != SIGN], area.shape)
        out[sign | copy] = gingham(a, slice(462, 480))[sign | copy]
    elif key == "o_bhelp":
        # no clear strip on this one: take each phase from every pale pixel of the board
        pale = (r > 230) & (g > 180) & (b > 120)
        pale[:, :40] = pale[:, 600:] = False
        yy, xx = np.mgrid[0:480, 0:640]
        for y in range(16):
            for x in range(16):
                phase = (yy % 16 == y) & (xx % 16 == x)
                out[phase & area] = np.median(a[phase & pale], 0).round()
    elif key == "o_title00":
        out[area] = 255
    elif key.startswith("o_yg"):
        out[area] = schoolyard(images)[area]
    elif key == "o_title20":  # a plain panel: the photo under the lettering cannot be rebuilt without smears
        panel = Image.new("L", (640, 480))
        ImageDraw.Draw(panel).rounded_rectangle((142, 334, 482, 452), 16, fill=255)
        out[np.asarray(panel) > 0] = (56, 120, 200, 255)
    elif key == "o_title21":
        out[area] = a[:, 2:3].repeat(640, 1)[area]
    else:
        avoid = np.zeros(area.shape, bool)
        if key == "o_title01":
            ink = dilate((g - r > 3) & (g - b > 3), 4) | dilate((r - b > 50) & (r > 150), 5)
            # copy from the pale tiles only: not the glow's fringe, the logo or the girls
            avoid = ((g - r > 3) & (g - b > 3)) | (np.ptp(a[..., :3].astype(int), axis=2) > 45)
            avoid[:145] = True
        else:
            ink = dilate(b - r > 75, 5)
        if key == "o_title10":
            avoid[:190] = avoid[418:] = True  # the logo and the copyright line
        patch_inpaint(out, ink & area, avoid)
    return out


def sign(image):
    """TREASURE DISC in the old sign's layers: yellow letters, orange edge, pale yellow halo with an orange rim."""
    masks = [d.line_mask(t, {"font": "LuckiestGuy-Regular.ttf", "size": s}) for t, s in (("TREASURE", "76"), ("DISC", "66"))]
    masks = [m.crop(m.getbbox()) for m in masks]
    gap = 14
    line = Image.new("L", (masks[0].width + gap + masks[1].width, masks[0].height))
    line.paste(masks[0], (0, 0))
    line.paste(masks[1], (masks[0].width + gap, line.height - masks[1].height))
    if line.width > 368:
        line = line.resize((368, line.height), Image.LANCZOS)
    line = line.resize((line.width, 70), Image.LANCZOS).rotate(4, Image.BICUBIC, expand=True)
    line = line.crop(line.getbbox())
    full = Image.new("L", image.size)
    full.paste(line, (333 - line.width // 2, 96 - line.height // 2))
    shade = Image.new("L", image.size)
    shade.paste(d.grow(full, 17), (4, 5))
    d.paint(image, shade.filter(ImageFilter.GaussianBlur(2)).point(lambda v: v // 2), "#8a6a50")
    for n, colour in ((17, "#e87020"), (15, "#ffee60"), (8, "#c8b490"), (6, "#e87020")):
        d.paint(image, d.grow(full, n), colour)
    d.paint(image, full, "#fbee20-#f5da00")


def draw_one(job):
    """One image, in a worker process; returns how many of its labels failed."""
    key, rows = job
    styles = {r["name"]: r["options"] for r in gfx.rows(gfx.GFX / "styles.tsv")}
    source = {r["key"]: r for r in gfx.rows(gfx.GFX / "images.tsv")}
    tim = gfx.load(source[key])
    images = [gfx.load(source[f"o_yg0{n}"]).image() for n in range(1, 5)] if key.startswith("o_yg") else []
    original = np.array(tim.image())
    image = Image.fromarray(background(key, original, rows, images))
    allowed = rects_mask(rows, original.shape[:2])
    bad = 0
    for row in rows:
        if row["rects"] == SIGN:  # this row's text is drawn by sign(), not by its style
            sign(image)
        else:
            try:
                image = d.draw_label(image, row, styles, original)
            except ValueError as e:
                print(e, flush=True)
                bad += 1
    final = np.where(allowed[..., None], np.array(image), original)
    final[..., 3] = np.where(final[..., 3] < 128, 0, 255)
    out = gfx.GFX / "out" / GROUP / f"{key}.png"
    gfx.Tim(tim.replace(Image.fromarray(final)), tim.clut).image().save(out)
    return bad


def main(argv):
    only = argv[argv.index("--only") + 1].split(",") if "--only" in argv else []
    labels = {}
    for row in gfx.rows(gfx.GFX / f"{GROUP}.tsv"):
        if not only or row["key"] in only:
            labels.setdefault(row["key"], []).append(row)
    (gfx.GFX / "out" / GROUP).mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=4) as pool:
        bad = sum(pool.map(draw_one, labels.items()))
    print(f"{GROUP}: {len(labels)} images drawn, {bad} labels failed")
    return bad > 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
