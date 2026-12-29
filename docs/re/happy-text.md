# Happy Salvage (Disc 1, SLPS-02821) — Text Engine, Font & Script Format

All findings below are **verified** by MIPS disassembly of `SLPS_028.21`, byte-exact parsing of `T/KANJI.OUT` and `T/EVENT.OUT`, and live emulator capture (`tour_intro`).

## 1. Encoding & Font (`T/KANJI.OUT`)

- **Encoding:** Standard Shift-JIS (2-byte CP932 characters). No 1-byte ASCII glyph support exists in the original renderer (`0x8002C568` always advances the string pointer by 2 bytes except on line-break bytes).
- **Font file:** `T/KANJI.OUT` (73,062 bytes = **3,321 glyphs × 22 bytes**).
  - Loaded at boot (`0x8001FC20`) into a `0x19000`-byte heap buffer stored in `*(0x800BEFC0)`.
  - Each glyph is an **11×11 1bpp bitmap** stored as 11 big-endian `u16` rows, left-aligned in bits 15..5 (bits 4..0 unused).
- **Section table (`0x8002C264` → `0x800BF1C8`, 24 pointers):**
  - `0x8002C6A0(str_ptr, 0x16)` decodes a 2-byte big-endian Shift-JIS codepoint into a `KANJI.OUT` glyph pointer across 24 contiguous ranges:
    - `[0]` `0x8140..0x81AC` (109 glyphs, punctuation/symbols, offset `0x0000`)
    - `[1]` `0x824F..0x8258` (10 glyphs, fullwidth `０..９`, offset `0x095E`)
    - `[2]` `0x8260..0x8279` (26 glyphs, fullwidth `Ａ..Ｚ`, offset `0x0A3A`)
    - `[3]` `0x8281..0x829A` (26 glyphs, fullwidth `ａ..ｚ`, offset `0x0C76`)
    - `[4]` `0x829F..0x82F1` (83 glyphs, hiragana, offset `0x0EB2`)
    - `[5]` `0x8340..0x8396` (87 glyphs, katakana, offset `0x15D4`)
    - `[6]` `0x889F..0x88FC` (94 glyphs, kanji lead `0x88`, offset `0x1D4E`)
    - `[7..23]` `0x8940..0x9872` (up to `0xBD` = 189 glyphs per lead byte, stride `0x103E` bytes/lead, ending at file size `0x11D66`).

## 2. Text Renderer (`0x8002C4D8` → `0x8002C568`)

There is **only one active text renderer** in `SLPS_028.21` (all 14 callers go through `0x8002C4D8`, which clears the VRAM destination rect and calls `0x8002C568`; `0x8002C32C` and `0x8002C470` have 0 callers):

- **Callers of `0x8002C4D8` (14 sites):**
  - `0x80024CC4`: adventure dialogue, choices, narration, menus, encyclopedia, memory card messages (uploads to VRAM `x=0x300, y=0x100 + row*16`).
  - `0x800837F4`, `0x800838CC`, `0x80083908`, `0x80083B74`, `0x80083BB8`, `0x80084138`, `0x8008423C`, `0x80084284`, `0x800842C8`, `0x80084840`, `0x80084940`, `0x800849A4`, `0x800849F4`: salvage HUD, status, item notifications, and shop screens.
- **How `0x8002C568(color_mode, vram_x, vram_y, str_ptr)` renders:**
  1. Zero-fills the 4bpp RAM canvas at `0x800BF228` (`0x7080` words = 115,200 bytes).
  2. Loops over `str_ptr`:
     - `0x00`: end of string.
     - **`0x0A` (`\n`), `0x21` (`!`), `0x40` (`@`)**: line break (`row += 1; col = 0; ptr += 1`).
     - Otherwise: looks up 2-byte Shift-JIS glyph via `0x8002C6A0`, expands 11×11 1bpp → 12×12 4bpp via `0x8002CB60` (color index 1 when `color_mode == 1`, else 2; 2 pixels/byte), blits into `0x800BF228` via `0x8002CC44` at byte offset `row * 16 * 0xB4 + col * 6` (stride `0xB4` = 180 bytes = **360 pixels wide**; 12 px cell pitch, 16 px line height → max 30 fullwidth glyphs/row), then `col += 1; ptr += 2`.
  3. Uploads `(vram_x, vram_y, w=0x5A [90 halfwords = 360 4bpp px], h=(row+1)*16)` to VRAM via `LoadImage` (`0x800943AC`).
- **Implication for Phase 5 (VWF):** Because all game text is software-blitted into a single 4bpp 360-pixel-wide RAM canvas inside `0x8002C568`, hooking `0x8002C568` with a 1-byte ASCII proportional VWF gives clean proportional English across **every** dialogue box, menu, encyclopedia entry, and salvage prompt at once.

## 3. Control Codes & Parser Pitfalls (verified)

