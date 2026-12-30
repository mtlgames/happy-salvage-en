"""Pixel budgets for the game renderer. IDs are stable even if EVENT sectors move."""
import re
from functools import cache
from itertools import product

import extract
import latin
import markers


# Substitution widths in 12-pixel units. Include the accumulated strip for
# sprintf(buf, "%s...", buf) and pad out counts to their full printed size.
ARGS = {
    0x1574: (8, 2), 0x159c: (8, 2), 0x18c8: (3, 11), 0x18d8: (7, 2),
    0x18fc: (3,), 0x1914: (7,), 0x1958: (7,), 0x1964: (3,),
    0x1a2c: (7,), 0x1b8c: (7,), 0x1d94: (8, 2), 0x1da4: (7,), 0x1e2c: (7,),
    0x1f34: (2,), 0x2038: (7,), 0x2610: (4, 7, 3, 2, 2),
    0x72cc: (6,), 0x7374: (3,), 0x801c: (8,), 0x8030: (8,), 0x8038: (10, 3),
    0x80ac: (6,), 0x80bc: (7,), 0x80c4: (13, 6), 0x80cc: (12,),
    0x810c: (6,), 0x8120: (6,), 0x813c: (6,), 0x8158: (6,), 0x8174: (6,),
    0x8190: (6,), 0x81ac: (6,), 0x81c8: (4,), 0x81dc: (4,), 0x81f0: (11, 6),
    0x81f8: (18, 6), 0x8218: (6,), 0x824c: (6,), 0x825c: (6,),
    0x827c: (10, 6), 0x828c: (10, 6), 0x82a4: (7,), 0x82b8: (15, 2), 0x82dc: (1,),
}

FIELDS = {
    "inventory": (0x1574, 0x1584), "sale": (0x159c, 0x1d94),
    "ports": (0x1754,), "title": (0x17c4,), "menu": (0x1804,),
    "treasure_toc": (0x183c,), "marine_toc": (0x188c,),
    "heading": (0x18c8, 0x18fc, 0x1964), "details": (0x18d8, 0x1914, 0x1958),
    "confirm": (0x19d8, 0x26d4, 0x26ec), "slot": (0x2610, 0x2640),
    "cash": (0x1a2c,), "shop_menu": (0x1ab4, 0x1ac4, 0x1ad8),
    "price": (0x1b8c,), "buy": (0x1ba0, 0x1bac), "offer": (0x1e88, 0x1e98),
    "answer": (0x1ea8, 0x1eb0), "quantity": (0x1f34,),
    "surface": (0x7230, 0x723c), "earned": (0x72cc,), "crew": (0x72ec,),
    "notice": (0x720c, 0x7248, 0x7354, 0x7374, 0x7398, 0x73c4, 0x73e8, 0x7410, 0x7434,
               0x801c, 0x8030, 0x8038),
    "level": (0x80ac,), "funds": (0x80bc, 0x80cc), "totals": (0x80c4,),
    "promotion": (0x80d4, 0x80f0, 0x810c),
    "stats": (0x8120, 0x813c, 0x8158, 0x8174, 0x8190, 0x81ac),
    "partner": (0x81c8, 0x81dc), "technique": (0x81f0, 0x81f8),
    "damage": (0x8208, 0x8218), "summary": (0x8220,), "count": (0x824c, 0x825c),
    "score": (0x8264, 0x827c, 0x828c), "request": (0x8294, 0x82a4, 0x82b8),
    "report": (0x82c4,), "page": (0x82dc,),
}
GROUP = {addr: group for group, values in FIELDS.items() for addr in values}


def groups(e):
    if e.box == "item":
        return ("inventory_name", "sale_name", "stock_name", "purchase_name", "book_name", "notice_name",
                "request_name")
    if e.box == "rank":
        return ("rank", "slot_rank")
    if e.box == "heroine":
        return ("partner_name", "summary_name")
    if e.box == "dialogue":
        return ("dialogue",)
    if e.slot:
        addr = (extract.BASE + e.offset) & 65535
        if addr in GROUP:
            return (GROUP[addr],)
        if e.box in ("title", "save", "dive"):
            return ("message",)
        if e.box == "shop":
            return ("shop",)
    return (e.box,)


def limits():
    rows = (extract.ROOT / "docs/boxes.tsv").read_text(encoding="utf8").splitlines()
    result = {}
    for row in rows:
        if row and not row.startswith("#"):
            group, mode, width, _, lines, note = row.split("\t")
            if mode != "px" or not note or group in result:
                raise ValueError(row)
            result[group] = int(width), int(lines)
    return result


