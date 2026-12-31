# Manual test checklist

Hand checks for what the automated tests can't see: real drags, the DAWs, how the app looks and feels, and the packaged builds. How everything should behave is in [APP.md](../APP.md).

- **When:** once, when a release is ready to publish: sections 1 to 8 on the Mac, then 9 and 10 with the release builds. Until then, only [Being tested now](#being-tested-now). Everyday use of the app covers the rest.
- **Ticks** are for the current release only. Clear them when the next one starts.
- **A new feature's checks** go under **Being tested now**, headed with its branch. Once it has passed and merged, move the few steps worth repeating every release into the sections below, and delete the rest.
- **Writing a step:** name the file and the control, and say what you should see. Whoever writes a step tries it first, or marks it "not tried".
- **Writing a range:** give the exact positions as the app shows them, then the bars they cover: "from 1.1.000 to 5.1.000 (bars 1 to 4)". The end position is where the range stops, so nothing at it is included. "Bars 1 to 4" always means all four bars.

*Rewritten on 2026-12-12 and not yet run through by hand. Delete this line after the first full run.*

Sample files are in `samples/`. Start each section with **File ▸ New**. On Windows, use Alt for ⌥ and Ctrl for ⌘.

## Being tested now

### Exports leave out empty tracks and muted clips (`feature/export-empty-tracks`)

[The plan](../plans/export-empty-tracks.md). The files and counts below were tried without a window; the drags into the DAWs were not tried.

**Two parts.** **File ▸ New**, then drop `assembly/bass_part_A.mid` at bar 1 and `assembly/keys_part.mid` below it at bar 5. You have **Bass** in bars 1 and 2, and **Keys** in bars 5 and 6.

- [x] Make a range from 1.1.000 to 3.1.000 (bars 1 and 2). The panel says "1 of 2 tracks" twice. Drag it by its arrow into **Cubase**, then **Reason**: only Bass arrives.
- [x] Add a second range from 9.1.000 to 11.1.000 (bars 9 and 10), where there is nothing. Its arrow is greyed, and the tooltip says the tracks have nothing in it.
- [x] Set **Export** to **Ranges · separate files**. The panel says "1 file(s)". **Save MIDI…** suggests `Range 1.mid`, and saves one file.
- [x] Delete Range 1 and press **Save MIDI…**. No file dialog opens, and the status bar says "Nothing to export: the chosen tracks have nothing in the ranges". Dragging the **Drag MIDI out** tile says the same.
- [x] Clear all ranges. Drop `assembly/bass_part_B.mid` at bar 9, then mute that clip and the Keys clip. The panel says "1 of 3 tracks · whole workspace", or "1 of 2" if the clip joined the Bass track. Save it and open it in **Cubase**: only the first Bass clip is there, and it ends at the end of bar 2.

**Real songs.** Each step stands alone: start it with **File ▸ New**. First set **Export** to **Ranges · rebase & concatenate** (Part 1 left it on separate files), with **Trim silence** off.

- [x] **Reason song: tracks that haven't started yet are left out.** Open `reason-check/SelfDef000(14).reason`. Make a range from 1.1.000 to 5.1.000 (bars 1 to 4). The panel says "5 of 11 tracks". Drag the range by its arrow into **Reason**: only **PAD - Moving Rythm**, **Melody**, **Melody double**, **Drum Basic** and **Raw Chords** arrive. The other six have no notes until bar 5 or later.
- [x] **The same song as a MIDI file from Reason: same result.** Open `reason-check/SelfDef000(14).mid`. Make the same range. The panel says "5 of 12 tracks". Drag it into **Reason**: the same five tracks arrive. Before the fix, all 12 did.
- [x] **A track with no music in it is left out of a whole export.** Open `reason-check/SelfDef000(14).mid` and make no range. It has a track called **Transport**, which Reason wrote with no notes. The panel says "11 of 12 tracks · whole workspace", and the arrow on **Transport**'s header is greyed. Drag the **Drag MIDI out** tile into **Reason**: every track except **Transport** arrives.
- [x] **A track with only controllers is kept.** Open `project-sets/Ditty-04-Macbook.cpr`. Make a range from 1.1.000 to 5.1.000 (bars 1 to 4). The panel says "5 of 13 tracks". Drag the range by its arrow into **Cubase**: **Intimate Strings** arrives with controllers and no notes, because its notes start at bar 5. **Epic Choir**, which has nothing until later, doesn't arrive.
- [x] **A chord track with only X (no chord) in the range is left out.** Open `project-cubase-phases/Tier 4/Cubase 16/c34c.cpr`. Click the colour box of **Chord Track** and choose **Export Chords As** ▸ **Both**. Drop `assembly/bass_part_A.mid` below the last track at bar 7, so that something is left to export. Make a range from 7.1.000 to 8.1.000 (bar 7), where **Chord Track** shows only X. The panel says "1 of 3 tracks". Drag the range by its arrow into **Cubase**: only **Bass** arrives.

## 1. Dropping files

- [ ] From Finder, drag `assembly/bass_part_A.mid` over the timeline. A line and a label follow the pointer and say where it will land. Drop it at bar 1: one track, **Bass**.
- [ ] Drag `assembly/bass_part_B.mid` onto the Bass lane at bar 3. The label says "Onto “Bass”", and the clip joins that track.
- [ ] Drag `assembly/keys_part.mid` onto the Bass lane. The label says nothing matches, and it becomes a new track, **Keys**.
- [ ] Select `bass_part_A.mid`, `bass_part_B.mid` and `bass_part_C_96ppq.mid` in Finder and drop them together below the tracks. A dialog asks how to place them. **Cancel** adds nothing. Drop them again and choose **End to End**: one new track with three clips in a row.
- [ ] Drag any file to the right edge of the timeline and hold it there. The timeline scrolls and grows. Leave the window without dropping: the view goes back to where it was.

## 2. Editing with a mouse and a trackpad

Open `assembly/seven_tracks_A-G.mid`: seven tracks of 12 bars. Do these with a mouse, then try a few with a trackpad.

- [ ] Hold ⌥ over a clip: a move cursor. At its edge: a resize cursor. Hold ⌘: scissors and a cut line. Hold ⌥⌘: a move cursor with a plus. Each changes as you press or release the keys, even with the pointer still.
- [ ] ⌥-drag a clip along its track: it follows the pointer and snaps. Press Shift during the drag: it stops snapping.
- [ ] ⌥⌘-drag a clip to another track: it's copied. Where clips overlap, the overlap is red.
- [ ] ⌥-drag a clip's right edge in, then right-click it ▸ **Restore Full Clip**.
- [ ] ⌘-click the middle of a clip: it splits there.
- [ ] Press ⌘Z once for each of those changes, until you're back where you started.
- [ ] Zoom with ⌘ and the wheel, and by pinching. Change lane height with ⌥ and the wheel. Scroll both ways. All are smooth, with no jumps. **Z** fits everything in view.
- [ ] Right-click a track's header, then its name: the track menu opens both times. With the pointer over a clip, press **M**: the clip mutes. Click a name to edit it, then right-click: cut, copy and paste. Close that menu: you can carry on typing.

## 3. Ranges and export to Finder

Open `assembly/seven_tracks_A-G.mid`. Each track repeats its own shape: once a bar in bars 1–4, twice in bars 5–8, three times in bars 9–12.

- [ ] Drag across empty space in the ruler to make three ranges: 1.1.000 to 5.1.000 (bars 1 to 4), 5.1.000 to 9.1.000 (bars 5 to 8) and 9.1.000 to 13.1.000 (bars 9 to 12).
- [ ] Click each range's padlock to lock it, then untick tracks so the first has only A and B, the second only C and D, the third only E and F. What's left out is hatched.
- [ ] Set **Export** to **Ranges · separate files** and drag the **Drag MIDI out** tile to a Finder folder. Three files arrive: `Range 1.mid`, `Range 2.mid` and `Range 3.mid`.
- [ ] Drag the arrow at the right of the second range's header to a different folder. Only `Range 2.mid` arrives.
- [ ] Drag the arrow on track A's header (beside the controller box) to a Finder folder. One file arrives, `A.mid`, with the whole track in it, not just the ranges.
- [ ] With **Export** still on **Ranges · separate files**, press **Save MIDI…** and save twice to the same folder with the same name. The second time, the app lists the files and asks before replacing them, and **Cancel** changes nothing. On the Mac only the app asked (2026-12-13). On Windows, note whether the save dialog asks a question of its own first.
- [ ] Set **Export** to **Ranges · rebase & concatenate** and press **Save MIDI…**. The suggested name joins the three range names.
- [ ] **File ▸ New**, then drop `Range 1.mid`, `Range 2.mid` and `Range 3.mid` one at a time at bar 1. You get six tracks: A and B with their shape once a bar, C and D twice, E and F three times.

## 4. Cubase and Reason

Use a project of your own. Listen to each result as well as looking at it.

- [ ] Drag two or three parts out of Cubase, one at a time, and drop each on its own track here at the right bar. Names and notes are right.
- [ ] Trim a clip so its edge cuts through a long note, then drag everything into **Cubase** with the **Drag MIDI out** tile. Tracks, positions and sounds are right, the cut note stops at the edge, and nothing hangs. If the project has a chord track, its chord names arrive in Cubase as markers at the right bars.
- [ ] Drag one range into **Cubase** by its arrow. Only that range arrives, with the right tracks.
- [ ] Drag a track that starts later than bar 1 into **Cubase** by the arrow on its header, and drop it at bar 1. One track arrives, named after it, with its parts at the right bars.
- [ ] Do the last three steps with **Reason**.
- [ ] Open `reason-check/2_assembled_two_channels.mid` and drag it into Reason: the track arrives as two tracks, one for each channel. Here, click the track's colour box ▸ **Export MIDI channel** ▸ **1** and drag it again: one track. Reason may add a **Controller #254** lane, which is a known fault.
- [ ] Open `reason-check/curves for simplify.reason`. Save it as MIDI twice, without and with **Simplify CC data**, and import both into Reason. The curves match, and the second has far fewer points.
- [ ] Open `project-cubase-phases/Verify/vocalfun001(16).cpr`, tick **Omnivocal lyrics** and drag the **Omnivocal Reeve** track to an Omnivocal track in **Cubase**. "Living", "edge", "down" and "far" are held, and "on" starts on its own note.
- [ ] Open `project-cubase-phases/Verify/Beat003vs.cpr`. Click the colour box of **Chord Track**, at the top ▸ **Export Chords As** ▸ **Both**, and drag it by the arrow on its header to bar 1 of an empty **Cubase** project. A marker track arrives with the names, and a MIDI track, **Chord Track (notes)**: C from bar 3 and G from bar 5 on both. The chords sound right, and none hangs.
- [ ] Choose **Block chords** and drag it into **Reason** at bar 1. The notes are at the same bars.

## 5. DAW projects

Use a recent project of your own for each DAW, and leave it open in the DAW. This matters most after Cubase or Reason has been updated.

- [ ] Drop the **Cubase** project on an empty workspace. Clip positions, names, mutes and tempo match Cubase. Use one with a chord track, with seventh chords from Cubase's own chord detection if you have one: every chord is there, at the right bar and with the same sharps and flats. Right-click a track's header ▸ **Source Info…** lists what was left out.
- [ ] The same with a **Reason** song.
- [ ] Both DAWs can still save their project afterwards.
- [ ] Drag a range from each import back into its own DAW. It sounds like the original.

## 6. Mirror mode

- [ ] **File ▸ Open & Mirror MIDI/Project File…** and choose a copy of a Cubase project. Open the same copy in Cubase. Here, the window has a cyan frame and a banner naming the file.
- [ ] Make a range, lock it and untick a track. Mute another track. In Cubase, move a part and save. Within about two seconds the part moves here, and the range, the lock and the mute are unchanged. If the project has a chord track, change a chord and save: the new name arrives here.
- [ ] Click a track's colour box to open its menu. In Cubase, move a part and save. The part moves here, and the menu still works.
- [ ] Drag the range out into another Cubase project.
- [ ] Press **Unmirror**. You can edit again, and saving in Cubase changes nothing here.
- [ ] Do the same with a Reason song.
- [ ] Mirror your largest project and save it. The app stays usable while it reads, and never shows half a project.
- [ ] Only if mirror mode has changed: leave it mirroring for an hour of normal work, with a dozen saves. It stays quick, and its memory in Activity Monitor doesn't keep climbing. (Last passed 2026-12-12.)

If a save is missed, note the time and keep the log: **File ▸ Show Mirror Log**.

## 7. Closing and reopening

- [ ] Drop in a copy of a MIDI file or project. Make a range, click in its name box, type a name and quit at once. Delete the copy, then reopen the app. The music, the range and its name are all there.
- [ ] Work for ten minutes or so with a large project. The app never pauses as it saves by itself.
- [ ] Make a change, leave the app alone for three minutes, then force-quit it and reopen it. The change is there, and a message says the last run didn't close cleanly.

## 8. How it looks

- [ ] Open `project-sets/indy-001x.cpr`. The marker row appears, and its text is readable. The **Markers** button hides and shows it.
- [ ] Open `reason-check/curves for simplify.reason` and choose **1 Mod Wheel** from the **Controller** list. The curves look like Reason's own. Try both icon buttons beside the list.
- [ ] Open `project-cubase-phases/Verify/vocalfun001(16).cpr` and zoom in around bar 3. The words show along the bottom of the clips on the Omnivocal tracks, with their sounds below and the notes clear of both. Make the lanes shorter: the sounds go first, then the words.
- [ ] Open your largest project. Zoom right out, then scroll: it stays smooth.
- [ ] Make the track panel as narrow as it goes. Nothing overlaps or is cut off in the track headers.
- [ ] In **Source Info…** for a Cubase project, every value can be read by scrolling, and you can copy the path.

## 9. The Mac release

Use the DMG you are about to publish. If an older copy is in Applications, replace it, so Finder can't open the wrong one.

- [ ] Install it over the previous version and open it. There are no warnings, and your last session is there.
- [ ] **About** shows the new version and the icon.
- [ ] Select two MIDI files in Finder ▸ **Open With** ▸ MIDI Interchange, with the app already running. Both are added to the open window, once each.

## 10. The Windows release

Windows is tested only at release time.

- [ ] Run the Setup program over the previous version. Your last session is there, and **About** shows the new version.
- [ ] The app in the portable zip runs.
- [ ] Do sections 1 to 3, using Explorer.
- [ ] Click a track's colour box ▸ **Export MIDI channel** ▸ **16**. The number and the three dots below it are both clear.
- [ ] Select several MIDI files in Explorer ▸ **Open with** ▸ MIDI Interchange: one window, with each file added once. Try it again while the app is still starting.
- [ ] Make a change, leave the app alone for three minutes, then end it in Task Manager and reopen it. The change is there, and a message says the last run didn't close cleanly.
- [ ] Uninstall, then install again. Your last session is still there.
- [ ] If you have a DAW on that PC, drag a clip each way. Record the result in the README's [Works with](../../README.md#works-with) table.
- [ ] Run the full test suite. The Windows-only tests run here and are skipped on a Mac:

```powershell
.venv\Scripts\python -m pytest -q -rs
```