| Byte / Token | Where | Behavior | Pitfall for English |
|---|---|---|---|
| `0x00` | everywhere | String terminator | — |
| `0x0A` (`\n`) | EXE strings | Newline in `0x8002C568` | — |
| `0x40` (`@`) | `EVENT.OUT` | Newline in `0x8002C568` (11,047 in extracted quotes plus 33 in the template) | Decode at character boundaries. A trail byte of `0x40` is part of a glyph |
| `0x21` (`!`) | `0x8002C568` | **Treated as newline!** (0 uses in JP data) | **Must patch out `0x21` check at `0x8002C5DC..0x8002C5E0`** so ASCII `!` prints normally |
| `0x22` (`"`) | `EVENT.OUT` parser (`0x80032758..0x800327EC`) | Opens and terminates quoted strings | Never put raw `0x22` inside dialogue text; use dedicated quote byte(s) or smart quotes |
| `0x3B` (`;`) | `EVENT.OUT` parser (`0x800327CC`) | **Terminates quoted strings!** | Patch out `0x3B` check inside quotes (or avoid `;`) |
| `0x20` (` `) | `EVENT.OUT` parser | Token delimiter outside quotes; **preserved inside quotes** | Safe inside `"..."` |
| `%s`, `%d` | EXE strings | `sprintf` placeholders (52 strings in RODATA; numbers are formatted to fullwidth strings before `%s`) | Keep conversion specifiers and argument order; check sprintf destination buffer lengths |

## 4. `T/EVENT.OUT` Format & Pointer Table

- **File:** `T/EVENT.OUT` (3,780,608 bytes = 1,846 × 2,048-byte sectors).
- **Index table in `SLPS_028.21` (`0x800B0120..0x800B23F7`):**
  - **1,115 entries × 8 bytes** (`u32 name_ptr`, `u16 start_sector`, `u16 pad=0`), followed at `0x800B23F8` by `0x00000000` (which is also `MAP.P[0]`).
  - Filenames live in `SLPS_028.21` at `0x80013C18..0x8001705B` in reverse index order. The index begins with `$~6930.TXT`, `0003.TXT` and ends with `9999.TXT`.
  - Reader `0x80037BF8` searches by `strcmp(entry.name_ptr, target)`, then reads `(entry[i+1].start_sector - entry[i].start_sector) << 11` bytes from `T/EVENT.OUT` into the chunk buffer `*(0x800DE7C4)`.
  - **Buffer limits (verified):**
    - Chunk load buffer `*(0x800DE7C4)` is **`0x6800` (26,624) bytes** (allocated at `0x800263FC`). Largest original chunk is 25,402 bytes (`0x633A`).
    - Line buffer (`0x800DCE18`) and extracted quote buffer (`0x800DD018`) are **512 bytes** each.
  - Note on entry 1114 (`9999.TXT`, sector 1843): `0x800B23F8` holds `MAP.P`'s offset table (`0x00000000`, `0x000578AC`, …), so `9999.TXT` has no dedicated end-sector sentinel; it is an unused 4,960-byte script-syntax template/reference (`// 値の設定`, `// 選択肢の表示`, etc.). Keep `9999.TXT`'s sector layout valid and never corrupt `0x800B23F8`.
- **Chunk contents (1,115 chunks):**
  - **1,112 event scripts plus the 9999 template:** plain-text Shift-JIS with CRLF line endings and `//` comments. Excluding the template, extraction found:
    - 13,437 dialogue quotes, mostly `RAWMSG_DRAW` / `RAWCHARA_DRAW` followed by `MSG_DRAW` / `CHARA_DRAW` and optional speaker and expression. Includes bare speaker lines in 1710 and 9330, a bare MSG_DRAW in 5381 and a SET_CHARA in 5050.
    - 497 narration/caption quotes in `DISP_DRAW`.
    - 597 options in 211 `SELECT_WINDOW` prompts, up to eight options each.
    - **Verified in emulator (`tour_intro`):** speaker tokens (`ワタル`, `マリナ`, `（微笑）`) outside quotes are **never displayed on screen** — they are internal script keywords matched against `SLPS_028.21` (`0x800129D8..0x80013C10`). **Do NOT translate unquoted tokens.**
    - **Non-text quoted lines (20 hits):** `SET_CHARA` commands quoting TIM prefixes (`"79TNA00"`, `"16TNB02C"`, `"02TNA01"`). Match the asset too. Rotta's punctuation-only line in 5050 uses the same command.
  - **2 encyclopedia chunks:**
    - Entry 132 (`10021.TXT`, sector 198, 17,028 B): Treasure/item encyclopedia descriptions (`<id>, "<desc>"`).
    - Entry 133 (`10022.TXT`, sector 207, 13,463 B): Marine creature encyclopedia (`<category> "<name>" "<desc>" "<habitat>"`). The first number repeats. Use the quote index for IDs.

## 5. Text Ranges in `SLPS_028.21` — verified