# Arguments that are inserted names, not digit cells: {format: {argument: what fills it}}. A part is a box of script rows
# (the widest one as the build stores it) or one more format's id, expanded the same way.
NAMED = {
    0x1574: {0: ("item",)}, 0x159c: {0: ("item",)}, 0x1d94: {0: ("item",)},
    0x18c8: {1: ("item", "creature")},
    0x801c: {0: ("item",)}, 0x8030: {0: ("item",)}, 0x8038: {0: ("exe:80018030",)},
    0x82a4: {0: ("exe:80018294",)}, 0x82b8: {0: ("exe:80018294", "item")},
}


@cache
def script():
    """id -> (box, English) of script/*.tsv."""
    out = {}
    for name in ("events.tsv", "exe.tsv"):
        lines = (extract.ROOT / "script" / name).read_text(encoding="utf8").splitlines()
        head = lines[0].split("\t")
        for line in lines[1:]:
            row = dict(zip(head, line.split("\t")))
            out[row["id"]] = row["box"], row["en"]
    return out


@cache
def widest(part):
    if part.startswith("exe:"):
        text = plain(script()[part][1])
        names = NAMED.get(int(part[4:], 16) & 65535, {})
        return text % tuple(widest_of(p) for p in names.values()) if "%s" in text else text
    texts = (plain(en) for box, en in script().values() if box == part and en)
    if part in FIXED:
        texts = (pad(text, FIXED[part], 31) for text in texts)
    return max(texts, key=latin.width)


def widest_of(parts):
    """One argument: the listed parts side by side, except that item and creature names are alternatives."""
    if parts == ("item", "creature"):
        return max(map(widest, parts), key=latin.width)
    return "".join(map(widest, parts))


def expand(e, text, real=False):
    """The text with the widest values in its placeholders; `real` takes inserted names from the English script."""
    if not e.slot:
        return text
    fmt = re.findall(r"%[sd]", e.raw.decode("cp932"))
    if fmt != re.findall(r"%[sd]", text):
        raise ValueError(f"{e.id} format mismatch")
    args = ARGS.get((extract.BASE + e.offset) & 65535, ())
    if len(fmt) != len(args):
        raise ValueError(f"{e.id}: missing placeholder widths")
    text = text.rstrip("\n")
    if not args:
        return text  # "200% Output" is no format
    named = NAMED.get((extract.BASE + e.offset) & 65535, {}) if real else {}
    return text % tuple(widest_of(named[i]) if i in named else "88" * n for i, n in enumerate(args))


LIMITS = limits()
FIXED = {"item": 114, "rank": 48, "heroine": 48}  # name cells the game follows with a count or price
# tools/insert.py moves these out of their original slots: item names into 32-byte rows, the rest behind the glyph code.
RELOCATED = {"exe:80011664", "exe:8001188C", "exe:80017850", "exe:800182FC", "exe:8001841C"}


def room(e):
    if not e.slot:
        return 254
    return 31 if e.box == "item" else 99 if e.id in RELOCATED else e.slot - 1


def budget(e):
    """Narrowest width and fewest rows over every window that shows the entry."""
    sizes = [LIMITS[g] for g in groups(e)]
    return min(px for px, _ in sizes), min(rows for _, rows in sizes)


def plain(text):
    """script/*.tsv notation to the characters latin.py measures and encodes."""
    text = text.replace("{br}", "\n").replace("{lf}", "\n").replace("{12}", "\x7f").replace("{6}", "\x1f")
    return re.sub(r"\{(\d+)\}", lambda m: blank(int(m[1])), text)


def blank(px):
    """The fewest blank codes that advance px pixels."""
    out = ""
    while px:
        n = max(b for b in latin.BLANKS if b <= px)
        out += chr(n)
        px -= n
    return out


def wrap(text, px):
    """The fewest lines that fit, as even as they get, so no word ends up alone on the last one."""
    out = []
    for paragraph in text.split("\n"):
        words = re.split(r" (?!F\$)", paragraph)  # "10,000 F$" stays on one line
        best = [(0, 0, [])]  # (lines, squared slack, the lines) of each tail of the paragraph, shortest tail first
        for i in reversed(range(len(words))):
            fits = []
            for j in range(i + 1, len(words) + 1):
                line = " ".join(words[i:j])
                slack = px - latin.width(line)
                if slack < 0 and j > i + 1:
                    break
                lines, cost, rest = best[len(words) - j]
                if 0 < i == len(words) - 1:
                    cost += 10 * px * px  # a lone last word loses to any other break of as many lines
                fits.append((lines + 1, cost + slack * slack, [line, *rest]))
            best.append(min(fits))
        out += best[-1][2]
    return "\n".join(out)


