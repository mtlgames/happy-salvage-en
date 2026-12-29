"""Cold-boot smoke test of both built discs, to the title screen: emu.py --smoke with tools/routes/boot_<disc>.txt.

    python -X utf8 tools/smoke.py [happy|otakara ...]      # default: both; exit 1 if any fails

Shots land in work/qa/smoke/<disc>/final.png."""
import subprocess
import sys
from pathlib import Path

from build import DISCS
from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
discs = sys.argv[1:] or list(DISCS)
if set(discs) - set(DISCS):
    sys.exit(__doc__)
runs = [subprocess.Popen([sys.executable, "-X", "utf8", f"{SCRIPTS}/emu.py", f"build/{d}_en.cue", "--out",
                          f"work/qa/smoke/{d}", "--route", f"tools/routes/boot_{d}.txt", "--smoke"], cwd=ROOT)
        for d in discs]
codes = [r.wait() for r in runs]
print("smoke:", ", ".join(f"{d} exit {c}" for d, c in zip(discs, codes)))
sys.exit(any(codes))
