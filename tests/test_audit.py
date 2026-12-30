"""The built-file audit passes on a real build and catches the damage the phase 7 review found."""
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import audit
import build
import extract
import insert
import markers
import windows

NAMES = (extract.EXE, extract.EVENT, markers.FONT)


class TestAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build.unpack("happy")
        cls.orig = [(markers.WORK / "tree" / n).read_bytes() for n in NAMES]
        with tempfile.TemporaryDirectory() as tmp:
            files = insert.english(Path(tmp))
        cls.new = [files[n] for n in NAMES]
        cls.asm = audit.asm_bytes(len(cls.orig[0]))

    def problems(self, exe=None, event=None):
        new = [exe or self.new[0], event or self.new[1], self.new[2]]
        return audit.program(self.orig, new, self.asm)[0]

    def test_a_clean_build_passes(self):
        self.assertEqual(self.problems(), [])

    def test_a_flipped_byte_in_the_old_item_routine_fails(self):
        exe = bytearray(self.new[0])
        exe[0x8002F850 - extract.BASE] ^= 1
        self.assertIn("romdiff", "".join(self.problems(exe=bytes(exe))))

    def test_a_changed_asset_name_fails(self):
        self.assertIn(b'"02TNA01"', self.new[1])
        event = self.new[1].replace(b'"02TNA01"', b'"02TNA02"', 1)
        self.assertTrue(self.problems(event=event))

    def test_a_reference_left_on_a_moved_string_fails(self):
        exe = bytearray(self.new[0])
        struct.pack_into("<I", exe, 0x800AE000 - extract.BASE, 0x80011664)
        self.assertIn("pointer to the moved", "".join(self.problems(exe=bytes(exe))))
        self.assertTrue(audit.stale(struct.pack("<II", 0x3C048001, 0x2484188C).rjust(0x808, b"\0"), 0x8001188C))

    def test_an_untranslated_string_fails(self):
        entry = next(e for e in extract.exe_entries(self.orig[0]) if e.id == "exe:80011584")
        exe = bytearray(self.new[0])
        exe[entry.offset:entry.offset + entry.slot] = self.orig[0][entry.offset:entry.offset + entry.slot]
        self.assertTrue(self.problems(exe=bytes(exe)))

    def test_composed_rows_hold_the_widest_names(self):
        entries = {e.id: e for e in extract.exe_entries(self.orig[0])}
        for key in (f"exe:{0x80010000 + a:08X}" for a in windows.NAMED):
            self.assertEqual(windows.problems(entries[key], windows.script()[key][1]), [], key)
        self.assertEqual(windows.problems(entries["exe:80011D94"], "{12}{12}{12}%s{6}x%s{lf}"),
                         ["186 px in a 180 px window"])


if __name__ == "__main__":
    unittest.main()
