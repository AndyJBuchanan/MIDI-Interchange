# Feature: chord track

Status (corrected 2026-12-09): **plan accepted by the owner** (2026-12-06); **Part B agreed as a whole by the owner (2026-12-09)**. For 0.6.0, on branch `feature/chord-track` (from `release/0.6.0`). Parts A, B and C are built and committed. Part A is owner-tested (checklist 8w), Part B is partly tested (8x), **Part C has not been manually tested (8y)**. The Part B build brief is [chord-track-part-b-build-brief.md](chord-track-part-b-build-brief.md). Open: marker or text events for imported Cubase chords (8x group 7), and the Cdim re-import question (8x group 4).

This extends and supersedes the earlier [Cubase chord track plan](../0.4.0/cubase-chord-track.md), which keeps the investigation notes (what is known about `MChordEvent`, the fixture list). Where the two differ, this one rules.

## Why

Chords are useful MIDI material that most DAWs keep outside their MIDI parts: Cubase's chord track, or a marker track of chord names. To move them between apps, a chord track needs to leave the palette as real notes, as block chords, that any DAW can play or edit.

## Behaviour (agreed 2026-12-06)

### What a chord track is

- A track holding chord names as marker or text events, carrying the role `chords`.
- **Normally it comes from text/marker events and goes out as text/marker events.** Text is the default export mode.
- **Two ways to get one:**
  1. **Tag a track.** Any track holding marker or text events, from any source, can be tagged from its header menu. **It may only be tagged if at least 75% of its events parse as chord names.** "X" (no chord) counts as parsable. Checked once, at tagging, not on later edits. A refusal says how many events parsed ("Only 12 of 40 events are chord names").
  2. **The Cubase `.cpr` reader** creates it already tagged from the project's chord track.
- Names that don't parse (the up-to-25%) are skipped in block-chord output, with a count in the status bar.

### Export mode, per track

- **Marker events** (default; first called "Text events"): the events are written as markers, even those that arrived as text (owner, 2026-12-12, [plan](chord-track-clip-behaviour.md)). The clips keep their own event type.
- **Block chords:** each chord is written as notes held from its start until the next chord. The last chord lasts to the end of its clip or range. "X" and gaps are silence.
- **Voicing:** one fixed rule, no options. Close position from the root around C3 (C3 is MIDI 60, middle C), tensions added above, and always one bass note an octave below the root: the root itself, or the slash bass note for a slash chord (owner, 2026-12-06), so plain and slash chords move alike.
- **Channel and velocity** (assumed): the track's export channel, a fixed velocity of 80.
- Applies to whole-workspace export, range export and per-range drag-out.

### Clips and a chord track (owner, 2026-12-09; [plan](chord-track-refuses-non-chord-clips.md))

- **A tagged chord track is closed to ordinary clips, in all export modes.** Clip edits are allowed only within a chord track and between tagged chord tracks.
- **In:** a clip from a non-chord track can't go into a chord track (Merge Into, Move Clip to Track, lane drag, copy-drag). **Within:** a chord track's clips can be moved, trimmed, split, copied, deleted and muted in it. **Between chord tracks:** moving, copying and merging are allowed, and a clip keeps its own event type. **Out:** a chord clip can't go to a normal track. On a new track it makes a new chord track (owner, 2026-12-12).
- **No overlaps** (owner, 2026-12-12, [plan](chord-track-clip-behaviour.md)): clips on a chord track may touch but not overlap; an edit that would overlap them is refused. Trimming a clip's left edge keeps the chord in force there.
- A refused drag leaves the clip on the lane the drag started on (only its time follows) and the status bar gives the reason on release. Refused menu items are greyed out with the reason as the tooltip. Untag the track to put anything else there.
- A dropped file's track joins a same-named chord track only if it passes the tagging rules (markers or text, at least 75% chord names); otherwise it becomes a new track.
- Mirror mode and old sessions are unchanged (a session that already holds notes in a chord track loads as it was).

### What the workspace shows

