"""Rebuild, check the pressed bytes, boot and measure the marker build."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import struct
import subprocess
import sys

import extract
import latin
import markers
from skill import SCRIPTS

sys.path.append(str(SCRIPTS))
from sheet import read_png

OUT = Path("work/qa/markers")
DISC = Path("build/happy_en.cue")


def check_image():
    """Walk the ISO directory independent of mkpsxiso and the compiled file table."""
    with DISC.with_suffix(".bin").open("rb") as f:
        def read(lba, size):
            result = bytearray()
            for i in range((size+2047)//2048):
                f.seek((lba+i)*2352+24)
                result.extend(f.read(2048))
            return result[:size]

        files = {}

        def directory(record, prefix):
            data = read(*struct.unpack_from("<I4xI", record, 2))
            i = 0
            while i < len(data):
                if not data[i]:
                    i += 2048 - i%2048
                    continue
                row = data[i:i+data[i]]
                i += len(row)
                if row[33] < 2:
                    continue
                path = prefix + row[33:33+row[32]].decode("ascii").split(";")[0]
                if row[25] & 2:
                    directory(row, path + "/")
                else:
                    files[path] = struct.unpack_from("<I4xI", row, 2)

        directory(read(16, 2048)[156:190], "")
        exe = (markers.STAGE / extract.EXE).read_bytes()
        for i in range(270):
            ptr, start = struct.unpack_from("<II", exe, markers.LBA + i*8)
            name = exe[ptr-extract.BASE:].split(b"\0", 1)[0].decode().lstrip("\\").replace("\\", "/")
            if files[name][0] != start:
                raise ValueError(f"{name} sector mismatch")
        for name in (extract.EXE, extract.EVENT, markers.FONT):
            if read(*files[name]) != (markers.STAGE / name).read_bytes():
                raise ValueError(f"wrong file in image: {name}")
        print("Disc matches staged EXE, events and font. Verified 270 sector pointers.")


def steps(keys, first, delay):
    return "STEPS={" + ",".join('{%d,"%s"}' % (delay if i else first, key)
                                for i, key in enumerate(keys.split())) + "}"


# scene, final frame, additional frames, required logged marker IDs, Lua arguments
PAGES = steps("select select select", 850, 182)
TOUR = {
    "intro": ("prologue", 3640, "1850,2695,2940,3080,3290", "BMI BK10 00N 00O 00Q 00R",
              steps("circle circle circle circle", 180, 95)),
    "choice": ("choice_prompt", 3250, "", "3DE 3DH"),
    "treasure": ("encyclopedia_entry", 3570, "2930,3130", "BK20 BK30 BK5 BK6 BPI 13Q",
                 steps("circle circle", 190, 175)),
    "marine": ("creature_entry", 3580, "3200", "BK40 BKB 172 173", steps("down circle circle", 190, 155)),
    "save": ("save_screen", 3950, "3400", "BKD BJZ0 BMK BMN", steps("down down circle circle", 190, 170)),
    "order": ("shop_thomas", 3240, "2920,3040", "BKK BKN0 BPL BKR BKT BKU",
              steps("circle circle", 180, 120)),
    "sell": ("shop_muller", 3360, "", "BKH BPJ BL0"),
    "town": ("town_hub", 4190, "3740,3930", "BNW BO5 BO8 BOJ BOG", PAGES),
    "rich": ("town_hub", 4190, "3740,3930", "BJO BTB BNV BPI BO4 BNP BOD", PAGES, "RICH=1"),
    "ring": ("salvage_tool_ring", 4380, "4220", "BTP BPF BN8", steps("triangle left", 220, 125)),
}
for event, line, key in [(1080, 20, "1JB"), (15222, 111, "2WP"), (7433, 17, "9YF"),
                         (16161, 47, "4XL"), (6240, 23, "83Y")]:
    TOUR[str(event)] = ("prologue", 3490, "3100", key, f"EVENT_ID={event}",
                        f"COMMAND_LINE={line}", steps("circle", 380, 90))


def run(*args):
    subprocess.run([sys.executable, "-X", "utf8", *args], check=True)


def check_pixels(path, x, y, text):
    """Compare the game's white ink at native resolution with each source bitmap."""
    w, h, channels, rows = read_png(str(path))
    assert (w, h, channels) == (320, 240, 3)
    for i, line in enumerate(text.split("\n")):
        left = x
        for c in line:
            art = latin.BITMAP.get(c, b"")
            bits = max(art, default=0).bit_length()
            for dy, mask in enumerate(art.ljust(10, b"\0")):
                row = rows[y+16*i+dy]
                for dx in range(latin.WIDTH[c]):
                    offset = (left+dx)*3
                    ink = row[offset:offset+3] == b"\xff\xff\xff"
                    expected = dx < bits and bool(mask & (1 << (bits-1-dx)))
                    if ink != expected:
                        raise ValueError(f"{path}: {c!r} ink mismatch at {left+dx},{y+16*i+dy}")
            left += latin.WIDTH[c]


