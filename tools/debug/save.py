"""Save editor for Happy Salvage (SLPS-02821) PS1 memory cards (.mcd).

Edits a game-written memory card (never from zeros), updates both the metadata mirror and payload,
and recomputes the per-slot 32-bit byte-sum checksums and PS1 directory frame XORs.

Examples:
    python -X utf8 tools/debug/save.py inspect work/saves/base.mcd
    python -X utf8 tools/debug/save.py edit work/saves/base.mcd work/saves/rich.mcd --money 9999999 --rank 14
    python -X utf8 tools/debug/save.py edit work/saves/base.mcd work/saves/full.mcd --all-items 99 --all-encyclopedia --all-affection 5000
"""
from __future__ import annotations

import argparse
import struct
import sys
from pathlib import Path

CARD_SIZE = 131072
BLOCK_SIZE = 0x2000
FRAME_SIZE = 0x80
PRODUCT_ID = b"BISLPS-02821"
NUM_SLOTS = 3
SLOT_STRIDE = 0xE00
META_SIZE = 0x100
PAYLOAD_SIZE = 0xD00
MAX_MONEY = 9999999
HEROINES = ["marina", "ranai", "miranda", "rosidy", "elissa", "ruly", "aruma", "panashe"]


def frame_xor(frame: bytes | bytearray) -> int:
    x = 0
    for b in frame[:127]:
        x ^= b
    return x


def find_save_block(card: bytes | bytearray) -> int:
    """Return the 1-based PS1 memory card block index (1..15) holding BISLPS-02821."""
    if len(card) != CARD_SIZE:
        raise ValueError(f"Expected {CARD_SIZE}-byte PS1 memory card, got {len(card)}")
    for blk in range(1, 16):
        dir_off = blk * FRAME_SIZE
        state = card[dir_off]
        if state == 0x51 and card[dir_off + 10 : dir_off + 10 + len(PRODUCT_ID)] == PRODUCT_ID:
            return blk
    raise ValueError(f"No {PRODUCT_ID.decode()} save file found on memory card")


def slot_offsets(card: bytes | bytearray, slot: int) -> tuple[int, int, int]:
    """Return (checksum_off, meta_off, payload_off) in the card for slot 0..2."""
    if not 0 <= slot < NUM_SLOTS:
        raise ValueError(f"slot must be 0..{NUM_SLOTS - 1}, got {slot}")
    base = find_save_block(card) * BLOCK_SIZE
    ck_off = base + 0x200 + slot * 8
    meta_off = base + 0x280 + slot * SLOT_STRIDE
    pay_off = meta_off + META_SIZE
    return ck_off, meta_off, pay_off


def verify_slot(card: bytes | bytearray, slot: int) -> tuple[bool, tuple[int, int], tuple[int, int]]:
    ck_off, meta_off, pay_off = slot_offsets(card, slot)
    stored_meta, stored_pay = struct.unpack_from("<II", card, ck_off)
    calc_meta = sum(card[meta_off : meta_off + META_SIZE]) & 0xFFFFFFFF
    calc_pay = sum(card[pay_off : pay_off + PAYLOAD_SIZE]) & 0xFFFFFFFF
    return (stored_meta == calc_meta and stored_pay == calc_pay), (stored_meta, stored_pay), (calc_meta, calc_pay)


def fix_checksums(card: bytearray, slot: int) -> None:
    ck_off, meta_off, pay_off = slot_offsets(card, slot)
    calc_meta = sum(card[meta_off : meta_off + META_SIZE]) & 0xFFFFFFFF
    calc_pay = sum(card[pay_off : pay_off + PAYLOAD_SIZE]) & 0xFFFFFFFF
    struct.pack_into("<II", card, ck_off, calc_meta, calc_pay)
    # Also ensure PS1 directory frame XORs are valid
    for blk in range(1, 16):
        dir_off = blk * FRAME_SIZE
        card[dir_off + 127] = frame_xor(card[dir_off : dir_off + FRAME_SIZE])


