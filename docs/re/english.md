# English engine and marker measurements

## Final layout (the normal build)

`python -X utf8 tools/build.py` makes the English discs (`tools/insert.py`).
The sections below describe the marker build and the measurements taken on it;
their sizes are marker-only where they differ from this list.

* `T/KANJI.OUT` is 81,920 bytes: the original glyphs, the English font at
  +0x11E00, and 128 item-name rows of 32 bytes at +0x13000.
* Item names advance 114 px (marker build: 96) and come from that table
  (`tools/english_full.asm`), not the 18-byte record field. That file also
  widens the windows that show a full item or tool name.
* Strings that outgrew their slots sit behind the glyph code, ending before
  0x8002C4D8; `insert.REFS` lists how the game reaches each.
* All three movies are subtitled, `HAPPY2` included: xdelta carry 15.0 MB
  (happy) and 15.4 MB (Otakara) against the 16 MB limit, verified with
  `patchaudit.py` in the phase 7 review.
* `tools/audit.py` checks the built discs (every file and both tracks against
  the originals), EXE, events, font and graphics. `docs/jp_kept.tsv` lists the
  Japanese left in the programs and event script, one reviewed run per row
  (place and bytes); a new, changed or vanished run fails the check.

Run `python -X utf8 tools/check_markers.py` from the repository root. It builds
`build/happy_en.cue`, walks the image, runs the PCSX-Redux interpreter from
cold boot, checks the marker strings and pixel budgets, then runs the skill's
`boxes.py`. For the disc alone use `python -X utf8 tools/build.py happy --markers`.
`build.repack` still produces pristine images.

## Disc and renderer

* **Verified in the image and emulator.** The reader at 0x800197F4 searches
  270 (filename pointer, LBA) pairs at 0x800AD690. It subtracts consecutive
  LBAs, including a final sentinel. Growing EVENT.OUT shifted KANJI.OUT by
  one sector in the first experiment and the boot hung on a zero advance.
  Rebase this table whenever a file changes sector count. The marker packer
  handles EVENT.OUT and KANJI.OUT. Compare the 270 addresses against the
  ISO directory again after graphics insertion. The separate event index
  at 0x800B0120 is relative to EVENT.OUT. Leave MAP.P's first word intact.
* **Verified by disassembly and execution.** Armips opens only the staged EXE
  with base 0x8000F800. `tools/english.asm` uses the space at 0x8002C32C.
  The original clear and upload survive. The hook at 0x8002C600 advances in
  pixels and merges individual nibbles, including odd x. It preserves the
  Japanese glyph lookup for high bytes and 12 px fullwidth numbers. The
  guard skips zero advances and glyphs past the 360 px canvas. Use the
  narrower window budgets for fitting.
* The font grows from 73,062 to 76,288 bytes within the existing 0x19000
  allocation. The English table at KANJI.OUT+0x11E00 has 128 records of
  24 bytes each. Rows are 11 big-endian left-aligned words followed by an
  advance and a reserved byte. See `tools/latin.py` for the source and widths.
* Encode printable ASCII with `latin.encode`. Double quote, semicolon and
  literal @ use 0x1C, 0x1D and 0x1E. This protects both quote parsing and
  the earlier command index at 0x8003292C, which splits even quoted
  semicolons. 0x1F and 0x7F are 6 and 12 px blank advances for fixed fields.
  The renderer prints ! at its normal advance. Convert stored breaks to
  newlines before encoding. They become @ in events and LF in the EXE.
* 0x80032DC4 assembles a token in a 256-byte slice of the quote buffer.
  The packer caps payloads at 254 bytes, lines below 510 bytes and chunks
  below 0x6800. The maximum table index at 0x80032984 is 638. Flag inserted
  commands if later pagination affects that count. Preserve all speaker,
  expression, asset and sound operands. The two copies of 6930 use unique
  test IDs but need the same final English.
* 0x8003378C now supplies 17 cells to SELECT_WINDOW. Its wrapper adds one
  cursor cell. Dividing the longest byte count by two cut off wide letters
  and made narrow-letter choices unnecessarily wide. English gets 204 px
  per choice. The 8-option maximum and original cursor logic stay intact.
* 0x8002F7F8 used to copy a name over eight prefilled SJIS spaces. Odd
  lengths exposed 0x40 as a newline. The branch at 0x8002F898 now writes
  the terminator. Pad the **encoded** name to 96 pixels for aligned counts.
  Respect the 17-byte field, including any spacing codes, plus the NUL.
  Item stats begin at +0x12. Do not overwrite them to gain storage.

## Which text to batch

`work/happy/markers/ids.tsv` maps a three-digit base-36 test key to the
original viewer ID, source group and sample. Menu rows append a row digit.
Small counter fragments use the final one or two key digits. Each test
build regenerates these from the verified order of both script files.
Marker widths are limited by storage. The full-width probes below test
each layout independently of short literals.

