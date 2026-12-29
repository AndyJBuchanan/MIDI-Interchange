# Feature: chord track

Status: **agreed by the owner** (written and agreed 2026-12-26): the six questions, then the rest, its readings and known gaps included. A fresh session then reviewed it for missing cases, and the owner agreed what to do about each on 27 December. **Built so far (28 December):** part 1 is merged. In part 2, the owner has tried the rough version ("This actually all seems fine") and mirror mode ("Works fine"). What's left is under [Part 2](#part-2-featurechord-lanes). It replaces the December plan, which is still in git (`git show 928922a:docs/plans/0.6.0/chord-track.md`) and lists the usual chord spellings and what each c34 project holds.

It is written from the [findings](../../investigation/CHORD_TRACK_FINDINGS.md), which the owner finished reviewing on 26 December. Don't use the abandoned `feature/chord-track` except to read it (`git show 8081677:<file>`).

**Labels.** *Agreed* is the owner's decision, with its date; the source is in the findings' [table of decisions](../../investigation/CHORD_TRACK_FINDINGS.md#what-was-decided-so-far) or its [questions](../../investigation/CHORD_TRACK_FINDINGS.md#10-questions-for-the-owner) ("Q3" is question 3 there). **Reading** began as the planning session's own interpretation. The owner agreed them all together on 26 December ("Agree the rest"), not one by one, and none has been tested. "Plan Q3" is question 3 in this plan's own [questions](#questions-answered), which the owner has answered. *Agreed 27 Dec* is a case the review found: the owner agreed its recommendations together ("Agree the others"), after a separate answer on [mirroring](#part-2-featurechord-lanes).

Sections: [What it does](#what-it-does) · [The design](#the-design) · [Behaviour](#behaviour) · [Every operation](#every-operation) · [Questions, answered](#questions-answered) · [Building it](#building-it) · [Tests](#tests) · [Known gaps](#known-gaps) · [What this is based on](#what-this-is-based-on)

## What it does

Most DAWs keep chords outside their MIDI parts, in Cubase's chord track or as markers. This lets chord names come into the palette and leave it as markers, as block chords any DAW can play, or as both.

- **In:** read from a Cubase project's chord track, or from any marker or text track of chord names that you tag as a chord track.
- **Out:** with everything else, whichever way you export or drag.

**Not in this feature:** turning chords into an ordinary note track, editing chords, a choice of voicings, chords from clip names, and chords from Scaler or RapidComposer.

## The design

**Chords are ordinary clips.** *Agreed 26 Dec, plan Q1.* The old plan never asked, and that is why the first build failed. You can move, copy, trim and split them like everything else, and the [table below](#every-operation) shows that few operations need refusing. What failed was having a separate patch for each edit. So this time there are two rules, each in one place:

1. **What sounds when.** One function works out a chord track's chords from its clips: each chord's start, its end, and the silences. The lane and every export use it. Trims, splits, gaps, muted clips and range starts then need no code of their own. The code that repeats controller values at a range start can't do this job: it repeats only one of two values at the same position, and carries a value on after its clip has ended.
2. **Does it fit.** One check says whether a clip may sit on a track at a given place, and if not, why. Every move, copy, drop, merge, restore and edge drag asks it. For an edge drag it also gives the limit: how far the edge can go.

Everything else about a clip stays as it is today. The events in a clip are never changed.

## Behaviour

### What sounds when

- A chord lasts until the next chord name, or the end of its clip. **X** is silence. *Agreed 6 Dec.*
- Text that isn't a chord is passed over, and the chord before it keeps sounding. *Agreed 6 Dec.*
- A clip that starts partway through a chord, after a trim or a split, starts with that chord. *Agreed 12 Dec.*
- **Two chords at the same position both play,** and a note they share plays once. Each has its own bass note (*agreed 27 Dec*). Both are written again wherever the chord in force is repeated. *Agreed 26 Dec, Q6; the repeat is my* **reading.**
- **An X at the same position as a chord** is ignored, and the chord plays. *Agreed 27 Dec.*
- Muted clips are silent. *Agreed 15 Dec, Q1.*

### Tagging

- **Chord Track** on the track menu turns the tag on and off. A track can be tagged if at least 75% of its marker and text events are chord names. X counts as one. This is checked when you tag it, not after later edits. *Agreed 6 Dec.*
- A key signature or copyright text on the track doesn't count either way, and stays on it. *Agreed 26 Dec, Q9.* **Reading:** the same goes for any other text or information event. A track with notes, controllers, SysEx or lyrics can't be tagged. That includes any hidden by a trim or in a muted clip, and the same goes for clips moved, merged or dropped onto a chord track. *Agreed 27 Dec.* Cue markers count as markers.
- When it can't be tagged, the item is greyed with the reason as its tooltip. *Agreed 6 Dec.*
- **Tagging unmutes the track,** in the same undo step. *Agreed 27 Dec ("Always when tagged"), from trying the rough version.* Five of the six real Cubase projects we have keep their chord track muted, so it would otherwise stay grey and out of exports. Untagging leaves the mute as it is. Solo isn't changed.
- A track whose clips already overlap can't be tagged. The item is greyed, and says the clips overlap. *Agreed 26 Dec, plan Q2.*
- **The last chord.** A Cubase marker file ends exactly on its last marker, so its last chord would have no length. It lasts to the end of the song, or for one bar if nothing in the file is later. *Agreed 15 and 26 Dec, Q2.* **Reading:**
  - Tagging makes the clip longer to fit, so you can see it. It never runs into the next clip.
  - "The song" is the file the clip came from, not the whole workspace.
  - Untagging leaves the clip at its new length. Undo puts it back. While mirroring there is no undo, but the next save brings back the file's own length.
- **More on the last chord.** *Agreed 27 Dec:*
  - Each file's length is stored when it's imported, as the app doesn't keep it today. For a session saved before that, use the latest end of that file's other clips still in the workspace, or else one bar in the file's own time signature.
  - The whole clip is made longer, even if it's trimmed. Only its visible edge is held back at the next clip, so it can be dragged out later.
  - A clip that arrives on a chord track, from a drop or a mirror save, is made longer in the same way.
  - A last chord that still has no length, because the next clip touches it, is left out of the names as well as the notes.

### Look and place

- Fixed violet, a **CHORDS** tag on the header, and no colour choice. The track's own colour returns when it's untagged. *Agreed 6 Dec.*
- Chord tracks are always at the top, in the window and in exports. Untagging returns a track to its old place. *Agreed 6 Dec.* A track with no old place goes to its position in the Cubase project, or else to the end; a place past the end means the end. *Agreed 27 Dec.* They can be reordered among themselves. *Agreed 26 Dec, Q12.*
- The lane shows a box for each chord with its name. When block chords are exported, it shows the notes with the name above them. *Agreed 6 Dec.* **Both** looks the same as block chords. *Agreed 27 Dec.*
- **While block chords are exported,** each chord has a faint violet box, with its name in a stronger band at the top and the notes under it. *Agreed 28 Dec ("Mock-up B"), from pictures,* after the owner found this view "less well defined than the marker event view". Built.
- Two chords at one position share a box: "D + G", or "D ×2" for the same one twice. *Agreed 26 Dec, Q6.*
- A chord track's names leave the marker row. *Agreed 6 Dec.*

### Exports

**Export Chords As** on the track menu has three choices, kept for each track. *Agreed 6 and 12 Dec.*

| Choice | What is written |
|---|---|
| **Marker events** (default) | The names, always as markers, because Cubase ignores text |
| **Block chords** | A note track |
| **Both** | The markers, then a second track named "<name> (notes)" |

- **At a range start** the chord in force is written, X included. Other text isn't. *Agreed 6 Dec.*
- **An X is written wherever the notes stop,** after a trim, a gap or a muted clip, so the names match the notes. *Agreed 15 and 26 Dec, Q1.* **Reading,** for the cases that leaves open:
  - Ranges joined end to end: an X goes at the join if the next range starts in silence.
  - **Keep positions:** an X goes where a range ends, if there's a gap before the next.
  - No X at the very end of the exported file.
- **More on X and silence.** *Agreed 27 Dec:*
  - If the chords end before the song does, an X goes where they stop, trimmed or not.
  - A range that leaves the chord track out counts as silence, so an X goes where it starts.
  - No X is written at the start of a file that begins in silence with no chord before it.
  - A range holding only silence or an X doesn't count as something to export. One under a held chord does.
- **Voicing.** Every note of the chord once, close together, with the root between F♯2 and F3. Below it, one bass note between C1 and B1: the root, or the slash bass. The top note is E4 at most. *Agreed 26 Dec, Q4.* So ninths, elevenths and thirteenths go inside the octave: C9 is C3 D3 E3 G3 B♭3 over C1. The owner judges that by ear in the rough version. *Agreed 26 Dec, plan Q5.*
- **Velocity** is 80. *Agreed 26 Dec, Q12.* **The channel** is the track's export channel, or 1 if none is set. *Tested by the owner in December, never discussed.*
- **Names that aren't chords** are left out of block chords, with a count in the status bar. *Agreed 6 Dec.* They still go out in the markers.
- **Symbols in names** (♯, ♭, △, °, ø) are written in plain letters: `A♭` as `Ab`, `C△7` as `Cmaj7`. The rest of the name goes out as typed, and the app keeps showing the original. *Agreed 26 Dec, plan Q4.*
- **Reading:** a key signature or copyright text goes out with the markers, or with the notes if only block chords are exported.

### Reading chord names

It accepts the usual spellings listed in the December plan, plus those the old parser refused: Cubase's own (`C7/b9`, `Csus2/7`, `Cmin7/b5`, `Cminj7`) and the short forms (`Cma7`, `C^7`, `Co7`, `C2`). After a slash, a letter is a bass note and a number is a tension. Text it doesn't know is skipped, never guessed. `C#9` is read as C♯ with a 9, as most people would mean it.

### From a Cubase project

- **The chord track** arrives tagged, and unmuted even if it's muted in Cubase. *Tagged: agreed 6 Dec. Unmuted: agreed 27 Dec, replacing Cubase's mute, agreed 6 Dec.* Its last chord lasts to the end of the song, or one bar. *Agreed 8 Dec.* The import gives the clip that length, from part 1 on. *Agreed 27 Dec.*
- **Names** are short and plain (`Cm7b5`, `C/E`, `X`), made from the stored chord. *Agreed 7 Dec.* All 16 chord types are read, with any tensions. dim7 needs a correction, because Cubase can store it wrongly. A chord stored without one of its notes is still named by its type, and one with an extra note that can't be named keeps its basic name and is counted. *Agreed 27 Dec, after testing part 1.*
- **Sharps and flats** follow Cubase: a spelling the user forced, or else Cubase's own for that root and type ([the table](../../investigation/CHORD_TRACK_FINDINGS.md#9-studio-tests), test 6). *Agreed 27 Dec, after testing part 1.* A slash bass takes the letter of its place in the chord, as Cubase writes it (test 7). *Agreed 27 Dec.* **Reading:** where a short name would be misread, it's spelled out, so C with a ♯9 is `Cadd#9`, not Cubase's `C#9`.
- **A chord muted in Cubase** arrives as an X, and the import says how many there were. *Agreed 26 Dec, Q10.*
- **Scales** arrive as a separate text track, "<name> (scales)", with the mute the chord track has in Cubase. *Agreed 7 and 8 Dec, kept 26 Dec, Q5.* They keep it when the chord track is unmuted. *Agreed 27 Dec.*
- **Only the active track version** is read, as for notes. **Reading.**
- **One damaged chord** is skipped and counted, and no longer stops the whole project importing. **Reading.**
- **A project with only a chord track** imports. *Agreed 9 Dec.* So does one with only scales, or with every MIDI track disabled. Mirror mode says "no importable tracks" only when there are no tracks at all, which also changes files that hold only markers. *Agreed 27 Dec.*
- **Each marker track stays separate, with its own name.** *Agreed 26 Dec, Q8.* Today they're merged into one called "Markers". That is also Cubase's usual name, so most projects look the same as before. Of our samples, only `Beat003vs` (called "Structure") and the three `c35-markers` projects change. An unnamed one is called "Markers". The closing "name |" of a cycle marker is worked out within its own marker track, not across all of them. *Agreed 27 Dec.*

## Every operation

Every row of [APP.md](../../APP.md)'s tables, for a chord track.

### Clips

| Operation | On a chord track | Status |
|---|---|---|
| **Move** in time | As any clip, but it can't overlap another. Touching is fine. Released on top of another clip, it goes back to the track and time it started from, with no undo step | Agreed 12 and 26 Dec, Q11 |
| **Copy** (drag) | The same. If refused, no copy is made and there's no undo step | Agreed 10 and 12 Dec |
| **Duplicate** | Needs room after the clip; greyed with the reason if there isn't any | Agreed 12 Dec |
| **Trim** the left edge | The chord in force stays | Agreed 12 Dec |
| **Trim** the right edge | The last chord is cut short, with an X | Agreed 15 Dec, Q1 |
| Drag an edge **outwards** | Stops exactly where it touches the next clip, even if that's off the snap grid | Owner, 15 Dec |
| **Split** | The right half starts with the chord it was cut through. No X at the cut | Reading |
| **Butt** | As any clip. It can't cause an overlap | Reading |
| **Restore full clip** | Greyed with the reason if it would overlap | Agreed 12 Dec |
| **Mute clip** | Silent, with an X where it starts. A muted clip still takes up its space, so nothing can be put on top of it | Agreed 15 Dec, Q1. Its space: reading |
| **Delete clip** | Leaves a silence, with an X | Agreed 15 Dec, Q1 |
| **Move to another track** | Only to another chord track. Other tracks are greyed in the menu, and so is a chord track where it would overlap, with the reason. Dragged over an ordinary track, the clip stays on the lane it came from and its time follows the mouse. Ordinary clips can't go on a chord track either | Agreed 9 and 12 Dec. Greyed for an overlap: agreed 27 Dec |
| **M, Delete, Undo, Redo** pressed during a clip drag | Ignored, **on every track**. Today M then Undo can leave two clips overlapping, and Undo lets the drag carry on with no undo step | Agreed 27 Dec |
| **Move to New Track** | Makes a chord track with the same export choice. During a drag it shows below the last track, and moves to the top when you let go | Agreed 12 Dec. During the drag: reading |

If a new chord track went to the top during the drag, every lane would shift under the mouse and the clip would jump about.

### Tracks and workspace

| Operation | On a chord track | Status |
|---|---|---|
| **Mute, solo** | As any track, **Solo all source tracks** and **Clear All Solos** included. Tagging unmutes it | Agreed 6 Dec. Unmuting: agreed 27 Dec |
| **Merge tracks** | Only with another chord track, and only if nothing overlaps; otherwise greyed with the reason. The target keeps its export choice | Agreed 9 and 12 Dec. Export choice: reading |
| **Remove, rename** | As any track | Reading |
| **Reorder** | Only among the chord tracks. An ordinary track dragged above them lands just below. The view scrolls to show the track that was moved, for every track | Agreed 6 and 26 Dec. Scrolling: agreed 29 Dec |
| **Colour** | Fixed | Agreed 6 Dec |
| **Export channel** | Sets the channel of the block chords | Tested in December |
| **Drop or import,** by name | Joins a chord track of the same name only if it could be tagged itself. If not, it can still join an ordinary track of that name. An exact match replaces the clip there | Agreed 9 and 12 Dec. Ordinary track: reading |
| | Its last chord is made longer before the match and the fit are checked, so dropping the same file again replaces the clip. If several chord tracks share the name, all are searched for an exact match first | Agreed 27 Dec |
| | If the same-named track can't join the chord track, the file's other tracks still join theirs by name | Agreed 27 Dec |
| **Drop** that would overlap | The file's other tracks come in as usual, and its chords go on a new chord track. The label shown while dragging says so | Agreed for now, 26 Dec, Q3 |
| | That new chord track has the same export choice as the one it would have joined | Reading |
| **Drop** of a tagged Cubase chord track | Never joins an ordinary track, whatever its name | Reading |
| **Several files end to end** | Chord tracks line up only with chord tracks. Today tracks line up by position, so a melody could land on a chord track | Reading |
| **Choose a tempo map** (**Use This Track's Tempo Map** too)**, New** | As any track | Reading |

### Ranges

| Operation | On a chord track | Status |
|---|---|---|
| **Add, move, resize, rename, delete, lock, unlock, Clear All Ranges** | As any track | Reading |

### Export, mirror, undo, save

| Operation | On a chord track | Status |
|---|---|---|
| **Export whole, Drag out** | In the chosen form. Chords moved before bar 1 don't pile up on it: only the one in force there is written | Agreed 6 Dec. Bar 1: reading |
| **Export ranges,** a range's arrow | The chord in force is written at the start | Agreed 6 Dec |
| **Save This Track,** a track's arrow | In the chosen form. **Both** gives two tracks in one file. Greyed when block chords would give no notes, unless there's a key signature or copyright text to write | Agreed 6 Dec. Greyed: agreed 27 Dec |
| **Save Track Ranges** | Counts a chord carried in from before as something to export, so a range inside one long chord isn't greyed. One holding only silence or an X is | Reading. Silence and X: agreed 27 Dec |
| **Save separate files** | As any track | Reading |
| **Trim silence** | Block chords count as content. Names alone don't, but a range holding only names keeps its full length, one under a held chord included. That is a change: such a range is removed today | Reading. Held chord: agreed 27 Dec |
| **Simplify CC data, Omnivocal lyrics** | No effect | Reading |
| **Mirror mode** | The tag and export choice can be changed, and carry over each save. A Cubase chord track is tagged each time, unless the user has untagged it. Clip edits stay blocked. If a tagged track comes back with notes on it, it returns as an ordinary track, and the status bar says so | Agreed 6 and 9 Dec. With notes: agreed 26 Dec, plan Q3 |
| | The same if it comes back with controllers, SysEx or lyrics. Falling below 75% chord names doesn't untag it | Agreed 27 Dec |
| | **An untag lasts** over saves, until the user tags the track again or stops mirroring. It replaces "tagged again each time" | Agreed 28 Dec ("Yes, make it last"), after trying it |
| | The unmute counts as the user's own setting, so a save in Cubase doesn't mute the chord track again. **Follow File's Mute/Solo** and **Sync Mutes to File** put Cubase's mute back | Agreed 27 Dec. Sync: reading |
| | Its last chord is made longer again after every save | Agreed 27 Dec |
| | Chord tracks are paired first, with the file's tracks that could be chord tracks. Otherwise a notes track and a chord track of the same name swap places, and with them the tag, colour, channel, mute and range settings | Agreed 27 Dec |
| **Undo** | Tagging and the export choice are one step each | Reading |
| **Save and reopen** | The tag, export choice and old place are kept, and each file's length | Agreed 6 Dec. File length: agreed 27 Dec |

## Questions, answered

The owner agreed all six recommendations on 2026-12-26 ("Agree all six").

1. **Are chords ordinary clips?** *Agreed:* yes, with the two rules above, each in one place. The other ways noted in December were a lane you can't edit, a one-off "make block chords from this track", and a special chord editor. They avoid the clip rules, but the first two lose moving and trimming, and the third is much bigger.
2. **Can a track be tagged if its clips already overlap?** *Agreed:* no. Grey the menu item and say the clips overlap, as clips on a chord track can't.
3. **While mirroring, what if a tagged track comes back from the DAW with notes on it?** Left tagged, its notes could vanish from block chords without a word, as in December. *Agreed:* it comes back as an ordinary track, and the status bar says so.
4. **Names with ♯, ♭, △, ° or ø** very likely arrive garbled in Cubase. *Agreed:* write them in plain letters on export (`A♭` as `Ab`, `C△7` as `Cmaj7`) and leave the rest of the name as typed. The app keeps showing the original.
5. **Ninths, elevenths and thirteenths: beside the root or above the chord?** The findings' Q4 agreed "close together", with E4 at most. That puts them inside the octave, so C9 is C3 D3 E3 G3 B♭3 over C1. December's voicing stacked them on top: C3 E3 G3 B♭3 D4, up to D5 for the highest chords. The findings first said the two were the same, and they aren't. *Agreed:* build the close voicing, and judge it by ear in the rough version. It's one line to change.
6. **Is the order of work below right?** *Agreed:* Cubase's chords first, then chord tracks.

The owner then agreed the rest of the plan the same day, including the lines marked *reading* and the [known gaps](#known-gaps) ("Agree the rest").

## Building it

Two parts, each on its own branch from `release/0.6.0`. The second doesn't start until the owner has tested the first.

### Part 1: `feature/cubase-chords`

Reads Cubase's chord track. The names arrive as an **ordinary marker track** for now, with the scales beside them, and marker tracks are kept apart. It's useful alone, and gives part 2 real chords to test with, as Cubase's MIDI export leaves them out.

1. Bring across from the old branch, by `git archive`: the c34 projects and their screenshots, Cubase's block chords in `DTracks/`, and section 4.12 of `CUBASE_FILE_FORMAT.md`. Correct that section for dim7, forced flats, muted chords, hidden versions and the 16 types.
2. `core/chords.py`: the name parser, and a name for any stored chord.
3. `core/cpr_format.py` and `core/import_cubase.py`: chords, scales, and separate marker tracks. The two checks for a project with nothing to import count chords and scales as well as markers.
4. Remove the "Chord track events are not imported" warning.
5. `ui/main_window.py`: "no importable tracks", in its three places.

Until part 2, chords and markers share the marker row. Scales don't: they are a text track, and the row shows only markers. *Corrected 27 Dec.*

*Suggested model:* Sonnet 5.6. The layout is known, and 16 chord types and all 55 chords in the two c35 types projects can be checked by test.

### Part 2: `feature/chord-lanes`

**First, a rough version for the owner to use freely:** tagging, the violet lane, all the clip rules, the three export choices, and saving the session. It has tests but no checklist. It doesn't yet cover mirror mode, or the new rules for drops: until then a dropped file never joins a chord track, and joins an ordinary track of that name or makes a new one. *Agreed 27 Dec,* for the rough version only:

- A Cubase chord track arrives as an ordinary marker track, and the owner tags it by hand.
- **Chord Track** is unavailable while mirroring.
- Merges and moves that aren't allowed are refused, with a message. Greying them comes later.
- Chord tracks already stay on top. Only reordering them among themselves waits.
- All the new session fields are there from the start, so sessions saved from it still open later.

Keys are ignored during a clip drag in this version too, as undo is part of what it tests. **Reading.**

**Then stop.** If the owner finds the editing wrong, it goes back to this plan, not to patches.

**Then the rest, mirror mode first:** then drops, end to end, reordering, greyed items and their reasons, the status bar counts, and the documents. *Built 28 December:* mirror mode, drops and end to end. The owner has tried them all (drops and end to end: "Works"). *Built 29 December:* reordering, greyed items and the counts. The owner has tried them ("Works"). Only the documents are left.

**Mirror mode matters most here.** The owner, 27 Dec: "Mirroring can wait until after the rough version, but don't forget, Mirroring is likely when the feature will be most useful". So the feature isn't finished without it: while mirroring, a Cubase chord track arrives tagged, any track that qualifies can be tagged, and both the tag and the export choice survive each save. **Reading:** that is why it comes first after the rough version, and the owner tries it on real mirrored projects before the feature merges.

| Where | What changes |
|---|---|
| `core/chords.py` | What sounds when; the 75% check; the voicing |
| `core/document.py` | The tag, export choice and old place on `Track`; the file's length on `Source`. Does it fit. Chord tracks first |
| | The fit is checked when an edit finishes, and before a drag changes lane, not inside `duplicate` or `split`: those overlap clips for a moment. `Track.overlaps()` misses a clip with no length, so it can't be the check |
| | The limit for an edge wins over the snap grid and the minimum length, and `can_trim_move` uses it too. Move to New Track copies the tag and export choice, as it doesn't copy a track's kind today |
| `core/export_smf.py` | Before building a file, each chord track is swapped for a copy holding its markers or notes, as lyrics are now. The existing range code then cuts them. The chord repeated at a range start comes from "what sounds when", and `has_own_events` counts it. With **Both**, the notes track keeps the chord track's id, as ranges leave tracks out by id |
| `core/placement.py`, `core/mirror.py` | The rules for drops, and what carries over. Mirror mode pairs chord tracks first; the rest of the name matching doesn't change |
| `core/session.py` | Four new fields, saved as **version 8**. The old branch used 7 with different fields, so its sessions are set aside as unreadable |
| `ui/timeline.py` | The lane. An edge that stops at its neighbour. Letting go of a refused drag puts everything back, undo and redo included. Keys ignored during a clip drag |
| `ui/controller.py`, `ui/track_panel.py`, `ui/main_window.py` | Menus, tag, order, messages |

*Suggested model:* Opus 5.6. This is the part that failed before, and it touches the drag code and every export.

Finish with README, [APP.md](../../APP.md) (its operations, features, and "Make or read chord tracks" under **Not in the app**, and four commands it leaves out today: Solo all source tracks, Clear All Solos, Clear All Ranges and Use This Track's Tempo Map), and the [findings on DAWs](../../investigation/INTEROP_FINDINGS.md): chord markers dragged into Cubase join its active marker track (*agreed 26 Dec, Q7: just document it*). Then remove the roadmap entry and this plan.

## Tests

The first build passed 1,422 tests and still failed in use, so the owner's free use of the rough version is the real test. These guard what is agreed.

- **Every chord type:** all 55 chords in `c35-types` and `c35-types2` get a name, and reading that name back gives the same notes. Also c34, `c35-version` (no hidden chords) and `c35-chords` (the muted F, dim7).
- **The last chord:** a project and a marker file that both **end on a sounding chord**. The old test project ended on X, which hid the fault.
- **Names and notes agree.** For a set of tracks with trims, splits, gaps, muted clips and doubled chords, exported in every mode: at every moment, the last name written matches the notes sounding.
- **Nothing overlaps.** Run long random series of clip edits on chord tracks. After each one, no clips overlap, an edit that was refused has changed nothing, and undo returns to the start.
- **Every way onto a track** (move, copy, menu, merge, drop, end to end), with a note clip and a chord clip, in both directions.
- **Tagging:** a muted track is unmuted in one undo step; the 75% limit, X counted, key signature and copyright text ignored, and overlapping clips, hidden notes and muted notes refused.
- **Order:** on top in the window and in exports, reordering, an ordinary track dragged above, and untagging with and without an old place.
- **Voicing and names out:** bass C1 to B1, root F♯2 to F3, top note E4 at most, velocity 80, the export channel. Symbols in plain letters, with the original still shown.
- **Both:** two tracks, and neither in a range that leaves the chord track out.
- **Silence:** chords shorter than the song, a joined range without the chord track, an X with a chord, and Trim silence and Save Track Ranges with a held chord and with only an X.
- **The last chord again:** after a drop, the same drop twice, and a mirror save; with a trimmed clip, a close next clip, and a session from before version 8.
- **Mirror mode:** the tag and export choice after several saves; an untag that lasts over them; a Cubase chord track arriving tagged and unmuted, and staying unmuted over saves; a notes track and a chord track of the same name; and a track that comes back with notes, controllers, SysEx or lyrics.
- **Keys during a drag:** M, Delete, Undo and Redo, on an ordinary track and a chord track.
- **Cubase projects:** separate marker tracks and their cycle markers, scales, only chords, only scales, every MIDI track disabled, the count of muted chords, and a damaged chord.
- **Sessions:** version 8 saved and reopened, and version 7 refused.
- **Exports without a chord track** come out the same, byte for byte, as before.
- An older session opens, using a version 6 file and its exports saved before the change.
- Use `from test_ui_assembly import app, win`. Tagging and the export choice are allowed while mirroring, so they are tested there rather than added to the refused list. Run the full suite four times.

## Known gaps

*Agreed 26 Dec,* with the rest of the plan.

- A chord track inside a **muted Cubase folder** arrives unmuted.
- A chord track on Cubase's **linear time base** may have chords at the wrong positions. We have no example.
- **Chord types above the 16 seen** are unknown. One would be skipped and counted.
- **Scale names go out as text.** Cubase doesn't show the text, but makes a MIDI track with an empty part for each scale (*owner, 27 Dec*). They're kept for other uses, and a muted scale track isn't sent. *Agreed 27 Dec, knowing this.*
- **Section names A to E** are read as chords, so a track of them could be tagged.
- **Files laid end to end before tagging:** if one holds only markers, the next starts on its last chord, which then has no length.
- **Move to New Track on a track's only clip** is greyed in the menu, with the reason, for every track. *Agreed 29 Dec.* Dragging that clip below the last track can still reset the track's settings: that part of the [known fault](../../ROADMAP.md) keeps its own fix.
- **Empty tracks in range exports** are a separate roadmap item. Until it's built, a chord track with nothing in a range is written empty, like any other.
- **Accented track names** reach Cubase garbled, "<name> (notes)" included, as other renamed tracks already do. Found by the review, after the owner agreed the other gaps.
- Whether Cubase turns our block chords back into chord names is known for ten simple chords only.

## What this is based on

- **Read in full for this plan:** `document.py`, `ranges.py`, `export_smf.py`, `placement.py`, `mirror.py`, `import_result.py`, `session.py`, `ui/controller.py`, APP.md and the findings. **In part:** `import_cubase.py`, `cpr_format.py`, `import_smf.py`, `events.py`, `names.py`, `timeline.py` (lanes, markers, drags, trims), `track_panel.py` and `main_window.py` (headers, menus, drops, mirror messages). From the old branch: the tombstone, both sets of clip rules, `core/chords.py`, the empty-tracks plan and the changes to four core files.
- **Run for this plan:** the marker tracks of every readable Cubase project in `samples/` except `lyrics-test-2x*`, and the range of both voicings.
- **The review (27 Dec):** a fresh session read the code this plan changes and found 16 missing cases and five points on part 1. This session ran five again on today's app, with the same results: same-named tracks swapping while mirroring, dropping a file twice, a joined range, and M and Undo during a drag.
- **Not done:** no app code was changed, the test suite wasn't run, and nothing here was tried in a DAW.