def read_slot_summary(card: bytes | bytearray, slot: int) -> dict:
    ck_off, meta_off, pay_off = slot_offsets(card, slot)
    ok, stored, calc = verify_slot(card, slot)
    money, rank = struct.unpack_from("<II", card, pay_off + 0x294)
    affection = list(struct.unpack_from("<8I", card, pay_off + 0x29C))
    hours, ticks, secs = struct.unpack_from("<HHH", card, pay_off + 0x2C4)
    stage, area = struct.unpack_from("<hH", card, pay_off + 0x006)
    inv0 = [card[pay_off + 0x2D0 + i * 4 + 3] for i in range(128)]
    enc_items = [card[pay_off + 0x8D0 + i * 4 + 3] for i in range(128)]
    return {
        "slot": slot,
        "checksum_ok": ok,
        "stored_ck": stored,
        "calc_ck": calc,
        "money": money,
        "rank": rank,
        "affection": dict(zip(HEROINES, affection)),
        "playtime": f"{hours}:{secs // 60:02d}:{secs % 60:02d}",
        "stage": stage,
        "area": area,
        "inv_nonzero": sum(1 for q in inv0 if q > 0),
        "enc_nonzero": sum(1 for q in enc_items if q > 0),
    }


def _write_summary_word(card: bytearray, meta_off: int, pay_off: int, rel_pay: int, val: int) -> None:
    """Write a u32 to payload+rel_pay (in 0x294..0x2CF) and mirror it in meta+(rel_pay-0x254)."""
    struct.pack_into("<I", card, pay_off + rel_pay, val & 0xFFFFFFFF)
    struct.pack_into("<I", card, meta_off + (rel_pay - 0x254), val & 0xFFFFFFFF)


