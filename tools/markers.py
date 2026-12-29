"""Produce a numbered English stress build without writing into script/ or tree/."""
from collections import defaultdict
import re
import struct
import subprocess
from xml.etree import ElementTree

import extract
import latin

ROOT = extract.ROOT
WORK = ROOT / "work/happy"
STAGE = WORK / "markers"
FONT = "T/KANJI.OUT"
LBA = 0x800AD690 - extract.BASE
ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
SAMPLE = " The quick brown fox jumps over the lazy dog!"
TORTURE = "".join(map(chr, range(32, 127)))


def token(i):
    return "".join(ALPHABET[i // n % 36] for n in (1296, 36, 1))


def fill(prefix, pixels, capacity):
    """Grow a sample up to the tighter of the pixel and byte limits."""
    line = prefix
    left = pixels - latin.width(line)
    for c in SAMPLE * 2:
        if left < latin.WIDTH[c] or len(line) >= capacity:
            break
        line += c
        left -= latin.WIDTH[c]
    if left >= 8 or len(line) == capacity:
        return line.rstrip()
    # Hit the final column even when a space or a 1px remainder would be invisible.
    if left == 1 or line.endswith(" "):
        left += latin.WIDTH[line[-1]]
        line = line[:-1]
    suffix = ("", "", "!", ".", "i!", "s", "X", "s!", "W", "X.")[left]
    return (line + suffix)[:capacity]


def special(entry):
    # Whitespace and pure substitution glue carry no independent label.
    if entry.box in ("number", "card_title", "habitat", "party") or entry.id == "exe:80018050":
        return True
    return not entry.raw.decode("cp932").replace("%s", "").strip()


def column(key, pixels):
    """Fill a whole strip before the next sprite's fixed U offset."""
    label = key if pixels < 24 else "[" + key + "]"
    spare = pixels - latin.width(label)
    if spare < 0 or spare == 1:
        label = key
        spare = pixels - latin.width(label)
    assert spare >= 0 and spare != 1
    cells, tail = divmod(spare, 12)
    if tail == 1:
        cells -= 1
        tail += 12
    spaces, odd = divmod(tail - 3*(tail%2), 4)
    suffix = ("." if tail%2 else "") + " " * spaces + ("!" if odd else "")
    result = label + "\x7f"*cells + suffix
    assert latin.width(result) == pixels
    return result


def marker(e, key):
    label = "[" + key + "]"
    if not e.slot:
        if e.id == "10:1":
            return label + "  " + TORTURE[:30] + "\n" + TORTURE[30:61] + "\n" + TORTURE[61:]
        pixels = dict(dialogue=192, narration=240, choice=204, treasure=204,
                      creature=132, description=204)[e.box]
        count = min(e.raw.decode("cp932").count("@") + 1, 3 if e.box in ("dialogue", "narration") else 5)
        if e.box in ("creature", "choice"):
            count = 1
        if e.id in ("10:0", "10:4", "10021:1", "10022:1"):
            count = 5 if e.box in ("treasure", "description") else 3
            limit = 50
        elif e.id in ("15331:0", "10022:0"):
            limit = 45
        else:
            limit = min(30, max(6, len(e.raw) // count))
        return "\n".join(fill(label, pixels, limit) for _ in range(count))
    a = e.offset + extract.BASE
    capacity = e.slot - 1
    rows = e.raw.split(b"\n")
    # The status routines concatenate strings with sprintf(buf, fmt, buf, ...).
    # A literal before that first %s corrupts the source. Some fragments get
    # sampled later as separate 12px sprites, so keep their original spacing.
    if e.box == "status":
        compact = {
            0x180ac: "%sQ\x1f", 0x180bc: "%s" + column(key, 24),
            0x180c4: "%s%sT\x1f", 0x180cc: "%s" + column(key, 24),
            0x181c8: "%s" + column(key, 84), 0x181dc: column(key, 72) + "%s\x7f",
            0x181f0: "%s%s6\x1f", 0x181f8: "%s" + "\x7f"*4 + "%s7\x1f",
            0x18218: "%s9X", 0x1825c: "%sCX", 0x1827c: "%s" + column(key, 48) + "%s\x7f",
            0x1828c: "%s%sFX", 0x182a4: "%s"+label, 0x182b8: "%sIX%s\x7f",
            0x182dc: "%s" + column(key, 24),
        }
        if a - 0x80000000 in compact:
            return compact[a - 0x80000000]
    if a in (0x80011574, 0x8001159c, 0x80011d94):
        return "\x7f" * (2 if a == 0x80011574 else 3) + "%s\x7f%s" + key[-2:] + "\n"
    if a == 0x80011f34:
        return "%s" + key
    if a == 0x80018038:
        return "%s%s" + label
    if e.box == "heroine":
        return column(key, 48)
    if e.box == "item":
        return column(key, 90) + "X"
    menu = a in (0x80011754, 0x800117c4, 0x80011804, 0x8001183c, 0x8001188c,
                 0x800119d8, 0x80011ab4, 0x80011ac4, 0x80011ad8)
    if menu:
        return "\n".join("   " + key + str(i) for i in range(len(rows)))
    if e.box == "save_choice":
        return "\n".join((">" if b"\x81\xa8" in row else " ") + label for row in rows)
    out = []
    for i, row in enumerate(rows):
        parts = re.findall(rb"%[sd]", row)
        fmt = " ".join(part.decode() for part in parts)
        literal = row.replace(b"%s", b"").decode("cp932").strip()
        value = (label if i == 0 or literal and not fmt else "") + fmt
        if len(value) > capacity:
            value = key + fmt.replace(" ", "")
        out.append(value)
    if len(rows) == 1 and b"%" not in e.raw:
        pixels = dict(tool=120, action=120, category=84, rank=48,
                      status=156, evaluation=156).get(e.box, 184)
        if a in (0x80011ba0, 0x80011bac, 0x80017230, 0x8001723c):
            pixels = 60
        if a == 0x80018208:
            pixels = 72
        return fill(label, pixels, capacity)
    return "\n".join(out)


def entries(exe, event):
    for name, group in extract.documents(exe, event).items():
        ids = [s.split("\t", 1)[0] for s in (ROOT / "script" / name).read_text(
            encoding="utf8").splitlines()[1:]]
        if ids != [e.id for e in group]:
            raise ValueError(f"{name} ID drift")
        yield from group


def insert(exe, event, replacements):
    """Re-index whole scripts. Never overwrite the start of MAP.P after the last index."""
    result = bytearray(exe)
    chunks = defaultdict(list)
    for e, data in replacements.items():
        if b"\0" in data:
            raise ValueError(f"{e.id} contains a terminator")
        if e.slot:
            if len(data) >= e.slot:
                raise ValueError(f"{e.id} exceeds {e.slot - 1} bytes: {data!r}")
            result[e.offset:e.offset+e.slot] = data.ljust(e.slot, b"\0")
        else:
            if len(data) > 254 or any(c in data for c in (b'"', b";", b"\r", b"\n")):
                raise ValueError(f"{e.id} invalid event field or exceeds 256-byte token buffer")
            chunks[e.source].append((e.offset, e.offset+len(e.raw), data))
    out = bytearray()
    for i, (name, (first, end)) in enumerate(extract.event_index(exe, len(event)).items()):
        struct.pack_into("<H", result, extract.INDEX-extract.BASE+8*i+4, len(out)//2048)
        start = first*2048
        chunk = bytearray(event[start:end*2048].rstrip(b"\0"))
        for lo, hi, data in sorted(chunks[name], reverse=True):
            chunk[lo-start:hi-start] = data
        if len(chunk) >= 0x6800 or any(len(row) >= 510 for row in chunk.split(b"\n")):
            raise ValueError(f"{name}: chunk ({len(chunk)}) or command exceeds RAM")
        out.extend(chunk.ljust(max(end-first, len(chunk)//2048+1)*2048, b"\0"))
    return result, out


def rebase(exe, event, font):
    # 0x800197f4 uses a compiled sector list, including a final end sentinel.
    delta = 0
    for i in range(271):
        pos = LBA + 8*i
        name, start = struct.unpack_from("<II", exe, pos)
        struct.pack_into("<I", exe, pos+4, start+delta)
        if i in (36, 39):
            path, data = (extract.EVENT, event) if i == 36 else (FONT, font)
            if not exe.startswith(("\\"+path.replace("/", "\\")).encode()+b"\0", name-extract.BASE):
                raise ValueError("unexpected LBA table")
            end, = struct.unpack_from("<I", exe, pos+12)
            delta += (len(data)+2047)//2048 - (end-start)
    if name:
        raise ValueError("missing LBA sentinel")


def stage():
    exe = (WORK / "tree" / extract.EXE).read_bytes()
    event = (WORK / "tree" / extract.EVENT).read_bytes()
    replacements = {}
    rows = []
    for i, e in enumerate(entries(exe, event)):
        if special(e):
            continue
        key = token(i)
        text = marker(e, key)
        replacements[e] = latin.encode(text, not e.slot)
        rows.append("\t".join((key, e.id, e.box, text.replace("\n", r"\n"))))
    patched, scripts = insert(exe, event, replacements)
    font = latin.font((WORK / "tree" / FONT).read_bytes())
    rebase(patched, scripts, font)
    (STAGE / "T").mkdir(parents=True, exist_ok=True)
    (STAGE / "ids.tsv").write_text("\n".join(rows)+"\n", encoding="utf8")
    (STAGE / extract.EXE).write_bytes(patched)
    (STAGE / extract.EVENT).write_bytes(scripts)
    (STAGE / FONT).write_bytes(font)
    subprocess.run([ROOT / "tools/armips/armips.exe", ROOT / "tools/english.asm", "-erroronwarning"],
                   cwd=STAGE, check=True)
    layout = ElementTree.parse(WORK / "layout.xml")
    for path in (extract.EXE, extract.EVENT, FONT):
        node, = layout.findall(".//file[@name='%s']" % path.split("/")[-1])
        node.set("source", "markers/" + path)
    layout.write(WORK / "markers.xml", encoding="utf8")
    print(len(rows), "markers,", len(scripts)//2048, "EVENT sectors")
    return WORK / "markers.xml"
