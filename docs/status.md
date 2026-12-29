# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check. Phase 6 (Translate) passed 2026-12-29. Nothing of phase 6 is in a build yet: the local Happy build still holds test markers and Otakara is unchanged.
- **Done:**
  - Phase 0: repo wired; emulator, BIOS and disc tools fetched; `emu.py --selfcheck` and cold-boot smoke pass on both discs.
  - Phase 1: full recon of both discs documented in `docs/re/` (`README.md`, `happy-overview.md`, `happy-text.md`, `otakara.md`, `graphics.md`).
  - Phase 2: full debug tool for both discs, verified from cold boot (`scene_states.py regen` + `--sav-cases` + string viewer):
    - `happy` (`tools/debug/warp.lua`, `tools/debug/scenes.tsv`): 26/26 scenes proven with states and proof shots in `work/states/happy/` (title screen/menu, load/save screens, options, omake, in-game menu, encyclopedia TOC + unlocked treasure/creature entries, all 3 shops, prologue, choice prompt, world map hub, 3 ship blueprints, sand CG scene, Marina ending, epilogue, Game Over, underwater salvage dive + tool ring + status screen), with opt-in `GOD` (pins oxygen `0x800F150E=1000`) and `FAST` cheats. Also discovered 2 missed Japanese TIM screens inside `D/P/MAP.P` (`map 6100` Options and `map 6500` Omake), added to `docs/re/graphics.md`.
    - `happy` save editor (`tools/debug/save.py`, `tools/debug/save_layout.md`, `tests/test_save.py`): edits game-written `.mcd` cards (`work/saves/base.mcd`), mirrors metadata & payload, recomputes both 32-bit byte-sum checksums (`file+0x200+slot*8`) and PS1 directory XORs; `work/saves/test_rich.mcd` and `work/saves/test_full_items.mcd` pass `--sav-cases` cold-boot loading into Mode 4000 (`0x800BF013=0F`).
    - `happy` string viewer (`tools/debug/viewer.lua`, `tools/debug/viewer.py`): hooks `0x800327F0` and rewinds `0x800DE7BC` in `0010.TXT` to display any `EVENT.OUT` quote, live EXE RAM string, or item name in the game's real dialogue box from a cold boot, logging `TEXT <id>` and building zoomed contact sheets (verified 8/8 OK in `work/qa/viewer_check/`).
    - `otakara` (`tools/debug/warp_otakara.lua`, `tools/debug/scenes_otakara.tsv`): 12/12 scenes proven in `work/states/otakara/` (main menu, Sister Princess menu/gallery/char select/profile, Yuukyuu Kumikyoku menu/intro/profile/auto/voice player/Breakout rules, Happy Salvage menu).
  - Phase 3: `tests/test_identity.py` rebuilds pristine images in temporary directories and compares all three tracks byte-for-byte, including Otakara's audio pregap. Both builds passed cold-boot smoke. The guarded sector 16 fix in `tools/build.py` requires unchanged volume layout (see `docs/re/otakara.md`).
  - `tools/archives.py` passed byte-exact roundtrips on 412 recursive packs, MAP.P and its EXE offset table, all four NFP5.0 archives, 116 PAKs and 427 TIM payloads including 88 RLE streams.
  - Phase 4: `tools/extract.py`, `tools/tbl.py`, `tbl/jp.tbl` and `script/{events,exe}.tsv`. All 15,333 entries (652,521 payload bytes) roundtrip. `tests/test_extract.py` verifies original files, coverage, pointer targets, viewer IDs and all 33 disabled Otakara staff records. All 17 project tests passed. Corrected viewer item indexing and TIM filtering, with 7/7 cold-boot shots in `work/qa/viewer_extract/`.
  - Phase 5: `python -X utf8 tools/check_markers.py` passed with 15,192 marked entries, 15,971 placements and 60 measured groups. The test checks the compiled file index, staged bytes, cold boots, printable ASCII and full-width probes, then runs the pixel lint and boxes.py. All 21 tests and smoke on both discs passed. Shots and logs are in `work/qa/markers/`. Build with `python -X utf8 tools/build.py happy --markers` and use `viewer.py --markers` for staged event bytes. The default build still repacks the originals.
  - Phase 6: `python -X utf8 tools/check_translation.py` (15 s, all parts in parallel) passes. Script: 15,333 entries in `script/{events,exe}.tsv`, 0 lint problems; Codex reviewed every batch and all 20 story chapters, findings fixed or ruled (`work/review/`, verdicts in `work/qa/story/verdicts/`), `docs/polish.md` fully ticked. Rows left without English on purpose: habitat, party and number records (never drawn, `docs/re/english.md`) and blank padding.
  - Phase 6 graphics: 9 groups, 311 pictures in `gfx/out/<group>/` from `gfx/<group>.tsv` + `gfx/styles.tsv`. `tools/gfx_draw.py [GROUP]` redraws and hands over to `tools/gfx_<group>.py` where a group has its own script; `tools/gfx.py check GROUP` compares with the originals.
  - Phase 6 movies: English for the staff roll (`LAST`), the commercial (`HAPPY1`) and the drama promo (`HAPPY2`) in `gfx/movies/*.tsv`, drawn on real frames by `tools/movies.py draw`. `OP`, `HOUKAI` and `Z3202243` need nothing.
- **Next (phase 7):**
  - Text: make the default `tools/build.py happy` write the English from `script/*.tsv` through the phase 5 renderer (`tools/english.asm`, `tools/latin.py`, `tools/windows.py`); today only `--markers` does. Relocate where byte slots are too tight.
  - Graphics: re-import `gfx/out/` with `gfx.Tim.replace` into every path `gfx/images.tsv` lists (HUD plates sit in 3 `.P` archives, buttons in 2 PAKs). Check in game that the options-screen highlights (`m137_*`) line up with the new background.
  - Movies: re-encode only the blocks the text touches, within the 16 MB carry limit (D10). Caption times in `happy1.tsv` / `happy2.tsv` are good to half a second: find exact cuts first.
  - Put one command in `docs/status.json` for the phase: `batches.py lint`, control codes, `romdiff.py`, `check_translation.py`.
  - Verify a newly written memory card after giving the BIOS title sufficient space. Recheck viewer-only prompts on real routes in phase 8.
- **Open bugs:** none.
- **Waiting on the user (not blocking):**
  - Keyboard input in the emulator window (`tools/pcsx/`) is not tested: it needs window focus. `--selfcheck` proves pad input only.
  - D8: is the Otakara Disc wanted, including its parts about the two other games? Phase 1 sized it at 0 runtime strings + ~136 TIM graphics + 3 STR movies; continuing with yes.
  - D9: about 20 staff names in the ending roll have guessed readings; corrections go in `gfx/movies/last.tsv`.
  - D10: the drama promo `HAPPY2` (65 MB) may not fit the 16 MB carry limit with English burned in. Default: it stays Japanese and its text goes in the README, unless you raise the limit.
  - D11: Sakuya's Sister Princess cards are softened from romantic to fond.
