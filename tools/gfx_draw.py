"""Draw the English graphics text: gfx/<group>.tsv + gfx/styles.tsv -> gfx/out/<group>/<key>.png, in the image's own
palette. Check with `tools/gfx.py check GROUP`.

    python -X utf8 tools/gfx_draw.py [GROUP ..] [--only KEY]
    python -X utf8 tools/gfx_draw.py --sheet OUT.png GROUP [--zoom 2] [--only KEY,KEY]   Japanese beside English

gfx/<group>.tsv: key, rects, text, style, options. One row per label; several rows with one key share the image.
  rects    "x,y,w,h ..": every rect is cleared; the text goes in the first one. `keep` = image stays Japanese (text = why)
  text     "|" is a line break; empty = clear only
  style    a row of gfx/styles.tsv: name, options
  options  "name=value .." over the style's own (values hold no spaces):
    clear   #rrggbb | alpha | none | row (each pixel row's commonest colour) | col:N (each row's colour at image column N)
            | edges (blended from the lines just outside the rect: soft backgrounds) | inpaint:#rrggbb,DIST;.. (pixels within DIST of those colours, grown 2, filled from around them; grow=N)
    font    game (tools/latin.py, size = whole zoom, space = word gap) or a file in fonts/;  size  pixels;  aa=0 hard edges
    fill    #rrggbb or #top-#bottom gradient
    stroke  "width,#rrggbb;width,#rrggbb" from the text outwards;  shadow  dx,dy,#rrggbb;  glow  radius,#rrggbb
    align   l c r;  valign t m b;  line  line pitch in px;  wrap=1 break words to the box;  slant=0.2;  rotate=degrees
    xscale  1.0 widest; squeezed as far as min (0.72) to fit, then it is an error
    box     x,y,w,h: text box when it isn't the first rect (may leave the image: a label cut across two images)"""
import subprocess
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

import gfx
import latin

FONTS = gfx.ROOT / "fonts"
SS = 4  # antialiased text is drawn this much larger, then reduced


def colour(text):
    return tuple(int(text.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))


def options(text):
    return dict(part.split("=", 1) for part in text.split())


def line_mask(line, o):
    """One line as a greyscale mask, baseline-aligned: every line of a style has the same height."""
    size = int(o.get("size", 1))
    if o["font"] == "game":
        gap = int(o.get("space", latin.WIDTH[" "]))
        mask = Image.new("L", (max(1, latin.width(line)), 11))
        x = 0
        for c in line:
            if c == " ":
                x += gap
                continue
            for y, row in enumerate(latin.BITMAP[c]):
                bits = max(latin.BITMAP[c]).bit_length()
                for n in range(bits):
                    if row >> (bits - 1 - n) & 1:
                        mask.putpixel((x + n, y), 255)
            x += latin.WIDTH[c]
        mask = mask.crop((0, 0, max(1, x - 1), mask.height))  # without the last letter's own gap
        return mask.resize((mask.width * size, mask.height * size), Image.NEAREST)
    smooth = o.get("aa", "1") != "0"
    zoom = SS if smooth else 1
    font = ImageFont.truetype(str(FONTS / o["font"]), size * zoom)
    up, down = font.getmetrics()
    mask = Image.new("L", (int(font.getlength(line)) + 4 * zoom, up + down))
    draw = ImageDraw.Draw(mask)
    draw.fontmode = "L" if smooth else "1"
    draw.text((zoom, 0), line, font=font, fill=255)
    box = mask.getbbox()
    mask = mask.crop((box[0], 0, box[2], mask.height)) if box else mask
    return mask.resize((max(1, round(mask.width / zoom)), round(mask.height / zoom)), Image.BOX) if smooth else mask


def wrap(text, width, o):
    out = []
    for para in text.split("|"):
        line = ""
        for word in para.split(" "):
            longer = f"{line} {word}".strip()
            if line and line_mask(longer, o).width > width:
                out.append(line)
                line = word
            else:
                line = longer
        head, _, last = out[-1].rpartition(" ") if out else ("", "", "")
        if line and " " not in line and head and line_mask(f"{last} {line}", o).width <= width:
            out[-1], line = head, f"{last} {line}"  # no word alone on the last line
        out.append(line)
    return out


