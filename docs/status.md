# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon, not started. Phase 0 (setup) passed 2026-12-29. Build output is still the unedited discs.
- **Done:** repo wired; emulator, BIOS and disc tools fetched (versions in AGENTS.md); `emu.py --selfcheck` passes on both original discs; both built discs smoke-boot to their title screen; guard canary blocked in session.
- **Next (phase 1):**
  - `happy`: event script is probably `D/P/IVE.SCR` (797 KB, unread). Also `SLPS_028.21`, `T/A.OUT` (34 MB), `D/P/MAP.P` (49 MB), `.P`/`.TP1`/`.TP2` data in `D/`, `T/B/*.TIM`. Voice in `HAPPY.XA`; movies `OP.STR`, `HOUKAI.STR`, `LAST.STR`.
  - `otakara`: archives `SYS.NFP`, `CHR.NFP`, `BGT.NFP`, `MUS.NFP`; voice/video in `VOICE/*.STR`. Menus seen so far are drawn as graphics. Size its text here so D8 can be judged.
  - Look for an earlier patch, official names and a guide to the game.
- **For phase 3:** the unedited `happy` rebuild is already byte-identical. `otakara` differs from the dump (track 1 + track 2 joined) in one sector, 16 (the primary volume descriptor): 88 bytes from sector offset 1058 on, where the dump has text and mkpsxiso writes zeros.
- **Open bugs:** none.
- **Waiting on the user (not blocking):**
  - Keyboard input in the emulator window (`tools/pcsx/`) is not tested: it needs window focus. `--selfcheck` proves pad input only.
  - D8: is the Otakara Disc wanted, including its parts about the two other games? Going ahead with yes.
