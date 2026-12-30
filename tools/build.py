"""Build build/<disc>_en.bin/.cue for both discs from the dumps in rom/ (checked against rom.sha1 first).

    python -X utf8 tools/build.py [happy|otakara ...]      # default: both

Each disc is unpacked once. Add --markers for the English engine test on happy."""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import check_rom

ROOT = Path(__file__).resolve().parents[1]
MKPSXISO = ROOT / "tools/mkpsxiso/mkpsxiso-2.30-win64"
DISCS = {"happy": "rom/Happy Salvage (Japan).cue", "otakara": "rom/Happy Salvage - Otakara Disc (Japan).cue"}
OTAKARA_DATA = ROOT / "rom/Happy Salvage - Otakara Disc (Japan) (Track 1).bin"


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


def restore_otakara_pvd(image):
    """Restore the eight omitted application bytes together with their original EDC/ECC."""
    sector = 2352
    with OTAKARA_DATA.open("rb") as src, image.open("r+b") as dst:
        src.seek(16 * sector)
        dst.seek(16 * sector)
        original = src.read(sector)
        rebuilt = dst.read(sector)
        if rebuilt == original:
            return
        # The Mode 2 Form 1 user data ends at raw offset 2072. Never undo
        # a change to volume size, root directory location, dates, etc.
        expected = original[:1058] + bytes(8) + original[1066:2072]
        if len(rebuilt) != sector or rebuilt[:2072] != expected:
            raise ValueError("unexpected change to Otakara sector 16, refusing to copy the original PVD")
        dst.seek(16 * sector)
        dst.write(original)


def repack(disc, destination):
    """Rebuild the pristine layout, independently of any later translation steps."""
    unpack(disc)
    image = destination / f"{disc}_en.bin"
    cue = image.with_suffix(".cue")
    run("mkpsxiso.exe", "-y", "-q", "-o", image, "-c", cue, f"work/{disc}/layout.xml")
    if disc == "otakara":
        restore_otakara_pvd(image)
    return cue


def build(disc, markers=False):
    unpack(disc)
    image = ROOT / "build" / f"{disc}_en.bin"
    cue = image.with_suffix(".cue")
    if markers and disc == "happy":
        from markers import stage
        layout = stage()
    else:
        from insert import stage
        layout = stage(disc)
    run("mkpsxiso.exe", "-y", "-q", "-o", image, "-c", cue, layout)
    if disc == "otakara":
        restore_otakara_pvd(image)
    return cue.relative_to(ROOT)


if __name__ == "__main__":
    discs = [arg for arg in sys.argv[1:] if arg != "--markers"] or list(DISCS)
    if set(discs) - set(DISCS):
        sys.exit(__doc__)
    check_rom.check()
    (ROOT / "build").mkdir(exist_ok=True)
    with ThreadPoolExecutor(2) as pool:
        for cue in pool.map(lambda disc: build(disc, "--markers" in sys.argv), discs):
            print("built", cue)
