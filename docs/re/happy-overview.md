# Happy Salvage (Disc 1, SLPS-02821) — Overview, Memory & Archives

## PS-X EXE (`SLPS_028.21`) — verified

Parsed from the 0x800-byte PS-X EXE header:

| Field | Value |
|---|---|
| File size | `0xA9800` (694,272 bytes) |
| Load address (`t_addr`) | `0x80010000` |
| Text+data size (`t_size`) | `0xA9000` (loaded range `0x80010000..0x800B8FFF`) |
| File offset 0 → RAM base | `0x8000F800` (`ram = file_off + 0x8000F800`, armips `.open FILE, 0x8000F800`) |
| Entry point (`pc0`) | `0x80091788` |
| Initial `$sp` | `0x801FFFF0` (set to `0x80200000` by startup code at `0x800917D4`) |
| `$gp` | `0x800B89A0` (set at `0x80091808`: `lui 0x800c; addiu -0x7660`) |
| BIOS font (`Krom2RawAdd`) | **Not used** (no `B0:51` or `B0:53` stubs in EXE) |

## RAM Map & Free-Space Candidates

Verified by disassembling `pc0` (`0x80091788..0x80091828`) and `main`'s custom pool init (`0x80019590..0x800195AC`, `0x8001C2FC`):

| RAM Range | Size | Use | State |
|---|---|---|---|
| `0x80010000..0x800B899F` | ~674 KB | EXE code, `.rodata`, `.data` | verified |
| `0x800B89A0..0x800FE21F` | ~278 KB | BSS (zero-cleared at `0x80091788..0x800917A4`) | verified |
| `0x800BF1C8..0x800BF227` | 96 B | 24-pointer `KANJI.OUT` section table (inside BSS) | verified |
| `0x800BF228..0x800DB427` | 115,200 B | 4bpp text render canvas (`0x7080` words, inside BSS) | verified |
| `0x800DCE18..0x800DD217` | 1,024 B | `EVENT.OUT` line buffer (`0x800DCE18`, 512 B) + extracted string buffer (`0x800DD018`, 512 B) | verified |
| `0x800DEC90..0x800DED67` | 216 B | `CdlFILE` structs for `EVENT.OUT`, `DATA.BIN`, `A.OUT`, `E.OUT`, `F.OUT`, `S.OUT`, `I.OUT` | verified |
| `0x800FE224..0x801007FF` | ~9.7 KB | Passed to BIOS `InitHeap` (`A0:39`), below custom pool scratch area | **guess** (verify no `malloc` writes here in phase 5 with `watch.lua`) |
| `0x80100800..0x801027FF` | 8 KB | Custom pool metadata / scratch (`0x80102800 - 0x2800 + 0x800`, set at `0x8001C320`) | verified |
| `0x80102800..0x801FFFFF` | 1,038,336 B (`0xFD800`) | Game's custom heap pool (`0x8001C3C8` alloc, `0x8001C5CC` free); holds `KANJI.OUT` (`0x19000` B at `*(0x800BEFC0)`) and `EVENT.OUT` chunk buffer (`0x6800` B at `*(0x800DE7C4)`) | verified |

### Free-space warning (verified)

- **Do NOT use the zero runs inside `SLPS_028.21`** (`0x800B5D7D..0x800B6DE8`, `0x800B7100..0x800B7521`, `0x800B899D..0x800B9000`): xref scans confirmed live `lui` pairs read/write all three regions.
- **Dead code inside EXE (verified, 0 callers):**
  - `0x8002C32C..0x8002C4D4` (424 bytes, unused text renderer + single-glyph uploader, right next to `0x8002C4D8`).
- **Larger free space for VWF code, font data, and relocated EXE strings (guess — prove in phase 5):**
  - Either shrink the custom pool base slightly in `0x80019590..0x800195AC` (e.g., move pool base from `0x80102800` to `0x80108000` and size from `0xFD800` to `0xF8000`, after measuring real peak pool usage across a full tour), or load a small auxiliary file from CD into a fixed pool allocation at boot (like `KANJI.OUT` at `0x800263D0`).
  - Note: `KANJI.OUT` is allocated `0x19000` (102,400) bytes at `0x800263D8`, while the original file is only 73,062 (`0x11D66`) bytes — leaving **29,338 bytes of unused allocated space** right at the end of `*(0x800BEFC0)`! (Verified at `0x800263D8`: `lui $a1, 1; ori $a1, $a1, 0x9000`.)

## Disc File Layout & Archive Formats — verified

All files on `happy` are **uncompressed**.

### 1. Fixed-stride sector arrays (`T/*.OUT`, `T/DATA.BIN`) — verified

