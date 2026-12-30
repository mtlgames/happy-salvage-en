"""Stage the English files of one disc under work/<disc>/en/ and write the mkpsxiso layout that uses them.

tools/build.py calls stage(); nothing under work/<disc>/tree/ is written."""
import shutil
import struct
import subprocess
from xml.etree import ElementTree

import extract
import gfx
import latin
import markers
import movies
import windows

ROOT = extract.ROOT
NAMES = 0x13000  # item names, 128 rows of 32 bytes, behind the font in the 0x19000 KANJI.OUT buffer
STRINGS_END = 0x8002C4D8  # end of the dead routine that holds the glyph code (tools/english.asm)
# How the game reaches each string that no longer fits its slot: a pointer word, or a lui/addiu pair.
REFS = {
    "exe:80011664": [0x800AE248],
    "exe:8001188C": [(0x800273BC, 0x800273C0)],
    "exe:80017850": [(0x80060850, 0x80060858)],
    "exe:800182FC": [0x800B40F8],
    "exe:8001841C": [0x800B4068],
    "exe:800120EC": [(0x8002B3EC, 0x8002B3F0)],
}
FULLWIDTH = {n: n + 0xFEE0 for n in range(33, 127)} | {32: 0x3000}  # the BIOS card screen draws SJIS only


def rows():
    """id -> English of script/*.tsv."""
    out = {}
    for name in ("events.tsv", "exe.tsv"):
        lines = (ROOT / "script" / name).read_text(encoding="utf8").splitlines()
        head = lines[0].split("\t")
        for line in lines[1:]:
            row = dict(zip(head, line.split("\t")))
            out[row["id"]] = row["en"]
    return out


def relocate(exe, strings, start):
    """Pack strings from start to STRINGS_END and repoint the game at them."""
    at = (start + 3) & ~3
    for key, data in strings.items():
        if at + len(data) + 1 > STRINGS_END:
            raise ValueError(f"no room for {key}")
        exe[at - extract.BASE:at - extract.BASE + len(data) + 1] = data + b"\0"
        old = int(key[4:], 16)
        for ref in REFS[key]:
            if isinstance(ref, int):
                pos = ref - extract.BASE
                if struct.unpack_from("<I", exe, pos)[0] != old:
                    raise ValueError(f"{key}: no pointer at {ref:08X}")
                struct.pack_into("<I", exe, pos, at)
                continue
            for addr, was, new in zip(ref, ((old + 0x8000) >> 16, old & 0xFFFF), ((at + 0x8000) >> 16, at & 0xFFFF)):
                pos = addr - extract.BASE
                if struct.unpack_from("<H", exe, pos)[0] != was:
                    raise ValueError(f"{key}: unexpected instruction at {addr:08X}")
                struct.pack_into("<H", exe, pos, new)
        at = (at + len(data) + 4) & ~3


def armips(source, cwd):
    subprocess.run([ROOT / "tools/armips/armips.exe", ROOT / "tools" / source, "-erroronwarning"], cwd=cwd, check=True)


def english(dest):
    """EXE, events and font of the happy disc in English: {path: bytes}."""
    tree = ROOT / "work/happy/tree"
    exe, event = [(tree / name).read_bytes() for name in (extract.EXE, extract.EVENT)]
    en = rows()
    replacements, moved = {}, {}
    names = [latin.encode(windows.blank(windows.FIXED["item"]))] * 128
    for e in markers.entries(exe, event):
        text = en[e.id]
        if e.box == "card_title":
            moved[e.id] = text.translate(FULLWIDTH).encode("cp932")
        if markers.special(e) or not text:
            continue
        data = latin.encode(windows.layout(e, text), not e.slot)
        if len(data) > windows.room(e):
            raise ValueError(f"{e.id}: {len(data)} bytes, room for {windows.room(e)}")
        if e.box == "item":
            names[int(e.id[5:])] = data
        elif e.id in windows.RELOCATED:
            moved[e.id] = data
        else:
            replacements[e] = data
    patched, scripts = markers.insert(exe, event, replacements)
    font = latin.font((tree / markers.FONT).read_bytes()).ljust(NAMES, b"\0")
    font += b"".join(name.ljust(32, b"\0") for name in names)
    markers.rebase(patched, scripts, font)

    (dest / "T").mkdir(parents=True, exist_ok=True)
    target = dest / extract.EXE
    target.write_bytes(patched)
    armips("english.asm", dest)
    armips("english_full.asm", dest)
    patched = bytearray(target.read_bytes())
    # The strings go behind the glyph code, wherever it ends now.
    lo, hi = 0x8002C32C - extract.BASE, STRINGS_END - extract.BASE
    end = max(i for i in range(lo, hi) if patched[i] != exe[i]) + 1
    relocate(patched, moved, end + extract.BASE)
    return {extract.EXE: bytes(patched), extract.EVENT: bytes(scripts), markers.FONT: bytes(font)}


def stage(disc):
    """Write the changed files and return the layout XML that builds the disc from them."""
    work = ROOT / "work" / disc
    dest = work / "en"
    shutil.rmtree(dest, ignore_errors=True)  # a file the build no longer writes must not linger
    files = english(dest) if disc == "happy" else {}
    for path, data in gfx.insert(disc, files).items():
        if len(data) != (work / "tree" / path).stat().st_size:
            print(f"note: {disc} {path} changed size")
        files[path] = data
    for name, path in movies.MOVIES.items():
        head = f"work/{disc}/tree/"
        if path.startswith(head):
            files[path[len(head):]] = movies.patched(name)
    for path, data in files.items():
        (dest / path).parent.mkdir(parents=True, exist_ok=True)
        (dest / path).write_bytes(data)

    layout = ElementTree.parse(work / "layout.xml")
    used = set()

    def walk(node, prefix):
        for child in node:
            if child.tag == "dir":
                walk(child, prefix + child.get("name") + "/")
            elif child.tag == "file" and prefix + child.get("name") in files:
                path = prefix + child.get("name")
                child.set("source", "en/" + path)
                used.add(path)

    walk(layout.find(".//directory_tree"), "")
    if used != set(files):
        raise ValueError(f"not in the layout: {sorted(set(files) - used)}")
    layout.write(work / "en.xml", encoding="utf8")
    return work / "en.xml"
