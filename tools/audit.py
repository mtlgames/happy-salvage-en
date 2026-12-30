"""What the built files must hold, worked out from the originals, the script and the assembly rather than from
tools/insert.py's output. tools/check_insert.py runs it on both discs; tests/test_audit.py proves it catches damage."""
import hashlib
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
        addr = offset + BASE
        target = branch(addr, w)
        if target is not None and target - BASE not in asm and target not in EXITS:
            bad.append(f"{addr:08X}: patch branches to {target:08X}")
    # Nothing left of the game may enter what the patch overwrote: the dead helpers (glyph code and moved strings)
    # nowhere, a patch in live code only at its first instruction.
    spans = [GLYPH] + [(lo + BASE, hi + BASE) for lo, hi in runs(asm) if not GLYPH[0] <= lo + BASE < GLYPH[1]]
    for pos in range(0x800, len(exe) - 3, 4):
        addr, w = pos + BASE, struct.unpack_from("<I", exe, pos)[0]
        if any(lo <= addr < hi for lo, hi in spans):
            continue
        target = branch(addr, w)
        for lo, hi in spans:
            if (target is not None and lo + 4 * (lo != GLYPH[0]) <= target < hi) or (lo, hi) == GLYPH and lo <= w < hi:
                bad.append(f"{addr:08X}: still reaches the replaced code at {target or w:08X}")
    return bad


def branch(addr, w):
    """Where a stock instruction word jumps or branches to, or None."""
    op = w >> 26
    if op in (2, 3):
        return 0x80000000 | (w & 0x3FFFFFF) << 2
    if op in (4, 5, 6, 7) or op == 1 and w >> 16 & 31 in (0, 1, 16, 17) or w >> 21 == 0x228:  # last: bc2f/bc2t
        return addr + 4 + 4 * struct.unpack("<h", struct.pack("<H", w & 0xFFFF))[0]
    return None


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


