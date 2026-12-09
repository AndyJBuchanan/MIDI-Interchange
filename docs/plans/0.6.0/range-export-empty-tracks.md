# Fix: range exports leave out tracks that have nothing in the range

Status: **Plan AGREED by the owner (2026-12-09). Not built. No code edits until the owner says to build.** **Code branch (owner, 2026-12-09): the code goes on `feature/chord-track` for now**, not a `fix/` branch. **The plan lives on `feature/chord-track`, with the code that changes (owner, 2026-12-09).** Roadmap: no entry yet; the owner says whether to add one under "Agreed, not started".

## The problem

Evidence: `samples/chord-track/new-bug/` (`before.mid`, `after.mid`, `dragged-out.mid`, `empty-track-was-exported.png`), and a reproduction made 2026-12-09 with plain tracks and no chords.

- A range includes a track when its checkbox is ticked (`Range.includes`). Range export writes **every** included track, whether or not that track has anything inside the range.
- In `dragged-out.mid` the range 3.3.000 to 5.3.000 produced a second `Melody` track holding only a program change and no notes. Reproduced for all three range modes (Rebase, Separate, Preserve): a track with no notes in the range is written as an empty track.
- Existing documented rule (`tests/test_range_exclusion.py`): "a track is silent in a range that excludes it … and is left out of the file when no exported range includes it". That rule is about the checkbox. Nothing documents the case of an included track with nothing in the range, so this plan adds that rule.
- Not chord-specific. It predates the chord work.

## Decided by the owner (2026-12-09)

- **An included track that has no notes (or chords) inside the range is left out of the exported file.**
- **D4 decided: if every included track is empty in a range, no file is written and the status bar says "Nothing to export".** (Owner, 2026-12-09, as recommended.)
- **D1 decided: "nothing of its own".** Notes, block chords, controllers, text, lyrics, markers and any other events inside the range count as content. State carried in from before the range start (program change, controller values, key signature) does not. A track with no content is left out.
- **D2 decided: a chord track is judged by what it writes.** Block mode: kept if a chord sounds in the range. Text mode: kept if it has its own events there or a chord carried to the range start. Both mode: the events track and the "(notes)" twin are judged separately.
- **D3 decided: whole-workspace export is unchanged** (an all-muted-clips track is still written empty there).
- **D5 decided: with ranges, the export panel counts the tracks actually written.**
- **The song title follows the tracks actually written (owner, 2026-12-09, raised by the build session and approved by the owner).** The conductor track's song title is worked out from the tracks that are written, not from every included track. When a left-out empty track came from a different song, the file now carries the song of the tracks that remain. Visible effect: in `tests/fixtures/session-v3-exports.json` Range 2's file now names the song "A song" where before it named none. This was not in the original plan; it follows from leaving the empty track out.
- **Build-session commit (owner, 2026-12-09):** the build session asked and the owner approved committing its work as `a72160d`, together with the new-bug samples, this plan and its brief. (The brief said not to commit; the owner's approval in the session overrides it.)
- **The range header's drag-out arrow is disabled (greyed) when the range has nothing to export**, not only when it includes no tracks as today. Its tooltip says why. Dragging a disabled arrow does nothing.
- **Kept after the build (owner, 2026-12-09): the song title follows the tracks actually written.** The conductor is named after the song every written track's source shares, so leaving out an empty track from another song can let the file carry the song title (seen in the recaptured `session-v3-exports.json`, Separate "Range 2").

## Design questions

All decided (above); none open.

**D4 detail (agreed with the plan as a whole, 2026-12-09):** in Rebase and Preserve, when one range is empty but another has content, the file is still written with the other range's content. `Trim` already skips empty ranges (`_concat_segments`, `content_bounds` is None), which is the same idea.

**D6 decided: the code and this plan go on `feature/chord-track` for now.**

## Behaviour (proposed, if the recommendations are accepted)

- Applies to Rebase, Preserve and Separate range exports, Save MIDI with ranges, the main drag tile, and the per-range drag-out arrow, since they share `build_exports`.
- A track written in a range export has at least one item that is content (D1 b). A track with none is omitted from that file. A track included in two ranges is written once (Rebase and Preserve) with the content of whichever ranges give it content, and omitted only if none do.
- Muted or excluded tracks are unchanged.
- Notes sounding across the range start (partial notes) count as notes in the range, as `_sounding` already decides.
- Track order, chord tracks first, names, channels and the tempo conductor are unchanged. The conductor and the file end are unchanged.

## Implementation (for the build session, once agreed)

1. `core/export_smf.py`: in `_segmented` (and the Separate loop in `_build_exports`), after a track's items are built, drop the track when none of its items is content. Content test (D1 b): carried-state items are the ones with sort key `(si, 0, seq)` in `_extract_clips`; everything else counts. The carried chord name of a chord track counts as content (D1). Judge a Both-mode twin on its own `_chord_items`.
2. Keep `_whole` unchanged (D3).
3. `ui/controller.py`: `range_export_tracks` and the export summary use the written tracks (D5). Add a "range has something to export" query and use it for the drag-out. `ui/timeline.py`: grey the range arrow (as it is for a range with no tracks) when that query is false, and update the tooltip; `Nothing to export` message when no file results.
4. Do not touch `core/mirror.py` or whole-export behaviour.

## Tests

Reuse `from test_ui_assembly import app, win` for UI tests and the builders in `tests/helpers.py` for core ones; follow `tests/test_range_exclusion.py` and `tests/test_range_drag_out.py`.

- The reproduction: two plain tracks, a range where only one has notes: the other is not in the file, in Rebase, Separate and Preserve.
- A track with only a carried program change: left out. A track with a CC or lyric inside the range: kept (D1 b).
- A partial note across the range start: kept.
- A track with notes in one of two ranges: written once, with that range's notes.
- Chord track: Block mode with no chord sounding in the range: left out; text mode with a carried chord: kept; Both: each judged alone.
- A range with nothing: no file is written in any mode and the status bar says "Nothing to export"; the range header's arrow is greyed with a tooltip, and dragging it does nothing (extend `tests/test_range_drag_out.py`, which already tests the no-tracks greyed arrow).
- Whole export unchanged, including an all-muted-clips track (D3).
- The saved `samples/chord-track/new-bug/` case through the per-range drag-out.
- Any existing test that expected an empty track is listed to the owner, not silently changed. Run the full suite four times (UI tests added).

## Docs (on the branch the code goes on, `feature/chord-track`)

README (the range and export text: say that a track with nothing in the range isn't written), a section in `TEST_CHECKLIST.md` before section 9 headed with the branch, `DESIGN_NOTES.md` if the export rules are listed there, and the `export_smf.py` module docstring (range boundary policy).

## Manual checks (owner)

- Repeat the new-bug case: with `chords-as-markers.mid` and a second Melody placed before the range, drag the range out: the file has no empty Melody track.
- A range over a CC-only or markers-only track keeps it.
- Check in Cubase and Reason that the file imports with only the tracks that have material.
