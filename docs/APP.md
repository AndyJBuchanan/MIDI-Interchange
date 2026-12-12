# How the app behaves

What each operation does now. Checked on 2026-12-12 by reading the code and running it headless, not by hand or in a DAW. Use it when planning: go down the operations and ask what each one does to the new thing.

If this file and the code disagree, the code shows what happens and the owner decides what should. Report the difference.

## Operations

Two things hold throughout:

- **Nothing is linked.** A clip edit changes one clip. Clips from the same file, including a separate track of lyrics or markers, stay where they are.
- **Everything in a clip travels with it:** notes, controllers, lyrics and markers.

### Clips

| Operation | Clip | Track | Ranges |
|---|---|---|---|
| **Move** in time | Its visible start snaps (Shift: no snap) and can't go before bar 1. Overlaps are allowed; nothing is pushed or replaced. | No change | Stay put, so a clip can move into or out of one |
| **Copy** (drag), **Duplicate** (menu) | A new clip sharing the same events, with the same trims and mute. Duplicate goes at the original's visible end, even on top of the next clip. | A copy dragged elsewhere: as for a move there | No change |
| **Trim** | Hides, never deletes. Notes are cut at the edge. Controller, program and similar values set earlier are repeated at the new start. Text outside is hidden and doesn't export. | No change | No change |
| **Split** | Two clips sharing the same events, each trimmed to its part, both keeping the mute. A note across the cut exports as two notes, and controller values repeat at the cut. | No change | No change |
| **Butt** | Starts at the latest end among clips that start before it on the track, so it can move later as well as earlier. Later clips don't follow. | No change | No change |
| **Restore full clip** | Both edges go back to the full length; the contents don't shift. It can overlap its neighbours: a restored half of a split repeats the other half. It can start before bar 1, and a whole export then squeezes the early events onto bar 1. | No change | No change |
| **Mute clip** | Nothing in it exports, in any mode. It still counts towards a whole export's length, and its markers still show in the marker row. | Still exports, empty, if all its clips are muted | Applies in locked ranges too |
| **Delete clip** | Menu only: the Delete key deletes the selected range. | Goes when its last clip goes, with its settings | Stay |
| **Move to another track** | Keeps trims, mute and name. The menu keeps its time; a drag can change it (Shift keeps it). | The clip now follows the target's mute, solo and export channel. An emptied track is removed. | The target's place in each range applies |
| **Move to New Track** | As above | Takes the old track's name only. Colour, export channel and mute are new, and it joins any solo. **Known fault:** for a track's only clip, it looks as if nothing happened, but these settings are reset. | Included in every range, locked ones too, even where the old track was left out |

### Tracks and workspace

| Operation | Clips | Tracks | Ranges |
|---|---|---|---|
| **Mute, solo** (track) | No change | Any solo overrides all mutes, which are kept underneath. Muting a soloed track ends its solo. | Unlocked ranges follow; locked ones don't |
| **Merge tracks** | All move across, keeping times, trims and mutes. Overlaps stay. | The target keeps its settings; the other track and its settings go | The target's place applies |
| **Remove track** | Go with it | Settings go too | Stay |
| **Reorder** | No change | Changes export order, and which of several same-named tracks a drop joins | No change |
| **Rename, colour, export channel** | Clip labels keep the old name | The name exports. An export channel puts all the track's channels on one, in exports only. | No change |
| **Drop or import** | Each track from a MIDI file holds one clip; project files can give several. On a matching track, a clip with exactly the same visible start and end is replaced, and its mute is lost. | Dropped on a track: joins tracks with matching names, which keep their settings. Otherwise, and with **Open**, new tracks. Several files can be laid end to end, which ignores names. New tracks are unmuted and join any solo, but project files bring their own mute and solo, so an imported solo silences the rest. | New tracks join every range; unlocked ones then follow mute and solo |
| **Choose a tempo map** | Keep their beat positions, so their time in seconds changes | No change | Keep their beat positions |
| **New** | Cleared | Cleared | Cleared. Export settings stay. |

There is one tempo map. The first file that has one sets it; later files' maps are kept but not used until chosen. It stays after that file's clips are deleted.

### Ranges

| Operation | What it does |
|---|---|
| **Add** | Starts with the audible tracks. Switches **Whole workspace** to **rebase & concatenate**, and undo doesn't switch it back. |
| **Move, resize, rename, delete** | Never changes clips. Ranges can overlap and share names. |
| **Lock** | The range keeps its own track choices, whatever is muted or soloed. **Include All** and **Exclude All** also lock it. |
| **Unlock** | Drops those choices and follows mute and solo again. |

### Export, mirror, undo, save

