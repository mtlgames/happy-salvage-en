"""What the built files must hold, worked out from the originals, the script and the assembly rather than from
tools/insert.py's output. tools/check_insert.py runs it on both discs; tests/test_audit.py proves it catches damage."""
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import archives
import extract
import gfx
import insert
import latin
import markers
import windows
from skill import SCRIPTS

ROOT, BASE = extract.ROOT, extract.BASE
GLYPH = (0x8002C32C, 0x8002C32C + 0x1AC)  # the dead helpers english.asm takes over
# The instruction the stock EXE holds at every place the assembly patches into live code.
HOOKS = {0x8002C32C: 0x27BDFF38, 0x8002C5E0: 0x10620003, 0x8002C600: 0x0C00B1A8, 0x8002C604: 0x24050016,
         0x8002F808: 0x3C05800E, 0x8002F898: 0x10800008, 0x8003378C: 0x00033843, 0x80028B10: 0x2407000B,
         0x80028E24: 0x2407000B, 0x800297B4: 0x2407000B, 0x80029AF0: 0x2407000B, 0x80060A64: 0x2407000A,
         0x80060A84: 0x2407000A}
EXITS = {0x8002C638, 0x8002C6A0, 0x8002F8BC}  # where the patches may branch back into the game


def word(data, addr):
    return struct.unpack_from("<I", data, addr - BASE)[0]


def asm_bytes(size):
    """{file offset: byte} that the two asm files write: the bytes that agree over an all-00 and an all-FF image."""
    out = []
    for fill in (b"\0", b"\xff"):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / extract.EXE
            target.write_bytes(fill * size)
            insert.armips("english.asm", tmp)
            insert.armips("english_full.asm", tmp)
            out.append(target.read_bytes())
    return {i: a for i, (a, b) in enumerate(zip(*out)) if a == b}


def runs(offsets):
    """Contiguous [lo, hi) of a set of offsets."""
    out = []
    for i in sorted(offsets):
        if out and out[-1][1] == i:
            out[-1][1] = i + 1
        else:
            out.append([i, i + 1])
    return out


def hooks(exe, asm):
    bad = [f"{a:08X}: the original instruction is {word(exe, a):08X}, not {w:08X}"
           for a, w in HOOKS.items() if word(exe, a) != w]
    for offset in sorted(asm):
        if offset % 4:
            continue
        w = int.from_bytes(bytes(asm.get(offset + i, 0) for i in range(4)), "little")
        addr, op = offset + BASE, w >> 26
        if op in (2, 3):
            target = 0x80000000 | (w & 0x3FFFFFF) << 2
        elif op in (4, 5, 6, 7) or op == 1:
            target = addr + 4 + 4 * struct.unpack("<h", struct.pack("<H", w & 0xFFFF))[0]
        else:
            continue
        if target - BASE not in asm and target not in EXITS:
            bad.append(f"{addr:08X}: patch branches to {target:08X}")
    for pos in range(0x800, len(exe) - 3, 4):  # the replaced helpers must really be dead
        w = struct.unpack_from("<I", exe, pos)[0]
        target = 0x80000000 | (w & 0x3FFFFFF) << 2 if w >> 26 in (2, 3) else w
        if GLYPH[0] <= target < GLYPH[1] and not GLYPH[0] <= pos + BASE < GLYPH[1]:
            bad.append(f"{pos + BASE:08X}: still reaches the replaced routine at {target:08X}")
    return bad


def stale(exe, old):
    """Places that still form the address `old`: a pointer word, or a lui and a later addiu/load on its register."""
    bad, high = [], {}
    for pos in range(0x800, len(exe) - 3, 4):
        w = struct.unpack_from("<I", exe, pos)[0]
        if w == old:
            bad.append(f"{pos + BASE:08X}: pointer to the moved {old:08X}")
        op, rs, rt, imm = w >> 26, w >> 21 & 31, w >> 16 & 31, w & 0xFFFF
        if op == 15:
            high[rt] = imm << 16
        elif (op == 9 or op >= 32) and rs in high:
            if (high[rs] + imm - (imm >> 15 << 16)) & 0xFFFFFFFF == old:
                bad.append(f"{pos + BASE:08X}: instruction pair forms the moved {old:08X}")
            if op == 9:
                high.pop(rt, None)
    return bad