Located at boot by `0x80037EB0..0x80038078` via `CdSearchFile` (`0x800979A4`) into `CdlFILE` structs starting at `0x800DEC90`. Each entry is padded to a fixed multiple of 2,048-byte sectors:

| File | Size | Total Sectors | Entry Stride | Count | Contents |
|---|---:|---:|---:|---:|---|
| `T/EVENT.OUT` | 3,780,608 B | 1,846 | variable (sector-aligned) | 1,115 | Plain Shift-JIS event scripts + 2 encyclopedia files (indexed by `0x800B0120`) |
| `T/DATA.BIN` | 37,666,816 B | 18,392 | 76 sectors | 242 | 320×240 16bpp event CG TIMs |
| `T/A.OUT` | 34,725,888 B | 16,956 | 27 sectors | 628 | 208×224 8bpp standing character TIMs |
| `T/E.OUT` | 7,409,664 B | 3,618 | 1 sector | 3,618 | 42×18 8bpp eye/mouth blink TIMs |
| `T/F.OUT` | 13,793,280 B | 6,735 | 3 sectors | 2,245 | 64×64 8bpp dialogue face portrait TIMs |
| `T/I.OUT` | 2,211,840 B | 1,080 | 5 sectors | 216 | 106×76 8bpp encyclopedia thumbnail TIMs |
| `T/S.OUT` | 22,118,400 B | 10,800 | 108 sectors | 100 | `pBAV` VAB audio banks |
| `T/KANJI.OUT` | 73,062 B | 36 | 22 B/glyph | 3,321 | 11×11 1bpp bitmap font (see [happy-text.md](happy-text.md)) |

### 2. `.P` / `.TP0` / `.TP1` / `.TP2` / `.TP3` recursive archives (`D/`) — verified

Header layout (all little-endian):
- `0x00`: `u32 count`
- `0x04`: `count × 16-byte` NUL-padded filenames (ASCII/Shift-JIS)
- `0x04 + 16*count`: `u32 sizes[count]`
- `0x04 + 20*count`: `u32 rel_offsets[count]` (from `data_base = 4 + 24*count`)
- `data_base`: concatenated entry payloads aligned to 4 bytes. The sizes exclude padding, which can be nonzero. Entries ending in `.P`/`.TP0`..`.TP3` are nested archives except for 21 raw 16 KiB copies of `JYOU1.TP0` starting with `22 52 74 00`. Three other `JYOU1.TP0` entries are archives.

Special multi-pack files:
- `D/P/MAP.P` (49,511,172 B): 202 slots indexed by a `u32` byte-offset table at `0x800B23F8..0x800B271F` in `SLPS_028.21`. There are 188 stage packs (including Options and Omake screens) and 14 placeholders containing nine ASCII zeroes, CR, LF and `1A`. Phase 3 rebuilt the table, all slots and all other packs byte-for-byte (`tools/archives.py`, `tests/test_identity.py`).
- `D/P/IVE.SCR` (797,456 B): binary underwater stage event scripts (0 Shift-JIS strings), loaded by `0x80067DB0` using `u32` offset table at `0x800B2F78` and `u32` size table at `0x800B32A0`.

### 3. Standalone TIMs & Audio/Video — verified

- `T/G/*.TIM` (7 files): logos, title screen, UI frame, cursor.
- `T/I/*.TIM` (2 files): encyclopedia book (`BOOK3.TIM`), save/status cursor & labels (`CURSOR2.TIM`).
- `T/B/*.TIM` (216 files): 320×240 8bpp adventure backgrounds, shop/book/map/blueprint screens.
- `T/S/SE.{SEP,VB,VH}`: sound effects.
- `HAPPY.XA` (398,428,160 B): XA voice audio referenced by `RAWXA_PLAY` in `T/EVENT.OUT`.
- `OP.STR` (36.6 MB, ~104.5 s, 320×240, 1,568 frames), `HOUKAI.STR` (9.4 MB, ~26.9 s, 320×240, 405 frames), `LAST.STR` (71.8 MB, ~205.0 s, 320×240, 3,076 frames): MDEC + XA movies (`2336`-byte Mode 2 sectors as extracted by `dumpsxiso`).

## Phase 2 Debug-Tool Starting Points

- `0x800309AC`: called by `EVENT_CALL` (`0x80030FE4`) with `$a0 = event_id` (`*(0x800DD618)`) — loads and starts any of the 1,113 event scripts in `T/EVENT.OUT` by ID (`%04d.TXT`).
- `0x80037BF8`: archive reader that maps `EVENT.OUT` filenames via `0x800B0120`.
- `0x8002C4D8`: single text rendering entry point for all dialogue, menus, encyclopedia, and salvage UI — ideal for string-viewer hooking and `textcover` / `drawlog` instrumentation.
