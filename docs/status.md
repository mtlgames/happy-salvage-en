# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool, not started. Phase 1 (research and recon) passed 2026-12-29. Build output is still the unedited discs.
- **Done:**
  - Phase 0: repo wired; emulator, BIOS and disc tools fetched; `emu.py --selfcheck` and cold-boot smoke pass on both discs.
  - Phase 1: full recon of both discs documented in `docs/re/` (`README.md`, `happy-overview.md`, `happy-text.md`, `otakara.md`, `graphics.md`). No prior English/fan patch exists.
    - `happy` (`SLPS-02821`): all text renders through one routine (`0x8002C4D8` -> `0x8002C568`) using `T/KANJI.OUT` (11×11 1bpp, 3,321 glyphs) into a 360px 4bpp RAM canvas (`0x800BF228`); no BIOS `Krom2RawAdd`. Scripts are 1,115 plain Shift-JIS sector-aligned chunks in `T/EVENT.OUT` (1,113 events + 2 encyclopedias `10021.TXT`/`10022.TXT`, 329k quoted chars, indexed by `0x800B0120`, load buffer `0x6800` B), plus ~400 UI/item/status strings in `SLPS_028.21`. Graphics survey found 27 unique Japanese TIMs (20 of them duplicated across `KYOU0.P`, `KYOU1.P`, `SAKI0.P`, plus `TITLE.TIM`, `CURSOR2.TIM`, `T/B/800.TIM`, ship blueprints `T/B/308..310.TIM`, and sand text in `T/DATA.BIN` CGs #39 and #239).
    - `otakara` (`SLPS-02822`): 0 live runtime text strings (staff roll in `SLPS_028.22` is `if (0)` dead code calling stub `0x80027FB4`; `FONT.DAT` unreferenced). All Japanese is in ~136 TIM graphics inside `BGT.NFP` and `SYS.NFP` `.PAK`s (uncompressed or PackBits RLE `0x80021850`, verified 88/88 OK) plus 3 STR movies and XA voice clips. Fully tractable under D8.
- **Next (phase 2):**
  - Build the debug tool (`tools/debug/scenes.tsv` + warp Lua script) and verify with `scene_states.py regen`.
  - Key hooks on `happy`: `0x800309AC` (`EVENT_CALL` handler loading any `T/EVENT.OUT` script by ID), `0x8002C4D8` (single text renderer for string viewer), title/menu/encyclopedia/shop/salvage scenes, plus `otakara` menu/minigame/profile screens.
- **For phase 3:** `happy` rebuild is already byte-identical. `otakara` differs from the dump (track 1 + track 2 joined) only in sector 16 (PVD), 88 bytes from sector offset 1058 where `mkpsxiso` writes zeros. Also write roundtrip tests for `.P`/`.TP*`, `NFP5.0`, `.PAK` + PackBits RLE.
- **Open bugs:** none.
- **Waiting on the user (not blocking):**
  - Keyboard input in the emulator window (`tools/pcsx/`) is not tested: it needs window focus. `--selfcheck` proves pad input only.
  - D8: is the Otakara Disc wanted, including its parts about the two other games? Phase 1 sized it at 0 runtime strings + ~136 TIM graphics (mostly clean flat-box profile cards & menu screens) + 3 STR movies; continuing with yes.
