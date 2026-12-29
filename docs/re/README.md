# Reverse-engineering notes

One file per subsystem. Every finding is marked with how far it is proven:

- **verified** — proven by disassembly, byte-exact decompression/parsing, or emulator execution.
- **guess** — inferred from structure or patterns; verify before writing code that depends on it.

Addresses are for the dumps in `rom.sha1` (`SLPS-02821` = `happy`, `SLPS-02822` = `otakara`).

## Prior work

- **No earlier English or foreign-language fan translation patch exists** (web search across romhacking/wiki/community sources, 2026-12-29).
- **No comprehensive online walkthrough wiki** survives; the game has a two-part loop (town/romance adventure + underwater salvage simulation) with 8+ heroines, debt repayment ($1,000,000 F$), and underwater ruins.
- **Official English spellings embedded in game assets** (verified):
  - World map `T/B/999.TIM`: `Halquin` (ハルクイン), `Parkland` (パークランド), `Mallaha`, `Lackport`, `Grandburg`, `Micellia`, `Jaspar`.
  - Tool HUD `UMIJYOU.TP3/PRETO.TIM`: `Knife`, `Hammer`, `Shovel`, `Aquagun` (水中銃), `Drill`, `Motor`, `Radar` (探知機), `Other`.
  - `SLPS_028.21` script variable names (`0x800129EC..0x80012A34`): `$WATARU`, `$MARINA`, `$RANAI`, `$MIRANDA`, `$ROSIDY`, `$ELISSA`, `$RULY`, `$ARUMA`, `$PANASHE`.

## Index

| File | Covers | State |
|---|---|---|
| [happy-overview.md](happy-overview.md) | Disc 1 (`SLPS-02821`) EXE header, RAM map, free-space candidates, archives, movies, debug-tool hooks | verified (free RAM guessed, prove in phase 5) |
| [happy-text.md](happy-text.md) | Disc 1 encoding, `KANJI.OUT` font, renderer, control codes, `EVENT.OUT` format & index, EXE string ranges | verified |
| [english.md](english.md) | English renderer, compiled file locations, marker tests, screen widths and exceptions | verified on the marker build |
| [otakara.md](otakara.md) | Disc 2 (`SLPS-02822`) EXE header, `NFP5.0`/`PAK` archives, PackBits RLE, dead text engine, D8 scope sizing | verified |
| [graphics.md](graphics.md) | Complete graphics-text survey for both discs (UI TIMs, maps, blueprints, CGs, Otakara menus & profiles, STRs) | verified |
