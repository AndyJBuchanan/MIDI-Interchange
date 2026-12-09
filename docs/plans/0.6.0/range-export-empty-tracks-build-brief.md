# Build brief: range exports leave out tracks with nothing in the range

Status: **brief awaiting the owner's approval of the model below (2026-12-09).** Plan (the authority): [range-export-empty-tracks.md](range-export-empty-tracks.md), agreed 2026-12-09. Branch: `feature/chord-track` (owner's decision). Do not start until the owner says to build.

## Recommended model: Opus 5.5 (`claude-opus-5-5`)

**Why.**
- The change is in the export core's edge rules (`core/export_smf.py`: `_segmented`, `_extract_clips`, the carried-state items, the Both-mode twin, the Separate loop). A mistake there does not crash: it silently drops a user's material from a file. That is the worst kind of error in this app and the hardest to see in review.
- The rule has several interacting cases that each need to be right at once: carried state versus own events, partial notes across the range start, chord-name carry for text-mode chord tracks, a track in two ranges, Rebase versus Preserve versus Separate, and the empty-range outcomes. The plan's D1 and D2 decisions are subtle to apply consistently.
- It also touches the UI in two places (the greyed range arrow, the track count) that must agree with what the core actually writes.
- A cheaper model would likely get the common case right (the new-bug file) and miss an edge, and the missed edge would pass a thin test.

**Why not the most capable model (Fable 5.2).** The plan is fully specified and the design questions are all closed, so the work is careful implementation and testing, not open-ended design. I do not think the extra cost is justified. If the owner prefers a second pair of eyes on the core change, review the finished diff with Fable rather than building with it.

**Why not Sonnet 5.5.** See the first point: the silent-loss risk is in subtle semantics, and the same case (Sonnet building a UI test) has already produced a flaky suite on this project. Sonnet would be reasonable for the two UI steps alone, but splitting one small change across two sessions costs more than it saves.

**Owner decides.** Say "Opus 5.5", another model, or ask me to explain further.

## Read first

`AGENTS.md`, the plan above, `docs/development/DEVELOPMENT.md` (project layout and conventions), and the module docstring of `core/export_smf.py`. Read `tests/test_range_exclusion.py`, `tests/test_range_drag_out.py` and `tests/test_export_assembly.py` before writing tests.

## What to build (only what the plan says)

1. **Core rule.** In range exports (Rebase, Preserve, Separate; Save MIDI with ranges; the main drag tile; the per-range drag-out), leave out an included track that has no content of its own in the range. Content: notes (including partial notes sounding across the range start), block chords, controllers, text, lyrics, markers and any other event inside the range. Not content: state carried in from before the range start (program change, controller values, key signature). Suggested test: carried-state items are the ones sorted at `(si, 0, seq)` in `_extract_clips`; everything else is content. The carried chord name of a chord track counts as content (plan D1, D2).
2. **Chord tracks.** Block mode: kept if a chord sounds in the range. Text mode: kept if it has its own events there or a carried chord. Both mode: the events track and the "(notes)" twin are each judged alone.
3. **A track in two ranges** is written once (Rebase, Preserve) with the content of whichever ranges give it content; left out only if none do. Separate files: each file judged on its own.
4. **Nothing at all.** If every included track is empty in a range, that range writes no file, and the status bar says "Nothing to export". In Rebase or Preserve, a range that is empty while another has content still lets the file be written with the other range's content. If no range has content, no file.
5. **The range header's drag-out arrow** is greyed, with a tooltip saying why, when the range has nothing to export (as it already is for a range with no tracks). Dragging a greyed arrow does nothing.
6. **The export panel's track count** counts the tracks actually written when ranges are in use.
7. **Unchanged:** whole-workspace export (including a track whose clips are all muted), muted or excluded tracks, track order, chord tracks first, names, channels, the tempo conductor and the file end, `core/mirror.py`.

## Constraints

- **Do not commit or push.** Stage nothing. The owner says when.
- **Do not touch** anything outside the plan. If something needs a decision, stop and ask.
- Reuse fixtures: UI tests use `from test_ui_assembly import app, win`; never build `MainWindow()` by hand. Core tests use `tests/helpers.py`. Follow a neighbouring test file's pattern.
- Any existing test that expected an empty track: **list it for the owner and do not change it silently.**
- Regression test for each new export behaviour (AGENTS.md).
- Run the **full suite four times**: `.venv/bin/python -m pytest -q`. Baseline today: 1198 passed, 3 skipped.
- Docs on this branch, in the same change: README (a track with nothing in the range isn't written), the `export_smf.py` module docstring (range boundary policy), a new numbered section in `docs/development/TEST_CHECKLIST.md` before section 9 headed `feature/chord-track`, left **unticked**.

## Tests (from the plan)

The reproduction (two plain tracks, a range where one has notes, in all three modes); carried program change only is left out; a CC or lyric inside the range keeps the track; a partial note keeps it; a track in two ranges; chord tracks in each mode; a range with nothing (no file, message, greyed arrow); whole export unchanged; the `samples/chord-track/new-bug/` case through the per-range drag-out.

## Report back

What was built; the test results of each of the four runs; any existing test that expected an empty track; anything you were unsure of and left alone; whether the files changed match the files the plan names.
