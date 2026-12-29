"""Readable JP script for the story digest: work/digest/NN.txt, about 24k characters each.

    python -X utf8 tools/tl_dump.py

Every event keeps its header comments (the writers' scene titles and branch notes), flags, choices and lines."""
import re
import sys

import extract

OUT = extract.ROOT / "work/digest"
KEEP = re.compile(r"^(//(?!\s*(■|♪|MSG_DRAW|CHARA_DRAW|XA_PLAY|SET_MAP|＠|顔のみ|リアクション)).*[぀-ヿ一-鿿].*"
                  r"|(IF|IF_FLAG|IFNOT_FLAG|FLAG_ON|EVENT_CALL|NEXT\d*:).*)")
QUOTE = re.compile(r'"([^"]*)"')


def digest(text):
    out = []
    for line in text.splitlines():
        line = line.strip()
        if KEEP.match(line):
            out.append(line)
        elif "_DRAW " in line and not line.startswith("//") and (quotes := QUOTE.findall(line)):
            head = line.split('"')[0].split()
            name = head[-2] if len(head) > 2 and not head[-1].isdigit() else head[-1]
            if "MSG_DRAW" in head or "CHARA_DRAW" in head:
                name = head[max(i for i, w in enumerate(head) if w in ("MSG_DRAW", "CHARA_DRAW")) + 1:][:1]
                name = name[0] if name else "?"
            out.append(f"{name}: {' // '.join(quotes)}".replace("@　", "").replace("@", ""))
        elif line.startswith("SELECT_WINDOW"):
            out.append("CHOICE " + " | ".join(QUOTE.findall(line)))
    return out


def main():
    tree = extract.ROOT / "work/happy/tree"
    exe, event = (tree / extract.EXE).read_bytes(), (tree / extract.EVENT).read_bytes()
    OUT.mkdir(parents=True, exist_ok=True)
    parts, size = [[]], 0
    index = extract.event_index(exe, len(event))
    for name, (first, end) in sorted(index.items(), key=lambda kv: int(re.sub(r"\D", "", kv[0]))):
        if name in ("9999.TXT", "10021.TXT", "10022.TXT", "$~6930.TXT"):
            continue
        rows = digest(event[first * 2048:end * 2048].rstrip(b"\0").decode("cp932", "replace"))
        text = [f"## {name}", *rows]
        length = sum(map(len, text))
        if size + length > 24000 and parts[-1]:
            parts.append([])
            size = 0
        parts[-1] += text
        size += length
    for old in OUT.glob("*.txt"):
        old.unlink()
    for i, rows in enumerate(parts):
        (OUT / f"{i:02d}.txt").write_text("\n".join(rows) + "\n", encoding="utf8")
        print(f"{i:02d}", next(r for r in rows if r.startswith("##")), len(rows), sum(map(len, rows)))


if __name__ == "__main__":
    sys.exit(main())
