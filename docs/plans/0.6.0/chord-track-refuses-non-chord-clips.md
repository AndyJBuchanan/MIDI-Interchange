# Chord track: refuse clips that aren't chord events

Status: **Plan AGREED by the owner (2026-12-09). Built 2026-12-09 on `feature/chord-track` (uncommitted, awaiting review and manual test, checklist 8aa).** Home: `feature/chord-track`, by the owner's rule (2026-12-09): plans written or corrected during a feature branch go on it, unless they are full separate work items. Part of [the chord track plan](chord-track.md). Roadmap: not separate; the owner says if it should have an entry.

## The problem

Found in the 2026-12-09 review of the chord-track commits. Nothing stops a clip that holds notes from being put into a chord track. On a chord track set to Block chords, only the chord names are rendered; any notes in the track are not written. Reproduction: a one-note Melody track merged into a Block-chords chord track exports only the chord notes, with no warning, so the note disappears silently. The plan is silent on this.

Ways a clip can reach a chord track today (checked in the code):
1. **Merge Into** another track (`Controller.merge_tracks`, `Workspace.merge_tracks`).
2. **Move Clip to Track** in the clip menu (`Controller.move_clip_to_track`).
3. **Dragging a clip** onto a chord track's lane, and **Option-⌘ copy-drag** (`Timeline` drag, `Controller.move_clip_live`, `Controller.duplicate_clip`).
4. **Dropping a file** whose track name matches a chord track (`placement.plan_drop`, joined by name onto the existing track).
5. Dragging below the last lane makes a new track named like the original; that creates a new plain track and is not a way in.

## Decided by the owner (2026-12-09)

- **A tagged chord track is closed to ordinary clips, in all export modes** (Text, Blocks and Both). It is immutable in the current design; other options may come later, and the owner leans towards a special chord editor rather than opening it to ordinary clips.
- **The rule: clip edits are allowed only within a chord track and between properly tagged chord tracks.** My reading, stated so it can be corrected:
  - **In:** a clip from a non-chord track may not go into a chord track (Merge Into, Move Clip to Track, lane drag, copy-drag).
  - **Within:** a chord track's own clips can still be moved, trimmed, split, copied, deleted and muted inside it.
  - **Between chord tracks:** moving, copying and merging a chord track's clips into another tagged chord track is allowed.
  - **Out:** a chord track's clips may not go to a normal track. **To a new track (D3, reversed by the owner 2026-12-12, [chord-track-clip-behaviour](chord-track-clip-behaviour.md)):** "Move Clip to Track ▸ New Track", and dragging below the last lane, make a new tagged chord track with the source's export mode. (D3 first refused this.)
- **Refusals are shown:** a reason in the status bar. Untag the track first to put anything else there.
- **File drops:** a dropped track joins a same-named chord track **only if it passes the chord track eligibility rules** (all markers or text, and at least 75% chord names, as `chords.tag_problem`). A dropped track that fails them becomes a new track as usual. The drop is the one way in from outside.

- **D5 decided: stay put, greyed menus.** A refused drag leaves the clip on its previous lane (clarified 2026-12-12: the lane the drag started on, not the last one it crossed) with no special cursor, and the status bar gives the reason on release. Refused menu items (Move Clip to Track, Merge Into) are greyed out with the reason as a tooltip, as the Chord Track item already is.
  - **Copy-drag (owner, 2026-12-10: "Yes, make no copy"):** a copy-drag released while refused makes no copy at all: the original is untouched and no undo or redo entry is left, and the status bar gives the reason. This holds even if the drag first crossed an allowed position. A drag that crosses a refusing lane and is released on an allowed one copies normally. A plain refused move is as above: the clip stays on its lane and its time follows the mouse.
- **D6 decided: no change in mirror mode.** Clip moves and drops stay blocked while mirroring; tagging and export mode keep working there; the mirror carry-over is untouched.
- **D7 decided: old sessions are left alone on load, with no warning on export.** A session that already holds notes in a chord track loads unchanged; block-chord export drops those notes silently, as today.
- **D8 decided: a clip keeps its own event type** (marker or text) when moved or copied between tagged chord tracks (owner: it only matters if the track is untagged; while tagged the exports are the same).

## Design questions still open

None. Plan agreed as a whole 2026-12-09.

## Behaviour (proposed, if the recommendations are accepted)

- One rule in one place: a core helper "may this clip go to that track": allowed when both tracks are tagged chord tracks, or neither is, or source and destination are the same track, or the destination is a new track (2026-12-12); refused when exactly one of them is a chord track. Used by every path so they can't drift.
- Every path above asks it before changing anything. A refused move makes **no undo step** and changes nothing. The status bar says why.
- Allowed: any clip into a normal track from a normal track; a chord track's clips within it or to another tagged chord track.
- Refused: a clip into a chord track from a non-chord track; a chord track's clip to a normal track. (Until 2026-12-12 also to a new track.) Overlaps on a chord track are refused too: see [chord-track-clip-behaviour](chord-track-clip-behaviour.md).
- Untagging a track makes it accept anything again.

## Implementation (for the build session, once agreed)

1. `core/document.py`: add the helper (source track, destination track) and the message strings.
2. `ui/controller.py`: `merge_tracks`, `move_clip_to_track`, `move_clip_live`, `duplicate_clip` (with a destination) check it first; no checkpoint on refusal; emit the message.
3. `ui/timeline.py` clip drag: if the lane's track refuses the clip, treat the destination as the current track (D5); tell the user once.
4. `ui/main_window.py`: in the clip menu's "Move Clip to Track" list ("New Track" for a chord clip was greyed too, until 2026-12-12) and in the track menu's "Merge Into" list, grey out refusing destinations with the reason as tooltip.
5. `core/placement.py` `plan_drop`: a chord track is a match candidate for an imported track only if that imported track passes `chords.tag_problem`. **Do not change `assign_tracks` for `core/mirror.py`.**
6. Nothing in export code changes (D7 aside).

## Tests

Reuse `from test_ui_assembly import app, win`; follow `tests/test_chord_track_ui.py`, `test_track_menu.py` and `test_ui_assembly.py` drop tests.

- Each of the four routes: a notes clip is refused with the message, no undo step, no change.
- Within a chord track and between two chord tracks: move, copy, merge work. Chord clip to a normal track, or a merge into a normal track: refused. (To a new track: a new chord track, since 2026-12-12.) Notes clip into a chord track: refused, including a marker/text-only clip from a non-chord track.
- Drop: a file with a notes track named like the chord track becomes a new track; a marker `Chords` track at 75% or more chord names joins; one below 75% becomes a new track; other tracks in the file match normally.
- The menu entries are greyed with the tooltip.
- Mirror mode unchanged; the mirror re-import test for chord tracks still passes.
- The reproduction from the review (Melody merged into a Block chord track) can no longer be made.
- Full suite four times.

## Docs (on the feature branch)

README (track menu and chord track text), the chord-track plan (add this rule and set the Part A "Behaviour" accordingly), a section in `TEST_CHECKLIST.md` before section 9, headed `feature/chord-track`.

## Manual checks (owner)

- Try each of the four routes with a Melody clip and a chord clip, on a chord track in each export mode.
- Untag, put notes in, and tag again: tagging is refused by the 75% rule, as before.
- Drag a chord clip onto a second chord track, then onto a normal lane.
- Drop a saved file containing a plain `Chords` track onto the chord track: it joins.
