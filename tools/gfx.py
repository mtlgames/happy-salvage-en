"""Text drawn as graphics: find every image listed in gfx/images.tsv, export it, check the redraws, put them back.

    python -X utf8 tools/gfx.py export            Japanese originals to work/gfx/jp/<key>.png
    python -X utf8 tools/gfx.py check [GROUP ..]  every listed image has its English PNG in gfx/out/<group>/: same
                                                  size, storable colours, nothing changed outside gfx/<group>.tsv's
                                                  rects, no Japanese stroke left past them

gfx/images.tsv: key, group, disc, path. A path walks archives with ">": `D/P/MAP.P>#174>0>X.TIM` (map slot, then
members by name or number), `T/DATA.BIN>@6070272` (byte offset), `SYS.NFP>S0101.PAK>SN0101.TIM`.
gfx/<group>.tsv: key, rects "x,y,w,h ..", then the generator's own columns (tools/gfx_draw.py)."""
import struct
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

import archives
import extract

ROOT = extract.ROOT
GFX = ROOT / "gfx"
JP = ROOT / "work/gfx/jp"


def rows(path):
    lines = [line.split("\t") for line in path.read_text(encoding="utf8").splitlines() if line and line[0] != "#"]
    return [dict(zip(lines[0], line + [""] * len(lines[0]))) for line in lines[1:]]


class Tim:
    """One PS1 TIM inside its container's bytes. `clut` picks the palette row used for display and matching."""

    def __init__(self, data, clut=0):
        magic, flags = struct.unpack_from("<II", data)
        if magic != 0x10 or flags & ~0xB:
            raise ValueError(f"not a TIM: {magic:#x} {flags:#x}")
        self.data, self.mode, self.clut = bytearray(data), flags & 3, clut
        pos = 8
        self.palettes = None
        if flags & 8:
            size, _, _, w, h = struct.unpack_from("<I4H", data, pos)
            self.palettes = np.frombuffer(data, "<u2", w * h, pos + 12).reshape(h, w)
            pos += size
        size, _, _, w, h = struct.unpack_from("<I4H", data, pos)
        self.pixels, self.end = pos + 12, pos + size
        self.words, self.height = w, h
        self.width = w * {0: 4, 1: 2, 2: 1}[self.mode]
        # Some .P members end 2 bytes early: their last pixels sit in the archive's alignment padding.
        self.size = len(data)
        self.data += bytes(max(0, self.pixels + w * 2 * h - self.size))

    def indexes(self):
        raw = np.frombuffer(self.data, np.uint8, self.words * 2 * self.height, self.pixels)
        if self.mode == 0:
            raw = np.stack([raw & 15, raw >> 4], 1)
        elif self.mode == 2:
            raw = np.frombuffer(self.data, "<u2", self.words * self.height, self.pixels)
        return raw.reshape(self.height, self.width)

    def palette(self):
        size = 16 if self.mode == 0 else 256
        if self.palettes is None:
            return np.arange(size, dtype=np.uint16) * (0x1111 if size == 16 else 0x101) & 0x7FFF
        flat = self.palettes.reshape(-1)
        part = flat[self.clut * size:(self.clut + 1) * size]
        return np.concatenate([part, np.zeros(size - len(part), part.dtype)])

    def image(self):
        """RGBA; colour 0x0000 is see-through on the console."""
        colour = self.indexes() if self.mode == 2 else self.palette()[self.indexes()]
        return Image.fromarray(rgba(colour), "RGBA")

    def replace(self, picture):
        """New TIM bytes. Unchanged pixels keep their exact stored value; others take the nearest palette colour."""
        new = np.asarray(picture.convert("RGBA")).astype(int)
        old = np.asarray(self.image()).astype(int)
        if new.shape != old.shape:
            raise ValueError(f"{new.shape} is not {old.shape}")
        changed = (new != old).any(2)
        stored = self.indexes().copy()
        if self.mode == 2:
            five = (new[..., :3] >> 3)
            words = five[..., 0] | five[..., 1] << 5 | five[..., 2] << 10
            words = np.where(words == 0, 0x8000, words)  # opaque black
            words = np.where(new[..., 3] < 128, 0, words)
            stored[changed] = words[changed]
            packed = stored.astype("<u2").tobytes()
        else:
            table = rgba(self.palette()).astype(int)
            colours, back = np.unique(new[changed], axis=0, return_inverse=True)
            weight = np.array([3, 4, 2, 12])
            # Twin colours differ in the see-through bit: take the entry the original uses most.
            cost = -np.bincount(stored.reshape(-1), minlength=len(table)) / stored.size / 2
            if self.palette()[0] and not (stored == 0).any():  # the Otakara Disc blanks entry 0 when it loads a picture
                cost[0] = np.inf
            best = [int((((table - c) ** 2 * weight).sum(1) + cost).argmin()) for c in colours]
            if best:
                stored[changed] = np.array(best, dtype=stored.dtype)[back.reshape(-1)]
            packed = (stored[:, ::2] | stored[:, 1::2] << 4 if self.mode == 0 else stored).astype(np.uint8).tobytes()
        out = bytearray(self.data)
        out[self.pixels:self.pixels + len(packed)] = packed
        return bytes(out[:self.size])


