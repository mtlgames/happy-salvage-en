# Happy Salvage — Otakara Disc (Disc 2, SLPS-02822)

All findings below are **verified** by disassembly of `SLPS_028.22`, full archive extraction, and 88/88 RLE decompression verification.

## Overview & D8 Scope Sizing

The Otakara Disc (`SLPS-02822`) is a MediaWorks promotional bonus disc developed by Nihon Media Programming (Team Second Age / `(c)NOBODY1997-2000`) covering three titles:
1. **Sister Princess** — 5 preview screenshots (`SG01..05`), 12 character profiles + messages (38 `.PAK`s).
2. **Yuukyuu Kumikyoku All Star Project** — 4 game-intro pages (`YG01..04`), 32 character profiles (63 `.PAK`s), a 20-stage Breakout/mosaic-reveal minigame (`MAP1..20.DAT`, `BLOCK0/1.PAK`, `BHELP.TIM`, `BBG01..07.TIM`), and a character voice player (`XATEST00/01.PAK`, 140 XA clips in `VOICE/XA0003.STR`).
3. **Happy Salvage** — making-of movie (`VOICE/HAPPY2.STR`, 184.5 s), TV commercial (`VOICE/HAPPY1.STR`, 30.2 s), and merchandise info screen (`TITLE21.TIM`).

**Text sizing for D8:**
- **Runtime text strings: ZERO.** `SLPS_028.22` contains 33 fixed 36-byte staff-roll/easter-egg records including two blank rows (`0x80010444..0x800108E7`). Phase 4 roundtrips all 33 outside the translation script. Disassembly of `0x80025040..0x8002504C` shows an unconditional `move $s0, $zero; beqz $s0, 0x80025334` (`if (0)`) skipping this code. Its print routine `0x80027FB4` is an empty stub (`return 1;`). `FONT.DAT` inside `SYS.NFP` has 0 references in `SLPS_028.22`.
- **All visible Japanese text is drawn as `.TIM` graphics (~136 unique TIMs total):**
  - 13 full-screen 640×480 8bpp menu/info TIMs in `BGT.NFP`.
  - 14 small 156×54 4bpp voice-button TIMs in `SYS.NFP/XATEST00.PAK` & `XATEST01.PAK`.
  - 44 character nameplates (`SN*`/`YN*`, 216×63 4bpp) and 65 character profile/message cards (`SP*`/`YP*`, 240×214 4bpp on flat dark boxes) in `SYS.NFP`.
  - Plus 3 voiced STR movies (`HAPPY1.STR`, `HAPPY2.STR`, `Z3202243.STR`) and 140 XA voice clips (`XA0003.STR`).
- Because the entire disc uses simple uncompressed/RLE TIMs with zero engine hacking required, translating all of `otakara` (per D8) is very tractable via automated `typeset.py` redraws in Phase 6.

## PS-X EXE (`SLPS_028.22`) — verified

| Field | Value |
|---|---|
| File size | `0x55800` (350,208 bytes) |
| Load address (`t_addr`) | `0x80010000` (`t_size = 0x55000`, range `0x80010000..0x80064FFF`) |
| File offset 0 → RAM base | `0x8000F800` |
| Entry point (`pc0`) | `0x8003F330` |
| BIOS font (`Krom2RawAdd`) | **Not used** |

## Archive Formats — verified

### 1. `NFP5.0` (`SYS.NFP`, `CHR.NFP`, `BGT.NFP`, `MUS.NFP`) & `NFP4.0` (`XA0003.FAT`)

- **Sector 0 (`0x000..0x7FF`):**
  - `0x00..0x1F`: ASCII signature (`"NFP5.0 (c)NOBODY1997-2000\0..."` or `"NFP4.0 (c)NOBODY1997-1998\0..."`)
  - `0x20`: `u32` LE `entry_count` (`SYS`: 137, `CHR`: 44, `BGT`: 27, `MUS`: 20, `XA0003.FAT`: 140)
  - `0x24`: `u32` LE `header_sectors` (`SYS`: 3, `CHR`/`BGT`/`MUS`: 2, `XA0003.FAT`: 3)
- **Directory starting at sector 1 (`0x800`), 20 bytes/entry:**
  - `0x00..0x0B`: 12-byte ASCII filename (NUL-padded; no NUL when 12 chars)
  - `0x0C..0x0F`: **`u32` BIG-ENDIAN** start sector (in `NFP5.0`; relative to NFP file start)
  - `0x10..0x13`: **`u32` BIG-ENDIAN** length in 2,048-byte sectors
- **Data:** starts at `header_sectors * 2048`; every entry is padded to 2,048-byte sectors.

### 2. `.PAK` container (inside `SYS.NFP`, 116 files, 427 TIMs total)

- `0x00`: `u32` LE `entry_count`
- `0x04`: `u32` LE `data_start` (`= 0x10 + entry_count * 0x10`)
- `0x08..0x0F`: reserved (`0`)
- `0x10..data_start`: `entry_count` entries × 16 bytes:
  - `0x00..0x0B`: 12-byte ASCII filename (always `.TIM`)
  - `0x0C..0x0F`: `u32` LE relative offset from `data_start`
- **Per-entry 16-byte header at `data_start + rel_offset`:**
  - `0x00`: `u32` LE `unpacked_size`
  - `0x04`: `u32` LE `packed_size` (0 when `comp_type == 0`)
  - `0x08`: `u32` LE `comp_type` (`0` = uncompressed raw TIM, `2` = PackBits RLE)
  - `0x0C`: `u32` LE reserved (`0`)
  - `0x10..`: payload (next entry offset is 4-byte aligned).

### 3. `comp_type == 2` Compression (PackBits-style RLE) — verified (88/88 OK)

Disassembled at `0x80021850` (called from `0x80020F50`):
- Loop while `out_len < unpacked_size`:
  - Read signed byte `ctrl = s8(*src++)`:
  - If `ctrl < 0`: copy `(-ctrl) & 0xFF` literal bytes from `src` to `dst` (range 1..128 bytes).
  - If `ctrl >= 0`: read `val = *src++` and write `ctrl` copies of `val` to `dst` (range 0..127 bytes).
- The original encoder caps both packet types at 126 bytes. Pick the type from the first pair and extend while adjacent bytes remain equal (repeat) or unequal (literal). Thus `ABBBB` encodes as literal `AB` then three copies of `B`. Phase 3 verified all 88 streams by rebuilding the 116 PAKs and four NFPs byte-for-byte (`tools/archives.py`, `tests/test_identity.py`).

## Phase 3 Identity Note

`mkpsxiso` 2.30 zeroes eight application bytes at raw offsets 1058–1065 in sector 16 (Primary Volume Descriptor), changing 80 more EDC/ECC bytes. `tools/build.py` restores the original sector from the verified first track only when its header and user data otherwise match. A change to the volume size or other layout fields will fail the build until the new PVD can be generated with valid EDC/ECC. The identity test compares the single output BIN against track 1 followed by track 2 and checks the CUE audio indexes, including the two-second pregap.
