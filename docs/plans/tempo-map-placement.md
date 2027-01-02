# The tempo map starts where its file was dropped

**Status: rewritten 2027-01-01 around the owner's rule. Reviewed by a fresh session the same day, and its questions are answered. Built, and passed the owner's hand test on 2027-01-02.** It replaces two earlier versions.

Roadmap items, built together: **Tempo map of the first file dropped** and **Tempo map of an emptied workspace** (both under Small behaviour changes, agreed 2026-12-12).

## The rule (owner, 2027-01-01)

1. There is **one** active tempo map, always.
2. It is tied to the bar where its file was dropped.
3. In earlier bars, the timeline has the tempo and time signature from the start of that file.
4. After the map's last change, it keeps the tempo and time signature from the end of that file.

No other file's map is ever consulted. The same rule covers the first file dropped and a map chosen later.

Point 4 already works this way. Points 2 and 3 are the change: today every change is counted from bar 1, wherever the file was dropped.

## What you would see

Each file dropped first, at bar 5 of an empty workspace. A to D are the owner's clips dragged from Cubase.

| File | Now | With this plan |
|---|---|---|
| A, B, C: one tempo, 4/4 | Right | The same |
| D: 135 BPM, 3/4 | Starts at bar 6, beat 2 | Starts at bar 5, 3/4 from bar 1 |
| 90 BPM, then 140 from its own bar 5 | All at 140, 13.7 s long | 90 up to bar 9, then 140: its own 17.5 s |
| 4/4, then 3/4 from its own bar 3 | Starts at bar 5, beat 3 | Starts at bar 5, changes at bar 7 |

Files at bar 1 don't change.

## Bar number or beat (owner, 2027-01-01: "Yes, keep the bar")

Bar 5 is beat 16 in 4/4, but beat 12 in 3/4, so a drop can't always keep both.

- **First file, nothing else in the workspace:** it keeps the **bar number**. You drop D at bar 5, and it's at bar 5. This is what the table shows.
- **Anything else:** clips already there can't move, so the file keeps its **beat**, and its bar number can change. With A at bar 1 and D dropped at bar 5, choosing D's map puts 3/4 from bar 1, and D then reads bar 7. A bar still starts exactly where D does, with a short bar before it. Choosing A's map again puts everything back.

## Decided after the review (owner, 2027-01-01: "Yes, all four")

1. **A file's later changes stay with its notes**, even when it's dropped partway through a bar. Take a file that's 90 BPM, then 140 from its own bar 5, dropped at bar 5, beat 3: 140 arrives with the same note as in the file. A later time signature change then leaves one short bar before it. End to End meets this often, as files rarely end on a bar line.
2. **Tempo map of an emptied workspace is built with this.** When no clips are left, the next import sets the tempo map, as in a new workspace.
3. **The Tempo Map menu gives the bar** a file was dropped at, such as "at bar 17", when it isn't bar 1. Without it, the same file dropped twice gives two identical entries with different maps. A track's own menu still offers one map, as now.
4. **Rebased and joined range exports write a restarted bar.** With A at bar 1, D at bar 5 and D's map chosen, a range from beat 12 to 28 is written today as plain 3/4 from its start, so D begins partway through a bar.

## Details

- **Empty workspace** means no clips and no ranges. The drop's bar number is read from the ruler showing at the time, which may still be an old map's.
- **No clips, but ranges left:** the next import still sets the map. The file keeps its beat, so it stays lined up with the ranges.
- **A file with no map dropped into an emptied workspace:** the old map goes, and the ruler is 120 BPM and 4/4, as in a new workspace. This is the plan's reading of the roadmap item.
- **A file with only a tempo map and no clips keeps it** (owner, 2027-01-01: "Yes, keep it"). The next files dropped don't replace it, even after their own clips have gone. Another map can be chosen, or **New** clears it.
- **The old map stays on the ruler** until that import. Undo brings it back.
- **The menu's bar** is the one the ruler shows for that place at the time.
- **The bar number** is turned into beats with the time signature at the start of the file. A beat the file's signature doesn't have runs into the next bar: D dropped at bar 5, beat 4 reads bar 6, beat 1.
- **Several files into an empty workspace:** the place is worked out once, before any file is added, from the first file that has a map, even if it isn't the first file.
- **A bar is restarted** at the landing bar only where the file's own bars wouldn't already have a line there.
- **Dropped partway through a bar:** bar lines stay on the bar, and the file keeps its place in it. Dropped at bar 5, beat 3, it stays at bar 5, beat 3.
- **End to End:** each file is tied to where it lands itself, not to where the row starts.
- **Moving clips later** doesn't move the map. To move it, undo or delete the clip, then drop the file again.
- **The "tempo map differs" note** appears in the same cases as now. It compares the files' own maps, not where they were dropped.

## Every operation

From the tables in [APP.md](../APP.md).

