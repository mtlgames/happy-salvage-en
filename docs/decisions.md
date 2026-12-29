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
