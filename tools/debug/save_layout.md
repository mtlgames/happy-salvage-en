# Happy Salvage (`SLPS-02821`) Save File Layout

Verified by disassembling `SLPS_028.21` (`0x8002A9C0..0x8002B43C`, `0x80041C2C..0x80041D80`, `0x8002F734`, `0x8003002C`) and diffing two game-written memory cards (`12,345 F$` vs `54,321 F$`).

## PS1 Memory Card Structure (`BISLPS-02821`)

- Standard 128 KB PS1 memory card (`.mcd`, 16 blocks × `0x2000` bytes).
- Directory entry in Block 0 (`0x80..0xFF` for block 1):
  - `0x00`: `0x51` (in-use, first block)
  - `0x04..0x07`: `0x00004000` (2 blocks = 16,384 bytes)
  - `0x08..0x09`: next block index (`0x0001` -> block 2; block 2 directory frame at `0x100` has state `0x53`, next `0xFFFF`)
  - `0x0A..0x1D`: `"BISLPS-02821\0..."`
  - `0x7F`: PS1 directory frame XOR of bytes `0x00..0x7E`
- Game save file spans 2 contiguous blocks (`0x4000` bytes, e.g. `0x2000..0x5FFF` when in blocks 1–2):
  - `file + 0x000..0x1FF`: PS1 `SC` save header (`ハッピィサルベージ`, 3-frame icon `0x13`)
  - `file + 0x200..0x27F`: **Checksum table** (128 bytes):
    - For each save slot `s` in `0..2` (`offset = 0x200 + s * 8`):
      - `+0` (`u32 LE`): unsigned byte sum of `slot[s]` metadata (`0x100` bytes)
      - `+4` (`u32 LE`): unsigned byte sum of `slot[s]` payload (`0xD00` bytes)
  - For each save slot `s` in `0..2` (stride `0xE00` bytes, starting at `file + 0x280`):
    - `meta`: `file + 0x280 + s * 0xE00` (`0x100` bytes)
    - `payload`: `file + 0x380 + s * 0xE00` (`0xD00` bytes)

## Slot Metadata (`0x100` bytes)

| Offset | Size | RAM Addr | Contents |
|---|---:|---|---|
| `0x00..0x1F` | `0x20` | `0x800DEDF8` | System / creature encyclopedia / gallery flags (256 bits) |
| `0x30..0x3C` | `0x0D` | `0x800DC5B0` | System config (voice/BGM/SE volume settings) |
| `0x40..0x7B` | `0x3C` | `0x800DCDC8` | Exact mirror of `payload + 0x294..0x2CF` (shown on Save/Load slot cards) |

## Slot Payload (`0xD00` bytes)

| Offset | Size | RAM Addr | Contents |
|---|---:|---|---|
| `0x000..0x283` | `0x284` | `0x800DFB58` | Salvage/world state (`+0x000` X `s16`, `+0x002` Y `s16`, `+0x006` stage `s16`, `+0x008` area/BG `u16`, `+0x134..0x13C` 9 tool upgrade bytes from `0x800F2CF0`, `+0x140..0x1B3` 29×`u32` story/event flag words from `0x800ED3B8`, `+0x1B4` `u32` from `0x800ED480`) |
| `0x294..0x297` | `4` | `0x800DCDC8` | Money (`F$`, `u32 LE`, clamped to `9,999,999` by `0x8002F734`) |
| `0x298..0x29B` | `4` | `0x800DCDCC` | Diver rank / evaluation index (`u32 LE`, `0..14` -> `0x800B3E24`) |
| `0x29C..0x2BB` | `32` | `0x800DCDD0` | Heroine affection `8 × u32 LE` (`Marina, Ranai, Miranda, Rosidy, Elissa, Ruly, Aruma, Panashe`) |
| `0x2BC..0x2BF` | `4` | `0x800DCDF0` | Ship/stage state (`u32 LE`) |
| `0x2C0..0x2C3` | `4` | `0x800DCDF4` | Air tank count/level (`u16`, `u16`) |
| `0x2C4..0x2CF` | `12` | `0x800DCDF8` | Play time (`+0x2C4` hours `u16`, `+0x2C6` sub-ticks `u16`, `+0x2C8` seconds `u16`) |
| `0x2D0..0x4CF` | `0x200` | `0x800DCBC8` | Inventory 0 (player held items/tools: 128 × 4 B; byte `+3` = qty `0..99`) |
| `0x4D0..0x6CF` | `0x200` | `0x800DC5C0` | Inventory 1 (shop/warehouse 1: 128 × 4 B) |
| `0x6D0..0x8CF` | `0x200` | `0x800DC7C8` | Inventory 4 (shop/warehouse 4: 128 × 4 B) |
| `0x8D0..0xACF` | `0x200` | `0x800DC9C8` | Inventory 3 (encyclopedia discovered items: 128 × 4 B) |
