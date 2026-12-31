# Exports leave out empty tracks and muted clips

**Status: agreed by the owner, 2026-12-30, with the recommended answer to all three questions.** Reviewed by a fresh session on 2026-12-31, and the owner agreed the recommended answer to all nine cases it found. Not built: that waits for the owner's word.

It joins two roadmap items, planned together at the owner's request (2026-12-30): **Range exports leave out empty tracks**, and **Muted clips in a whole export** from Small behaviour changes. The other small behaviour changes aren't part of this.

## What changes

- **Exporting ranges:** a track with nothing of its own in the exported ranges is left out. Today it's written as an empty track, sometimes with just a program change.
- **Exporting the whole workspace:** muted clips are ignored fully. They no longer lengthen the file, and a track with only muted clips is left out.
- **Nothing to write:** no file is made, and the status bar says so.

## Answered by the owner (2026-12-30)

**Q1. A track is left out whenever the file would hold nothing of its own: one rule everywhere.** The earlier decisions covered ranges, and tracks with only muted clips. This adds three cases that give an empty track today:
  - a whole export, where a track's clips are trimmed so that nothing is left but settings from before the trim. **Save This Track** is already greyed for this;
  - **Trim silence**, where a track's only marker or controller is outside the part that Trim keeps (tried with a marker, not with a controller). With **keep positions**, Trim doesn't cut events, so that marker is still written and its track stays;
  - a whole export of a chord track set to **Both** with only X in it, which gives an empty "(notes)" track.

**Q2. Separate files: the file count and the name are fixed too.**
  - The panel counts only the files that will be written, not every range.
  - When only one of several ranges writes a file, it's named after the range it holds, not after all of them ("Range 1 + Range 2.mid").

**Q3. The selected range's line ("2 of 4 tracks") counts only tracks with something in the range.** It counts ticked tracks today. This matches the export line below it, and keeps the README true.

## Answered after the review (2026-12-31)

**R1. In a range, settings exactly at its start don't count.** Otherwise a range from bar 1 keeps a track that has only its opening program change there. Settings are the ones that are also carried in from before: program, controllers, pitch bend and key signature. Later ones still count, so opening settings slightly after the start keep the track. One track in the orchestral Cubase sample has them half a beat in. Whole exports don't change. This narrows D1, below.
  - *My reading:* the start is that of the part exported, after Trim. The rule covers **Save Track Ranges** too, so that item is greyed in a few more cases than now.

**R2. Every way out checks for no files after building, and says "Nothing to export".** The quick test for an arrow can say yes when nothing gets written: a range whose only note has no length, with Trim on, or whose only lyric is a held-word mark that isn't written. The quick test also ignores lyrics that won't be written. An arrow may stay lit in the rare zero-length note case.

**R3. A chord track set to Both counts as one track,** and is named as one. It counts if either half is written.

**R4. Only written tracks set the length of a whole export,** plus later tempo changes. An unmuted clip with nothing in it no longer lengthens the file. The final X on a chord track uses the same length.

**R5. Muted clips are ignored for the song title and MIDI resolution in range exports too.**

**R6. "2 of 4 tracks" counts after Trim,** so it matches the file.

**R7. With Trim on, a range that Trim removes from a joined file isn't counted or named.** With Trim off it stays in both, because its silence is in the file.

**R8. Separate files may no longer line up when dropped back End to End,** which joins tracks by position. Accepted, with a line in the README. Dropping the files one at a time onto a matching track goes by name.

**R9. The "isn't a chord" message counts only names on tracks that were written.**

## Agreed during the build (2026-12-31)

**R10. An instrument name or MIDI port doesn't count as content anywhere.** Agreed by the owner, 2026-12-31: "Ignore both everywhere." MIDI files exported from Reason have both at bar 1 on every track, so they kept every track in a range from bar 1. `SelfDef000(14).mid` sent 12 of 12 tracks for bars 1 to 4, and now sends 5.
  - It covers every range mode and whole exports, with Trim on or off, at any position. The arrows and save items follow it, so a track with only these two can't be saved on its own.
  - A track written for another reason keeps both in the file, as before.
  - Only these two kinds. Other names and markings still count.

## Decided earlier by the owner

The old plan is `git show 8081677:docs/plans/0.6.0/range-export-empty-tracks.md`, "Decided by the owner (2026-12-09)". Its build, `a72160d`, passed the owner's testing (roadmap).