- **Text mode:** chord boxes on the lane, with names.
- **Block-chord mode:** the lane **renders the block-chord notes as a preview**, like a MIDI lane, with the chord name as a small label above each chord. What you see is what exports. The notes are generated from the names (assumed: not stored as clips), so renaming a chord updates them.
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
- ~~Cubase scale events are left out at first.~~ Superseded by Part B (decided 2026-12-07, built): scale events are read into a separate, untagged "<chord track name> (scales)" text track.
- **Parsing is not limited to Cubase's spelling.** It accepts the common notations people use in markers and text, for example: `Cmaj7`, `CM7`, `C△7`; `Cm`, `Cmin`, `C-`, `Cm7`, `C-7`; `C7`, `C9`, `C13`, `C6`, `Cadd9`; `Cdim`, `C°`, `Cm7b5`, `Cø`; `Caug`, `C+`; `Csus`, `Csus2`, `Csus4`, `C7sus4`; alterations such as `C7b9` and `C7#11`; slash chords `C/E`; `♯` and `♭` as well as `#` and `b`; `X` and `N.C.` for no chord. Case of the note letter is accepted. The exact set is fixed by unit tests in the build, and unknown text is skipped, not guessed.

## Decisions (2026-12-06)

- **Stored role field** (`Track.role = 'chords'`, session version 6 to 7, as `source_transpose` was done), not recognition by name. Agreed.
- **Cubase fixtures:** the owner will make c34, c34s and c34m. Part A can be built first.

