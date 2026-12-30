"""English for the text burned into the movies: gfx/movies/<movie>.tsv -> work/gfx/movies/<movie>/<key>.png, each on its
own movie frame (footage: never committed), so phase 7 can put the rects back into the STR.

    python -X utf8 tools/movies.py draw [MOVIE ..]      also writes work/gfx/movies_<movie>.png, Japanese beside English
    python -X utf8 tools/movies.py check                every row is English, fits, and has its picture

Columns: key, frame (one that shows the text), rect x,y,w,h, jp, en; optional style + options as in gfx_draw.py.
Rows without a style are credits: "*" starts a role line, an empty line is a gap, all centred on black.
Style movie_sub is a subtitle of speech, drawn over the picture; its `end` column is the last frame and `speaker` says
who talks ("?" = not certain). A picture shows every row that is on screen in its frame. The build draws a row on frames
`start` (default `frame`) to `end`; a row without a style is on screen as long as the card in its preview frame."""
import hashlib
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import gfx
import gfx_draw
import mdec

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


def pictures(movie):
    """Every frame of the movie in order, RGB."""
    raw = FRAMES / f"{movie}.{os.getpid()}.2352"  # two runs may decode at once
    FRAMES.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, "-X", "utf8", "tools/skill.py", "str2352.py", MOVIES[movie], str(raw)],
                   cwd=gfx.ROOT, check=True, stdout=subprocess.DEVNULL)
    width, height = (320, 240) if movie == "last" else (320, 224)
    size = width * height * 3
    with subprocess.Popen(["ffmpeg", "-v", "error", "-f", "psxstr", "-i", str(raw), "-an", "-f", "rawvideo",
                           "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE) as p:
        while len(data := p.stdout.read(size)) == size:
            yield np.frombuffer(data, np.uint8).reshape(height, width, 3)
    if p.returncode:
        sys.exit(f"ffmpeg failed on {movie}")
    raw.unlink()


def fades(movie, cards):
    """{frame: [(key, strength)]} of the staff roll cards: white on black, faded in and out. A card is on screen as
    long as its first rect keeps the shape it has in its preview frame."""
    boxes, refs = {}, {}
    numbers = {int(rows[0]["frame"]) for rows in cards.values()}
    every = []
    for n, frame in enumerate(pictures(movie)):
        every.append(np.clip(frame[..., 1].astype(np.int16) - 16, 0, None).astype(np.uint8))
        if n in numbers:
            for key, rows in cards.items():
                if int(rows[0]["frame"]) == n:
                    x, y, w, h = boxes[key] = tuple(map(int, rows[0]["rect"].split(",")))
                    refs[key] = every[n][y:y + h, x:x + w].astype(float)
    out = {}
    for key, (x, y, w, h) in boxes.items():
        ref = refs[key]
        norm = (ref ** 2).sum()

        def strength(n):
            part = every[n][y:y + h, x:x + w].astype(float)
            dot = (part * ref).sum()
            return dot / norm if dot / np.sqrt(norm * (part ** 2).sum() + 1e-9) > 0.85 else 0.0

        n = int(cards[key][0]["frame"])
        for step in (-1, 1):
            at = n if step < 0 else n + 1
            while 0 <= at < len(every) and (alpha := strength(at)) > 0.04:
                out.setdefault(at, []).append((key, min(1.0, alpha)))
                at += step
    return out


def patched(movie):
    """The movie with its English drawn into the STR, as bytes. Cached: it takes minutes."""
    tsv = SOURCE / f"{movie}.tsv"
    original = (gfx.ROOT / MOVIES[movie]).read_bytes()
    stamp = hashlib.sha1(original[:1 << 20] + b"".join(
        p.read_bytes() for p in (tsv, gfx.GFX / "styles.tsv", Path(__file__), Path(mdec.__file__),
                                 Path(gfx_draw.__file__)))).hexdigest()[:16]
    cache = gfx.ROOT / f"work/fmv/built/{movie}_{stamp}.str"
    if cache.is_file():
        return cache.read_bytes()

    styles = {r["name"]: r["options"] for r in gfx.rows(gfx.GFX / "styles.tsv")}
    rows = gfx.rows(tsv)
    cards = {}
    for row in rows:
        cards.setdefault(row["key"], []).append(row)
    if movie == "last":
        plates = {}
        for key, group in cards.items():
            plate = Image.new("RGBA", (320, 240), (0, 0, 0, 255))
            for row in group:
                plate = credit(plate, row)
            plates[key] = np.array(plate.convert("RGB"))
        active = fades(movie, cards)
    else:
        active = {}
        for row in rows:
            for n in range(int(row.get("start") or row["frame"]), int(row["end"]) + 1):
                active.setdefault(n, []).append(row)

    stream = mdec.Str(original)
    for n, jp in enumerate(pictures(movie)):
        if n not in active:
            continue
        if movie == "last":
            en = jp.copy()
            for key, alpha in active[n]:
                for row in cards[key]:
                    x, y, w, h = map(int, row["rect"].split(","))
                    en[y:y + h, x:x + w] = np.round(plates[key][y:y + h, x:x + w] * alpha)
        else:
            base = Image.fromarray(jp).convert("RGBA")
            image = base.copy()
            for row in active[n]:
                image = gfx_draw.draw_label(image, dict(row, rects=row["rect"], text=row["en"]), styles,
                                            np.array(base))
            en = np.array(image.convert("RGB"))
        height, width = jp.shape[:2]
        down = (height + 15) // 16
        differs = np.zeros((down * 16, width), bool)
        # A release patch carries every re-encoded block: leave those whose pixels barely change, and spend fewer
        # bits on the rest (the staff roll is white on black and takes it best).
        # A fading card counts as it would at full strength, or its dim frames keep pieces of the Japanese.
        # The promos' letters reach into the next block with pale tips, and those cards fade too.
        least = 32 * max(alpha for _, alpha in active[n]) if movie == "last" else 16 * jp.max() / 255
        differs[:height] = np.abs(en.astype(int) - jp).max(2) > least
        blocks = differs.reshape(down, 16, width // 16, 16).any((1, 3))
        changed = [c * down + r for r, c in zip(*np.nonzero(blocks))]
        if changed:
            try:
                floors = (9, 12, 16, 22, 30) if movie == "last" else (5, 7, 9, 12)
                stream.put(n + 1, mdec.replace(stream.frame(n + 1), en, changed, stream.capacity(n + 1), floors))
            except ValueError as error:
                raise ValueError(f"{movie} frame {n}, {len(changed)} blocks: {error}") from error
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_bytes(stream.data)
    return bytes(stream.data)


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
