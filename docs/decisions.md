# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D3 and D5-D7 come from the owner's harness prompt; D4 is the skill's default; D8 was made by the agent and is the
owner's to overrule.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-29 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first) |
| D2 | 2026-12-29 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons |
| D3 | 2026-12-29 | Credits | stay Japanese, translate | English |
| D4 | 2026-12-29 | Abbreviations | engine work first (default), abbreviate | Engine work first; abbreviate only as a flagged last resort |
| D5 | 2026-12-29 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards); the original Japanese logo stays only if it has no official English version |
| D6 | 2026-12-29 | Specs and plans | need approval, pre-approved | Pre-approved, every checkpoint included |
| D7 | 2026-12-29 | Review agent for independent reviews | claude, codex, opencode, antigravity | `codex` through the skill's `review_agent.py` |
| D8 | 2026-12-29 | Otakara Disc (second dump in `rom/`, a promo disc for three MediaWorks games) | game disc only, Happy Salvage part only, all of it | All of it: the owner supplied the dump, and leaving text in Japanese is the owner's call. Phase 1 sizes the work |
| D9 | 2026-12-29 | Staff and cast names in the ending movie have no published English list | leave Japanese, romanise | Agent default, owner may overrule: romanised per D2; readings of about 20 names are best guesses (東義人, 善方尚人, 覚張真弓, 啓乕宏之, 佐藤勇, 灰鰤寺之殿 ..) |
| D10 | 2026-12-29 | Movies with Japanese text (`LAST` 72 MB, `HAPPY1` 11 MB, `HAPPY2` 65 MB) | leave, subtitle all, subtitle within the patch's carry limit | Agent default, owner may overrule: English is written and drawn for all three; phase 7 re-encodes only the changed blocks and keeps each patch under `patchaudit.py`'s 16 MB. If `HAPPY2` can't fit, it stays Japanese with its text in the README until the owner raises the limit |
| D11 | 2026-12-29 | Sister Princess cards: lines where a teenage sister speaks romantically to her brother | literal, softened | Replaced by D14. Earlier agent default softened 咲耶's cards ("outing" for デート, "nice pair", "how grown-up she is") |
| D12 | 2026-12-29 | Item, creature and label names that are too long for today's cells | shorten, keep in full | From D4: the script holds the full name; `docs/wide.tsv` lists each one with its exact shortfall, and phase 7 relocates the string or widens the window, then drops the row. The file must be empty before a release |
| D13 | 2026-12-29 | Two lines where Wataru finds Elissa sexy or thinks she wants to show him her swimsuit (15533:9, 15542:9) | literal, mild | Replaced by D14. Earlier agent default kept them mild ("so grown-up"; "Does she mean her swimsuit?") |
| D14 | 2026-12-31 | Softening / toning down romantic, suggestive, or blunt Japanese lines (Ruly, Elissa, Marina, Ranai, Sister Princess, etc.) | faithful, softened | Faithful translation (owner ruling): revert every decision to tone down, sanitize, or substitute milder words; replaces D11, D13, and the `glossary.md` / `tools/story_review.py` innocence rulings |
