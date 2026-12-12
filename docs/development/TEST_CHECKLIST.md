# Manual Test Checklist

Hand tests: sections 1–8 cover the core workflow, and each feature adds its own section (8a, 8b, …) before section 9, headed with its branch. Section 9 checks New, section 10 is a quick regression pass, and section 11 is the Windows pass at release time.

Wherever a step changes something, also check that one ⌘Z undoes the whole step.

Record interop results (does a drag work with an app at all) in the README checklist, and the detail in [INTEROP_FINDINGS.md](../investigation/INTEROP_FINDINGS.md). Don't claim compatibility until it has actually been tested.

## 1. Drop placement (single file, one track)

- [x] While you drag over the window, the insertion cursor and label follow the mouse and snap to beats. Holding Shift turns snapping off.
- [x] Drop on a lane whose track has the **same name** (try different capitals and extra spaces): the clip lands on that track at the cursor time.
- [x] Drop on a lane with a **different name**: you get a new track at the cursor time, and the label says *nothing matches “…”* and why (wording changed 2026-11-10; was *names differ*).
- [x] Drop on a track you've **renamed**: it still matches the original name.
- [x] Drop on a **track header**: it lands at bar 1 under the same name rules.
- [x] Drop on the **blank area below the tracks**: new track at the cursor time, shown with a dashed box.
- [x] Drop on the **export panel or elsewhere**: new track at bar 1.
- [x] Drop onto an **empty workspace**: it works, and the tempo comes from the dropped file.

## 2. Multi-track file

- [x] Drop a Staccato round-trip file on one of its matching tracks. Every same-named track gets its clip, and any leftover tracks become new tracks. The label lists the track names.
- [x] Drop the same file on a **track that doesn't match**: everything becomes new tracks.
- [x] Drop it on a **blank area**: everything becomes new tracks.
- [x] At the **same position with the same lengths**, the existing clips are replaced (no red tint). The message says "replacing N".
- [x] At a **shifted position**, or with a **different length**, both clips stay and the overlap is tinted red.
- [x] One ⌘Z restores the replaced clips.

## 3. Several files at once (Finder multi-select)

- [x] The dialog appears only for several **files**, not for one file with several tracks.
- [x] **End to End** (changed 2026-11-10): the files are laid in sequence from the cursor on **one** new track named after the first file's track, whatever the names. The dialog says the track's name. Multi-track files line up by position (first tracks together, second tracks together, …).
- [x] After End to End with the `samples/assembly/bass_part_*` files, every clip's notes draw **inside** the clip, high and low parts alike (fixed 2026-11-10: wide pitch ranges used to overflow the lane). Also check a drum track and a small lane height.
- [x] **All at Cursor**: each file starts at the cursor on its own tracks.
- [x] **Cancel** imports nothing. Check the source app isn't left hanging.
- [x] Dropped on a matching lane: the name-matching rules from sections 1 and 2 still apply.

## 4. DAW workflow (the real use case)

- [x] Drag parts out of Cubase **one at a time** and drop each on its matching track at the right bar. Do this for several tracks.

Reason and RapidComposer can't drag MIDI out (they only export files), so they have no drag test here.

## 5. Moving and copying clips

- [x] **Option-drag** moves a clip in time, and onto another track.
- [x] **Option-drag below the last track** creates a new track. Also drag through another lane first; the new track should keep the **original** track's name. A clip that is alone on the last track stays put (a new track would look identical); Option-⌘ (copy) still makes one.
- [x] **Option-Shift-drag** changes track but keeps the clip's time.
- [x] **Option-⌘-drag** copies; the original stays put.
- [x] A track left with no clips is removed, and ⌘Z undoes the whole move (the track comes back with its clip).
- [x] Dragging near the edge of the view scrolls it.
- [x] Try all of the above with a **trackpad** as well as a mouse.
- [x] A plain drag (no modifiers) still creates and edits ranges as before.

## 6. Clip right-click menu

- [x] **Duplicate Clip** places the copy straight after the original.
- [x] **Butt Against Previous Clip** closes the gap. It does nothing on the first clip.
- [x] **Move Clip to Track ▸** moves it to an existing track, or to a **New Track**.
- [x] **Delete Clip** removes it. Deleting the last clip removes the track.
- [x] The **Track ▸** submenu offers the usual track operations.
- [x] **Solo for Export**, then right-click the soloed track ▸ **Unsolo**: the previous track selection comes back. Soloing another track in between still restores the original selection.

## 7. Track operations

- [x] **Merge Into ▸** another track puts all the clips on the target track and removes the source track.
- [x] The track header shows "N clips · M sources" for a mixed track.
- [x] **Source Info** is a proper dialog: track summary, a table of clips (position, channels, notes, source), and the sources with their details. Clicking a clip selects its source; Show in Folder opens the file's folder.
- [x] **Source Info overflow:** use a source with a long path, many original tracks and warnings. Resize the dialog and move both dividers; check every value is readable by scrolling the details, and Show in Folder and Close remain accessible. Check larger system fonts too.
- [x] **Source Info selection/copy:** copy a wrapped path and confirm it has no added line breaks. Scroll down, then select another source (directly and through a clip); its details should start at the top.
- [x] Rename, reorder, remove, solo and the export checkbox still work on assembled tracks.

## 8. Export of assembled tracks

The default export mode is now **Ranges · rebase & concatenate** (2026-11-10). Check the export mode before each test.

- [x] Use **Save MIDI…** and **Drag MIDI out** into Cubase and Staccato. Clips from several sources arrive on one track, in the right places.
- [x] Overlapping clips export with both clips' notes merged, and there are no stuck notes.
- [x] Combine sources with **different PPQ** (e.g. Cubase + Reason): the timing is still correct.
- [x] A clip moved to a track with **another MIDI channel** keeps its own channel. This is expected for now (DESIGN_NOTES Risk 9); just note how the DAW handles it. *Reason 14 splits such a track into one track per channel (2026-11-10).*
- [x] Range export across clip joins: notes at the edges are cut cleanly, and a rebased range lands at the drop position.

## 8a. Per-range track exclusion (`feature/range-track-exclusion`)

- [x] Draw a range: each lane gets a checkbox at the range's inner left edge, ticked to match the track toggles (an off track starts unticked).
- [x] Click a checkbox: it untick/ticks, the lane section inside the range is hatched/clear, and ⌘Z undoes it. Two quick clicks flip it twice and don't open the range editor.
- [x] Change a track toggle after drawing the range: the range's checkboxes don't change.
- [x] Turn a track off but leave it ticked in a range: its notes from that range are still exported.
- [x] Rebase with two ranges, a track excluded from the first: in the DAW its notes appear only in the second range's part, at the right position.
- [x] Separate: each file holds only the tracks ticked in its range; a range with nothing ticked gives no file.
- [x] A track unticked in every range is missing from the file (and from the "N of M tracks" counts).
- [x] Whole export ignores the range checkboxes and uses the track toggles.
- [x] A very narrow range shows no checkboxes; right-click it: the track list, Include All, Exclude All and Reset to Track Toggles all work.
- [x] Drop a new file after drawing a range: its track is ticked in the range. Option-drag a clip from an excluded track to a new track: the new track is unticked.
- [x] The bottom panel shows "N of M tracks" for the selected range.

## 8b. Studio round fixes (2026-11-10)

- [x] Two named ranges, several tracks, Rebase: the Save dialog and the dragged file are named "Verse + Chorus".
- [x] Two ranges with the same name, Separate drag: both files arrive (the second gets " (2)").
- [x] Switch a track off while a range includes it: its clips are in colour inside the range, grey outside.
- [x] Option-click a track toggle: the track and its checkbox in every range change together; ⌘Z undoes both. A plain click still changes only the track.
- [x] Round trip (studio report, not reproduced on the dev Mac): open `samples/assembly/seven_tracks_A-G.mid`, draw three ranges, tick A B / C D / E F, Separate, drag out to Finder, ⌘N, then drop each file in turn onto track A. Expect A B, then C D added, then E F added, each with its own notes. If it goes wrong, keep the files and note the exact drop spot.
- [x] Scroll the track list vertically: headers disappear under the "TRACKS n/m" band instead of drawing over it.

## 8c. Studio round fixes 2 (2026-11-10)

- [x] ⌥ + mouse wheel changes lane height gently: one wheel notch is a small step (half or less of before), and a trackpad stroke no longer jumps.
- [x] Separate drag: files are named by their range alone ("Verse.mid", "Chorus.mid"); two ranges with the same name give "Dank.mid" and "Dank (2).mid". Save MIDI… in Separate mode still appends the range name to the name you type.
- [x] New `samples/assembly/seven_tracks_A-G.mid`: 12 bars in three 4-bar sections. Each track has its own shape (A rising, B falling, C zigzag, D chord, E long note, F long-short-short, G high-low), played once per bar in bars 1–4, twice in 5–8, three times in 9–12. Round trip: three ranges on the sections (bars 1–5, 5–9, 9–13), tick A B / C D / E F, Separate, drag out, ⌘N, drop each file onto track A. Check by eye that A B show one repeat per bar, C D two, E F three.
- [x] Staccato round trip with a new generation: open the Staccato song, export or drag some tracks to Staccato, generate, and drag the result back onto one of its tracks. Tracks named "part - <new song>" land on the matching "part - <old song>" tracks; the status bar says "matched ignoring song titles …". (Built test: tests/test_song_matching.py, from the Industrial EBM Anthem sample renamed the way Staccato did.)
- [x] Two DAW clips named "Lead - Verse" and "Lead - Chorus": dropping the second onto the first's track makes a new track (not a song title).
- [x] Exports now carry the song title. Every MIDI file has a first track that holds only the tempo and time signature; MIDI Interchange now names that track after the song ("Industrial EBM Anthem") when all the exported clips come from one song, as Staccato's own files do. Check that apps don't mind: open the Staccato song, drag it out whole into Cubase, Logic and Reason, and check each gets the same tracks and tempo as before, with no extra empty track called "Industrial EBM Anthem". (Note if an app shows the name somewhere, e.g. as a song or marker title.)
- [x] Staccato round trip again (round 2 failed with the drop on Heavy EBM Drums; not reproduced on the dev Mac with the same files and steps, round 3 adds the reason to the message): open the Staccato song, drag a new Staccato generation onto Heavy EBM Drums. While dragging, the preview says "Onto “Heavy EBM Drums - …” …"; after the drop, the parts land on their tracks and the status bar says "matched ignoring song titles …". **If it makes new tracks instead, copy down the status bar message**: it now ends "new because nothing matches “…” (…)" with the file's and the track's song titles.
- [x] The preview and the result always agree: whatever the cursor says before you let go ("Onto …" or "New track(s) …: nothing matches …") is what happens.

