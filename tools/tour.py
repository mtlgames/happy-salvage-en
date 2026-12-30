"""QA tour of the built Happy Salvage disc, and the same tour of the Japanese one beside it.

    python -X utf8 tools/tour.py [SCENE..] [--jp] [--jobs 4] [--list]

Event scenes (ev_00010 ..) play every line of a run of event scripts through the game (tools/debug/events.lua), about
100 strings per emulator run. Menu scenes come from tools/debug/tour.tsv (scenes of tools/debug/warp.lua plus presses;
o_*: the Otakara Disc, through warp_otakara.lua).
Output: work/qa/tour/<scene>/ (--jp: work/qa/tour_jp/), with frames/, sheets for the reviewers and log.txt. A string
counts as shown ("TEXT <number>", work/qa/strings.tsv) only when the bytes the game drew are the ones the script owes.
Scenes whose strings, code, font and tour scripts did not change are skipped. Exit 1 if a run fails, or if an event
scene did not draw one of its strings.
"""
import argparse
import hashlib
import re
import shutil
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import audit
import extract
import insert
import latin
import windows
from skill import SCRIPTS

sys.path.append(SCRIPTS)
from pool import run_cmd, run_pool  # noqa: E402

ROOT = extract.ROOT
QA = ROOT / "work/qa"
DEBUG = ROOT / "tools/debug"
ROMS = {("happy", False): "build/happy_en.cue", ("happy", True): "rom/Happy Salvage (Japan).cue",
        ("otakara", False): "build/otakara_en.cue", ("otakara", True): "rom/Happy Salvage - Otakara Disc (Japan).cue"}
# Per disc: its warp script, and the scene of it that leaves the disc on its first menu.
WARPS = {"happy": ("warp.lua", "title_menu"), "otakara": ("warp_otakara.lua", "main_menu")}
BLOCK = 100
UNDRAWN = {line.split("\t")[0] for line in (ROOT / "docs/text_unshown.tsv").read_text(encoding="utf-8").splitlines()}


def strings():
    """({id: English bytes}, {id: Japanese bytes}, entries, event entries)."""
    exe, event = extract.originals()
    texts = audit.texts(exe, event)[0]
    english = {e.id: data for e, data in texts.items()}
    events = [e for e in texts if e.box in ("dialogue", "narration", "choice") and not e.slot]
    return english, {e.id: e.raw for e in texts}, list(texts), events


def event_scenes(events):
    """{scene: [entries]}: consecutive events, cut where a run reaches BLOCK strings."""
    by_event = defaultdict(list)
    for e in events:
        if not e.source.startswith("$"):  # $~6930 is a copy of 6930 that no EVENT_CALL can name
            by_event[int(e.id.split(":")[0])].append(e)
    out, block = {}, []
    for number in sorted(by_event):
        block += by_event[number]
        if len(block) >= BLOCK:
            out[f"ev_{int(block[0].id.split(':')[0]):05d}"] = block
            block = []
    if block:
        out[f"ev_{int(block[0].id.split(':')[0]):05d}"] = block
    return out


def menu_scenes():
    """{scene: {column: value}} of tools/debug/tour.tsv."""
    lines = [l.split("\t") for l in (DEBUG / "tour.tsv").read_text(encoding="utf-8").splitlines()
             if l[:1] not in ("#", "")]
    head = lines[0]
    for row in lines:
        if len(row) != len(head):
            raise ValueError(f"tour.tsv: {row[0]} has {len(row)} columns, not {len(head)}")
    return {row[0]: dict(zip(head, ("" if cell == "-" else cell for cell in row))) for row in lines[1:]}


def disc(scene):
    return "otakara" if scene.startswith("o_") else "happy"


def emu(out, rom, *args):
    return [sys.executable, "-X", "utf8", f"{SCRIPTS}/emu.py", rom, "--out", str(out), "--debugger", *map(str, args)]


def sheet(out, frames, *args):
    if frames:
        subprocess.run([sys.executable, "-X", "utf8", f"{SCRIPTS}/sheet.py", *map(str, frames), "--out", str(out), *args],
                       check=True, stdout=subprocess.DEVNULL)


def drawn(log):
    """[(event, line or None, frame, bytes)] in order, from a drawlog.lua log."""
    at = (0, 0)
    for line in log.splitlines():
        word, *rest = line.split()  # emu.py's log has no blank lines
        if word == "LINE":
            at = int(rest[0]), int(rest[1])
        elif word == "DRAW":
            yield at, bytes.fromhex(rest[2])


