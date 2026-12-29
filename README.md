# Happy Salvage English translation

Unofficial English fan translation of **Happy Salvage** (ハッピィサルベージ; PlayStation, MediaWorks, 2000) and its
bonus Otakara Disc: the source text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| <Dialogue / story> | <Translated> |
| <Menus, items, skills, system messages> | <Translated> |
| <Title screen, logos, graphics with text> | <Translated / Left in Japanese> |
| <Name entry> | <Translated / Japanese kana only> |
| <Songs, voiced lines, credits roll> | <Left in Japanese> |

Known issues: <none known / see [Issues](../../issues)>.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/happy-salvage-en
cd happy-salvage-en
# copy your dumps of both discs (.cue + .bin, Redump names) to rom/
#   (file names and SHA-1s are in rom.sha1; the build refuses any other dump)
python -X utf8 tools/skill.py fetch_emu.py mkpsxiso --version v2.30
python -X utf8 tools/build.py                          # -> build/happy_en.cue, build/otakara_en.cue
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is MediaWorks' and is included only so
the translation can be checked against it. Happy Salvage is (c) 2000 Studio Comix, MediaWorks; this project is not
affiliated with them.
Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
