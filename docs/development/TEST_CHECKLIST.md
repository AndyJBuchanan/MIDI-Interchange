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

Plan: [chord-track](../plans/0.6.0/chord-track.md). Part A: tag a marker/text track as a chord track, and export it as its original events or as block chords.

**Reading Cubase's own chord track is part B, in section 8x.**

**Test files** are in `samples/chord-track/`. They are stand-ins made for this section, not from a DAW:
- `chords-as-markers.mid` and `chords-as-text.mid`: a **Chords** track with eight chords, one per bar (C, Am7, F, G7/B, Cmaj7, Dm/F, X, G7), and a **Melody** track.
- `chords-75-percent.mid`: a **Sections** track of 8 events, 6 of them chords (Intro and Verse are not).
- `chords-too-few.mid`: a **Sections** track of 8 events, only 4 of them chords.
- `chords-notations.mid`: twelve different spellings of chords.
- `mirror-v1/Song.mid` and `mirror-v2/Song.mid`: for the mirror steps (see there).

**How to work through it.** Start each group with File ▸ New, then open only the file the group names, unless a step says otherwise. Right-click a track to reach **Chord Track** and **Export Chords As**. "Save this track" means that track's right-click menu ▸ **Save This Track…**. Note names use C3 = MIDI 60 (middle C), as Cubase and Reason do. Where a step changes something, ⌘Z should undo the whole step.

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
- [x] On the first normal track (directly below the chord tracks), **Move Up** is greyed out.
- [x] Drag a normal track upward above the chord tracks: it stops just below them.
- [x] On the first chord track, **Move Up** is greyed out. **Move Down** swaps it with the other chord track.
- [x] Untag one chord track: it goes back to the place it had before it was tagged, not to the top or bottom.

**4. Export as the original events** (`chords-as-markers.mid`, Chords tagged, **Export Chords As** shows **Text events (as imported)** ticked, which is the default)
- [x] Save this track, and open the file in **Cubase**: a marker track appears with eight markers, named as the chords, at bars 1 to 8.
- [x] Save the whole workspace (**Save MIDI…**) and drop the file back into the app after File ▸ New: the **Chords** track is the first track listed, it is a plain track (no CHORDS tag), and its eight names are in the marker row.
- [x] Right-click that re-imported **Chords** track: **Chord Track** is enabled, and tagging it works.
- Known and accepted, not a step: **Reason** ignores markers and text events in imported MIDI, so nothing arrives. **Cubase** ignores text events entirely, so `chords-as-text.mid` saved from the app shows no markers there. The chord names of a text-event track survive in the app and in exports to apps that read them.

