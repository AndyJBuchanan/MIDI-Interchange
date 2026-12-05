# Feature: per-range drag-out

Status: **built and tested by the user** (2026-12-05). For 0.6.0. Branch: `feature/per-range-drag-out` from `release/0.6.0`.

## Why

From real-world testing: it's useful to drag out one range when several are set. Today that means changing or deleting ranges. A drag-out arrow in the range header does it directly, without adding another level of mutes.

## Behaviour (decided 2026-12-05)

- **An arrow in each range header**, at the right end, just inside the edge handle. Dragging it drags out that range only, as one MIDI file.
- **Shown on every range**, including when there is only one.
- **Position:** the range always starts at bar 1 of the file. The Export dropdown has no effect, including "Whole workspace" and "keep positions".
- **Long ranges:** when the right end is off screen, the arrow sits at the right of the visible part.
- **Narrow ranges:** when there isn't room for the padlock and the arrow, the arrow is hidden and the padlock stays. Zoom in to get it.
- **Plain click** (no drag): selects the range, and the status bar says to drag the arrow.
- **Drag only.** No Save route for a single range, and no new menu item.

## Carried over from existing range export

- **Tracks:** those the range includes. A locked range uses its own checkboxes; an unlocked one follows mute and solo.
- **File name:** the range's label as shown in the UI: its name, or `Range N` by its position among all ranges. An unnamed third range gives `Range 3.mid`.
- **Options:** "Trim leading/trailing silence" and "Simplify controller data" apply.
- **Edges and clip trims:** the same cutting and carried-state rules as any range export.
- **Mirror mode:** the arrow works, as the main drag tile does. A save arriving mid-drag is applied afterwards.
- The main drag tile and **Save MIDI…** are unchanged.

## Details

- A range that includes no tracks has a greyed arrow. Its tooltip says why, and dragging it reports "Nothing to export" in the status bar.
- Tooltip otherwise: "Drag this range out as MIDI". The pointer over the arrow is an open hand.
- Pressing the arrow selects the range. It makes no undo step and never moves or resizes the range.
- A double-click on the arrow doesn't open Edit Range. Right-click on it gives the usual range menu.
- The range label is elided to stop short of the arrow.
- The drag image is a small tile showing the range label, not a picture of the timeline.
- After a drag, the status bar names the file dragged.

## Implementation

1. **Export** ([controller.py](../../../midi_interchange/ui/controller.py), [export_smf.py](../../../midi_interchange/core/export_smf.py)): add a single-range path that builds with `ranges=[that range]` and mode `REBASE`, whatever `export_mode` is. The file name comes from `range_label(name, index in ws.ranges)`. It must not go through `export_name` with a one-item list, which would call every unnamed range "Range 1".
2. **Drag** ([export_panel.py](../../../midi_interchange/ui/export_panel.py)): split `start_file_drag` so the tile and the arrow share the temp-file and `QDrag` code, including `file_drag_active`. Each supplies its own results, name and drag image.
3. **Timeline** ([timeline.py](../../../midi_interchange/ui/timeline.py)):
   - `drag_rect(r)` beside `lock_rect`, returning None when the visible part is too narrow for both.
   - Paint the arrow in the range strip and shorten the label to suit.
   - A new `("dragout", range id)` hit, tested with the padlock, ahead of edges and bodies. Handle it in press, move, release, double-click, context menu and cursor/tooltip.
   - Start the native drag once the pointer passes `startDragDistance`. Clear the timeline's own press state before the drag runs, as the release may never reach it.
4. **Messages:** errors and "dragged" notes go to the status bar.

## Tests

A new `tests/test_range_drag_out.py`, using the `app` and `win` fixtures from `test_ui_assembly`, with the native drag stubbed:

- Only the chosen range is exported, starting at zero, in each of the four export modes.
- Named and unnamed file names, including a later unnamed range keeping its number.
- Locked and unlocked track selection; a range with no tracks.
- Trim and simplify are applied.
- Arrow geometry: normal, running off screen, too narrow, and clear of the padlock.
- Click selects without an undo step or a moved range; drag starts the export; double-click doesn't open Edit Range.
- Works while mirroring.

Run the full suite four times.

## Docs (on the feature branch)

- README: Step 3 (ranges), the drag-out step, and the controls table. Regenerate screenshots with the script, as the header changes.
- TEST_CHECKLIST: a new section before section 9, headed with the branch name.
- Remove the roadmap entry and set this plan to built.

## Manual checks (Reason and Cubase)

- Drag one range of several into each DAW: only that range arrives, at the drop point, with the right name and tracks.
- The same from a range with its own locked track selection.
- Drag to Finder: the file is named after the range.
- Try a narrow range, a long range scrolled partly off screen, and overlapping ranges.
- Press Esc during the drag, or drop back on the app: nothing changes.

## Result (2026-12-05)

Built as planned; `core/export_smf.py` needed no change. The full suite gave 982 passed, 3 skipped. The user ticked every check in TEST_CHECKLIST section 8v and reported that all looks good, with no changes needed. That includes dragging one range of several into Cubase and into Reason, where only that range arrived at the drop point with the right name and tracks, and a locked range carried its own tracks.
