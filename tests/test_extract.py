"""Original-disc coverage independent of the extractor's string filters."""
from collections import Counter
import hashlib
from pathlib import Path
import re
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build
import extract
from debug import viewer
from tbl import Table


def pointer_targets(exe):
    """Data pointers (even packed ones) and nearby MIPS LUI pairs in game code."""
    base = 0x8000F800
    # Unaligned byte windows across two instructions also resemble data pointers.
    for match in re.finditer(rb"(?=(..[\x01\x0a\x0b]\x80))", exe, re.S):
        if match.start() % 4 == 0 or not 0x8001943C <= base + match.start() < 0x800AE500:
            yield int.from_bytes(match[1], "little")
    words = struct.unpack(f"<{len(exe)//4}I", exe)
    for i in range((0x8001943C - base)//4, (0x800AE500 - base)//4):
        word = words[i]
        if word >> 26 != 15:
            continue
        reg = word >> 16 & 31
        high = (word & 65535) << 16
        for low in words[i+1:i+17]:
            op = low >> 26
            if low >> 21 & 31 == reg and op in (8, 9, 13, 32, 33, 34, 35, 36, 37, 38, 40, 41, 43):
                imm = low & 65535
                yield high + imm - (65536 if op != 13 and imm >= 32768 else 0)
            # Stop at writes to the base register, especially a second LUI.
            if ((8 <= op <= 15 or 32 <= op <= 38) and low >> 16 & 31 == reg
                    or op == 0 and low >> 11 & 31 == reg):
                break


class TestExtract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.exe, cls.event = extract.originals()
        cls.docs = extract.documents(cls.exe, cls.event)
        cls.table = Table.load(ROOT / "tbl/jp.tbl")

    def test_original_files(self):
        # build.unpack caches its tree. Reject an edited cache even with a clean dump.
        self.assertEqual(hashlib.sha256(self.exe).hexdigest(),
                         "449578e1b4b34b674548473f34588e0b3a7ef7595887bbaeca4ae0d6185894d0")
        self.assertEqual(hashlib.sha256(self.event).hexdigest(),
                         "259129d20a810bb9a960339937d2d3238794fdddb0a531cd85b441a0839cbf47")

    def test_roundtrip_and_checked_in_script(self):
        ids = set()
        for name, source, count, size in (("events.tsv", self.event, 14946, 645349),
                                          ("exe.tsv", self.exe, 387, 7172)):
            entries = self.docs[name]
            self.assertEqual(len(entries), count)
            self.assertEqual(sum(len(e.raw) for e in entries), size)
            lines = (ROOT / "script" / name).read_text(encoding="utf-8").splitlines()
            self.assertEqual(lines[0], extract.HEAD)
            self.assertEqual(len(lines), count + 1)
            for entry, row in zip(entries, lines[1:]):
                self.assertNotIn(entry.id, ids)
                ids.add(entry.id)
                fields = row.split("\t")
                fields[4] = ""  # English is editable
                self.assertEqual("\t".join(fields), entry.row(self.table), entry.id)
                raw = source[entry.offset:entry.offset + len(entry.raw)]
                self.assertEqual(raw, self.table.encode(fields[3]), entry.id)
                # No untranslated hex escapes can pass as decoded Japanese.
                jp = raw.decode("cp932").replace("@", "{br}").replace("\n", "{lf}")
                self.assertEqual(fields[3], jp, entry.id)

    def test_all_event_quotes(self):
        # Count byte spans from quote delimiters, independently of command names,
        # speaker parsing, and QUOTE. Include empty sectors and the last script.
        index = extract.event_index(self.exe, len(self.event))
        # The linker stored the filenames in reverse sector order.
        names = re.findall(rb"[^\0]+", self.exe[0x4418:0x785C])
        self.assertEqual(list(index), [n.decode("ascii") for n in reversed(names)])
        self.assertEqual(len(index), 1115)
        self.assertEqual(index["9999.TXT"], (1843, 1846))
        expected = []
        skipped = Counter()
        for name, (start, stop) in index.items():
            pos = start * 2048
            body = self.event[pos:stop * 2048].rstrip(b"\0")
            self.assertNotIn(b"\0", body)
            for line in body.splitlines(keepends=True):
                parts = line.split(b'"')
                if len(parts) > 1:
                    if line.lstrip().startswith(b"//"):
                        skipped["comment"] += 1
                    elif name == "9999.TXT":
                        skipped["template"] += len(parts) // 2
                    elif re.fullmatch(rb"[0-9]{2}TN[A-Z0-9]+", parts[1]):
                        self.assertEqual(parts[0], b"SET_CHARA ")
                        self.assertEqual(len(parts), 3)
                        skipped["asset"] += 1
                    else:
                        cursor = pos + len(parts[0]) + 1
                        for col in range(1, len(parts)-1, 2):
                            expected.append((cursor, parts[col]))
                            cursor += len(parts[col]) + len(parts[col+1]) + 2
                        if len(parts) % 2 == 0:
                            self.assertTrue(parts[-2].startswith(b"@ "))
                            skipped[name] += 1
                pos += len(line)
            self.assertEqual(pos, start * 2048 + len(body))
        self.assertEqual(skipped, {"comment": 147, "asset": 20, "template": 33,
                                   "16161.TXT": 1, "6240.TXT": 1})
        actual = [(e.offset, e.raw) for e in self.docs["events.tsv"]]
        self.assertEqual(len(actual), len(expected))
        for a, b in zip(actual, expected):
            self.assertEqual(a, b)
        # 0x40 can also be the trailing byte of a CP932 character.
        self.assertEqual(sum(raw.decode("cp932").count("@") for _, raw in actual), 11047)

    def test_exe_coverage(self):
        # Account for every byte of the broad pools, including alignment and
        # embedded non-text. Bounds are RAM addresses, upper end exclusive.
        base = 0x8000F800
        expected = set()
        for a, b in [(0x1156C, 0x12704), (0x12B6C, 0x12BC8), (0x170F4, 0x1746C),
                     (0x17840, 0x17888), (0x1801C, 0x184A4)]:
            expected.update(range(a, b))
        for a, b in [
            (0x115AC, 0x115D4), (0x116EC, 0x11710), (0x117F4, 0x11804),
            (0x1182C, 0x1183C), (0x11948, 0x11958), (0x11978, 0x1198C),
            (0x119E8, 0x11A18),  # filenames and jump table
            (0x1206C, 0x12088), (0x120B4, 0x120EC),  # powers of 10, switch, save ID
            (0x125B4, 0x12610),  # message pointers
            (0x170F4, 0x1720C), (0x17458, 0x1746C), (0x17874, 0x17888),  # debug / paths
            (0x182E4, 0x182FC),  # switch
        ]:
            expected.difference_update(range(a, b))
        self.assertEqual(self.exe[0x9ED64:0x9ED90], bytes(44))
        for addr, count, stride, width in [(0xAE590, 127, 44, 18), (0xAFF64, 9, 14, 12),
                                           (0xB3E24, 15, 27, 27), (0xB4100, 8, 17, 17)]:
            for i in range(count):
                expected.update(range(addr + i * stride, addr + i * stride + width))
        actual = set()
        for entry in self.docs["exe.tsv"]:
            pos = entry.offset
            self.assertEqual(self.exe[pos:pos+entry.slot], entry.raw.ljust(entry.slot, b"\0"))
            addr = pos + base - 0x80000000
            for byte in range(addr, addr + entry.slot):
                self.assertNotIn(byte, actual)
                actual.add(byte)
        self.assertEqual(actual, expected)

    def test_exe_references(self):
        targets = set(pointer_targets(self.exe))
        for entry in self.docs["exe.tsv"]:
            addr = entry.offset + 0x8000F800
            if entry.box not in extract.RECORDS:
                self.assertIn(addr, targets, entry.id)
            self.assertTrue(targets.isdisjoint(range(addr + 1, addr + entry.slot)), entry.id)
        self.assertEqual(struct.unpack_from("<23I", self.exe, 0x2DB4),
                         tuple(e.offset + 0x8000F800 for e in self.docs["exe.tsv"]
                               if 0x2900 <= e.offset < 0x2DB4))

    def test_viewer_ids(self):
        index = viewer.load_event_index(self.exe)
        quotes = {}
        for entry in self.docs["events.tsv"]:
            key, idx = entry.id.split(":")
            if key not in quotes:
                quotes[key] = viewer.extract_event_quotes(self.event, *index[key])
            self.assertEqual(quotes[key][int(idx)], entry.raw)
        for entry in self.docs["exe.tsv"]:
            _, spec = viewer.resolve_spec(entry.id, index, self.event)
            self.assertEqual(spec, f"ram:{entry.offset + 0x8000F800:08X}")

    def test_otakara_inactive_staff_table(self):
        build.unpack("otakara")
        exe = (ROOT / "work/otakara/tree/SLPS_028.22").read_bytes()
        self.assertEqual(hashlib.sha256(exe).hexdigest(),
                         "206c48314becb3773b9013b29fb2ea1757b2cbb0f2c3299757af668965b60ce0")
        # Disabled code and empty print stub, see docs/re/otakara.md.
        for pos in range(0xC44, 0x10E8, 36):
            raw = exe[pos:pos+36]
            jp, used = self.table.decode(raw)
            self.assertEqual(self.table.encode(jp), raw[:used])
            self.assertEqual(raw[used:], bytes(36-used))