**15,192 marked entries.** `markers.special` leaves 141 extracted records
intact. Keep their original bytes in the archival TSVs.

| Count | Reason and evidence |
|---:|---|
| 98 | Creature habitats. The book at 0x8002783C and 0x800278C8 reads fields 1 and 2 via 0x80036560. Its only other call is the treasure description. No field 3 draw was found. |
| 9 | Party record labels. The selector at 0x8002F668 loads the signed ID at +12. No name reader or name pointers were found. The six status names and their unknown entry are a separate displayed table. |
| 12 | Formatter alphabet at 0x80012088 and minus template at 0x80018050. The sign routine at 0x8007FB30 overwrites two bytes immediately before digits. Keep these SJIS. |
| 1 | The pointer at 0x8002B3F0 goes into the memory-card descriptor. The BIOS title is external metadata. A fullwidth English title needs relocation from its 20-byte slot. Verify on a newly written card before release. |
| 21 | Ten blank treasure placeholders plus eleven spaces, line separators and substitution-only helpers in the EXE. Keep the icon indentation and trailing separators. |

The habitat and party labels remain available for reference translation.
Reopen either group if a later trace shows a reader. No exclusion here
authorizes leaving player-facing Japanese in the release.

**Malformed lines verified by event and line warps.** In 16161 line 47
and 6240 line 23 only the first quote reached the renderer. The stray
thought after it stayed outside the displayed message. In 1080 line 20,
15222 line 111 and 7433 line 17 the second joined MSG_DRAW did not render.
Keep the second quotes (1080:3, 15222:45 and 7433:5) for translation
and viewer QA. Separating them would change the original event timing.
The targeted warp sets the zero-based line at 0x800DCE0C after loading.
Setting 0x800DE7BC alone fails because 0x800329FC reloads it from the line
index. For manual viewing use `tools/debug/viewer.py --markers` with the
usual arguments so offsets and quotes come from the staged build.

## Measurements and limits

`docs/boxes.tsv` lists pixel advances, proof shots and row counts.
`windows.groups(entry)` returns every applicable group, including the
seven item placements. Use the minimum budget and cap the line count at
the original row count where the game assigns individual rows. There is
no automatic English word wrap. `windows.expand` substitutes maximum
numeric and name widths before measuring. The exporter checks 15,971
placements and writes `work/qa/markers/text.tsv`. The sheet tool and
`boxes.py` are called through `tools/skill.py`.

* **Cold-boot proof.** The intro, choice and ten viewer samples compare
  the rendered white pixels with the bitmap rows. The second prologue
  line covers all printable ASCII plus consecutive spaces in a real event.
  The portrait text starts at x85 and the ordinary text at x21. The last
  row leaves space for the wait arrow at x290. The books show five rows.
  The tour also captures the three town status pages with and without
  unlocked inventory and partners. Switch pages with Select on the town
  map. The underwater Select screen is a different display.
* **Replay proof.** Paths under `samples/` are cold-boot viewer shots.
  The viewer starts on DISP_DRAW and sends the call site's x, y, width,
  height and type through the game's window builder at 0x80021C18. The
  source calls include 0x8003ED9C, 0x8003EDE0, 0x8003EFD0, 0x8003F008,
  0x8002C038, 0x8002B8B8, 0x80029800, 0x80029840 and 0x80029B64.
  They establish fit, without exercising the underlying game action,
  save write, price calculation or branch that opens each prompt.
* **Sliced status rows.** Preserve leading %s on accumulating formats
  (0x80083854, 0x800841EC, 0x80084210, 0x800846C8, 0x8008475C,
  0x800847A8, 0x80084810, 0x800848F0, 0x80084914, 0x8007F920).
  The destination is the first source too. Match every sprite boundary
  even if the whole line fits. The 348 px technique row is a texture
  split across screen columns with a 48 px skipped section. Use 48 px
  for partner names. A 12 px unit slot may be cropped. Preserve its
  advance and keep the ink narrow. Test maximum values again on English.
* **Original JP calibration.** Conservative English margins flag 2,533
  dialogue, 27 narration, 17 creature descriptions, one treasure and
  one dive alert in the original. In particular 1750:11 and 7100:41
  have four lines for a three-line window, and 10022:280 has a 37-character
  line. Reflow those. Three detail formats and the common heading also
  exceed the English budget with the widest substitutions. The six
  statistics include fullwidth alignment padding before a six-digit
  counter. Remove excess padding when fitting English. The original
  lengths are not safe width limits.

Proof is per layout, with byte checks on all IDs. It does not establish
that every branch is reachable or all final English will fit in the
original byte slots. Recheck translated screens, saves, compound formats,
graphics and movies in later phases. Otakara has no active string renderer
in the extraction. Its visible text is tracked in [graphics.md](graphics.md).
