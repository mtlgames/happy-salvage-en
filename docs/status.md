# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build, not started. Phase 2 (debug tool) passed 2026-12-29. Build output is still the unedited discs.
- **Done:**
  - Phase 0: repo wired; emulator, BIOS and disc tools fetched; `emu.py --selfcheck` and cold-boot smoke pass on both discs.
  - Phase 1: full recon of both discs documented in `docs/re/` (`README.md`, `happy-overview.md`, `happy-text.md`, `otakara.md`, `graphics.md`).
  - Phase 2: full debug tool for both discs, verified from cold boot (`scene_states.py regen` + `--sav-cases` + string viewer):
    - `happy` (`tools/debug/warp.lua`, `tools/debug/scenes.tsv`): 26/26 scenes proven with states and proof shots in `work/states/happy/` (title screen/menu, load/save screens, options, omake, in-game menu, encyclopedia TOC + unlocked treasure/creature entries, all 3 shops, prologue, choice prompt, world map hub, 3 ship blueprints, sand CG scene, Marina ending, epilogue, Game Over, underwater salvage dive + tool ring + status screen), with opt-in `GOD` (pins oxygen `0x800F150E=1000`) and `FAST` cheats. Also discovered 2 missed Japanese TIM screens inside `D/P/MAP.P` (`map 6100` Options and `map 6500` Omake), added to `docs/re/graphics.md`.
    - `happy` save editor (`tools/debug/save.py`, `tools/debug/save_layout.md`, `tests/test_save.py`): edits game-written `.mcd` cards (`work/saves/base.mcd`), mirrors metadata & payload, recomputes both 32-bit byte-sum checksums (`file+0x200+slot*8`) and PS1 directory XORs; `work/saves/test_rich.mcd` and `work/saves/test_full_items.mcd` pass `--sav-cases` cold-boot loading into Mode 4000 (`0x800BF013=0F`).
    - `happy` string viewer (`tools/debug/viewer.lua`, `tools/debug/viewer.py`): hooks `0x800327F0` and rewinds `0x800DE7BC` in `0010.TXT` to display any `EVENT.OUT` quote, live EXE RAM string, or item name in the game's real dialogue box from a cold boot, logging `TEXT <id>` and building zoomed contact sheets (verified 8/8 OK in `work/qa/viewer_check/`).
    - `otakara` (`tools/debug/warp_otakara.lua`, `tools/debug/scenes_otakara.tsv`): 12/12 scenes proven in `work/states/otakara/` (main menu, Sister Princess menu/gallery/char select/profile, Yuukyuu Kumikyoku menu/intro/profile/auto/voice player/Breakout rules, Happy Salvage menu).
- **Next (phase 3):**
  - Identity build tests (`tests/test_identity.py`): prove `happy` rebuild is byte-identical to `rom/Happy Salvage (Japan).bin`; fix `otakara` sector 16 PVD (88 bytes at sector offset 1058 where `mkpsxiso` writes zeros) so `otakara` rebuild is also byte-identical to the dump (track 1 + track 2).
  - Add byte-exact roundtrip unit tests for `.P`/`.TP*`, `NFP5.0`, `.PAK`, and PackBits RLE (`0x80021850`).
- **Open bugs:** none.
- **Waiting on the user (not blocking):**
  - Keyboard input in the emulator window (`tools/pcsx/`) is not tested: it needs window focus. `--selfcheck` proves pad input only.
  - D8: is the Otakara Disc wanted, including its parts about the two other games? Phase 1 sized it at 0 runtime strings + ~136 TIM graphics + 3 STR movies; continuing with yes.
