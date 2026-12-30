"""The one check, run by the pre-commit hook (tools/check.py) and as phase 7: unit tests, both discs built from a clean
staging folder, every translation check, the final English through the box gate, and an audit of the built bytes.

    python -X utf8 tools/check_insert.py
"""
import re
import struct
import subprocess
import sys

import audit
import build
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


def tracks(cue):
    """The .bin files a cue names."""
    return [cue.parent / name for name in re.findall(r'^FILE "(.+)" BINARY', cue.read_text(), re.M)]


def check_disc(disc):
    """(problems, {id: built string}, {name: the program as read from the built disc}) of one built disc."""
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
        return bad, {}, {}

    cue = ROOT / "build" / f"{disc}_en.cue"
    (data_track, *audio), (old_track, *old_audio) = tracks(cue), tracks(ROOT / build.DISCS[disc])
    with data_track.open("rb") as image, old_track.open("rb") as original:
        if old_audio:  # one built .bin holds both tracks
            tail = old_audio[0].read_bytes()
            start = image.seek(0, 2) - len(tail)
            image.seek(start)
            if audio or image.read() != tail or start != old_track.stat().st_size:
                bad.append(f"{disc}: the audio track changed or moved")
        problems, files, read = audit.disc_image(image, original, staged)
        bad += [f"{disc} {p}" for p in problems]
        exe = extract.EXE if disc == "happy" else "SLPS_028.22"
        built_programs = {n: read(*files[n]) for n in (exe, *([extract.EVENT] if disc == "happy" else []))}

    for name in films:
        if (tree / name).read_bytes() == staged[name]:
            bad.append(f"{disc} {name}: still the Japanese movie")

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
    return bad, built, built_programs


def main():
    run("-m", "unittest", "discover", "-s", "tests")
    run("tools/build.py")
    run("tools/check_translation.py")
    windows.export_english(ROOT / "work/qa/english.tsv")
    run("tools/skill.py", "boxes.py", "work/qa/english.tsv", "docs/boxes.tsv")
    bad, built, happy = check_disc("happy")
    problems, _, otakara = check_disc("otakara")
    bad += problems
    if happy and otakara:
        bad += audit.left_japanese(built, {"happy": happy[extract.EXE], "otakara": otakara["SLPS_028.22"]},
                                   happy[extract.EVENT])
    wide = [r for r in (ROOT / "docs/wide.tsv").read_text(encoding="utf8").splitlines() if r[:1] != "#"]
    bad += [f"docs/wide.tsv still has {len(wide)} rows"] if wide else []
    print("\n".join(bad[:60]) or "insert OK: both discs hold the English and nothing else changed")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
