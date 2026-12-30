# Happy Salvage English translation

Unofficial English fan translation of **Happy Salvage** (ハッピィサルベージ; PlayStation, Studio Comix / MediaWorks, 2000)
and its bonus **Otakara Disc** (SLPS-02821 / SLPS-02822): the source text, redrawn graphics, subtitled movies, and tools
that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dumps of the Japanese discs.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a memory
card save (`.mcd`) or savestate helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue & story (Disc 1) | Translated (15,333 script and executable strings, proportional English font) |
| Menus, items, encyclopedias, shops, system & save messages | Translated (memory card title in full-width Latin) |
| Graphics with text (both discs) | Translated (311 redrawn textures across 9 groups: menus, HUD, map signs, blueprints, sand CGs, bonus screens, and Otakara Disc Sister Princess / Yuukyuu Kumikyoku / Happy Salvage menus, buttons, and character profiles). Original Japanese title logos (`ハッピィサルベージ`, `シスター・プリンセス`, `悠久組曲`) and screenshots of other games stay Japanese. |
| Name entry | N/A (protagonist is fixed as Wataru Nanami) |
| Movies, voices & credits | Ending credits roll (`LAST.STR`) translated into English; Otakara Disc TV commercial (`HAPPY1.STR`) and live-action drama promo (`HAPPY2.STR`) translated and subtitled in English. Spoken Japanese voice acting (`HAPPY.XA`) and vocal songs remain in Japanese audio. |

## Base discs (Redump)

The patches apply to clean Redump BIN/CUE dumps of both Japanese discs (verified by `rom.sha1`):

- **Happy Salvage (Japan)** (`SLPS-02821`)
  - File: `Happy Salvage (Japan).bin` (single-track MODE2/2352)
  - Size: `742,773,360` bytes
  - CRC32: `E2E3BCB0`
  - MD5: `ad18a15a4ad292cb94b92cdf08a7ef5b`
  - SHA-1: `f8f26d6fcd1f42f28e700ace1984b14359d1113f`
- **Happy Salvage - Otakara Disc (Japan)** (`SLPS-02822`)
  - File (patched): `Happy Salvage - Otakara Disc (Japan) (Track 1).bin` (MODE2/2352)
    - Size: `235,345,824` bytes
    - CRC32: `66D9F5C2`
    - MD5: `48bb06c54840b19832873f49440dd88a`
    - SHA-1: `8bb6e0d4325c8b5be640353c71998c98b56b6c8e`
  - File (unchanged audio track — keep beside Track 1 with the original `.cue`): `Happy Salvage - Otakara Disc (Japan) (Track 2).bin`
    - Size: `33,908,784` bytes
    - CRC32: `857EDDA8`
    - MD5: `369ff3006396bbca8d9a1fb9cc125af9`
    - SHA-1: `28a06c34d53442f736fed283c086340d7c56321e`

## Playing notes & known issues

- **Cold boot required:** always start from a fresh boot of the patched disc (do not load savestates created on the
  Japanese disc). Memory card saves (`.mcd`) carry over cleanly.
- **Tested in:** PCSX-Redux (with Japanese SCPH-5500 BIOS).
- **Style choices:** Japanese honorifics (`-san`, `-chan`, `-kun`, `Sensei`) are kept, with character names in Western
  order (given name first). See `glossary.md` and `docs/decisions.md`.
- **Ending credits & drama promo:** about 20 staff names in the ending movie (`LAST.STR`) have no published English
  romanization and use best-guess readings; some faint behind-the-scenes speech in the Otakara Disc live-action promo
  (`HAPPY2.STR`) was transcribed by ear/machine and may benefit from native-speaker corrections. See
  [Issues](../../issues) to report any corrections.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `gfx/` | Graphics-text tables, styles, movie subtitle/credit scripts, and redrawn PNGs. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, redraw, lint, QA tour, release. |
| `tests/` | Unit test suite (ROM-dependent tests verify identity, extraction, saves, and build audits). |
| `docs/re/` | Reverse-engineering notes for both discs. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dumps of the Japanese discs.

```sh
git clone https://github.com/mtlgames/happy-salvage-en
cd happy-salvage-en
# copy your dumps of both discs (.cue + .bin, Redump names) to rom/
#   (file names and SHA-1s are in rom.sha1; the build refuses any other dump)
python -X utf8 tools/skill.py fetch_emu.py mkpsxiso --version v2.30
python -X utf8 tools/skill.py fetch_emu.py armips --version v0.11.0
python -X utf8 tools/build.py                          # -> build/happy_en.cue, build/otakara_en.cue
python -X utf8 tools/check.py                          # tests + fresh build + text/graphics/disc audit
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Credits & Licence

Tools and English translation: MIT. Fonts are MIT / OFL 1.1 / Apache 2.0 (see `docs/fonts.md`). The original Japanese
text in `script/` is Studio Comix / MediaWorks' and is included only so the translation can be checked against it.
Happy Salvage is (c) 2000 Studio Comix, MediaWorks; this project is unofficial and not affiliated with them.
Do not share pre-patched ROMs or disc images.

The translation was made with extensive AI assistance (Claude by Anthropic, Codex by OpenAI, Gemini by Google).
Corrections are very welcome.