| Decision | Source | Still stands? |
|---|---|---|
| A track in a range counts if it has notes, block chords, controllers, text, lyrics, markers or other events there. Settings carried in from before don't count. | Old plan, D1 | Yes, narrowed by R1 |
| The two tracks from a chord track set to **Both** are judged separately | Old plan, D2 | Yes |
| A chord held from before the range counts | Old plan, D2 | Yes |
| A range with only silence or an X doesn't count | Chord track plan, agreed 27 Dec (`git show 42dae0b:docs/plans/0.6.0/chord-track.md`, line 165) | Yes. It was agreed for **Save Track Ranges**; using it for every range export is my reading. It replaces D2's wording and the old test step that kept the names over an X. |
| Whole exports are unchanged | Old plan, D3 | **No.** Replaced by the next row. |
| Whole exports ignore muted clips fully, including for length, and leave out a track with only muted clips | Roadmap, agreed 2026-12-12 | Yes |
| If nothing is left, no file is written and the status bar says "Nothing to export" | Old plan, D4 | Yes. Using it for whole exports is my reading. |
| The export panel counts the tracks that will be written | Old plan, D5 | Yes. It was agreed for ranges; using it for whole exports is my reading. |
| The song title comes only from the tracks written | Old plan, 2026-12-09 | Yes |
| A range's arrow is greyed when it has nothing to export, and its tooltip says why | Old plan, 2026-12-09 | Yes |

## What each operation does

From the tables in [APP.md](../APP.md). Operations not listed don't change: they alter what is in the workspace, and the export then follows the rules above.

| Operation | With this change |
|---|---|
| **Mute clip** | In a whole export it no longer counts towards the length. If it was the track's last sounding clip, the track is left out. In every export, the clip's file no longer affects the song title or the MIDI resolution (R5). |
| **Trim, split, move, copy** | Can leave a track with nothing in a range, which leaves it out. For whole exports, see Q1. |
| **Mute, solo, lock, tick a track in a range** | Unchanged: they choose the tracks first, and this then drops the empty ones. |
| **Export whole** | The length ends at the last unmuted clip of the tracks written (R4). Tempo changes after that are still written. |
| **Rebase & concatenate, keep positions** | A track is written once if any of its ranges has something. A range where no track has anything keeps its length as silence, as now, unless **Trim silence** is on. See R7. |
| **Separate files** | Each file is judged alone. A range with nothing writes no file. See Q2 and R8. |
| **Trim silence** | Which part is kept doesn't change, except that a range holding only settings at its start now has nothing, so it's removed. See Q1, R1 and R7. |
| **Save MIDI, Drag MIDI out** | Both follow the rules. With nothing to write, both say so and make no file. |
| **A range's arrow** | Greyed when no ticked track has anything in the range. The tooltip has its own wording for a range with ticked tracks but nothing in them. |
| **Save This Track, a track's arrow** | Already greyed when the track has nothing. A muted last clip no longer lengthens the file. |
| **Save Track Ranges** | Which ranges it looks at doesn't change. A range holding only settings at its start no longer counts (R1). With **Both**, an empty half is left out. |
| **Chord tracks** | Each half of **Both** is judged alone, and the pair counts as one track (R3). This closes the known gap in APP.md. |
| **Simplify CC data, Omnivocal lyrics, export channel** | Unchanged. None of them decides whether a track counts, except that a lyric that isn't written doesn't count. |
| **Mirror mode** | Exports follow the same rules. Mirroring itself doesn't change. |
| **Undo, save and reopen** | Nothing new is stored. |
| **Suggested file name** | A whole export that comes down to one track is named after that track. |

## How to build it

1. **One test, in `core/export_smf.py`, used by the export and the panel.** Judge a track on what is actually written in each mode, not on the trimmed span: with keep positions, Trim leaves events outside the span in the file.
   - `has_own_events` is nearly the test needed, but not on its own. With Trim, a lyric exactly at the end is written, yet `has_own_events` says there's nothing there (tried). Using it alone would lose that lyric. It also needs R1 for ranges, and has to ignore lyrics that won't be written (R2).
   - The old build's code can't be reused, as it handles chord tracks the old way.
