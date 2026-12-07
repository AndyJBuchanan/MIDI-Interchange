# Feature: chord track

Status: **plan accepted by the owner** (2026-12-06). Build brief not written yet. For 0.6.0. No branch yet; `feature/chord-track` starts from `release/0.6.0` once the plan is agreed.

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

- **Text events** (default): each event is written back as it arrived, marker as marker and text as text. A round trip is unchanged.
- **Block chords:** each chord is written as notes held from its start until the next chord. The last chord lasts to the end of its clip or range. "X" and gaps are silence.
- **Voicing:** one fixed rule, no options. Close position from the root around C3 (C3 is MIDI 60, middle C), tensions added above, and always one bass note an octave below the root: the root itself, or the slash bass note for a slash chord (owner, 2026-12-06), so plain and slash chords move alike.
- **Channel and velocity** (assumed): the track's export channel, a fixed velocity of 80.
- Applies to whole-workspace export, range export and per-range drag-out.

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
- Cubase scale events are left out at first.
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

Part B (needs fixtures):

7. Decode `ChordData` from the Cubase fixtures; name every chord as Cubase shows it.
8. Cubase reader builds the tagged track; remove the "not imported" warning.
9. Docs, README, checklist section.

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