def iso_files(image):
    """({path: (first sector, size)}, read(sector, size)) from the ISO directory of a raw MODE2/2352 image."""
    files = {}

    def read(lba, size):
        out = bytearray()
        for i in range((size + 2047) // 2048):
            image.seek((lba + i) * 2352 + 24)
            out.extend(image.read(2048))
        return bytes(out[:size])

    def directory(record, prefix):
        data = read(*struct.unpack_from("<I4xI", record, 2))
        i = 0
        while i < len(data):
            if not data[i]:
                i += 2048 - i % 2048
                continue
            row = data[i:i + data[i]]
            i += len(row)
            if row[33] < 2:
                continue
            path = prefix + row[33:33 + row[32]].decode("ascii").split(";")[0]
            if row[25] & 2:
                directory(row, path + "/")
            else:
                files[path] = struct.unpack_from("<I4xI", row, 2)

    directory(read(16, 2048)[156:190], "")
    return files, read


def disc_image(image, original, staged):
    """(problems, files, read) of a built data track against the original one: the same files, each holding its
    staged bytes or else the original's sectors, wherever it moved to. Sync and address (the first 16 bytes of a
    sector) depend on the position; the subheader, data, EDC and ECC must not change."""
    files, read = iso_files(image)
    old_files = iso_files(original)[0]
    bad = [f"{n}: only on one of the original and built discs" for n in sorted(files.keys() ^ old_files.keys())]
    bad += [f"{n}: not on the built disc" for n in sorted(staged.keys() - files.keys())]
    end = original.seek(0, 2) // 2352  # entries past the data track are CD audio, checked as a track

    def differs(lba, old_lba, count, video=None):
        for i in range(count):
            image.seek((lba + i) * 2352)
            new = image.read(2352)
            original.seek((old_lba + i) * 2352)
            old = original.read(2352)
            if video is not None and old[24:28] == b"\x60\x01\x01\x80":
                if new[24:2072] != video[i * 2336 + 8:i * 2336 + 2056]:
                    return f"sector {i} is not the staged video"
                # mdec.Str.put changes only the frame length (36:40) and the copy of the frame's header (44:52)
                if any(new[a:b] != old[a:b] for a, b in ((16, 36), (40, 44), (52, 56))):
                    return f"sector {i}: STR header fields changed"
            elif new[16:] != old[16:]:
                return f"sector {i} differs from the original"
        return None

    if differs(0, 0, 16):
        bad.append("system area changed")
    for name in sorted(files.keys() & old_files.keys()):
        (lba, size), (old_lba, old_size) = files[name], old_files[name]
        data, video = staged.get(name), name.endswith(".STR")
        if data is not None and not video:
            problem = None if read(lba, size) == data else "not the staged file"
        elif size != old_size or data is not None and len(data) != (size + 2047) // 2048 * 2336:
            problem = "changed size"
        elif old_lba >= end:
            problem = None
        else:
            problem = differs(lba, old_lba, (size + 2047) // 2048, data)
        if problem:
            bad.append(f"{name}: {problem}")
    return bad, files, read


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
    entries = gfx.unpack(name, data)[0]
    out = {(*key, "names"): b"\0".join(e.filename for e in entries)}  # in order: the game finds members by name
    for i, e in enumerate(entries):
        out.update(leaves(e.filename.decode("latin1"), e.data, exe, (*key, i)))
    return out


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


def japanese(data):
    """[(offset, gap, bytes, text)] jp_left.py finds: gap 0 for a plain run, else one character every gap bytes."""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "scan"
        path.write_bytes(data)
        r = subprocess.run([sys.executable, "-X", "utf8", f"{SCRIPTS}/jp_left.py", path, "--sjis", "--kanji-runs",
                            "--min", "2", "--limit", "0"], capture_output=True, text=True, encoding="utf-8")
    if r.returncode not in (0, 1):
        raise ValueError(r.stderr)
    out = []
    *lines, total = r.stdout.splitlines()
    for line in lines:
        if m := re.fullmatch(r"0x(\w+)\s+(\d+)B  (.*)", line):
            at = int(m[1], 16)
            out.append((at, 0, data[at:at + int(m[2])], m[3]))
        elif m := re.fullmatch(r"0x(\w+) spaced, every (\d+)B  (.*)", line):
            at, gap = int(m[1], 16), int(m[2])
            out.append((at, gap, b"".join(data[at + gap * i:at + gap * i + 2] for i in range(len(m[3]))), m[3]))
        else:
            raise ValueError(f"jp_left.py: unread line {line!r}")
    if not re.match(r"\d+ Japanese runs", total):
        raise ValueError(f"jp_left.py: no summary: {total!r}")
    return out


KEYWORDS = (0x800129D8, 0x80013C18)  # speaker, face and asset names event commands match by bytes, never drawn


def event_japanese(exe, event):
    """[(place, bytes)] of the Japanese in the built EVENT.OUT that its script grammar does not account for.
    Comments are free; a quoted string holds ASCII or blank cells; a bare word before the first quote is one of the
    EXE's keywords. Other bracketed labels there come back as ("word", label); any other line as
    ("file:line", the line without its ASCII quoted text). The template is never run and is pinned whole, by sha1."""
    lo, hi = (a - BASE for a in KEYWORDS)
    keywords = set(exe[lo:hi].split(b"\0"))
    out = []
    for name, (first, end) in extract.event_index(exe, len(event)).items():
        chunk = event[first * 2048:end * 2048]
        if name == extract.TEMPLATE:
            out.append((name, hashlib.sha1(chunk).digest()))
            continue
        for number, line in enumerate(chunk.rstrip(b"\0").split(b"\n"), 1):
            line = line.rstrip(b"\r")
            if line.isascii():
                continue
            code = re.match(rb'(?:"[^"]*"|[^"/]|/(?!/))*(?:".*)?', line)[0]  # up to a // outside quotes
            parts, bad = code.split(b'"'), False
            for i, part in enumerate(parts):
                if i % 2:
                    bad |= not part.replace("\u3000".encode("cp932"), b"").isascii()
                    continue
                for w in part.decode("cp932", "replace").split():
                    if w.isascii() or not i and w.encode("cp932", "replace") in keywords:
                        continue
                    if not i and w[0] in "(（":
                        out.append(("word", w.encode("cp932", "replace")))
                    else:
                        bad = True
            if bad:
                out.append((f"{name}:{number}", b'"'.join(b"" if i % 2 and p.isascii() else p
                                                         for i, p in enumerate(parts))))
    return out


def left_japanese(built, programs, event):
    """Japanese in the translated strings, or in a program or the event script beyond the reviewed runs in
    docs/jp_kept.tsv, each matched by position and content."""
    bad = []
    for key, data in built.items():
        # The English codes are all ASCII. Only the card title is Shift-JIS, and it must be full-width Latin.
        wide = key == "exe:800120EC" and all("\u3000" <= c <= "\u303f" or "\uff00" <= c <= "\uff5e"
                                             for c in data.decode("cp932"))
        if not data.isascii() and not wide:
            bad.append(f"{key}: not English: {data.decode('cp932', 'replace')}")
    kept = {(r["disc"], r["where"], r["gap"], r["hex"]) for r in gfx.rows(ROOT / "docs/jp_kept.tsv")
            if len(r["reason"]) > 8}
    found = {}
    for disc, data in programs.items():
        for offset, gap, raw, text in japanese(data):
            found[disc, f"{offset + BASE:08X}", str(gap), raw.hex()] = text
    for place, raw in event_japanese(programs["happy"], event):
        found["happy", place, "0", raw.hex()] = raw.decode("cp932", "replace")[:60]
    bad += [f"{k[0]} {k[1]}: unreviewed Japanese {found[k]}" for k in found if k not in kept]
    bad += [f"docs/jp_kept.tsv: {d} {where} is gone or changed" for d, where, _, _ in sorted(kept - found.keys())]
    return bad


def _read_built_programs():
    """Read (happy_exe, happy_event, happy_font, otakara_exe) directly from build/*_en.bin."""
    with (ROOT / "build/happy_en.bin").open("rb") as f:
        files, read = iso_files(f)
        happy = tuple(read(*files[n]) for n in (extract.EXE, extract.EVENT, markers.FONT))
    with (ROOT / "build/otakara_en.bin").open("rb") as f:
        files, read = iso_files(f)
        otakara_exe = read(*files["SLPS_028.22"])
    return happy, otakara_exe


def main(argv=None):
    args = argv if argv is not None else sys.argv[1:]
    if args == ["--jp-left"]:
        orig = tuple((ROOT / "work/happy/tree" / n).read_bytes() for n in (extract.EXE, extract.EVENT, markers.FONT))
        happy, otakara_exe = _read_built_programs()
        bad, built = program(orig, happy)
        bad += left_japanese(built, {"happy": happy[0], "otakara": otakara_exe}, happy[1])
        print("\n".join(bad[:60]) or "jp_left OK: 0 unreviewed Japanese runs on both built discs")
        return 1 if bad else 0
    if args == ["--debug-off"]:
        orig = tuple((ROOT / "work/happy/tree" / n).read_bytes() for n in (extract.EXE, extract.EVENT, markers.FONT))
        orig_otakara = (ROOT / "work/otakara/tree/SLPS_028.22").read_bytes()
        happy, otakara_exe = _read_built_programs()
        bad, _ = program(orig, happy)
        if b"[10:0]" in happy[1]:
            bad.append("EVENT.OUT contains marker build strings")
        if otakara_exe != orig_otakara:
            bad.append("otakara SLPS_028.22 differs from original (unexpected code patch)")
        print("\n".join(bad[:60]) or "debug_off OK: release code only, no debug tool or markers compiled in")
        return 1 if bad else 0
    if args == ["--otakara-track1"]:
        built_bin = ROOT / "build/otakara_en.bin"
        t1_orig = ROOT / "rom/Happy Salvage - Otakara Disc (Japan) (Track 1).bin"
        t2_orig = ROOT / "rom/Happy Salvage - Otakara Disc (Japan) (Track 2).bin"
        t1_size = t1_orig.stat().st_size
        t2_bytes = t2_orig.read_bytes()
        if built_bin.stat().st_size != t1_size + len(t2_bytes):
            sys.exit(f"otakara_en.bin size {built_bin.stat().st_size} != Track 1 ({t1_size}) + Track 2 ({len(t2_bytes)})")
        with built_bin.open("rb") as f:
            t1_data = f.read(t1_size)
            t2_data = f.read()
        if t2_data != t2_bytes:
            sys.exit("otakara_en.bin Track 2 audio differs from original Track 2")
        out = ROOT / "build/otakara_en_track1.bin"
        out.write_bytes(t1_data)
        print(f"wrote {out.relative_to(ROOT).as_posix()} ({len(t1_data):,} bytes, Track 2 verified identical)")
        return 0
    sys.exit("usage: python -X utf8 tools/audit.py --jp-left | --debug-off | --otakara-track1")


if __name__ == "__main__":
    sys.exit(main())
