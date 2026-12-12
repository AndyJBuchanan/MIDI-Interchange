# Feature: chord track

Status: **needs planning again before any build** (2026-12-12). The owner accepted this plan on 2026-12-06. It was built on `feature/chord-track`, and that branch was abandoned on 2026-12-12. The feature stays on the roadmap for 0.6.0. Don't merge the old branch or build on it. A new build needs a new branch with a different name.

**Read [What the first build taught us](#what-the-first-build-taught-us-2026-12-12) first.** The rest of the plan has been corrected where the owner has since decided something. The design itself is open again.

This extends and supersedes the earlier [Cubase chord track plan](../0.4.0/cubase-chord-track.md), which keeps the investigation notes (what is known about `MChordEvent`, the fixture list). Where the two differ, this one rules.

## What the first build taught us (2026-12-12)

The full record is `TOMBSTONE.md` on the old branch: `git show 8081677:TOMBSTONE.md`. Other files named below as "old branch" can be read the same way.

### The question to settle first

**Should chords be ordinary clips at all?** This plan never asked. It covers tagging, voicing and look, but not what moving, trimming, splitting, merging, copying or overlapping does to a chord. The first build put chords on an ordinary track with ordinary clips plus a "chord track" flag, so every clip edit applied to them, and most needed a different rule. The rules were found one at a time in testing, and each fix needed another.

Other ways, suggested but not agreed:
- A read-only chord lane.
- A one-off "make block chords from this track", giving an ordinary note track.
- A special chord editor (the owner leaned this way on 2026-12-09).

Before any design is agreed, go through every operation in [APP.md](../../APP.md) and write down what it does to a chord. If most answers are "refuse it", the model is wrong. That table isn't done yet.

### What happened to each edit

This is evidence for the new plan, not a set of rules to copy. Some of these rules were agreed at the time, but for the old model.

| Edit | What went wrong, or what was found |
|---|---|
| **Merge, move or drop notes onto a chord track** | In block-chord mode the notes vanished from the export without a warning. The fix was to refuse anything that isn't chords. |
| **Drop a file with a track of the same name** | It joined the chord track by name. It should only join if it passes the 75% rule itself. |
| **Overlap** (move, copy, duplicate, drop, merge, restore) | Only one chord can be in force at a time, so overlap has no meaning. Both chords sounded, and both sets of names were exported. The fix was to refuse overlaps; touching was allowed. |
| **Trim the left edge** | The chord sounding at the new edge was lost until the next name. It has to stay (owner). |
| **Trim or extend next to another clip** | Dragging the edge past a neighbour sent it back to where it started. It should stop at the neighbour. Never fixed. |
| **Split in the middle of a chord** | The right half lost that chord from the block chords, though its name still exported. Reproduced on 2026-12-12 at `2b8f5db`. The left-trim fix in `490549a` cures it. The owner's report of lost chords may cover more than this. |
| **Drag across other lanes** | A refused clip was left on the last lane it crossed, not the one it came from. A refused copy-drag left a copy behind. |
| **Move to New Track** | First refused, then allowed as a new chord track with the same export choice. For a track's only clip it looked as if nothing happened. |
| **Export a range** | The chord already in force at the range start was missing from the names, so they didn't match the block chords. |

The owner's last report was that resizing, moving and trimming "breaks all over the place". Only the faults above were reproduced, so don't assume they are all of it.

### What worked

The owner tested these and they passed: tagging with the 75% rule, sorting to the top and back, the violet look, the three export choices, block chords in Cubase and Reason, saved sessions, mirror mode, and reading Cubase's chord track. The parser and voicing (`core/chords.py`) and the Cubase decoding can be used again.

### Facts about the DAWs (owner's testing)

- **Reason** ignores markers and text events in imported MIDI. Only block chords get through.
- **Cubase** turns marker events into a marker track, and ignores text events completely.
- **Cubase doesn't turn a Cdim's notes back into a chord**, even its own. That isn't a fault in our block chords.
- **Cubase's chord names don't always match its notes.** Its "C9" is stored and played as Cadd9. Trust the stored notes.
- **Cubase's voicing can't be copied.** It depends on the previous chord.
- **Chords dragged onto a MIDI track in Cubase** get Cubase's own sharps and flats. Compare names with the chord track itself.

### Reading Cubase's chord track

The decoding is done. The byte layout is in section 4.12 of `docs/investigation/formats/CUBASE_FILE_FORMAT.md` on the old branch, and needs bringing across: this branch's copy still has the early guesses. The code is in `core/cpr_format.py` and `core/import_cubase.py` at `490549a`.

- **Use that section for byte positions, not the old branch's plan or build brief.** Both give the wrong position for the slash bass and for the scale's root.
- **The spelling is stored per chord**, separately from its notes, so Eb and D# can be told apart.
- **The last chord needs a length.** Cubase's chord track has no end. The first version ended at the last chord's start, so that chord made no notes. It now lasts to the end of the song, or one bar if nothing runs later. The test missed this because its project ended in "X". Tests need a project that ends in a sounding chord.
- **Names must be plain ASCII.** The app's MIDI text writer can't write `♭`.
- **A chord shape with no known name** is skipped and counted in a warning, never guessed. But one chord whose data is malformed makes the whole project import fail.
- **A project with only a chord track must still import.** The reader counted only tracks with notes or a Markers track (owner agreed the change, 2026-12-09). The edge case has no test.
- **Mirror mode's message** says "no importable tracks" for such a project, even though the tracks are there. Never fixed.
- **Real projects:** GA has 19 chords, Ditty 42, Beat003vs 45, vocalfun001 10 and BBCSO 4. The chord track is muted in all but GA (owner confirmed).
- **Bar numbers:** the `c34` projects have a bar offset, so Cubase's bar N is the app's bar N+1.

### How to build and test it next time

- **Give the owner a rough version to use freely, early**, before rules and checklists are written around it. At the end, 1,422 tests passed and the feature still failed in use: the tests and the checklist came from the same plan, so they shared its mistakes.
- **Keep it to one thing.** The colour box menu and the empty tracks in range exports each get their own branch (owner, 2026-12-12). If the menu is done first, the chord actions go on it.
- **Don't build the next part on one the owner hasn't tested.**
- **Saved sessions:** the old branch saved sessions as version 7, which the release branch can't read. If the new build also uses version 7 with different fields, sessions from the old branch need thinking about.

## Why

Chords are useful MIDI material that most DAWs keep outside their MIDI parts: Cubase's chord track, or a marker track of chord names. To move them between apps, a chord track needs to leave the palette as real notes, as block chords, that any DAW can play or edit.

## Behaviour (agreed 2026-12-06)

### What a chord track is

- A track holding chord names as marker or text events, carrying the role `chords`.
- **Normally it comes from text/marker events and goes out as marker events.** Marker events are the default export mode.
- **Two ways to get one:**
  1. **Tag a track.** Any track holding marker or text events, from any source, can be tagged from its header menu. **It may only be tagged if at least 75% of its events parse as chord names.** "X" (no chord) counts as parsable. Checked once, at tagging, not on later edits. A refusal says how many events parsed ("Only 12 of 40 events are chord names").
  2. **The Cubase `.cpr` reader** creates it already tagged from the project's chord track.
- A track that can't be tagged has the menu item greyed out, with the reason as its tooltip (owner, 2026-12-06).
- Names that don't parse (the up-to-25%) are skipped in block-chord output, with a count in the status bar. The chord before one keeps sounding through it (owner, 2026-12-06).

### Export mode, per track

- **Marker events** (default): the chord names are **always written as markers**, even if they arrived as text, because Cubase ignores text (owner, 2026-12-12). The track in the app isn't changed. This replaces "as it arrived".
- **Block chords:** each chord is written as notes held from its start until the next chord. The last chord lasts to the end of its clip or range. "X" and gaps are silence.
- **Both** (owner, 2026-12-06: always wanted): the marker events, then a note track beside them named "<name> (notes)". The different name stops a re-import pairing it with the chord track.
- **At a range start**, the chord already in force is written there, as a marker too, so the names match the block chords (owner, 2026-12-06). "X" counts as a chord here. Other text, such as a section name, isn't carried.
- **Voicing:** one fixed rule, no options. Close position from the root, with the root between F#2 and F3 and tensions added above. **Every chord also has one bass note below the root**: the root an octave down, or the slash note. C3 is MIDI note 60, as in Cubase and Reason.
- **Channel and velocity** (assumed): the track's export channel, a fixed velocity of 80.
- Applies to whole-workspace export, range export and per-range drag-out.

### What the workspace shows

- **Marker mode:** chord boxes on the lane, with names.
- **Block-chord mode, and Both:** the lane **renders the block-chord notes as a preview**, like a MIDI lane, with the chord name as a small label above each chord. What you see is what exports. The notes are generated from the names (assumed: not stored as clips), so renaming a chord updates them.
- **No header row.** Chord events no longer appear in the normal marker row once the track is tagged; they show only on the chord track's lane. Untagging puts them back in the marker row.
- Muting or soloing the chord track affects its export like any track.

### Ordering

- **Tagged chord tracks are always sorted to the top of the track list**, in the window and in exports and drags. The user can't move any other track above them.
- **Untagging snaps the track back to its usual position.** The ordering is soft: the track's original position is remembered, and nothing about the underlying order changes.
- Several chord tracks are allowed. They keep their relative order at the top (assumed: they can be reordered among themselves).
- **Mirror mode:** tracks are matched by name, so reordering doesn't break re-imports. Because the sort is display and export only, a re-imported file with the same structure still matches in place.

### Look

- **A fixed violet accent** for the track's header, lane and boxes, so a chord track is visibly special. The colour picker is disabled for it. Violet is deliberate: mirror mode already uses cyan. The header also carries a small "CHORDS" tag, so the cue never relies on colour alone. The exact violet, and its contrast on the dark theme, is set in `theme.py` and checked at build time.

### Mirror mode

- Tagging, untagging and the export-mode choice **work while mirroring**, like the controller display. They are carried across re-imports on the matched track, as colour and channel are.
- A Cubase-read chord track is tagged automatically on every re-import.

## Defaults I'm assuming (not yet discussed)

- Block chords come out on the track's export channel at velocity 80.
- The block-chord preview is generated from the names, not stored.
- Chord tracks can be reordered among themselves.
- No "convert to a real MIDI track" action, and no chord editing: both are on the roadmap as enhancements.
- The tag action is built so it can later move from the track menu to the colour pop-up (see the roadmap's track-menu item).
- Cubase scale events come in as a separate, untagged text track named "<name> (scales)", which follows the chord track's mute (owner, 2026-12-07). This replaces leaving them out.
- **Parsing is not limited to Cubase's spelling.** It accepts the common notations people use in markers and text, for example: `Cmaj7`, `CM7`, `C△7`; `Cm`, `Cmin`, `C-`, `Cm7`, `C-7`; `C7`, `C9`, `C13`, `C6`, `Cadd9`; `Cdim`, `C°`, `Cm7b5`, `Cø`; `Caug`, `C+`; `Csus`, `Csus2`, `Csus4`, `C7sus4`; alterations such as `C7b9` and `C7#11`; slash chords `C/E`; `♯` and `♭` as well as `#` and `b`; `X` and `N.C.` for no chord. Case of the note letter is accepted. The exact set is fixed by unit tests in the build, and unknown text is skipped, not guessed.

## Decisions (2026-12-06)

- **Stored role field** (`Track.role = 'chords'`, session version 6 to 7, as `source_transpose` was done), not recognition by name. Agreed.
- **Cubase fixtures:** the owner will make c34, c34s and c34m. Part A can be built first.

- **Tag rule:** only a track whose events are all markers or text can be tagged. Agreed.

## Later (roadmap)

- Parsing clip names into chord tracks, probably with chord track editing.
- Voicing options, at least open and closed.

## Steps

These are the steps of the first build, kept for reference. They need rewriting once the design is agreed.

Part A (no Cubase decoding needed):

1. Chord-name parser, 75% check and voicing, with unit tests.
2. `Track.role`, remembered original position, session schema 7, "Chord track" tag in the track header menu.
3. Sort to top in the window and in export, and the rule that nothing can be placed above; marker row excludes tagged tracks.
4. Block-chord rendering in export, range export and per-range drag-out, with regression tests.
5. Lane drawing: chord boxes and the block-chord preview, violet accent and tag.
6. Mirror: role survives a re-import; allowed while mirroring.

Part B (needs fixtures):

7. Decode `ChordData` from the Cubase fixtures. **Done** (see [Reading Cubase's chord track](#reading-cubases-chord-track)). Names follow the stored notes, not Cubase's own name.
8. Cubase reader builds the tagged track; remove the "not imported" warning.
9. Docs, README, checklist section.

## Fixtures for Part B

**All of them exist, but only on the old branch**, in `samples/project-cubase-phases/Tier 4/Cubase 16/`, each with a screenshot. They need bringing across. As well as the four below there are c34r (all 12 roots), c34b (slash chords), c34t (more chord types) and c34c (scales). Cubase's own block chords for c34r, c34b and c34t are in `samples/project-cubase-phases/DTracks/`, and MIDI test files are in `samples/chord-track/`.

All saved from Cubase 16, each with a screenshot of the chord track:

1. **c34:** a chord track only (it also holds two scale events, found when decoding it), one bar per chord, in this order:
   1. C
   2. Cm
   3. C7
   4. Cmaj7
   5. Cm7
   6. Cm7b5
   7. Cdim
   8. Caug
   9. Csus4
   10. C/E
   11. C#m
   12. C#m again: Dbm was intended, but Cubase's auto-set scale didn't offer Db, so it was entered as C#m (owner, 2026-12-06)
   13. X (no chord)
2. **c34s:** c34 plus two scale events: C Major at the start, A Minor at bar 6 as Cubase shows it. The owner's default project starts one bar early, so that is bar 7 absolute, counting from bar 1 of the exported file (owner, 2026-12-06).
3. **c34m:** c34 with the chord track muted.

**Fixtures ready (owner, 2026-12-06):** c34, c34s and c34m.

4. **c34f (enharmonic spelling), done (owner, 2026-12-06):** Cubase can't set a flat scale (a long-documented enharmonic limitation, owner's research), and in practice the scale was ignored for spelling. The owner forced each chord's spelling in Cubase's info line. The track holds Eb, Ab, D#, G#, X, with scale events C Major at the start and B Major during bar 2 (the screenshot `c34f.png` shows it).
   - **What it means for the reader:** spelling looks like a per-chord property, not derived from the scale. **Confirmed 2026-12-08:** it is stored per chord in `ChordData`.
   - Block chords play the same notes either way.

Ditty, GA and Beat003vs are real-world checks.