def texts(exe, event):
    """{entry: stored bytes} the English build owes, and the ids that have no English."""
    en = insert.rows()
    out, empty = {}, []
    for e in markers.entries(exe, event):
        if e.box == "card_title":  # special to the marker build; the English one moves it, in full width
            out[e] = en[e.id].translate(insert.FULLWIDTH).encode("cp932")
        elif markers.special(e):
            continue
        elif not en[e.id]:
            empty.append(e.id)
        else:
            out[e] = latin.encode(windows.layout(e, en[e.id]), not e.slot)
    return out, empty


def expected_event(exe, event, english):
    """EVENT.OUT with only the translated spans replaced: {script: chunk} in disc order."""
    spans = {}
    for e, data in english.items():
        if not e.slot:
            spans.setdefault(e.source, []).append((e.offset, e.offset + len(e.raw), data))
    out = {}
    for name, (first, end) in extract.event_index(exe, len(event)).items():
        chunk, at, pieces = event[first * 2048:end * 2048].rstrip(b"\0"), first * 2048, []
        for lo, hi, data in sorted(spans.get(name, [])):
            pieces += [event[at:lo], data]
            at = hi
        new = b"".join(pieces) + chunk[at - first * 2048:]
        out[name] = new.ljust(max(end - first, len(new) // 2048 + 1) * 2048, b"\0")
    return out


def program(orig, new, asm=None):
    """(problems, {id: the built bytes of each string}) for the happy EXE, EVENT.OUT and KANJI.OUT, each as a
    (exe, event, font) triple."""
    (exe, event, font), (new_exe, new_event, new_font) = orig, new
    if len(new_exe) != len(exe):
        return ["EXE changed size"], {}
    asm = asm or asm_bytes(len(exe))
    english, empty = texts(exe, event)
    bad = [f"{i}: no English" for i in empty] + hooks(exe, asm)
    built, writes = {}, []

    def write(offset, data, name):
        writes.append(f"{offset:X} {exe[offset:offset + len(data)].hex()} {data.hex()} {name}")

    for lo, hi in runs(asm):
        write(lo, bytes(asm[i] for i in range(lo, hi)), "asm")
    free = max(i for i in asm if GLYPH[0] <= i + BASE < GLYPH[1]) + 1 + BASE  # strings go behind the glyph code
    moved = {e.id if e.box != "card_title" else f"exe:{e.offset + BASE:08X}": d for e, d in english.items()
             if e.id in windows.RELOCATED or e.box == "card_title"}
    if set(moved) != set(insert.REFS):
        bad.append(f"moved strings and REFS differ: {sorted(set(moved) ^ set(insert.REFS))}")
    names = [latin.encode(windows.blank(windows.FIXED["item"]))] * 128
    for e, data in english.items():
        if e.box == "item":
            names[int(e.id[5:])] = data
        elif e.slot and e.id not in moved:
            if len(data) >= e.slot:
                bad.append(f"{e.id}: does not fit its slot")
            write(e.offset, data.ljust(e.slot, b"\0"), e.id)
            built[e.id] = new_exe[e.offset:e.offset + e.slot].split(b"\0")[0]
    for key, data in moved.items():
        old, targets = int(key[4:], 16), set()
        for ref in insert.REFS.get(key, []):
            if isinstance(ref, int):
                target = word(new_exe, ref)
                write(ref - BASE, struct.pack("<I", target), key)
            else:
                hi, lo = [struct.unpack_from("<H", new_exe, a - BASE)[0] for a in ref]
                target = (hi << 16) + lo - (lo >> 15 << 16)
                for a, half in zip(ref, (hi, lo)):
                    write(a - BASE, struct.pack("<H", half), key)
            targets.add(target)
        target = min(targets, default=0)
        if len(targets) != 1 or not free <= target < insert.STRINGS_END - len(data):
            bad.append(f"{key}: references point at {sorted(f'{t:08X}' for t in targets)}")
            continue
        write(target - BASE, data + b"\0", key)
        built[key] = new_exe[target - BASE:].split(b"\0", 1)[0]
        bad += stale(new_exe, old)

    old_index = extract.event_index(exe, len(event))
    chunks = expected_event(exe, event, english)
    sector = 0
    for i, (name, chunk) in enumerate(chunks.items()):
        write(extract.INDEX - BASE + 8 * i + 4, struct.pack("<H", sector), "event index")
        got = new_event[sector * 2048:sector * 2048 + len(chunk)]
        if got != chunk:
            bad.append(f"{name}: not the original with only its quoted text translated")
        sector += len(chunk) // 2048
    if len(new_event) != sector * 2048 or list(old_index) != list(chunks):
        bad.append("EVENT.OUT: wrong length")

    expected_font = latin.font(font).ljust(insert.NAMES, b"\0") + b"".join(n.ljust(32, b"\0") for n in names)
    if new_font != expected_font:
        bad.append("KANJI.OUT: not the original glyphs, the English font and the item names")
    for e, data in english.items():
        if e.box == "item":
            at = insert.NAMES + 32 * int(e.id[5:])
            built[e.id] = new_font[at:at + 32].split(b"\0")[0]
    for e, data in english.items():
        if not e.slot:
            built[e.id] = data  # proven equal by the chunk comparison above

    for i in range(271):  # the compiled sector list moves with the two files that grew
        pos = markers.LBA + 8 * i + 4
        grown = sum((len(b) + 2047) // 2048 - (len(a) + 2047) // 2048
                    for at, a, b in ((36, event, new_event), (39, font, new_font)) if i > at)
        write(pos, struct.pack("<I", struct.unpack_from("<I", exe, pos)[0] + grown), "sector list")

    with tempfile.TemporaryDirectory() as tmp:
        paths = [Path(tmp) / n for n in ("orig", "new", "writes")]
        for path, data in zip(paths, (exe, new_exe, ("\n".join(writes) + "\n").encode())):
            path.write_bytes(data)
        r = subprocess.run([sys.executable, "-X", "utf8", f"{SCRIPTS}/romdiff.py", paths[0], paths[1],
                            "--writes", paths[2]], capture_output=True, text=True)
        if r.returncode:
            bad.append("EXE: romdiff.py --writes: " + (r.stdout + r.stderr).strip()[:2000])
    return bad, built


def trim_nfp(name, data):
    """Drop the zero sectors gfx.insert appends to keep an NFP its disc size: the reader wants the indexed end."""
    if not name.endswith(".NFP"):
        return data
    count, first = struct.unpack_from("<II", data, 32)
    end = first
    for i in range(count):
        _, start, size = struct.unpack_from(">12sII", data, 2048 + 20 * i)
        end = max(end, start + size)
    if any(data[end * 2048:]):
        raise ValueError(f"{name}: data past the last indexed sector")
    return data[:end * 2048]


def leaves(name, data, exe, key=()):
    """{position: bytes} of every member that is not itself an archive."""
    if not key and name.endswith("MAP.P"):
        return {k: v for i, slot in enumerate(archives.unpack_maps(data, exe))
                for k, v in leaves("slot.P", slot, exe, (i,)).items()}
    upper = name.upper()
    nested = upper.endswith((".NFP", ".PAK")) or archives.is_pack(archives.Entry(upper.encode("latin1"), data))
    if not nested or data == archives.EMPTY_MAP:
        return {key: data}
    return {k: v for i, e in enumerate(gfx.unpack(name, data)[0])
            for k, v in leaves(e.filename.decode("latin1"), e.data, exe, (*key, i)).items()}


def redraws(disc, path, orig, new, exe):
    """Every listed place in one file holds its redraw, every copy of a redrawn picture too, and nothing else moved."""
    orig, new = trim_nfp(path, orig), trim_nfp(path, new)
    rows = {}
    for r in gfx.rows(gfx.GFX / "images.tsv"):
        png = gfx.GFX / "out" / r["group"] / f"{r['key']}.png"
        name, *steps = r["path"].split(">")
        clut = int(steps.pop()[4:]) if steps and steps[-1].startswith("clut") else 0
        if r["disc"] == disc and name == path and png.exists():
            rows.setdefault(tuple(steps), []).append((clut, png))

    def at(data, steps):
        if path.endswith("MAP.P"):
            return gfx.walk("slot.P", archives.unpack_maps(data, exe)[int(steps[0][1:])], list(steps[1:]))
        return gfx.walk(path, data, list(steps))

    bad, wanted, extents = [], {}, []
    for steps, pictures in rows.items():
        old = at(orig, steps)
        expected = old
        for clut, png in pictures:
            expected = gfx.Tim(expected, clut).replace(gfx.Image.open(png))
        got = at(new, steps)
        if steps and steps[-1].startswith("@"):  # a picture inside a flat file
            start = int(steps[-1][1:])
            end = gfx.Tim(old).end
            extents.append((start, start + end))
            old, expected, got = old[:end], expected[:end], got[:end]
        elif got[:len(expected)] == expected:
            got = got[:len(expected)]
        if got != expected:
            bad.append(f"{disc} {path}>{'>'.join(steps)}: not the redraw")
        if old != expected:
            wanted[old] = expected
    if extents:
        same = bytearray(new)
        for lo, hi in extents:
            same[lo:hi] = orig[lo:hi]
        if bytes(same) != orig:
            bad.append(f"{disc} {path}: changed outside its redrawn pictures")
        for old in wanted:
            if any(m.start() not in [lo for lo, _ in extents] for m in re.finditer(re.escape(old), orig)):
                bad.append(f"{disc} {path}: a second copy of a redrawn picture is not listed")
        return bad
    before, after = leaves(path, orig, exe), leaves(path, new, exe)
    if before.keys() != after.keys():
        return bad + [f"{disc} {path}: members added or lost"]
    for k, old in before.items():
        if after[k] != old and wanted.get(old) != after[k]:
            bad.append(f"{disc} {path} member {k}: changed, and it is no listed redraw")
        if after[k] == old and old in wanted:
            bad.append(f"{disc} {path} member {k}: a copy of a redrawn picture is still Japanese")
    return bad


def japanese(data, extra=()):
    """[(offset, bytes, text)] jp_left.py finds."""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "scan"
        path.write_bytes(data)
        r = subprocess.run([sys.executable, "-X", "utf8", f"{SCRIPTS}/jp_left.py", path, "--sjis", "--kanji-runs",
                            "--min", "2", "--limit", "0", *extra], capture_output=True, text=True, encoding="utf-8")
    if r.returncode not in (0, 1):
        raise ValueError(r.stderr)
    return [(int(m[1], 16), int(m[2]), m[3]) for m in re.finditer(r"^0x(\w+)\s+(\d+)B\s+(.*)$", r.stdout, re.M)]


def left_japanese(built, programs):
    """Japanese in the translated strings, or in a program outside the ranges docs/jp_kept.tsv explains."""
    bad = []
    for key, data in built.items():
        # The English codes are all ASCII. Only the card title is Shift-JIS, and it must be full-width Latin.
        wide = key == "exe:800120EC" and all("\u3000" <= c <= "\u303f" or "\uff00" <= c <= "\uff5e"
                                             for c in data.decode("cp932"))
        if not data.isascii() and not wide:
            bad.append(f"{key}: not English: {data.decode('cp932', 'replace')}")
    kept = gfx.rows(ROOT / "docs/jp_kept.tsv")
    for disc, data in programs.items():
        ranges = [(int(r["lo"], 16), int(r["hi"], 16)) for r in kept if r["disc"] == disc and len(r["reason"]) > 8]
        for offset, size, text in japanese(data):
            addr = offset + BASE
            if not any(lo <= addr and addr + size <= hi for lo, hi in ranges):
                bad.append(f"{disc} EXE {addr:08X}: unexplained Japanese {text}")
    return bad
