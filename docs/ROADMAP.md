# Roadmap: outstanding work

All outstanding features and fixes, agreed or not, are listed here and only here. Each feature gets its own plan in [plans/](plans) and its own branch when it is picked up. When something is finished, remove it from this list. [APP.md](APP.md) says what the app does now, and the [release history](development/RELEASE_HISTORY.md#old-plans) says where to find old plans.

Updated 2026-12-29.

## Agreed, not started

- **Chord track** (agreed 2026-12-06, for 0.6.0): tag a marker/text track of chord names as a chord track (or read Cubase's own), and export or drag it out as block chords. See [the plan](plans/0.6.0/chord-track.md); earlier notes in the [Cubase chord plan](plans/0.4.0/cubase-chord-track.md). Its actions go on the track menu, on the colour box.

- **Range exports leave out empty tracks** (agreed 2026-12-09; its own branch, agreed 2026-12-12; no version set): a track that a range includes is written today even when it has nothing in that range. Leave it out. The agreed plan is on the abandoned chord branch: `git show 8081677:docs/plans/0.6.0/range-export-empty-tracks.md`. It was built there as `a72160d` and passed the owner's testing, but that code also handles chord tracks, so it can't be taken as it is. One of its decisions has since changed: it left whole exports alone, but a track with only muted clips is now to be left out of those too (see Small behaviour changes below). The check it needs, whether a track has anything of its own in a range, now exists: `has_own_events` in `core/export_smf.py`, built for **Save Track Ranges**.

- **Small behaviour changes** (agreed 2026-12-12, no version set): found while writing [APP.md](APP.md), which describes what the app does now and needs updating with each one.
  - **Markers in muted clips:** hide them from the marker row. Today they show there but don't export.
  - **Muted clips in a whole export:** ignore them fully. Today they still count towards the file's length, and a track with only muted clips exports as an empty track.
  - **Tempo map of an emptied workspace:** when no clips are left, the next import sets the tempo map, as in a new workspace. Today the old map stays until another is chosen.
  - **Export mode after undoing the only range:** if adding that range switched the mode from Whole workspace to rebase & concatenate, undoing it switches the mode back. Today only the mode shown is wrong: with no ranges, an export is the whole workspace either way.
  - **Tempo map of the first file dropped:** move its tempo and time signature changes to where the file lands. Today they stay counted from bar 1, so a file dropped at bar 5 plays against the wrong tempos. Whether choosing another file's map later should also move it is still only suggested (see More sophisticated tempo mapping, below).
  - **Colour while mirroring** (agreed 2026-12-27): let a mirrored track's colour be changed from its menu, as its mute and solo can be. Today the menu leaves the colours out. A mirrored save already keeps a track's colour (`mirror.carry_over`). The README says the edits that are switched off would be overwritten at the next save: that isn't so for colour, and it changes with this.

- **Message for Reason 12.6 songs** (agreed 2026-12-13, no version set): the app refuses them and says they're encrypted, but the one we have isn't. Keep refusing them and asking for a re-save in Reason 13 or later, but don't say they're encrypted. The README's line about Reason 12 and earlier changes with it. Reading them isn't planned: checking that would need a 12.6 song with Reason's own MIDI export ([format notes](investigation/formats/REASON_FILE_FORMAT.md#8-other-open-questions), question 8.1).

- **More direct DAW project readers** (2026-11-16): the investigation and first readers are done: DAWproject, Cubase 15/16 and Reason 13/14 are implemented and checked against each DAW's own MIDI export (see the README, and the format notes for [Cubase](investigation/formats/CUBASE_FILE_FORMAT.md) and [Reason](investigation/formats/REASON_FILE_FORMAT.md)). What's left, in the user's order of priority:
  - **Cubase before 15** (agreed, later): fixtures are in `samples/` (a Cubase 13 file, `argontest003`); older versions are rejected cleanly for now.
  - **Logic** (secondary) and **Reaper, Bitwig, Ableton, FL Studio** (low priority; the user uses only Reason and Cubase). Feasibility and order are in the [desk research](investigation/daw-desk-research.md). **Studio One is deferred**; there is no access to it for testing.
  - Each reader keeps the shared rules: read only, never modify the project; report what was skipped; fail cleanly on unreadable files; preserve track and clip mute states.


## Suggested, not agreed

- **Faults noted while writing APP.md** (2026-12-12): the fixes haven't been discussed. Update [APP.md](APP.md) when one is fixed.
  - **Dragging a track's only clip below the last track:** the track moves to the end, but its colour, export channel and mute are reset. The menu's **New Track** did the same, and is now greyed for a track's only clip.
  - **Empty undo step:** clicking a clip or range edge without moving it adds one.
  - **Escape doesn't cancel a clip drag** within the timeline.
  - **Restoring a trimmed clip can start it before bar 1:** this happens when the trimmed clip was moved close to bar 1. A whole export then squeezes the early events onto bar 1, some as zero-length notes. To decide: what restoring should do there.
  - **A lyrics or marker track loses its "meta" label:** dragging a clip with notes or controllers across the track, without dropping it there, is enough.
  - **Open… tooltip is out of date:** it mentions only MIDI and DAWproject files, not Cubase or Reason projects.
  - **File count for separate files is too high:** the export panel and drag tile count every range, even one with no tracks, which writes no file.
  - **A lyric or text event of exactly 128 bytes** stops the saved session reopening. It's too unlikely to matter; if a fix is ever wanted, the easy one is to pad such a text to 129 bytes (owner, 2026-12-14).

- **Small fixes noted while testing the chord track** (owner, 2026-12-10 to 2026-12-12): not about chords.
  - **A key to delete a clip:** only the right-click menu does it today. The Delete key deletes the selected range, so the two need to work together.
  - **Range header text is too dim:** it should be closer in brightness to the drag handle.
  - **Track tooltip shows too much on big Cubase projects:** for example, the names of 100 disabled tracks. Show only what's important; Source Info has the rest.
  - **Separate files, when only one is written:** the file is named after every range ("Range 1 + Range 2.mid") though it holds only one. Suggested: name it after the range it holds. Today this happens when the other ranges include no tracks; leaving out empty tracks (agreed, above) would make it more common.

- **Finder's Open With can bring the app forward without opening the file** (owner, 2026-12-26; Mac): seen with a copy run from source open, and MIDI Interchange chosen in Finder's **Open With** (this Mac has two built copies, installed and in `dist`, both 0.5.0).
  - **Likely cause** (from reading the code, not reproduced): the second copy hands its files to the one already running and quits, but macOS gives it the file name a moment after launch. It checks only once (`main.py`), so it can hand over an empty list. No message is shown.
  - **When:** only when the running copy isn't the one Finder launches, such as a source or `dist` copy beside the installed app. The installed app on its own should be fine; that isn't tested.
  - **Possible fix:** wait briefly for the file name before handing over.

- **Scroll while reordering tracks** (2026-12-13): dragging a track's ⋮⋮ handle doesn't scroll the track list, so moving a track a long way takes several drags. Scroll when the drag reaches the top or bottom edge. Found while planning the track menu, which removed Move Up and Move Down.

- **GitHub Actions build for the Windows app** (2026-12-06): build the Windows release on GitHub instead of by hand on the Windows PC. The owner has this working in the `MazieSaver2` project (`../MazieSaver2`), which is the reference. Open points for the plan: how it fits the release skill's "both platforms build one named commit" rule, signing and secrets (kept out of the repository), and whether the workflow also runs the test suite.

- **Packaging ideas** (kept from the old design notes, 2026-12-12):
  - **Smaller app:** leave out the Qt plugins the app doesn't use. The notes put the app at about 100 MB and say this could save a lot.
  - **Intel Mac version:** an Intel or universal build. The Mac app runs only on Apple silicon today.

- **Lyrics from the Cubase 15 Omnivocal beta** (owner, 2026-12-13, possibly in future): the beta kept its lyrics and sounds together in the **Text** field of notes, as in "Kettles[k eh]". They aren't read; Source Info only reports them. `Beat003vs.cpr` is the one sample. To decide: how to tell lyrics from other text typed in that field.

- **Choose the text encoding on export** (owner, 2026-12-13; likely to be needed): lyrics, markers and track names with accents or other special characters, written the way the receiving app reads them.
  - **Why:** no single encoding suits every app. Cubase 16 writes Windows-1252 and misreads UTF-8 (owner's tests), so accents in a UTF-8 file from another app arrive wrong in Cubase. Most modern apps are thought to use UTF-8.
  - **Possible:** an export option with three choices: as it came in, UTF-8, or Windows-1252 for Cubase.
  - **Track names need a form of their own:** Cubase 16 on the Mac reads them as Mac Roman, not the Windows-1252 it uses for lyrics and markers (owner's tests, 2026-12-14). So a track renamed "Café" in the app arrives as "Caf√©". An accented name from a Cubase project, which is written as Windows-1252, arrives wrong too.
  - **To find out first:** which encoding Reason reads for names and lyrics, how Cubase writes an accented track name in its own export, what Cubase on Windows does, and what to do with characters these forms don't have.
  - **Reading more encodings,** such as Japanese Shift-JIS or Central European: only when a real file needs one. The app reads UTF-8 and Windows-1252.

- **Cubase controller curves** (put off 2026-11-15): a curve drawn between two points comes in as just the points. Cubase's own MIDI export writes the whole curve.

- **Bar numbers from Cubase's bar offset** (2026-11-15): number the ruler's bars as the Cubase project shows them, when that project supplies the tempo map. The offset is already recorded.

- **Choose how much Simplify CC data thins** (noted 2026-11-18): the limit is fixed at one step for controllers, as constants in `core/simplify.py`.

- **Export/drag filename decoration** (speculative, 2026-11-16: not sure it's needed):
  - Names are mostly fixed today: a range name, a join of range names such as "Verse + Chorus", or `Range N`.
  - Possible: decoration, at least bar numbers (range start–end) or other distinguishing details.

- **More sophisticated tempo mapping** (2026-11-14):
  - Today the workspace uses one whole file's tempo map. Possible: take different files' maps for different sections, for example when files are laid End to End or verse and chorus come from different apps.
  - Related gaps in the current switch: adopting a file's map doesn't shift it to where the file was placed, and a file's map is lost when its last clip is removed, unless it's the current tempo source.
- **Several controllers shown at once** (2026-11-19, possible enhancement to the controller display): today the picker shows one controller at a time, with an optional per-track override. Showing several would need a design for how lines are told apart.
- **Scroll bar zoom:** drag the ends of the horizontal scroll bar to zoom, as other apps do (studio, 2026-11-10).

- **"Open With" for DAW project files** (2026-11-16, considering, leaning no): the macOS bundle and the Windows installer register only MIDI extensions (`.mid`, `.midi`, `.smf`), so right-click ▸ Open With and Dock-icon drops don't take `.cpr`, `.reason` or `.dawproject`; dragging them onto the window works. Registering them could put the app in the way of double-clicking a project to open the DAW, so the default is to leave it out. If added, offer it only under "Open With" and never as the default handler. `.kar` and `.rmi` are read by the MIDI reader but not registered either.
- **Hide muted material temporarily** (2026-11-16, maybe): projects with many muted clips (Reason Blocks, Cubase alternates) are hard to work with, because the muted clips sit over or between the ones that sound. A view toggle, in the toolbar and the View menu like Show Markers, would hide muted clips, and possibly muted tracks too, while it's on. It would only affect display and hit-testing: the clips stay in the workspace and keep their mute state, hidden clips are still skipped on export exactly as muted clips are now, and un-hiding brings them back unchanged. Open questions: whether muted tracks hide as well or only muted clips, whether a hidden clip can be selected by a range or drag, and how to show that something is hidden (a count on the toggle).
- **About box: mention project files** (2026-11-16, 0.5.0): say that the app opens Cubase, Reason and DAWproject projects directly, with their supported versions, alongside the MIDI description.
- **Rename the app** (2026-11-16, under consideration, **not agreed**): "MIDI Interchange" is too generic to search for. Favourite so far: **PhraseStage**. Probably done at 1.0, not 0.5.0; the git project would be renamed at the same time. Inventory so we're ready (counts from 2026-11-16):
  - **Display name** (about 124 hits in 31 files): window and About box, README, `main.py` `APP_NAME`, docs and release notes, `.vscode/launch.json`, `tools/make_icons.py`, the default export name "MIDI Interchange Export", the drag temp folder name.
  - **Package name** `midi_interchange` (about 194 hits in 44 files, including every test import): a mechanical rename, but it touches almost everything, so it needs its own commit with no other changes.
  - **User data continuity (the careful part):** `QSettings("MIDI Interchange", "MIDI Interchange")` and the application and organisation name decide where settings and the saved session live. Renaming strands them, so the new version should find and migrate the old location once, or people lose their restored workspace.
  - **Packaging:** macOS bundle name `MIDI Interchange.app` and `bundle_identifier` `com.midiinterchange.app`; a new bundle identifier is a new app to macOS (preferences, notarisation history, Open With). **Keep the Windows installer's `AppId` GUID** so installs upgrade in place; change only the display name, install folder, exe and file names. Release asset names `MIDI-Interchange-<ver>-…`, the build scripts, and the single-instance lock name (`midi-interchange-…`).
  - **Repository and links:** GitHub renames redirect the old URL, but the README, release notes and the release skill use `AndyJBuchanan/MIDI-Interchange` explicitly; update them, and the remote URL on each machine. Old release notes keep the old name (they are history).
  - **Before choosing:** search for existing products and trademarks with the name, and check the GitHub repository name is free. No domain or web page is planned.

## Later, after more real-world use

- **Editable chord tracks** (noted 2026-12-06, needs more thought): make a chord track's chords editable as clips, for example a one-way "Convert to MIDI track" that turns block chords into ordinary note clips, or a full chord-clip edit mode. Probably needs better clip editing first, such as joining clips. Not part of the [chord track](plans/0.6.0/chord-track.md) feature.
- **Chord track enhancements** (noted 2026-12-06): voicing options, at least open and closed, as a per-track choice; and parsing clip names into chord tracks, probably together with chord track editing. See [the chord track plan](plans/0.6.0/chord-track.md).

- **Cubase expression-map articulations as text** (noted 2026-11-16, maybe): Cubase's own MIDI export writes each articulation of an expression map as a text event on its track (BBCSO: "Legato", "Spiccato", "StacSs"...). The native reader could import them the same way, so articulations survive to other DAWs. Where they're stored is now known: see the [Cubase format notes](investigation/formats/CUBASE_FILE_FORMAT.md#414-expression-maps-and-articulations).
- **Cubase Pattern Editor parts as notes** (how it should work was decided 2026-11-15; put here 2026-12-13): today they're skipped and reported. The aim, what's known and the test projects needed are in the [Cubase format notes](investigation/formats/CUBASE_FILE_FORMAT.md#q12-other-open-items), Q12.
- **Reason pattern devices as notes** (agreed 2026-11-15, maybe): render unconverted pattern clips (Redrum, Matrix and similar) from the pattern data stored in the rack device. Reason's own MIDI export leaves them out, so the first reader reports them as skipped. How the devices store their patterns isn't known yet: see the [Reason format notes](investigation/formats/REASON_FILE_FORMAT.md#8-other-open-questions), question 8.4.

- **Imported note tails beyond part ends** (deferred by agreement, 2026-11-14): keep current clip-edge cutting for now. Consider a tail-preservation policy later, including its interaction with user trims, loops and ranges. This does not block provisional DAWproject completion. See the [Ditty](investigation/DAWPROJECT_DITTY_FINDINGS.md) and [other-pair](investigation/DAWPROJECT_OTHER_PAIRS_FINDINGS.md) evidence; no Cubase-export repair is planned.

- **Intermittent cursor switching** (reported during clip-splitting verification, 2026-11-14): cursors occasionally stop switching. The user has observed this throughout the app's development, before clip splitting; the cause is unknown. Investigate later when a reproducible case is available. Clip-splitting manual checks otherwise passed.
- **Reason project vs its own MIDI export: extra CC data** (noted 2026-11-21, to investigate): in `DumDum001-9_mix2(14)-folders`, the `.reason` file and Reason's MIDI export of it don't match. The export seems to hold CC data that was probably automation in the project, and our `.reason` reader doesn't bring it in. Not investigated yet. Compare the two imports controller by controller (the Controller list helps), find where that data lives in the song file, and decide whether it can be read.
- **Reason Controller #254 automation lane** (known issue, deferred by agreement, 2026-11-13): channel-override export worked, but Reason added an unwanted automation lane. Zeroing release velocities did not remove it. Users can delete the lane; further investigation is deferred. See [the findings](investigation/INTEROP_FINDINGS.md#reason-unexpected-automation-lane-after-channel-override-2026-11-13).
- **Esc cancellation of incoming macOS drags** (deferred by agreement, 2026-11-12):
  - Finder → Finder cancels, but Finder → MIDI Interchange doesn't. Cubase → Finder and Cubase → MIDI Interchange both fail to cancel.
  - Investigate the Finder difference, and whether native handling can help. Don't assume the destination can cancel another app's drag.
  - Keep restoring the timeline when a drag leaves the window.
  - See [the recorded results](investigation/INTEROP_FINDINGS.md#esc-during-incoming-drags-studio-report-2026-11-12).
- **Clicking a greyed-out range checkbox:**
  - On an unlocked range, this does nothing for now (agreed 2026-11-12).
  - A possible change: the click locks the range and applies the change in one step.
- **Keys and modifiers:**
  - Review the UI's keyboard shortcuts and drag modifiers as a whole. Shift on clip move/copy now bypasses snap on the source track and preserves original time on another/new track.

## Future settings page

Not planned yet. These options exist, or are planned, in code but have no UI. They're collected here so a settings page can expose them later.

- **Include disabled Cubase tracks** (reader option `include_disabled`, default off): they come in muted.
- **Show Markers** (QSettings `show_markers`, default on): the marker row in the timeline header. It also has a toolbar button.
- **Session persistence:** internal enable/disable setting, default on. Gate session restoration and saving; expose a switch here later if needed. See [The saved session](APP.md#the-saved-session).
- **Notes that started before an edge** (`ExportOptions.partial_notes`, default on): they sound from a range or clip-trim edge, or are dropped.
- **What a drop replaces** (`Placement.compare_full_extent`, default visible edges): a dropped clip replaces one whose trimmed start and end match, or one whose full extent matches.