| RAM Range | File Offset | Count / Layout | Contents | Translatable? |
|---|---|---|---|---|
| `0x8001156C..0x80012703` | `0x01D6C..0x02F03` | 128 strings | Title, save, encyclopedia, inventory, categories, ranks, shops, number formatter and yes/no prompts | **Yes**. See exclusions below |
| `0x800129D8..0x80013C17` | `0x031D8..0x04417` | Parser data | Keywords, speaker IDs, initial blank buffer | **Only** `0x80012B6C` (`「おうっ、ワタル！...」`). At `0x80030CB4` the game passes it to the message routine `0x800221E0` |
| `0x80013C18..0x8001705B` | `0x04418..0x0785B` | 1,115 ASCII filenames | `EVENT.OUT` script names (`*.TXT`) | **NO** |
| `0x8001720C..0x80017457` | `0x07A0C..0x07C57` | 19 strings | Salvage surface/party/costume prompts, CP level-up message | **Yes** |
| `0x80017840..0x80017873` | `0x08040..0x08073` | 6 strings | Salvage tool messages plus two format strings | **Yes** |
| `0x8001801C..0x800184A3` | `0x0881C..0x08CA3` | 74 strings | Salvage get/drop, status, heroine names and skills | **Yes** except switch at `0x800182E4..0x800182FB` |
| `0x800AE564..0x800AFB63` | `0x9ED64..0xA0363` | 128 records × `0x2C` B | 13 code references to the base. Index 0 empty, 1 sapphire, 127 threatening letter. Binary stats from +0x12 | Only 1–127, at most 17 B + NUL |
| `0x800AFF64..0x800AFFE1` | `0xA0764..0xA07E1` | 9 records × `0x0E` B | Party member selector names (`ワタルのみ`, `マリナ`..`パナシェ`), signed ID at +0x0C | Only first 11 B + NUL |
| `0x800B3E24..0x800B3FB8` | `0xA4624..0xA47B8` | 15 records × `0x1B` B | Player evaluation titles (`”能力が高くとても優秀な”` etc.), max 26 B + NUL | **Yes** |
| `0x800B4100..0x800B4187` | `0xA4900..0xA4987` | 8 records × `0x11` B | Tool category names (`ナイフ`..`ポイントアイテム`), max 16 B + NUL | **Yes** |

## 6. Phase 4 extraction and coverage

Run `python -X utf8 tools/extract.py --out work/fresh` to regenerate both TSVs in a fresh directory. The extractor refuses to overwrite either file. Run `python -X utf8 -m unittest discover -s tests -p test_extract.py` to compare the tracked script with the verified originals. Only `en` is editable. Preserve literal tabs, empty fields, fullwidth padding and percent conversions in order.

- `script/events.tsv` has 14,946 entries (645,349 payload bytes). IDs are viewer specs, normalized event number and zero-based quote index, e.g. `10:0`. `$~6930` is indexed separately and byte-identical to `6930`. Keep the translations synchronized. `source` and one-based `line` locate the command, `speaker` is the original token including costume variants. The byte offset is absolute within EVENT.OUT. The slot is zero because quotes can grow within chunk and line limits.
- `script/exe.tsv` has 387 entries (7,172 payload bytes). IDs are `exe:RAM` or `item:index`. Offsets are hex file offsets. Length excludes terminators. Slot is decimal bytes including NUL and original alignment or fixed-field padding. These are storage limits, not display widths. `box` is an initial grouping for the marker pass. Check number glyphs, format-only strings, whitespace and PS1 memory-card title encoding separately before marking.
- `tbl/jp.tbl` maps CP932 with `{br}` for @ and `{lf}` for LF. It includes `痺` (E183) in the squid entry in 10022 even though the code falls outside the documented font ranges. All decoded payloads match strict CP932 with breaks tokenized. No hex escapes were needed.

**Exceptions to inspect in the marker pass.** 1080, 15222 and 7433 each join two quoted messages on a single line. Both are extracted. In 16161 and 6240 the first closing quote is followed by an unquoted thought starting with `@ （どうしよう？` and a third quote. The quote parser stops at the second quote. Leave the tails untouched and check their behavior on the actual routes. The coverage test counts these separately from the 147 commented lines containing quotes, 20 TIM operands and 33 template quotes excluded from translation. Speaker names, sound and item operands, script comments and filenames remain part of the script syntax.

**EXE references and exclusions.** The tests account for 8,939 bytes including padding. They check the 23 pointers at `0x800125B4` against the save messages, then resume at the save-slot formatter `0x80012610`. Every ordinary pool string has a pointer or nearby MIPS address construction. No such reference entered the middle of a field. This scan cannot prove all computed addresses. The switch tables, movie/TIM paths, numeric constants, save ID, debug messages, load-wrapper formats and metadata stay outside the editable spans. See `tests/test_extract.py` for the exact gaps. The initial eight fullwidth spaces at `0x800129D8` are copied by fixed loads from `0x8002F818`. Keep them intact.

An unmasked search of the uncompressed D files found no CP932 occurrences of Wataru, the eight party names, Thomas or Müller. IVE.SCR had no runs of three kana. Graphics and voiced movies are tracked separately in [graphics.md](graphics.md). The viewer injects original EVENT bytes from the unpacked tree into a three-line dialogue box. Use real in-game screens to verify layout and switch the viewer to rebuilt event bytes for translated QA.
