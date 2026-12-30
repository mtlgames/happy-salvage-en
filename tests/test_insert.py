import struct
import sys
import unittest
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import extract
import insert
import mdec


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
