"""Phase 6 check: script batches, their review findings, every graphics group, movie text and the story pass, all at once. Exit 1 if any fails.

    python -X utf8 tools/check_translation.py
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import gfx

JOBS = [["tools/batches.py", "check"], ["tools/batches.py", "lint"], ["tools/check_reviews.py"], ["tools/movies.py", "check"],
        ["tools/story_review.py", "check"],
        ["tools/skill.py", "qa_gate.py", "check", "work/qa/story/manifest.tsv", "work/qa/story/verdicts",
         "--polish", "docs/polish.md"],
        *(["tools/gfx.py", "check", g] for g in sorted({r["group"] for r in gfx.rows(gfx.GFX / "images.tsv")}))]


def run(job):
    p = subprocess.run([sys.executable, "-X", "utf8", "-W", "ignore", *job], cwd=gfx.ROOT, capture_output=True, text=True,
                       encoding="utf-8")
    return job, p.returncode, (p.stdout + p.stderr).strip()


with ThreadPoolExecutor(6) as pool:
    results = list(pool.map(run, JOBS))
for job, code, text in results:
    print(f"{'FAIL' if code else 'ok':4} {' '.join(job[:3])}: {text if code else text.splitlines()[-1] if text else ''}")
sys.exit(any(code for _, code, _ in results))
