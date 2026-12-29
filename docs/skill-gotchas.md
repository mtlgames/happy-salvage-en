# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- `references/pipeline.md` §Extract. Happy Salvage's SET_CHARA takes either a TIM stem or dialogue. Filtering by opcode alone drops a punctuation-only line. The item table also starts with a blank record and the first nonzero byte after a name can follow a zero-valued stat.
- `references/platform-ps1.md` §Disc rebuild: mkpsxiso 2.30 zeroes 8 application bytes at raw offsets 1058–1065 of Otakara sector 16, changing 80 EDC/ECC bytes too. Restore the original sector only if all other header and user bytes match.
- `references/pipeline.md` §Identity build: Happy Salvage .P archives retain nonzero 4-byte alignment padding, and 21 raw JYOU1.TP0 entries share a filename with nested archives.
- `references/platform-ps1.md` §Disc rebuild: for a Redump disc split into tracks, mkpsxiso writes one .bin; compare it with the tracks joined, not with track 1.
- SKILL.md (Step 0.3): the PCSX-Redux window can't be proven to take keyboard input by an unattended agent (it needs focus); `emu.py --selfcheck` proves pad input only.
- `references/platform-ps1.md` Disc rebuild. Happy Salvage uses an EXE sector table even for named file reads. A correct ISO directory and font bytes still gave a black screen until all later sector pointers and the end sentinel were rebased.
- `references/platform-ps1.md` Text. A blank-filled SJIS name buffer can expose a stray 0x40 newline after an odd-length English name. Write the NUL explicitly. Check for overlapping sprintf arguments before putting marker IDs before %s.
- `references/emulator-qa.md` Debug tool. A high-rank status warp also needs nonzero dives. The game divides by that counter. A forced rank of nine on a fresh save triggered a MIPS break.
