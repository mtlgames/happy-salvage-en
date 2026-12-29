"""Unit tests for tools/debug/save.py."""
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/debug"))
import save  # noqa: E402


def make_synthetic_card() -> bytes:
    """Build a minimal 128 KB PS1 memory card with a valid BISLPS-02821 directory entry."""
    card = bytearray(save.CARD_SIZE)
    card[0:2] = b"MC"
    card[127] = save.frame_xor(card[0:128])
    # Block 1 directory entry at 0x80 (2 blocks = 0x4000)
    d1 = bytearray(128)
    d1[0] = 0x51
    struct.pack_into("<I", d1, 4, 0x4000)
    struct.pack_into("<H", d1, 8, 1)
    d1[10 : 10 + len(save.PRODUCT_ID)] = save.PRODUCT_ID
    d1[127] = save.frame_xor(d1)
    card[0x80:0x100] = d1
    # Block 2 continuation entry at 0x100
    d2 = bytearray(128)
    d2[0] = 0x53
    struct.pack_into("<H", d2, 8, 0xFFFF)
    d2[127] = save.frame_xor(d2)
    card[0x100:0x180] = d2
    # Header SC marker
    card[0x2000:0x2002] = b"SC"
    save.fix_checksums(card, 0)
    return bytes(card)


class TestSaveEditor(unittest.TestCase):
    def test_edit_and_checksums(self):
        base = make_synthetic_card()
        edited = save.edit_card(
            base,
            slot=0,
            money=1234567,
            rank=14,
            affection=5000,
            play_hours=12,
            play_secs=345,
            all_items=99,
            all_encyclopedia=True,
            all_tools=True,
            stage=10,
            area=84,
            set_flags=[(0, 3), (12, 7)],
        )
        ok, stored, calc = save.verify_slot(edited, 0)
        self.assertTrue(ok)
        self.assertEqual(stored, calc)
        info = save.read_slot_summary(edited, 0)
        self.assertEqual(info["money"], 1234567)
        self.assertEqual(info["rank"], 14)
        self.assertEqual(info["inv_nonzero"], 126)
        self.assertEqual(info["enc_nonzero"], 126)
        self.assertEqual(info["stage"], 10)
        self.assertEqual(info["area"], 84)
        self.assertEqual(info["playtime"], "12:05:45")
        self.assertTrue(all(v == 5000 for v in info["affection"].values()))
        # Verify metadata mirror matches payload
        _, meta_off, pay_off = save.slot_offsets(edited, 0)
        self.assertEqual(edited[meta_off + 0x40 : meta_off + 0x7C], edited[pay_off + 0x294 : pay_off + 0x2D0])

    def test_money_clamp(self):
        edited = save.edit_card(make_synthetic_card(), money=99999999)
        self.assertEqual(save.read_slot_summary(edited, 0)["money"], save.MAX_MONEY)

    def test_real_base_save_if_present(self):
        p = ROOT / "work/saves/base.mcd"
        if not p.is_file():
            self.skipTest("work/saves/base.mcd not present")
        raw = p.read_bytes()
        ok, _, _ = save.verify_slot(raw, 0)
        self.assertTrue(ok)


if __name__ == "__main__":
    unittest.main()
