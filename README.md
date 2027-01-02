# MIDI Interchange

A palette for MIDI on its way between music apps. Drop in bits of MIDI from the apps you're working with, hold them and shape them in one place, then hand exactly what's needed to the next app.

Moving MIDI between apps is full of friction: each app drags MIDI in a different, often one-way, way. Cubase drags out one clip at a time with no position, Logic can't drag MIDI out at all, and there's no shared MIDI clipboard. MIDI Interchange sits in the middle. It takes whatever each app can give, lets you collect, trim and choose, and hands it on as plain MIDI files, the one format that works with almost every app.

**New in 0.4: open DAW projects directly.** Drop a saved Cubase (`.cpr`) or Reason (`.reason`) project onto the window and its whole arrangement arrives as MIDI: every track and clip in place, with tempo, mutes and controllers, and no export step in the DAW. DAWproject files work too. See [Open DAW projects directly](#open-daw-projects-directly).

**New in 0.5: mirror a project while you work.** Open a project with **Open & Mirror** and the app watches it, re-reading the file each time you save in the DAW. The latest saved state is always on the timeline, ready to export or drag out, with no re-importing in between. See [Mirror a project while you work](#mirror-a-project-while-you-work).

It isn't a DAW or an arranger: there's no playback, no instruments and no note editing. Your source files are never changed.

## Download

The current release is **[v0.5.0-pre](https://github.com/AndyJBuchanan/MIDI-Interchange/releases/tag/v0.5.0-pre)** (2026-11-23), a pre-release. All releases are on the [Releases page](https://github.com/AndyJBuchanan/MIDI-Interchange/releases); you don't need to build anything.

| Your computer | Download |
|---|---|
| Mac with Apple silicon, macOS 15 or newer | `MIDI-Interchange-<ver>-macOS-arm64.dmg`: signed and notarised |
| Windows 10 / 11 (64-bit) | `MIDI-Interchange-<ver>-Windows-x64-Setup.exe` (installer), or the portable `.zip`. Not code-signed yet, so Windows may warn: **More info ▸ Run anyway** |

## What it's for

- **Skip the export step with supported DAW project versions.** Open a Cubase or Reason project straight from its file and take the arrangement from there.
- **Collect from apps that give MIDI out a clip at a time.** Drag Cubase parts in one by one and drop each on its track at the bar it belongs to.
- **Round trips.** Send tracks to another app (Staccato.ai, for example), then drop what comes back on one of its tracks: every part lands back on its own track, even when the app has renamed the song.
- **Hand on exactly what the next app needs.** Mark ranges, choose which tracks each range sends, and drag the result straight into the next app, or into a folder. Or drag out a single track.
- **Keep what matters intact.** Notes cut cleanly at range edges with nothing stuck, instrument and controller settings are carried into each range, and lyrics, markers and other MIDI data survive.

## How to use it

Shortcuts are shown for macOS; on Windows use Ctrl for ⌘ and Alt for ⌥ (Option). The pictures below were made from a small demo song by [tools/make_readme_screenshots.py](tools/make_readme_screenshots.py), so they show the real app.

### The idea in one minute

MIDI Interchange has one big canvas: the **timeline**. Everything you bring in shows up on it as **clips** on **tracks**, laid out in bars and beats. You work in three steps:

1. **Collect.** Drag MIDI in from your other apps (or open files) and drop it where it belongs on the timeline.
2. **Choose.** Mark **ranges** on the timeline: the bars you want to hand on. Decide which tracks each range sends.
3. **Hand on.** Drag the result into the next app, or save it as MIDI files. Your sources are never changed.

Ranges are optional, but they're what make this a palette rather than a file shuffler: you pick the verse from one app, the chorus from another, drop the drums out of one range, and export the lot as one file or as separate files.

### The window

![The main window, annotated](docs/images/01-window.png)

1. **Toolbar:** New, Open, **Mirror…** (see [Mirror a project while you work](#mirror-a-project-while-you-work)), Save MIDI, Undo/Redo, zoom, the Snap list, the **Markers** button, the **Controller** list with its two icon buttons (see [See controller data](#see-controller-data)), Clear All Ranges, and About at the far right.
2. **Ruler and info rows:** bar numbers, then tempo and time signature, then markers. The **marker row** appears only when there is a marker to show: it lists the markers of the tracks an export with no ranges would include (so muting a track removes its markers), each in its track's colour. The **Markers** button (also Timing ▸ Show Markers) turns the row off; markers still show in their lanes and are still exported. The button's setting is remembered between runs.
3. **Range strip:** your ranges, as amber bars. This is where you make and move them.
4. **Track panel:** its title band says **TRACKS** with how many tracks currently count (not muted, or soloed) out of the total, an **(i)** that opens the Sources dialog (every source in the session, the tracks each feeds, and **Solo all source tracks**), and **M** and **S** boxes that clear all mutes or solos (lit while any are set). Below it, each **track header** has colour, **M**ute, **S**olo, name, a ✕ to remove, and a line saying how many clips and sources the track holds and its channel. Drag ⋮⋮ to reorder. A small box under the ✕ shows which controller the track displays (CC1, PB, AT), red when the track overrides the toolbar choice. The **arrow** beside that box drags the whole track out (see [Step 5](#step-5-hand-it-on)); in short lanes it moves up beside the ✕.
5. **Lanes:** one per track, showing its clips with their notes, lyrics and text. The timeline is this whole area.
6. **Bottom panel:** the selected range's name and exact positions, then the export controls: the mode, the **Drag MIDI out** tile and **Save MIDI…**.

Zoom with ⌘ + wheel, a trackpad pinch, ⌘= / ⌘- (or the toolbar), and ⌘0 or **Z** to fit everything. The **Snap** list (off, bar, beat, 1/8, 1/16, 1/32, 1/8T, 1/16T) controls how drags line up with the grid; hold **Shift** while dragging to ignore it.

### Step 1: Bring MIDI in

Drag MIDI from another app, or `.mid` / `.dawproject` / `.cpr` / `.reason` files and folders, onto the window. You can also use File ▸ Open (⌘O), open a file with the app from the Finder or Explorer, or pass paths on the command line. Each import **adds** to what you already hold, including files opened from the Finder or Explorer while the app is running: only one copy of the app runs, and it takes them into its open window.

A project file arrives as a whole song: see the next section.

![Dragging a clip in, with the landing preview](docs/images/02-drag-in.png)

While you drag, a line on the timeline and a label show exactly where the MIDI will land (1), and **what the label says is what happens**:

- **Over a track's lane:** it joins that track at the line's (snapped) time, but **only if the names match** (ignoring case and spacing; a renamed track still matches its original name). If nothing matches, it arrives as new track(s) at that time, and the label and status bar say why.
- **Over a track header:** the same, at bar 1.
- **Anywhere else:** new track(s), at the line's time over the timeline or at bar 1 elsewhere.

Clips dragged out of a DAW carry no position of their own, so this is how you put each one where it belongs: drop the verse at bar 1, the chorus at bar 9, onto the same track.

Dragging near either edge of the timeline scrolls it, and it grows as you drag right, so you can reach later in the song. Dropping keeps only the length needed for the content, and leaving the window mid-drag restores the previous view. (Esc doesn't cancel an incoming drag from Finder or Cubase on macOS; that depends on the other app.)

**Dropping several files at once** asks how to place them:

- **End to End:** each file starts where the previous one ends, on **one** new track named after the first file's track. Multi-track files line up by track position, and [chord tracks](#chord-tracks) only with each other. Separate range files exported from here may not line up this way, because each leaves out the tracks that have nothing in its range. Drop those one at a time onto a matching track instead, which goes by name.
- **All at Cursor:** each file lands at the cursor, with the usual name matching.

**Round trips** work the way you'd hope. Send tracks to another app, then drop what comes back on one of its tracks: when a multi-track file matches the track you drop it on, its other tracks also join their same-named tracks, and the rest become new tracks.

- A file that repeats a track name (Staccato.ai files can) pairs its copies in order with the existing same-named tracks.
- A dropped clip with exactly the same start and end as one already on the track **replaces** it (a trimmed clip counts by its visible edges). Partial overlaps are kept and tinted.
- **Song titles:** Staccato.ai names tracks "part - song" and changes the song between generations. If no name matches exactly, names are compared again without a known song title, so "Drums - Staccato Generation" joins "Drums - Industrial EBM Anthem"; the status bar says when it did. A song title is known only from the file itself (its tempo track's name, or an ending all its tracks share), so DAW clips such as "Lead - Verse" and "Lead - Chorus" never match.

The first file with a tempo map sets the workspace tempo. Its map starts at the bar where you dropped the file, so its tempo changes stay with its notes; earlier bars have the tempo and time signature the file starts with. Once every clip has gone, the next file you drop sets the tempo again, unless the current tempo came from a file with nothing else in it. To adopt another file's map, right-click the ruler, the tempo row or the marker row and choose Tempo Map (also in Timing ▸ Tempo Map; the current file is ticked, and the bar a file was dropped at is shown if it isn't bar 1), or click the colour box of one of that file's tracks (or right-click its header) and choose Use This Track's Tempo Map (shown only for a track whose file has a tempo map). Undo reverses it.

#### Open DAW projects directly

Drop a saved **Cubase** or **Reason** project (or open it) and MIDI Interchange reads the arrangement straight out of the project file: each track with its clips at their real positions, the tempo map, mutes, and the controller data. It's the song as the DAW plays it, ready to range and hand on, without exporting anything from the DAW first. The project file is only ever read, so it's safe to do with a project that's open in the DAW.

| Format | What comes across |
|---|---|
| **Cubase 15 and 16** (`.cpr`) | MIDI parts with their trims and names, part and track mute and solo, shared copies, notes, controllers, pitch bend and program changes, tempo and time signatures, markers, the chord track with its scales, and Cubase 16 lyrics with their pronunciation. Notes muted in Cubase's editors are left out and the track transpose (MIDI Modifiers) is applied, as Cubase's own MIDI export does. |
| **Reason 13 and 14** (`.reason`) | Each track's note lanes as one track, each clip holding exactly what Reason plays there: loops written out, overlapped parts left out, **Blocks** written out at each placement. Notes, mod wheel, pitch bend (curves too), sustain, expression and aftertouch, tempo and time signatures. Muted clips, lanes and Block placements arrive as muted clips. |
| **DAWproject 1.0** (`.dawproject`) | Arrangement MIDI, clip positions and mute states, loops, stepped tempo changes, time signatures and markers, from Bitwig, Studio One, Cubase and others that export it. Only files from Cubase have been tested. |

The Cubase and Reason readers are checked against each DAW's own MIDI export of the same projects. On the real projects checked, they reproduce that export note for note, tempo map included; the few known differences are listed in the notes below.

**Muted clips** from a project stay on the timeline, drawn with thin crosses, and are left out of exports. Right-click a clip ▸ **Mute Clip** / **Unmute Clip**, or press **M** with the pointer over it, to change that. This works on any clip, not just imported ones.

**Source Info** (in a track's menu: click its colour box, or right-click its header) shows the format and version, and lists anything the import left out. The **(i)** beside the track count, top left, opens a list of every source in the session with the same details, and the tracks each one feeds; **Solo all source tracks** there solos exactly those tracks.

**Experimental: what to expect.** The project formats aren't published, so these readers were built by studying projects saved for the purpose:

- **Versions:** Cubase 15 and 16, and Reason 13 and 14. Other Cubase versions are refused with a clear message. Songs saved by Reason 12 and earlier are encrypted: open them in Reason 13 or later and save them again first. A future DAW update could change the format; if a project won't open, or something looks wrong, a copy of the project helps a lot in a bug report.
- **MIDI only:** audio, instruments, plug-ins and device automation aren't imported, nor is anything a DAW generates at playback: Cubase Pattern Editor parts and MIDI inserts, and Reason pattern devices and Player devices. They're listed in Source Info.
- **Chords and markers:** Cubase's chord track comes in as a [chord track](#chord-tracks) of short names (`Cm7b5`, `C/E`, and `X` for no chord), which you can hand on as markers, as notes or as both. It arrives unmuted, even if it's muted in Cubase. Its scales are on a text track of their own. A chord muted in Cubase comes in as `X`, and Source Info says how many. Each marker track stays separate, under its own name.
- **Lyrics:** those in a Cubase 16 project come in with the notes, placed as Cubase's own MIDI export places them. Each word's pronunciation comes too, shown under the word in lanes of the normal height or taller. A word sung over several notes shows on the first, with a hyphen on each later one, left out where there's no room for it. See **Omnivocal lyrics** in [Step 5](#step-5-hand-it-on) for exporting the pronunciation. Lyrics made with the Cubase 15 Omnivocal beta aren't read, and Source Info says so. Lyrics in a MIDI file are kept as they are, including one exported from Cubase.
- **Disabled tracks:** a Cubase track switched off with Disable Track isn't imported, as Cubase plays nothing from it and leaves it out of its own MIDI export; a note in Source Info says which. Muted and hidden tracks still come in (hidden ones are noted).
- **Linear time base:** a Cubase track set to the linear (seconds) time base comes in as an ordinary track, its positions converted to ticks at the project's tempo as saved, as Cubase's own MIDI export does; a note in Source Info says which tracks. It is not rescaled if you change the project's tempo later, but mirror mode converts again on each save.
- **Approximations:** Cubase tempo ramps become a tempo step every beat, as Cubase's own MIDI export does. Folders are flattened, Reason's mixer mute and solo aren't read, and a Reason clip's hidden notes and loop structure can't be brought back once written out.

![A Cubase project and a Reason song opened directly, and the Reason song's own MIDI export for comparison](docs/images/10-open-projects.png)

The pictures show real projects opened straight from their files. A direct import brings in the song as the DAW plays it: every clip in place and named, muted clips marked as muted, and the project's tempo. The bottom strip is the same Reason song as Reason's own MIDI export, which is why opening the project is better: the export is one long clip per track, with the names and mutes gone and extra tracks for Reason's devices.

Details and evidence: the [Cubase](docs/investigation/formats/CUBASE_FILE_FORMAT.md) and [Reason](docs/investigation/formats/REASON_FILE_FORMAT.md) format notes, and the [DAWproject comparison](docs/investigation/DAWPROJECT_OTHER_PAIRS_FINDINGS.md).

#### See controller data

Pick a controller from the toolbar's **Controller** list (also View ▸ Controller) to draw its curve on every track that has it. The list holds every controller found in the session, starting with Pitch Bend and Aftertouch, then CCs by number (1 Mod Wheel, 7 Volume, 11 Expression, 64 Sustain…). Bank select, RPN/NRPN and the channel mode messages aren't listed. **Off** is the default.

- The first icon button draws the curve in a **lane** under the notes, or **over** the notes. A lane makes only the tracks that have the controller taller, by a strip under their notes; overlay leaves every track at the normal height. The second draws it as **steps** (how Reason and Cubase first import it) or with **joined lines**. Both apply to every track.
- Click the box under a track's ✕ to give that track its own controller, or none, or **Follow view** again. Overriding tracks show a red box, and the change is one undo step.
- A clip with none of the chosen controller shows nothing. Trimmed clips start from the value export carries into the cut.
- This only changes what you see. Your MIDI, and everything you export or drag out, is the same whatever is shown. The choice is remembered with your workspace.

### Step 2: Tidy what you hold

Once things are on the timeline you can shuffle them. None of this changes your source files.

Click a track's colour box to open its menu: choose a palette colour or **More colours…**, or set its **Export MIDI channel** (the track actions below them are described further down). **Original channels** (the default for every track) keeps each clip's own MIDI channels. Choosing **1–16** sends every clip on that track to that channel: all channel messages (notes, controllers, program changes, pitch bend, pressure) in every export, whether you save or drag out. The number appears in the colour box. Choosing Original channels again restores the originals, and each change is one undo step. Moving a clip to another track uses that destination's setting; your source MIDI is never changed.

![Moved, trimmed, duplicated and overlapping clips](docs/images/05-clips.png)

1. **Trim** a clip: ⌥-drag its left or right edge (the cursor turns to ↔). Here the Bass verse has lost its last bar. Notes outside a trim are left out of exports, and right-click ▸ **Restore Full Clip** puts both edges back.
2. **Duplicate** a clip: right-click ▸ Duplicate Clip, or ⌥⌘-drag it. The copy goes straight after the original; here the Keys verse was copied into bars 5 to 8.
3. **Move** a clip: ⌥-drag it in time and onto another track. Here the Lead chorus slid back over the end of its verse. **Overlaps** are allowed and tinted red, except on [chord tracks](#chord-tracks); both clips' notes are exported, merged.

4. **Split** a clip: hold **⌘ on Mac or Ctrl on Windows** over it. The cursor becomes scissors, and a vertical line previews the snapped cut position. **Click** to split into two adjacent pieces on the same track. Hold **Shift** as well to cut off-grid. One Undo rejoins the pieces.

The rest of the rules, in one place:

- **Moving:** drag below the last track to make a new track. With Shift held, moving or copying on the source track bypasses snap; targeting another track (or a new one below the lanes) keeps the clip's original time. Returning to the source track resumes unsnapped movement. A track left empty is removed (Undo restores it). A plain move snaps the clip's visible start to the grid.
- **Trimming:** the edge snaps like a move (Shift bypasses it) and can't go past where the clip's MIDI originally started or ended. An edge placed off the grid with Shift stays there until the clip is moved. A clip too narrow to hold both edges can only be moved: zoom in to trim it. A plain drag on a clip edge still makes or resizes a range.
- **Splitting:** each half must retain at least one snap step (one source tick with snap off or bypassed); a cut at an edge or too close to it does nothing. Already trimmed clips can be split too. Both halves keep their name and can be moved, copied or trimmed independently. Either half can be extended back into the original MIDI; right-click ▸ **Restore Full Clip** restores its full original extent, which may overlap the other half. Notes crossing the split are released and restarted there on export.
- **Cursors:** ⌥/Alt shows a move arrow (resize at a trimmable edge); ⌥⌘/Alt+Ctrl shows a move arrow with a plus and copies, including at edges.
- **Butt Against Previous Clip** (right-click) closes the gap before a clip, using its trimmed start.
- **Muting a clip:** right-click ▸ **Mute Clip**, or press **M** with the pointer over it (again to unmute). A muted clip stays visible, crossed through, and can still be moved, trimmed, split and copied, but isn't exported, whatever the track mute, solo or range settings say, and doesn't make an export any longer.

![The clip menu and the track menu](docs/images/07-menus.png)

The **clip menu** (left, right-click a clip) has Duplicate, Mute/Unmute Clip, Butt Against Previous Clip, Restore Full Clip (on a trimmed clip), Move Clip to Track (or New Track) and Delete Clip. The **track menu** (right) opens from a track's **colour box**, marked with three dots; right-clicking the track's header or name opens it too (while you're editing a name, right-click gives cut, copy and paste). It has the colours and **Export MIDI channel**, then **Rename**, **Merge Into** another track, **Chord Track** (see [Chord tracks](#chord-tracks)), **Use This Track's Tempo Map**, **Save This Track…** and **Save Track Ranges…** (that track alone, even if it's muted: see [Step 5](#step-5-hand-it-on)), **Source Info…** and **Remove Track**. When a clip or track can't be moved, merged or saved the way an item says, the item is greyed, and its tooltip says why. An empty part of a lane has no menu.

Tracks: click a name to rename it, drag ⋮⋮ to reorder, ✕ to remove. File ▸ New (⌘N, also on the toolbar) clears the workspace, and Undo brings it back (see [Returning to your workspace](#returning-to-your-workspace) for what happens if you then quit). **Undo / redo** (⌘Z / ⇧⌘Z) cover everything.

#### Chord tracks

Most DAWs keep chords apart from their MIDI parts, in a chord track or as markers, so they get left behind when MIDI moves between apps. A **chord track** brings them along: it holds chord names, and hands them on as markers, as **block chords** any app can play, or as both.

![A Cubase project's chord track, shown as names and as block chords](docs/images/11-chord-tracks.png)

- **Get one** by opening a Cubase project that has a chord track, or make one: click the colour box of a track of chord names (markers or text, such as `Am7`, `F/A` or `Bbmaj9`) and choose **Chord Track**. At least three quarters of its names must be chords, and it can't hold notes or controllers. If the item is greyed, its tooltip says why.
- **It goes to the top** in violet, with a **CHORDS** tag. Choose **Chord Track** again to turn it back into an ordinary track, in its old place. You can reorder chord tracks among themselves.
- **Choose how it goes out** with **Export Chords As** in the same menu. **Marker events** (the default) writes the names. **Block chords** writes notes: each chord close together around C3, with a bass note below. **Both** writes the two as separate tracks. The lane shows the notes when they will be exported.
- **Edit its clips** like any others: move, copy, trim, split, mute. They can touch but not overlap, and they can only go on another chord track. A clip that starts partway through a chord starts with that chord.
- **A chord lasts** until the next name, and `X` means no chord. The last one lasts to the end of its clip.

You can't edit the chords themselves, or choose how they are voiced.

### Step 3: Mark ranges

A **range** is a stretch of the timeline you want to hand on. Ranges are the heart of the app.

**No ranges? You get everything.** Until you mark a range, an export is the whole timeline, with each track's mute and solo settings deciding which tracks are included. Ranges only come into play once you've made at least one.

![Two ranges, the second selected](docs/images/03-ranges.png)

- **Make one** by dragging across empty timeline space, in the ruler or in the lanes. It snaps to the grid (Shift bypasses). Here "Verse" runs from 1.1.000 to 5.1.000 (bars 1 to 4) and "Chorus" from 9.1.000 to 13.1.000 (bars 9 to 12). The end position is where the range stops, so nothing at it is included.
- **Resize or move** a range (1): drag an edge (in any row), or drag its body in the range strip.
- **Select** a range (2) by clicking it. It turns brighter and its details appear in the bottom panel (3).
- **Name it and set exact positions** in the panel: type a name, and `bar.beat.tick` (480 ticks per quarter) into Start and End. You can also pick it in the Range list, double-click it, or right-click ▸ Edit Range…. Unnamed ranges are called "Range 1", "Range 2" and so on, in order.
- **Drag one range out** with the arrow at the right-hand end of its header (see [Step 5](#step-5-hand-it-on)).
- **Delete** with Backspace or Delete, the panel's Delete button, or Edit ▸ Delete Range. **Tab** cycles through the ranges, **Escape** deselects, and **Clear All Ranges** (toolbar and Edit menu) removes them all.

Notes that straddle a range's edge are cut cleanly, with nothing left hanging, and the instrument and controller settings in force are carried into the start of each range.

### Step 4: Say who plays in each range

**For the whole song: Mute and Solo.** Each track has **M** (mute) and **S** (solo). Several tracks can be soloed at once; ⌥-click **S** for an exclusive solo, and ⌥-click **M** to set every mute at once. The boxed **M** and **S** buttons above the track headers clear all mutes or all solos.

![Bass muted, Drums and Lead soloed](docs/images/06-mute-solo.png)

Here Bass is muted (1), Lead and Drums are soloed (2), so only those two play: the others are dimmed. The boxed buttons (3) light up while any mute or solo is active, and click to clear them.

**For one range: include and exclude.** A new range simply follows the global mute and solo, shown by greyed checkboxes. To make a range different, **lock** it:

![The Chorus range locked, with Drums and Keys left out](docs/images/04-range-tracks.png)

- Click the **padlock** in the range's header (1) to lock its track selection. Its checkboxes (2) become live: untick one to leave that track out of this range only. The left-out section is hatched (3, 4): the range still takes its time there, but that track is silent.
- A locked range **ignores later global mute/solo changes**. Unlock it and it immediately follows the global result again.
- Right-click a range for **Include All Tracks**, **Exclude All Tracks** (both lock the range first) and **Unlock**.
- Colours inside a range show what it will export, so you can read the result straight off the timeline. The panel's length line says how many tracks it sends ("2 of 4 tracks"), counting only those with something in the range.

A track that no exported range includes is left out of the file altogether. So is a track with nothing of its own in the ranges that include it. Notes, chords, lyrics, markers, controllers and other events there all count, and so does a note or chord held from before. Settings carried in from before the range don't, nor do the same kinds of setting exactly at its start. An instrument name or MIDI port never counts, wherever it is: MIDI files exported from Reason have both on every track. A track that's written for something else still keeps them.

### Step 5: Hand it on

Pick a mode in the **Export** list at the bottom. With **no ranges defined, the whole timeline is exported**, with the tracks' mute and solo settings deciding which tracks go. Once you have ranges, you choose how to combine them:

![One workspace, three ways to export it](docs/images/08-export-modes.png)

- **Whole workspace:** the whole timeline, as it sits. The tracks' mutes and solos decide which tracks are included. Muted clips are ignored, and a track with nothing else on it is left out, as is one with only an instrument name or MIDI port.
- **Ranges · keep positions:** one file; the ranges keep their places on the timeline, and any gaps stay empty. Overlapping or touching ranges merge.
- **Ranges · rebase & concatenate** (the default once you have ranges): one file, with the ranges **joined back to back** from bar 1, in the order they're listed. Verse, then Chorus, with no gap.
- **Ranges · separate files:** **one file per range**, each starting at bar 1. A range with nothing in it writes no file.

If there's nothing to write at all, no file is made, and the status bar says so.

Each track's **Export MIDI channel** (Step 2) is applied to the output in every mode.

Tick **Trim leading/trailing silence** to cut the output down to its first and last note (or lyric); every track moves by the same amount, so they stay aligned. A range that holds only other data, such as controllers or markers, is kept whole; one with nothing in it is removed.

Tick **Simplify CC data** to thin dense controller streams (mod wheel, expression, pitch bend, aftertouch and other continuous controllers) to the fewest points that stay within one step of the original. DAW exports write curves as a value every 1/32 beat, which importing back into a DAW turns into a staircase of points; thinned, the same curve comes back as a few clean points. It's off by default because it changes the data. Notes, program changes, bank select and RPN/NRPN controllers are never touched, and large jumps are kept. It applies to dragging out as well as saving. Both Cubase and Reason import controller data as steps. Cubase can switch the lane to ramp mode, where the thinned curve matches the original very well; Reason has no way to turn the steps into curves, so there the thinned data simply gives far fewer, cleaner points.

**Markers, chords and scales** go out as standard MIDI data, each on its own named track: markers as MIDI markers, scale names as MIDI text, and a [chord track](#chord-tracks) as markers, notes or both, as you chose for it. The app that receives markers and text decides what to do with them. Cubase puts markers on a marker track, joining the project's active one if it has one, and Reason ignores them, so send it block chords. To leave a track out, mute it before you export or drag.

A range that starts partway through a chord starts with that chord, and where the chords stop the names say `X`, so names and notes always agree. Names that aren't chords, such as `Verse`, are left out of block chords, and the status bar says how many.

Tick **Omnivocal lyrics** to export lyrics read from a Cubase project in a form that preserves as much information as possible for Omnivocal in Cubase 16. Each word has its sounds in brackets after it: `star[s t aa r]`. On an Omnivocal track, Cubase sings those sounds, and shows the brackets in the lyric too.

- **A word held over several notes** has its sounds shared between them, a syllable to each: `Living[l ih]`, then `[v ih ng]`. A MIDI file can't say that a word is held, and without this Cubase starts the next one early. It comes out close to the original, not identical: the end of a word such as "down" can differ slightly.
- **If a range or a trim cuts a held word,** its sounds are shared between the notes that are left. Later notes without the word itself get no lyric.
- **A held word with no pronunciation** has a hyphen on each later note instead.

Other apps would show the brackets as part of the words, so it's off by default, and off again each time you start the app. It applies to dragging out as well as saving. Lyrics from a MIDI file always go out as they came in. The box is greyed when nothing in the workspace has a pronunciation or a held word.

Then either:

- **Save MIDI…** (⌘S) to write files. For separate files, the name you choose gets each range's name added, and the app asks before replacing any that are already there.
- Drag the **Drag MIDI out** tile straight into another app or a folder. The tile and the line beside the tick boxes say how many tracks and files will go. When there's no room for the whole line it ends in “…”; hover over it to read the rest.

**Just one range.** Each range has an **arrow** at the right-hand end of its header: drag it to hand on that range alone, as one MIDI file, without deleting or changing the others.

- The range starts at bar 1 of the file, whatever the **Export** list says.
- It sends the tracks that range includes and that have something in it, and the file is named after it (`Chorus.mid`, or `Range 3.mid` for an unnamed third range). The Trim, Simplify and Omnivocal lyrics boxes apply.
- On a long range that runs off screen, the arrow stays at the right of the part you can see. A range too narrow for both the padlock and the arrow shows only the padlock: zoom in.
- The arrow is greyed when the range includes no tracks, or when they have nothing in it; its tooltip says which. Clicking it without dragging just selects the range.
- It is for dragging only: **Save MIDI…** and the **Drag MIDI out** tile work from the Export list as before.

**Just one track.** Each track header has the same **arrow**, beside the controller box (beside the ✕ in short lanes): drag it to hand on that whole track as one MIDI file, named after it (`Bass.mid`).

- It's always the whole track, whatever the **Export** list says and whether or not you have ranges. The file starts at bar 1, so drop it at bar 1 in the DAW and every part lands at its own bar.
- A muted track, or one silenced by another track's solo, still goes out. Muted clips don't.
- The Trim, Simplify and Omnivocal lyrics boxes apply. With Trim on, the file starts at the first note or lyric, so the track's position is lost.
- The arrow is greyed when every clip on the track is muted or empty. A clip with only an instrument name or MIDI port counts as empty. Clicking it without dragging changes nothing.

To save a track as a file, open its menu (click its colour box):

- **Save This Track…** writes the same file as the arrow: always the whole track. Before 0.6 it followed the **Export** list and saved only the ranges.
- **Save Track Ranges…** writes that track's part of your ranges, and follows the **Export** list: **(concatenated)**, **(positional)** or **(separate files)**. Mute and solo don't matter; a locked range counts only if the track is ticked in it. It's greyed when the list says **Whole workspace**, or when the track has nothing in the ranges.
- Concatenated, a range where the track has nothing stays as silence, so tracks saved one by one line up when you import them. **Leave Trim off for that:** it cuts each track to its own notes. With separate files, those ranges are left out.

**File names:** a named range uses its name and an unnamed one uses "Range 1", "Range 2"… A one-range export is named after it (`Verse.mid`); a combined export joins the labels (`Verse + Chorus.mid`), leaving out a range that Trim removed; and separate files dragged out are named by their range alone (`Verse.mid`; a repeat gets " (2)"). Separate files from **Save MIDI…** suggest `Export.mid`, giving `Export - Verse.mid` and `Export - Chorus.mid`; if only one range has anything in it, the one file is named after that range. A track's ranges put the track first (`Bass - Verse + Chorus.mid`) and name only the ranges it has something in. Names that differ only in capitals count as a repeat, and characters a file name can't have, such as `/`, become `_`. Whole exports are named after the track when only one is written, otherwise "MIDI Interchange Export".

An export whose clips all come from one song keeps the song's title in its tempo track, so it can be matched again when it comes back.

### Mirror a project while you work

Normally, moving the latest version of a song means dropping the project in again after every save and setting your ranges up again. **Mirror mode** removes that. You point the app at one file, keep working in your DAW, and the app keeps itself in step: each time you save, the new state is on the timeline within a second or two, with your ranges still in place, ready to drag out.

![A Cubase, Reason or DAWproject project, mirrored](docs/images/09-mirror.png)

1. **The banner.** Cyan, so you can't mistake the mode: it names the file, says the workspace is read-only, shows when the last save was picked up, and has the **Unmirror** button. The whole window also gets a cyan frame, the title bar says "Mirroring", and the track panel and ruler take a cool tint. The project's own clips, with their names and mutes, are left as they are so the MIDI stays easy to read. (The picture is a real Reason song.)
2. **Your ranges,** which stay where you put them from one save to the next.
3. **A track you've muted or soloed here.** Its **M** and **S** get a cyan outline to show it differs from what the file last saved (hover for the details).

#### A session, start to finish

1. In the palette choose **File ▸ Open & Mirror MIDI/Project File…** (or **Mirror…** on the toolbar) and pick one file: a Cubase (`.cpr`), Reason (`.reason`) or DAWproject project, or a MIDI file. If you already hold something, the app asks first, because mirroring replaces it. The project arrives at bar 1, with its tracks, tempo, mutes and controllers, as for any direct import.
2. Mark the ranges you want (a verse, a chorus, the bars you're about to take to another app), choose which tracks each includes, and set the export mode as usual.
3. Go back to your DAW and carry on. **Save the project.** The banner's *Last updated* time changes and the timeline shows the new notes, clips and tempo. Your ranges, range locks, track colours, export channels, controller choices and [chord tracks](#chord-tracks) are still there.
4. When you want the current state in another app, **drag it out** or **Save MIDI…**, exactly as in Step 5. There's nothing to re-import first.
5. Repeat from step 3 as often as you like. **Unmirror** when you've finished.

#### What it does for you

- **It sees what the DAW has saved.** A project only changes on disk when you save it, so anything you haven't saved isn't here yet. Cubase and Reason save in different ways (Cubase writes a new file and swaps it in, Reason writes into the existing one). The app handles both, waits until the file has been still for half a second, and skips a save that changed nothing.
- **Your ranges survive each save.** They're kept by time, along with their names, colours, locks and selection. Tracks are matched by name, as when you drop a file onto a track, so a range's track choices carry on too. A track that's new in the project joins the ranges like any new track; a track that's gone from it drops out. A track you **rename** in the DAW arrives as a new track.
- **Mute and solo.** A track you haven't touched follows the project at each save. A track you mute or solo here keeps your setting (marked in cyan, see 3 above). **File ▸ Sync Mutes to File** puts every track back to the project's, and **Follow File's Mute/Solo** in a track's menu (its colour box) does one.
- **Chords.** A Cubase project's chord track arrives as a [chord track](#chord-tracks), and you can make one of any track of chord names. Both that and **Export Chords As** last from one save to the next. Turn a chord track off and it stays off until you turn it on again or unmirror.
- **A half-written or unreadable save** keeps the last good version, says so in the status bar and banner, and tries again. If the file goes missing (moved or deleted), the app keeps what it has and waits for it at the same path.
- **A long gesture isn't interrupted.** If a save arrives while you're dragging a range or dragging MIDI out, it's applied when you let go.

#### What you can't do while mirroring

The workspace belongs to the file, so it's read-only. Drops, **New**, **Open**, **Undo**, **Redo**, track edits (rename, reorder, remove, colour, export channel), clip edits (move, copy, trim, split, mute, delete) and tempo changes are all switched off, and a drop says "Mirroring: unmirror to import". Those edits would be overwritten at the next save anyway. A track's menu holds only **Follow File's Mute/Solo**, **Chord Track** (with **Export Chords As**), **Save This Track…**, **Save Track Ranges…** and **Source Info…**, and clips have no menu.

You can still make, move, rename, lock and delete ranges, choose which tracks a range includes, mute and solo, make chord tracks, change the export settings and the controller display, zoom, look at Source Info, and **drag out** or **Save MIDI…**. Range, mute and chord track changes make no undo steps while mirroring.

**Unmirror** (the banner button or **File ▸ Unmirror**) stops the watch with no confirmation. The workspace stays as the last import, editing comes back, and the undo history starts empty. A watch is never resumed: after quitting, the app reopens with an ordinary workspace.

### Everything you can do (quick reference)

| To… | Do this |
|---|---|
| Bring MIDI in | Drag MIDI or `.mid` files/folders onto the window; File ▸ Open (⌘O); Open with… from the Finder/Explorer; command-line paths |
| Open a DAW project | Drop or open a Cubase `.cpr`, Reason `.reason` or `.dawproject` file: the whole arrangement comes in |
| Mirror a project while you work | File ▸ Open & Mirror MIDI/Project File… (or **Mirror…** on the toolbar); re-imports on every save, read-only until **Unmirror** |
| Sync mutes with the file (mirroring) | File ▸ Sync Mutes to File, or a track's colour box ▸ Follow File's Mute/Solo |
| Place a drop | Drop over a lane (joins a same-named track at that time), a header (bar 1), or empty space (new tracks) |
| Place several files | Choose End to End or All at Cursor when asked |
| Move a clip | ⌥-drag it. Shift bypasses snap on the source track and keeps its original time on another track; drag below the last track for a new track |
| Trim a clip | ⌥-drag its left or right edge. Right-click ▸ Restore Full Clip to undo the trim |
| Copy a clip | ⌥⌘-drag it, or right-click ▸ Duplicate Clip (placed straight after it) |
| Butt a clip against the previous one | Right-click ▸ Butt Against Previous Clip |
| Move a clip to another track | Right-click ▸ Move Clip to Track (or New Track, if it isn't the only clip on its track) |
| Delete a clip | Right-click ▸ Delete Clip |
| Mute a clip | **M** with the pointer over it, or right-click ▸ Mute / Unmute Clip. Muted clips are crossed through and never exported |
| Set a track's colour or export channel | Click its colour box ▸ a colour, **More colours…**, or **Export MIDI channel** ▸ Original channels or 1–16 |
| Rename a track | Click its name |
| Open a track's menu | Click its colour box, or right-click its header or name |
| Reorder tracks | Drag ⋮⋮ |
| Combine tracks | Colour box ▸ Merge Into (another track) |
| Make a chord track | Colour box ▸ Chord Track, on a track of chord names. Choose it again to turn it off |
| Hand chords on as names, notes or both | A chord track's colour box ▸ Export Chords As ▸ Marker events, Block chords or Both |
| Remove a track | ✕, or colour box ▸ Remove Track |
| Save just one track | Colour box ▸ Save This Track… (always the whole track) |
| Save one track's part of the ranges | Colour box ▸ Save Track Ranges…, as the Export list says |
| See where a track came from | Colour box ▸ Source Info… |
| See every source in the session | The **(i)** beside the track count, top left |
| Solo the tracks one source feeds | (i) ▸ select the source ▸ Solo all source tracks |
| Mute / solo | **M** / **S** on a track. ⌥-click S for exclusive solo, ⌥-click M for all mutes. Boxed M / S above the tracks clear them |
| Make a range | Drag across empty timeline space (ruler or lanes) |
| Resize / move a range | Drag an edge (in any row) / drag the body in the range strip |
| Name a range, exact positions | Range list or double-click ▸ type a name and `bar.beat.tick` Start/End in the bottom panel; or right-click ▸ Edit Range… |
| Delete / cycle / deselect ranges | Backspace or Delete (or the panel's Delete, Edit ▸ Delete Range) / Tab / Escape. Clear All Ranges is on the toolbar and the Edit menu |
| Choose tracks per range | Padlock in the range header, then tick or untick its checkboxes; right-click ▸ Include All / Exclude All / Unlock |
| Drag out one range | Drag the arrow at the right-hand end of its header: that range only, from bar 1, as one file |
| Drag out one track | Drag the arrow on its header, beside the controller box or the ✕: the whole track, from bar 1, as one file |
| Snap | Snap list on the toolbar, or Timing ▸ Snap. Hold Shift while dragging to bypass it |
| Zoom | ⌘ + wheel, trackpad pinch, ⌘= / ⌘- / ⌘0 or **Z** (fit everything, however long), or the toolbar |
| Lane height | ⌥ + wheel, or ⌘⇧= / ⌘⇧- (View ▸ Taller / Shorter Lanes) |
| Choose an export mode | The Export list: whole workspace, keep positions, rebase & concatenate, separate files |
| Trim silence | Tick Trim leading/trailing silence |
| Thin controller curves | Tick Simplify CC data |
| Keep a vocal's pronunciation and held words for Omnivocal | Tick Omnivocal lyrics |
| See a controller's curve | **Controller** list on the toolbar (or View ▸ Controller); the icon buttons beside it switch lane / overlay and steps / joined lines |
| Give one track its own controller | Click the box under its ✕ ▸ Follow view, None, or a controller. Red when it overrides |
| Export | **Save MIDI…** (⌘S), or drag the **Drag MIDI out** tile into another app or a folder |
| Start again | File ▸ New (⌘N, also on the toolbar). Export settings are kept; Undo brings your work back until you quit |
| Return to your work | Just reopen the app: the workspace is restored. Opening files while it runs adds them to the open window. See [Returning to your workspace](#returning-to-your-workspace) |
| Undo / redo | ⌘Z / ⇧⌘Z cover everything |
| Tempo | The first file with a tempo map sets it, from the bar where it was dropped. Right-click the ruler, tempo row or marker row ▸ Tempo Map (or Timing ▸ Tempo Map) adopts another file's; so does a track's colour box ▸ Use This Track's Tempo Map |
| Show / hide the marker row | **Markers** on the toolbar, or Timing ▸ Show Markers. Remembered between runs; markers still export |
| About | The About button at the right end of the toolbar shows the version and the project link |

Each lane shows its clips' notes, lyrics and text; the rows above show tempo, time signature, markers (see the window list above) and the ranges. The status bar shows the position under the pointer.

### Returning to your workspace

The current workspace is restored when you reopen the app, including its MIDI data, trims, ranges, mute/solo settings, channel overrides, export settings and timeline view. Undo history starts fresh. Original files and DAW drag temp files are not needed for restoration.

The app saves on exit and checkpoints pending changes every two minutes once you have been inactive for at least 15 seconds. Active work can delay a checkpoint. After a crash, changes since the last checkpoint may be lost. If the saved session is incompatible or damaged, the app warns you and starts empty; the rejected file is kept only until you quit. After an unclean exit the app says so when it restores the last checkpoint.

Only one instance runs at a time. Opening MIDI files from Finder/Explorer or another launch adds them to the existing window (they import as in Step 1); launching again with no files just brings that window forward. **New** clears the workspace and Undo can bring it back, but undo history isn't kept: a normal quit saves the empty state, so quitting after New starts empty next time. The Markers button is remembered separately from the session. Mirror mode isn't restored: if you quit while mirroring, the workspace comes back as an ordinary one, with the last import and your ranges, and the watch has to be started again.

## Works with

Tested by hand on macOS (2026-11-09 and 2026-11-10). Drag and drop works as far as each app allows. Opening Cubase 15/16 and Reason 13/14 projects directly was checked by hand on macOS on 2026-11-16 (see [Open DAW projects directly](#open-daw-projects-directly)). On Windows the app builds and its tests pass, but drag and drop with DAWs hasn't been tried yet. Details, the clipboard investigation and open issues are in [docs/investigation/INTEROP_FINDINGS.md](docs/investigation/INTEROP_FINDINGS.md).

Key: ✓ works · ◐ works within limits (see notes) · — the app doesn't support it · ☐ not tested or not yet confirmed

"Into" means dragging from that app into MIDI Interchange. "From" means dragging from MIDI Interchange into that app.

| App | Into MIDI Interchange (macOS) | From MIDI Interchange (macOS) | Into (Windows) | From (Windows) | Notes |
|---|---|---|---|---|---|
| Cubase 16 | ◐ | ✓ | ☐ | ☐ | Cubase drags out one clip at a time (a Cubase limitation; also true when dragging to the Finder). A drag into Cubase doesn't set its tempo (possibly normal for a drag into an open project); opening the saved file does |
| Reason 14 | — | ◐ | ☐ | ☐ | Reason doesn't drag MIDI out; open the song directly, or export it as MIDI. Dragging into Reason works, whole, by range and by single track, but it splits a track that mixes MIDI channels into one track per channel, and a drag doesn't set its tempo |
| RapidComposer 6 | — | ☐ | ☐ | ☐ | RapidComposer doesn't drag MIDI out; export a MIDI file instead |
| Scaler 3 | ◐ | ◐ | ☐ | ☐ | Where it applies, e.g. the main page |
| Staccato.ai | ✓ | ✓ | ☐ | ☐ | Round trips match tracks even when Staccato renames the song |
| Logic Pro | — | ✓ | ☐ | ☐ | Logic doesn't drag MIDI out. A dragged file imports cleanly, but Logic doesn't take its tempo; a new project made from the file does |
| Synthesizer V Studio 2 | ☐ | ☐ | ☐ | ☐ | |
| Finder / Explorer | ✓ | ✓ | ☐ | ☐ | Files and folders in; files out (used throughout testing) |

**Clipboard:** Cubase, Reason and Logic Pro don't put usable MIDI on the system clipboard, so copy and paste between them and MIDI Interchange isn't possible. Pro Tools and Sibelius use `public.midi-audio`, a possible future route; see the findings page.

For each app check: does the drop import at all (if not, note the formats listed in the error); are track names, channels, lyrics and tempo intact; does a rebased range land at the drop position with the correct length; and are there no stuck notes at range edges.

## Known limitations

- **Reason automation lane:** importing a channel-overridden range can create an unwanted **Controller #254** automation lane, although the channel override works. Delete the unwanted lane in Reason. Its cause is unresolved; see [the findings](docs/investigation/INTEROP_FINDINGS.md#reason-unexpected-automation-lane-after-channel-override-2026-11-13).

- **Drag and drop depends on the other app.** File URLs and any data starting with `MThd` are handled. Qt can't receive **macOS file promises** or **Windows virtual files**; no app tested so far needed them. If a drop carries no usable MIDI, the app lists the formats it was offered, which helps a lot in a bug report. Drag-out offers temp files (in `$TMPDIR/MIDI Interchange Drag`, pruned after 24 h).
- **Mixed channels:** a clip moved onto another track keeps its own MIDI channel(s), so a track can end up mixing channels (its header lists them all). MIDI Interchange exports it as one track, but some importers split it: **Reason 14** turns it into one track per channel. To get one track there, use the track colour box’s export-channel override, or assemble clips that share a channel.
- **Marker row and locked ranges:** the marker row follows the global mute and solo, not a locked range's own track choices. A locked range's export can include markers of a globally muted track that the row doesn't show.
- **Mirror mode** sees only what the DAW has saved, and a track renamed in the DAW arrives as a new track. Mute and solo are carried from project files; a MIDI file holds none.
- SMPTE-division files are rejected with a clear message.

Everything still to do, agreed or not, is listed in [docs/ROADMAP.md](docs/ROADMAP.md).

## Run from source (macOS / Windows)

Source: https://github.com/AndyJBuchanan/MIDI-Interchange

```bash
git clone https://github.com/AndyJBuchanan/MIDI-Interchange.git && cd MIDI-Interchange
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt -r requirements-dev.txt   # Windows: .venv\Scripts\pip
.venv/bin/python tools/make_demo_midi.py          # optional: writes demo files to samples/
.venv/bin/python main.py                          # or: main.py samples/*.mid
```

Run the tests with `.venv/bin/python -m pytest -q`. The GUI tests use Qt's offscreen platform.
For Windows commands, a new machine, VS Code setup or troubleshooting, see [docs/development/DEVELOPMENT.md](docs/development/DEVELOPMENT.md).

## Documentation

- [docs/APP.md](docs/APP.md) describes how the app behaves and how the code fits together: what each operation does, what isn't in the app, the data model, the terms, and the reasons worth keeping.
- [docs/development/DEVELOPMENT.md](docs/development/DEVELOPMENT.md) explains how to set up on a new machine (macOS or Windows), run, test, debug and build, including in VS Code. **Before committing from a new clone**, read its section on setting each clone's commit identity and GitHub login.
- [docs/investigation/INTEROP_FINDINGS.md](docs/investigation/INTEROP_FINDINGS.md) has the app-by-app drag test results, the clipboard investigation and open interop issues.
- [docs/development/TEST_CHECKLIST.md](docs/development/TEST_CHECKLIST.md) is the manual test checklist: the feature being tested now, and the checks to run before each release.
- [.claude/skills/release/SKILL.md](.claude/skills/release/SKILL.md) explains the version number, tag naming, and building and publishing a release. [docs/development/RELEASE_HISTORY.md](docs/development/RELEASE_HISTORY.md) lists past releases, and release notes are in [docs/releases/](docs/releases).

## Packaging

```bash
scripts/build_macos.sh            # → dist/MIDI Interchange.app + dist/MIDI-Interchange-<ver>-macOS-<arch>.dmg
```
```bash
powershell -ExecutionPolicy Bypass -File scripts\build_windows.ps1   # → dist\MIDI-Interchange-<ver>-Windows-x64-Setup.exe (installer) + portable .zip
```

Both scripts use PyInstaller with `midi_interchange.spec`. The app icon files in `assets/icon/` are made from the master artwork `assets/icon/icon.png` (1024 px, transparent corners) by `tools/make_icons.py`; rerun it after changing the master.

- **macOS:** when the git-ignored `scripts/signing.local.env` is set up, the app and DMG are signed with Developer ID and the hardened runtime, notarised by Apple and stapled. Verified for v0.2.0-pre (2026-11-10): Gatekeeper reports "Notarized Developer ID". Without that file the build falls back to ad-hoc signing. Setup is in [docs/development/DEVELOPMENT.md](docs/development/DEVELOPMENT.md#macos-signing-and-notarisation).
- **Windows:** builds a one-folder app, a portable zip and an installer (Inno Setup: per-user install with no admin prompt, Start-menu shortcut, uninstaller, *Open with* for `.mid`). Verified on 2026-11-09 (Windows 11 x64, Python 3.12.10): the app runs from the zip and after a silent install, which also uninstalls cleanly. For v0.2.0-pre (2026-11-10) the full test suite passes on Windows too. It is **not code-signed** yet, so SmartScreen warns on download. See [docs/development/DEVELOPMENT.md](docs/development/DEVELOPMENT.md#windows-build).
