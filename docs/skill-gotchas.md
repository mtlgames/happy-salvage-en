# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- `references/platform-ps1.md` §Disc rebuild: mkpsxiso 2.30 writes zeros where the Otakara Disc's primary volume descriptor (sector 16) has text from raw sector offset 1058 on, so an otherwise identical rebuild differs in that one sector.
- `references/platform-ps1.md` §Disc rebuild: for a Redump disc split into tracks, mkpsxiso writes one .bin; compare it with the tracks joined, not with track 1.
- SKILL.md (Step 0.3): the PCSX-Redux window can't be proven to take keyboard input by an unattended agent (it needs focus); `emu.py --selfcheck` proves pad input only.