class Tour:
    def __init__(self, jp):
        self.jp = jp
        self.out = QA / ("tour_jp" if jp else "tour")
        self.english, self.japanese, self.entries, events = strings()
        self.want = self.japanese if jp else self.english
        self.events, self.menus = event_scenes(events), menu_scenes()
        self.numbers = {i: n for n, i in enumerate(self.english, 1)}
        code = [ROOT / "tools" / n for n in ("english.asm", "english_full.asm", "latin.py", "insert.py")]
        self.code = b"" if jp else b"".join(p.read_bytes() for p in code)
        self.menu_key = {"happy": b"", "otakara": b""}
        if not jp:  # menus also show redrawn pictures
            for on in self.menu_key:
                pictures = sorted((ROOT / "gfx/out").glob(f"{on}_*/*.png"))
                if on == "otakara":  # its two movies are scenes
                    pictures += sorted((ROOT / "gfx/movies").glob("happy*.tsv")) + [
                        ROOT / p for p in ("gfx/styles.tsv", "tools/movies.py", "tools/mdec.py", "tools/gfx_draw.py")]
                self.menu_key[on] = b"".join(hashlib.sha1(p.read_bytes()).digest() for p in pictures)

    def key(self, scene):
        if scene in self.events:
            own = b"\0".join(self.want[e.id] for e in self.events[scene])
            scripts = ["events.lua", "drawlog.lua"]
        else:
            text = self.want.values() if disc(scene) == "happy" else ()
            own = repr(self.menus[scene]).encode() + self.menu_key[disc(scene)] + b"\0".join(text)
            scripts = [WARPS[disc(scene)][0], "viewer.lua", "drawlog.lua"]
        return hashlib.sha1(self.code + own + b"".join((DEBUG / s).read_bytes() for s in scripts)).hexdigest()

    def views(self, ids):
        """[(id, bytes)] for a viewer scene: placeholders hold the widest name or number they can get."""
        out = []
        for i in ids.split():
            data = self.want[i]
            if b"%s" in data:
                e = next(e for e in self.entries if e.id == i)
                if self.jp:
                    args = windows.ARGS[(extract.BASE + e.offset) & 65535]
                    data = data % tuple("８".encode("cp932") * n for n in args)
                else:
                    data = latin.encode(windows.expand(e, windows.plain(windows.script()[i][1]), real=True))
            out.append((i, data))
        return out

    def base(self, disc):
        """A state on the first menu of this very disc image, so a run does not boot from zero."""
        cue = ROOT / ROMS[disc, self.jp]
        script, scene = WARPS[disc]
        track = cue.parent / re.search(r'FILE "(.+)"', cue.read_text())[1]
        with track.open("rb") as f:
            sha = hashlib.file_digest(f, "sha1").hexdigest()
        out = QA / "base" / (("jp" if self.jp else "en") + ("_otakara" if disc == "otakara" else ""))
        state, stamp = out / "title.sstate", out / "disc.sha1"
        if not (state.exists() and stamp.exists() and stamp.read_text() == sha):
            out.mkdir(parents=True, exist_ok=True)
            cmd = emu(out, cue, "--script", DEBUG / script, "--var", f"SCENE='{scene}'", "--frames", 2700,
                      "--state-out", state)
            if run_cmd(cmd, out / "run.log", 300) or f"WARP {scene}" not in (out / "log.txt").read_text(encoding="utf-8"):
                sys.exit(f"no title state: see {out}/run.log")
            stamp.write_text(sha)
        return state

    def run(self, scene):
        out = self.out / scene
        shutil.rmtree(out, ignore_errors=True)
        out.mkdir(parents=True)
        frames = out / "frames"
        on = disc(scene)
        rom, warp = ROMS[on, self.jp], DEBUG / WARPS[on][0]
        scripts = ["--state-in", self.states[on]]
        if on == "happy":
            scripts += ["--script", DEBUG / "drawlog.lua"]
        if scene in self.events:
            numbers = list(dict.fromkeys(int(e.id.split(":")[0]) for e in self.events[scene]))
            budget = 2000 + 200 * len(self.events[scene])
            cmd = emu(frames, rom, *scripts, "--script", DEBUG / "events.lua", "--frames", budget,
                      "--var", "EVENTS={" + ",".join(map(str, numbers)) + "}")
        else:
            m = self.menus[scene]
            if m["warp"] == "viewer":
                frames.mkdir()
                rows = self.views(m["steps"])
                (frames / "list.tsv").write_text("".join(f"{i}\thex:{data.hex()}\t{m['vars']}\n" for i, data in rows))
                cmd = emu(frames, rom, *scripts, "--script", DEBUG / "viewer.lua", "--frames", 2000 + 150 * len(rows),
                          "--var", f"LIST_FILE='{(frames / 'list.tsv').as_posix()}'", "--var", "HOLD=60")
            else:
                pressed = steps(m["steps"])
                cmd = emu(frames, rom, *scripts, "--script", warp, "--var", f"SCENE='{m['warp']}'",
                          "--frames", 4000 + sum(w + 1 for w, _, _ in pressed), "--var", "STEP_SHOTS=1",
                          "--var", "STEPS={" + ",".join(f'{{{w},"{b}",{h}}}' for w, b, h in pressed) + "}",
                          *[x for v in m["vars"].split("|") if v for x in ("--var", v)])
            if m["card"]:
                cmd += ["--sav", ROOT / m["card"]]
        code = run_cmd(cmd, out / "run.log", 900)
        return code or self.finish(scene, out, frames)

    def finish(self, scene, out, frames):
        """Write the coverage log and the sheets of a finished run; non-zero if an event scene missed a string."""
        log = (frames / "log.txt").read_text(encoding="utf-8", errors="replace")
        draws, everything = defaultdict(set), set()
        for at, data in drawn(log):
            draws[at].add(data)
            everything.add(data)
        if scene in self.events:
            missing, choices = [], set()
            for e in self.events[scene]:
                at = int(e.id.split(":")[0]), e.line
                if e.box == "choice":
                    choices.add(f"e{at[0]:05d}_{at[1]:03d}.png")
                if not any(self.want[e.id] in d for d in draws[at]):
                    missing.append(e.id)
            shown = [e.id for e in self.events[scene] if e.id not in missing]
            shots = sorted(frames.glob("e*.png"))
            sheet(out / "sheet.png", [p for p in shots if p.name not in choices],
                  "--crop", "0,150,320,80", "--zoom", "2", "--cols", "2", "--max", "16")
            sheet(out / "choice_sheet.png", [p for p in shots if p.name in choices],
                  "--zoom", "2", "--cols", "2", "--max", "6")
            missing = [i for i in missing if i not in UNDRAWN]
        else:
            if "STEPS_DONE" not in log and "VIEWER_DONE" not in log:
                (out / "missing.txt").write_text("the route did not finish\n")
                return 1
            shown = [i for i, data in self.want.items() if any(match(data, d) for d in everything)]
            missing = []
            m = self.menus[scene]
            paired = m["warp"] == "viewer" or "SIGNS=" in m["vars"]  # tile n shows the same thing on both discs
            sheet(out / "sheet.png", sorted(frames.glob("[sv][0-9_]*.png")), "--zoom", "2", "--cols", "2", "--max", "6",
                  *([] if paired else ["--changed", "0.004"]))  # a press past the last page repeats the page
        (out / "log.txt").write_text("".join(f"TEXT {self.numbers[i]:X}\n" for i in shown))
        if missing:
            (out / "missing.txt").write_text("\n".join(missing) + "\n")
        return 1 if missing else 0