def marker_pixels():
    cases = {"10:0": ("intro/f002940", 85, 170), "10:1": ("intro/f003080", 85, 170),
             "10:4": ("intro/final", 21, 170), "15331:0": ("choice/final", 70, 82)}
    for row in (markers.STAGE / "ids.tsv").read_text(encoding="utf8").splitlines():
        _, key, _, sample = row.split("\t")
        if key in cases:
            frame, x, y = cases.pop(key)
            check_pixels(OUT / f"{frame}.png", x, y, sample.replace(r"\n", "\n"))
    if cases:
        raise ValueError(f"missing test strings: {cases}")


def boot(name):
    scene, end, shots, keys, *args = TOUR[name]
    dest = OUT / name
    options = ["--shots", shots] if shots else []
    for option in [f"SCENE='{scene}'", "GOD=1", *args]:
        options.extend(["--var", option])
    run("tools/skill.py", "emu.py", DISC, "--out", dest, "--frames", str(end), "--debugger",
        "--smoke", "--script", "tools/debug/warp.lua", "--script", "tools/debug/boxes.lua", *options)
    log = (dest / "log.txt").read_text(encoding="utf8")
    draws = "\n".join(s for s in log.splitlines() if re.match(r"BOX \d+ 800", s))
    for key in keys.split():
        if key not in draws:
            raise ValueError(f"{name}: missing {key}\n{draws[-500:]}")
    if name.isdecimal():
        first = next(s for s in draws.splitlines() if keys in s)
        if ".@" in first or any(f"[{k}]" in draws for k in ("1JC", "2WQ", "9YG")):
            raise ValueError(f"{name}: unexpected extra text")


def samples():
    # Replay the call-site window arguments for intermittent prompts. These
    # loads exercise the actual frame builder and sprites, without a dive RNG
    # dependency or a memory-card write. The last glyph tests the right edge.
    cases = [
        ("notice", "50,190,19,1,2", "BMP", 228),
        ("surface", "206,145,6,2,5", "BMQ", 60),
        ("earned", "174,172,10,2,2", "BMW", 120),
        ("crew", "12,172,11,2,2", "BMX", 132),
        ("confirm", "100,80,6,2,2", "BPG", 60),
        ("slot", "34,20,18,2,2", "BMJ", 216),
        ("answer", "120,86,5,2,5", "BL9", 48),
        ("offer", "100,86,8,2,5", "BL7", 84),
        ("quantity", "120,86,5,1,2", "BLE", 60),
        ("message", "12,160,22,3,0", "BMD", 252),
    ]
    lines = []
    for name, geometry, key, pixels in cases:
        line = markers.fill("["+key+"]", pixels, 50)
        if name in ("surface", "confirm", "answer", "offer"):
            line = "\x7f"+line
        data = latin.encode("\n".join([line]*int(geometry.split(",")[3])))
        lines.append(f"{name}\thex:{data.hex()}\t{geometry}")
    path = OUT / "samples.tsv"
    path.write_text("\n".join(lines)+"\n", encoding="utf8")
    run("tools/debug/viewer.py", "--rom", DISC, "--out", OUT / "samples", "--list-file", path, "--hold", "75")
    log = (OUT / "samples/log.txt").read_text(encoding="utf8")
    for i, (name, geometry, key, pixels) in enumerate(cases, 1):
        if f"WINDOW {name} {geometry}" not in log:
            raise ValueError(f"viewer missed {name}")
        x, y, _, count, _ = map(int, geometry.split(","))
        sample = markers.fill("["+key+"]", pixels, 50)
        assert latin.width(sample) == pixels
        if name in ("surface", "confirm", "answer", "offer"):
            x += 12
        check_pixels(OUT / f"samples/v_{i:04}_{name}.png", x+9, y+10, "\n".join([sample]*count))


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    if not sys.argv[1:]:
        run("tools/build.py", "--markers", "happy")
    check_image()
    jobs = sys.argv[1:] or ["samples", *TOUR]
    with ThreadPoolExecutor(3) as workers:
        list(workers.map(lambda name: samples() if name == "samples" else boot(name), jobs))
    if not sys.argv[1:]:
        from windows import export
        marker_pixels()
        export(OUT / "text.tsv")
        run("tools/skill.py", "boxes.py", OUT / "text.tsv", "docs/boxes.tsv")


if __name__ == "__main__":
    main()
