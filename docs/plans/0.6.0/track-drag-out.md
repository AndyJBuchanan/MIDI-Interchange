# Feature: drag a single track out

Status: **agreed by the owner and reviewed for missing cases by a fresh session** (2026-12-13). The owner's answers to the review are included. Not to be built until the owner says so. For 0.6.0, on its own branch, `feature/track-drag-out`, from `release/0.6.0`.

## What changes

1. **A drag handle on every track header** takes that track out as one MIDI file.
2. **Save This Track…** always saves the whole track. Today it follows the Export setting, so with ranges it saves only those parts.
3. **Save Track Ranges…** is a new item in the track menu. It does what **Save This Track…** did with ranges, following the Export setting.
4. **Fixes to every export and save,** because saving one track alone makes these faults easier to hit. The main ones: Trim keeps ranges that hold only controllers or markers, Trim keeps the last lyric, and saving separate files asks before replacing any.

## Behaviour

### The drag handle

- **What it gives:** the whole track as one file, whatever the Export setting and ranges. The file is named after the track.
- **Where the file starts:** bar 1, so dropping it at bar 1 in the DAW puts the part in its place. A part at bar 9 has eight empty bars before it.
- **Mute and solo:** a muted track, or one silenced by another track's solo, still drags out.
- **Clip mutes count:** a muted clip is left out, as in every export. This matters most for Reason songs, which can have many muted clips.
- **Nothing to drag:** the handle is greyed when nothing on the track would be exported: every clip is muted, or the unmuted ones are empty, such as the empty half of a split clip. Its tooltip says why, and dragging or clicking it only says so in the status bar.
- **Options:** **Trim leading/trailing silence** and **Simplify controller data** apply. With Trim on, the file starts at the first note or lyric, so the position is lost. A track with no notes or lyrics isn't trimmed. The track's export channel applies.
- **A plain click** does nothing but show a hint in the status bar. **Right-click** opens the track menu.
- **A name still being typed**, on any header, is saved first as its own undo step, so the file gets the new name.
- **Dropping it back on the app** does nothing, as with the other drags out.
- **While mirroring** it works. A save that lands during the drag is applied afterwards. If one lands between the press and the drag and removes the track, no drag starts.
- **No undo step.** Nothing in the workspace changes.
- **After a drag,** the status bar says "Dragged Bass.mid".

### Where the handle sits

It uses the range arrow's icon.

| Row | Position |
|---|---|
| 45 pixels or taller | Second row, to the left of the controller box. The name keeps all its space, and the file name line is shortened to fit. |
| Shorter | Top row, between the name and ✕. The name gives up about 20 pixels. |

The change comes at the same height as the file name line and the controller box disappear (`BOX_MIN_LANE`). A short lane made taller by its controller strip counts as tall, as it does for those two.

### The track menu

| Item | What it does | Greyed when |
|---|---|---|
| **Save This Track…** | The whole track, the same file as the handle. Suggested name: the track's. | The handle would be |
| **Save Track Ranges (concatenated)…** | Export set to **Ranges · rebase & concatenate** | As below |
| **Save Track Ranges (positional)…** | Export set to **Ranges · keep positions** | As below |
| **Save Track Ranges (separate files)…** | Export set to **Ranges · separate files** | As below |
| **Save Track Ranges…** | Export set to **Whole workspace** | Always |

There is one **Save Track Ranges** item, directly below **Save This Track…**. Its wording follows the Export setting. Both items are there while mirroring too.

Opening the track menu saves a range name or position still being typed in the export panel, as it does a track name, so the item is judged on the new values. Both items check again when chosen, in case a mirrored save has changed things since. If there's nothing left to save, the status bar says so.

**Which ranges count.** You picked the track on purpose, so mute and solo don't matter:
- An **unlocked** range counts, even if the track is muted or silenced by a solo.
- A **locked** range counts only if the track is ticked in it.

**When it's greyed:** when there are no ranges, or the track has nothing in any range that counts. A range of zero length never counts.

**"Something"** means any event of the track's own inside the range: notes, controllers, program changes, text, lyrics, markers and the rest. Settings carried in from before the range don't count, and neither do muted clips. So a program change at bar 1 counts for a range that starts at bar 1, but not for a later one. This is the rule already agreed for **Range exports leave out empty tracks**.

**What's in the file:**
- **Concatenated:** a range that the track isn't in, or has nothing in, keeps its length as silence. So tracks saved one by one line up, as long as Trim is off.
- **Positional:** each part stays at its own bar, as today.
- **Separate files:** one file per range that has something. Empty ones are left out, where today they're written as empty files.

