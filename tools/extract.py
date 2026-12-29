"""Extract the original, indexed Happy Salvage script. Never overwrite translations.

    python -X utf8 tools/extract.py --out work/extracted
"""
import argparse
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
import re
import struct

import build
import check_rom
from tbl import Table

ROOT = Path(__file__).resolve().parents[1]
BASE = 0x8000F800
INDEX = 0x800B0120
EVENT_COUNT = 1115
SECTOR = 2048
EXE = "SLPS_028.21"
EVENT = "T/EVENT.OUT"
TEMPLATE = "9999.TXT"
HEAD = "id\tbox\tspeaker\tjp\ten\tsource\tline\toffset\tlength\tslot"

# Exclusive ends. Split at jump tables, numeric constants, save ID and file paths.
POOLS = [
    (0x8001156C, 0x800115AC, "inventory"),
    (0x800115D4, 0x80011674, "category"),
    (0x80011674, 0x800116EC, "rank"),
    (0x80011710, 0x800117F4, "title"),
    (0x80011804, 0x8001182C, "book"),
    (0x8001183C, 0x80011948, "book"),
    (0x80011958, 0x80011978, "book"),
    (0x8001198C, 0x800119E8, "save"),
    (0x80011A18, 0x8001206C, "shop"),
    (0x80012088, 0x800120B4, "number"),
    (0x800120EC, 0x80012100, "card_title"),
    (0x80012100, 0x800125B4, "save"),
    (0x80012610, 0x800126D4, "save"),
    (0x80012B6C, 0x80012BC8, "dialogue"),
    (0x8001720C, 0x80017458, "dive"),
    (0x80017840, 0x80017874, "tool_use"),
    (0x8001801C, 0x80018058, "pickup"),
    (0x80018058, 0x800180AC, "heroine"),
    (0x800180AC, 0x800182E4, "status"),
    (0x800182FC, 0x800184A4, "action"),
]
# RAM start, count, stride, name field including NUL. The rest is binary.
RECORDS = {
    "save_choice": (0x800126D4, 2, 24, 24),
    "item": (0x800AE564, 128, 44, 18),
    "party": (0x800AFF64, 9, 14, 12),
    "evaluation": (0x800B3E24, 15, 27, 27),
    "tool": (0x800B4100, 8, 17, 17),
}


@dataclass(frozen=True)
class Entry:
    id: str
    box: str
    offset: int
    raw: bytes
    source: str = EXE
    line: int = 0
    speaker: str = ""
    slot: int = 0  # original space including NUL and alignment, zero for event quotes

    def row(self, table):
        jp, used = table.decode(self.raw, length=len(self.raw))
        if used != len(self.raw) or table.encode(jp) != self.raw:
            raise ValueError(f"{self.id}: failed byte roundtrip")
        fields = (self.id, self.box, self.speaker, jp, "", self.source, str(self.line),
                  f"{self.offset:06X}", str(used), str(self.slot))
        if any(re.search(r"[\t\r\n]", field) for field in fields):
            raise ValueError(f"{self.id}: unsafe TSV value")
        return "\t".join(fields)


def exe_entries(exe):
    for start, stop, box in POOLS:
        pos = start - BASE
        while pos < stop - BASE:
            end = exe.index(0, pos, stop - BASE)
            nxt = (end + 4) & ~3
            if pos == end or any(exe[end:nxt]) or nxt > stop - BASE:
                raise ValueError(f"unexpected {box} padding at {pos:#x}")
            yield Entry(f"exe:{BASE + pos:08X}", box, pos, exe[pos:end], slot=nxt - pos)
            pos = nxt
    for box, (addr, count, stride, width) in RECORDS.items():
        for i in range(count):
            pos = addr - BASE + i * stride
            end = exe.index(0, pos, pos + width)
            if any(exe[end:pos + width]):
                raise ValueError(f"nonzero padding in {box} {i}")
            if box == "item" and i == 0 and end == pos:
                continue  # empty sentinel
            if end == pos:
                raise ValueError(f"empty {box} {i}")
            key = f"item:{i}" if box == "item" else f"exe:{BASE + pos:08X}"
            yield Entry(key, box, pos, exe[pos:end], slot=width)