def rgba(words):
    words = np.asarray(words).astype(np.uint16)
    channels = [((words >> s) & 31).astype(np.uint8) for s in (0, 5, 10)]
    alpha = np.where(words == 0, 0, 255).astype(np.uint8)
    return np.stack([c << 3 | c >> 2 for c in channels] + [alpha], -1)


def unpack(name, data):
    """(entries, repack) of one archive layer."""
    upper = name.upper()
    if upper.endswith(".NFP"):
        return archives.unpack_nfp(data), archives.pack_nfp
    if upper.endswith(".PAK"):
        return archives.unpack_pak(data), archives.pack_pak
    return archives.unpack_p(data), archives.pack_p


def pick(entries, step):
    if step.isdigit() and not any(e.filename.decode("latin1") == step for e in entries):
        return entries[int(step)]
    found = [e for e in entries if e.filename.decode("latin1") == step]
    if len(found) != 1:
        raise ValueError(f"{step}: {len(found)} members")
    return found[0]


def walk(name, data, steps, change=None):
    """The bytes at the end of a path, or with `change` the whole container rebuilt around change(bytes)."""
    if not steps:
        return change(data) if change else data
    step, rest = steps[0], steps[1:]
    if step.startswith("@"):
        at = int(step[1:])
        if not change:
            return data[at:]
        new = change(data[at:])
        return data[:at] + new + data[at + len(new):]
    entries, repack = unpack(name, data)
    entry = pick(entries, step)
    result = walk(step, entry.data, rest, change)
    if not change:
        return result
    if len(result) != len(entry.data) and repack is not archives.pack_nfp:  # NFP members are whole sectors
        raise ValueError(f"{name}>{step} changed size")
    entry.data = result
    return repack(entries)


@lru_cache(8)
def source(disc, name):
    return (ROOT / "work" / disc / "tree" / name).read_bytes()


def load(row):
    """The Tim of one gfx/images.tsv row. MAP.P slots need the EXE's index."""
    name, *steps = row["path"].split(">")
    clut = 0
    if steps and steps[-1].startswith("clut"):
        clut = int(steps.pop()[4:])
    data = source(row["disc"], name)
    if name.endswith("MAP.P"):
        slot = archives.unpack_maps(data, source("happy", extract.EXE))[int(steps[0][1:])]
        return Tim(walk("slot.P", slot, steps[1:]), clut)
    return Tim(walk(name, data, steps), clut)


def insert(disc, files):
    """Every redraw of one disc put back into its containers: {path: bytes}. `files` holds already-patched ones."""
    out = dict(files)
    for row in rows(GFX / "images.tsv"):
        path = GFX / "out" / row["group"] / f"{row['key']}.png"
        if row["disc"] != disc or not path.exists():
            continue  # no PNG: a "keep" row, which problems() checks
        name, *steps = row["path"].split(">")
        clut = int(steps.pop()[4:]) if steps and steps[-1].startswith("clut") else 0
        data = out[name] if name in out else source(disc, name)
        picture = Image.open(path)

        def change(old):
            return Tim(old, clut).replace(picture)

        if name.endswith("MAP.P"):
            exe = out.get(extract.EXE) or source("happy", extract.EXE)
            slots = archives.unpack_maps(data, source("happy", extract.EXE))
            slot = int(steps[0][1:])
            slots[slot] = walk("slot.P", slots[slot], steps[1:], change)
            out[name], table = archives.pack_maps(slots)
            if table != exe[archives.MAP_INDEX:archives.MAP_INDEX + len(table)]:
                raise ValueError(f"{row['key']}: MAP.P slots moved")
        else:
            out[name] = walk(name, data, steps, change)
    for name in out:
        if name.endswith(".NFP"):  # English compresses differently; keep every file where the disc has it
            size = len(source(disc, name))
            if len(out[name]) > size:
                raise ValueError(f"{name} grew by {len(out[name]) - size} bytes")
            out[name] = out[name].ljust(size, b"\0")
    return {name: data for name, data in out.items() if name in files or data != source(disc, name)}


