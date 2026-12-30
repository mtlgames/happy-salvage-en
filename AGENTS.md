# Happy Salvage (PS1) English translation

Skill: translate-retro-game; `python tools/skill.py` prints its folder, `python -X utf8 tools/skill.py SCRIPT ARGS` runs one of its scripts from the repo root. Read its SKILL.md before ROM, text or QA work; never paste a `plugins/cache/` path.

Two discs: `happy` (the game, SLPS-02821) and `otakara` (Otakara Disc, SLPS-02822: MediaWorks promo disc for Sister Princess, Yuukyuu Kumikyoku and Happy Salvage).

## Commands (run from repo root)
- Build:    `python -X utf8 tools/build.py [happy|otakara]`  -> build/happy_en.cue, build/otakara_en.cue + .bin (checks the dumps against `rom.sha1` first)
- Check:    `python -X utf8 tools/check.py`  (= `check_insert.py`: tests, fresh build, translation and built-file checks, ~3 min; the pre-commit hook runs this)
- Smoke:    `python -X utf8 tools/smoke.py [happy|otakara]`  (cold boot of the built discs to the title screen)
- States:   `python -X utf8 tools/skill.py scene_states.py regen tools/debug/scenes.tsv --rom build/happy_en.cue --warp tools/debug/warp.lua --out work/states/happy --jobs 4 --debugger --var GOD=1` (`scenes_otakara.tsv` + `warp_otakara.lua` for `otakara`)
- Viewer:   `python -X utf8 tools/debug/viewer.py --rom build/happy_en.cue --out work/qa/viewer --ids 10:0,exe:80011710,item:1 --sheet`  (English build's strings; `--original` for the Japanese)
- Tour:     `python -X utf8 tools/tour.py [SCENE..] [--jp] [--jobs 6]`  (both discs, every event line and menu -> `work/qa/tour`, `--jp` the original beside it; only scenes whose text, pictures or scripts changed run again; scenes: `tools/debug/tour.tsv`)
- Coverage: `python -X utf8 tools/skill.py textcover.py work/qa/tour work/qa/strings.tsv --waive docs/text_unshown.tsv` and `python -X utf8 tools/gfxcover.py`  (every string and redrawn picture was on screen)
- Verdicts: `qa_gate.py init` and `todo` on `work/qa/tour`, then `vqa.py codex CHUNK.. --verdicts work/qa/verdicts --jp work/qa/tour_jp`
- Saves:    `python -X utf8 tools/debug/save.py edit work/saves/base.mcd DST.mcd --money 9999999 --all-items 99 --all-encyclopedia`
- Release:  `python -X utf8 tools/release.py --version X.Y` (written in phase 9; patch + verify; never publish without the user)
- Clean:    `python -X utf8 tools/skill.py clean.py` (published projects: lists rebuildable/downloadable files; `--yes` deletes)
- Clone setup: `git config core.hooksPath tools/hooks`

## Paths
- Original discs: `rom/` (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Unpacked: `work/happy/tree/`, `work/otakara/tree/`, each with its `layout.xml`; never edit them.
- Tools, gitignored, version and URL in each `SOURCE.txt`; refetch with `tools/skill.py fetch_emu.py NAME`: `tools/pcsx/` (PCSX-Redux QA fork qa-3), `tools/bios/scph5500.bin` (`psx-bios`), `tools/mkpsxiso/` (v2.30), `tools/armips/` (v0.11.0), `tools/xdelta3/` (v3.1.0).
- Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/`. Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the plugin's `translate-retro-game:<type>` agents (translator, reviewer, visual-qa, playtester, graphics), never general-purpose. Independent reviews: `review_agent.py` with the agent in D7.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Input: circle confirms. On `happy`, circle closes the two "no save data" messages at boot, start skips the opening movie.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