**With Trim on:**
- **Concatenated and separate:** each range is cut to this track's own notes and lyrics. One with only controllers or markers is kept whole, and one with nothing is removed. So tracks saved one by one may not line up. The README says to leave Trim off for that.
- **Positional:** only the end is shortened, as today.

**Suggested names.** Only ranges the track has something in are named:

| What's saved | Suggested name |
|---|---|
| One file | "Bass - Verse + Chorus" |
| Separate files, several | "Bass", giving "Bass - Verse.mid" and "Bass - Chorus.mid" |
| Separate files, only one with anything in it | "Bass - Verse" |

An unnamed range keeps the number it has in the app: the third is always "Range 3", even when the first two are left out.

### Fixes to every export and save

These apply to **Save MIDI…**, the **Drag MIDI out** tile and the range arrows as well, where they're relevant.

- **Trim and a range with no notes or lyrics:** if it holds anything else, such as controllers or markers, it's kept at its full length. Today it comes out empty. A range with nothing in it is still removed.
- **Trim and the last lyric:** it's kept. Today a lyric exactly at the end of the content is dropped, and a track with only one lyric gives an empty file.
- **Separate files ask before replacing:** one question lists the files that exist. Saying no saves nothing. Today only the name typed in the dialog is checked, so "Bass - Verse.mid" is replaced without asking.
- **Separate files whose names differ only in capitals,** such as "Verse" and "verse", get a number, as identical names do. Today they end up as one file on a Mac.
- **Names when saving:** characters that can't be used in a file name, such as "/", are replaced, in the suggested name and in the range names added to it. "Synth 1.5" stays as it is. Names of dragged files follow today's stricter rule.
- **If the temporary file for a drag can't be written,** the status bar says so. Today that raises an error.

Otherwise **Save MIDI…**, the tile and the range arrows don't change.

## Decisions

| Decision | Who and when |
|---|---|
| A handle on each track header | Owner, 2026-12-10 |
| The handle and **Save This Track…** always give the whole track; a separate item saves its ranges, worded by the Export setting, and greyed if they're empty | Owner, 2026-12-13 |
| The file counts from bar 1 | Owner, 2026-12-13 |
| Muted tracks can be dragged out; clip mutes are respected | Owner, 2026-12-13 |
| The handle is on the second row, and on the top row only when rows are short | Owner, 2026-12-13, from a mock-up |
| Separate files gets its own version of the item; with **Whole workspace** it's greyed | Owner, 2026-12-13 |
| For a track's ranges, mute and solo are ignored, and a locked range's ticks count | Owner, 2026-12-13 |
| Joined ranges keep the length of those the track is silent in | Owner, 2026-12-13 |
| The suggested file names; **Save This Track…** greyed when every clip is muted; separate files leaves out ranges where the track has nothing | Owner agreed with the plan, 2026-12-13 |
| From the review: Trim keeps ranges with only controllers or markers; Trim keeps the last lyric; tracks saved one by one only line up with Trim off; silent ranges aren't in the suggested name; the app asks before replacing separate files | Owner, 2026-12-13 |
| Also from the review: greyed whenever nothing would be saved; the track menu saves a range value being typed; unusable characters are replaced when saving; a program change inside a range counts | Owner agreed with the update, 2026-12-13 |
| Simplify applies, works while mirroring, no undo step, click shows a hint, right-click opens the menu, a typed name is saved first, dropping back does nothing | Owner approved these assumptions, 2026-12-13 |

**Not in this feature:** dragging a track's ranges out, dragging one clip out, dragging several tracks at once, and leaving empty tracks out of **Save MIDI…** (its own roadmap item).

## Every operation in APP.md

