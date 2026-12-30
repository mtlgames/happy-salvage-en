"""The one check, run by the pre-commit hook (tools/check.py) and as phase 7: unit tests, both discs built from a clean
staging folder, every translation check, the final English through the box gate, and an audit of the built bytes.

    python -X utf8 tools/check_insert.py
"""
import struct
import subprocess
import sys

import audit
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
    """(problems, {id: built string}) of one built disc."""
    tree, dest = ROOT / "work" / disc / "tree", ROOT / "work" / disc / "en"
    staged = {p.relative_to(dest).as_posix(): p.read_bytes() for p in dest.rglob("*") if p.is_file()}
    pictures = {r["path"].split(">")[0] for r in gfx.rows(gfx.GFX / "images.tsv") if r["disc"] == disc}
    head = f"work/{disc}/tree/"
    films = {path[len(head):] for path in movies.MOVIES.values() if path.startswith(head)}
    programs = {extract.EXE, extract.EVENT, markers.FONT} if disc == "happy" else set()
    allowed = pictures | films | programs
    bad = [f"{disc} {name}: not a file the build may write" for name in set(staged) - allowed]
    bad += [f"{disc} {name}: not written" for name in allowed - set(staged)]
    if bad:
        return bad, {}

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

    for name in films:  # audio and every sector header stay the original's
        old, new = (tree / name).read_bytes(), staged[name]
        if old == new:
            bad.append(f"{disc} {name}: still the Japanese movie")
        if len(old) != len(new) or any(old[i:i + 2336] != new[i:i + 2336] for i in range(0, len(old), 2336)
                                       if old[i + 8:i + 12] != b"\x60\x01\x01\x80"):
            bad.append(f"{disc} {name}: more than video changed")

    happy_exe = (ROOT / "work/happy/tree" / extract.EXE).read_bytes()
    for name in sorted(pictures - programs):
        bad += audit.redraws(disc, name, (tree / name).read_bytes(), staged[name], happy_exe)

    built = {}
    if disc == "happy":
        names = (extract.EXE, extract.EVENT, markers.FONT)
        problems, built = audit.program([(tree / n).read_bytes() for n in names], [staged[n] for n in names])
        bad += problems
        new_exe = staged[extract.EXE]
        for i in range(270):  # the compiled sector list against the ISO directory
            pointer, start = struct.unpack_from("<II", new_exe, markers.LBA + 8 * i)
            name = new_exe[pointer - extract.BASE:].split(b"\0", 1)[0].decode().lstrip("\\").replace("\\", "/")
            if files[name][0] != start:
                bad.append(f"sector list: {name} is at {files[name][0]}, the EXE says {start}")
                break
    return bad, built


def main():
    run("-m", "unittest", "discover", "-s", "tests")
    run("tools/build.py")
    run("tools/check_translation.py")
    windows.export_english(ROOT / "work/qa/english.tsv")
    run("tools/skill.py", "boxes.py", "work/qa/english.tsv", "docs/boxes.tsv")
    bad, built = check_disc("happy")
    bad += check_disc("otakara")[0]
    bad += audit.left_japanese(built, {
        "happy": (ROOT / "work/happy/en" / extract.EXE).read_bytes(),
        "otakara": (ROOT / "work/otakara/tree/SLPS_028.22").read_bytes()})
    wide = [r for r in (ROOT / "docs/wide.tsv").read_text(encoding="utf8").splitlines() if r[:1] != "#"]
    bad += [f"docs/wide.tsv still has {len(wide)} rows"] if wide else []
    print("\n".join(bad[:60]) or "insert OK: both discs hold the English and nothing else changed")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
