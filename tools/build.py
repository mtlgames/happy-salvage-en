"""Build build/<disc>_en.bin/.cue for both discs from the dumps in rom/ (checked against rom.sha1 first).

    python -X utf8 tools/build.py [happy|otakara ...]      # default: both

Each disc is unpacked once into work/<disc>/tree + layout.xml. No edits are applied yet: the output equals the dump."""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import check_rom

ROOT = Path(__file__).resolve().parents[1]
MKPSXISO = ROOT / "tools/mkpsxiso/mkpsxiso-2.30-win64"
DISCS = {"happy": "rom/Happy Salvage (Japan).cue", "otakara": "rom/Happy Salvage - Otakara Disc (Japan).cue"}


def run(exe, *args, cwd=ROOT):
    path = MKPSXISO / exe
    if not path.is_file():
        sys.exit(f"missing {path}: python -X utf8 tools/skill.py fetch_emu.py mkpsxiso --version v2.30")
    r = subprocess.run([path, *args], cwd=cwd, capture_output=True, text=True, errors="replace")
    if r.returncode:
        sys.exit(f"{exe} failed ({r.returncode}):\n{r.stdout[-2000:]}{r.stderr[-2000:]}")


def unpack(disc):
    work = ROOT / "work" / disc
    if (work / "layout.xml").is_file():
        return
    work.mkdir(parents=True, exist_ok=True)
    # -x must be relative: dumpsxiso writes it verbatim into layout.xml. The layout is renamed into place
    # last, so an interrupted unpack is redone.
    run("dumpsxiso.exe", "-x", "tree", "-s", "layout.tmp.xml", "../../" + DISCS[disc], cwd=work)
    (work / "layout.tmp.xml").replace(work / "layout.xml")


def build(disc):
    unpack(disc)
    out = f"build/{disc}_en"
    run("mkpsxiso.exe", "-y", "-q", "-o", out + ".bin", "-c", out + ".cue", f"work/{disc}/layout.xml")
    return out + ".cue"


if __name__ == "__main__":
    discs = sys.argv[1:] or list(DISCS)
    if set(discs) - set(DISCS):
        sys.exit(__doc__)
    check_rom.check()
    (ROOT / "build").mkdir(exist_ok=True)
    with ThreadPoolExecutor(2) as pool:
        for cue in pool.map(build, discs):
            print("built", cue)