| Operation | Effect |
|---|---|
| Any clip edit: move, copy, duplicate, trim, split, butt, restore, mute, delete, move to another or a new track | None on the map |
| Any track edit: mute, solo, merge, remove, reorder, rename, colour, export channel | None |
| **Drop, first file with a map** | Its map is tied to the bar it was dropped in. It keeps the bar number if the workspace is empty, or its beat if clips or ranges are already there. |
| **Drop, later files**, including one that replaces a clip | The active map stays. Each file remembers where it landed, in case it's chosen. |
| **Drop on a track header, Open** | Bar 1, so no change |
| **Several files together** | All land at the same place. The first with a map sets it, and its bars place them all. |
| **Choose a tempo map**, from any menu | That file's map, tied to where that file landed |
| **Import after the last clip has gone** | Sets the map, as in a new workspace, unless the map came from a file with no clips |
| **New** | Clears it, as now |
| **Ranges** | Keep their beat positions. Bar numbers can change with the map, as now. |
| **Exports, drag out, Save This Track** | Use the active map as the ruler shows it, including restarted bars. As now, a whole export runs on to the map's last change, even past the last clip. |
| Trim silence, Omnivocal lyrics, Simplify CC data | None |
| **Mirror mode** | Always bar 1, so no change |
| **Undo, redo** | Cover the map and where each file landed |
| **Save and reopen** | The active map is saved already. Where each file landed is added. |
| **Chord tracks** | A last chord with no length is still made one bar long by its file's own time signature |

## The code

Read: `core/timing.py`, `core/placement.py`, and the tempo parts of `core/document.py`, `core/mirror.py`, `core/session.py`, `core/export_smf.py`, `ui/controller.py`, `ui/main_window.py`, `ui/timeline.py`, `ui/source_info.py` and `ui/export_panel.py`.

| File | Change |
|---|---|
| `core/timing.py` | A method that gives a file's map tied to a landing place. It replaces `shifted`, which nothing uses. |
| `core/document.py` | `Source` gains where it landed, the start of that bar, and whether the file held only a tempo map. `add_import` records them, and `adopt_tempo_map` uses them. With no clips left, an import first drops the old map and its source. `Source.tempo_map` itself never changes. |
| `core/placement.py` | Passes each file's own landing place. In an empty workspace, turns the bar number into the new map's bars once, before any file is added. |
| `ui/controller.py` | The import message gives the bar the file landed at. Otherwise D at bar 5 would be reported as 6.2.000. |
| `ui/main_window.py` | The bar in the Tempo Map menu's entries. |
| `core/export_smf.py` | `_tempo_items` writes a repeated time signature when it restarts a bar. |
| `core/session.py` | Version 9, with the three new fields checked: where the file landed, the start of that bar, and whether it held only a tempo map. Older sessions open with their files at bar 1, which is how they behave today. |

## Tests

- The files in the table, and a drop partway through a bar.
- A at bar 1 and D at bar 5: choose D, then A, and the map is as it was. Undo each step.
- Several files where the first has no map, All at Cursor and End to End.
- A first drop with ranges already drawn.
- The import message's bar, and the menu's.
- The workspace emptied, then: the same file at another bar, a file with no map, and a file with ranges left. Undo each.
- A later time signature change in a file dropped partway through a bar.
- Rebased and joined exports over a restarted bar, and the same exports without one, which don't change.
- At bar 1, the map is exactly the file's own.
- A Reason sample with tempo changes, dropped at bar 5.
- Exports of a file dropped at bar 5: whole, keep positions and rebased.
- Sessions: a round trip, a version 8 file and a bad value.

Tried on a throwaway copy: the table, the choosing and the End to End case come out as described, and the existing suite passes (2,059 passed, 3 skipped). Changes staying with the notes, and several files together, were tried the same way. Not tried: the emptied workspace, the menu, the export change, the saved session, a Reason sample, the app's window or a DAW.

**By hand:** drop D first at bar 5. Delete it, and drop it at bar 9. Then, in a new workspace, drop a file with tempo changes at bar 5, save it, and open it in Cubase or Reason.

## Docs to change with it

- `APP.md`: the tempo map row and the paragraph under it, the "isn't shifted" line in Not in the app, and `Source` in the data model.
- `README.md`: the tempo map paragraph under importing, and the Tempo row of the reference table.
- `ROADMAP.md`: remove both finished items and the "doesn't shift it" gap.
- `INTEROP_FINDINGS.md`: a clip dragged out of Cubase 16 holds one tempo and one time signature, those in force where it sat in the song. Checked on four clips (`samples/project-cubase-phases/Tier 6/Cubase 16/`). None spans a change, so what happens then is unknown.
- The 0.6.0 release notes.

## Not included

- The other approaches discussed on 2027-01-01. They are in the roadmap, under More sophisticated tempo mapping.

## Building it

Branch `feature/tempo-map-placement`, from `release/0.6.0`. Opus is suggested, not Sonnet as first thought: the change now covers placing, saving and exporting, and the review showed the cases affect each other. Start from the operations table and the tests.