**5. Export as block chords** (`chords-as-markers.mid`, Chords tagged)
- [x] Right-click Chords ▸ **Export Chords As**: it now lists **Text events (as imported)**, **Block chords (notes)** and **Both: events and block chords**. Choose **Block chords (notes)**. The tick moves to it, and the lane changes from named boxes to stacked note lines with the chord name above each chord.
- [x] Bar 7 (X) shows no notes. The other seven bars each show notes.
- [x] Save this track and open it in **Cubase**: one note track, 32 notes in all, with bar 1 playing C2 plus C3 E3 G3 as a block held for the whole bar.
- [x] Open the same file in **Reason**: a note lane with the same notes.
- [x] Plain chords have a bass note: bar 2 (Am7) is A1, then A2 C3 E3 G3. Bar 5 (Cmaj7) is C2, then C3 E3 G3 B3.
- [x] Slash chords: bar 4 (G7/B) has B1 as its lowest note, then G2 B2 D3 F3 (the root G is not doubled as a bass). Bar 6 (Dm/F) has F2 as its lowest, then D3 F3 A3.
- [x] *New.* The last chord (bar 8, G7) is held to the end of bar 8: G1, then G2 B2 D3 F3.
- [x] With no export channel set, the notes are on channel 1. Set the export channel to 5 on the colour button's menu: the notes are on channel 5.
- [x] Mute the chord track and use **Save MIDI…**: the chord track is not in the file. Solo Melody only: the chord track is not in the file either.
- [x] Make a range from beat 2 of bar 3 to beat 2 of bar 5 (**Ranges · rebase** or keep positions, or separate files, then also with the range's arrow): in each case the F chord starts at the range start and ends at the bar line, G7/B is the full bar, and Cmaj7 is one beat. The chord notes are cut to the range, as notes are.
- [x] **Fixed, retest** (owner's comment below: the F marker was missing). With the same range and **Text events** chosen instead, the file holds the marker **F at the range start**, then G7/B and Cmaj7. The F is the chord in force there, so the markers match the block chords. Check with keep-positions, rebase and separate files.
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
- [x] The Chords track's menu while mirroring offers only: Mute, Follow File's Mute/Solo, Chord Track, Export Chords As, Save This Track…, Source Info… (no Rename, Move, Merge or Remove).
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
- [x] Right-click Chord Track ▸ **Export Chords As**: it starts on **Text events (as imported)**.
- [x] Choose **Block chords (notes)** and use **Save This Track…**: bar 1 is C2, then C3 E3 G3; the X bar is silent.
- [x] Choose **Both: events and block chords** and export all: the file has Chord Track, then Chord Track (notes), then the scales track.
- [x] Drag Chord Track out into Cubase on block chords: the notes arrive as a MIDI part.
- [ ] Convert that MIDI part back to chords in Cubase (screenshot: `c34-reimport-no-dim.png`). Result so far: every chord comes back (C, Cmin, C7, Cmaj7, Cmin7, Cmin7/b5, Caug, Csus4, C/E, C#min) except **Cdim in bar 7, which gets no chord**. For Cdim we write C2, C3, Eb3, Gb3, and Cm7b5 in the bar before is the same notes plus Bb3 and was recognised. Cubase's own file stores Cdim as a plain minor third plus flat fifth, which is what we write. Cause unknown. Next step, in Cubase: drag the Cdim chord from Cubase's own chord track onto a MIDI track and convert those notes back to chords. If Cdim also fails, Cubase can't read back its own Cdim and nothing is wrong on our side. If it works, note which notes Cubase wrote for it.
- [ ] Export `c34r.cpr` on **Block chords (notes)**, Save This Track…, and drag the saved file into the app. The last block is Cmaj7 (C2 C3 E3 G3 B3) in bar 16, and the X in bar 17 has no notes.
- [ ] Open `c34r.cpr` and scroll to bars 13-18 (Chord Track on **Text events**). Cmaj7 is in bar 16 and the X box fills bar 17 exactly, one bar wide. Its right edge is at the start of bar 18, level with the right edge of `MIDI 01`'s last clip. The scales track ends there too.
- [ ] Open `samples/project-sets/GA & Padshop 2-(alt instr 2)-01.cpr` (a real song with several tracks). The chord track's last chord is **G7/A at bar 45**. Export on **Block chords (notes)**, Save This Track…, and drag the saved file into the app. The last block is A1 G2 B2 D3 F3, starting at bar 45 and lasting to the end of the song. The song's longest track, Piano Chords, ends at the end of bar 136, so the chord track's clip ends there too. In the timeline, before saving, the G7/A box runs from bar 45 to the bar 137 line (the end of bar 136), a little past the end of hbar Sample Pack Kit. (Before this was fixed the last chord made no notes at all.)

**5. Mirror** (copy `c34.cpr` and `c34s.cpr` to the Desktop folder first; rename the copy of `c34.cpr` to `Song.cpr`)
- [ ] File ▸ **Open & Mirror…** the Desktop `Song.cpr`: Chord Track is tagged and first in the list.
- [ ] Set Chord Track to **Block chords (notes)**.
- [ ] In Finder, copy `c34s.cpr` over `Song.cpr`, choosing **Replace**. Within a few seconds the status bar says it re-imported.
- [ ] After the re-import Chord Track is still tagged, first in the list, on block chords, and the scales track now reads C Major and A Aeolian (nat. minor).

**6. Real projects** (the projects in `samples/project-sets/` and `samples/project-cubase-phases/Verify/`)
- [ ] `GA & Padshop 2-(alt instr 2)-01.cpr` has a Chord Track of 19 chords, and its first chords are G, G, D, D (two D chords sit at the same beat in the file).
- [ ] `Ditty-04-Macbook.cpr` has a Chord Track of 42 chords: G, D, G, Em, C repeating.
- [ ] `Beat003vs.cpr` has a Chord Track of 45 chords, and `vocalfun001(16).cpr` one of 10.
- [ ] In Cubase, check whether the chord track in Ditty, Beat003vs, vocalfun and the BBCSO project really is muted, as the import shows. (The reader treats a bit in the track as mute; it was confirmed only on `c34m`.)

**7. Marker or text events: for the owner to decide** (the chord events' type is one constant, `CHORD_EVENT_TYPE` in `core/import_cubase.py`, now `marker`)
- [ ] With `c34.cpr` open, export Chord Track on **Text events (as imported)** and open the file in Cubase. Write here what Cubase made of it (a marker track, or nothing): 
- [ ] Write here whether you want the chord events to be markers or text events (the plan leans to markers; changing it is a one-line change): 

## 8y. Chord track, part C: the track menu on the colour box (`feature/chord-track`)

Plan: [chord-track](../plans/0.6.0/chord-track.md), "Part C: decisions". The track right-click menu is now the colour box's pop-up. This replaces the Move Up / Move Down items in 8w group 3 (they no longer exist; dragging ⋮⋮ is the only way to reorder). Start with File ▸ New, then open two or three MIDI files.

**1. The pop-up**
- [ ] Each track's colour box has three small dots along its foot, readable on light and dark colours and next to a channel number.
- [ ] Click a colour box: the pop-up opens below it. It holds the colour swatches, **More colours…**, **Export MIDI channel**, then **Rename**, **Merge Into**, **Chord Track**, **Export Chords As**, **Save This Track…**, **Source Info…** and **Remove Track**. There is no Mute, Unmute, Move Up or Move Down.
- [ ] **Use This Track's Tempo Map** appears only on a track whose file has a tempo map, ticked when the workspace map comes from it.
- [ ] Pick a colour, a channel, **Rename** (the name field is selected for typing), **Merge Into** another track, **Save This Track…** and **Source Info…**: each works as the old menu item did.
- [ ] **Remove Track** removes it, and ⌘Z brings it back.

**2. Right-click**
- [ ] Right-click a track header (the name, the info line or empty space): the same pop-up opens where the pointer is. Right-clicking the name field still gives the text menu (cut, copy, paste).
- [ ] Right-click an empty part of a timeline lane: no menu.
- [ ] Right-click a clip: the clip menu has only clip actions, with no **Track:** submenu at the foot.

**3. Chord tracks**
- [ ] On a chord track the pop-up has no swatches and no **More colours…**. **Export MIDI channel**, **Rename**, **Chord Track** (ticked), **Export Chords As** and the rest are there.
- [ ] **Chord Track** and **Export Chords As** in the pop-up tag, untag and set the export mode as in 8w, including on a Cubase chord track (8x).
- [ ] On a track that can't be tagged, **Chord Track** is greyed out and its tooltip says why.

**4. Mirroring** (File ▸ Mirror, then change the file)
- [ ] The colour box is clickable. Its pop-up holds only **Follow File's Mute/Solo** (greyed unless the track's mute or solo differs from the file's), **Chord Track**, **Export Chords As**, **Save This Track…** and **Source Info…**: no colours, channel, Rename, Merge Into or Remove Track.
- [ ] Right-click a track header: the same pop-up. Right-click a clip: no menu.

## 8z. Range exports leave out tracks with nothing in the range (`feature/chord-track`)

Plan: [range-export-empty-tracks](../plans/0.6.0/range-export-empty-tracks.md). A range export now writes only the tracks that have something of their own in the range: notes (including a note already sounding at the range start), chords, controllers, lyrics, markers or other events. A program change or controller setting carried in from before the range doesn't count. Start each group with File ▸ New.

**1. The saved case** (`samples/chord-track/new-bug/`)
- [ ] Open `chords-as-markers.mid` and tag Chords as a chord track. Add a second Melody that ends before bar 3 (as in `empty-track-was-exported.png`). Make a range from 3.3.000 to 5.3.000 and drag it out by its arrow: the file has no empty Melody track. Only the Melody with notes in the range is there.
- [ ] Do the same with **Ranges · rebase**, **keep positions** and **separate files**, by the **Drag MIDI out** tile and by **Save MIDI…**: the empty Melody is left out each time.

**2. What counts as something in the range**
- [ ] A range over a track that has only controller data there (for example a mod wheel move, no notes) keeps that track.
- [ ] A range over a markers-only or lyrics-only part of a track keeps it.
- [ ] A long note that starts before the range and is still sounding inside it keeps its track.
- [ ] A chord track on **Block chords** over a range where X (no chord) is in force all the way is left out. On **Text events** over a range inside one chord, with no chord name of its own there, it is kept, with the chord name at the range start. On **Both**, over the X range, the events track is kept (it holds the X) and **(notes)** is left out.

**3. Several ranges**
- [ ] Two ranges, with a track that has notes only in the second: in **rebase** and **keep positions** it is written once, with the second range's notes. In **separate files**, it is only in the second range's file.
- [ ] A range where no track has anything: its arrow is greyed and its tooltip says "no included track has anything in this range". Dragging it does nothing and the status bar says "Nothing to export".
- [ ] With only that range, **Save MIDI…** and the **Drag MIDI out** tile say "Nothing to export" and write nothing, in each range mode. With it and a second range that has notes, **separate files** gives one file, for the second range.
- [ ] The line beside the Trim box counts only the tracks that will be written ("1 of 3 tracks"), and changes as a range is moved over or away from material.

**4. Unchanged**
- [ ] With no ranges (a whole export), every track is written, including one whose clips are all muted.
- [ ] Check in **Cubase** and **Reason** that a range file from group 1 imports with only the tracks that have material.

## 8aa. A chord track refuses clips from other tracks (`feature/chord-track`)

Plan: [chord-track-refuses-non-chord-clips](../plans/0.6.0/chord-track-refuses-non-chord-clips.md). Clip edits are allowed only within a chord track and between tagged chord tracks. A refusal changes nothing, makes no undo step, and the status bar says why. Start each group with File ▸ New. Use a Melody track with notes and a tagged chord track.

**1. A notes clip can't enter a chord track** (try each in Text, Block chords and Both)
- [ ] **Merge Into** (the track menu): the chord track is greyed out in the Melody's list, with the reason as its tooltip. Nothing happens if you try.
- [ ] **Move Clip to Track** (the clip menu) on a Melody clip: the chord track is greyed out, with the reason.
- [ ] Alt-drag a Melody clip onto the chord track's lane: the clip stays on the Melody lane (only its time follows the mouse) and on release the status bar gives the reason.
- [ ] Alt-Cmd (copy) drag a Melody clip onto the chord track's lane: no copy is made and the status bar gives the reason.
- [ ] A track that holds only markers or text, but isn't tagged, is refused the same way.
- [ ] The review's case can't be made: a Melody can't be merged into a Block-chords track.

**2. A chord clip can't leave**
- [ ] **Move Clip to Track** on a chord clip: normal tracks and **New Track** are greyed out, with the reason.
- [ ] **Merge Into** on the chord track: normal tracks are greyed out.
- [ ] Alt-drag a chord clip onto a normal lane, and below the last lane: it stays on the chord lane and the status bar gives the reason.

**3. Within and between chord tracks**
- [ ] Move, trim, split, copy, mute and delete a chord clip inside its own track: all work.
- [ ] With two tagged chord tracks: drag a clip from one to the other, Move Clip to Track, copy-drag, and Merge Into all work. A text clip keeps being text and a marker clip keeps being a marker.
- [ ] Untag a chord track: it takes any clip again. Tagging it again is still refused by the 75% rule if notes are in it.

**4. Dropping a file onto a chord track**
- [ ] A file with a notes track named like the chord track: the notes track becomes a new track.
- [ ] A file with a marker or text track of the same name that is at least 75% chord names: it joins the chord track.
- [ ] The same, below 75%: it becomes a new track.
- [ ] A file with a chord track and a Bass track dropped on the chord track: Chords joins, and Bass joins an existing Bass as before.

**5. Unchanged**
- [ ] In mirror mode clip moves and drops are still blocked, and tagging and the export mode still work.
- [ ] A session saved with notes in a chord track opens unchanged.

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
