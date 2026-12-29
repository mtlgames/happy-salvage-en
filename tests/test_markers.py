"""Fast checks for the English renderer inputs and packing boundaries."""
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import build
import extract
import latin
import markers
import windows


class TestMarkers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build.unpack("happy")
        tree = markers.WORK / "tree"
        cls.exe = (tree / extract.EXE).read_bytes()
        cls.event = (tree / extract.EVENT).read_bytes()
        cls.original_font = (tree / markers.FONT).read_bytes()

    def test_widths_and_escapes(self):
        font = latin.font(self.original_font)
        self.assertTrue(font.startswith(self.original_font))
        encoded = latin.encode(markers.TORTURE, event=True)
        self.assertEqual(len(set(encoded)), 95)
        self.assertFalse(set(encoded).intersection(b'";@\r\n\0'))
        self.assertEqual(latin.encode("!\n", event=True), b"!@")
        for c, code in zip(markers.TORTURE, encoded):
            pos = 0x11e00 + 24*code
            self.assertEqual(font[pos+22], latin.width(c))
            self.assertEqual(any(font[pos:pos+22]), c != " ")
            for bits, in struct.iter_unpack(">H", font[pos:pos+22]):
                self.assertFalse(bits & ((1 << (17-latin.width(c)))-1), c)
        with self.assertRaises(ValueError):
            latin.encode("\0")

    def test_boundaries(self):
        item = next(e for e in extract.exe_entries(self.exe) if e.id == "item:1")
        end = item.offset + item.slot
        patched, events = markers.insert(self.exe, self.event, {item: b"x"*17})
        self.assertEqual(patched[end-1], 0)
        self.assertEqual(patched[end:], self.exe[end:])
        self.assertEqual(events, self.event)
        with self.assertRaises(ValueError):
            markers.insert(self.exe, self.event, {item: b"x"*18})
        quote = next(extract.event_entries(self.exe, self.event))
        for value in (b";", b'"', b"x"*255):
            with self.assertRaises(ValueError):
                markers.insert(self.exe, self.event, {quote: value})

    def test_disc_index(self):
        patched = bytearray(self.exe)
        markers.rebase(patched, self.event + bytes(2048), latin.font(self.original_font))
        for i in range(271):
            pos = markers.LBA + i*8 + 4
            start, = struct.unpack_from("<I", self.exe, pos)
            actual, = struct.unpack_from("<I", patched, pos)
            self.assertEqual(actual, start + (i > 36) + 2*(i > 39))

    def test_all_windows(self):
        budgets = windows.limits()
        ids, seen = set(), set()
        for i, entry in enumerate(markers.entries(self.exe, self.event)):
            if markers.special(entry):
                continue
            key = markers.token(i)
            self.assertNotIn(key, ids)
            ids.add(key)
            sample = markers.marker(entry, key)
            data = latin.encode(sample, event=not entry.slot)
            self.assertLess(len(data), entry.slot or 255, entry.id)
            text = windows.expand(entry, sample).split("\n")
            for group in windows.groups(entry):
                px, count = budgets[group]
                seen.add(group)
                self.assertLessEqual(len(text), count, entry.id)
                self.assertLessEqual(max(map(latin.width, text)), px, entry.id)
        self.assertEqual(len(ids), 15192)
        self.assertEqual(seen, set(budgets))