- **Tag rule:** only a track whose events are all markers or text can be tagged. Agreed.
- **Export choices, per track (owner, 2026-12-06, from testing):** the original text/marker events only (default), block chords only, or **both together** in the one output. This was always wanted; the two-way menu built in Part A and its checklist wording were wrong. "As imported" stays as the events arrived (marker as marker, text as text). With both, the chord track's own events are written as they arrived and the block chords go on a note track beside them. **Built 2026-12-07** as a third choice, "Both: events and block chords". The events are written as an ordinary track; the block chords go on a note track right after it, named "<name> (notes)" so a re-import doesn't pair it with the chord track. It takes part in ranges, trim, mute and the export channel like block chords.
- **Greyed-out tag item:** the reason is the tooltip only. No status-bar message (Qt gives a disabled item no hover signal; confirmed in testing).
- **Unparsable name in the middle of a track:** keep the current rule: the previous chord keeps holding through it. Confirmed.
- **Cubase chord track in mirror mode** (owner's test, 2026-12-06): not mirrored today, because the Cubase reader doesn't read chords yet. That is Part B (steps 7 and 8).
- **An ineligible track's tag item is greyed out, with the reason as its tooltip** (owner, 2026-12-06, from testing), instead of being refused with a status-bar message. The controller still refuses and says why, as a backstop. A fuller eligibility explanation in the track info is a possible later addition.
- **What the DAWs do with text export** (owner's testing, 2026-12-06): Reason ignores markers and text events in imported MIDI. Cubase turns a track of marker events back into a marker track and ignores text events completely. So for both, block chords are the useful route into a DAW; text mode keeps the names for the palette and for files that carry markers.

## Later (roadmap)

- Parsing clip names into chord tracks, probably with chord track editing.
- Voicing options, at least open and closed.

## Steps

Part A (no Cubase decoding needed):

1. Chord-name parser, 75% check and voicing, with unit tests.
2. `Track.role`, remembered original position, session schema 7, "Chord track" tag in the track header menu.
3. Sort to top in the window and in export, and the rule that nothing can be placed above; marker row excludes tagged tracks.
4. Block-chord rendering in export, range export and per-range drag-out, with regression tests.
5. Lane drawing: chord boxes and the block-chord preview, violet accent and tag.
6. Mirror: role survives a re-import; allowed while mirroring.

Part B (plan below, 2026-12-07; decisions recorded, **plan not yet agreed as a whole**): see "Part B plan" further down for the detail.

7. Research: decode the chord events and `ChordData` from the fixtures, write the findings up, and decide whether the decoding is reliable enough to ship. **This step can fail**; see the gate.
8. Reader: build a tagged chord track from each Cubase chord track; narrow the "not imported" warning.
9. Tests, docs, README, checklist section.

Part C (agreed 2026-12-07, after Part B; owner's request): move the track right-click menu onto the colour pop-up.

10. Put the track actions on the colour pop-up (see the decisions below), with a tiny hamburger or three dots on or beside the colour box to show it is a menu.
11. Right-click on a track header opens the same pop-up, so nothing is lost for people used to it. The chord track tag and export mode actions come across with it (they were kept in one place, `_add_chord_actions`, for this).
12. Tests for the pop-up and the right-click route, docs and README, checklist section.

### Part C: decisions (owner, 2026-12-07)

The right-click menu today (`_add_track_actions`) holds: Mute/Unmute, Follow File's Mute/Solo (mirroring only), Rename, Move Up, Move Down, Merge Into (submenu of tracks), Chord Track (tag), Export Chords As (submenu), Use This Track's Tempo Map, Save This Track…, Source Info… and Remove Track.

- **What moves:** everything except **Mute, Move Up and Move Down**. Those three are **removed from the menu altogether, not moved**: the header already has them, and they are too immediate to sit in a menu as well. The rest (Follow File's Mute/Solo, Rename, Merge Into, Chord Track, Export Chords As, Use This Track's Tempo Map, Save This Track…, Source Info…, Remove Track) go on the colour pop-up. Merge Into and Export Chords As stay as submenus.
- **Clip menu:** its "Track: <name>" submenu is **dropped**. The clip menu has clip actions only.
- **Right-click:** on a **track header only**, where it opens the same pop-up. A timeline lane no longer has a track right-click menu.
- **Chord track pop-up:** actions only, **no colour swatches** (its colour is fixed).
- **The three dots:** **on the colour box** itself, so no extra header width is needed.
- **Still to confirm in the build, if it matters:** how the pop-up looks in mirror mode, where only Follow File's Mute/Solo, the chord actions, Save This Track… and Source Info… stay allowed (as the menu does now).

### Decision: text events in a range carry the chord in force at the range start (owner, round 1, 2026-12-06; built 2026-12-08)

A range export of a chord track that exports its text events writes the chord in force at the range start (the latest chord name before it, X included) at the start, unless a chord name starts exactly there. It works like the controller state already carried into a range, so the events match the block chords, which are cut to the range and sound from its start. Non-chord text (for example a section name) is not carried and does not count as the chord in force. Untagged tracks are unchanged. Code: `carry_chord` in `export_smf._extract_clips`; tests in `tests/test_chord_track.py`; checklist 8w group 5 and 5b.

**Built (2026-12-08), as agreed above.** Choices made in the build:
- In mirror mode the colour box is enabled and its pop-up holds only Follow File's Mute/Solo, Chord Track, Export Chords As, Save This Track… and Source Info…, with no colours or channel (they stay refused there, as before). A clip right-click in mirror mode gives no menu, as there are no clip actions to offer.
- The pop-up order is swatches, More colours…, Export MIDI channel, then the track actions; a chord track's has no swatches or More colours….
- Right-click on a header opens the pop-up at the pointer. The name field keeps its own text menu.
- The three dots are drawn on the colour box's foot, in the box's text colour.
- `_add_track_actions` keeps its name and signature and now fills only the action part; the track panel calls it through `fill_track_actions`.
- Checklist: section 8y. README and `tools/make_readme_screenshots.py` (07-menus) updated.

## Part B plan (2026-12-07; agreed by the owner as a whole, 2026-12-09)

Note: Part A's mention of Move Up / Move Down in the track menu is superseded by Part C (those items were removed from the menu).

### What a read-only probe of c34 shows (not yet verified, so none of it is a decoding rule)

Probed `c34.cpr` with the existing reader and checked it against `c34.png`. Nothing was written to the project.

- **Objects:** one `MChordTrackEvent`, 13 `MChordEvent`, 13 `ChordData` (20 bytes each), 13 `CmAttribCollection`, and **2 `MScaleEvent`**. The screenshot shows those two scale events are "E Hungarian" at the start and "F Harmonic Minor" at bar 7. So c34 isn't scale-free, which the fixture list above doesn't say. They are left out of the import either way.
- **Positions decode.** The first 8 bytes of each `MChordEvent` are an f64 tick position: 0, 1920, 3840 … 23040, one bar apart (480 ticks per quarter, 4/4). The order matches the screenshot, C, Cmin, C7, Cmaj7, Cmin7, Cmin7/b5, Cdim, Caug, Csus4, C/E, C#min, C#min, X.
- **ChordData for the first four bytes** (in position order): C `00 48 00 ff`; Cm `00 44 01 ff`; C7 `02 48 07 ff`; Cmaj7 `04 48 06 ff`; Cm7 `02 44 08 ff`; Cm7b5 `02 24 0a ff`; Cdim `00 24 04 ff`; Caug `00 88 05 ff`; Csus4 `00 50 02 ff`; C/E `00 48 00 ff` plus a `08` five bytes later; C#m `00 44 01 ff` (the same bytes as Cm, so **the root is not in ChordData**); X `00 00 ff ff`.
- **Reading of those bytes (a hypothesis):** the second byte is an interval bit mask, as the earlier format notes said, and the third byte is a chord-type index (0 to 10, `ff` for none). The first byte may be an extension flag.
- **Two things that don't fit yet:**
  - The root is probably the byte after the channel in `MChordEvent` (`3c` = C, `3d` = C#), but **the Cmaj7 event holds `00` there**, not `3c`. So that byte is not simply the root.
  - The slash chord C/E shows only one `08` byte, so one sample can't tell whether it encodes the bass note, an interval or a flag.

### Findings from the new fixtures (2026-12-08; c34r, c34b, c34t, c34c, and Cubase's own MIDI exports in `samples/project-cubase-phases/DTracks/`)

These settle the two puzzles above. Evidence: the saved projects, the screenshots, and Cubase's own "Chords to MIDI" block chords, exported for c34r, c34b and c34t.

- **Root:** the byte after the channel in `MChordEvent`, **taken mod 12**, is the root pitch class. It is 60 + pc for most chords, but sometimes just pc (the Cmaj7 in c34, the C/E in c34b, 7 for G/B), so only mod 12 is safe. It reads every chord in c34, c34r (all 12 roots), c34b and c34f correctly. It also reads the GA and Ditty note numbers in the earlier notes.
- **Bass note (slash chords):** one byte in `ChordData` (offset 5) holds **(root − bass) mod 12**: C/E 8, C/G 5, C/A# 2, C/D 10, C/F# 6, D/F# 8, D/A 5, G/B 8, no bass 0. Confirmed by Cubase's MIDI export, which has that bass note in the bass.
- **Chord shape:** `ChordData` byte 1 is an interval bit mask (bit n−1 set for n semitones above the root), and byte 0 holds the seventh and sixth flags (`02` flat seventh, `04` major seventh, `01` sixth). Byte 2 is a type index. The shape, not the type index, is what decides the notes.
- **Cubase's names don't always match their shape.** "C9" is stored as major third, fifth and ninth with no seventh, and Cubase's block chord plays C E G D. "Cmin9" is stored and played the same way, minor third, fifth and ninth, no seventh. So both are really **add9** chords. This agrees with a Steinberg forum report that the chord track's interpreter shows an add9 shape as a 9th. Cubase's "Csus2/7" plays C D G Bb (a C7sus2). C7/♭9 and C7/♯11 are played without the fifth.
- **Names are therefore written from the stored shape**, so the block chords have the notes Cubase plays: Cubase's "C9" becomes `Cadd9`, "Cmin9" becomes `Cmadd9`, "Csus2/7" becomes `C7sus2`. Our parser reads all of these. The exact mapping is fixed by tests against the fixtures.
- **Cubase's voicing is not reproduced and can't be.** It follows the previous chord (Adaptive Voicing): a plain C is E3 G3 C4 in c34r and C4 E4 G4 in c34b, and the two Cmaj7s in c34r are voiced differently. Only the pitch classes are the same. Every note in the c34r and c34b exports is also doubled. The exports used the Piano library with Adaptive Voicings on, Add Root Note on and the range C1 to D5 (owner's screenshot); the bass note comes from Add Root Note, and the missing fifth in C7b9 and C7#11 from the Open Jazz style, so neither says anything about the chord itself.
- **Spelling:** the two chords forced to flats in c34f carry an extra byte (`fd`, `fc`) that the forced sharps lack, so spelling does look stored per chord. Not yet decoded.
- **Scale events:** `MScaleEvent` holds the **scale name as text** in a `CmString` ("Major", "Aeolian (nat. minor)", "Harmonic Minor", "Dorian", "Hungarian", "Pentatonic", "No Scale"), and **the root as a pitch class** in a byte at offset 9 (4 for E Hungarian, 0 for the C scales). The position is an f64 at the start. The scale gate looks passable.
- **c34t:** Cubase can't spell Cmaj9, C13 or Cadd9 (owner). In bar 8 the owner entered Csus2/7 where C7sus4 was asked for; C7sus4 wasn't available.

### The gate

Decoding is a real unknown, so step 7 comes first and ends with a decision. **Part B goes ahead only if every chord in the fixtures decodes to the name Cubase shows, with no guessing.** If it doesn't, the reader keeps its "Chord track events are not imported" warning and we stop and talk. The reader is not built on a partly understood format.

### More fixtures wanted (the owner makes them in Cubase; c34 can't settle these)

1. **c34r, roots:** one bar per chord, in this order, entering sharps (Cubase only offers sharps for the scale): C, C#, D, D#, E, F, F#, G, G#, A, A#, B (plain major chords, all 12 roots), then Cmaj7, Dmaj7, Gmaj7, Cmaj7 again. Chords 1 to 12 show how the root is stored. Chords 13 to 16 settle the Cmaj7 `00` puzzle: whether it comes from the maj7 type, from being the 4th chord, or from the root, and whether a repeated Cmaj7 is stored the same way.
2. **c34b, bass notes:** one bar per chord, 9 bars, in this order: C/E, C/G, C/A#, C/D, C/F#, D/F#, D/A, G/B, C. This settles how the bass is stored: as an interval from the root or as an absolute note (the D and G chords tell them apart).
3. **c34t, more chord types:** one bar per chord, 12 bars, all on C, in this order: C6, Cm6, C9, Cmaj9, Cm9, C13, Cadd9, Csus2, C7sus4, C7b9, C7#11, Cm(maj7). If Cubase can't make one, leave that bar empty and carry on; no substitutes. **Owner, 2026-12-08: Cubase can't spell Cmaj9, C13 or Cadd9, so bars 4, 6 and 7 are empty.**
4. **c34c, scales:** no chords. One scale event per bar, in this order: C Major, C Harmonic Minor, C Dorian, E Hungarian, C Blues, C Whole Tone. If a scale isn't in Cubase's list, leave that bar empty; no substitutes.

Each saved as its own `.cpr` named c34r, c34b, c34t and c34c in the same folder as c34, with a screenshot of the chord track, as for c34.

### The reader (step 8, only after the gate)

- **A chord function in `cpr_format.py`**, next to `markers()`: for each `MChordEvent`, its tick position, root, bass, type and spelling, all from the file. No class knowledge from outside the file.
- **In `import_cubase.py`**, one tagged chord track per `MChordTrackEvent`: `role='chords'`, one clip, **text events** holding the chord name at each position, named after the Cubase track ("Chord Track" in the fixtures). `auxiliary=True`, as the Markers track is (to be checked against Part A's tagging and sorting).
- **Names are plain ASCII** in the short forms the parser accepts (`Cm7b5`, `C/E`, `X`), because the MIDI text encoder can't write `♭` (found in Part A). Cubase's own display spelling ("Cmin", "Cmin7/b5") is a decision below.
- **Muted chord track:** the track's mute flag is read as for other tracks (c34m).
- **Every chord must parse.** The reader checks each name against `core/chords.py`. A name the parser can't read is kept as text and counted in a warning, so the tag rule (75%) still behaves.
- **Warning:** "Chord track events are not imported" goes. A new warning says scale events are not imported, when a project has them.
- **Nothing else changes** in how the track behaves: tagging, sorting to the top, the three export modes and mirroring all come from Part A.

### Tests (all with the real fixtures, not stand-ins)

- Decoding: the exact list of names and tick positions for each of c34, c34s, c34m, c34f, c34r, c34b, c34t, compared with what each screenshot shows.
- Import: role, event count, positions, name, mute (c34m), the two scale events not imported with a warning (c34s, c34), and no change to other tracks or the Markers track.
- Real-world projects: GA, Ditty, Beat003vs, vocalfun001 and BBCSO still import, now with a chord track each (the counts from the 2026-11-16 investigation, 19, 42, 45, 10 and 1, to be rechecked), and every name parses.
- Mirror: a Cubase project re-imported keeps its chord track tag and export mode, and chords that changed in the project update (as the SMF mirror test does).
- Export: a Cubase chord track exports as text and as block chords like any other.

### Docs and checklist

README (Cubase direct import now reads the chord track), `DEVELOPMENT.md`, `docs/investigation/formats/CUBASE_FILE_FORMAT.md` (section 4.12 moves from hypothesis to findings), `samples/README.md`, and a checklist section: import each fixture and compare with its screenshot, the muted case, and the mirror case the owner reported failing.

### Decisions (owner, 2026-12-07)

- **Name style:** short ASCII (`Cm`, `Cm7b5`, `Cmaj7`, `C/E`, `X`), **written from the stored chord shape, so the notes match what Cubase plays** (Cubase's "C9" is written `Cadd9`). Owner's point, 2026-12-08: Cubase's own MIDI export shows what Cubase really means by a name.
- **Event type: not decided.** The owner leans to **marker events** but wants to see what works best in practice. So the reader is built with the type in **one place** (a single constant), starting with markers, and the checklist asks the owner to compare. Switching is then a one-line change, plus the tests that name the type. Note the trade-off already known: Cubase turns marker events into a marker track and ignores text events; Reason ignores both.
- **Export mode:** an imported Cubase chord track starts in **Text events**, the Part A default.
- **How long the last chord sounds** (owner, 2026-12-08, after Codex's review of 1735388 found the last chord made no notes because the clip ended at its start): a Cubase chord track has no end, so its clip ends at the **song end**, the latest end of the project's other imported tracks, or **one bar after its last entry** when there are no other tracks or that point is not later. The bar uses the project's time signature at that point. The scales track's clip ends at the same point, and the scales track **follows the chord track's mute**. Built 2026-12-08, with regression tests whose last chord is a sounding one (GA, Ditty, BBCSO).
- **Scale events:** by default the reader creates **a separate scale track holding only the scale events** (for example "Chord Track (scales)"), as text events named as Cubase shows them ("E Hungarian"), not tagged as a chord track. A setting to turn this off or change it may be exposed later; it is not part of this build. **Decoding `MScaleEvent` is a second unknown** (the earlier notes say its body is not note-shaped), so it has its own gate: if scale events can't be decoded reliably they are left out with a warning, and the chords still go ahead.
- **Fixtures:** still to confirm that the owner will make c34r, c34b and c34t (a statement, not asked in the form). A scale-name fixture is needed as well: **c34c, scales**, one scale event each for a few scales (Major, Minor, Harmonic Minor, Dorian, E Hungarian, a pentatonic) with a screenshot, because the name must come from the file.

## Fixtures needed for Part B

All saved from Cubase 16, each with a screenshot of the chord track:

1. **c34:** a chord track only, one bar per chord, in this order:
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
   - **What it means for the reader:** spelling looks like a per-chord property, not derived from the scale. The decoder should read it from `ChordData` per chord, and compare Eb with D# and Ab with G#, which are the same pitches. If it turns out only the pitch is stored, the reader needs a spelling rule (sharps by default).
   - Block chords play the same notes either way.

Ditty, GA and Beat003vs are real-world checks.

## Open items from the owner's testing (2026-12-10 to 2026-12-12)

Recorded from the notes the owner wrote in `TEST_CHECKLIST.md` (sections 8x to 8aa). Overlap, the left trim, the refused drag, the new chord track and marker export were agreed and **built on 2026-12-12** ([plan](chord-track-clip-behaviour.md)). The rest is not agreed or built: each needs the owner's decision before work starts.

**Design gap: overlapping chord clips.** A chord track has at most one chord in force at any moment. Today clips on a chord track can overlap (Duplicate, copy-drag, a drop on top of a clip, Merge Into between chord tracks), and both clips' chords are exported: text mode writes both clips' names interleaved, block mode sounds both chords at once. Gaps between clips are silence. Overlap has no meaning for a chord track.
- **Decided (owner, 2026-12-12): refuse it.** An edit that would put a chord clip on top of another clip on the same chord track (move, copy-drag, Duplicate, drop, Merge Into between chord tracks) is refused with a reason in the status bar, like the other chord-track refusals, and changes nothing. Merge Into between chord tracks is refused if any clips would overlap. Not built yet. Open: what happens to a session that already holds overlapping chord clips (D7 left old sessions alone on load), and whether a drop that lands on a clip exactly (same start and end) still replaces it, as drops do elsewhere.

**Related: trimming a chord clip's left edge removes the chord that was in force there** (owner, 8aa.3, all three export modes). The chord should keep sounding from the new edge, as the range export already carries the chord in force at a range start. The right edge is fine.

**Bugs and changes noted**
- **8aa.1, untagged marker track dragged onto the chord lane (owner):** the clip lands on the track below the chord track. Confirmed 2026-12-12: while dragging, the clip passes over an allowed lane (Melody) and moves there live, and a later refused lane then "stays put" on that lane, not on the lane it started from. D5 says it stays on its previous lane: it should return to where the drag began.
- **8aa.2, a chord clip dragged to empty space (owner: "this is wrong, dragging to an empty area should create a new tagged chord clip"):** it should create a new tagged chord track, not be refused. This contradicts D3 above, which refused New Track for a chord clip. Likely the same for the clip menu's **New Track**.
- **Chord events are ALWAYS exported as markers (owner, 2026-12-12, explicit: "text/marker chords should always be exported as markers").** Cubase does not load text events as markers or anything useful, so a chord track whose events came in as text must still write markers. This supersedes "Text events (as imported)" and the "known and accepted" note in 8w group 4. Applies to every chord track export that writes the events (text/marker mode and the events half of Both), whole or range. Plan: see `chord-track-clip-behaviour.md`.
- **8z.3, file name (owner asked "did we discuss this?"):** no. With **separate files**, when only one range has anything, the file is named "Range 1 + Range 2.mid" (the joined name of all ranges) though it holds only Range 2. A side effect of leaving empty ranges out. Proposal: name it after the range it holds ("Range 2.mid").
- **8aa.1, deleting a clip (owner):** only the right-click menu deletes a clip; improve (a key).
- **8z.2, range header text (owner):** too dim; should be closer to the drag handle's brightness.
- **8y.3, track name tooltip (owner):** on `BBCSO_Woodwinds101-App01-MacBook.cpr` it holds too much (the names of 100 disabled tracks). Show only high-importance information; Source Info has the rest.
- **8y.1, splitting chord clips can lose chords (owner):** also in `ROADMAP.md`. Not reproduced.

**Owner's answers recorded**
- 8x.6: Cubase turned the exported chord events into a marker track with the right chord at each bar (the owner's answer to "markers or text?" was "whatever just happened there is fine"). The 2026-12-12 rule above (always markers) is the firm decision.
- 8x.4: Cubase also fails to recreate Cdim from our block chords, so the cause is not on our side.
- 8z.4: Cubase imports the Lyrics track as lyrics; Reason ignores it, as expected.