def pad(text, px, room):
    """Fill a name cell to exactly px. A name too long for a trailing blank code gets wider word spaces."""
    spare = px - latin.width(text)
    if spare <= 0:
        return text
    if len(text + blank(spare)) <= room or " " not in text:
        return text + blank(spare)
    words = text.split(" ")
    gaps = min((g for g in product(range(4, 27), repeat=len(words) - 1) if sum(g) == spare + 4*len(g)),
               key=lambda g: (sum(len(blank(n)) for n in g), max(g) - min(g)))
    return words[0] + "".join(blank(n) + word for n, word in zip(gaps, words[1:]))


def layout(e, en):
    """The English exactly as the build stores it: event text wrapped, name cells padded."""
    text = plain(en)
    if not e.slot:
        return wrap(text, budget(e)[0])
    return pad(text, FIXED[e.box], room(e)) if e.box in FIXED else text


def problems(e, en):
    """Why the English does not fit its windows or its storage."""
    text = layout(e, en)
    out = []
    try:
        shown = expand(e, text, real=True).split("\n")
    except ValueError as error:
        return [str(error)]
    px, rows = budget(e)
    if (widest := max(map(latin.width, shown))) > px:
        out.append(f"{widest} px in a {px} px window")
    if len(shown) > rows:
        out.append(f"wraps to {len(shown)} lines, the window has {rows}: cut about "
                   f"{sum(map(len, shown[rows:]))} letters")
    size = len(latin.encode(text, not e.slot))
    if size > room(e):
        out.append(f"{size} bytes, room for {room(e)}")
    return out


def export_english(dest):
    """The final English for the skill's boxes.py, one row per window a string shows in; raises on a line that does
    not fit. tools/audit.py proves the build stores exactly these strings."""
    tree = markers.WORK / "tree"
    budgets, rows, errors = limits(), [], []
    for e in markers.entries((tree / extract.EXE).read_bytes(), (tree / extract.EVENT).read_bytes()):
        if markers.special(e):
            continue
        en = script()[e.id][1]
        errors += [f"{e.id}: {p}" for p in problems(e, en)]
        shown = expand(e, layout(e, en), real=True).rstrip("\n")
        jp = e.raw.decode("cp932").replace("@", "\n")
        for j, group in enumerate(groups(e)):
            if group not in budgets:
                errors.append(f"{e.id}: no box {group}")
            rows.append("\t".join((e.id if not j else f"{e.id}#{j+1}", group, jp.replace("\n", r"\n"),
                                   shown.replace("\x7f", "   ").replace("\x1f", "\u2002").replace("\n", r"\n"))))
    if errors:
        raise ValueError("\n".join(errors[:20]))
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text("\n".join(rows) + "\n", encoding="utf8")


def export(dest):
    budgets = limits()
    rows, errors, seen = [], [], set()
    source = markers.WORK / "tree"
    orig = [(source / name).read_bytes() for name in (extract.EXE, extract.EVENT)]
    built = [(markers.STAGE / name).read_bytes() for name in (extract.EXE, extract.EVENT)]
    events = {e.id: e.raw for e in extract.event_entries(*built)}
    for i, e in enumerate(markers.entries(*orig)):
        raw = built[0][e.offset:e.offset+e.slot].split(b"\0")[0] if e.slot else events[e.id]
        if markers.special(e):
            if raw != e.raw:
                raise ValueError(f"{e.id} changed a reserved field")
            continue
        marker = markers.marker(e, markers.token(i))
        if raw != latin.encode(marker, not e.slot):
            raise ValueError(f"marker missing in {e.id}")
        text = expand(e, marker)
        jp = e.raw.decode("cp932").replace("@", "\n")
        for j, group in enumerate(groups(e)):
            seen.add(group)
            px, count = budgets[group]
            lines = text.split("\n")
            widest = max(map(latin.width, lines))
            if widest > px or len(lines) > count:
                errors.append(f"{e.id} {group}: {widest}x{len(lines)} > {px}x{count}")
            key = e.id if not j else f"{e.id}#{j+1}"
            rows.append("\t".join((key, group, jp.replace("\n", r"\n"),
                                   text.replace("\x7f", "   ").replace("\x1f", "\u2002").replace("\n", r"\n"))))
    if errors:
        raise ValueError("\n".join(errors[:20]))
    if seen != set(budgets):
        raise ValueError(f"unused groups: {set(budgets)-seen}")
    dest.write_text("\n".join(rows)+"\n", encoding="utf8")
    print(f"Checked {len(rows)} placements in {len(seen)} groups")