def steps(text):
    """'240 circle*3;95 down:60' -> [(240, "circle", 6), .., (95, "down", 60)]: wait, button, frames held."""
    out = []
    for step in text.split(";"):
        wait, button = step.split()
        button, _, times = button.partition("*")
        button, _, hold = button.partition(":")
        out += [(int(wait), button, int(hold or 6))] * int(times or 1)
    return out


def match(owed, data):
    """Is `owed` (it may hold %s and %d) what the game drew in `data`? Blank padding at either end does not count."""
    owed = owed.strip(b" \x1f\x7f")
    if len(owed) < 2:
        return False
    if b"%" not in owed:
        return owed in data
    parts = [re.escape(p) for p in re.split(rb"%\d*[sd]", owed)]
    return len(b"".join(parts)) > 1 and re.search(b".{0,60}?".join(parts), data, re.S) is not None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scenes", nargs="*", help="names or globs like ev_1*; default: all")
    ap.add_argument("--jp", action="store_true", help="tour the original disc")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--list", action="store_true", help="print the scene names")
    args = ap.parse_args()
    tour = Tour(args.jp)
    names = [*tour.events, *tour.menus]
    if args.scenes:
        names = [n for n in names if any(Path(n).match(s) for s in args.scenes)]
    if not names:
        sys.exit("no such scene")
    if args.list:
        print("\n".join(names))
        return
    if not args.scenes and tour.out.exists():  # a scene taken off the list must not count as evidence
        for old in {p.name for p in tour.out.iterdir() if p.is_dir()} - set(names):
            shutil.rmtree(tour.out / old)
    QA.mkdir(parents=True, exist_ok=True)
    (QA / "strings.tsv").write_text("".join(f"{i}\t{n:X}\n" for i, n in tour.numbers.items()), encoding="utf-8")
    tour.states = {on: tour.base(on) for on in {disc(n) for n in names}}
    results = run_pool(names, tour.run, workers=args.jobs, key=tour.key, marker=lambda n: tour.out / n / "done")
    bad = {n: r for n, r in results.items() if r.startswith("FAIL")}
    for n, r in sorted(bad.items()):
        note = tour.out / n / "missing.txt"
        print(f"{r} {n}: {note.read_text().split()[:12] if note.exists() else 'see run.log'}")
    print(f"tour: {len(results)} scenes, {sum(r == 'skipped' for r in results.values())} unchanged, {len(bad)} failed")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