## 8d. Clip edge trims (`feature/clip-edge-trims`)

- [x] ⌥-hover a clip's left or right edge: the cursor turns to ↔. Without ⌥ nothing changes, and a plain drag there makes a range.
- [x] ⌥-drag the right edge in: the clip shortens and its notes are cut at the edge. Drag it back out: it stops at where the clip originally ended. Same for the left edge and the original start.
- [x] The edge snaps to the grid; hold Shift to place it freely. The two edges can't cross.
- [x] One ⌘Z undoes a whole trim drag. Right-click a trimmed clip ▸ **Restore Full Clip** (the item isn't there on an untrimmed clip); ⌘Z brings the trim back.
- [x] Trim a clip so an edge falls inside a long note, then **drag out to a DAW** (try Cubase and Reason): the note starts at the edge (or is missing if that option is turned off in code), a note over the right edge ends at it, and nothing hangs. Check the instrument sound (program, volume) is right at the start.
- [x] Move, ⌥⌘-copy, Duplicate, Butt Against Previous and Merge Into keep the trim. Butting uses the trimmed start.
- [x] Zoom far out so a clip is only a few pixels wide: ⌥-drag moves it instead of trimming.
- [x] Drop a file onto a trimmed clip's exact visible start and end: it replaces it.
- [x] Hold a trim drag past the clip's original end with the pointer at the window edge: the view doesn't scroll. Then zoom in so the original end is off screen: the drag does scroll, so you can reach it.

## 8e. About box (`feature/about-box`)

- [x] Click **About** at the right end of the toolbar: a dialog opens with the icon, "MIDI Interchange", the version, the description, "© 2026 Andy Buchanan" and the GitHub link.
- [x] Click the link: the GitHub page opens in the default browser.
- [x] OK, Return and Esc each close the dialog.
- [x] Resize the window: the About button stays at the right edge.
- [x] Repeat in the packaged app (the icon still shows).
- [x] Windows, at release: check the same button.

## 8f. Drag-in auto-scroll (`feature/drag-in-autoscroll`)

- [x] Drag a MIDI part from Cubase (or a MIDI file from Finder) over the timeline's rightmost 20 px and hold still: it scrolls, the insertion label follows, and the timeline keeps growing beyond its old end. Repeat at the left edge to scroll back.
- [x] Drop late in the song: the clip lands at the indicated time, stays in view, and the timeline ends at the content end plus normal padding. Scroll far right, then back left before dropping: the timeline doesn't keep the furthest drag reach.
- [x] Repeat the long drag and leave the window: scrolling stops, timeline length and horizontal scroll return to where they were before the drag. Re-enter and check a fresh drag works.

Esc cancellation failed in the studio and is deferred to [future work](../ROADMAP.md#later-after-more-real-world-use) by agreement (2026-11-12), outside this feature's completion checks. Finder → Finder cancels; Finder → MIDI Interchange, Cubase → Finder and Cubase → MIDI Interchange do not. The automated drag-leave test doesn't cover native Esc cancellation.

- [x] Drag a file whose destination lane is above or below the visible tracks: the fixed timeline ruler still shows the drop time with an amber line and triangle. Move the pointer and auto-scroll; the ruler marker follows. Drop or leave the window: the marker disappears. (Studio retest passed, 2026-11-12.)
- [x] Move the pointer over the track headers or export panel during the drag: auto-scroll stops and the usual drop placement applies.
- [x] Drop several files, Cancel the "Place dropped files" dialog, and check the view returns to where it was before the drag.
- [x] Option-drag an existing clip past the end: the timeline grows. Draw or resize a range past the end too. Release: only the normal content/range padding remains. Check trim scrolling still stops at the clip's original extent.

## 8g. Mute, solo and range track locks (`feature/mute-solo`)

- [x] Track M/S buttons toggle mute/solo. Several solos work together. Option-click S solos only that track; repeat on the only solo to unsolo it.
- [x] Mute a track, solo it, then unsolo it: it exports during solo and returns to muted afterwards. Its M indication is greyed while solo overrides it. Compare the display with Cubase.
- [x] Mute a soloed track: solo clears. Unmute it: solo stays off. Option-click M applies the clicked track's new mute state to all tracks; muting all clears all solos.
- [x] The boxed M/S buttons above the tracks light when needed and clear all mutes/solos. Clear mutes also clears a mute remembered under solo; unsolo afterwards leaves that track unmuted.
- [x] Create a range: its greyed checkboxes show the current global M/S result. Clicking them changes nothing. Changing track/global M/S updates all unlocked ranges.
- [x] Click the padlock in the range header: the range locks and its checkboxes become editable. Global M/S changes leave its track choices alone. Click again: the range immediately follows global M/S and its checkboxes become greyed.
- [x] Right-click a range: Include All/Exclude All lock it and apply the choice; Unlock resumes following global M/S. Check a narrow range through its context menu. (Individual track menu entries removed in feedback follow-up.)
- [x] Import a new track: it is included in locked ranges and follows global M/S in unlocked ones. Repeat while solo is active.
- [x] Lane colours inside ranges match their actual export choices, including a globally muted track included in a locked range. Outside ranges, colours follow global M/S.
- [x] Save and drag whole and range exports to Cubase and Reason, using Preserve, Rebase and Separate. Check track membership and notes, especially locked ranges that override global M/S.
- [x] Undo/redo each action: global changes and their unlocked-range updates undo together; locks, manual track choices and remembered mutes restore correctly.

## 8h. Mute/solo studio feedback retest

The original section 8g checks passed locally. These follow-up changes also passed manual retesting:

- [x] Track and global S controls light red; M remains yellow/orange.
- [x] Only a mute remembered under that track's solo: the top M stays unlit. A separate explicit mute lights it. Clear mutes still clears hidden mutes; unsolo afterwards leaves the track unmuted.
- [x] About shows version 0.2.2.
- [x] Range right-click menu has no individual track entries or "Tracks in this range" heading. Edit, Delete, Include All, Exclude All and Unlock remain.
- [x] Add tracks by drag-in/import and by moving/copying a clip to a new track, including from a muted source: each new track is unmuted and included. With solo already active it joins the solo group; with no solo active it stays non-soloed. Check locked/unlocked ranges and undo/redo.

## 8i. Track export channel (`feature/track-export-channel`)

- [x] Colour/M/S boxes match in size. M and S touch, on tracks and in the top panel, with a small gap between the colour box and track M/S. Check a narrow track panel.
- [x] Click the colour box: a compact palette and Export MIDI channel submenu appear. Select a palette colour; open More colours and accept/cancel. Esc or clicking outside dismisses the popup without a change. Each accepted change is one undo step; choosing the current setting is a no-op.
- [x] Original channels leaves the colour box blank. Overrides 1–16 appear centred in contrasting black/white text, including light, dark and yellow colours. The tooltip explains the selected channel. The source-channel information stays unchanged.
- [x] Assemble clips from different sources/channels on one track. With Original channels, Save and drag preserve their channels. Select 1, 10 and 16 and repeat into Cubase and Reason: all notes, controllers, programs and pressure use the override. Check Whole, Preserve, Rebase and Separate modes, including trim/range edges.
- [x] Return to Original channels: original channel behaviour returns. Mute/solo, range locks, track choices, timing and filenames still work.
- [x] Move/copy clips between tracks with different overrides: destination setting applies. A newly created/imported track starts at Original channels. Undo/redo restores channel settings and the header number, independently of colour.

## 8j. Session persistence (`feature/session-persistence`)

Run from source with `.venv/bin/python main.py`; no build is needed. Persistence is on by default. The Windows checks need a packaged Windows build and are needed before release, not before merge.

- [x] Assemble several sources: move/copy clips, trim edges, rename/recolour tracks, set a channel override and a tempo source. Add named/unnamed ranges, including a locked range with an independent selection. Set mute/solo with a remembered mute under solo. Quit and reopen: everything returns correctly.
- [x] Change export mode, trim-silence setting, snap, selected range, zoom, lane height and scroll. Quit/reopen: settings and view return (scroll clamps if the window is smaller), with Undo/Redo initially unavailable.
- [x] Use the real Cubase lyric clip and a temporary DAW drag. After quitting, move/remove the original input files or temp file; reopen and verify the restored clips, lyrics and exports in the DAW.
The following checks are automated in `tests/test_session.py` and `tests/test_single_instance.py`; no manual repetition is required: byte-for-byte export comparisons in all four modes (including channel overrides and locked ranges), checkpoint timing and activity deferral, save ordering on exit, New/undo, range recalculation, corrupt-session handling and notices, rejected-file cleanup, deferred close, concurrent file handoff and recovery of a dead owner's lock.

Remaining macOS hands-on checks (use your normal workspace):

- [x] Make an edit and quit immediately, then reopen. Confirm the latest edit is present. Repeat while a track or range name is still being edited.
- [x] With the source app running, run `.venv/bin/python main.py "path/to/file.mid"` from another terminal in the repository. The file joins the existing window. Run `.venv/bin/python main.py` without files: the existing window comes forward.
- [x] During an ordinary Cubase drag/drop, request Quit. Finish the operation: the app closes by itself, and the imported clip/latest edits return on reopening. Passed for drag/drop. All current dialogs are modal and Cmd-Q is ineffective while they are open; deferred Quit through those dialogs is not a manual test.
- [x] During normal use with a large workspace, note any pauses or interference with dragging, scrolling or editing. No timed two-minute exercise is required.

Optional native crash smoke check (automated recovery logic is already covered): force-quit once, then reopen. Confirm the app starts normally without manually deleting a lock file; with a checkpoint present, it reports recovery.

macOS Finder integration (requires an app bundle built from this branch; pending packaged-app testing):

Finder's Open With may select the older installed app in Applications. A source launch does not update that bundle. Use a bundle built from this branch and explicitly select that bundle for these checks.

- [x] With the current branch's bundle running, use Finder's Open With to open a MIDI file in that same bundle. The file joins the existing window.
- [x] Launch that same bundle again without files: the existing window comes forward.

Windows (packaged build, release time):

- [x] Explorer *Open with* on several selected files: one window, every file imported once.
- [x] Open more files while the app runs, and while it is still starting: each import happens once.
- [x] End the task in Task Manager, then relaunch: the crash notice shows and the lock is recovered with no manual deletion.
- [x] The installer upgrading over a previous version keeps the session. Uninstalling leaves the session in AppData, so reinstalling restores it.

The three Windows-only automated tests run in the full `pytest` run on Windows and are skipped elsewhere. To run just them on Windows (expect `3 passed, 66 deselected`; on macOS they report `3 skipped`):

```powershell
.venv\Scripts\python -m pytest -v -rs -k windows tests\test_session.py tests\test_single_instance.py
```

Notes/failures:

## 8k. Timeline management (`feature/timeline-management`)

- [x] Right-click the ruler and the tempo row: **Tempo Map ▸** is there, lists each file that has a map with the current one ticked, and switching works. Undo puts the previous map back.
- [x] Track right-click ▸ **Use This Track's Tempo Map** adopts that track's file's map (ticked when it already is the source; undoable). It isn't offered for a track whose file has no tempo map.
- [x] Load two files that both have markers (for example two Staccato or Cubase exports with Transport tracks). Both sets show on the marker row, each in its track's colour, without overlapping the tempo text. Mute one file's marker track: only the other's markers remain; unmute brings them back. Solo another track: the markers follow.
- [x] A track with a very dark colour (black, or a dark preset) still shows readable markers.
- [x] With no markers loaded the header is just the ruler, tempo row and range strip. Importing a file with markers adds the marker row; the lanes and the track panel move down together. Undo removes it.
- [x] Toggle **Markers** on the toolbar (and Timing ▸ Show Markers): the header shrinks and grows, markers still show in their lanes, and the exported file still contains them. Quit and reopen (the workspace starts empty on this branch, as the session isn't kept yet): the Markers button is still in the state you left it, and importing a file with markers shows or hides the row to match.
- [x] Drag a file with markers into a workspace without any: the header grows after the drop, not during it. Create, resize and move ranges, drag clips and drop files with and without the marker row.

## 8l. Clip splitting (`feature/clip-splitting`)

Clip-splitting checks also passed on Windows.

Use Cmd/Option on macOS; Ctrl/Alt on Windows. Windows checks are done before release under the usual platform policy.

- [x] Hold Cmd/Ctrl over a clip: scissors and a snapped vertical preview appear. Change modifiers without moving the pointer; releasing Cmd/Ctrl or leaving the clip clears the preview. Click to split; both pieces stay adjacent. Undo/Redo reverses/restores the split in one step.
- [x] Add Shift to split off-grid. A cut at an edge or too close to it does nothing and adds no undo step. Try splitting an already trimmed clip.
- [x] Opt/Alt shows a move arrow and moves; at a trimmable edge it shows resize and trims. Opt/Alt + Cmd/Ctrl shows a move arrow with a plus and copies, including from an edge. Plain range gestures still work.
- [x] Move one half and use Restore Full Clip on it: it can recover the original full extent independently of its neighbour.
- [x] Drag a split clip pair into a DAW and listen to a sustained note crossing the split: it releases and restarts at the split.

- [x] With Shift held, move and copy horizontally on the source track: movement is unsnapped. Cross to another track or below the lanes: the original time is preserved. Return to the source track: unsnapped movement resumes. Release Shift: normal snap returns. Undo reverses the whole gesture.

Automated tests cover exact MIDI boundaries, note ordering, all four export modes, channel overrides, locked exclusions, shared session data, invalid cuts, modifier dispatch and undo/redo. No manual file comparison is needed.

## 8m. DAWproject import (`feature/direct-daw-import-dawproject`)

Partially done; the rest is deferred by agreement (2026-11-14). Steps that were only partly checked stay unticked. Implementation and known limitations: [the DAWproject plan](../plans/0.4.0/dawproject-import.md).

- [x] Open and drag each of the three supplied Cubase project sets (`samples/project-sets`) into an empty workspace. Inspect clip positions, Source Info (format, application, size, tempo changes) and the warnings for skipped content.
- [x] Ditty's disabled clips stay visible and silent, drawn with thin crosses through them. Toggle with the right-click Mute/Unmute Clip and with the M key while the pointer is over a clip; duplicate, split, move and trim a muted clip; check undo/redo.
- [x] Unmute one of Ditty's clips and export, then undo and repeat with a locked range and with track solo. Export muted clips through every mode, with track solo and locked ranges: clip mute must still exclude them.
- [x] Save and relaunch after moving the original DAWproject elsewhere. Events, trims, source details, mute and export all survive.
- [x] Verify GA & Padshop's imported tempo changes in Cubase. Listen to and compare the paired exports in Cubase, and explain the discrepancies recorded in the plan.

## 8n. Cubase project import (`feature/direct-daw-import-cubase`)

Use your own Cubase 15/16 projects as well as `samples/project-sets` and `samples/project-cubase-phases`. Implementation, evidence and limitations: [the Cubase plan](../plans/0.4.0/cubase-import.md).

- [x] Open and drag a `.cpr` into an empty workspace, and into one with tracks. Parts land where Cubase shows them (on Cubase's absolute timeline), with their trims, names and channels. Source Info shows "Cubase project", the version and the warnings; a project with blank bars before bar 1 shows a "Display" line and is not shifted.
- [x] Muted parts stay visible and silent; muted and soloed tracks keep their state; tracks in a muted folder arrive muted.
- [x] Shared copies: editing behaviour matches other clips (split, trim, duplicate), and Restore Full Clip works on each.
- [x] A project with tempo changes and a ramp: the tempo map follows Cubase's, with steps through the ramp. Time signatures and markers (including a cycle marker's closing `name |` marker) appear in the marker row.
- [x] Export the import and drag it into Cubase: notes, controllers, pitch bend and program changes sound as in Cubase, except the reported skips (pattern parts, inserts, controller curve shapes). Track transpose is applied and muted notes are left out, as Cubase's export does.
- [x] A project still open in Cubase imports without disturbing it; the `.cpr` is unchanged afterwards.
- [x] A project saved by an older Cubase, or a damaged file, fails with a clear message and leaves the workspace unchanged.
- [x] Save, quit and relaunch with a Cubase import: parts, mute states, source details and the display offset survive.

## 8o. Reason song import (`feature/direct-daw-import-reason`)

Use your own Reason 13/14 songs as well as `samples/reason-probe` and `samples/reason-check`. Implementation, evidence and limitations: [the Reason plan](../plans/0.4.0/reason-import.md).

- [x] Open and drag a `.reason` into an empty workspace, and into one with tracks. Clips land where Reason shows them, one track per sequencer track (lanes merged). Source Info shows "Reason song", the version and the warnings.
- [x] Muted clips, muted lanes and muted Block placements arrive as muted clips (crossed through); a muted track arrives muted.
- [x] A song with Blocks (dec2024-27-02): Block content appears as "Block 1" clips at each placement, the hatched spots in Reason's song view arrive muted, and song clips over Blocks win.
- [x] A song with tempo and time-signature clips on the Transport track (r19, Day 15): the tempo map follows Reason's, with 1/32-beat steps through ramps, and returns to the song tempo outside the clips.
- [x] Export the import and drag it into Reason: notes, mod wheel, pitch bend and sustain sound as in Reason, except the reported skips (patterns, device automation, Players). Curved mod wheel and pitch bend (r26, r27) follow Reason's curves.
- [x] A song still open in Reason imports without disturbing it; the `.reason` is unchanged afterwards.
- [x] A song saved by Reason 12 or earlier fails with the re-save message; a damaged file fails cleanly. The workspace is unchanged either way.
- [x] Save, quit and relaunch with a Reason import: clips, mute states and source details survive.

## 8p. Simplify controller data (`feature/simplify-controller-data`)

Plan: [simplify-controller-data](../plans/0.5.0/simplify-controller-data.md). Use a Reason project with dense mod wheel or pitch bend curves.

- [x] The **Simplify controller data** box sits beside Trim in the export panel, is off by default, and its tooltip says it changes the data.
- [x] Export with it off, then on, and open both in Reason: off gives the staircase of points, on gives a few clean points, and the curve looks and sounds the same.
- [x] Same into Cubase: the curve is the same, with far fewer points.
- [x] Drag out with it on, and compare with **Save MIDI…**: the same data.
- [x] Notes, sustain, program changes and tempo are unchanged by the option, in every export mode, with and without ranges.
- [x] With ranges, the controller value at the start of each range is still carried in.
- [x] A deliberate big jump in a controller (a switch-like change) is still a jump.
- [x] Untick it: the export is the same as before it was ever on.

## 8q. Session sources dialog (`feature/session-sources`)

Plan: [session-sources](../plans/0.5.0/session-sources.md). Use two or three imports, including a Cubase or Reason project.

- [x] A bright white **(i)** in a circle sits beside the track count, top left, clear of the M and S boxes. It has the tooltip "Sources in this session". Make the track panel as narrow as it goes, and check it with a three-digit track count, if you have one.
- [x] Click it: a modal dialog lists every source in import order. Each shows its path (Show in Folder works), format and version, import time, tempo and any import warnings.
- [x] **Used by** shows the right tracks with clip counts. Move a clip onto another source's track, and reopen: the counts follow.
- [x] Select a source and press **Solo all source tracks**: the dialog closes and exactly the tracks that source feeds are soloed, all others unsoloed. Undo brings the previous solo state back.
- [x] **Close** and Esc leave everything unchanged.
- [x] A source with no clips (kept as the tempo source) says "No clips (kept for its tempo map)" and its solo button is greyed out.
- [x] With nothing imported, the dialog says "Nothing imported yet."
- [x] Right-click a track ▸ Source Info… still works exactly as before.
- [x] No menu or toolbar entry for Sources: the (i) is the only way in.

## 8r. Controller display (`feature/controller-display`)

Plan: [controller-display](../plans/0.5.0/controller-display.md). Use a Reason song with mod-wheel and pitch-bend curves and a Cubase project with CC data, if you have them.

- [x] The toolbar has a **Controller** list after Markers, set to **Off**, and two icon buttons that are greyed while nothing is shown. View ▸ Controller mirrors the list, with "Overlay on Notes" and "Joined Lines" ticks.
- [x] The list shows exactly what the imports hold: Pitch Bend, Aftertouch, then CCs by number with names. No bank select, RPN/NRPN or mode messages.
- [x] Pick each controller in turn. Curves are drawn as steps and look like the DAW's own lanes. Pitch bend shows a faint centre line.
- [x] The first icon button switches between a lane under the notes and an overlay on them. In Lane mode only the tracks that show the controller grow taller, by a strip under their notes (about 30% of the lane height); the other tracks and their headers keep the normal height. Overlay returns every track to the normal height. The track at the top of the view stays where it is when heights change. The second button switches steps and joined lines. Tooltips name the current state.
- [x] Each track header has a small box under its ✕. It shows CC1, PB or AT for what the track displays, and is empty when the picker is Off.
- [x] Click a track's box: **Follow view (…)**, **None**, then that track's controllers. Choose one: only that track changes, and its box turns red. Undo puts it back, and the picker and buttons don't make undo steps.
- [x] A track without the chosen controller shows nothing.
- [x] Trim a clip in the middle of a curve: the line starts at the held value at the new edge. Export the clip: that first value matches in the DAW.
- [x] A controller that only has data before a clip's trimmed start is still listed and drawn from its carried value.
- [x] Change the lane height (⌥-wheel, ⌘⇧= / ⌘⇧-), including the shortest: tracks showing a controller in Lane mode stay taller than the rest, and their headers grow with them. The box under the ✕ hides on any row under 45 px, so plain tracks can lose theirs at short heights while a track with a strip keeps it.
- [x] Zoom fully out on a long, dense song and scroll: it stays responsive.
- [x] Quit and reopen: picker, both buttons and overrides come back. Choose a controller, delete the only track holding it: the list keeps it greyed as "(none in workspace)", and undo brings it back.
- [x] Export or drag out with the display on and off: the files are the same.
- [x] Right-click a colour box: the menu is unchanged, with no controller entry.

## 8s. Mirror mode (`feature/mirror-mode`)

Plan: [mirror-mode](../plans/0.5.0/mirror-mode.md). Use a Cubase project and a Reason song, a small one and a large one of each. Save in the DAW, then wait a couple of seconds; the status bar should name the time of each re-import. Mirroring writes a log of what the watcher saw and did: **File ▸ Show Mirror Log** opens it (it is `mirror-log.txt` in the app's local data folder, replaced each time mirroring starts). If a save is missed or a clip move doesn't show, note roughly when it happened and keep that file from this run, and copy it across.

- [x] With something in the workspace, **File ▸ Open & Mirror MIDI/Project File…** (and the **Mirror…** toolbar button) pick a Cubase project. The confirmation "Mirroring replaces the workspace." offers Replace Workspace and Cancel; Cancel changes nothing.
- [x] After accepting, the mode is obvious at a glance: cyan frame, cyan banner naming the file with an Unmirror button and a last-updated time, tinted track panel and ruler, the lanes unchanged, "Mirroring …" in the title bar, and the toolbar button filled cyan. The tracks are at bar 1.
- [x] Make two ranges, lock one with a track left out, and mute a track here. In Cubase move a part and save: within about two seconds the timeline updates, the status bar says "re-imported at HH:MM:SS", and the ranges, the lock and the mute are all still there.
- [x] Mute a track here: its M and S buttons get a cyan outline and the tooltip says how it differs from the file. Save in Cubase: the muted track stays muted. Unmute a track the project had muted: it stays unmuted after the next save.
- [x] A track you haven't touched follows Cubase: mute it in Cubase, save, and it mutes here.
- [x] **File ▸ Sync Mutes to File** is greyed when nothing differs. With a difference it resets every track to what Cubase last saved and the outlines go. A track's right-click ▸ **Follow File's Mute/Solo** does just that track, and is greyed when it already matches. Neither makes an undo step.
- [x] Rename a track in Cubase and save: it arrives as a new track and the old one goes (the expected limitation). Add a track and save: it appears, is included in the unlocked range, and has no outline.
- [x] **Drag out** a range into Cubase, and **Save MIDI…**. Both work while mirroring and match a normal workspace.
- [x] Try to edit: Alt-drag a clip, split a clip, ✕ on a track, rename, move a track, a file drop, Open, New, the tempo menus. All are unavailable or do nothing, and Undo and Redo are greyed. Mute, solo, ranges, zoom and the controller list still work.
- [x] Save a large Cubase project and watch: no half-read state appears, and at worst the status bar says it couldn't read it and keeps the last version, then recovers by itself.
- [x] Rename the project file in Finder, then rename it back: "not found; waiting", then a re-import.
- [x] **Unmirror** (the banner button, and File ▸ Unmirror): the workspace stays, editing works, Undo is empty, and further saves in Cubase change nothing here.
- [x] Repeat the save, range and mute checks with a Reason song. Reason writes in place, so also touch the file without changing it (open and save the song without edits): nothing should change here.
- [x] Open & Mirror a plain `.mid` file and re-save it from another app: it re-imports.
- [x] Quit while mirroring and relaunch: an ordinary workspace with the last import and your ranges, not mirroring.
- [x] Leave it mirroring for a long session (an hour of normal work in the DAW, with a dozen saves): the app stays responsive and its memory stays steady. *(Deferred by the owner to release-time testing, 2026-11-23.)*
- [x] A track's controller display (the CC box on its header) can be changed while mirroring, and the choice survives the next save.

## 8t. Cubase disabled tracks (`feature/cubase-disabled-tracks`)

Plan: [cubase-disabled-tracks](../plans/0.5.0/cubase-disabled-tracks.md). Fixtures: `samples/project-cubase-phases/DTracks/` (already in this checkout). Cubase's Disable Track is not mute.

- [x] Drag `d1.cpr` in: "Pianoteq 9 B" is absent, A and C are there, and the import notes (and Source Info, Warnings) say `Track "Pianoteq 9 B" is disabled in Cubase; not imported`. Same for `d2.cpr` (B also muted).
- [x] Drag `d4.cpr` (B hidden) in: all three tracks arrive and Source Info says B is hidden in Cubase.
- [x] Drag `d0.cpr` and `d5.cpr` (B enabled, d5 after being disabled): all three tracks, no disabled note.
- [x] Drag `d6.cpr`, `d7.cpr`, `d8.cpr`, `d9.cpr`, `d10.cpr` and `d11.cpr` in: each fails with "N track(s) in the project is/are disabled in Cubase, and no other track could be imported, so nothing was imported" (N is 2 for d10, which has a disabled audio and instrument track; 1 for the others), with the other notes (Pattern Editor for d7, audio for d10) after it. `d8` says disabled, not linear time base. Nothing is added to the workspace.
- [x] `d9 baseline.cpr` (enabled audio only) fails with the usual "no supported MIDI parts or markers".
- [x] Mirror a copy of `d0.cpr` in Cubase's own project: disable a track and save, and it leaves the palette; re-enable and save, and it comes back as a new track. The other tracks keep their ranges, locks and mutes.
- [x] Mirror a project, then disable every MIDI/instrument track and save: the palette empties (no tracks is a true mirror of that save), the banner says "No importable tracks in the current save" (not "Last read failed"), and the status bar says no importable tracks. Re-enable a track and save: the tracks come back as new tracks and the banner text goes.
- [x] **Spot fix (mirror mode):** while mirroring, click the CC box on a track's header: the controller menu opens. Pick a controller, save in Cubase, and the choice is still there after the re-import. (The box was greyed out while mirroring, against the agreed rule; the earlier mirror-mode item for this was failing for that reason.)
- [x] Open a big project with many disabled tracks (`orchestral-import-test-01.cpr`, `BBCSO_Woodwinds101`): only the enabled tracks arrive (25 and 17, each including the Markers track), and they match what Cubase plays.

## 8u. Cubase linear time-base tracks (`feature/cubase-linear-tracks`)

Plan: [cubase-linear-tracks](../plans/0.5.0/cubase-linear-tracks.md). Fixtures: `samples/project-cubase-phases/DTracks/d8 baseline.cpr` (with `d8 baseline.midi`) and `Tier 3/Cubase16/c26.cpr`, already in this checkout. A linear track stores seconds; Cubase's MIDI export converts them at the project's tempo as saved.

- [x] Drag `d8 baseline.cpr` in: two tracks, "linear" and "musical", each with **two clips** (no third clip on "musical"). Set side by side with the Cubase window, the linear track's clips are shorter than the musical track's, and its second clip starts earlier (about three beats before the musical track's second clip). In Cubase's window the same two differences show.
- [x] Source Info for `d8 baseline.cpr`, Warnings: `Track "linear" was on Cubase's linear time base; its positions are converted at the project's tempo` appears once, and nothing like it for "musical".
- [x] Drag `c26.cpr` in: the Lead track now arrives (it was skipped before), four notes after the tempo ramp, and Source Info has the same note for "Lead" only. The Tempo ramp note is still there.
- [x] Export `d8 baseline.cpr`'s two tracks as a MIDI file and open it next to `d8 baseline.midi` (Cubase's own export, from the same project) in a DAW: the two files look the same, track for track, notes and clips lining up.
- [x] Drag `d8.cpr` in: still fails saying the track is disabled, not linear.
- [x] Mirror a copy of `d8 baseline.cpr`: both tracks arrive; if you change the project tempo in Cubase and save, the linear track's clips move and the musical track's do not.

## 8v. Per-range drag-out (`feature/per-range-drag-out`)

Plan: [per-range-drag-out](../plans/0.6.0/per-range-drag-out.md). Use a project with several tracks, and make at least three ranges; name some and leave at least the third unnamed.

- [x] Every range has an arrow at the right-hand end of its header, including when there is only one range. The range label stops short of it. The pointer over it is an open hand, with the tooltip "Drag this range out as MIDI".
- [x] Drag one range of several into **Cubase**: only that range arrives, at the drop point, with the right name and tracks.
- [x] The same into **Reason**.
- [x] With the Export list on each of the four modes (including Whole workspace and keep positions), drag a range that doesn't start at bar 1: the file still starts at bar 1 and holds that range only.
- [x] Lock a range and leave a track out, then drag its arrow into Cubase and into Reason: it carries the range's own tracks. An unlocked range follows mute and solo.
- [x] Drag a named range and the unnamed third range to Finder: the files are named after the range (`Range 3.mid` for the third). The drag image is a small tile with the range's label, and the status bar names the file dragged.
- [x] Tick **Trim leading/trailing silence**, then **Simplify controller data**: each applies to a range dragged by its arrow.
- [x] A click on the arrow without dragging selects the range, and the status bar says to drag the arrow. The range doesn't move or resize, and Undo has no new step. A double-click doesn't open Edit Range; a right-click gives the usual range menu.
- [x] A narrow range shows the padlock and no arrow; zoom in and the arrow appears. A long range scrolled so its right end is off screen has the arrow at the right of the visible part. The right edge can still be dragged to resize.
- [x] Overlapping ranges: the arrows you can reach drag the range they belong to.
- [x] Lock a range and exclude all tracks: the arrow is greyed, its tooltip says why, and dragging it reports "Nothing to export".
- [x] Press Esc during the drag, or drop back on the app: nothing changes. Afterwards the timeline behaves normally (no range stuck to the pointer).
- [x] While mirroring, drag a range out by its arrow. If a save arrives mid-drag, it is applied afterwards.
- [x] The **Drag MIDI out** tile and **Save MIDI…** behave as before.

## 8w. Chord track, part A (`feature/chord-track`)

Plan: [chord-track](../plans/0.6.0/chord-track.md). Part A: tag a marker/text track as a chord track, and export it as marker events or as block chords.

**Reading Cubase's own chord track is part B, in section 8x.**

**Test files** are in `samples/chord-track/`. They are stand-ins made for this section, not from a DAW:
- `chords-as-markers.mid` and `chords-as-text.mid`: a **Chords** track with eight chords, one per bar (C, Am7, F, G7/B, Cmaj7, Dm/F, X, G7), and a **Melody** track.
- `chords-75-percent.mid`: a **Sections** track of 8 events, 6 of them chords (Intro and Verse are not).
- `chords-too-few.mid`: a **Sections** track of 8 events, only 4 of them chords.
- `chords-notations.mid`: twelve different spellings of chords.
- `mirror-v1/Song.mid` and `mirror-v2/Song.mid`: for the mirror steps (see there).

**How to work through it.** Start each group with File ▸ New, then open only the file the group names, unless a step says otherwise. Open a track's actions (**Chord Track**, **Export Chords As**, **Save This Track…**) by clicking its colour box, or right-clicking its header (not its lane). "Save this track" means **Save This Track…** there. Note names use C3 = MIDI 60 (middle C), as Cubase and Reason do. Where a step changes something, ⌘Z should undo the whole step.

**Round 1 (owner, 2026-12-06).** Ticks and comments from the first version of this section are kept below where the step is the same. Steps marked *new* are not yet run, and so is all of group 5b. Round 1 findings that changed the design:
- Greyed-out tag item, with the reason as a tooltip, replaced the refusal message. The status bar shows nothing on hover: accepted.
- Reason ignores markers and text events in imported MIDI. Cubase turns marker events back into a marker track and ignores text events completely.
- Markers and block chords must be exportable together: built since (group 5b, new).
- The previous step "Edit the file's chord names in another tool" could not be done and is replaced by a file swap in Finder.

**1. Tagging** (`chords-as-markers.mid`)
- [x] The tracks are **Chords** and **Melody**. The Chords track has no CHORDS tag, and its eight chord names show in the marker row under the ruler.
- [x] Right-click Chords ▸ **Chord Track**: the menu item is ticked, the track header turns violet with a **CHORDS** tag, and the track moves to the top of the list.
- [x] The marker row under the ruler is gone (nothing else in the file holds markers).
- [x] The Chords lane shows eight boxes in order, named C, Am7, F, G7/B, Cmaj7, Dm/F, X, G7. X is in bar 7.
- [x] The track's colour button shows a tooltip saying the colour is fixed and naming the export channel. Its menu has no colour swatches and no "More colours…". The export channel choices are still there.
- [x] Right-click Chords ▸ **Chord Track** again: the violet and the CHORDS tag go, the track returns to its original place, and the eight names are back in the marker row.
- [x] ⌘Z after tagging puts the track back untagged. ⌘Z after untagging makes it a chord track again.

**2. Which tracks can be tagged**
- [x] Right-click **Melody** (in `chords-as-markers.mid`): **Chord Track** is greyed out. Hovering it shows the tooltip "Only a track that holds just markers or text can be a chord track".
- [x] In `chords-too-few.mid`, right-click **Sections**: **Chord Track** is greyed out, and the tooltip says "Only 4 of 8 events are chord names".
- [x] In `chords-75-percent.mid`, right-click **Sections**: **Chord Track** is enabled, with no warning. Tag it: it works (6 of 8 is exactly 75%).
- [x] On that tagged Sections track, **Intro** (bar 1) and **Verse** (bar 6) are drawn as dashed, dim boxes. The six chord names are solid.
- [x] In `chords-notations.mid`, tag the **Chords** track: it works, and all twelve boxes are solid (none dashed).
- [x] On any tagged track, **Chord Track** is enabled, so it can always be untagged.

**3. Order** (open `chords-as-markers.mid` and `chords-75-percent.mid`, so there are two meta tracks and two Melody tracks; tag **Chords** and **Sections**)
- [x] Both chord tracks sit at the top of the list, above every other track.
- [x] Drag a normal track upward above the chord tracks: it stops just below them.
- [x] Drag the top chord track by its ⋮⋮ handle down below the other chord track: they swap. Now drag the top chord track down below a **Melody** track: it won't go there. It ends up second, still above both Melody tracks.
- [x] Untag one chord track: it goes back to the place it had before it was tagged, not to the top or bottom.

**4. Export as marker events** (`chords-as-markers.mid`, Chords tagged, **Export Chords As** shows **Marker events** ticked, which is the default)
- [x] Save this track, and open the file in **Cubase**: a marker track appears with eight markers, named as the chords, at bars 1 to 8.
- [x] Save the whole workspace (**Save MIDI…**) and drop the file back into the app after File ▸ New: the **Chords** track is the first track listed, it is a plain track (no CHORDS tag), and its eight names are in the marker row.
- [x] Right-click that re-imported **Chords** track: **Chord Track** is enabled, and tagging it works.
- Known and accepted, not a step: **Reason** ignores markers and text events in imported MIDI, so nothing arrives. **Cubase** ignores text events entirely, so since 2026-12-12 a tagged chord track's names are always written as markers, even when they came in as text events (`chords-as-text.mid`). The Cubase check for that is in 8ab group 8. A text track that isn't tagged still exports as text, so Cubase shows nothing for it.

**5. Export as block chords** (`chords-as-markers.mid`, Chords tagged)
- [x] Right-click Chords ▸ **Export Chords As**: it now lists **Marker events**, **Block chords (notes)** and **Both: events and block chords**. Choose **Block chords (notes)**. The tick moves to it, and the lane changes from named boxes to stacked note lines with the chord name above each chord.
- [x] Bar 7 (X) shows no notes. The other seven bars each show notes.
- [x] Save this track and open it in **Cubase**: one note track, 32 notes in all, with bar 1 playing C2 plus C3 E3 G3 as a block held for the whole bar.
- [x] Open the same file in **Reason**: a note lane with the same notes.
- [x] Plain chords have a bass note: bar 2 (Am7) is A1, then A2 C3 E3 G3. Bar 5 (Cmaj7) is C2, then C3 E3 G3 B3.
- [x] Slash chords: bar 4 (G7/B) has B1 as its lowest note, then G2 B2 D3 F3 (the root G is not doubled as a bass). Bar 6 (Dm/F) has F2 as its lowest, then D3 F3 A3.
- [x] *New.* The last chord (bar 8, G7) is held to the end of bar 8: G1, then G2 B2 D3 F3.
- [x] With no export channel set, the notes are on channel 1. Set the export channel to 5 on the colour button's menu: the notes are on channel 5.
- [x] Mute the chord track and use **Save MIDI…**: the chord track is not in the file. Solo Melody only: the chord track is not in the file either.
- [x] Make a range from beat 2 of bar 3 to beat 2 of bar 5 (**Ranges · rebase** or keep positions, or separate files, then also with the range's arrow): in each case the F chord starts at the range start and ends at the bar line, G7/B is the full bar, and Cmaj7 is one beat. The chord notes are cut to the range, as notes are.
- [x] **Fixed, retest** (owner's comment below: the F marker was missing). With the same range and **Marker events** chosen instead, the file holds the marker **F at the range start**, then G7/B and Cmaj7. The F is the chord in force there, so the markers match the block chords. Check with keep-positions, rebase and separate files.
- Owner's comment (round 1): this violates expectations, the F chord marker needs to be added, it doesn't match the block chord export otherwise
- [x] In `chords-75-percent.mid`, tag **Sections**, choose block chords and save: nothing sounds in bar 1 (Intro is skipped), C, Am and F play bars 2 to 4, G plays **bars 5 and 6** (it holds through the skipped Verse), then C in bar 7 and G in bar 8.
- [x] On that save or drag, the status bar says "2 event(s) in chord tracks are not chord names and were left out of the block chords".

**5b. Export both: the events and the block chords** (*new*; `chords-as-markers.mid`, Chords tagged)
- [x] Right-click Chords ▸ **Export Chords As** ▸ **Both: events and block chords**. The tick moves to it, and the lane shows the block-chord notes with the chord names above them, exactly as it does for block chords alone.
- [x] Save this track and open it in **Cubase**: two tracks come in, a marker track with the eight markers at bars 1 to 8, and a MIDI track named **Chords (notes)** with 32 notes, the same chords as in group 5.
- [x] Open the same file in **Reason**: one note lane, **Chords (notes)**, with the same notes (the markers are ignored).
- [x] Save the whole workspace and drop it into the app after File ▸ New: the list holds **Chords** (a plain track, eight names in the marker row) and **Chords (notes)** (a note track), the chord pair first.
- [x] Set the export channel to 5 and save this track: the notes in **Chords (notes)** are on channel 5.
- [x] **Fixed, retest.** With the range from beat 2 of bar 3 to beat 2 of bar 5, save the range with the arrow on its header: the notes are cut as in group 5, and the marker track holds **F** (at the range start), **G7/B** and **Cmaj7**.
- Owner's comment (round 1): as noted before we want the F, otherwise the marker track won't match the chord notes track
- [x] Mute the chord track and save the workspace: neither **Chords** nor **Chords (notes)** is in the file.
- [x] Choose **Both**, quit with ⌘Q and relaunch: the **Export Chords As** menu still shows **Both** ticked.
- [x] ⌘Z after choosing **Both** puts the previous choice back.

**6. Look**
- [x] The violet (header, lane, boxes, CHORDS tag) is clearly different from the cyan mirror frame and from every track colour, and the CHORDS tag reads on the dark theme.
- [x] A chord track is readable at the smallest lane height.
- [x] A chord track is readable zoomed well out. Note anything that looks wrong.

**7. Session**
- [x] With a chord track tagged and set to block chords, quit with ⌘Q and relaunch: the track is still tagged, still first in the list, and still on block chords.

**8. Mirror** (copy the whole `samples/chord-track/mirror-v1` folder to the Desktop first. Mirroring replaces files, and you don't want to change the one in the repository)
- [x] *New.* File ▸ **Open & Mirror…** the Desktop copy of `Song.mid`: the mirror frame and banner appear, with two tracks, **Chords** (a plain track) and **Melody**.
- [x] Right-click Chords ▸ **Chord Track** while mirroring: it tags (violet, CHORDS, first in list).
- [x] Right-click Chords ▸ **Export Chords As** ▸ **Block chords (notes)** while mirroring: it works, and the lane shows notes.
- [x] In Finder, copy `samples/chord-track/mirror-v2/Song.mid` into the Desktop folder, choosing **Replace**. Within a few seconds the status bar says "Mirror: Song.mid re-imported at …: 2 tracks".
- [x] After that re-import, the Chords track is still tagged, violet, first in the list and on block chords. The lane names now include **Fm** (bar 3) and **Em** (bar 8) instead of F and G7.
- [x] Save this track: bar 3 is F2, then F3 Ab3 C4, and bar 8 is E2, then E3 G3 B3.
- The Cubase check (mirror a Cubase project that has a chord track) is in section 8x.

## 8x. Chord track, part B: the Cubase chord track (`feature/chord-track`)

Plan: [chord-track](../plans/0.6.0/chord-track.md), "Part B plan". Cubase `.cpr` projects now bring in their chord track as a tagged chord track, plus a separate track of scale names. Fixtures are in `samples/project-cubase-phases/Tier 4/Cubase 16/` (note the space), each with a screenshot (`c34.png`, ...). Start each group with File ▸ New. Positions: the app counts bars from 1. The `c34` projects have a bar offset of 1 set in Cubase (not Cubase's default), so the ruler in their screenshots starts at 0 and Cubase's bar N is the app's bar N+1. The app records the offset in Source Info and doesn't apply it. `GA & Padshop` has no offset, so its bar numbers match Cubase.

**1. c34** (`c34.cpr`; compare with `c34.png`)
- [x] Open `c34.cpr`. The workspace has two tracks, **Chord Track** and **Chord Track (scales)**, and Chord Track is first.
- [x] Chord Track has a CHORDS tag and the violet colour.
- [x] The Chord Track lane shows, one per bar from bar 1: C, Cm, C7, Cmaj7, Cm7, Cm7b5, Cdim, Caug, Csus4, C/E, C#m, C#m, X.
- [x] The scales track shows **E Hungarian** at the start and **F Harmonic Minor** at bar 8 (the screenshot shows it at Cubase's bar 7, because of the project's bar offset of 1).
- [x] Source Info lists no warning about the chord track not being imported.

**2. Chord names** (open each, one at a time, after File ▸ New, and compare with the screenshot)
Compare with the chord track in Cubase, not with MIDI made from it. When chords are dragged from a chord track onto a MIDI track, Cubase picks its own sharp/flat spellings and ignores the chord track's. `c34r` and `c34b` are forced-sharp, no-scale projects, so all sharps is correct for them.
- [x] `c34r.cpr`: C, C#, D, D#, E, F, F#, G, G#, A, A#, B, Cmaj7, Dmaj7, Gmaj7, Cmaj7, X.
- [x] `c34b.cpr`: C/E, C/G, C/A#, C/D, C/F#, D/F#, D/A, G/B, C, X.
- [x] `c34t.cpr`: C6, Cm6, Cadd9 (bar 3), Cmadd9 (bar 5), Csus2 (bar 8), C7sus2, C7b9, C7#11, Cm(maj7), X. Cubase's own names for three of these differ: Cubase shows "C9" for Cadd9, "Cmin9" for Cmadd9 and "Csus2/7" for C7sus2.
- [x] `c34f.cpr`: Eb, Ab, D#, G#, X (flats where the screenshot shows flats).
- [x] `c34c.cpr`: chords C, C#, D, D#, E, F, X; the scales track reads C Major, C Aeolian (nat. minor), C Harmonic Minor, C Dorian, E Hungarian, C Pentatonic.

**3. Muted** (`c34m.cpr`)
- [x] Open `c34m.cpr`: Chord Track shows as muted in the header, and so does the scales track.
- [x] Un-mute Chord Track: it becomes audible to export again.

**4. Export from an imported chord track** (`c34.cpr`)
- [x] Right-click Chord Track ▸ **Export Chords As**: it starts on **Marker events**.
- [x] Choose **Block chords (notes)** and use **Save This Track…**: bar 1 is C2, then C3 E3 G3; the X bar is silent.
- [x] Choose **Both: events and block chords** and export all: the file has Chord Track, then Chord Track (notes), then the scales track.
- [x] Drag Chord Track out into Cubase on block chords: the notes arrive as a MIDI part.
- [x] Convert that MIDI part back to chords in Cubase (screenshot: `c34-reimport-no-dim.png`). Result so far: every chord comes back (C, Cmin, C7, Cmaj7, Cmin7, Cmin7/b5, Caug, Csus4, C/E, C#min) except **Cdim in bar 7, which gets no chord**. For Cdim we write C2, C3, Eb3, Gb3, and Cm7b5 in the bar before is the same notes plus Bb3 and was recognised. Cubase's own file stores Cdim as a plain minor third plus flat fifth, which is what we write. Cause unknown. Next step, in Cubase: drag the Cdim chord from Cubase's own chord track onto a MIDI track and convert those notes back to chords. If Cdim also fails, Cubase can't read back its own Cdim and nothing is wrong on our side. If it works, note which notes Cubase wrote for it.  
- Comment: Cubase also fails to recreate the Cdim. 
- [x] Export `c34r.cpr` on **Block chords (notes)**, Save This Track…, and drag the saved file into the app. The last block is Cmaj7 (C2 C3 E3 G3 B3) in bar 16, and the X in bar 17 has no notes.
- [x] Open `c34r.cpr` and scroll to bars 13-18 (Chord Track on **Marker events**). Cmaj7 is in bar 16 and the X box fills bar 17 exactly, one bar wide. Its right edge is at the start of bar 18, level with the right edge of `MIDI 01`'s last clip. The scales track ends there too.
- [x] Open `samples/project-sets/GA & Padshop 2-(alt instr 2)-01.cpr`. The chord track's last box is **G7/A**: it starts at bar 45 and runs to the bar 137 line.

**5. Mirror** (first copy `samples/chord-track/checklist/cpr-mirror-v1/Song.cpr` to the Desktop; Option-drag it so the original stays put)
- [x] File ▸ **Open & Mirror…** the Desktop `Song.cpr`: Chord Track is tagged and first in the list.
- [x] Set Chord Track to **Block chords (notes)**.
- [x] In Finder, Option-drag `samples/chord-track/checklist/cpr-mirror-v2/Song.cpr` onto the Desktop and choose **Replace**. Within a few seconds the status bar says it re-imported. (It currently ends "no importable tracks" although both tracks are there: a known fault in the message.)
- [x] After the re-import Chord Track is still tagged, first in the list, on block chords, and the scales track now reads C Major and A Aeolian (nat. minor).

**6. Marker or text events: decided, always markers** (owner, 2026-12-12; your answers below are from before that. Section 8ab group 8 tests it)
- [x] With `c34.cpr` open, export Chord Track on **Marker events** and open the file in Cubase. Write here what Cubase made of it (a marker track, or nothing):  
Answer - Marker Track with correct chord named at each bar
- [x] Write here whether you want the chord events to be markers or text events (the plan leans to markers; changing it is a one-line change):  
Answer - whatever just happened there is fine

## 8y. Chord track, part C: the track menu on the colour box (`feature/chord-track`)

Plan: [chord-track](../plans/0.6.0/chord-track.md), "Part C: decisions". The track right-click menu is now the colour box's pop-up. This replaces the Move Up / Move Down items in 8w group 3 (they no longer exist; dragging ⋮⋮ is the only way to reorder). Start with File ▸ New, then open two or three MIDI files.

**1. The pop-up**
- [x] Each track's colour box has three small dots along its foot, readable on light and dark colours and next to a channel number.
- [x] Click a colour box: the pop-up opens below it. It holds the colour swatches, **More colours…**, **Export MIDI channel**, then **Rename**, **Merge Into**, **Chord Track**, **Export Chords As**, **Save This Track…**, **Source Info…** and **Remove Track**. There is no Mute, Unmute, Move Up or Move Down.
- [x] **Use This Track's Tempo Map** appears only on a track whose file has a tempo map, ticked when the workspace map comes from it.
- [x] Pick a colour, a channel, **Rename** (the name field is selected for typing), **Merge Into** another track, **Save This Track…** and **Source Info…**: each works as the old menu item did.
- [x] **Remove Track** removes it, and ⌘Z brings it back.  
  
  
NEW Observation. Splitting chord track events is buggy, chords can be lost

**2. Right-click**
- [x] Right-click a track header (the name, the info line or empty space): the same pop-up opens where the pointer is. Right-clicking the name field still gives the text menu (cut, copy, paste).
- [x] Right-click an empty part of a timeline lane: no menu.
- [x] Right-click a clip: the clip menu has only clip actions, with no **Track:** submenu at the foot.

**3. Chord tracks**
- [x] On a chord track the pop-up has no swatches and no **More colours…**. **Export MIDI channel**, **Rename**, **Chord Track** (ticked), **Export Chords As** and the rest are there.
- [x] **Chord Track** and **Export Chords As** in the pop-up tag, untag and set the export mode as in 8w, including on a Cubase chord track (8x).
- [x] On a track that can't be tagged, **Chord Track** is greyed out and its tooltip says why.  
  
  
NEW Observation on e.g. BBCSO_Woodwinds101-App01-MacBook.cpr the tooltip over the track name contains too much information, it should be filtered to important stuff only i.e. knowing what 100 disabled tracks were is not helpful there! They can check the source info. The tooltip should contain inly high importance info

**4. Mirroring** (File ▸ **Open & Mirror…** `samples/project-cubase-phases/Tier 4/Cubase 16/c34m.cpr`, a Cubase project whose chord track is muted. Mirroring only reads the file.)
- [x] Click Chord Track's colour box. The pop-up holds only **Follow File's Mute/Solo** (greyed), **Chord Track**, **Export Chords As**, **Save This Track…** and **Source Info…**: no colours, channel, Rename, Merge Into or Remove Track.
- [x] Un-mute Chord Track with its **M** button, then open the pop-up again: **Follow File's Mute/Solo** is now enabled. Choose it: Chord Track is muted again.
- [x] Right-click a track header: the same pop-up. Right-click a clip: no menu.

## 8z. Range exports leave out tracks with nothing in the range (`feature/chord-track`)

Plan: [range-export-empty-tracks](../plans/0.6.0/range-export-empty-tracks.md). A range export now writes only the tracks that have something of their own in the range: notes (including a note already sounding at the range start), chords, controllers, lyrics, markers or other events. A program change or controller setting carried in from before the range doesn't count. Start each group with File ▸ New.

**Test file** for groups 1 and 3: `samples/chord-track/checklist/range-test.mid`. It has five tracks:
- **Early**: notes in bars 1 and 2 only.
- **Mod Wheel**: notes in bar 1, then only mod wheel moves in bar 3.
- **Lyrics**: notes in bar 1, then only two lyric events in bar 3.
- **Long Note**: one note from bar 2 into bar 4.
- **Later**: notes in bars 7 and 8 only.

**To make a range**, drag across the ruler, then check the **Start** and **End** boxes at the bottom and type over them if needed. **To see which tracks an export wrote**, save or drag it to the Desktop, File ▸ New, drop that file into the app, look at the track names, then press ⌘Z twice to get your ranges back.

**1. One range** (`range-test.mid`, a range from 3.1.000 to 5.1.000)
- [x] Drag the range out to the Desktop by the arrow in its header: the file has **Mod Wheel**, **Lyrics** and **Long Note** only. Early and Later are left out.
- [x] The line at the bottom, to the left of **Drag MIDI out**, starts **3 of 5 tracks**.
- [x] In the **Export** list at the bottom choose in turn **Ranges · keep positions**, **Ranges · rebase & concatenate** and **Ranges · separate files**. In each, use both the **Drag MIDI out** tile and **Save MIDI…**: the same three tracks every time.

**2. Chord tracks** (`samples/chord-track/chords-as-markers.mid`, tag **Chords**. Export each with **Save MIDI…**. The file will also hold Melody each time. File ▸ New between steps.)
- [x] **Block chords**, range 7.1.000 to 8.1.000 (the X bar): there is no Chords track in the file.
- [x] **Marker events**, range 3.2.000 to 3.4.000 (inside the F chord): the file has Chords, with **F** at the start.
- [x] **Both**, range 7.1.000 to 8.1.000: the file has Chords (holding X) and no **Chords (notes)**.  
  
  
NEW OBSERVATION - The Range Header Text is too dim now, it should be closer in brightness to the drag handle  
NEW OBSERVATION - Cubase does not load Text events as markers or anything useful; our chord event exporting code should ALWAYS use markers even if the track started as text 

**3. Several ranges** (File ▸ New and open `range-test.mid`. Make two ranges: 3.1.000–5.1.000 and 7.1.000–9.1.000.)
- [x] Choose **Ranges · rebase & concatenate** in the **Export** list, click **Save MIDI…** and save to the Desktop. File ▸ New, drop the saved file into the app. **Expect:** four tracks, Mod Wheel, Lyrics, Long Note and Later. Then press ⌘Z twice.
- [x] The same again with **Ranges · keep positions**. **Expect:** the same four tracks. Press ⌘Z twice.
- [x] Choose **Ranges · separate files**, click **Save MIDI…** and save to the Desktop (one save box, two files, each with its range's name added). File ▸ New, drop the first file in, look, File ▸ New, drop the second. **Expect:** the first has Mod Wheel, Lyrics and Long Note; the second has only Later.
- [x] File ▸ New, open `range-test.mid` again and make one range, 5.1.000–7.1.000. Hover the arrow in the range's header. **Expect:** it's greyed, and the tooltip says "no included track has anything in this range".
- [x] With that same range, click **Save MIDI…**, then try dragging the **Drag MIDI out** tile. **Expect:** each time the status bar says "Nothing to export", and no save box or file appears.
- [x] Add a second range, 7.1.000–9.1.000, choose **Ranges · separate files** and click **Save MIDI…**. File ▸ New and drop the saved file in. **Expect:** only one file was written, and it has just Later.  
  - COMMENT: file was called "Range 1 + Range 2.mid" - I don't know if that's the right decision. Did we discuss this? 

**4. Unchanged**
- [x] File ▸ New, open `range-test.mid`, make a range 3.1.000–5.1.000, click **Save MIDI…**. Import the saved file into **Cubase**, then into **Reason**. **Expect:** no Early or Later track in either. Write here what each did with the Lyrics track:  
- Cubase. Lyrics are treated as lyrics in the imported track  
- Reason. Ignored Lyrics track - as expected

## 8aa. A chord track refuses clips from other tracks (`feature/chord-track`)

Plan: [chord-track-refuses-non-chord-clips](../plans/0.6.0/chord-track-refuses-non-chord-clips.md). Clip edits are allowed only within a chord track and between tagged chord tracks, and a chord clip taken to a new track makes a new chord track. A refusal changes nothing, makes no undo step, and the status bar says why.

**Steps marked *Changed 2026-12-12* or *Fixed, retest*** were rewritten for [chord-track-clip-behaviour](../plans/0.6.0/chord-track-clip-behaviour.md) and unticked, as the app now behaves differently. The comments under them are from the round before. Section 8ab tests the new behaviour in full.

**Setup** for groups 1 and 2: File ▸ New, open `samples/chord-track/chords-as-markers.mid`, click the **Chords** track's colour box and tick **Chord Track**. The Chords track is now violet and at the top, with Melody below it.

**1. A notes clip can't enter a chord track**
- [x] Click **Melody**'s colour box ▸ **Merge Into**. **Expect:** Chords is greyed out, and hovering it shows why.
- [x] Right-click the clip on the Melody lane ▸ **Move Clip to Track**. **Expect:** Chords is greyed out, and hovering it shows why.
- [x] Option-drag the Melody clip up onto the Chords lane, a few bars to the right, and let go. **Expect:** the clip stays on the Melody lane (it moves along in time), and the status bar says why. Press ⌘Z.  
- Comment: Dragging into Chord tracks is basically not allowed it never appears there even briefly. So it doesn't snap back to its own track, it never leaves it
- [x] Option-⌘-drag (copy) the Melody clip up onto the Chords lane, a few bars to the right, and let go. **Expect:** no copy anywhere, the original hasn't moved, and the status bar says why.  
- Comment: same drag behaviour as above, but yes, no copy is made  
OBSERVATION - the only way to delete a clip at the moment is from the right-click menu - this could be improved
- [x] Click **Chords**' colour box ▸ **Export Chords As** ▸ **Block chords (notes)** and repeat the Option-drag. Then do the same with **Both: events and block chords**. **Expect:** refused both times. Press ⌘Z after each drag.
- [x] **Fixed, retest** (comment below: the clip ended up on the track under the chord track). File ▸ Open `samples/chord-track/chords-as-text.mid`. It adds a second, plain **Chords** track. Option-drag that track's clip straight up, across Melody, onto the violet Chords lane. **Expect:** it's back on its own lane, not on Melody, and the status bar says why.  
- Comment: on true if the chord track is under the tagged chord track, otherwise the option-dragged clip ends up on the track below the chord tagged track - clearly a result of not being allowed to enter the tagged chord track drag zone

**2. A chord clip can't go onto a normal track** (do the setup again)
- [x] *Changed 2026-12-12.* Right-click the clip on the Chords lane ▸ **Move Clip to Track**. **Expect:** Melody is greyed out, and hovering it shows why. **New Track** is not greyed out.  
Comment: new track is available, but does not move the clip to a new track
- [x] Click **Chords**' colour box ▸ **Merge Into**. **Expect:** Melody is greyed out.
- [x] Option-drag the chord clip down onto the Melody lane and let go. **Expect:** it stays on the Chords lane, and the status bar says why.
- [x] *Changed 2026-12-12.* Right-click the chord clip ▸ **Duplicate Clip (after it)**, then Option-drag the second clip into the empty space below the last track and let go. **Expect:** a second violet **Chords** track with the CHORDS tag, under the first one, holding that clip. Press ⌘Z twice.  
- Comment: this is wrong, dragging to an empty area show create a new tagged chord clip

**3. Within and between chord tracks** (File ▸ New, open `chords-as-markers.mid` and `chords-as-text.mid`, tick **Chord Track** on both **Chords** tracks. They're the top two.)
- [ ] **Fixed, retest** (comment below: trimming the left edge lost the chord). On the top chord clip, one at a time with ⌘Z after each: Option-drag it along its own lane; Option-drag its right edge to shorten it; Option-drag its left edge right to the middle of bar 2, where **Am7** stays, starting at the new edge; right-click ▸ **Duplicate Clip**; right-click ▸ **Mute Clip**; right-click ▸ **Delete Clip**. **Expect:** each one works. (Splitting is left out: its bug is on the roadmap.)  
- Comment option dragging the left edge cuts off the chord, removing it. It needs to stay. Behaviour is same if Block Chords or both is slected. It is wrong.  
Option dragging the right edge is fine
- [ ] *Changed 2026-12-12.* Both clips fill bars 1 to 8, and clips on a chord track can't overlap. So first Option-drag the second chord clip right, along its own lane, to bar 9, and leave it there for the next three steps too. Then Option-drag the top chord clip straight down onto the second chord lane. **Expect:** it moves there (the emptied track disappears). Press ⌘Z.
- [ ] *Changed 2026-12-12.* Right-click the top chord clip ▸ **Move Clip to Track** ▸ **Chords**. **Expect:** it moves to the other chord track. Press ⌘Z.
- [ ] *Changed 2026-12-12.* Option-⌘-drag the top chord clip straight down onto the second chord lane. **Expect:** a copy appears there and the original stays. Press ⌘Z.
- [ ] *Changed 2026-12-12.* Click the top chord track's colour box ▸ **Merge Into** ▸ **Chords**. **Expect:** one chord track is left, holding both clips, in bars 1 to 8 and 9 to 16. Press ⌘Z.
- [ ] Click the second chord track's colour box and untick **Chord Track**. Option-drag a Melody clip onto that now-plain Chords lane. **Expect:** it moves there. Open that track's colour box: **Chord Track** is greyed out.
  
  
COMMENT: Doing gneral resziing moving, trimming moving, it simply breaks all over the place, clips do not trim out as far as needed when nextto a clip.  

**4. Dropping a file onto a chord track** (File ▸ New, open `samples/chord-track/checklist/drop-base.mid`, which has **Chords** and **Bass**, and tick **Chord Track** on Chords. For each step, drag the file from `samples/chord-track/checklist/` in Finder and drop it on the Chords lane at bar 9. Press ⌘Z after each.)
- [ ] Drop `drop-notes-named-chords.mid` (notes, on a track called Chords). **Expect:** it becomes a new track, a second **Chords** below Bass.
- [ ] Drop `drop-chords.mid` (all chord names). **Expect:** it joins the violet chord track at bar 9.
- [ ] Drop `drop-chords-too-few.mid` (only half are chord names). **Expect:** it becomes a new track, a second **Chords** below Bass.
- [ ] Drop `drop-chords-and-bass.mid`. **Expect:** at bar 9, its Chords joins the chord track and its Bass joins Bass. No new track.

**5. Unchanged** (File ▸ **Open & Mirror…** `samples/chord-track/mirror-v1/Song.mid`)
- [ ] Option-drag a clip. **Expect:** it doesn't move.
- [ ] Drag `samples/chord-track/checklist/drop-chords.mid` from Finder onto the window. **Expect:** nothing is added, and the status bar says "Mirroring: unmirror to import".
- [ ] Click **Chords**' colour box and tick **Chord Track**, then open it again and choose **Export Chords As** ▸ **Block chords (notes)**. **Expect:** the track turns violet, then shows notes.

## 8ab. Chord track: clip behaviour, overlap and marker export (`feature/chord-track`)

Plan: [chord-track-clip-behaviour](../plans/0.6.0/chord-track-clip-behaviour.md). A chord track holds one chord at a time, so its clips can touch but not overlap. "The overlap reason" below is: "Clips on a chord track can't overlap: it holds one chord at a time".

**Setup**, where a group asks for it: File ▸ New, open `samples/chord-track/chords-as-markers.mid`, click the **Chords** track's colour box and tick **Chord Track**. The violet Chords clip fills bars 1 to 8, with Melody below it. Leave **Snap** on **Beat**.

**1. Clips can't overlap on one chord track** (do the setup)
- [ ] Right-click the chord clip ▸ **Duplicate Clip (after it)**. **Expect:** a copy in bars 9 to 16, touching the first.
- [ ] Right-click the first clip again. **Expect:** **Duplicate Clip (after it)** is greyed out, and hovering it shows the overlap reason.
- [ ] Option-drag the second clip left by about four bars and let go. **Expect:** it's back at bar 9, and the status bar gives the overlap reason. Press ⌘Z once. **Expect:** the Duplicate is undone, as the refused drag left no undo step. Press ⇧⌘Z to bring the copy back.
- [ ] Option-drag the first clip right, over the second one and past it, and let go with its start at bar 17. **Expect:** it lands there. Press ⌘Z.
- [ ] Option-⌘-drag the second clip two bars to the right and let go. **Expect:** no copy, and the status bar gives the overlap reason.

**2. Un-trimming can't overlap** (do the setup)
- [ ] Option-drag the chord clip's right edge left to bar 5, then right-click the clip ▸ **Duplicate Clip (after it)**. **Expect:** two four-bar clips, bars 1 to 4 and 5 to 8.
- [ ] Right-click the first clip. **Expect:** **Restore Full Clip** is greyed out, and hovering it shows the overlap reason.
- [ ] Option-drag the first clip's right edge to the right, over the second clip, and let go. **Expect:** the edge is back at bar 5, and the status bar gives the overlap reason.
- [ ] Right-click the second clip ▸ **Restore Full Clip**. **Expect:** it works, and the clip now fills bars 5 to 12.

**3. Overlap between two chord tracks** (File ▸ New, open `chords-as-markers.mid` and `chords-as-text.mid` from `samples/chord-track/`, and tick **Chord Track** on both **Chords** tracks. They're the top two, and both clips fill bars 1 to 8.)
- [ ] Right-click the top chord clip ▸ **Move Clip to Track**. **Expect:** the other **Chords** is greyed out with the overlap reason.
- [ ] Click the top chord track's colour box ▸ **Merge Into**. **Expect:** the other **Chords** is greyed out with the overlap reason.
- [ ] Option-drag the top chord clip straight down onto the second chord lane and let go. **Expect:** it's back on its own lane, and the status bar gives the overlap reason.
- [ ] Option-drag the second chord clip right, along its own lane, to bar 9. Then click its colour box ▸ **Merge Into** ▸ **Chords**. **Expect:** one chord track with two clips, bars 1 to 8 and 9 to 16. Press ⌘Z twice.

**4. Dropping a file** (File ▸ New, open `samples/chord-track/checklist/drop-base.mid` and tick **Chord Track** on **Chords**. Its clip fills bars 1 to 3: C, F, G.)
- [ ] Drag `samples/chord-track/checklist/drop-chords.mid` from Finder over the Chords lane at bar 2. **Expect:** the label on the timeline gives the overlap reason. Let go. **Expect:** nothing is added, and the status bar gives the same reason.
- [ ] Do the same with `drop-chords-and-bass.mid`. **Expect:** nothing is added, on Bass either.
- [ ] Drop `drop-chords.mid` on the Chords track's **header** (that means bar 1). **Expect:** it replaces the clip, which now reads Am, Dm, E7. Press ⌘Z.
- [ ] Drop `drop-chords.mid` on the Chords lane at bar 4. **Expect:** it joins the track, touching the first clip.

**5. Trimming the left edge keeps the chord** (do the setup)
- [ ] Option-drag the chord clip's left edge right to the middle of bar 2 (beat 3). **Expect:** the clip starts with a short **Am7** box up to bar 3, then F, G7/B and the rest as before.
- [ ] Choose **Export Chords As** ▸ **Block chords (notes)**, then **Both: events and block chords**. **Expect:** each time the lane shows Am7's notes from the new edge to bar 3.
- [ ] Still on **Both**, choose **Save This Track…** and save to the Desktop. File ▸ New and open that file. **Expect:** **Chords** holds seven names, starting with Am7 in the middle of bar 2, and **Chords (notes)** starts with the Am7 chord at the same place. Press ⌘Z twice to get the trimmed clip back.
- [ ] Make a range from 1.1.000 to 4.1.000 and drag it to the Desktop by the arrow in its header. File ▸ New and open that file. **Expect:** **Chords** holds **Am7** in the middle of bar 2 and **F** in bar 3, and no C. Press ⌘Z twice.
- [ ] Delete the range, then Option-drag the chord clip's right edge left to the middle of bar 8. **Expect:** G7 gets shorter and nothing else changes, as before.
- [ ] Right-click the clip ▸ **Restore Full Clip**. **Expect:** all eight chords are back, starting with C in bar 1.

**6. A refused drag goes back to where it began** (do the setup, then also open `samples/chord-track/chords-as-text.mid` and leave it untagged. The lanes are violet Chords, Melody, plain Chords, Melody.)
- [ ] Option-drag the plain Chords clip straight up, across Melody, onto the violet Chords lane, and let go. **Expect:** it's back on its own lane, not on Melody, and the status bar says a chord track only takes clips from chord tracks.
- [ ] The same again, but let go a few bars to the right. **Expect:** it's on its own lane, moved along in time. Press ⌘Z.
- [ ] Option-drag the plain Chords clip up over the violet lane, then back down, and let go on the first Melody lane. **Expect:** it lands on Melody, as normal tracks allow. Press ⌘Z.

**7. A chord clip on a new track** (do the setup, choose **Export Chords As** ▸ **Block chords (notes)**, then right-click the chord clip ▸ **Duplicate Clip (after it)**)
- [ ] Option-drag the second chord clip into the empty space below the last track, and hold. **Expect:** a violet lane appears there, under the pointer. Let go. **Expect:** the new **Chords** track moves to the top, under the first one, with the CHORDS tag, and shows notes (it's on **Block chords** too). Press ⌘Z. **Expect:** the new track is gone and the clip is back.
- [ ] Right-click the second chord clip ▸ **Move Clip to Track** ▸ **New Track**. **Expect:** the same result. Press ⌘Z.
- [ ] Right-click the second chord clip ▸ **Delete Clip**, then Option-drag the one that's left below the last track. **Expect:** there is still one chord track: the new one, as the emptied one goes.
- [ ] Option-⌘-drag (copy) the Melody clip below the last track. **Expect:** the copy goes onto a new ordinary track at the bottom, as before.

**8. Chords are always exported as markers** (File ▸ New, open `samples/chord-track/chords-as-text.mid`, whose chord names are text events, and tick **Chord Track** on **Chords**)
- [ ] Click its colour box ▸ **Export Chords As**. **Expect:** **Marker events** (ticked), **Block chords (notes)** and **Both: events and block chords**.
- [ ] Choose **Save This Track…** and import the file into **Cubase**. **Expect:** a marker track with eight markers, C to G7, at bars 1 to 8. Write here what Cubase did:
- [ ] Choose **Both: events and block chords**, save the track again and import it into **Cubase**. **Expect:** the same marker track, and a MIDI track **Chords (notes)**.
- [ ] Choose **Marker events**, make a range from 3.2.000 to 5.2.000, drag it out by its arrow and import it into **Cubase**. **Expect:** markers F, G7/B and Cmaj7, with F at the start.

**9. Unchanged**
- [ ] Do the setup, then Option-⌘-drag the Melody clip two bars right, along its own lane. **Expect:** a copy that overlaps the original, tinted red.
- [ ] File ▸ **Open & Mirror…** `samples/chord-track/mirror-v1/Song.mid`, tick **Chord Track** on **Chords** and choose **Block chords (notes)**. **Expect:** both work, and a clip still can't be dragged.

## 9. New document

- [x] **⌘N**, the toolbar button and File ▸ New all clear the workspace.
- [x] ⌘Z restores everything, including tracks, ranges and tempo.
- [x] Export settings survive ⌘N.
- [x] ⌘N on an empty workspace does nothing and adds no undo step.

## 10. Quick regression

- [x] File ▸ Open, command-line paths and folder drops still import as new tracks at bar 1.
- [x] Ranges: create, resize, move, Tab to cycle, delete, and type positions as bar.beat.tick.
- [x] Zoom, lane height and the tempo map dialog.
- [x] A long undo/redo chain mixing drops, moves and the clip menu.

## 11. Windows (release time only)

Windows is a secondary platform: it isn't tested during normal development, only before a release (release skill, step 3). Leave this section unticked until then.

- [x] Use **Alt** in place of Option and **Ctrl** in place of ⌘ for the clip drags. Check the drop cursor and the multi-file dialog.
