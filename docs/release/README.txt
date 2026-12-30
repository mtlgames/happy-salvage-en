Happy Salvage (PS1) — English Translation Patch v{VERSION}
==========================================================

Unofficial English fan translation of Happy Salvage (ハッピィサルベージ,
SLPS-02821) and its bonus Otakara Disc (SLPS-02822) for PlayStation
(Studio Comix / MediaWorks, 2000).

No pre-patched ROMs or disc images are distributed. You need your own
clean Redump BIN/CUE dumps of the Japanese discs.

------------------------------------------------------------------------
FILES IN THIS ARCHIVE
------------------------------------------------------------------------
- Happy_Salvage_EN_v{VERSION}_Disc1.xdelta
    Patch for Disc 1: Happy Salvage (Japan).bin
- Happy_Salvage_EN_v{VERSION}_Disc2.xdelta
    Patch for Disc 2: Happy Salvage - Otakara Disc (Japan) (Track 1).bin
- README.txt
    This file.

------------------------------------------------------------------------
HOW TO PATCH
------------------------------------------------------------------------
Use xdelta3 (https://github.com/jmacd/xdelta) or Delta Patcher / xdelta UI.

Disc 1 (Happy Salvage):
  1. Apply Happy_Salvage_EN_v{VERSION}_Disc1.xdelta to:
       Happy Salvage (Japan).bin
     Output file: keep the same name (or update the FILE line in your .cue).
  2. Boot the .cue file from a cold boot in your PlayStation emulator.

Disc 2 (Otakara Disc):
  1. Apply Happy_Salvage_EN_v{VERSION}_Disc2.xdelta to:
       Happy Salvage - Otakara Disc (Japan) (Track 1).bin
  2. Keep the original (Track 2).bin (unchanged audio track) and original
     Happy Salvage - Otakara Disc (Japan).cue in the same folder.
  3. Boot the .cue file from a cold boot in your PlayStation emulator.

Command-line example:
  xdelta3 -d -s "Happy Salvage (Japan).bin" Happy_Salvage_EN_v{VERSION}_Disc1.xdelta "Happy Salvage (EN).bin"
  xdelta3 -d -s "Happy Salvage - Otakara Disc (Japan) (Track 1).bin" Happy_Salvage_EN_v{VERSION}_Disc2.xdelta "Happy Salvage - Otakara Disc (EN) (Track 1).bin"

------------------------------------------------------------------------
HASHES
------------------------------------------------------------------------
Base images (Redump):
{BASE}
Happy Salvage - Otakara Disc (Japan) (Track 2).bin (unchanged audio):
  33,908,784 bytes, CRC32 857EDDA8, SHA-1 28a06c34d53442f736fed283c086340d7c56321e

Patched images (v{VERSION}):
{PATCHED}

------------------------------------------------------------------------
TRANSLATION STATUS
------------------------------------------------------------------------
- Dialogue & story (Disc 1): Translated (15,333 script and EXE strings,
  proportional English font).
- Menus, items, encyclopedias, shops, save/load, system messages:
  Translated (memory card title in full-width Latin).
- Graphics with text (both discs): Translated (311 redrawn textures across
  both discs, including all Otakara Disc sections for Sister Princess,
  Yuukyuu Kumikyoku All Star Project, and Happy Salvage). Original
  Japanese title logos and screenshots of other games stay Japanese.
- Name entry: N/A (protagonist is fixed as Wataru Nanami).
- Movies & credits: Ending credits roll (LAST.STR) translated into English;
  Otakara Disc TV commercial (HAPPY1.STR) and live-action drama promo
  (HAPPY2.STR) translated and subtitled in English. Spoken Japanese voice
  acting and vocal songs remain in Japanese audio.

------------------------------------------------------------------------
NOTES & KNOWN ISSUES
------------------------------------------------------------------------
- Cold boot required: do not load savestates made on the Japanese disc.
  Memory card saves (.mcd) are compatible.
- Tested in: PCSX-Redux (with SCPH-5500 BIOS).
- Japanese honorifics (-san, -chan, -kun, Sensei) are kept, with names in
  Western order (given name first).
- About 20 staff names in the ending credits roll (LAST.STR) have no
  published English reading and use best-guess romanizations.
- Behind-the-scenes cast chatter in the Otakara Disc drama promo
  (HAPPY2.STR) was transcribed from faint audio and may have minor
  imperfections.
- Bug reports and corrections:
  https://github.com/mtlgames/happy-salvage-en/issues

------------------------------------------------------------------------
CREDITS & LICENCE
------------------------------------------------------------------------
Source & tools: https://github.com/mtlgames/happy-salvage-en (MIT)
Fonts: MIT / SIL OFL 1.1 / Apache 2.0 (see docs/fonts.md in the repo).
Happy Salvage is (c) 2000 Studio Comix, MediaWorks. Unofficial fan
translation; not affiliated with Studio Comix or MediaWorks. Do not
distribute pre-patched disc images.

Made with extensive AI assistance (Claude by Anthropic, Codex by OpenAI,
Gemini by Google).