| Operation | What it does |
|---|---|
| **Export whole** | The audible tracks, in order. Untrimmed clips' events are written unchanged. A track's clips become one MIDI track, so clip names and edges, colours and ranges are lost. With no ranges, every export is whole. |
| **Export ranges** | Each range uses its own tracks. Notes are cut at its edges, and values set earlier on the track, even in an earlier clip, are repeated at its start. **Keep positions** merges overlapping ranges; **rebase** joins ranges in the order they were made; **separate** writes a file each. **Known fault:** included tracks with nothing in the range are written too, empty. |
| **Save This Track** | Ignores mute and solo in a whole export. In a range export the range must include the track. |
| **Trim silence** | Only notes and lyrics count as content. Text outside it is dropped, and so is a lyric exactly at its end. |
| **Drag out** | The same files as **Save MIDI**. A range's arrow gives that range alone from bar 1, whatever the mode. Single clips and tracks can't be dragged out. Nothing in the workspace changes. |
| **Mirror mode** | Starting replaces the workspace and clears undo. Clip, track, import and tempo map edits are refused. Ranges, mute and solo can be changed, without undo. Each save of the file replaces every clip and the tempo map. Tracks matched by name keep their id, colour, export channel, shown controller, and any mute or solo changed in the app. Ranges stay at the same times; new tracks join them all. |
| **Undo** | Covers clips, tracks, ranges, sources, the tempo map and the selected range. Not export settings, snap or view. One step per drag. **Known fault:** clicking a clip or range edge without moving it adds an empty step. |
| **Save and reopen** | There is no workspace file to save. The session is saved when idle and on quit: all that undo covers, plus snap, view and export settings, except **Simplify controller data** (deliberate). Undo history and mirror mode aren't kept. |

## Rules these rely on

Functions are in `core/` unless marked. "Part" means the test covers only what is stated.

| Rule | Owner | Test |
|---|---|---|
| Event lists are shared between copies and undo steps, so never change one in place | `document.py` docstring | Part, split only: `test_split_preserves_source_and_outer_trims` |
| Place clips with `set_start`, so trims travel | `Clip.set_start` | `test_move_keeps_trim_and_positions_the_visible_start` |
| A clip edit changes only that clip | `Workspace.move_clip_to_track`, `trim_clip` | Part, split halves: `test_split_halves_move_restore_copy_delete_independently` |
| Overlapping clips all stay and all export (except a drop's exact match, above) | `Track.overlaps` (shows them) | `test_same_pitch_overlap_keeps_every_note_and_no_stuck_notes` |
| Empty tracks are removed after an edit | `Workspace.remove_empty_tracks` | `test_move_clip_to_other_track_then_empty_track_removed` |
| New tracks are audible and join every range | `Workspace._add_track` | `test_new_tracks_always_on_without_inheriting_source_mute` |
| A moved clip takes the target track's settings | `Workspace.move_clip_to_track` | Part, export channel: `test_destination_track_controls_moved_copied_clips_and_new_tracks_default` |
| Mute and solo decide the audible tracks in one place | `Workspace.global_tracks` | `test_solo_preserves_mute_and_muting_cancels_solo` |
| Unlocked ranges follow them; locked ranges don't | `Workspace.sync_ranges` | `test_follow_lock_unlock_and_atomic_undo` |
| Muted clips export nothing | `export_smf._whole`, `_extract_clips` | `test_muted_clip_excluded_from_every_export` |
| Range edges and clip trims cut by the same rules | `export_smf.py` docstring | `test_boundary_clipping_rebase`, `test_ranges_apply_clip_trims` |
| Exporting changes nothing | `export_smf.build_exports` | Part, whole export's events: `test_export_does_not_mutate_workspace` |
| The drop preview and the drop use one plan | `placement.plan_drop` and docstring | `test_multi_track_drop_on_matching_track_matches_every_track_by_name`, `test_exact_overlap_replaces_existing_clip` |
| Tempo maps are never merged | `Workspace.add_import` | `test_tempo_conflict_reported_not_merged` |
| The tempo map outlives its file's clips | `Workspace.prune_sources` | No test |
| Undo swaps in new track, clip and range objects, so hold ids | `Workspace.restore` | No test |
| A new model field needs a session version decision | `session.RECORDS`, `SCHEMA_VERSION` | `test_explicit_schema_covers_all_persisted_model_fields` |
| A new workspace field must also be handled by New and mirror mode | `Workspace.clear`, `mirror.carry_over` | No test |
| Editing methods refuse while mirroring | `Controller._blocked` (`ui/`) | `test_every_editing_method_is_refused_and_changes_nothing`; new methods must be added to its list |
| What survives a mirrored save | `mirror.carry_over` docstring | `test_a_matched_track_keeps_its_id_colour_channel_override_and_mute` |
