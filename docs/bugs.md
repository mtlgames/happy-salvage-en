# Bugs

Tick `- [x] (fixed in <build>)` once re-checked from the cited state.

## 2026-12-31 playtest - happy_en.cue sha1 41f63e412c02 / otakara_en.cue
Five agent playtest sessions covered both release-candidate discs:
- `pt1_prologue` (44 turns): Disc 1 cold boot, memory card prompts, Title Menu, Options, Extras, New Game, Prologue, Halquin Town hub, airfield reunion with Marina — 0 issues.
- `pt2_otakara` (45 turns): Disc 2 cold boot, Sister Princess (menu, gallery, character profiles), Yuukyuu Kumikyoku (menu, intro, profile, Voice Player, Breakout minigame), Happy Salvage (commercial subtitles, merchandise screen) — 0 issues.
- `pt3_shops` + `pt3_books_save` (34 turns): Thomas's shop (Buy/Sell/quantity/exit), Treasure Book, Sea Life Book, in-game menu, Memory Card save & overwrite — 0 issues.
- `pt4_dive` + `pt4_choices` (36 turns): Underwater salvage dive, all 8 Tool Ring slots, cutting Wakame, Surface prompt, Salvaged overlay, Salvage Results, University Library magazine choices — 0 issues.
- `pt5_load_hub` + `pt5_ending` (37 turns): Cold-boot Continue with `work/saves/test_rich.mcd`, Status pages 1–3, Town Hub exploration, Marina's ending & anime ending movie — 1 item investigated below (verified original game behaviour).

Evidence: `work/playtest/pt5_load_hub-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`; original-ROM replay in `work/qa/repro_pt5_jp/final.png`.

- [x] (waived: original game behaviour, verified on `rom/Happy Salvage (Japan).cue` in `work/qa/repro_pt5_jp/final.png`) step 0008-0020 - blocker - Load Slot 1 / Status Page 1/3 - Loading Slot 1 from `work/saves/test_rich.mcd` (displayed as `Newbie / Funds 9999999 F$ / PlayTime 0:00:05` at step `0008`) instead launches the Day 1 New Game prologue (`0010`–`0017`) and resets Funds to `300 F$` and inventory to `Oxygen Tank x 3` on Status Page 1/3 (`0020`), with the `triangle` in-game menu locked during the opening airfield sequence (`0022`–`0023`). Replaying the identical route on the unmodified Japanese disc reproduces the exact same behaviour (`所持金 300 F$`, `酸素ボンベ 3個`): `test_rich.mcd` was derived from `base.mcd`, a pre-prologue save with story flags = 0, so loading it enters event `0010.TXT` which initializes Day 1 funds and inventory. Not a translation bug.
