# How the app behaves

What the app does now, not what is planned. Use it when planning: go down the operations and ask what each one does to the new thing.

Checked on 2026-12-12 by reading the code and running parts of it headless, not by hand or in a DAW. The rows on exporting one track and on **Trim silence** were added on 2026-12-13, those on chord tracks on 2026-12-29, and the tempo map's place on 2027-01-01, in the same way. Drag results with other apps come from the owner's tests.

If this file and the code disagree, the code shows what happens and the owner decides what should. Report the difference.

Sections: [Operations](#operations) (with [chord tracks](#chord-tracks)) · [Rules these rely on](#rules-these-rely-on) · [Not in the app](#not-in-the-app) · [Features](#features) · [How it fits together](#how-it-fits-together) · [Terms](#terms) · [Reasons worth keeping](#reasons-worth-keeping) · [Upkeep](#upkeep)

## Operations

Two things hold throughout:

- **Nothing is linked.** A clip edit changes one clip. Clips from the same file, including a separate track of lyrics or markers, stay where they are.
- **Everything in a clip travels with it:** notes, controllers, lyrics and markers.

A **chord track** follows these tables except where [Chord tracks](#chord-tracks) says otherwise.

**Where the actions are.** A clip's menu (right-click the clip) holds clip actions only. A track's menu holds its actions, with the colour and export channel, and opens from the colour box on its header (marked with three dots) or a right-click on the header or name; a name being edited gives its text menu instead. Opening a track's menu first saves a track name, or a range's name or position, still being typed, as its own undo step. An empty part of a lane has no menu. An item that an edit would refuse is greyed, with the reason as its tooltip.

### Clips

| Operation | Clip | Track | Ranges |
|---|---|---|---|
| **Move** in time | Its visible start snaps (Shift: no snap) and can't go before bar 1. Overlaps are allowed; nothing is pushed or replaced. | No change | Stay put, so a clip can move into or out of one |
| **Copy** (drag), **Duplicate** (menu) | A new clip sharing the same events, with the same trims and mute. Duplicate goes at the original's visible end, even on top of the next clip. | A copy dragged elsewhere: as for a move there | No change |
| **Trim** | Hides, never deletes. Notes are cut at the edge. Controller, program and similar values set earlier are repeated at the new start. Text outside is hidden and doesn't export. | No change | No change |
| **Split** | Two clips sharing the same events, each trimmed to its part, both keeping the mute. A note across the cut exports as two notes, and controller values repeat at the cut. | No change | No change |
| **Butt** | Starts at the latest end among clips that start before it on the track, so it can move later as well as earlier. Later clips don't follow. | No change | No change |
| **Restore full clip** | Both edges go back to the full length; the contents don't shift. It can overlap its neighbours: a restored half of a split repeats the other half. It can start before bar 1, and a whole export then squeezes the early events onto bar 1. | No change | No change |
| **Mute clip** (menu, or **M** with the pointer over it) | Nothing in it exports, in any mode, and it doesn't count towards the length, the song title or the MIDI resolution. Its markers still show in the marker row. | Left out of exports if all its clips are muted | Applies in locked ranges too |
| **Delete clip** | Menu only: the Delete key deletes the selected range. | Goes when its last clip goes, with its settings | Stay |
| **Move to another track** | Keeps trims, mute and name. The menu keeps its time; a drag can change it (Shift keeps it). | The clip now follows the target's mute, solo and export channel. An emptied track is removed. | The target's place in each range applies |
| **Move to New Track** | As above. Dragging below the last track does the same, but a clip alone on the last track stays on it. | Takes the old track's name only. Colour, export channel and mute are new, and it joins any solo. Greyed in the menu for a track's only clip. **Known fault:** dragging that clip below the last track, when its own track isn't the last, resets these settings. | Included in every range, locked ones too, even where the old track was left out |

### Tracks and workspace

| Operation | Clips | Tracks | Ranges |
|---|---|---|---|
| **Mute, solo** (track) | No change | Any solo overrides all mutes, which are kept underneath and return when the solo ends. **Clear All Mutes** clears those too, and **Clear All Solos** ends every solo. **Solo all source tracks** (in the Sources dialog) solos the tracks holding clips from that source, and no others. Muting a soloed track ends its solo, and unmuting it doesn't bring the solo back. | Unlocked ranges follow; locked ones don't |
| **Merge tracks** | All move across, keeping times, trims and mutes. Overlaps stay. | The target keeps its settings; the other track and its settings go | The target's place applies |
| **Remove track** | Go with it | Settings go too | Stay |
| **Reorder** (only by dragging ⋮⋮) | No change | Changes export order, and which of several same-named tracks a drop joins. The view scrolls to show the track that moved. | No change |
| **Rename, colour, export channel** | Clip labels keep the old name | The name exports. An export channel puts all the track's channels on one, in exports only. | No change |
| **Drop or import** | Each track from a MIDI file holds one clip; project files can give several. On a matching track, a clip with exactly the same visible start and end is replaced, and its mute is lost. | Dropped on a track: joins tracks with matching names, which keep their settings. Otherwise, and with **Open**, new tracks. Several files can be laid end to end, which ignores names. New tracks are unmuted and join any solo, but project files bring their own mute and solo, so an imported solo silences the rest. | New tracks join every range; unlocked ones then follow mute and solo |
| **Choose a tempo map** (Timing menu, a right-click on the ruler, the tempo row or the marker row, or **Use This Track's Tempo Map** on a track's menu) | Keep their beat positions, so their time in seconds, and their bar numbers, can change | No change | Keep their beat positions |
| **New** | Cleared | Cleared | Cleared. Export settings stay. |

There is one tempo map. The first file that has one sets it; later files' maps are kept but not used until chosen.

**The map is tied to the bar where its file was dropped**, whether it was the first file or is chosen later:

- Earlier bars have the tempo and time signature from the start of that file. After its last change, the map keeps those from the end.
- Later changes stay with the file's notes. A bar starts at the bar the file was dropped in, with a short bar before it if need be. A file dropped partway through a bar keeps its place in the bar, so a later time signature change can leave a short bar before it.
- Files laid end to end are each tied to where they land themselves. Moving a clip later doesn't move the map.
- **In an empty workspace** (no clips and no ranges), a drop keeps its bar and beat numbers, read from the ruler showing at the time. Several files dropped together are placed by the first one with a map. Anywhere else, a drop keeps its beat position, so its bar number can change when its map is used.
- The **Tempo Map** menu gives the bar a file was dropped at, as the ruler shows it now, when it isn't bar 1.

**When no clips are left,** the map stays on the ruler until the next import. That import sets the map, as in a new workspace, and one with no map brings back 120 BPM and 4/4. A map from a file with no clips, only tempos or time signatures, stays until you choose another or use **New**.

### Ranges

| Operation | What it does |
|---|---|
| **Add** | Starts with the audible tracks. Switches **Whole workspace** to **rebase & concatenate**, and undo doesn't switch it back. |
| **Move, resize, rename, delete** | Never changes clips. Ranges can overlap and share names. |
| **Clear All Ranges** | Deletes every range, as one undo step. Exports are then whole. |
| **Lock** | The range keeps its own track choices, whatever is muted or soloed. **Include All** and **Exclude All** also lock it. |
| **Unlock** | Drops those choices and follows mute and solo again. |

### Export, mirror, undo, save

| Operation | What it does |
|---|---|
| **Export whole** | The audible tracks, in order. Untrimmed clips' events are written unchanged, except lyrics from a Cubase project (see **Omnivocal lyrics**). A track's clips become one MIDI track, so clip names and edges, colours and ranges are lost. A track that would have nothing of its own in the file is left out: one with only muted clips, say, or trimmed until only settings from before the trim are left, or one with only an instrument name or MIDI port. Those two never count, in any export, but a track written for something else keeps them. The file ends at the last unmuted clip of the tracks written, or at a later tempo change. With no ranges, every export is whole. |
| **Export ranges** | Each range uses its own tracks. Notes are cut at its edges, and values set earlier on the track, even in an earlier clip, are repeated at its start. A time signature is repeated where the tempo map restarts a bar. **Keep positions** merges overlapping ranges; **rebase** joins ranges in the order they were made; **separate** writes a file each. A track with nothing of its own in the range is left out. Settings carried in from before don't count, nor do the same kinds (program, controllers, pitch bend, channel pressure, key signature) exactly at the range's start, nor an instrument name or MIDI port anywhere; any other event does. Joined, a track is written if any of its ranges has something, and a range with nothing keeps its length as silence, unless **Trim silence** is on; as separate files, it writes no file. |
| **Save This Track** | Always the whole track from bar 1, whatever the export mode and ranges. Mute and solo don't matter; muted clips are left out. Greyed when every clip is muted or empty, or has only an instrument name or MIDI port. |
| **Save Track Ranges** | That track's part of the ranges, in the current mode, which is in its wording. Every unlocked range counts, whatever is muted or soloed; a locked one counts if the track is ticked in it. Greyed for **Whole workspace**, and when the track has nothing of its own in a range that counts: settings carried in from before, or exactly at its start, don't count, nor does an instrument name or MIDI port. Joined, a range it has nothing in keeps its length as silence, so tracks saved one by one line up, unless **Trim silence** is on; as separate files, it's left out. |
| **Save separate files** | Asks once before replacing files that exist, and lists them. Names that differ only in capitals get a number. |
| **Trim silence** | Only notes and lyrics count as content. Anything outside it is dropped, and a track with nothing else is left out. With **keep positions**, nothing is dropped: only the end of the file moves. For ranges, the start that settings don't count at is the one Trim chose. A lyric exactly at the end of the content is kept. A range with neither, but with controllers, markers or anything else, is kept at its full length; one with nothing of its own is removed, and isn't counted or named. The same goes for a range, or a whole export, where the part Trim would keep has nothing to write: only a note of no length, or a held note's lyric that isn't written. |
| **Counts and names** | The panel counts the tracks, ranges and files that will be written, after Trim. A chord track set to **Both** is one track. One separate file is named after the range it holds, and a whole export of one track after that track. |
| **Omnivocal lyrics** | Off: lyrics from a Cubase project go out as words only, as Cubase's own MIDI export writes them. On: they go out in a form that preserves as much information as possible for Omnivocal in Cubase 16. Each has its sounds in brackets, `star[s t aa r]`. A word held over several notes has them shared between the notes in the same exported part of the clip, a syllable to each: `Living[l ih]`, then `[v ih ng]`. It comes out close to the original, not identical. With more notes than vowels, the last vowel is held; with more vowels than notes, the last note has the rest. A muted note isn't imported, so if a held word starts on one, that note's share of the sounds is lost. A later note whose word isn't in that part gets no lyric. A held word with no stored sounds, or no vowel the app knows, has a hyphen on each later note instead, and no brackets. Brackets a lyric already ends in, as after a trip to Cubase with the box on, are replaced by its stored sounds. With the box off, those brackets stay, because Cubase now holds them as part of the word and its own export has them too. It applies to every way out, and makes no difference to where **Trim silence** cuts, unless that would leave nothing to write (see **Trim silence**). Lyrics from a MIDI file go out as they came, whatever it says, so a file exported with the sounds keeps its brackets when it's brought back in. Greyed when no clip has sounds or held words. |
| **Drag out** | The same files as **Save MIDI**. With tracks chosen but nothing in them to write, both stay live, make no file and say why. A range's arrow gives that range alone from bar 1, whatever the mode; it's greyed when no included track has anything in the range, and says why. A track header's arrow gives that whole track, the same file as **Save This Track**; it's greyed when that is, and says why. Single clips can't be dragged out. Nothing in the workspace changes. |
| **Mirror mode** | Starting replaces the workspace and clears undo. Clip, track, import and tempo map edits are refused. Ranges, mute, solo and the chord track choices can be changed, without undo. Clips have no menu, and a track's menu holds only **Follow File's Mute/Solo**, **Chord Track**, **Export Chords As** (on a chord track), **Save This Track…**, **Save Track Ranges…** and **Source Info…**. Dragging a track out works too. Each save of the file replaces every clip and the tempo map. Tracks matched by name keep their id, colour, export channel, shown controller, and any mute or solo changed in the app. Ranges stay at the same times; new tracks join them all. |
| **Undo** | Covers clips, tracks, ranges, sources, the tempo map and the selected range. Not export settings, snap or view. One step per drag. During a clip drag, undo, redo, **M** and Delete do nothing. **Known fault:** clicking a clip or range edge without moving it adds an empty step. |
| **Save and reopen** | There is no workspace file to save. The session is saved when idle and on quit: all that undo covers, plus snap, view and export settings, except **Simplify CC data** and **Omnivocal lyrics** (deliberate). Undo history and mirror mode aren't kept. |

### Chord tracks

A **chord track** is a track of chord names. It can go out as markers, as block chords (notes any app can play), or as both. Its clips are ordinary clips, and their events never change: the block chords are worked out from the names each time.

**Making one**

- **Chord Track** on the track's menu turns it on and off, as one undo step. At least 75% of the track's marker and text events must be chord names; **X**, for no chord, counts as one. The check is made only then, not after later edits.
- Greyed, with the reason, for a track with too few names, with clips that overlap, or with notes, controllers, SysEx or lyrics, even hidden by a trim or in a muted clip. A key signature, copyright text or other information counts neither way, and stays on the track.
- **A Cubase project's chord track** arrives as one, and unmuted whatever its mute in Cubase. No other track does: a MIDI file can't say that a track held chords, so names exported from here come back as an ordinary marker track.
- It is unmuted, turns violet, has a **CHORDS** tag on its header, and goes to the top, after any other chord tracks. Turned off, it goes back to its old place and its own colour. Its mute stays as it is.
- **The last chord** lasts to the end of its clip. If the clip ends on its last name, as a marker file's does, the clip is made longer: to the end of its file's song, or by one bar if nothing in the file is later. Its visible end stops at the next clip. Turning the track off doesn't shorten it. A clip that arrives on a chord track, from a drop or a mirrored save, is made longer in the same way.
- **Names it reads** are the usual spellings, such as `Cmaj7`, `CM7`, `C△7`, `Cm7b5`, `Cø`, `C7sus4` and `Cadd9`, with **X** or `N.C.` for no chord, and Cubase's own, such as `Csus2/7`. After a slash, a letter is a bass note (`C/E`) and a number is a tension (`C7/b9`). `C#9` is C♯ with a 9. Text it doesn't know is never guessed at.

**What sounds when**

- A chord lasts until the next name or the end of its clip. Other text is passed over, and the chord goes on. X, a gap and a muted clip are silent.
- A clip trimmed or split partway through a chord starts with that chord.
- Two chords at one position both play, each with its own bass note, and share a box: `D + G`, or `D ×2` for the same one twice. An X beside a chord is ignored.
- The lane shows a box for each chord, with its name. Set to **Block chords** or **Both**, it shows the notes under the names, if the lane is tall enough. The names aren't in the marker row.

**Operations that differ**

| Operation | On a chord track |
|---|---|
| **Move, copy** | Clips can touch but not overlap. One let go on top of another goes back to where it started; a copy isn't made. Neither adds an undo step. A muted clip still takes up its space. |
| **Duplicate, Restore full clip** | Greyed if there's no room. |
| **Trim** outwards | Stops where it meets the next clip, even off the snap grid. |
| **Move to another track, Merge tracks** | Only with another chord track, and only if nothing would overlap. Other clips can't go on a chord track either. Dragged over a track that can't take it, a clip stays in its own lane. A merge keeps the target's export choice. |
| **Move to New Track** | Makes a chord track with the same export choice. While a clip is dragged there, the new track shows below the last one. It goes to the top when you let go, so the lanes don't shift under the pointer. |
| **Reorder** | Only among the chord tracks. An ordinary track dragged above them lands just below. |
| **Colour** | Fixed. |
| **Export channel** | The channel of the block chords, or 1 if none is set. |
| **Drop or import** | A track joins a chord track of its name if it could be one itself and there's room. An exact match is replaced, wherever it is on the chord tracks of that name. If its chords would overlap, they go on a new chord track with the same export choice, and the label and status bar say so. A track that can't join leaves the file's others to join theirs. A Cubase chord track never joins an ordinary track. |
| **Several files end to end** | Chord tracks line up only with chord tracks. |
| **Mirror mode** | The tag and export choice can be changed, and last over saves. The project's own chord track arrives tagged; turned off, it stays off until it's turned on again or mirroring stops. A save never mutes a chord track, but **Follow File's Mute/Solo** and **Sync Mutes to File** put Cubase's mute back. A chord track that comes back with notes, controllers, SysEx, lyrics or overlapping clips is an ordinary track again, and the status bar says so. |

**Export Chords As** on the track's menu is kept for each track:

| Choice | What is written |
|---|---|
| **Marker events** (the default) | The names, always as markers, even if they came in as text. |
| **Block chords** | A note track. |
| **Both** | The markers, then a second track named "<name> (notes)". Ranges and counts treat the two as one track, but each is left out of a file it has nothing in. |

- **Names and notes agree.** A range that starts partway through a chord starts with its name. An X is written wherever the notes stop, after a trim, a gap or a muted clip, or when the chords end before the song. A range that leaves the track out is silence. No X is written at the very end of a file, or at the start of one that begins in silence with no chord before it. Of chords moved before bar 1, only the one still sounding there is written.
- **Block chords** have every note of the chord once, close together, with the root from F♯2 to F3, and one bass note below, from C1 to B1: the root, or the note after a slash. Two chords at once share any note they have in common. Velocity is 80.
- **Names that aren't chords** are left out of block chords. After a save or a drag, the status bar says how many, counting only the tracks written. They still go out with the markers.
- **Symbols** (♯, ♭, △, °, ø) in a name go out as plain letters: `A♭` as `Ab`. The app shows the original.
- **A key signature or copyright text** goes with the markers, or with the notes if there are no markers.
- **Something to export:** a range under a chord held from before counts, but one with only silence or an X doesn't. **Save This Track** is greyed when block chords would have no notes, unless there's a key signature or copyright text.
- **Trim silence** counts block chords as content, but not names alone.

**Known gaps** (agreed by the owner, 2026-12-26 and 2026-12-27):

- A chord track inside a muted Cubase folder arrives unmuted.
- A Cubase chord track on the linear time base may have chords in the wrong places. We have no example.
- Section names A to E are read as chords, so a track of them can be made a chord track.
- In files laid end to end, one holding only markers ends on its last marker, so the next file starts there. Made a chord track afterwards, that last chord has no length, and is left out.
- A Cubase chord of a type other than the 16 we have seen is skipped, and Source Info counts it.
- In **Both**, the notes track of a chord track with an accented name reaches Cubase with the accents garbled, as a track renamed in the app does.

## Rules these rely on

Functions are in `core/` unless marked. "Part" means the test covers only what is stated.

| Rule | Owner | Test |
|---|---|---|
| Event lists are shared between copies and undo steps, so never change one in place | `document.py` docstring | Part, split only: `test_split_preserves_source_and_outer_trims` |
| Place clips with `set_start`, so trims travel | `Clip.set_start` | `test_move_keeps_trim_and_positions_the_visible_start` |
| A clip edit changes only that clip | `Workspace.move_clip_to_track`, `trim_clip` | Part, split halves: `test_split_halves_move_restore_copy_delete_independently` |
| Overlapping clips all stay and all export (except a drop's exact match, and on chord tracks) | `Track.overlaps` (shows them) | `test_same_pitch_overlap_keeps_every_note_and_no_stuck_notes` |
| What sounds when on a chord track is worked out in one place, for the lane and every export | `chords.track_spans`, `clip_spans` | `test_names_and_notes_agree`, `test_trims_splits_gaps_and_mutes` |
| Whether a clip may go on a track, and why not, is asked in one place, by menus and edits | `Workspace.fit_problem`, `edge_limits` | `test_a_greyed_item_is_one_that_would_be_refused`, `test_a_long_series_of_edits` |
| Chord tracks come first | `Workspace.order_tracks`, `track_index` | `test_tagging_goes_to_the_top_and_untagging_back`, `test_chord_tracks_are_reordered_among_themselves` |
| Empty tracks are removed after an edit | `Workspace.remove_empty_tracks` | `test_move_clip_to_other_track_then_empty_track_removed` |
| New tracks are audible and join every range | `Workspace._add_track` | `test_new_tracks_always_on_without_inheriting_source_mute` |
| A moved clip takes the target track's settings | `Workspace.move_clip_to_track` | Part, export channel: `test_destination_track_controls_moved_copied_clips_and_new_tracks_default` |
| Mute and solo decide the audible tracks in one place | `Workspace.global_tracks` | `test_solo_preserves_mute_and_muting_cancels_solo` |
| Unlocked ranges follow them; locked ranges don't | `Workspace.sync_ranges` | `test_follow_lock_unlock_and_atomic_undo` |
| Muted clips export nothing | `export_smf.planned_files` | `test_muted_clip_excluded_from_every_export` |
| Whether a track has anything to write is asked in one place, by exports, counts and names | `export_smf.planned_files`, `_writes`, `has_own_events` | `test_no_written_track_is_empty_and_no_track_with_something_is_lost`, `test_the_panel_agrees_with_the_files_for_random_workspaces` |
| Range edges and clip trims cut by the same rules | `export_smf.py` docstring | `test_boundary_clipping_rebase`, `test_ranges_apply_clip_trims` |
| Exporting changes nothing | `export_smf.build_exports` | Part, whole export's events: `test_export_does_not_mutate_workspace` |
| The drop preview and the drop use one plan | `placement.plan_drop` and docstring | `test_multi_track_drop_on_matching_track_matches_every_track_by_name`, `test_exact_overlap_replaces_existing_clip` |
| Tempo maps are never merged | `Workspace.add_import` | `test_tempo_conflict_reported_not_merged` |
| The tempo map outlives its file's clips, until the next import into a workspace with none. One from a file with no clips stays. | `Workspace.prune_sources`, `keeps_tempo_map`, `drop_unused_tempo_map` | `test_the_next_import_sets_the_map_once_the_clips_have_gone`, `test_a_file_with_only_a_tempo_map_keeps_it_for_the_next_file` |
| A file's map is tied to where it landed, and its own map never changes | `TempoMap.landed`, `Source.landed_tempo_map` | `test_choosing_a_map_ties_it_to_its_files_bar_and_back` |
| Where a drop lands is worked out once, before any file is added | `placement._land` | `test_end_to_end_counts_bars_in_the_new_map_when_the_first_file_has_none` |
| Undo swaps in new track, clip and range objects, so hold ids | `Workspace.restore` | No test |
| A new model field needs a session version decision | `session.RECORDS`, `SCHEMA_VERSION` | `test_explicit_schema_covers_all_persisted_model_fields` |
| A new workspace field must also be handled by New and mirror mode | `Workspace.clear`, `mirror.carry_over` | No test |
| Editing methods refuse while mirroring | `Controller._blocked` (`ui/`) | `test_every_editing_method_is_refused_and_changes_nothing`; new methods must be added to its list |
| What survives a mirrored save | `mirror.carry_over` docstring | `test_a_matched_track_keeps_its_id_colour_channel_override_and_mute` |

## Not in the app

Each absence was checked in the code on 2026-12-12. Planned items are in [ROADMAP.md](ROADMAP.md).

**It can't do these:**

- Play, record or send live MIDI. Edit, add, transpose or quantise notes. These are deliberate: it isn't a DAW.
- Select clips. A clip command acts on the clip you right-click, drag or point at, one at a time.
- Rename, colour or join clips, or delete one from the keyboard.
- Copy and paste MIDI. Cubase, Reason and Logic put nothing usable on the clipboard ([findings](investigation/INTEROP_FINDINGS.md#clipboard-investigation)).
- Cancel a clip drag with Escape. Finish the drag, then undo.
- Make or keep an empty track, or group tracks. Folders in a project are flattened.
- Scroll the track list while a track is dragged by ⋮⋮ to reorder it.
- Drag one clip out, several chosen tracks at once, or one track's ranges. **Save Track Ranges** writes files.
- Edit tempo, time signatures, markers or lyrics. You can only choose which file's tempo map to use. To move it, undo or delete the clip, then drop the file again.
- Reorder or colour ranges. Their order is the order they were made, even when that isn't time order.
- Save or open a workspace file. There is no recent files list and no settings page.
- Read folders inside a dropped folder.
- Receive macOS file promises or Windows virtual files.
- Edit a chord track's chords, turn it into an ordinary note track, choose a voicing, or read chords from clip names. Its notes exist only in what is exported.

**It can't show these:**

- A note's name, pitch, velocity, length or channel. Notes are unlabelled bars, fainter when softer. **Source Info** counts the notes in each clip.
- A controller's values as numbers, or two controllers on one track.
- Program changes, SysEx and key signatures. They are kept and exported, but not drawn.
- Which app a MIDI file came from: it always says "unknown". Project files do record it.
- The original file. Its name, path and details are kept, not its bytes.
- A history of what happened. Messages pass through the status bar. Only mirror mode keeps a log.

**Not read from projects:** audio, instruments, plug-ins, device automation, and anything the DAW generates as it plays, such as Cubase pattern parts and MIDI inserts, or Reason pattern and Player devices. From DAWproject files, controllers aren't read either. **Source Info** lists what was left out, except parts in inactive Cubase track versions, which it doesn't mention.

**Lyrics:** those in a MIDI file are kept, including one exported from Cubase. Those in a Cubase 16 project are read when you open it directly, on any track, and match Cubase's own MIDI export. A lyric on a muted note comes in though the note doesn't, as Cubase exports it, and one with no note is kept. Each word's sounds are kept inside its lyric, in brackets, so they go wherever the clip goes, and the lane shows them on a line under the word. A word held over several notes is on the first. A later note counts as held if the word's stored length covers it, if the word is an unfinished syllable such as "twin", which is held until the next lyric, or if a hyphen was typed there in Cubase. Nothing else is guessed. Each has a mark of its own in the clip, which the lane shows as a hyphen, whatever the export settings say, unless the word or its sounds run over it. A lane shows both lines at the normal height (68 pixels) or more, words only from 40, and neither below that. Where sounds show, the notes end above the text. Lyrics from the Cubase 15 Omnivocal beta aren't read; Source Info says so, and names any lyric or pronunciation it couldn't read.

**In the code, with no control:**

| Name | What it would do |
|---|---|
| `ExportOptions.partial_notes` | Leave out notes that start before an edge. They are kept today. |
| `Placement.compare_full_extent` | Compare full lengths, not visible edges, when a drop replaces a clip |
| `include_disabled` (Cubase reader) | Import disabled tracks, muted. They are left out today. |
| `session_persistence_enabled` (a stored setting) | Turn the saved session off |
| `Track.auto_trim` | Nothing. It is saved but never used. |

**Removed on 2026-11-12**, when mute and solo arrived:

| Removed | Use instead |
|---|---|
| Export checkbox on each track | **M** and **S** |
| **Enable All Tracks**, **Disable All Tracks** | **Clear All Mutes**; Option/Alt-click **M** |
| **Solo for Export**, **Unsolo** | **S**; Option/Alt-click for that track alone |
| **Reset to Track Toggles** (range menu) | **Unlock** |
| Option/Alt-click on a track's checkbox, to set it in every range | Nothing. Unlocked ranges follow; change locked ones one by one. |

## Features

Code is in `midi_interchange/`, tests in `tests/`. These are the main files, not all of them.

| Feature | Code | Test |
|---|---|---|
| Take in files, folders and dragged MIDI | `interchange/drag_import.py`, `interchange/readers.py` | `test_dawproject.py`, `test_source_metadata.py` |
| Read MIDI files | `core/import_smf.py` | `test_import.py`, `test_roundtrip.py` |
| Read Cubase 15 and 16 projects | `core/import_cubase.py`, `core/cpr_format.py` | `test_import_cubase.py`, `test_cpr_inspect.py` |
| Read Reason 13 and 14 songs | `core/import_reason.py`, `core/reason_format.py` | `test_import_reason.py`, `test_reason_format.py` |
| Read DAWproject 1.0 files | `core/import_dawproject.py` | `test_dawproject.py` |
| Place a drop and match track names | `core/placement.py`, `core/names.py` | `test_assembly.py`, `test_song_matching.py` |
| Preview a drop; scroll at the edges | `ui/main_window.py`, `ui/timeline.py` | `test_ui.py`, `test_drag_autoscroll.py` |
| Show clips, notes and text; zoom; snap | `ui/timeline.py` | `test_ui.py`, `test_ui_assembly.py` |
| Choose a tempo map; show the marker row | `ui/main_window.py`, `ui/timeline.py` | `test_timeline_management.py` |
| Tie a tempo map to where its file was dropped | `core/timing.py`, `core/placement.py`, `core/document.py` | `test_tempo_map_placement.py` |
| Show a controller's curve (display only) | `core/controllers.py`, `ui/timeline.py` | `test_controller_display.py` |
| Move, copy, butt, delete and merge | `core/document.py`, `ui/controller.py` | `test_assembly.py`, `test_ui_assembly.py` |
| Trim and restore clips | `core/document.py` | `test_clip_trims.py` |
| Split clips | `core/document.py` | `test_clip_splitting.py` |
| Mute a clip | `ui/controller.py` | `test_dawproject.py` |
| Mute and solo tracks; lock ranges | `core/document.py`, `ui/controller.py` | `test_mute_solo.py` |
| Name, colour and reorder tracks; set an export channel | `ui/track_panel.py` | `test_track_export_channel.py`, `test_ui.py` |
| The track menu on the colour box | `ui/track_panel.py`, `ui/main_window.py` | `test_track_menu.py` |
| Make, name and edit ranges | `ui/timeline.py`, `ui/export_panel.py` | `test_ui.py` |
| Choose the tracks in each range | `core/ranges.py`, `ui/timeline.py` | `test_range_exclusion.py` |
| Export whole or by range; trim silence; leave out empty tracks | `core/export_smf.py` | `test_export.py`, `test_export_assembly.py`, `test_export_empty_tracks.py` |
| Simplify CC data on export | `core/simplify.py` | `test_simplify.py` |
| Read lyrics, their pronunciation and held words from Cubase projects | `core/cpr_format.py`, `core/import_cubase.py`, `core/events.py` | `test_import_cubase.py` |
| Show the sounds under the words, and hyphens on held notes; export the sounds for Omnivocal, shared between held notes | `ui/timeline.py`, `core/events.py`, `core/export_smf.py` | `test_omnivocal_lyrics.py` |
| Read chord names, chord tracks and scales from Cubase projects | `core/chords.py`, `core/cpr_format.py`, `core/import_cubase.py` | `test_chords.py`, `test_import_cubase_chords.py` |
| Make chord tracks and edit their clips | `core/document.py`, `ui/controller.py`, `ui/timeline.py` | `test_chord_lanes.py`, `test_chord_menus.py` |
| Export chord tracks as markers, block chords or both | `core/chords.py`, `core/export_smf.py` | `test_chord_export.py` |
| Chord tracks in drops and mirror mode | `core/placement.py`, `core/mirror.py` | `test_chord_drops.py`, `test_chord_mirror.py` |
| Drag one track out; save one track or its ranges | `ui/track_panel.py`, `ui/controller.py`, `ui/main_window.py` | `test_track_drag_out.py` |
| Save MIDI; drag everything or one range out | `ui/export_panel.py`, `interchange/drag_export.py` | `test_range_drag_out.py`, `test_range_exclusion.py` |
| Source Info and the Sources list | `ui/source_info.py` | `test_source_metadata.py`, `test_session_sources.py` |
| Undo, redo and **New** | `ui/controller.py` | `test_ui_assembly.py` |
| Mirror a file while you work | `ui/mirror.py`, `core/mirror.py` | `test_mirror_mode.py` |
| Restore the last session | `core/session.py`, `ui/session.py` | `test_session.py` |
| Run one copy; take files from later launches | `single_instance.py` | `test_single_instance.py` |
| About box | `ui/about_dialog.py` | `test_about.py` |

## How it fits together

| Part | What it holds |
|---|---|
| `main.py` | Start-up: one copy of the app, the window, the saved session, files to open |
| `midi_interchange/core/` | The model and all MIDI work. No Qt, so it can be tested without a window. |
| `midi_interchange/interchange/` | The edge of the app: what a drop offers, which reader to use, temp files for dragging out |
| `midi_interchange/ui/` | The window. `ui/controller.py` owns the workspace, undo and the signals that redraw it. |

- **In:** a drop or file becomes a `Payload`. `read_payload` picks a reader, which returns a `Source` and its tracks. `plan_drop` decides where they go, and `place_imports` puts them there.
- **From a MIDI file,** tempo and time signatures move to the source's tempo map, and a track with nothing else is dropped. A single-track (format 0) file is split into a track for each channel, plus a meta track if needed.
- **Out:** `build_exports` makes MIDI files from the workspace and `ExportOptions`. `save_exports` writes them. Dragging out uses the same files, written to a temp folder.
- **Trims, ranges, mutes and export channels apply only on the way out.** The events in the workspace never change.

### Data model

`Workspace` holds sources, tracks, ranges and one tempo map. `Event` is in `core/events.py`, `Range` in `core/ranges.py`, `TempoMap` in `core/timing.py`, and the rest in `core/document.py`.

| Type | What it is |
|---|---|
| `Source` | Where an import came from: name, path, format, resolution, length, warnings, its own tempo map, whether that's all it held, and where it was dropped. Never changes. |
| `Track` | A name, clips, colour, mute, solo, export channel and shown controller. For a chord track, also the tag, the export choice and its old place |
| `Clip` | A list of events and a length, with a position (`offset`), two trims, a mute and its source |
| `Event` | An exact time, the original MIDI message, and its order among events at the same time |
| `Range` | A start, an end, a name, a lock, and the ids of the tracks it leaves out |
| `TempoMap` | Tempo and time signature changes. Also does bars, beats and snapping. |

Time is an exact fraction of a quarter note, never ticks or seconds. Ticks are worked out at export.

**Easy to get wrong:**

- `Clip.offset` is where the full clip starts; `Clip.start` is its visible start. Methods with an `offset` argument, such as `move_clip_live` and `duplicate_clip`, mean the **visible** start.
- `Track.source_id` is only where the track began. Clips move, so use `Clip.source_id` or `Track.source_ids()`.
- `Range.excluded` lists the tracks left out, so a track it doesn't know is included.
- After changing a track's clips, call `refresh_channels`.
- Rows can differ in height. Use `Timeline.row_y`, `row_h`, `lane_top` and `lane_at`, never `i * lane_h`. The track panel follows the timeline's `rowsChanged` signal.
- Widgets change the workspace only through `Controller`. Most of its methods add the undo step. `add_range`, `update_range` and the `_live` methods don't: the caller calls `checkpoint()` first.
- A new reader is one entry in `READERS`. Open, drops and mirror mode then all use it.

### The saved session

- `core/session.py` reads, checks and writes the file. `ui/session.py` decides when, and `main.py` starts it. A `MainWindow` on its own saves nothing.
- It saves on quit. While you work, it saves changes at most every two minutes, once you have been idle for 15 seconds with no drag or dialog open.
- Quitting during a drag, during the restore at start-up, or while opened files are still queued waits until that ends, then saves and closes. Anything new that mustn't be interrupted goes in `close_blocked` in `ui/session.py`.
- `SCHEMA_VERSION` decides whether a file can be read, not the app version. Older versions are upgraded in memory, and the file changes at the next save. A file that can't be read is set aside until a clean quit or the next start, and the app starts empty.
- **Changing a saved field:** update `RECORDS`, the checks and the tests together. Sessions are a convenience, with no guarantees between versions. An older one should open if that's easy, or else the app starts empty and says so.
- Saving runs on another thread and shares event lists, sources and tempo maps with the live workspace. Replace them; never change them.
- The session must hold all the music. Original files may be gone, so a reader can't leave anything to fetch later.
- Uninstalling on Windows leaves the session, on purpose, so reinstalling restores it.
- Files are in Qt's `AppLocalDataLocation`: `session.json`, `session.running` (there while the app runs, and after a crash), `instance.lock`, `session-rejected-<id>.json` and `mirror-log.txt`. Tests must use temp folders instead.

### Mirror mode

- `ui/mirror.py` watches the file and reads it; the top of the file explains how. It checks the file on a timer because Cubase replaces the file when it saves and Reason writes into it ([Cubase](investigation/formats/CUBASE_FILE_FORMAT.md#5-how-cubase-writes-the-file-on-save), [Reason](investigation/formats/REASON_FILE_FORMAT.md#6-how-reason-writes-the-file-on-save)). `core/mirror.py` decides what survives a save.
- Reading runs on another thread. `MirrorWatcher.poll` applies the result on the main thread. It drops a result that a newer save has overtaken, and skips a save that left the file's contents the same.
- Every editing method must call `Controller._blocked` first. `checkpoint`, undo and redo do nothing while mirroring.
- The controller remembers each track's mute and solo, and whether it was the project's chord track, as the file last saved them. That is how it tells the user's changes from the file's.
- Chord tracks are paired first, with the file's tracks that could be chord tracks. Otherwise a notes track and a chord track of one name could swap, and their settings with them.
- `mirror-log.txt` records every change seen, every read and every failure. `start_mirror` writes it only when given a `log_path`.
- `theme.apply(app, mirror=True)` tints the whole app, so a test that uses it must put the normal colours back.

## Terms

| Word | Meaning |
|---|---|
| **Workspace** | Everything held in the window now |
| **Session** | The saved copy of the workspace, with view and export settings. Some labels say "session" for the workspace. |
| **Project** | A DAW's own saved file. The app has none of its own. |
| **Source** | One imported file or drop |
| **Lane** | A track's row on the timeline. Also the strip under it that shows a controller. In Reason, part of a track. |
| **Visible start, visible end** | A clip's edges after trimming |
| **Full extent** | The whole clip, ignoring trims |
| **Trim** | Moving a clip's edge. **Trim silence** is separate: an export setting, `ExportOptions.trim`. |
| **Butt** | Move a clip back or forward to meet the one before it |
| **Audible tracks** | The tracks mute and solo leave on: `Workspace.global_tracks()` |
| **Include, exclude** | Whether a range exports a track: the checkbox in its lane |
| **Locked range** | Keeps its own track choices. An unlocked range follows mute and solo. |
| **Whole, keep positions, rebase, separate** | The export modes. In code: `WHOLE`, `PRESERVE`, `REBASE`, `SEPARATE`. |
| **Meta track** | Has text, markers or SysEx but no notes or controllers. In code: `auxiliary`. |
| **Chord track** | A track of chord names, tagged as one. In code: `is_chords`. |
| **Block chords** | A chord track's chords as notes, all sounding together |
| **X** | The name for no chord, as in Cubase |
| **Conductor track** | The first track of a MIDI file, holding tempo and time signatures. Not shown if that's all it holds. Every export writes one. |
| **Song title** | The song name at the end of a file's track names, as in "Drums - My Song" |
| **Follow view** | A track shows the toolbar's controller, not its own |

**Retired words:**

| Old | Now |
|---|---|
| Track toggle, enabled or disabled track | Mute and solo. The old words remain in code comments, test names and two messages. A track **disabled in Cubase** is different and current. |
| Range toggle | The range's track checkbox |
| Disabled clip | Muted clip |
| Drag-in, drag-out | "From X into MIDI Interchange", "from MIDI Interchange into X". Code and some documents still use "drag-out". |

## Reasons worth keeping

Many reasons are in the code, at the top of `placement.py`, `names.py`, `export_smf.py`, `import_smf.py`, `events.py`, `timing.py` and `ui/mirror.py`. These aren't there, or are easy to miss.

**Moving MIDI between apps**

- **Plain files work almost everywhere.** No app tested needed more than a dragged file, so file promises were never built. A drop with nothing usable lists the formats it was offered.
- **Tested by hand, on macOS only:** from Cubase 16, Scaler 3 and Staccato.ai into MIDI Interchange; from MIDI Interchange into Cubase 16, Reason 14, Logic Pro, Scaler 3 and Staccato.ai. Reason and RapidComposer can't drag MIDI out, but both can export (owner, 2026-12-12). Details are in the [findings](investigation/INTEROP_FINDINGS.md).
- **Where you drop matters** because a dragged clip carries no position: a Cubase part at bar 9 arrives at bar 1. Cubase also drags out one part at a time, so a track is often put together drop by drop.
- **Names must match, ignoring only case, spacing and a known song title.** Ignoring any ending after " - " was rejected, because "Lead - Verse" would join "Lead - Chorus". The cost is that names Reason has shortened don't match.
- **Empty tracks are left out** (owner, 2026-12-30 and 2026-12-31), by one rule for every export. Two parts of it aren't obvious:
  - **Settings exactly at a range's start don't count,** because many files open each track with a program change, and a range from bar 1 would keep them all. Opening settings slightly later do keep the track: one in the orchestral Cubase sample has them half a beat in.
  - **An instrument name or MIDI port never counts,** because Reason writes both on every track. A device name, channel prefix or copyright text still does; no sample has a track with only those.
- **Separate files may not line up again with End to End,** which goes by track position, now that each leaves out its own empty tracks. The owner accepted that.
- **Export channel** exists because clips keep their own channels, and Reason splits a track with several channels into one track for each.

**Reading projects**

- **The DAW's own MIDI export of the same project is the reference.** The app does what it does unless there's a compelling reason not to. So notes muted in Cubase's editors are left out, and its track transpose is applied. What the app can't read is reported, never invented.
- **Import what the DAW would play.** Tracks disabled in Cubase are left out, because nothing on them can sound, and so are inactive track versions. Muted tracks come in muted. Tracks that are only hidden come in as normal.
- **Don't repair or remove duplicates from what a DAW wrote.** Most of the differences found in Cubase's DAWproject files were already in the files.
- **Notes are cut at clip edges,** though Cubase lets some ring past the end of a part. Changing that is [deferred](ROADMAP.md#later-after-more-real-world-use), as it affects trims, loops and ranges.
- **A Cubase cycle marker comes in as two markers:** its name at the start, and the name followed by a bar (`Intro |`) at the end, so the range isn't lost. The second is left out if another marker or range on the same marker track starts there.
- **Each Cubase marker track comes in as its own track,** under its own name.
- **Cubase's chord track comes in as a chord track,** and its scales as a text track, "<name> (scales)". Only the scales keep the chord track's mute: Cubase projects often keep it muted, and it would be left out of exports. The last chord's clip lasts to the end of the song, or one bar. A muted chord comes in as X, no chord. The names are made from the chord as stored (its type, even where Cubase left out one of its notes, plus any added ones), not copied from Cubase, and are spelled out where a short one would be misread: C with a ♯9 is `Cadd#9`, where Cubase writes "C#9". A chord with a note its name can't show keeps the basic name, and Source Info says so. Cubase's own MIDI export leaves the chord track out.
- **Reason clips come in as Reason plays them,** not as trimmed copies of the whole clip. Trimming a clip here cuts its notes at the edge, but a Reason clip's own end doesn't. The cost is that hidden notes and loops can't be brought back.
- **Reason's mixer isn't read,** only its clip, lane and track mutes. A Reason track plays a device in the rack and doesn't own a mixer channel, so there is no sure match between the two.
- **Some DAWproject files are refused** rather than imported wrongly: those with tempo ramps, whose timing would drift, and those with a disabled clip inside another clip, whose mute would be lost. Only files exported by Cubase have been tested.
- **Cubase's bar offset is recorded but not applied,** because Cubase's MIDI export doesn't apply it either.
- **Songs from Reason 12 and earlier are refused,** with a request to re-save them. They are encrypted, and we don't try to break that. The exception is 12.6: the one song we have isn't encrypted, but it is refused too ([format notes](investigation/formats/REASON_FILE_FORMAT.md#1-overview-and-versions)).

**Chord tracks**

- **Chords are ordinary clips,** so moving, trimming and splitting work as everywhere else. An earlier build patched each edit separately and failed in use. Two rules replaced the patches, each in one place: what sounds when, and does it fit. The other ideas were a lane you can't edit and a one-off "make block chords from this track", which both lose moving and trimming, and a special chord editor, which is much bigger.
- **Clips can't overlap** (owner, 2026-12-12), because both clips' names and notes would go out on top of each other.
- **Names go out as markers,** because Cubase makes a marker track of them and ignores text events. Reason ignores both, so it needs block chords.
- **An X is written where chords stop,** or the last name would seem to go on in the other app while the notes are silent.
- **The voicing is close,** with ninths, elevenths and thirteenths inside the octave, so that the notes are always the chord's own. Cubase's own notes for such chords often leave one out or play another ([findings](investigation/INTEROP_FINDINGS.md#chord-names-and-chords-tested-by-hand-2026-12-06-to-2026-12-26)).
- **Symbols go out as plain letters,** because Cubase would very likely garble them.
- **A dropped file whose chords would overlap** puts them on a new chord track, and its other tracks join theirs as usual. The owner finds this messy, and chose it for now (2026-12-26). Their other idea was to refuse that position for the whole file.
- **Mirror mode matters most here.** The owner expects chord tracks to be most useful while mirroring (2026-12-27).
- **Turning a mirrored chord track off lasts,** by the owner's choice (2026-12-28), after trying it with the tag coming back at every save.

**The app itself**

- **The timeline comes first.** It is where the work happens, so keep it fast, and keep dialogs and set-up steps few.
- **Simplify CC data** is off after a restart because it changes the data.
- **Sounds are kept inside the lyric,** not on a track of their own, because they belong to the word and must always follow it. Brackets are the form Cubase 16 reads, though it shows them in the lyric too; it ignored sounds in a separate text event beside the lyric. **Omnivocal lyrics** is off after a restart, so a forgotten tick doesn't put brackets into another app's lyrics.
- **A held word's sounds are shared between its notes,** because a MIDI file can't say that a word is held, and without help Cubase starts the next one early. A hyphen on the later note works only for a whole word without brackets. After a word with brackets, Cubase sings the hyphen as an "uh" (owner's tests, 2026-12-14). Sharing the sounds was the closest to the original of the forms tried.
- **Text read from a project is written as Windows-1252,** as Cubase does, because Cubase misreads UTF-8. This covers lyrics, markers and track names. A word that doesn't fit, such as 歌, is written as UTF-8 so it isn't lost. A name edited in the app is written as UTF-8. Text in any MIDI file that isn't UTF-8 is shown as Windows-1252, and its bytes still go out as they came. The cost is that a capital accented letter just before a curly apostrophe ("CAFÉ’S") shows wrongly, because those two bytes are also valid UTF-8; it exports correctly.
- **The controller strip goes under a track's lane** and makes its row taller. It was once cut out of the lane itself. Short lanes had no room for it and always drew the line over the notes, so the button that switches between the two looked dead.
- **The file name line on a track header is hidden in rows under 45 pixels,** with the controller box beside it. There isn't room for it, and it would cover the dots on the colour box. The drag-out arrow moves up beside ✕ in those rows; in taller ones it stays on the second row, so the name keeps its space.
- **A track is picked on purpose,** so exporting one alone ignores its mute and any solo. Its drag and **Save This Track** always give all of it, so what you get doesn't depend on a setting elsewhere; its ranges have their own menu item.
- **A mirrored save is applied even while a track's menu is open,** and the menu stays open. So the menu belongs to the window, not the header, which the save can remove.
- **Shortcut hints must suit both platforms:** ⌘ and ⌥ on macOS, Ctrl and Alt on Windows, or name both.
- **The Windows installer doesn't take over MIDI files.** It only adds the app to **Open with**.

## Upkeep

A feature isn't finished until this file is updated, on the same branch. That includes its row in **Features**, every operation it changes, and anything it adds to or removes from **Not in the app**.
