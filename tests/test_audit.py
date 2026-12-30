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
import gfx
import insert
import markers
import windows

NAMES = (extract.EXE, extract.EVENT, markers.FONT)


class Patched:
    """A read-only file with some bytes replaced."""

    def __init__(self, file, at, new):
        self.file, self.at, self.new = file, at, new

    def seek(self, *args):
        return self.file.seek(*args)

    def read(self, size):
        start = self.file.tell()
        out = bytearray(self.file.read(size))
        for i, byte in enumerate(self.new, self.at - start):
            if 0 <= i < len(out):
                out[i] = byte
        return bytes(out)


class TestAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build.unpack("happy")
        build.unpack("otakara")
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

    def test_a_jump_into_overwritten_code_fails(self):
        # j into the item hook, a branch into the glyph code, a branch into the relocated strings
        for at, word in ((0x8002F700, 0x08000000 | (0x8002F810 & 0x0FFFFFFF) >> 2),
                         (0x8002C300, 0x10000000 | (0x8002C330 - 0x8002C304) >> 2),
                         (0x8002C300, 0x04110000 | (0x8002C4D0 - 0x8002C304) >> 2)):
            exe = bytearray(self.orig[0])
            struct.pack_into("<I", exe, at - extract.BASE, word)
            self.assertIn(f"{at:08X}: still reaches", "".join(audit.hooks(bytes(exe), self.asm)))

    def test_new_japanese_fails_anywhere(self):
        programs = {"happy": self.new[0], "otakara": (markers.ROOT / "work/otakara/tree/SLPS_028.22").read_bytes()}
        self.assertEqual(audit.left_japanese({}, programs, self.new[1]), [])
        line = "日本語の文章です".encode("cp932")
        for disc, at in (("otakara", 0x80030000), ("happy", 0x80030000), ("happy", 0x800AE590)):
            exe = bytearray(programs[disc])
            exe[at - extract.BASE:at - extract.BASE + len(line)] = line
            bad = audit.left_japanese({}, {**programs, disc: bytes(exe)}, self.new[1])
            self.assertIn("unreviewed Japanese", "".join(bad), f"{disc} {at:08X}")
        spaced = bytearray(programs["happy"])  # one character every 8 bytes
        kana = "これはにほんごです".encode("cp932")
        for i in range(0, len(kana), 2):
            at = 0x80030000 - extract.BASE + 4 * i
            spaced[at:at + 2] = kana[i:i + 2][::-1]  # little-endian codes, as script records store them
        self.assertTrue(audit.left_japanese({}, {**programs, "happy": bytes(spaced)}, self.new[1]))
        for old, new in ((b"\r\n", b"\r\nMSG_DRAW " + line + b"\r\n"), (b'"', b'"' + line)):
            event = self.new[1].replace(old, new, 1)[:len(self.new[1])]
            self.assertTrue(audit.left_japanese({}, programs, event), old)

    def test_a_renamed_archive_member_fails(self):
        for nfp, name in (("BGT.NFP", b"BBG01.TIM"), ("SYS.NFP", b"BLOCK0.PAK")):
            disc, path = next((r["disc"], r["path"].split(">")[0]) for r in gfx.rows(gfx.GFX / "images.tsv")
                              if r["disc"] == "otakara" and r["path"].split(">")[0].endswith(nfp))
            data = (markers.ROOT / "work" / disc / "tree" / path).read_bytes()
            self.assertIn(name, data)
            before = audit.leaves(path, data, self.orig[0])
            self.assertNotEqual(before, audit.leaves(path, data.replace(name, b"X" + name[1:], 1), self.orig[0]))

    def test_an_altered_disc_fails(self):
        with build.OTAKARA_DATA.open("rb") as original:
            self.assertEqual(audit.disc_image(original, original, {})[0], [])
            with build.OTAKARA_DATA.open("rb") as copy:
                damaged = Patched(copy, 0xDFDE7B8, b"changed")  # SLPS_028.22 at 0x80030000
                self.assertIn("SLPS_028.22: sector", "".join(audit.disc_image(damaged, original, {})[0]))

    def test_a_wrong_str_header_fails_even_when_staged(self):
        name = "VOICE/HAPPY1.STR"
        video = (markers.ROOT / "work/otakara/tree" / name).read_bytes()
        self.assertEqual(video[8:12], b"\x60\x01\x01\x80")
        with build.OTAKARA_DATA.open("rb") as original, build.OTAKARA_DATA.open("rb") as copy:
            first = audit.iso_files(original)[0][name][0] * 2352 + 16
            self.assertEqual(audit.disc_image(copy, original, {name: video})[0], [])
            for at in (12, 16, 24, 36):  # chunk number, frame number, frame width, the last header word
                new = bytes([video[at] ^ 1])
                staged = video[:at] + new + video[at + 1:]
                bad = audit.disc_image(Patched(copy, first + at, new), original, {name: staged})[0]
                self.assertEqual(bad, [f"{name}: sector 0: STR header fields changed"], at)

    def test_composed_rows_hold_the_widest_names(self):
        entries = {e.id: e for e in extract.exe_entries(self.orig[0])}
        for key in (f"exe:{0x80010000 + a:08X}" for a in windows.NAMED):
            self.assertEqual(windows.problems(entries[key], windows.script()[key][1]), [], key)
        self.assertEqual(windows.problems(entries["exe:80011D94"], "{12}{12}{12}%s{6}x%s{lf}"),
                         ["186 px in a 180 px window"])


if __name__ == "__main__":
    unittest.main()
