"""String Viewer CLI for Happy Salvage (Disc 1, SLPS-02821).

Displays any EVENT.OUT string (by `<event_id>:<quote_idx>`), any SLPS_028.21 EXE string
(`exe:<hex_ram_addr>`), or any item name (`item:<0..127>`) in the game's real dialogue box
from a cold boot, logs `TEXT <id>` for textcover.py, and builds a contact sheet.

Examples:
    python -X utf8 tools/debug/viewer.py --rom build/happy_en.cue --out work/qa/viewer_demo \
        --ids 10:0,10:1,37:0,10021:0,exe:80011710,item:1,item:2 --sheet
"""
from __future__ import annotations

import argparse
import re
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

EXE_PATH = ROOT / "work/happy/tree/SLPS_028.21"
EVENT_PATH = ROOT / "work/happy/tree/T/EVENT.OUT"
INDEX_RAM = 0x800B0120
ITEM_TABLE_RAM = 0x800AE590
ITEM_STRIDE = 0x2C
EVENT_COUNT = 1115

QUOTE_RE = re.compile(rb'"([^"\r\n;]+)"')


def load_event_index(exe_bytes: bytes) -> dict[str, tuple[int, int]]:
    base = struct.unpack_from("<I", exe_bytes, 0x18)[0] - 0x800
    tbl = INDEX_RAM - base
    raw_entries = []
    for i in range(EVENT_COUNT):
        nptr, sec, _ = struct.unpack_from("<IHH", exe_bytes, tbl + i * 8)
        noff = nptr - base
        name = exe_bytes[noff : exe_bytes.find(b"\x00", noff)].decode("ascii", errors="replace")
        raw_entries.append((name, sec))
    ev_size_secs = EVENT_PATH.stat().st_size // 2048
    out = {}
    for i, (name, sec) in enumerate(raw_entries):
        end_sec = raw_entries[i + 1][1] if i + 1 < len(raw_entries) else ev_size_secs
        out[name] = (sec, end_sec)
        if name.endswith(".TXT") and name[:-4].isdigit():
            out[str(int(name[:-4]))] = (sec, end_sec)
    return out


def extract_event_quotes(ev_bytes: bytes, sec: int, end_sec: int) -> list[bytes]:
    chunk = ev_bytes[sec * 2048 : end_sec * 2048].rstrip(b"\x00")
    quotes = []
    for line in chunk.splitlines():
        s = line.strip()
        if not s or s.startswith(b"//") or s.startswith(b"CG_DRAW"):
            continue
        for m in QUOTE_RE.finditer(s):
            quotes.append(m.group(1))
    return quotes


def resolve_spec(spec: str, ev_index: dict[str, tuple[int, int]], ev_bytes: bytes) -> tuple[str, str]:
    """Return (id, viewer_lua_spec) for one CLI token."""
    if spec.startswith("exe:"):
        addr = int(spec[4:], 16)
        return spec, f"ram:{addr:08X}"
    if spec.startswith("item:"):
        idx = int(spec[5:], 0)
        if not 0 <= idx < 128:
            raise ValueError(f"item index out of range: {idx}")
        addr = ITEM_TABLE_RAM + idx * ITEM_STRIDE
        return spec, f"ram:{addr:08X}"
    if ":" in spec:
        ev_key, q_idx_s = spec.split(":", 1)
        q_idx = int(q_idx_s, 0)
        if ev_key not in ev_index:
            raise KeyError(f"Unknown EVENT.OUT script: {ev_key}")
        sec, end_sec = ev_index[ev_key]
        quotes = extract_event_quotes(ev_bytes, sec, end_sec)
        if not 0 <= q_idx < len(quotes):
            raise IndexError(f"{ev_key} has {len(quotes)} quotes, requested {q_idx}")
        return f"ev_{ev_key}_{q_idx}", f"hex:{quotes[q_idx].hex()}"
    raise ValueError(f"Unsupported string spec {spec!r}: use <event>:<idx>, exe:<hex>, or item:<0..127>")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", default="build/happy_en.cue")
    ap.add_argument("--out", required=True)
    ap.add_argument("--ids", help="Comma-separated string specs: 10:0,37:0,10021:0,exe:80011710,item:1")
    ap.add_argument("--list-file", help="Pre-built viewer TSV file (id<TAB>ram:..|hex:..)")
    ap.add_argument("--hold", type=int, default=45, help="Frames to wait after rendering each string before shooting")
    ap.add_argument("--sheet", action="store_true", help="Build a zoomed text-box contact sheet after the run")
    args = ap.parse_args(argv)

    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.list_file:
        tsv_path = Path(args.list_file).resolve()
        count = sum(1 for ln in tsv_path.read_text(encoding="utf-8").splitlines() if ln.strip() and not ln.startswith("#"))
    else:
        if not args.ids:
            sys.exit("Specify --ids or --list-file")
        exe_bytes = EXE_PATH.read_bytes()
        ev_bytes = EVENT_PATH.read_bytes()
        ev_index = load_event_index(exe_bytes)
        rows = [resolve_spec(tok.strip(), ev_index, ev_bytes) for tok in args.ids.split(",") if tok.strip()]
        tsv_path = out_dir / "viewer_list.tsv"
        tsv_path.write_text("\n".join(f"{sid}\t{sp}" for sid, sp in rows) + "\n", encoding="utf-8")
        count = len(rows)

    # Frame budget: ~3100 frames cold boot + (hold + 60) frames per string + headroom
    frames = 3400 + count * (args.hold + 80)
    cmd = [
        sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "emu.py"),
        args.rom, "--out", str(out_dir),
        "--script", str(ROOT / "tools/debug/viewer.lua"),
        "--var", f"LIST_FILE='{tsv_path.as_posix()}'",
        "--var", f"HOLD={args.hold}",
        "--frames", str(frames),
        "--debugger", "--smoke",
    ]
    r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode != 0:
        return r.returncode

    log_txt = (out_dir / "log.txt").read_text(encoding="utf-8", errors="replace")
    shown = [ln.split()[1] for ln in log_txt.splitlines() if ln.startswith("TEXT ")]
    print(f"viewer: {len(shown)}/{count} strings shown -> {out_dir}")
    if len(shown) != count or "VIEWER_DONE" not in log_txt:
        print("viewer: incomplete run! Check", out_dir / "log.txt", file=sys.stderr)
        return 1

    if args.sheet:
        shots = sorted(out_dir.glob("v_*.png"))
        if shots:
            scmd = [
                sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "sheet.py"),
                *[str(p) for p in shots],
                "--crop", "8,160,304,76", "--zoom", "2", "--cols", "2",
                "--out", str(out_dir / "viewer_sheet.png"),
            ]
            subprocess.run(scmd, cwd=ROOT, check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
