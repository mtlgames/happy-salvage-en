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
- `references/translation.md` Review. Codex suggestions restore romantic or suggestive readings of minor characters. Put the ruling in the glossary and still read every fix before applying it.
- `references/translation.md` Review. Short replies (そうですね, はい, そうなの?) get one stock English across batches and stop fitting the line before them ("It really is...", "Yes, sir" to a woman). List every such reply with the previous line once, after all batches are merged.
- `references/translation.md` Review. Extract story-pass fixes only after the whole pass has finished; a report still being written has no `===FIXES===` block and is skipped without a word.
- `references/translation.md` Voiced FMV. An `initial_prompt` with names helps faster-whisper on clear speech, but on faint speech it returns the prompt itself; listen again without it in windows of 8 to 10 s.
- `references/graphics.md` Edit and re-import. The Edit and Write tools drop a trailing tab, which shifts TSV columns. Keep a non-empty column last in the replaced text.
- `references/translation.md` Review. `batches.py fix` also changes lines with the same Japanese that still copy the old English, without listing them. When a fix is right for one copy only, diff the script afterwards.
- `references/translation.md` Review. A phase check that only lints passes with review findings still open: compare every Critical and Important finding with today's English (`tools/check_reviews.py` here).
- `references/translation.md` Review. Reviewers don't all use bullets: a findings parser that reads only `- ` lines skipped two whole reports. Fail on any line under Critical or Important that has no id.
- `references/translation.md` Review. `qa_gate.py` compares a story verdict's time with the chapter's, so copying an old report into a new verdict passes. Write the sha1 of the reviewed text into each report and compare that (`tools/story_review.py`).
- `references/translation.md` Review. Story chapters need the event's branch commands between the lines: without them a reviewer reads exclusive outcomes as one talk. The first run with them listed 34 Important findings in chapters that had all passed.
- `references/graphics.md` Edit and re-import. A font squeezed below its natural width falls apart once antialiasing is off. Use a smaller size at full width, or widen the box.
