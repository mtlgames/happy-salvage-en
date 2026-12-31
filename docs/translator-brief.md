# Translator brief - Happy Salvage (PlayStation, 2000)

You translate part of the Japanese script of Happy Salvage into English for a fan patch. It is a sunny South Seas
romantic comedy with salvage diving: student Wataru Nanami inherits a debt, a boat and a houseful of girls.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the
next. Do all translation yourself; do not dispatch subagents.
Read files over ~4 KB in parts (Read with offset/limit); a whole read of a big file comes back cut.

## Read first
1. `docs/style-reference.md` - voices, approved pairs, fixed phrases. Match them.
2. `docs/synopsis.md` - who is who, what is revealed when, which chapter your events belong to.
3. `build/terms_<batch>.txt` - binding glossary rows for this batch (rulings at the top of `glossary.md`).

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>box<TAB>limit<TAB>Japanese`. The limit is roughly how many letters fit. `{br}` is a line break of the
Japanese window: read across it. Lines starting `# ` are context, never translated: event numbers, the writers' own
scene and branch notes, and lines translated elsewhere. Neighbouring lines can belong to different branches.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Never put `{br}` in dialogue: the build wraps the text. ASCII only,
plus the ü in Müller: straight quotes, `...`, `--`, `~`.
- JP in 「...」 -> "..." around the whole English line; （...） -> (...); 『...』 -> '...'. Quotes inside a quoted line are '...'.
- Two quoted parts in one JP line stay in one English line.

## Fit
A dialogue window holds 3 lines of about 33 letters (192 pixels). Books (`treasure`, `description`) hold 5 lines of 35, a
choice 1 line of 35. Aim under the limit. When a line is too long, tighten the phrasing and keep the information.

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK.
Dry-run a line with `python -X utf8 tools/batches.py fit '"Your text"' --box dialogue`.

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Jokes must
  still land; no translator notes.
- Keep the speaker audible: turn the JP markers into the English device of the style table, in every line that has them.
- Natural spoken English. No calques: "It can't be helped", "As expected of", "I'll do my best!" only where a native
  speaker would say so. `…` marks hesitation: keep it where it carries feeling, not after every phrase.
- Names and terms exactly as in the glossary. Never abbreviate. If a line can't fit without losing meaning, keep the
  meaning and report `LONG: id`.
- Honorifics stay on names: Wataru-chan, Wataru-san, Nanami-kun, Sheila-sama, Wataru-dono, Rosidy-sensei. Other titles
  become English (see the glossary rulings).
- Choices are what the player says or does: short, no final period, the same words when the same choice repeats.
- Sound effects and grunts become English ones (ドカーン -> KABOOM!, ぎくっ -> Urk!, きゃあ -> Eek!).
- Match the tone, humor, romance and suggestiveness of the JP faithfully (D14): neither tone it down nor heighten it.
- Source typos: translate what was meant.
- Townsfolk and gods-and-legends text: plain folksy speech; riddles and inscriptions keep exact, repeatable wording.

## Consistency
Never edit `glossary.md`. For a recurring name or term not in it, pick a form, use it consistently, and report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