def export():
    JP.mkdir(parents=True, exist_ok=True)
    done = {}
    for row in rows(GFX / "images.tsv"):
        tim = load(row)
        pixels = tim.image().tobytes()
        if done.setdefault(row["key"], pixels) != pixels:
            raise ValueError(f"{row['key']}: copies differ")
        tim.image().save(JP / f"{row['key']}.png")
    print(len(done), "images in", JP)


def problems(groups=()):
    """Everything wrong with the redraws; [] when each listed image is English and storable."""
    from skill import SCRIPTS  # here, so a clone without the skill can still import this module
    sys.path.append(SCRIPTS)
    from rectcover import spill
    bad, images = [], {}
    for row in rows(GFX / "images.tsv"):
        if not groups or row["group"] in groups:
            images.setdefault(row["key"], row)
    for key, row in images.items():
        spec = GFX / f"{row['group']}.tsv"
        texts = [r for r in rows(spec) if r["key"] == key] if spec.exists() else []
        path = GFX / "out" / row["group"] / f"{key}.png"
        if not texts:
            bad.append(f"{key}: no row in gfx/{row['group']}.tsv")
            continue
        if texts[0].get("rects") == "keep":  # Japanese kept or nothing to translate; the reason is in the text column
            if len(texts[0].get("text", "")) < 8:
                bad.append(f"{key}: kept without a reason")
            continue
        if not path.exists():
            bad.append(f"{key}: {path.relative_to(ROOT)} missing")
            continue
        tim = load(row)
        old, new = np.asarray(tim.image()), np.asarray(Image.open(path).convert("RGBA"))
        if old.shape != new.shape:
            bad.append(f"{key}: {new.shape[1]}x{new.shape[0]}, the original is {old.shape[1]}x{old.shape[0]}")
            continue
        allowed = np.zeros(old.shape[:2], bool)
        for text in texts:
            for rect in text["rects"].split():
                x, y, w, h = map(int, rect.split(","))
                allowed[y:y + h, x:x + w] = True
        changed = (old != new).any(2)
        flat = np.ascontiguousarray(old).view("<u4")[..., 0].tolist()
        for x, y, w, h in (tuple(map(int, r.split(","))) for text in texts for r in text["rects"].split()):
            left, right, top, bottom, art = spill(flat, (x, y, w, h))
            cover = allowed[max(0, y - top):y + h + bottom, max(0, x - left):x + w + right]
            if not art and not cover.all():  # strokes no rect clears stay behind as stray pixels
                bad.append(f"{key}: Japanese runs past {x},{y},{w},{h}: left {left}, right {right}, top {top}, "
                           f"bottom {bottom}")
        if not changed.any():
            bad.append(f"{key}: identical to the Japanese")
        if (stray := changed & ~allowed).any():
            ys, xs = np.nonzero(stray)
            bad.append(f"{key}: {stray.sum()} pixels changed outside the rects, first at {xs[0]},{ys[0]}")
        stored = np.asarray(Tim(tim.replace(Image.open(path)), tim.clut).image()).astype(int)
        error = np.abs(stored[..., :3] - new[..., :3].astype(int))[new[..., 3] > 0]
        if error.size and error.max() > 24:
            bad.append(f"{key}: colours up to {error.max()} off the palette (draw with the image's own colours)")
    return bad


def main(argv):
    if argv[:1] == ["export"]:
        return export()
    if argv[:1] == ["check"]:
        bad = problems(argv[1:])
        print("\n".join(bad) or "graphics OK")
        return bool(bad)
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