def text_mask(text, box, o, where):
    """(mask, x, y) of the whole label inside box."""
    x, y, w, h = box
    edge = sum(int(s.split(",")[0]) for s in o.get("stroke", "").split(";") if s)
    room = (h if abs(float(o.get("rotate", 0))) == 90 else w) - 2 * edge  # a label on its side runs along the height
    lines = wrap(text, room / float(o.get("xscale", 1)), o) if o.get("wrap") == "1" else text.split("|")
    masks = [line_mask(line, o) if line else Image.new("L", (1, 1)) for line in lines]
    scale = float(o.get("xscale", 1))
    widest = max(m.width for m in masks) * scale
    if widest > room:
        scale *= room / widest
        if o["font"] == "game" or scale < float(o.get("min", 0.72)):
            raise ValueError(f"{where}: {text!r} is {widest:.0f} px wide, the box has {room}")
    if scale != 1:
        masks = [m.resize((max(1, int(m.width * scale)), m.height), Image.LANCZOS) for m in masks]
        if o.get("aa") == "0":
            masks = [m.point(lambda v: 255 * (v > 127)) for m in masks]
    pitch = int(o.get("line", max(m.height for m in masks)))
    total = Image.new("L", (max(m.width for m in masks), pitch * (len(masks) - 1) + max(m.height for m in masks)))
    for n, m in enumerate(masks):
        gap = total.width - m.width
        spot = Image.new("L", total.size)
        spot.paste(m, ({"l": 0, "c": gap // 2, "r": gap}[o.get("align", "c")], n * pitch))
        total = ImageChops.lighter(total, spot)  # a tight pitch lets line boxes overlap
    if slant := float(o.get("slant", 0)):
        extra = int(total.height * slant)
        wide = Image.new("L", (total.width + extra, total.height))
        wide.paste(total, (0, 0))
        total = wide.transform(wide.size, Image.AFFINE, (1, slant, -extra, 0, 1, 0), Image.BICUBIC)
    if turn := float(o.get("rotate", 0)):
        total = total.rotate(turn, Image.BICUBIC, expand=True)
    ink = total.getbbox()
    if not ink:
        raise ValueError(f"{where}: nothing to draw")
    total = total.crop(ink)
    if total.height + 2 * edge > h:
        raise ValueError(f"{where}: {text!r} is {total.height + 2 * edge} px high, the box has {h}")
    top = {"t": edge, "m": (h - total.height) // 2, "b": h - total.height - edge}[o.get("valign", "m")]
    if o.get("valign", "m") == "m" and not slant and not turn:  # centre the capitals, so g and y don't lift a label
        first, last = line_mask("H", o).getbbox()[1::2]
        top = (h - (last - first + pitch * (len(masks) - 1))) // 2 - first + ink[1]
        top = max(edge, min(top, h - total.height - edge))
    return total, x + {"l": edge, "c": (w - total.width) // 2, "r": w - total.width - edge}[o.get("align", "c")], y + top


def grow(mask, n):
    """Round dilation by n pixels."""
    a = np.asarray(mask)
    padded = np.pad(a, n)
    out = np.zeros_like(a)
    for dy in range(-n, n + 1):
        for dx in range(-n, n + 1):
            if dx * dx + dy * dy <= n * n + (n > 1):
                out = np.maximum(out, padded[n + dy:n + dy + a.shape[0], n + dx:n + dx + a.shape[1]])
    return Image.fromarray(out)


def paint(image, mask, fill):
    """Solid or vertical-gradient colour through a full-size mask."""
    ink = mask.getbbox()
    if not ink:
        return
    top, _, bottom = fill.partition("-")
    layer = Image.new("RGBA", image.size, (*colour(top), 255))
    if bottom:
        a, b = np.array(colour(top)), np.array(colour(bottom))
        t = np.clip((np.arange(image.height) - ink[1]) / max(1, ink[3] - ink[1] - 1), 0, 1)[:, None]
        rows = np.concatenate([a + (b - a) * t, np.full((image.height, 1), 255)], 1).round().astype(np.uint8)
        layer = Image.fromarray(np.repeat(rows[:, None], image.width, 1))
    layer.putalpha(mask)
    image.alpha_composite(layer)


def clear(image, rect, o, original):
    x, y, w, h = rect
    how = o.get("clear", "none")
    a = np.array(image)
    part = a[y:y + h, x:x + w]
    if how == "none":
        return image
    if how == "alpha":
        part[:] = 0
    elif how == "row":
        for row in part:
            row[:] = Counter(map(tuple, row)).most_common(1)[0][0]
    elif how.startswith("col:"):
        part[:] = original[y:y + h, int(how[4:])][:, None]
    elif how.startswith("inpaint:"):
        pixels = part.astype(float)
        hole = np.zeros(part.shape[:2], bool)
        for target in how[8:].split(";"):
            code, dist = target.split(",")
            hole |= (np.abs(pixels[..., :3] - colour(code)).max(2) <= float(dist)) & (part[..., 3] > 0)
        hole = np.asarray(grow(Image.fromarray(hole.astype(np.uint8) * 255), int(o.get("grow", 2)))) > 0
        known = ~hole
        pixels[hole] = 0
        while not known.all() and known.any():
            near, total = np.zeros(known.shape), np.zeros(pixels.shape)
            k, v = np.pad(known, 1), np.pad(pixels, ((1, 1), (1, 1), (0, 0)))
            for dy, dx in ((0, 1), (2, 1), (1, 0), (1, 2)):
                cut = np.s_[dy:dy + h, dx:dx + w]
                near += k[cut]
                total += v[cut] * k[cut][..., None]
            fresh = ~known & (near > 0)
            pixels[fresh] = total[fresh] / near[fresh][:, None]
            known |= fresh
        part[:] = pixels.round()
    elif how == "edges":
        across, down = np.arange(1.0, w + 1)[None, :, None], np.arange(1.0, h + 1)[:, None, None]
        sides = ((a[y:y + h, x - 1][:, None], across), (a[y:y + h, x + w][:, None], w + 1 - across),
                 (a[y - 1, x:x + w][None], down), (a[y + h, x:x + w][None], h + 1 - down))
        part[:] = (sum(line / far for line, far in sides) / sum(1 / far for _, far in sides)).round()
    else:
        part[:] = (*colour(how), 255)
    return Image.fromarray(a)


def draw_label(image, row, styles, original):
    o = options(styles[row["style"]]) if row.get("style") else {}
    o.update(options(row.get("options", "")))
    rects = [tuple(map(int, r.split(","))) for r in row["rects"].split()]
    for rect in rects:
        image = clear(image, rect, o, original)
    if not row["text"]:
        return image
    box = tuple(map(int, o["box"].split(","))) if "box" in o else rects[0]
    mask, x, y = text_mask(row["text"], box, o, row["key"])
    pad = 16  # a letter cut by the picture's edge (a label split over two pictures) still throws its outline inside
    full = Image.new("L", (image.width + 2 * pad, image.height + 2 * pad))
    full.paste(mask, (x + pad, y + pad))

    def inside(m):
        return m.crop((pad, pad, pad + image.width, pad + image.height))

    strokes = [(int(n), c) for n, c in (s.split(",") for s in o.get("stroke", "").split(";") if s)]
    reach = sum(n for n, _ in strokes)
    outer = grow(full, reach) if reach else full
    if "glow" in o:
        radius, code = o["glow"].split(",")
        halo = grow(outer, max(1, int(radius) // 2)).filter(ImageFilter.GaussianBlur(int(radius) / 2))
        paint(image, inside(halo), code)
    if "shadow" in o:
        dx, dy, code = o["shadow"].split(",")
        moved = Image.new("L", full.size)
        moved.paste(outer, (int(dx), int(dy)))
        paint(image, inside(moved), code)
    for n, code in reversed(strokes):
        paint(image, inside(grow(full, reach)), code)
        reach -= n
    paint(image, inside(full), o.get("fill", "#ffffff"))
    return image


def draw(group, only=()):
    styles = {r["name"]: r["options"] for r in gfx.rows(gfx.GFX / "styles.tsv")}
    source = {}
    for row in gfx.rows(gfx.GFX / "images.tsv"):
        source.setdefault(row["key"], row)
    labels = {}
    for row in gfx.rows(gfx.GFX / f"{group}.tsv"):
        if row["rects"] != "keep" and (not only or row["key"] in only):
            labels.setdefault(row["key"], []).append(row)
    out = gfx.GFX / "out" / group
    out.mkdir(parents=True, exist_ok=True)
    bad = 0
    for key, rows in labels.items():
        tim = gfx.load(source[key])
        image = tim.image()
        original = np.array(image)
        try:
            for row in rows:
                image = draw_label(image, row, styles, original)
        except (ValueError, KeyError) as e:
            print(f"{key}: {e}")
            bad += 1
            continue
        allowed = np.zeros(original.shape[:2], bool)  # an outline or glow never leaves the rects
        for row in rows:
            for rect in row["rects"].split():
                x, y, w, h = map(int, rect.split(","))
                allowed[y:y + h, x:x + w] = True
        final = np.where(allowed[..., None], np.array(image), original)
        final[..., 3] = np.where(final[..., 3] < 128, 0, 255)
        gfx.Tim(tim.replace(Image.fromarray(final)), tim.clut).image().save(out / f"{key}.png")
    print(f"{group}: {len(labels) - bad} images drawn, {bad} failed")
    return bad


def sheet(path, group, zoom, only):
    keys = list(dict.fromkeys(r["key"] for r in gfx.rows(gfx.GFX / f"{group}.tsv")))
    pairs = [(k, *(Image.open(p).convert("RGBA") for p in (gfx.JP / f"{k}.png", gfx.GFX / "out" / group / f"{k}.png")))
             for k in keys if (not only or k in only) and (gfx.GFX / "out" / group / f"{k}.png").exists()]
    cells, x, y, high = [], 0, 0, 0
    for key, jp, en in pairs:
        w, h = max(jp.width * 2 * zoom + 4, 6 * len(key)), jp.height * zoom + 14
        if x and x + w > 1400:
            x, y, high = 0, y + high + 4, 0
        cells.append((x, y, key, jp, en))
        x, high = x + w + 8, max(high, h)
    page = Image.new("RGB", (1400, y + high), (70, 70, 110))
    for x, y, key, *both in cells:
        ImageDraw.Draw(page).text((x, y), key, fill=(255, 255, 0))
        for n, im in enumerate(both):
            im = im.resize((im.width * zoom, im.height * zoom), Image.NEAREST)
            page.paste(im, (x + n * (im.width + 4), y + 12), im)
    page.save(path)
    print(path, page.size)


def main(argv):
    value = lambda flag, default: argv.pop(argv.index(flag) + 1) if flag in argv else default
    only = [k for k in value("--only", "").split(",") if k]
    zoom, path = int(value("--zoom", "2")), value("--sheet", None)
    groups = [a for a in argv if not a.startswith("--")]
    if path:
        return sheet(path, groups[0], zoom, only)
    groups = groups or sorted(p.stem for p in gfx.GFX.glob("*_*.tsv"))
    bad = 0
    for g in groups:
        script = gfx.ROOT / "tools" / f"gfx_{g}.py"  # a group whose plates need their own clear= or font
        if script.exists() and Path(sys.argv[0]).name != script.name:
            bad += subprocess.run([sys.executable, "-X", "utf8", str(script), *(["--only", ",".join(only)] if only else [])]).returncode > 0
        else:
            bad += draw(g, only)
    return bad > 0


if __name__ == "__main__":
    if "--help" in sys.argv or "-h" in sys.argv:
        sys.exit(print(__doc__))
    sys.exit(main(sys.argv[1:]))
