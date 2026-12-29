"""English for the text burned into the movies: gfx/movies/<movie>.tsv -> work/gfx/movies/<movie>/<key>.png, each on its
own movie frame (footage: never committed), so phase 7 can put the rects back into the STR.

    python -X utf8 tools/movies.py draw [MOVIE ..]      also writes work/gfx/movies_<movie>.png, Japanese beside English
    python -X utf8 tools/movies.py check                every row is English, fits, and has its picture

Columns: key, frame (one that shows the text), rect x,y,w,h, jp, en; optional style + options as in gfx_draw.py.
Rows without a style are credits: "*" starts a role line, an empty line is a gap, all centred on black.
Style movie_sub is a subtitle of speech, drawn over the picture; its `end` column is the last frame and `speaker` says
who talks ("?" = not certain). A picture shows every row that is on screen in its frame."""
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import gfx
import gfx_draw

MOVIES = {"last": "work/happy/tree/LAST.STR", "happy1": "work/otakara/tree/VOICE/HAPPY1.STR",
          "happy2": "work/otakara/tree/VOICE/HAPPY2.STR"}
SOURCE, OUT, FRAMES = gfx.GFX / "movies", gfx.ROOT / "work/gfx/movies", gfx.ROOT / "work/fmv/frames"
JAPANESE = re.compile("[぀-ヿ一-鿿＀-￯]")
ROLE = {"font": "PT_Sans-Narrow-Web-Bold.ttf", "size": "12"}
NAME = {"font": "PT_Serif-Web-Bold.ttf", "size": "13"}


def frames(movie, wanted):
    """{number: RGBA image}, decoded once into work/fmv/frames."""
    path = lambda n: FRAMES / f"{movie}_{n:04d}.png"
    missing = sorted(n for n in set(wanted) if not path(n).exists())
    if missing:
        FRAMES.mkdir(parents=True, exist_ok=True)
        raw = FRAMES / f"{movie}.2352"
        subprocess.run([sys.executable, "-X", "utf8", "tools/skill.py", "str2352.py", MOVIES[movie], str(raw)],
                       cwd=gfx.ROOT, check=True, stdout=subprocess.DEVNULL)
        pick = "+".join(f"eq(n\\,{n})" for n in missing)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "psxstr", "-i", str(raw), "-an", "-vf", f"select='{pick}'",
                        "-fps_mode", "passthrough", str(FRAMES / f"{movie}_new%04d.png")], check=True)
        for n, new in zip(missing, sorted(FRAMES.glob(f"{movie}_new*.png")), strict=True):
            new.replace(path(n))
        raw.unlink()
    return {n: Image.open(path(n)).convert("RGBA") for n in set(wanted)}


def credit(image, row):
    x, y, w, h = map(int, row["rect"].split(","))
    lines = [(line, 7) if not line else (line, 13 if line[0] == "*" else 15) for line in row["en"].split("|")]
    tall = sum(n for _, n in lines)
    if tall > h:
        raise ValueError(f"{row['key']}: {tall} px of lines, the box has {h}")
    image.paste((0, 0, 0, 255), (x, y, x + w, y + h))
    y += (h - tall) // 2
    for line, high in lines:
        if line:
            font = ROLE if line[0] == "*" else NAME
            mask, left, top = gfx_draw.text_mask(line.lstrip("*"), (x, y - 3, w, high + 6), font, row["key"])
            full = Image.new("L", image.size)
            full.paste(mask, (left, top))
            gfx_draw.paint(image, full, "#ffffff")
        y += high
    return image


def shared(rows):
    """(key, row of another key also on screen in that key's preview frame)."""
    first = {}
    for r in rows:
        first.setdefault(r["key"], int(r["frame"]))
    return [(key, r) for key, n in first.items() for r in rows
            if r["key"] != key and r.get("end") and int(r["frame"]) <= n <= int(r["end"])]


def clashes(rows):
    """Rows of two keys on screen together whose rects overlap."""
    box = {id(r): tuple(map(int, r["rect"].split(","))) for r in rows}
    out = []
    for i, a in enumerate(rows):
        for b in rows[i + 1:]:
            (ax, ay, aw, ah), (bx, by, bw, bh) = box[id(a)], box[id(b)]
            if (a["key"] != b["key"] and a.get("end") and b.get("end")
                    and int(a["frame"]) <= int(b["end"]) and int(b["frame"]) <= int(a["end"])
                    and ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah):
                out.append(f"{a['key']} and {b['key']} overlap on screen")
    return out


def draw(movie):
    styles = {r["name"]: r["options"] for r in gfx.rows(gfx.GFX / "styles.tsv")}
    cards = {}
    for row in gfx.rows(SOURCE / f"{movie}.tsv"):
        cards.setdefault(row["key"], []).append(row)
    for key, other in shared([r for rows in cards.values() for r in rows]):
        cards[key].append(other)
    base = frames(movie, [int(rows[0]["frame"]) for rows in cards.values()])
    out = OUT / movie
    out.mkdir(parents=True, exist_ok=True)
    bad, pairs = 0, []
    for key, rows in cards.items():
        jp = base[int(rows[0]["frame"])]
        en = jp.copy()
        try:
            for row in rows:
                if row.get("style"):
                    en = gfx_draw.draw_label(en, dict(row, rects=row["rect"], text=row["en"]), styles, np.array(jp))
                else:
                    en = credit(en, row)
        except ValueError as e:
            print(f"{movie} {e}")
            bad += 1
            continue
        en.convert("RGB").save(out / f"{key}.png")
        pairs.append((jp, en))
    if pairs:
        w, h = pairs[0][0].size
        sheet = Image.new("RGB", (3 * (2 * w + 12), -(-len(pairs) // 3) * (h + 6)), (90, 0, 90))
        for i, pair in enumerate(pairs):
            for n, im in enumerate(pair):
                sheet.paste(im.convert("RGB"), (i % 3 * (2 * w + 12) + n * (w + 2), i // 3 * (h + 6)))
        sheet.save(gfx.ROOT / f"work/gfx/movies_{movie}.png")
    print(f"{movie}: {len(pairs)} drawn, {bad} failed")
    return bad


def check():
    bad = []
    for movie in MOVIES:
        rows = gfx.rows(SOURCE / f"{movie}.tsv")
        for row in rows:
            if not row["en"] or JAPANESE.search(row["en"]):
                bad.append(f"{movie} {row['key']}: no English: {row['jp']}")
            if row.get("style") == "movie_sub" and not row.get("speaker"):
                bad.append(f"{movie} {row['key']}: no speaker (write \"?\" when unsure)")
        bad += [f"{movie} {c}" for c in clashes(rows)]
        want, have = {r["key"] for r in rows}, {p.stem for p in (OUT / movie).glob("*.png")}
        bad += [f"{movie} {k}: not drawn" for k in sorted(want - have)] + [f"{movie} {k}: no such row" for k in sorted(have - want)]
    print("\n".join(bad) or "movies OK")
    return len(bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["draw"]:
        sys.exit(sum(draw(m) for m in sys.argv[2:] or MOVIES) > 0)
    if sys.argv[1:] == ["check"]:
        sys.exit(check() > 0)
    sys.exit(__doc__)