| Operation | What it does to this feature, or this feature to it |
|---|---|
| Move, copy, duplicate, trim, split, butt, restore or delete a clip | Nothing new. The next drag or save has the result. A clip restored to before bar 1 is squeezed onto bar 1, as in any whole export. If what's left on the track is empty, the handle and **Save This Track…** are greyed. |
| Mute a clip | Left out. The last unmuted clip on a track being muted greys the handle and **Save This Track…**. It still counts towards the file's length, as in a whole export today; changing that is a separate roadmap item. |
| Move a clip to another track, or to New Track | The clip goes out with its new track. A new track's header has a handle. |
| Mute, solo | No effect on the handle or either menu item |
| Merge, remove, reorder tracks | Nothing new. A removed track takes its handle with it. |
| Rename | The new name is the track's name in the file, and the file's name |
| Colour | No effect |
| Export channel | Applies to the handle and both items |
| Drop or import | Nothing new. Dragging files in over a header works as now. |
| Choose a tempo map | The file carries the workspace's tempo map, as every export does |
| New | No change |
| Add, move, resize, rename, delete a range | No effect on the handle or **Save This Track…**. Changes what **Save Track Ranges** saves and its suggested name. Adding a first range switches **Whole workspace** to concatenate, as now, so the item becomes available. A range dragged to zero length doesn't count. |
| Lock, unlock a range | Locking makes the range's own ticks count. A range locked while the track was muted has it unticked, so it doesn't count until it's ticked. |
| Export whole, export ranges | Only the fixes listed above |
| Save This Track | Always the whole track. Its range behaviour moves to the new item. |
| Trim silence | Applies to all three, with the two Trim fixes above |
| Drag out | A third way to drag out, using the same temporary files and drag code |
| Mirror mode | All three work. If a save removes the track, or empties it, while its menu is open, both items say there's nothing to export. One that lands while the save dialog is open doesn't change the file. |
| Undo | No step, except for a track name or range value still being typed, which is its usual one |
| Save and reopen | Nothing new is saved. Timed saves already wait during a drag out. |

## How to build it

1. **`core/export_smf.py`**
   - **Anything of its own:** a function that says whether a track has any event of its own in a range, or in the whole workspace. `_extract_clips` marks carried settings with a key of `(si, 0, seq)`; anything else counts. Don't use that test on the items `_whole` makes: the clip's number is in that position.
   - **Trim, no notes or lyrics:** in `_concat_segments`, when `content_bounds` is None but a member track has something of its own, keep the full range. Skip it only when there's nothing.
   - **Trim, last lyric:** the segment ends at the lyric's own time, and the end is exclusive. Keep lyrics at an end that Trim set, in the whole, joined and separate paths. Don't let in a lyric at the range's own end, and allow for a segment of zero length, which `_extract_clips` skips today.
   - **Names:** separate `save_exports`' choice of paths from its writing, so the window can ask about them first. Compare names without regard to capitals.
2. **`core/names.py`:** a second function that replaces only the characters a file name can't have on macOS or Windows. Saves use it; drags keep `safe_filename`.
3. **`ui/controller.py`**
   - **Whole track:** build with mode `WHOLE` and `track_ids=[id]`, plus Trim and Simplify. That already ignores mute and solo.
   - **Track ranges:** build with the current mode and copies of the ranges, with the track included in the copies of the unlocked ones. Never change the real ranges.
   - **Give each copy its label before leaving any out.** The exporter numbers unnamed ranges by their place in the list it's given, so a shortened list would turn "Range 3" into "Range 2".
   - **Check for "nothing" first.** Given no ranges, or only zero-length ones, the exporter switches to a whole export, so **Save Track Ranges** would save the whole track.
   - Leave empty results out of separate files. In the joined modes, pass every range, so silent ones keep their length.
4. **`ui/export_panel.py`**
   - `start_track_drag`, beside `start_range_drag` and sharing `_exec_file_drag` and `_label_pixmap`.
   - Catch errors from `write_temp` there, for all three drags.
   - A way to save the range fields being typed.
5. **`ui/track_panel.py`**
   - A small handle widget: open-hand cursor, starts the drag once the pointer passes `startDragDistance`, and clears its own press first, because the release may never arrive. Draw it with `Timeline._paint_drag_arrow`.
   - **Draw it grey, but don't disable it.** A disabled widget gets no mouse events, so it couldn't say why.
   - Use two of them in each header, one in each row, and show one at a time from `resizeEvent`. That avoids moving a widget between layouts while they're being resized.
   - `_fit_info` allows for the handle's width.
   - Call `commit_names()` when the handle is pressed. Pressing it doesn't take the focus from a name field by itself.
   - Choose the grey in `refresh`. That runs for every header on each rebuild, including while the panel is resized, so the check must be quick: stop at the first event found.
   - Send the drag request to the window by a signal, as the timeline does for range arrows.
6. **`ui/main_window.py`**
   - `_add_track_actions` gets the new item in both its normal and mirroring parts.
   - `save_midi` no longer takes tracks: it saves the workspace only. New functions save a track and its ranges, and share the dialog, the replace question and the writing with it.
   - For several files, ask about the real names after the dialog. Try to switch off the dialog's own question (`DontConfirmOverwrite`), as it's about a file that won't be written. The macOS dialog may ignore that; if so, leave it.
   - Save the range fields being typed before the track menu is built.
   - The present messages say to "check the track and range toggles", which don't matter here. Use: "Nothing to export: the clips on this track are muted or empty", "Nothing to export: this track has nothing in the ranges", and "Nothing to export: the track has gone".

## Tests