def edit_card(
    card_bytes: bytes,
    *,
    slot: int = 0,
    money: int | None = None,
    rank: int | None = None,
    affection: int | None = None,
    heroine_affection: dict[str, int] | None = None,
    play_hours: int | None = None,
    play_secs: int | None = None,
    all_items: int | None = None,
    set_items: dict[int, int] | None = None,
    all_encyclopedia: bool = False,
    all_tools: bool = False,
    stage: int | None = None,
    area: int | None = None,
    set_flags: list[tuple[int, int]] | None = None,
) -> bytes:
    card = bytearray(card_bytes)
    _, meta_off, pay_off = slot_offsets(card, slot)

    if money is not None:
        _write_summary_word(card, meta_off, pay_off, 0x294, max(0, min(MAX_MONEY, money)))
    if rank is not None:
        _write_summary_word(card, meta_off, pay_off, 0x298, max(0, min(14, rank)))
    if affection is not None:
        for i in range(8):
            _write_summary_word(card, meta_off, pay_off, 0x29C + i * 4, affection)
    if heroine_affection:
        for name, val in heroine_affection.items():
            idx = HEROINES.index(name.lower())
            _write_summary_word(card, meta_off, pay_off, 0x29C + idx * 4, val)
    if play_hours is not None:
        struct.pack_into("<H", card, pay_off + 0x2C4, play_hours)
        struct.pack_into("<H", card, meta_off + 0x70, play_hours)
    if play_secs is not None:
        struct.pack_into("<H", card, pay_off + 0x2C8, play_secs)
        struct.pack_into("<H", card, meta_off + 0x74, play_secs)
    if all_items is not None:
        qty = max(0, min(99, all_items))
        for i in range(1, 127):
            card[pay_off + 0x2D0 + i * 4 + 3] = qty
    if set_items:
        for item_id, qty in set_items.items():
            if not 0 <= item_id < 128:
                raise ValueError(f"item_id out of range: {item_id}")
            card[pay_off + 0x2D0 + item_id * 4 + 3] = max(0, min(99, qty))
    if all_encyclopedia:
        for i in range(1, 127):
            card[pay_off + 0x2D0 + i * 4 + 2] = 1
            card[pay_off + 0x8D0 + i * 4 + 3] = 1
        struct.pack_into("<I", card, pay_off + 0x1B4, 0xFFFFFFFF)
        for i in range(0x20):
            card[meta_off + i] = 0xFF
    if all_tools:
        for i in range(9):
            card[pay_off + 0x134 + i] = 5
    if stage is not None:
        struct.pack_into("<h", card, pay_off + 0x006, stage)
    if area is not None:
        struct.pack_into("<H", card, pay_off + 0x008, area)
    if set_flags:
        for word_idx, bit in set_flags:
            if not (0 <= word_idx < 29 and 0 <= bit < 32):
                raise ValueError(f"flag ({word_idx}, {bit}) out of range")
            off = pay_off + 0x140 + word_idx * 4
            cur = struct.unpack_from("<I", card, off)[0]
            struct.pack_into("<I", card, off, cur | (1 << bit))

    fix_checksums(card, slot)
    return bytes(card)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_ins = sub.add_parser("inspect", help="Print slot summaries and verify checksums")
    p_ins.add_argument("mcd", type=Path)

    p_ed = sub.add_parser("edit", help="Edit a game-written .mcd and write a new .mcd with valid checksums")
    p_ed.add_argument("src", type=Path)
    p_ed.add_argument("dst", type=Path)
    p_ed.add_argument("--slot", type=int, default=0)
    p_ed.add_argument("--money", type=int)
    p_ed.add_argument("--rank", type=int)
    p_ed.add_argument("--all-affection", type=int)
    p_ed.add_argument("--play-hours", type=int)
    p_ed.add_argument("--play-secs", type=int)
    p_ed.add_argument("--all-items", type=int, help="Set qty (0..99) for all 126 items in player inventory")
    p_ed.add_argument("--item", action="append", default=[], help="ID=QTY (repeatable)")
    p_ed.add_argument("--all-encyclopedia", action="store_true", help="Unlock all treasure & creature encyclopedia entries")
    p_ed.add_argument("--all-tools", action="store_true", help="Set all 9 salvage tool upgrades to max")
    p_ed.add_argument("--stage", type=int)
    p_ed.add_argument("--area", type=int)
    p_ed.add_argument("--flag", action="append", default=[], help="WORD:BIT to set in story flags")

    args = ap.parse_args(argv)
    if args.cmd == "inspect":
        card = args.mcd.read_bytes()
        blk = find_save_block(card)
        print(f"{args.mcd}: BISLPS-02821 at block {blk}")
        bad = False
        for s in range(NUM_SLOTS):
            info = read_slot_summary(card, s)
            if info["stored_ck"] == (0, 0) and info["calc_ck"] == (0, 0):
                print(f"  slot {s}: <empty>")
                continue
            print(f"  slot {s}: ok={info['checksum_ok']} money={info['money']} rank={info['rank']} "
                  f"time={info['playtime']} stage={info['stage']} area={info['area']} "
                  f"inv={info['inv_nonzero']} enc={info['enc_nonzero']}")
            if not info["checksum_ok"]:
                bad = True
        return 1 if bad else 0

    set_items = {}
    for spec in args.item:
        k, v = spec.split("=")
        set_items[int(k, 0)] = int(v, 0)
    set_flags = []
    for spec in args.flag:
        w, b = spec.split(":")
        set_flags.append((int(w, 0), int(b, 0)))

    out = edit_card(
        args.src.read_bytes(),
        slot=args.slot,
        money=args.money,
        rank=args.rank,
        affection=args.all_affection,
        play_hours=args.play_hours,
        play_secs=args.play_secs,
        all_items=args.all_items,
        set_items=set_items or None,
        all_encyclopedia=args.all_encyclopedia,
        all_tools=args.all_tools,
        stage=args.stage,
        area=args.area,
        set_flags=set_flags or None,
    )
    args.dst.parent.mkdir(parents=True, exist_ok=True)
    args.dst.write_bytes(out)
    ok, _, _ = verify_slot(out, args.slot)
    if not ok:
        sys.exit("internal error: checksum failed after edit")
    print(f"wrote {args.dst} (slot {args.slot}, checksum OK)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
