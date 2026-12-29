"""Story pass: the review agent (D7) reads whole chapters; each report names the sha1 of the text it was given.

    python -X utf8 tools/story_review.py run [ID ..]   regenerate the chapters, review each one without a report on its
                                                       current text (or the IDs), write the verdicts from those reports
    python -X utf8 tools/story_review.py check         exit 1 if a chapter of today's script has no report on that text
"""
import contextlib
import hashlib
import io
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import batches

ROOT, STORY = batches.ROOT, batches.ROOT / "work/qa/story"
CHAPTERS, REPORTS = STORY / "chapters", ROOT / "work/review/story"
AGENT = "codex"
PROMPT = """{brief}

Everything you need is below: run no commands, open no files. `-- ` lines in the chapter are the event's own commands,
not text. IF .. ENDIF blocks are mutually exclusive paths ($SELECT is the choice made at the last SELECT_WINDOW).
IF_FLAG a b LABEL jumps to LABEL when that flag is set, IFNOT_FLAG when it is not; EXIT ends the path. Never judge
lines of different paths, or of different EVENT_STARTs, as one running conversation.
Every ruling in the glossary is final, also where it departs from the Japanese: never report a line for following one.
Above all, Ruly is a child: every line to, from or about her is innocent on purpose, so never suggest an adult or
romantic reading. The other heroines are teenagers and their romance is kept chaste and vague on purpose. A line that is right but could be worded better is Minor. End the report with a line `===FIXES===`, then one `id<TAB>new English`
line per Critical or Important finding, nothing after them.

# docs/synopsis.md
{synopsis}

# docs/style-reference.md
{style}

# glossary.md
{glossary}

# The chapter: {name}
{chapter}"""


def skill(*args, **kw):
    return subprocess.run([sys.executable, "-X", "utf8", "tools/skill.py", *map(str, args)], cwd=ROOT, encoding="utf-8",
                          capture_output=True, **kw)


def reviewed(name, reports=REPORTS):
    """sha1 of the chapter text the report is about, or None."""
    path = reports / f"{name}.md"
    first = path.read_text("utf-8").partition("\n")[0] if path.exists() else ""
    return first.removeprefix("reviewed ") if first.startswith("reviewed ") else None


def stale(chapters, reports=REPORTS):
    return [p for p in sorted(chapters.glob("*.txt")) if reviewed(p.stem, reports) != hashlib.sha1(p.read_bytes()).hexdigest()]


def review(path):
    raw = path.read_bytes()
    read = lambda name: (ROOT / name).read_text("utf-8")
    prompt = PROMPT.format(brief=read("docs/story-reviewer-brief.md"), synopsis=read("docs/synopsis.md"), name=path.stem,
                           style=read("docs/style-reference.md"), glossary=read("glossary.md"), chapter=raw.decode("utf-8"))
    out = REPORTS / f"{path.stem}.md"
    draft = out.with_suffix(".draft")
    p = skill("review_agent.py", AGENT, "--out", draft, input=prompt)
    if p.returncode:
        return f"{path.stem}: review failed: {(p.stdout + p.stderr).strip()[-300:]}"
    out.write_text(f"reviewed {hashlib.sha1(raw).hexdigest()}\n{draft.read_text('utf-8')}", encoding="utf-8", newline="\n")
    draft.unlink()
    p = skill("qa_gate.py", "verdict", out, STORY / f"verdicts/{path.stem}.tsv")
    return p.stdout.strip() or p.stderr.strip()


def run(ids):
    if batches.chapters(ROOT / "docs/synopsis.md", CHAPTERS):
        return 1
    print(skill("qa_gate.py", "init", STORY / "manifest.tsv", CHAPTERS, "--glob", "*.txt", check=True).stdout.strip())
    REPORTS.mkdir(parents=True, exist_ok=True)
    todo = [CHAPTERS / f"{i}.txt" for i in ids] or stale(CHAPTERS)
    with ThreadPoolExecutor(4) as pool:
        for line in pool.map(review, todo):
            print(line, flush=True)
    return bool(stale(CHAPTERS))


def check():
    with tempfile.TemporaryDirectory() as tmp:
        with contextlib.redirect_stdout(io.StringIO()) as said:
            lost = batches.chapters(ROOT / "docs/synopsis.md", Path(tmp))
        bad = stale(Path(tmp))
        total = len(list(Path(tmp).glob("*.txt")))
    if lost:
        print(said.getvalue())
    for p in bad:
        print(f"{p.stem}: no report on its current text")
    print(f"{total - len(bad)} of {total} chapters reviewed as they read now")
    return bool(lost or bad)


if __name__ == "__main__":
    if sys.argv[1:2] not in (["run"], ["check"]):
        sys.exit(__doc__)
    sys.exit(run(sys.argv[2:]) if sys.argv[1] == "run" else check())
