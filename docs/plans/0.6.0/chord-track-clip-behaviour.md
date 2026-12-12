# Chord track: clip behaviour, overlap and marker export

Status: **agreed by the owner and built 2026-12-12 on `feature/chord-track` (awaiting manual test, checklist [8ab](../../development/TEST_CHECKLIST.md)).** It fixes gaps in that feature. Source: the owner's notes in `TEST_CHECKLIST.md` 8x to 8aa, listed in [chord-track.md](chord-track.md#open-items-from-the-owners-testing-2026-12-10-to-2026-12-12). Builds on [chord-track-refuses-non-chord-clips.md](chord-track-refuses-non-chord-clips.md).

## The principle

**A chord track holds a timeline of chords, and at any moment at most one chord is in force.** A chord lasts until the next chord, or the end of its clip. Everything below follows from that. (Cubase's own chord track works the same way.)

## What changes

### 1. Overlap is refused (decided by the owner, 2026-12-12)
An edit that would put a clip on a chord track on top of another clip there is refused with a reason in the status bar and changes nothing (no undo step), as the other chord-track refusals do. The edits: move, copy-drag, Duplicate, drop, Merge Into between chord tracks, Move Clip to Track between chord tracks, and un-trimming (Restore Full Clip) if it would overlap a neighbour. Touching is not overlapping: a clip may end where the next begins.
- Menu items that would be refused are greyed out with the reason as a tooltip, as now.
- **Decided (owner, 2026-12-12):** a drop whose clip covers an existing clip exactly (same start and end) still *replaces* it, as drops do elsewhere (see DESIGN_NOTES, placement). Any other overlap is refused.
- **Decided (owner, 2026-12-12):** old sessions with overlapping chord clips: "don't care, the feature is not shipped". No migration, no warning, no special handling.

### 2. Trimming the left edge keeps the chord in force
Today the chords before a trimmed left edge are dropped, so the chord that was sounding at the new edge disappears until the next chord (owner: "it needs to stay", all export modes). New rule: after a trim, the clip starts with the chord that was in force at the new edge, held from the edge to the next chord. Same rule the range export already uses for a range start. Right-edge trim is unchanged. The events stay in the clip: the trim only changes what is in force and what is written.

### 3. A refused drag returns to where it began
While dragging, the clip passes over lanes that accept it and is moved there live. A later refused lane then leaves it on the lane it had reached, not where it began (owner: it ends up on the track below the chord track; reproduced 2026-12-12). Rule: a refused lane means the clip goes back to the lane the drag **started on**. D5's "previous lane" means the origin lane.

### 4. A chord clip dragged to empty space makes a new tagged chord track (owner)
Dragging a chord clip below the last lane, and the clip menu's **Move Clip to Track ▸ New Track**, create a new chord track (tagged, same export mode) holding the clip. This reverses D3 in the refusal plan (which refused New Track for a chord clip) and is the same rule as "between chord tracks". Placed with the other chord tracks (chord tracks sort to the top).

### 5. Chord events are always exported as markers (owner, explicit)
A chord track that writes its events (the text/marker mode and the events half of **Both**) always writes **marker** events, even if the clips hold text events. Applies to whole and range exports and to Save This Track and the drag-out. The clips in the workspace are not changed. Block-chord notes are unchanged.
- **Decided (owner, 2026-12-12):** the first **Export Chords As** choice, now "Text events (as imported)", is renamed **Marker events**, since "as imported" is no longer true. Default and meaning otherwise unchanged. A saved "text" choice loads as this choice.
- **Decided (owner, 2026-12-12):** D8 (a clip keeps its own event type when moved or copied) still holds for what is stored; only the export changes.

## Tests (reuse the existing fixtures; `from test_ui_assembly import app, win`)
- Overlap refused for each edit above; touching allowed; exact-extent drop replaces; Merge Into refused with overlap; greyed menu items with the tooltip.
- Left trim: chord in force at the edge survives in each mode, including a range export of a trimmed clip; right trim unchanged.
- Drag: out-and-back over an allowed lane, then a refused lane: the clip is on its starting lane; time follows the mouse as before.
- New chord track from drag and from the menu; the new track is tagged, with the source's export mode; undo removes it.
- Export: a text-event chord track writes markers in text, Both, whole and range exports; mirror tests still pass.
- Mirror mode and `assign_tracks` untouched.

## Files expected
`core/document.py` (the overlap helper next to `clip_move_problem`), `core/chords.py` (left-trim carry), `core/export_smf.py` (marker output), `ui/controller.py`, `ui/timeline.py` (drag return and new track), `ui/main_window.py` (menus), `ui/track_panel.py` or `main_window.py` (mode label), docs: README, DESIGN_NOTES, checklist.

## Checklist after the build
8aa steps for clip edits are rewritten to match (overlap, trim, drag return, new chord track, marker export). Steps now wrong because of this plan: 8aa group 2's last step, 8aa group 3's trim step, 8w group 4's note that Cubase ignores text events. Done 2026-12-12: the steps whose behaviour changed are rewritten and unticked, and the old **Text events** label is replaced in 8w, 8x and 8z, where the ticks stay.

## How the build reads the plan (2026-12-12)
- **Un-trimming by dragging an edge** out over a neighbour is refused like Restore Full Clip. The plan names only the menu item, but the drag is the same edit. The edge goes back to where the drag began.
- **A refused drop** brings in nothing at all, including the file's other tracks ("changes nothing").
- **A drag released on top of another clip** puts the clip back at its starting lane and time, with no undo step. A drag refused by a lane still lets the time follow the mouse, as before.
- **Block chords with the `partial_notes=False` export option** (not in the window) leave out a chord cut by a left trim, as they leave out a cut note.
- **A chord clip that is alone on its track**, taken to a new track, leaves the old track empty, so the old track goes, as for any clip.

## Not in this plan
Splitting a chord clip loses chords (owner, not reproduced; ROADMAP). The small fixes in the chord-track plan's open items (delete key, header text brightness, tooltip, single-file name).