New file `tests/test_track_drag_out.py`, using `app` and `win` from `test_ui_assembly`, with the native drag stubbed as in `test_range_drag_out.py`:

- The handle gives the whole track from bar 1 in each of the four Export settings, with and without ranges.
- Muted track; track silenced by a solo; one muted clip among several; every clip muted; the empty half of a split clip. Greyed handles still give their message.
- Trim, Simplify and the export channel apply.
- File names: the track's name, one with a "/", one with a ".", and one still being typed on this header and on another. A name too long to write gives a message, not an error.
- Exactly one handle shows, in the right row, below 45, above it, and in a short lane made taller by a controller strip. The file name line fits beside it at the narrowest panel.
- A click shows the hint with no drag and no undo step; right-click opens the track menu; the drag still works after a double-click.
- While mirroring: the handle and both items work, a save during the drag is applied afterwards. A save that removes or empties the track while its menu is open, or removes it between press and drag, is handled.
- **Save This Track…** gives the same file as the handle in every setting.
- **Save Track Ranges:** its wording in each setting; greyed with no ranges, with only a zero-length range, with **Whole workspace**, with nothing in the ranges, and with only a carried program change. A controller, marker or program change inside the range keeps it available. A range position being typed is saved before the menu is built.
- Unlocked ranges with the track muted or another soloed; locked ranges with it ticked and unticked. The real ranges are unchanged afterwards.
- Concatenated keeps silent ranges' length, and Trim removes them. Separate files leaves empty ones out, and the names are right for one file and several, including an unnamed third range when the first two are left out.

In the existing export tests (`test_export.py`, `test_range_exclusion.py`, `test_export_assembly.py`), for every mode they affect:

- Trim with a range that holds only controllers, and one with only markers: kept at full length. One with nothing: removed.
- Trim on a track with two lyrics keeps both, and on a track with one lyric keeps it. A lyric exactly at the range's own end stays out.
- Separate files: the question lists only files that exist, "no" writes nothing, and "Verse" and "verse" give two files.

Existing tests that change:

| File | Why |
|---|---|
| `test_track_menu.py` | The menu's items, and the message when the track has gone |
| `test_mirror_mode.py` | The menu's items, and one test that calls `save_midi` with a track |

If any other fails, including the saved export fixtures, tell the owner why before editing it.

Run the full suite four times.

## Documents, on the feature branch

- **README:** the track panel and track menu descriptions, the drag-out step, mirror mode's list of what the menu holds, the "File names" paragraph, and the quick reference. Say that **Save This Track…** now always saves the whole track, and that tracks saved one by one only line up with Trim off.
- **Screenshots:** every picture with a track header changes. Remake them with `tools/make_readme_screenshots.py`.
- **[APP.md](../../APP.md):** the **Save This Track**, **Trim silence**, **Drag out** and **Mirror mode** rows, a row for **Save Track Ranges**, "Not in the app" (one track can now be dragged out; one clip still can't), and **Features**.
- **[TEST_CHECKLIST.md](../../development/TEST_CHECKLIST.md):** the steps below.
- **Release notes for 0.6.0:** the change to **Save This Track…**, as people may rely on it, and the fixes to every export. They're written at release time, so put it in the pull request's description too.
- **When finished:** remove the roadmap entry, and "Trim silence drops a lyric at the end" from its faults list, and delete this plan.

## Manual checks for the owner

For **Being tested now**. The builder tries each step first, or marks it "not tried".

1. Drag a track's handle into Cubase and drop it at bar 1. One track arrives, named after it, with its parts at the right bars. The same in Reason.
2. Set two ranges, then drag the handle again: still the whole track.
3. In a Reason song with many muted clips, drag a track into a DAW: only the clips that aren't muted arrive. Mute the whole track and drag again: the same result.
4. Drag a handle to a Finder folder: the file is named after the track.
5. Make the lanes as short as they go: the handle moves up beside ✕. Make them tall again: it goes back beside the controller box. It's easy to grab in both places.
6. With ranges set and Trim off, open the track menu under each Export setting and use **Save Track Ranges**. Import the concatenated files of two tracks, saved one by one, at bar 1: they line up.
7. Save a track's ranges as separate files twice, to the same folder: the second time, the app asks before replacing them. The same with **Save MIDI…**.
8. Turn Trim on and drag out a track with lyrics: the last word is there.
9. While mirroring, drag a track out.

## Building it

**Recommended model: Opus 5.5**, for the owner to confirm. Most of it reuses the range arrow's drag code, but the two Trim fixes change the code that cuts every export, where a small mistake would be easy to miss. Build it in one part, in a separate session.
