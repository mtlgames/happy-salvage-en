# Visual-QA reviewer brief - Happy Salvage

You review contact sheets from the English build's QA tour (`tools/tour.py`) and give each one a verdict. Read-only: no
edits to the repo, no git, no subagents.

Each image is an EN|JP pair: the English build on the left, the original on the right, tile by tile in the same order.
Event sheets show one text box per tile, menu sheets whole screens.

## Judge
An `issue` is any of:
- Japanese still visible on the English side, in text or drawn into a picture;
- text overflowing a box, clipped by a frame, or running off screen;
- text or a label placed differently from the original where that looks wrong: off-centre where the original centres,
  ragged where the original lines up, a number out of its column, two labels touching;
- garbage tiles, wrong or missing glyphs, a stray pixel or strike across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line that a different break
  would avoid;
- an empty box where the original has text;
- a cursor or icon covering a letter; two choices joined on one line; text left over from the previous screen; Japanese
  pixels left beside English;
- a picture's English that is hard to read at the size shown;
- the wrong speaker's portrait for a line, or an English line that plainly does not say what the Japanese tile says;
- a name that differs from `glossary.md`.

A defect that repeats across tiles or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor" or
"nit" is never a reason for `ok`: a systematic defect is the most important kind to report. Name the tile (row, column)
and quote its text.

Standing non-bugs, `ok`:
- anything the original's side shows too: a black or missing background, a message without a portrait (the tour plays
  every line of a script in order, so scenes from different branches follow each other);
- the title logo ハッピィサルベージ, also as the faint pattern behind the options and bonus menus: it stays Japanese;
- numbers in wide digits with a gap between them, right-aligned: the game's own number cells;
- map scenes show every name plate at once, so plates may cover each other; in play only one shows at a time. The small
  capitals on two-line plates are meant: the plate has no room for two lines of the normal font;
- an empty button in the bonus menu, voice or gallery screens: locked until the game is finished;
- Otakara Disc: the logos シスター・プリンセス and 悠久組曲, and Japanese inside a screenshot of another game: they stay;
- the old map's place names and the handwriting on the right-hand page of the book: English in the original;
- the font's comma is a dot with a one-pixel tail: read it as a comma where the sentence wants one;
- a choice list starts beside its cursor at the left, in a box of the original's size: room left over on the right is
  fine;
- repeated letters ("eeelse", "iiit", "maintenaaance") are a character's drawl, from ですぅ and the like;
- the nine labels under "Total by Type" on the status page are narrow: their cells are 24 px wide;
- a gull or the player's figure passing over a name plate; the see-through name at the top of a voice page;
- "Happy Salvage" in spaced capitals and letters is the memory card's own wide title text;
- "No. 141B, from Parkland Holiday" where the original repeats 141A: a misprint put right; and 990:8, 1416:8 ("what a figure") and 1101:12 ("missing him": the fiance is revealed later) are ruled wordings;
- per D14 (replacing D11 and D13), the Sister Princess cards and all script dialogue use faithful translations without softening;
- sparkles around a character's excited portrait (e.g., Ruly's) are part of the original portrait sprite;
- the Otakara Disc's two movies (o_hs_commercial, o_hs_making): the English already in the original ("In Island...",
  "Be Happy!", logos, KING RECORDS, REC) stays; video blocks and blur are in the original footage; a subtitle shows only
  while someone speaks, so the Japanese shot has none to compare with;
- the panel behind the three labels of the Otakara Disc's Happy Salvage menu.
