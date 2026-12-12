# Build brief: chord track clip behaviour

Status: **brief awaiting the owner's approval of the model below (2026-12-12).** Plan (the authority): [chord-track-clip-behaviour.md](chord-track-clip-behaviour.md). Branch: `feature/chord-track`. Do not start until the owner says to build.

## Recommended model: Opus 5.5 (`claude-opus-5-5`)

**Why.**
- Two of the five changes are in the risky places. The timeline drag (return to the starting lane, new chord track from the drag) has live moves, a single checkpoint, copy-drag and the abandon-gesture path; a leak here shows only as the wrong track under the mouse.
- The left-trim and marker changes sit in the export code. A mistake there silently loses chords from a file (the failure this feature already had once), so they need careful reading of `_extract_clips`, `_chord_items` and `clip_chords`, not pattern-copying.
- The overlap rule has to be applied at every place a clip enters a chord track (move, copy, Duplicate, drop, merges, Restore Full Clip), and a missed route is not loud.

**When Sonnet 5.5 would do.** Items 4 and 5 (new chord track, marker export) and the menu, label and docs work are mechanical. If you want to save cost, Opus for items 1 to 3 and Sonnet for the rest, run one after the other (they touch the same files).

**Review gate whichever model builds:** I read the diffs of `timeline.py` (drag), `chords.py` and `export_smf.py` before anything is ticked.

**Owner decides.** Say "Opus 5.5", "Sonnet 5.5" or a split.

## Read first
`AGENTS.md`, the plan above, [chord-track.md](chord-track.md) (Part A, Part C, the "Open items" section), [chord-track-refuses-non-chord-clips.md](chord-track-refuses-non-chord-clips.md), `docs/development/DEVELOPMENT.md`. Read `tests/test_chord_track_refuses_clips.py`, `tests/test_chord_track_ui.py` and `tests/test_range_export_empty_tracks.py` before writing tests.

## What to build (only what the plan says)
1. Overlap refused on a chord track, everywhere a clip enters one. One helper next to `clip_move_problem` in `core/document.py`; no path re-implements it. Touching is allowed. An exact same-extent drop still replaces. Greyed menu items with the reason. Refusal: no undo step, status bar reason.
2. Left-edge trim keeps the chord in force at the new edge (all export modes). Right trim unchanged.
3. A refused drag returns the clip to the lane the drag started on (not the last lane it passed over).
4. A chord clip dragged below the last lane, and the clip menu's New Track, create a new tagged chord track with the source's export mode. This reverses D3 of the refusal plan: update that plan's wording too.
5. Chord events always export as markers (text/marker mode and the events half of Both; whole and range; Save This Track and the drag-out). Rename the first **Export Chords As** choice to **Marker events**. Stored events are not changed.
6. Unchanged: mirror mode, `assign_tracks`, tagging, block-chord notes, old sessions (no migration, no warning).

## Constraints
- **Do not commit or push. Stage nothing.** Reuse the fixtures: `from test_ui_assembly import app, win`; never build `MainWindow()` by hand. Run the **full suite four times**: `.venv/bin/python -m pytest -q`. Baseline today: 1294 passed, 3 skipped.
- If something needs a decision, stop and ask. Do not fix anything beyond the plan (splitting chord clips, the delete key, header text brightness, the tooltip and the single-file name are NOT in it).
- Regression test for each behaviour. Existing tests that now fail because of a rule are listed for the owner, not silently edited.
- Docs on this branch in the same change: README, DESIGN_NOTES, the chord-track plans, and a new numbered section in `docs/development/TEST_CHECKLIST.md` before section 9 headed `feature/chord-track`, left **unticked**. Do not edit the owner's existing checklist sections or ticks: say which existing steps are now wrong and let the planning session rewrite them. Every step in the new section must say what to click and what to expect, using files that exist in `samples/`.

## Report back
What was built; each of the four full-suite runs; any existing test listed; anything left alone and why; whether the changed files match the plan's list; and anything in the plan you could not do or only partly did, said straight away with the reason.
