"""Phase 7 check: build both discs, pass every translation check, and prove the build wrote only where it may.

    python -X utf8 tools/check_insert.py
"""
import re
import struct
import subprocess
import sys
from pathlib import Path

import archives
import extract
import gfx
import insert
import markers
import movies
import windows

ROOT = extract.ROOT


def run(*args):
    if subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT).returncode:
        sys.exit(f"FAIL {' '.join(args)}")


def exe_writes(exe, new):
    """Bytes of the executable the build changed outside every allowed range."""
    base = extract.BASE
    allowed = [(0x8002C32C, insert.STRINGS_END), (0x8002C5E0, 0x8002C5E4), (0x8002C600, 0x8002C608),
               (0x8002F808, 0x8002F8C8), (0x8003378C, 0x80033790)]
    allowed += [(a, a + 4) for a in (0x80028B10, 0x80028E24, 0x800297B4, 0x80029AF0, 0x80060A64, 0x80060A84)]
    allowed += [(a, a + 4) for refs in insert.REFS.values() for ref in refs
                for a in ((ref,) if isinstance(ref, int) else ref)]
    allowed += [(a, a + 4) for a in (base + markers.LBA + 8 * i + 4 for i in range(271))]
    allowed += [(a, a + 2) for a in (extract.INDEX + 8 * i + 4 for i in range(extract.EVENT_COUNT))]
    allowed += [(base + e.offset, base + e.offset + e.slot) for e in extract.exe_entries(exe)
                if not markers.special(e) and e.box != "item" and e.id not in windows.RELOCATED]
    ok = bytearray(len(exe))
    for lo, hi in allowed:
        ok[lo - base:hi - base] = b"\1" * (hi - lo)
    return [f"{i + base:08X}" for i in range(len(exe)) if exe[i] != new[i] and not ok[i]]


def event_writes(exe, event, new_exe, new_event):
    """Scripts whose bytes outside the quoted text changed."""
    old, new = extract.event_index(exe, len(event)), extract.event_index(new_exe, len(new_event))
    bare = lambda data, span: re.sub(rb'"[^"\r\n]*"', b'""', data[span[0] * 2048:span[1] * 2048].rstrip(b"\0"))
    return [name for name in old if bare(event, old[name]) != bare(new_event, new[name])]


def disc_files(image):
    """{path: (first sector, size)} from the ISO directory."""
    files = {}

    def read(lba, size):
        out = bytearray()
        for i in range((size + 2047) // 2048):
            image.seek((lba + i) * 2352 + 24)
            out.extend(image.read(2048))
        return out[:size]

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


def check_disc(disc):
    tree, dest = ROOT / "work" / disc / "tree", ROOT / "work" / disc / "en"
    staged = {p.relative_to(dest).as_posix(): p.read_bytes() for p in dest.rglob("*") if p.is_file()}
    allowed = {r["path"].split(">")[0] for r in gfx.rows(gfx.GFX / "images.tsv") if r["disc"] == disc}
    head = f"work/{disc}/tree/"
    films = {path[len(head):] for path in movies.MOVIES.values() if path.startswith(head)}
    allowed |= films
    if disc == "happy":
        allowed |= {extract.EXE, extract.EVENT, markers.FONT}
    bad = [f"{disc} {name}: not a file the build may write" for name in set(staged) - allowed]
    bad += [f"{disc} {name}: not written" for name in allowed - set(staged)]

    with (ROOT / "build" / f"{disc}_en.bin").open("rb") as image:
        files, read = disc_files(image)
        for name, data in staged.items():
            lba, size = files[name]
            if name.endswith(".STR"):  # 2336-byte sectors: compare the user data of the video ones
                for i in range(len(data) // 2336):
                    sector = data[i * 2336:(i + 1) * 2336]
                    if sector[8:12] == b"\x60\x01\x01\x80" and read(lba + i, 2048) != sector[8:2056]:
                        bad.append(f"{disc} {name}: sector {i} differs on the disc")
                        break
            elif read(lba, size) != data:
                bad.append(f"{disc} {name}: the disc holds something else")

    for name in films & set(staged):  # audio and every sector header stay the original's
        old, new = (tree / name).read_bytes(), staged[name]
        if len(old) != len(new) or any(old[i:i + 2336] != new[i:i + 2336] for i in range(0, len(old), 2336)
                                       if old[i + 8:i + 12] != b"\x60\x01\x01\x80"):
            bad.append(f"{disc} {name}: more than video changed")

    if disc == "happy":
        exe, event = [(tree / name).read_bytes() for name in (extract.EXE, extract.EVENT)]
        new_exe, new_event = staged[extract.EXE], staged[extract.EVENT]
        bad += [f"EXE write outside the allowed ranges at {a}" for a in exe_writes(exe, new_exe)[:20]]
        bad += [f"{name}: changed outside quoted text" for name in event_writes(exe, event, new_exe, new_event)[:20]]
        font = (tree / markers.FONT).read_bytes()
        if staged[markers.FONT][:len(font)] != font:
            bad.append("KANJI.OUT: the original glyphs changed")
        for i in range(270):  # the compiled sector list against the ISO directory
            pointer, start = struct.unpack_from("<II", new_exe, markers.LBA + 8 * i)
            name = new_exe[pointer - extract.BASE:].split(b"\0", 1)[0].decode().lstrip("\\").replace("\\", "/")
            if files[name][0] != start:
                bad.append(f"sector list: {name} is at {files[name][0]}, the EXE says {start}")
                break
    return bad


def main():
    run("tools/build.py")
    run("tools/check_translation.py")
    bad = check_disc("happy") + check_disc("otakara")
    wide = [r for r in (ROOT / "docs/wide.tsv").read_text(encoding="utf8").splitlines() if r[:1] != "#"]
    bad += [f"docs/wide.tsv still has {len(wide)} rows"] if wide else []
    print("\n".join(bad) or "insert OK: both discs hold the English and nothing else changed")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
