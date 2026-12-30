"""Which redrawn pictures did the QA tour show? Finds each picture's own pixels in the tour's frames.

    python -X utf8 tools/gfxcover.py [GROUP ..] [--where]    default: every group in gfx/out; --where: a frame of each
                                                             exit 1 if a picture is not accounted for

A picture counts as shown when a frame of work/qa/tour holds one of its redrawn rects, HOLD of the solid pixels exact,
or, for one the game blends or tints, when its largest rect correlates with a place in a frame by LIKE.
docs/gfx_unshown.tsv (key, reason) lists the pictures no scene can show.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

import gfx

ROOT = Path(__file__).resolve().parent.parent
RUN, ANCHORS, HOLD = 6, 3, 0.7
LIKE = 0.8  # measured on 144 pictures: 0.81 and up where the picture was on screen, 0.77 at most where it was not


def words(image):
    """15-bit colours, as the console keeps them."""
    a = np.asarray(image.convert("RGB")).astype("<u2") >> 3
    return a[..., 0] | a[..., 1] << 5 | a[..., 2] << 10


def target(path, rects):
    """[(part, solid mask, [(anchor bytes, row, column)])] for each redrawn rect."""
    image = Image.open(path).convert("RGBA")
    colour, solid = words(image), np.asarray(image)[..., 3] > 0
    if path.parent.name in ("otakara_names", "otakara_buttons"):  # a green the game leaves out
        solid &= colour != colour[0, 0]
    if path.parent.name in ("otakara_sister", "otakara_yuukyuu"):  # taken off a white box
        colour, solid = colour ^ 0x7FFF, solid & (colour != 0)
    out = []
    for x, y, w, h in rects:
        part, mask = colour[y:y + h, x:x + w], solid[y:y + h, x:x + w]
        if part.shape[1] <= RUN:
            continue
        whole = np.lib.stride_tricks.sliding_window_view(mask, RUN, axis=1).all(2)
        steps = np.lib.stride_tricks.sliding_window_view(part[:, 1:] != part[:, :-1], RUN - 1, axis=1).sum(2)
        rank = np.where(whole, steps, -1)
        anchors = []
        for row in np.argsort(-rank.max(1))[:ANCHORS]:
            col = int(rank[row].argmax())
            if rank[row, col] >= 2:
                anchors.append((part[row, col:col + RUN].tobytes(), int(row), col))
        if anchors:
            out.append((part, mask, anchors))
    return out


def held(frame, data, part, mask, anchors):
    high, wide = frame.shape
    for anchor, row, col in anchors:
        at = data.find(anchor)
        while at >= 0:
            if at % 2 == 0:
                y, x = at // 2 // wide - row, at // 2 % wide - col
                if 0 <= y <= high - part.shape[0] and 0 <= x <= wide - part.shape[1]:
                    same = frame[y:y + part.shape[0], x:x + part.shape[1]] == part
                    if same[mask].mean() >= HOLD:
                        return True
            at = data.find(anchor, at + 1)
    return False


def seen(job):
    path, wanted = job
    frame = words(Image.open(path))
    data = frame.tobytes()
    return [key for key, parts in wanted.items() if any(held(frame, data, *p) for p in parts)]


def likeness(job):
    """The frame that looks most like a picture's largest rect, whatever its tint: (frame, correlation)."""
    import cv2
    path, rects, frames = job
    image = np.asarray(Image.open(path).convert("RGBA")).astype(np.float32)
    x, y, w, h = max(rects, key=lambda r: r[2] * r[3])
    part = image[max(y, 0):y + h, max(x, 0):x + w]
    grey, solid = part[..., :3].mean(2), (part[..., 3] > 0).astype(np.float32)
    ys, xs = np.nonzero(solid)
    if not len(ys) or grey[solid > 0].std() < 1:
        return None, 1.0  # the redraw left it blank: nothing to look for
    box = np.s_[ys.min():ys.max() + 1, xs.min():xs.max() + 1]  # some of these are a few drawn rows in an empty rect
    grey, solid = grey[box].copy(), solid[box].copy()
    best = (None, 0.0)
    for f in frames:
        score = cv2.matchTemplate(np.asarray(Image.open(f).convert("RGB")).astype(np.float32).mean(2), grey,
                                  cv2.TM_CCOEFF_NORMED, mask=solid)
        top = float(np.where(np.isfinite(score) & (score <= 1.001), score, 0).max())
        if top > best[1]:
            best = (f, top)
    return best


def main(args):
    groups = [a for a in args if a != "--where"]
    listed = (ROOT / "docs/gfx_unshown.tsv").read_text(encoding="utf-8").splitlines()
    unshown = {r[0]: r[1] for r in (line.split("\t") for line in listed if line[:1] != "#") if len(r) > 1 and r[1].strip()}
    wanted, files = {"happy": {}, "otakara": {}}, {}
    for folder in sorted((ROOT / "gfx/out").iterdir()):
        if groups and folder.name not in groups:
            continue
        rects = {}
        for row in gfx.rows(gfx.GFX / f"{folder.name}.tsv"):
            if row["rects"] != "keep":
                rects.setdefault(row["key"], []).extend(tuple(map(int, r.split(","))) for r in row["rects"].split())
        for path in sorted(folder.glob("*.png")):
            disc = folder.name.split("_")[0]
            wanted[disc][path.stem] = target(path, rects.get(path.stem, []))
            files[path.stem] = path, rects.get(path.stem) or [(0, 0, 999, 999)], disc
    jobs = [(f, wanted["otakara" if f.parts[-3].startswith("o_") else "happy"])
            for f in (ROOT / "work/qa/tour").glob("*/frames/[sv][0-9]*.png")]
    jobs = [j for j in jobs if j[1]]
    where = {}
    with ProcessPoolExecutor(6) as pool:
        for (frame, _), keys in zip(jobs, pool.map(seen, jobs, chunksize=8)):
            for key in keys:
                where.setdefault(key, frame)
        every = [*wanted["happy"], *wanted["otakara"]]
        rest = [k for k in every if k not in where]
        frames = {disc: [f for f, w in jobs if w is wanted[disc]] for disc in wanted}
        looks = pool.map(likeness, [(files[k][0], files[k][1], frames[files[k][2]]) for k in rest])
        for key, (frame, score) in zip(rest, looks):
            if score >= LIKE:
                where[key] = frame
            elif "--where" in args:
                print(f"{key} not found; nearest {score:.2f} in {frame}")
    missing = [k for k in every if k not in where]
    bad = [k for k in missing if k not in unshown]
    if "--where" in args:
        for key, frame in where.items():
            print(key, frame.relative_to(ROOT / "work/qa/tour").as_posix() if frame else "blank")
    print(f"{len(every) - len(missing)}/{len(every)} pictures shown in {len(jobs)} frames, "
          f"{len(missing) - len(bad)} ruled in docs/gfx_unshown.tsv, {len(bad)} failing")
    if bad:
        print(" ".join(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
