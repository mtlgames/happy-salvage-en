import struct
import sys
import unittest
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import extract
import gfx
import insert
import mdec
import windows


class TestInsert(unittest.TestCase):
    def test_relocate_repoints_a_pointer_and_an_instruction_pair(self):
        exe = bytearray(0xB0000)
        struct.pack_into("<I", exe, 0x800AE248 - extract.BASE, 0x80011664)
        struct.pack_into("<H", exe, 0x800273BC - extract.BASE, 0x8001)
        struct.pack_into("<H", exe, 0x800273C0 - extract.BASE, 0x188C)
        insert.relocate(exe, {"exe:80011664": b"ab", "exe:8001188C": b"cd"}, 0x8002C420)
        self.assertEqual(struct.unpack_from("<I", exe, 0x800AE248 - extract.BASE)[0], 0x8002C420)
        self.assertEqual(struct.unpack_from("<H", exe, 0x800273BC - extract.BASE)[0], 0x8003)
        self.assertEqual(struct.unpack_from("<H", exe, 0x800273C0 - extract.BASE)[0], 0xC424)
        self.assertRaises(ValueError, insert.relocate, exe, {"exe:80011664": b"x" * 200}, 0x8002C420)

    def test_wrap_leaves_no_word_alone_and_adds_no_line(self):
        self.assertEqual(windows.wrap('"Aww, I knew it was too good to be true~"', 192),
                         '"Aww, I knew it was\ntoo good to be true~"')
        self.assertEqual(windows.wrap("Short.\nTwo  spaces", 192), "Short.\nTwo  spaces")
        self.assertEqual(windows.wrap('"Oh, I was doing Sub-chan\'s maintenaaance..."', 192),
                         '"Oh, I was doing\nSub-chan\'s maintenaaance..."')
        self.assertIn("10,000 F$", windows.wrap("I'd plunk down 10,000 F$, just like that~", 100))
        self.assertEqual(windows.wrap("W" * 40 + " end", 192), "W" * 40 + "\nend")  # too long: lint reports it

    def test_a_redraw_never_takes_palette_entry_0_the_original_avoids(self):
        def tim(pixels):  # 4x1, 4 bits per pixel; entries 0 and 2 are the same grey
            clut = struct.pack("<I4H16H", 44, 0, 0, 16, 1, 0x4210, 0x7FFF, 0x4210, *[0x001F] * 13)
            return gfx.Tim(struct.pack("<II", 16, 8) + clut + struct.pack("<I4H2B", 14, 0, 0, 1, 1, *pixels))

        grey = gfx.Image.new("RGBA", (4, 1), (132, 132, 132, 255))
        self.assertEqual(gfx.Tim(tim((0x11, 0x11)).replace(grey)).indexes().tolist(), [[2, 2, 2, 2]])
        self.assertIn(0, gfx.Tim(tim((0x10, 0x11)).replace(grey)).indexes())  # the original draws with it

    def test_a_redraw_keeps_the_see_through_twin_of_a_colour(self):
        clut = struct.pack("<I4H16H", 44, 0, 0, 16, 1, 0, 0x7FFF, 0x00AA, 0x80AA, *[0x001F] * 12)
        tim = gfx.Tim(struct.pack("<II", 16, 8) + clut + struct.pack("<I4H2B", 14, 0, 0, 1, 1, 0x33, 0x21))
        brown = gfx.Image.fromarray(gfx.rgba([[0x80AA] * 4]))
        self.assertEqual(gfx.Tim(tim.replace(brown)).indexes().tolist(), [[3, 3, 3, 2]])  # 2 was there; the white is new

    def test_a_new_macroblock_run_keeps_the_bit_phase(self):
        flat = [[[v] * 3 for v in [90] * 16]] * 16
        picture = mdec.np.array(flat, mdec.np.uint8)
        for old_length in (500, 501, 515):
            bits, _ = mdec.encode_run([picture], 2, 0, old_length)
            self.assertEqual(len(bits) % 16, old_length % 16)
            frame_bits = bits + "0111111111"
            starts, _ = mdec.parse(frame_bits, 1)
            self.assertEqual(starts[1], len(bits))


if __name__ == "__main__":
    unittest.main()
