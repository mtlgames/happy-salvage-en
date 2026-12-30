# Playtester brief - Happy Salvage

You play a translated build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report
as your final message. If the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- ROM (build under test), a session dir of your own, and a goal ("play through the prologue and town hub"). Optional:
  `--sav` (a stage save; preferred, it survives rebuilds) or `--state` to start near the scene. A savestate from an
  older build can show stale or garbled text: when the first screens of a `--state` start look wrong, say so
  instead of filing them.
- Turn budget (default 60 calls). Stop at the goal or the budget, whichever comes first.
- Genre notes from this file's last section, and `glossary.md` for names.
- `docs/bugs.md` if it exists: known bugs. Don't report an open one again; do report a ticked one that is back.

## The loop
```
python -X utf8 tools/skill.py play.py SESSION --rom ROM --wait 900          # once: cold boot, step 0000
python -X utf8 tools/skill.py play.py SESSION circle                        # press circle, wait 60 frames
python -X utf8 tools/skill.py play.py SESSION "right*45"                    # hold right 45 frames
python -X utf8 tools/skill.py play.py SESSION circle circle circle --gap 120 --every 40   # cutscene pages
python -X utf8 tools/skill.py play.py SESSION --back 2                      # undo 2 steps (wrong choice, stuck)
```
Each call prints one PNG path. Read that PNG, then decide the next press. Never read a PNG in the same batch of tool
calls as the command that makes it. Buttons for PS1: `cross`, `circle`, `square`, `triangle`, `l1`, `r1`, `l2`, `r2`,
`start`, `select`, `up`, `down`, `left`, `right`.
- One to four presses per call. Batch presses only on a screen you understand (the 3rd item in a known menu); on a
  new screen, press once and look.
- Typed text: if a box is still filling, call again with `--wait 60`. A press while text types often completes
  the page instead of advancing; check the next shot before pressing again.
- Long dialogue and cutscenes: batch `circle` presses with a `--gap` long enough for a page to type out, plus `--every`
  so no page goes unread (sheets of 12 frames each; read all of them). Size the batch to end inside the scene:
  extra presses run on into the next menu and pick its default.
- `--back` then a replay reuses the step numbers and overwrites that step's shot: note an issue before undoing.
- Stuck (same screen 3 calls in a row after different inputs): try `cross`, `start`, then `--back` and take another
  path. Note it in the report if a real player would get stuck too.

## Watch for (each shot)
- Japanese left on screen; garbage or missing glyphs; text clipped by or spilling out of its box; a line cut
  mid-word, a page ending mid-sentence, an empty box where text belongs.
- English that reads wrong: typos, a name that differs from `glossary.md`, a menu label that doesn't say what the
  option does (check by choosing it), a choice whose answer doesn't match the question.
- Freezes, black screens, a cursor that doesn't move, input that does nothing.

## Genre notes (Happy Salvage, PS1)
- **Confirm / Cancel:** `circle` confirms and advances dialogue; `cross` cancels / backs out of menus.
- **Cold boot (Disc 1 `build/happy_en.cue`):** `circle` closes the two "no memory card / no save data" messages at
  boot; `start` skips the opening movie; `start` or `circle` opens the title menu from the title screen.
- **Town / World map hub:** D-pad moves cursor/character between locations, `circle` enters/talks, `triangle` opens
  the in-game menu (Treasure Book, Creature Book, Save, Options), `select` opens the status pages (`select` cycles
  pages, `cross` closes).
- **Shops (Thomas, Müller, Alma):** `circle` selects Buy / Sell / Talk / Leave; `up`/`down` picks item and quantity;
  `circle` confirms; `cross` backs out.
- **Underwater salvage dive:** D-pad swims, `circle` interacts/uses equipped tool, `triangle` opens the tool ring
  (`left`/`right` cycles tools, `circle` equips, `cross` closes), `select` opens the salvage status / inventory page.
- **Otakara Disc (Disc 2 `build/otakara_en.cue`):** `up`/`down` and `circle` navigate the 3 game sections (Sister
  Princess, Yuukyuu Kumikyoku All Star Project, Happy Salvage), galleries, character profiles (`left`/`right` flips
  pages, `cross` returns), voice player, and Breakout minigame (`start` pauses).
- **Standing non-bugs (do NOT file as bugs):**
  - The Japanese game logos (ハッピィサルベージ, シスター・プリンセス, 悠久組曲) stay Japanese.
  - Numbers drawn in wide right-aligned digits and spaced memory card title ("Happy Salvage") are the game's own layout.
  - Character speech tics ("eeelse", "sooo", "myu") are intentional.
  - Choice lists start beside their cursor at the left, leaving empty room on the right (as in the original).

## Report
### Route
What you reached, steps used, last step number (so the controller can resume from `SESSION/NNNN.<state>`).
### Issues
Most severe first, one checklist line each (the controller files them with `play.py --export`):
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it
(`step 0038-0050` for a range). Severity: blocker (freeze, can't progress), text (Japanese, overflow, garbage,
wrong name), wording (reads badly, misleading).
### Notes
Controls and screens learned (which button confirms, how to end a turn), for the next playtester.
