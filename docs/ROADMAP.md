# Roadmap: outstanding work

All outstanding features and fixes, agreed or not, are listed here and only here. Each feature gets its own plan in [plans/](plans) and its own branch when it is picked up. When something is finished, remove it from this list; its plan records how it was done.

Updated 2026-12-05.

## Agreed, not started

- **Chord track** (agreed 2026-12-06, for 0.6.0): tag a marker/text track of chord names as a chord track (or read Cubase's own), and export or drag it out as block chords. See [the plan](plans/0.6.0/chord-track.md); earlier notes in the [Cubase chord plan](plans/0.4.0/cubase-chord-track.md).

- **Track menu on the colour pop-up** (agreed 2026-12-07, for 0.6.0, as Part C of the chord track, after Part B): drop the track right-click menu and put its actions on the colour pop-up, with a tiny hamburger or three dots on or beside the colour box to show where the menu is. Right-click opens the same pop-up for compatibility. See Part C of [the chord track plan](plans/0.6.0/chord-track.md).

- **More direct DAW project readers** (2026-11-16): the investigation and first readers are done: DAWproject, Cubase 15/16 and Reason 13/14 are implemented and checked against each DAW's own MIDI export (see the [DAWproject](plans/0.4.0/dawproject-import.md), [Cubase](plans/0.4.0/cubase-import.md) and [Reason](plans/0.4.0/reason-import.md) plans, TEST_CHECKLIST sections 8n and 8o, and the README). What's left, in the user's order of priority:
  - **Cubase before 15** (agreed, later): fixtures are in `samples/` (a Cubase 13 file, `argontest003`); older versions are rejected cleanly for now.
  - **Logic** (secondary) and **Reaper, Bitwig, Ableton, FL Studio** (low priority; the user uses only Reason and Cubase). Feasibility and order are in the [desk research](investigation/daw-desk-research.md). **Studio One is deferred**; there is no access to it for testing.
  - Each reader keeps the shared rules: read only, never modify the project; report what was skipped; fail cleanly on unreadable files; preserve track and clip mute states.


## Suggested, not agreed

- **Small fixes noted while testing the chord track** (owner, 2026-12-12; need the owner's agreement): a key to delete a clip; the range header text too dim; the track-name tooltip on big Cubase projects shows too much (only high-importance information); the file name of a single-file separate export ("Range 1 + Range 2.mid" though it holds only Range 2). Detail in the "Open items" section of [the chord track plan](plans/0.6.0/chord-track.md).

- **GitHub Actions build for the Windows app** (2026-12-06): build the Windows release on GitHub instead of by hand on the Windows PC. The owner has this working in the `MazieSaver2` project (`../MazieSaver2`), which is the reference. Open points for the plan: how it fits the release skill's "both platforms build one named commit" rule, signing and secrets (kept out of the repository), and whether the workflow also runs the test suite.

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

- **Splitting chord events can lose chords** (bug, owner's observation 2026-12-10 while testing the chord track; to look at later, not yet reproduced or investigated).

- **Editable chord tracks** (noted 2026-12-06, needs more thought): make a chord track's chords editable as clips, for example a one-way "Convert to MIDI track" that turns block chords into ordinary note clips, or a full chord-clip edit mode. Probably needs better clip editing first, such as joining clips. Not part of the [chord track](plans/0.6.0/chord-track.md) feature.
- **Chord track enhancements** (noted 2026-12-06): voicing options, at least open and closed, as a per-track choice; and parsing clip names into chord tracks, probably together with chord track editing. See [the chord track plan](plans/0.6.0/chord-track.md).

- **Cubase expression-map articulations as text** (noted 2026-11-16, maybe): Cubase's own MIDI export writes each articulation of an expression map as a text event on its track (BBCSO: "Legato", "Spiccato", "StacSs"...). The native reader could import them the same way, so articulations survive to other DAWs. Needs finding where they're stored in the project. See [the Cubase plan](plans/0.4.0/cubase-import.md).
- **Reason pattern devices as notes** (agreed 2026-11-15, maybe): render unconverted pattern clips (Redrum, Matrix and similar) from the pattern data stored in the rack device, as Cubase decision 8 does for Pattern Editor parts. Reason's own MIDI export leaves them out, so the first reader reports them as skipped. See [the Reason plan](plans/0.4.0/reason-import.md).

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
  - A possible change: the click locks the range and applies the change in one step. See [the mute/solo plan](plans/0.2.2/mute-solo.md).
- **Keys and modifiers:**
  - Review the UI's keyboard shortcuts and drag modifiers as a whole. Shift on clip move/copy now bypasses snap on the source track and preserves original time on another/new track.

## Future settings page

Not planned yet. These options exist, or are planned, in code but have no UI. They're collected here so a settings page can expose them later.

- **Include disabled Cubase tracks** (planned reader option `include_disabled`, default off): see [the plan](plans/0.5.0/cubase-disabled-tracks.md).
- **Show Markers** (QSettings `show_markers`, default on): the marker row in the timeline header. It also has a toolbar button. See [the timeline management plan](plans/0.3.0/timeline-management.md).
- **Session persistence:** internal enable/disable setting, default on. Gate session restoration and saving; expose a switch here later if needed. See [the plan](plans/0.3.0/session-persistence.md).
- **Notes that started before an edge** (`ExportOptions.partial_notes`, default on): they sound from a range or clip-trim edge, or are dropped.
- **What a drop replaces** (`Placement.compare_full_extent`, default visible edges): a dropped clip replaces one whose trimmed start and end match, or one whose full extent matches.
