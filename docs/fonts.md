# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `tools/latin.py` | Drawn for Happy Salvage English in phase 5 | MIT, same as repo | yes | Proportional Latin text in the game renderer; map signs (`font=game`) | Original bitmap rows, 8 px capitals, 2 px descenders, 2–8 px advances |
| `fonts/Silkscreen-Regular.ttf` | github.com/google/fonts `ofl/silkscreen` | OFL 1.1 (`OFL-Silkscreen.txt`) | yes | Graphics text of 5 px capitals (long map signs, HUD) | none |
| `fonts/MPLUSRounded1c-Medium.ttf`, `-Bold.ttf`, `-ExtraBold.ttf` | github.com/google/fonts `ofl/mplusrounded1c` | OFL 1.1 (`OFL-MPLUSRounded1c.txt`) | yes | Graphics text: menus, cards, info pages | none |
| `fonts/PT_Serif-Web-Bold.ttf` | github.com/google/fonts `ofl/ptserif` | OFL 1.1 (`OFL-PTSerif.txt`) | yes | Graphics text: name plates, serif menus | none |
| `fonts/PT_Sans-Narrow-Web-Bold.ttf` | github.com/google/fonts `ofl/ptsansnarrow` | OFL 1.1 (`OFL-PTSansNarrow.txt`) | yes | Graphics text: narrow lines | none |
| `fonts/LuckiestGuy-Regular.ttf` | github.com/google/fonts `apache/luckiestguy` | Apache 2.0 (`LICENSE-LuckiestGuy.txt`) | yes | Graphics text: big name logos and headings | none |
| `fonts/PatrickHand-Regular.ttf` | github.com/google/fonts `ofl/patrickhand` | OFL 1.1 (`OFL-PatrickHand.txt`) | yes | Graphics text: writing in the sand | none |