def event_index(exe, size):
    """Filename -> (first sector, exclusive end). No sentinel after the last entry."""
    if size % SECTOR:
        raise ValueError("unaligned EVENT.OUT")
    starts = {}
    for i in range(EVENT_COUNT):
        ptr, sector, pad = struct.unpack_from("<IHH", exe, INDEX - BASE + i * 8)
        if not 0x80013C18 <= ptr < 0x8001705C or pad:
            raise ValueError(f"bad EVENT index record {i}")
        pos = ptr - BASE
        name = exe[pos:exe.index(0, pos, 0x8001705C - BASE)].decode("ascii")
        if name in starts or not re.fullmatch(r"(?:\$~)?\d+\.TXT", name):
            raise ValueError(f"bad EVENT filename {name}")
        starts[name] = sector
    bounds = [*starts.values(), size // SECTOR]
    if bounds[0] or any(not 0 < b - a <= 13 for a, b in zip(bounds, bounds[1:])):
        raise ValueError("invalid EVENT sectors")
    return {key: (bounds[i], bounds[i+1]) for i, key in enumerate(starts)}


QUOTE = re.compile(rb'"([^"\r\n;]+)"')
# Two malformed lines end in a third quote. The engine stops at the second.
TAILS = {"16161.TXT", "6240.TXT"}


def quoted_lines(chunk):
    """Yield line number, byte offset, command bytes, matches. Shared by the viewer."""
    for line_no, line in enumerate(re.finditer(rb"(?m)^([^\r\n]*)", chunk.rstrip(b"\0")), 1):
        data = line[1]
        if b'"' not in data or data.lstrip().startswith(b"//"):
            continue
        # TIM identifiers. SET_CHARA also has real dialogue in 5050.TXT.
        if re.match(rb'^SET_CHARA "(?:79TNA00|16TNB02C|02TNA01)"', data):
            continue
        yield line_no, line.start(), data, list(QUOTE.finditer(data))


def event_entries(exe, event):
    for name, (first, end) in event_index(exe, len(event)).items():
        if name == TEMPLATE:
            continue
        stem = name[:-4]
        key = str(int(stem)) if stem.isdigit() else stem
        chunk = event[first * SECTOR:end * SECTOR]
        idx = 0
        for number, pos, line, matches in quoted_lines(chunk):
            if not matches or line.count(b'"') != 2 * len(matches):
                if not (name in TAILS and len(matches) == 1 and line.count(b'"') == 3
                        and line[matches[0].end():].startswith(b"@ ") and line.endswith(b'"')):
                    raise ValueError(f"unbalanced quotes {name}:{number}")
            previous = 0
            for col, match in enumerate(matches):
                prefix = line[previous:match.start()].decode("cp932").strip()
                previous = match.end()
                speaker = ""
                if name == "10021.TXT":
                    box = "treasure"
                elif name == "10022.TXT":
                    box = ("creature", "description", "habitat")[col]
                elif line.startswith(b"SELECT_WINDOW"):
                    box = "choice"
                elif prefix == "DISP_DRAW":
                    box = "narration"
                else:
                    box = "dialogue"
                    words = prefix.rsplit("DRAW", 1)[-1].removeprefix("SET_CHARA").split()
                    if words:
                        speaker = words[0]
                offset = first * SECTOR + pos + match.start(1)
                yield Entry(f"{key}:{idx}", box, offset, match[1], name, number, speaker)
                idx += 1


def originals():
    check_rom.check()
    build.unpack("happy")
    tree = ROOT / "work/happy/tree"
    return (tree / EXE).read_bytes(), (tree / EVENT).read_bytes()


def documents(exe, event):
    return {"events.tsv": list(event_entries(exe, event)), "exe.tsv": list(exe_entries(exe))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="directory for new TSV files")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    docs = documents(*originals())
    table = Table.load(ROOT / "tbl/jp.tbl")
    for name in docs:
        if (args.out / name).exists():
            parser.error(f"{name} already exists, choose a fresh directory")
    for name, entries in docs.items():
        rows = [entry.row(table) for entry in entries]
        with (args.out / name).open("x", encoding="utf-8", newline="\n") as f:
            f.write("\n".join([HEAD, *rows]) + "\n")
        print(name, len(rows), "rows,", sum(len(e.raw) for e in entries), "bytes")
        print(dict(Counter(e.box for e in entries)))


if __name__ == "__main__":
    main()