2. **Whole exports:** drop muted clips before anything is worked out. `_block_clip` must also stop counting them in its length. If it doesn't, a **Both** export gets an extra X (seen in a trial). The length, including the one for the final X, comes from the written tracks only (R4).
3. **`_build_exports`:** leave out a file with no tracks. Pass only the written tracks to `_serialize`, so the song title follows them. In ranges too, leave muted clips out of the title and resolution (R5).
4. **`ui/`:** the panel's counts, the drag tile, **Save MIDI**, the range arrow and its tooltip. **Save MIDI** stays clickable when tracks are ticked but empty, so it can say why nothing was saved, as in the old build.
   - After building, **Save MIDI**, the drag tile, both arrows, **Save This Track** and **Save Track Ranges** all check for no files (R2). In the review's trial, both arrows failed with an `IndexError`, and the two save commands it tried asked for a name for "0 MIDI files".
   - "Check the track and range toggles" is misleading when tracks are ticked but empty, so that case needs its own wording.
   - The drag tile stays live in that case, like **Save MIDI** (my reading).
   - The timeline asks about each arrow every time it repaints. On our largest Cubase sample (25 tracks) `has_own_events` took 0.1 ms for all tracks, against 4 to 7 ms for building the events. Use it for the arrow. Trim makes no difference there, apart from the rare case in R2.
5. **`scripts/compare_project_exports.py`** (line 98) takes the first file without checking. Make it say so when there is none.

## Tests

A throwaway version of the rule, including the answer to Q1, was run against the full suite: 58 of 1,867 tests failed, and all pass without it. Nothing in the repository was changed.

| Tests | Failures | Why |
|---|---|---|
| `test_export.py`, `test_clip_trims.py` | 29 | They expect an empty track or file |
| `test_chord_export.py`, names and notes agree | 19 | The three looked at: two expect both chord tracks in every file, and one is the extra X above |
| `test_export_assembly.py` | 5 | The four looked at expect a file for an empty range |
| `test_session.py` and the version 6 session in `test_chord_export.py` | 3 | Saved reference exports hold empty tracks. Whole exports are identical. |
| `test_import_reason.py` | 2 | The test's own project has nothing to export, and it expects a file. Skipped where the Reason songs are missing. |

The build session lists every changed expectation for the owner, and keeps what each test was checking.

**New tests:** each row of the tables above; the Trim lyric; a muted clip after the last sounding one, with each chord export choice; nothing to export, for each way out; each of R1 to R9; Trim with each range mode; and a random test that no written track is empty and that the panel's counts match the files.

## Not known yet

- **How Cubase and Reason take the new files.** The old build passed the owner's testing, but this is new code, so it's a manual check.
- **The panel's speed with Trim on, on a large project.** Not measured. The build session measures it while a range is dragged, and while a clip is dragged or trimmed.
- **How many tests R1 to R9 change.** The 58 above were counted before the review.

## Not part of this

**A fault that exists today,** found in the review: with **Omnivocal lyrics** and Trim both on, a held-word mark that isn't written can make Trim cut the range to nothing, which loses another track's controllers. It needs its own decision. The build session doesn't fix it.

## Documents, on the feature branch

- **README:** the lines on tracks left out of ranges, the range arrow, and "2 of 4 tracks"; and a new line on separate files dropped back **End to End** (R8).
- **APP.md:** **Mute clip**, **Export whole**, **Export ranges**, **Trim silence**, **Drag out**, the rules table, **Save Track Ranges**, and the chord track known gap. "Text outside it is dropped" is wrong for keep positions (tried in the review), so correct it.
- **`export_smf.py`:** the notes at the top.
- **Roadmap:** remove both items, and the two faults in Q2.
- **Test checklist:** a section under **Being tested now**.

## Manual checks

- [ ] A range where one track has notes and another doesn't, dragged into **Cubase** and **Reason**: only the first track arrives.
- [ ] A range over a track with only controllers: the track arrives.
- [ ] A whole export with a muted clip last, and a track with only muted clips: the file ends at the last sounding clip, and that track is missing.
- [ ] A range with nothing in it: its arrow is greyed and the tooltip says why.
- [ ] A range from bar 1, over a track whose notes start later: that track doesn't arrive.
- [ ] A chord track set to **Both**, with only X in the range: neither of its tracks arrives.
- [ ] Separate files where only one range has anything: one file, named after that range, and the panel says 1.
- [ ] **Save MIDI** with tracks ticked but nothing to write: no file dialog, and the status bar says why.

## Next step

When the owner says to build, a separate session builds it on `feature/export-empty-tracks`, from `release/0.6.0`. Recommended model: Opus. The change is small, but it sits in the code behind every export, and Trim and chord tracks make it easy to get subtly wrong.
