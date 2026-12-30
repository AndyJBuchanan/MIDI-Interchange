# Chord track: what we know, and what we don't

Gathered 2026-12-14 on `release/0.6.0` at `a4d23b9`, before any new plan. No app code was changed. The chord track plan of the time (`git show 928922a:docs/plans/0.6.0/chord-track.md`) and the abandoned branch `feature/chord-track` were treated as claims to check.

**The labels:**

- **Verified:** checked against the real thing: a real project or DAW export, the owner's own test, or the code run here.
- **Inferred:** the evidence points that way, but nobody has checked it directly.
- **Unknown:** no evidence either way.

"Old code" means the abandoned branch at `490549a`, run in a scratch copy. Nothing in this document was tested in a DAW by me; DAW results are the owner's.

**Corrected the same day.** The first version asked the owner again about things decided in December, and recommended a design that would have undone them. [What was decided so far](#what-was-decided-so-far) now comes first, and the questions and tests hold only what those decisions leave open.

**The design was open again, and has now been reviewed.** The owner finished reviewing these decisions on 2026-12-26, and may still change any of them when the plan is agreed. "Agreed" in this document means agreed so far.

**Answered 2026-12-15.** The owner agreed all three recommendations in [section 10](#10-questions-for-the-owner), subject to their review, now finished. Sections 4 and 6 show them as agreed so far. The [studio tests](#9-studio-tests) were run on 2026-12-26.

**The owner's review** (2026-12-15, 16 and 26; the owner said it was finished on 26 December, so the plan can be written from this document when the owner asks). Each point is also in its place below.

- **Reopened:** block chord voicing, the scale track, and the overlapping drop (question 3). All three were answered on 26 December. For the drop the owner offered an alternative, not taken up for now: a position where the file's chords would overlap is not a valid drop place for the whole file, and the user moves along the timeline to where it is.
- **Answered on 2026-12-26:** questions 1 and 2 are confirmed. Question 3, for now: the file's other tracks come in as usual, and its chords go on a new chord track. Voicing: the default plays every note in the chord, with the bass between C1 and B1. Questions 5 to 8 are answered too: keep the scale track, play both of two chords at one position and show that there are two, document how Cubase mixes markers, and keep a project's marker tracks apart ([section 10](#10-questions-for-the-owner)).
- **A clip edge next to another clip:** the owner reports that the edge stopped a whole snap step short of the next clip and couldn't be dragged over at all. The owner expects it to stop where it touches the next clip, since touching is allowed.
- **The old build was erratic overall** (owner), so nothing could be decided on it. No single run of it, mine or the owner's, shows how it behaved. Its faults in this document are faults seen, not a description.
- **Two chords at one position are possible in Cubase.** The owner tested it: Cubase accepts both, and dragging the chord track to a MIDI or instrument track gives both, overlaid (owner: "I get both clips, overlaid"). The owner calls this unexpected. No official explanation was found (section 2).
- **Reason has no chord track** (owner).
- **Cubase chords come first:** they are the ones the owner meets most. Chords from Scaler, RapidComposer and similar apps move to a later, separate branch, once this one works.

Sections: [What was decided so far](#what-was-decided-so-far) · [What matters most](#what-matters-most) · [How chords get in](#1-how-chords-get-in) · [Cubase's stored chords](#2-how-cubase-stores-chords) · [Reading names](#3-reading-chord-names) · [Chord ends](#4-when-a-chord-ends) · [What the DAWs do](#5-what-the-daws-do-with-what-we-export) · [Every operation](#6-every-operation) · [Changes since the old branch](#7-what-has-changed-since-the-old-branch) · [The old plan and code](#8-the-old-plan-and-code) · [Studio tests](#9-studio-tests) · [Questions, answered](#10-questions-for-the-owner)

## What was decided so far

These are the owner's decisions between 6 and 12 December, taken from the old branch's documents and checked against them line by line on 2026-12-15. They are where the new design starts, for the owner to review. As that plan says, the design itself is open again, and any of them may change.

**The old branch's tombstone overrides them.** It "overrides every 'agreed', 'built' or 'awaiting test' status in this branch's plans, handover and checklist", and says "Anything taken forward goes through the roadmap and a fresh plan". So "agreed" below means the owner agreed it then, not that it still stands.

**Sources,** all read with `git show 8081677:<file>`:

- **Plan:** `docs/plans/0.6.0/chord-track.md`
- **Refusals:** `docs/plans/0.6.0/chord-track-refuses-non-chord-clips.md` (9 December)
- **Clip rules:** `docs/plans/0.6.0/chord-track-clip-behaviour.md` (12 December)
- **Tombstone:** `TOMBSTONE.md` (12 December)
- **Checklist:** `docs/development/TEST_CHECKLIST.md`, sections 8w to 8ab

**Status:** *Agreed* is what the source records as the owner's decision. *Assumed* is what the plan lists as an assumption, never discussed. *Build's reading* is a choice the build session made and wrote down, never the owner's. *Suggestion* is a proposal nobody agreed. *Tested* means the owner ticked it in the checklist.

| Subject | What the source says | Status | Source |
|---|---|---|---|
| What it's for | Chord names, from marker or text events or from Cubase's chord track, leave the app as markers, as block chords any DAW can play, or both | Agreed 6 Dec (both: 6 Dec; always markers: 12 Dec) | Plan: Why, Behaviour; Clip rules §5 |
| What a chord track is | A track holding chord names as marker or text events, carrying a chord role. At any moment at most one chord is in force | Agreed 6 Dec; the one-chord principle 12 Dec, changed 26 Dec: two chords at one position both play (question 6) | Plan: What a chord track is; Clip rules: The principle |
| Two ways in | Tag a track yourself, or read a Cubase `.cpr`, which makes the track already tagged | Agreed 6 Dec | Plan: What a chord track is |
| Tagging | Any track whose events are **all** marker or text events, from any source, and at least 75% chord names. X counts as a chord name. Checked once, at tagging, not on later edits | Agreed 6 Dec. Tested (8w). Changed 26 Dec: a key signature or copyright text on the track no longer stops it being tagged (question 9) | Plan: lines on tagging; Decisions: Tag rule |
| A track that can't be tagged | Its tag item is greyed out, with the reason as the tooltip only (for example "Only 12 of 40 events are chord names") | Agreed 6 Dec, from testing | Plan: Decisions |
| Names that aren't chords | Skipped in block chords, with a count in the status bar. The chord before keeps sounding through them | Agreed 6 Dec ("Confirmed") | Plan: What a chord track is; Decisions |
| Look and place | Fixed violet, a CHORDS tag, colour picker disabled. Always at the top of the list, in the window and in exports. Untagging puts the track back where it was | Agreed 6 Dec. Tested (8w) | Plan: Look, Ordering |
| Several chord tracks | Allowed, kept in their order at the top | Agreed 6 Dec | Plan: Ordering |
| Reordering chord tracks among themselves | Allowed | **Assumed** in December; agreed 26 Dec | Plan: Ordering; Defaults I'm assuming |
| What the lane shows | On marker export: chord boxes with names. On block chords: the notes, with each chord's name as a small label, "what you see is what exports" | Agreed 6 Dec | Plan: What the workspace shows |
| Where the preview's notes come from | Made from the names, not stored, so renaming a chord updates them | **Assumed** in December; agreed 26 Dec | Plan: What the workspace shows; Defaults |
| The marker row | A tagged track's names leave the marker row and show only on its lane. Untagging puts them back | Agreed 6 Dec. Tested (8w) | Plan: What the workspace shows |
| Exports | Marker events (the default), block chords, or both. The names are always written as markers, even those that came in as text. The clips keep their own event type. Applies to whole and range exports, **Save This Track** and drags | Agreed 6 Dec; markers always 12 Dec. Three choices tested (8w); always-markers never tested (8ab) | Plan: Export mode, Decisions; Clip rules §5 |
| Start of a range | The chord in force at the range start (X included) is written there, unless a chord starts exactly there. Text that isn't a chord isn't carried. The block chords are cut to the range and sound from its start | Agreed 6 Dec. Tested (8w groups 5 and 5b) | Plan: Decision on range start |
| Gaps and X | Silence | Agreed 6 Dec | Plan: Export mode |
| Last chord, from markers or text | "To the end of its clip or range". Replaced on 15 December (question 2) | Agreed 6 Dec, then replaced | Plan: Export mode |
| Last chord, from a Cubase project | Held to the song end, the latest end of the project's other imported tracks, or one bar after the last chord if nothing is later. The bar uses the time signature there | Agreed 8 Dec | Plan: Part B decisions |
| Voicing | One fixed rule, no options: close position from the root around C3, tensions above, and one bass note an octave below the root (or the slash bass) | Agreed 6 Dec. Tested (8w). **Reopened** by the owner, 15 Dec. New default agreed 26 Dec: every note of the chord, with the bass in Cubase's octave (question 4) | Plan: Export mode |
| Velocity 80 | Fixed | **Assumed** in December; agreed 26 Dec | Plan: Export mode ("assumed"); Defaults |
| Channel of the block chords | The track's export channel | **Assumed** in the plan; tested by the owner (8w: channel 1, then 5) | Plan: Export mode; Checklist 8w |
| Names from Cubase | Short plain text (`Cm7b5`, `C/E`, `X`), written from the stored chord shape, so the notes match what Cubase plays (Cubase's "C9" becomes `Cadd9`) | Agreed 7 Dec. Tested (8x) | Plan: Part B decisions |
| Scale names from Cubase | A separate, untagged text track, "<name> (scales)", that follows the chord track's mute | Agreed 7 and 8 Dec. Reopened by the owner, 15 Dec; kept, 26 Dec (question 5) | Plan: Part B decisions |
| Other clips | A clip from an ordinary track can't go on a chord track, and a chord clip can't go on an ordinary track. Between chord tracks, move, copy and merge are allowed | Agreed 9 Dec. Mostly run (8aa), problems found | Refusals |
| A chord clip to a new track | Makes a new tagged chord track with the same export choice. Refused on 9 December, allowed on 12 December | Agreed 12 Dec. Never tested (8ab) | Clip rules §4 |
| Overlap | Refused for move, copy, Duplicate, drop, Merge Into, Move Clip to Track and **Restore Full Clip**. Touching is allowed. A drop that covers a clip exactly replaces it | Agreed 12 Dec. Never tested (8ab); failed in use | Clip rules §1 |
| Trimming the left edge | The chord in force at the new edge stays | Agreed 12 Dec, from the owner's test comment. Never tested (8ab) | Clip rules §2; Checklist 8aa |
| A drag refused by the lane | The clip goes back to the lane the drag **started on**. Its time still follows the mouse | Agreed 9 Dec, clarified 12 Dec | Refusals: D5; Clip rules §3 |
| A refused copy-drag | Makes no copy and leaves no undo step | Agreed 10 Dec ("Yes, make no copy") | Refusals: D5 |
| A drag released on top of another clip | Goes back to its starting lane **and time**, with no undo step | **Build's reading**; agreed 26 Dec (question 11) | Clip rules: How the build reads the plan |
| Dragging a clip edge out towards a neighbour | Refused if it would overlap, and the edge goes back to where the drag began. The owner's report of what happened: the edge stopped a whole snap step short of the next clip and couldn't be dragged over at all | Refusing: **build's reading**. The report: owner, 12 and 15 Dec | Clip rules: How the build reads the plan; Tombstone item 6; owner, 15 Dec |
| What that edge should do | Stop where it touches the next clip, since touching is allowed | The owner's expected behaviour, 15 Dec | Owner, 15 Dec |
| A dropped file whose chords overlap | Brings in nothing, not even the file's other tracks | **Build's reading.** Replaced on 15 Dec by question 3, which the owner then **reopened**, and chose again for now on 26 Dec: a new chord track. The owner's alternative, not taken up: such a position isn't a valid drop place for the whole file | Clip rules: How the build reads the plan; owner, 15 Dec |
| A file dropped in | Its track joins a chord track of the same name only if it could be tagged itself; otherwise it becomes a new track | Agreed 9 Dec | Refusals |
| Mirror mode | Tagging and the export choice work while mirroring and carry across re-imports. A Cubase chord track is tagged again on every re-import. Clip moves and drops stay blocked | Agreed 6 and 9 Dec. Tested (8w) | Plan: Mirror mode; Refusals: D6 |
| Saved sessions | The tag, the export choice and the original position are kept. Old sessions holding overlapping chord clips: "don't care, the feature is not shipped" | Agreed 6 and 12 Dec. Kept across a relaunch: tested (8w group 7) | Plan: Decisions; Clip rules §1 |
| **Not in this feature** | Converting to an ordinary note track and editing chords ("Not part of the chord track feature"); voicing options and reading chords from clip names (enhancements) | On the [roadmap](../ROADMAP.md) as later work, noted 6 Dec. The plan listed the first two as assumptions | Roadmap: Later; Plan: Defaults |
| Where its actions are | On the track menu, on the colour box | Roadmap. The track menu has since been built on `release/0.6.0` (#34) | Roadmap |

**How far the clip rules got.** The first round (9 December) was mostly run in 8aa, and problems were found. The second round (12 December: overlap, left trim, drag return, new track, always markers) was built in `490549a`, **failed in use, and 8ab was never run**. The owner's verdict was "it simply breaks all over the place". The tombstone warns that this general report "wasn't taken further": only the edge drag and Move to New Track were reproduced, "Don't assume they are all of it." So the conflicts listed below are the ones found, not all there are. The owner adds that the whole build was erratic, which is why it was halted and nothing could be decided on it.

### Where the old build was wrong or conflicted

I ran the last version of the old code (`490549a`) against the decisions. The owner says the build was erratic overall, so these are faults seen, not a description of how it behaved.

| What the old build did | Against | Status |
|---|---|---|
| A clip edge couldn't reach the next clip: it stopped a whole snap step short and couldn't be dragged over at all | The owner expects it to stop where it touches the next clip | The owner's report. My scratch run was a different case (an edge released past the neighbour went back to where it began), and I didn't look for the gap the owner saw |
| A drop whose chords would overlap brings in **nothing**, not even the file's other tracks | Never decided. The build session read "changes nothing" that way. A chord track that fails the 75% rule becomes a new track instead, so the two rules differ | Run: the file's Bass track was refused too. Answered by [question 3](#10-questions-for-the-owner) |
| Names and notes disagree at a gap. The notes stop, but the last name stays in force in the other app | "Gaps are silence", and names should match the block chords | Run, with a gap and with a muted clip. Answered: [question 1](#10-questions-for-the-owner) |
| Two names at one position are both exported, but only the second sounds | One chord in force at a time. But Cubase itself allows two chords at one position, and plays both when they are dragged to a MIDI track (owner, 15 Dec) | Run. Real: GA has two. Answered 26 Dec: play both, and show it ([question 6](#10-questions-for-the-owner)) |
| The last chord of a marker file makes no notes | It should sound, as it does from a Cubase project | Run. Answered: [question 2](#10-questions-for-the-owner) |
| Move to New Track on a track's only clip adds an undo step and shows no change | The owner: it "does not move the clip to a new track" | Run. Ordinary tracks do the same; it's on the roadmap as a known fault |
| Scale names go out as text | Cubase makes a MIDI track of them, with an empty part for each scale | Verified (owner, 27 Dec, with part 1). This said they arrive nowhere, from the code alone. The scale track was kept on 26 Dec, before this was known, and again on 27 Dec |
| Only 18 chord shapes have names | "Every chord must parse" | Run |

### What was never considered

Cubase track versions, a chord track in a muted folder, a single muted chord, chord shapes outside the test projects, a marker file that ends on its last chord, and two chords at one position in Cubase. None of the old plans mention them.

## What matters most

1. **The old code loses the last chord of a real Cubase marker file.** In all but one of our Cubase exports the marker track ends exactly on the last marker, so the last chord would have no length and make no notes. I ran the old code on a file that ends that way, and it lost the chord. The old test files were hand-made with a spare bar at the end, which hid it.
2. **The old reader knows only 18 chord shapes.** It drops any other, including a plain dim7 and a true ninth (with its seventh). It warns, but the chord is gone.
3. **The old parser can't read Cubase's own spelling.** `C7/b9`, `Csus2/7`, `Cmin7/b5` and `Cminj7` are how Cubase shows chords, and all four are refused. Cubase uses the slash for tensions as well as bass notes.
4. **Sharps and flats: Cubase spells a chord by its root and type.** Corrected 2026-12-27. This said, as inferred, that chords nobody forced are spelled with sharps. The owner's `Exercise1-05` showed A♭ where the app wrote G#, and two tests then gave the real rule ([section 9](#9-studio-tests), tests 5 and 6). The mistake was avoidable: every sharp major chord in our screenshots had been forced, and Cubase had already named parts Eb, Ab and Bb in `vocalfun001`.
5. **The clip rules were found one at a time.** Section 6 now gives every operation its answer so far. The three cases that had none were [put to the owner](#10-questions-for-the-owner); one of them, the overlapping drop, was reopened and then settled for now on 26 December.
6. **Cubase allows two chords at one position**, and plays both (owner's test). The owner wants both played, with something to show there are two (26 Dec).

## 1. How chords get in

| What | Status | Evidence |
|---|---|---|
| Cubase's MIDI export leaves the chord track out | Verified | GA, Ditty and `vocalfun001` have chord tracks; their exports hold no chord names |
| Cubase writes markers into the first track, with the tempo | Verified | Every marker export in `samples/` (indy, i-summer, BBCSO, c22, c24 to c26) |
| That track usually ends on its last marker | Verified | indy, BBCSO, c22, c24, c25 and c26. The exception is i-summer, which ends later; how it was made isn't recorded |
| Markers from `.cpr` and DAWproject files also end on the last one in our app | Verified | Run on indy: last marker and clip end are both at beat 196 (`.cpr`) and 164 (DAWproject) |
| Chord markers and section markers from Cubase share one track | Inferred | Its exports have one marker track. `c35-markers.cpr` (2026-12-26) is the first sample with more than one in the project; how Cubase exports it isn't known |
| Our Cubase reader puts the markers of every marker track in a project into one track called "Markers" | Verified 2026-12-26 | Run on `samples/project-cubase-phases/Tier 4/Cubase 16/c35-markers.cpr`: its three marker tracks (one Chords, two Sections) come in as one, with chords and sections mixed and the names lost. 8 of its 12 names are chords (67%), so the 75% rule would refuse the track. The file does keep each marker inside its own named track, so they can be told apart. In every sample project with one marker track that holds markers, it is called "Markers", except `Beat003vs` ("Structure") |
| A key signature or copyright text on the marker track blocks tagging | Verified | To be allowed (owner, 26 Dec, question 9). Run with the old code: "Only a track that holds just markers or text can be a chord track" |
| Scaler 2 writes chord names as markers in the same file as its notes (moved to a later branch, owner 16 Dec) | Inferred | [Scaler forum](https://forum.scalermusic.com/t/drag-doesnt-seem-to-include-slash-notes-for-midi-markers/7661): an option, which left out the slash part |
| Scaler 3 and RapidComposer: whether, where and how they write chord names | **Unknown**, and not part of this feature | Moved to a later, separate branch (owner, 16 Dec). If the names share a track with notes, the old tagging rule refuses that track |
| DAWproject files from Cubase carry chords | Verified: no | GA, Ditty and indy hold no chord elements |
| Reason has chord names to read | Verified: no | Reason has no chord track (owner, 16 Dec) |
| Dragging chords from Cubase's chord track to the Finder or the app | **Unknown** | Asked in the 0.4.0 plan; no answer recorded |

## 2. How Cubase stores chords

The byte layout is in section 4.12 of the old branch's `CUBASE_FILE_FORMAT.md`. I ran its decoder over every Cubase project in `samples/`. Its chord tests in `test_chord_track.py` and `test_import_cubase_chords.py` all pass (193). One first failed only because my scratch copy of the old branch left out `samples/project-cubase-phases/Tier 1/Cubase16/c07.cpr`, which is in the repository; with it added, that test passes too.

| What | Status | Evidence |
|---|---|---|
| Position | Verified | Eight fixtures with screenshots. Off-grid positions are kept: `vocalfun001` has chords a few ticks off the bar |
| Root note | Verified | All 12 roots in c34r |
| Slash bass | Verified | The nine slash chords in c34b, and Cubase's notes agree |
| Spelling of a slash bass, forced | Verified for the few seen: a bass note follows the forced spelling | Forced sharps: Cubase shows C/A♯ and C/F♯ (`c34b.png`). Forced flats: one chord, the Eb/Bb in `c35-types2.cpr`. The file holds nothing separate for the bass note's spelling |
| Spelling of a slash bass, not forced | Verified (27 Dec) for major, minor and 7 chords over their third, fifth or flat seventh: it takes the letter of its place in the chord | 80 chords in `c36-spelling-bass.cpr` ([section 9](#9-studio-tests), test 7). Not tested: other chord types, and bass notes outside the chord |
| Notes of the 18 known shapes | Verified | Fixtures, and Cubase's own "Chords to MIDI" notes for c34r, c34b and c34t |
| Tensions on major, 7 and maj7 chords | Verified (26 Dec): the stored intervals are right for every one the owner saved | `c35-types.cpr`: 32 chords on C, covering b9, 9, ♯9, ♯11, b13, 6 and 13 and pairs of them. All 32 match the name Cubase gives the chord. The owner saved every major option Cubase offered; C7/b13 and a natural 11 aren't among them |
| dim7 | Verified (26 Dec): **the stored intervals alone give a wrong note** | `c35-chords.cpr` stores it as 3, 6 and 11 semitones, so the old decoder reads C, D#, F#, B. Cubase's own notes, dragged to a MIDI track by the owner, are C, D#, F#, A. The chord type (byte 2, value `0e`) is needed as well; the old decoder ignores it. `c35-types2.cpr` shows the same for dim7 and dim7/b9. It is the only type that needs this Later (27 Dec): the 23 dim7 chords in `c36-spelling-types.cpr`, made from MIDI, are stored correctly as 3, 6 and 9. Cubase labels those just "dim", but plays all four notes |
| Every basic chord type | Verified for the 16 types seen, `00` to `0f` (26 Dec) | Each has been read from a real project and checked against Cubase's name for it. dim7 (`0e`) is the only one whose stored intervals are wrong. New in `c35-types2.cpr`: `0c` is sus4/7 and `0f` is maj7/♯5. The type number belongs to the basic chord, not its tensions. No project holds a number above `0f`; whether Cubase has any is **unknown** |
| "X", no chord | Verified | Ten in the fixtures |
| Spelling forced to a flat | Verified: stored in **two different ways** | Eb and Ab in c34f have a negative number in byte 7, and `ff` in byte 3. The Eb/Bb in `c35-types2.cpr` has `00` in byte 3, and 0 in byte 7. The old reader looks only at byte 7, so it would call the second one D#/A#. Forced sharps have `01` in byte 3. Why there are two ways isn't known |
| Spelling of a chord nobody forced | Verified (27 Dec): fixed by the chord's root and type | 628 chords in `c36-spelling.cpr` and `c36-spelling-types.cpr`. The scale and the previous chord changed none of them. The table is in [section 9](#9-studio-tests), test 6. Exception: a major chord over its flat seventh is spelled as a 7 chord (test 7). Not tested: tensions, and a chord straight after a forced one |
| Notes left out | Verified (27 Dec): Cubase can store a chord without one of its type's notes | The owner's `Exercise1-05.cpr` (not in the repository) holds Cmaj7 and Amin7 without the fifth. Cubase shows the full name and plays the fifth. The type gives the name; a missing note isn't damage |
| Names in real projects match what Cubase shows | Inferred | All 120 decode to a name. The owner has compared two, both in GA: the last, `G7/A`, and the G♭ in bar 23, where the scale is B harmonic minor (27 Dec). The table gives G♭ too |
| The chords fit the music | Verified for four projects | Share of note time that falls on the chord's notes: Beat003vs 99%, vocalfun 83%, GA 79%, Ditty 78%. Moving the chords to any other pitch fits worse. BBCSO's four chords don't fit, so they look like leftovers |
| Two chords at one position | Verified (owner, 15 Dec): Cubase accepts two chords at one position, and dragging the chord track to a MIDI or instrument track gives both, overlaid (owner: "I get both clips, overlaid") | GA (`samples/project-sets/GA & Padshop 2-(alt instr 2)-01.cpr`) has a doubled D at bars 11 and 21, read by the old decoder with identical bytes (corrected 24 Dec: its chord track has one track version, not three; the other two belong to the tempo and signature tracks stored inside it). The old code gives the first no length, so only one sounds, but both names export. **No official explanation found:** Steinberg's help covers only how stacked chords are shown (Resolve Display Conflicts), and forum posts report duplicates from recording chords |
| Chord track mute | Verified by one fixture | c34m. The real projects match what the owner said is muted |
| One chord muted on its own | Verified by one chord (26 Dec) | The F in `c35-chords.cpr` carries the same flag as a muted note (`EVENT_MUTED`, 0x20000). None of the other 215 chords in our projects has it. The old reader ignores the flag, so it would import and play a muted chord. It should come in as silence (owner, 26 Dec, question 10) |
| Chord track inside a muted folder | **Unknown** | The old reader ignores the folder, though other tracks take their folder's mute |
| Inactive track versions | Verified (26 Dec): they can be told apart, and the old reader mixed them in | `c35-version.cpr` and `c35-types.cpr` each hold one hidden version. The active version's chords sit on the track itself; the hidden ones sit inside an `MTrackVariation`. The note reader already skips that object, and the same rule works for chords and scales. The old reader, run on `c35-version`, gave both versions' chords, doubled at the same positions |
| Linear time base | **Unknown** how it's stored | None of ours is linear. Steinberg's help lists a time base switch for chord tracks (from search results, 24 Dec) |
| Scale names and roots | Verified | Fourteen scale events in four fixtures. Real projects also hold "Blues 1" and "Melodic Minor" |
| Cubase's own voicing | Verified: can't be copied | It depends on the chord before |
| Voicing settings used for the c35 tests | Verified (owner's screenshots, 26 Dec) | **Piano**, All Options: Adaptive Voicings and Automatic Scales on, all six styles ticked (Triads, Triads with maj9, Triads with maj9 and min9, 4-note chords, 4-note chords (Open Jazz), 5-note chords), Add Root Note on, Duplicate Root and Fatten up off, lowest root C1, lowest note E2, highest note D5. Cubase also has **Basic** (one setting, an octave offset from C3) and **Guitar** (Triads, 4-Note Chords, 3-String Triads, Modern Jazz). What those two do with tensions is **unknown** |
| Notes Cubase writes when a chord is dragged to a MIDI track | Verified (26 Dec): **not always the chord's own notes** | In `c35-types.cpr`, 10 of the 32 match the stored chord exactly. 9 leave notes out, and 13 put in notes the chord doesn't have: Cb9 came out as C, E, G, A, with no D♭. The same C♯11 chord is in bars 7 and 33 and came out differently each time, without its F♯ either time. So these notes can't show what a chord with tensions is. The name Cubase gives the dragged part can. In `c35-types2.cpr` the basic chords all came out right. The tensions were what went missing, and one chord also gained a note |
| Malformed chord data | Verified in the code | One bad chord stops the whole project importing |

## 3. Reading chord names

I ran about 190 spellings through the old parser.

- **Read correctly:** the common forms, including `Cmaj7`, `CM7`, `C△7`, `C-7`, `Cm7(b5)`, `Cø`, `C6/9`, `C13`, `C7b9b13`, `Am7/G`, `B♭` and `N.C.`
- **Refused, but real spellings:**

| Group | Examples |
|---|---|
| Cubase's own | `C7/b9` `C7/♯11` `C7/9` `Csus2/7` `Cmin7/b5` `Cminj7` |
| Short forms | `Cma7` `Cmi7` `C^7` `Co7` `Cø7` `C2` `C7+5` `C7alt` |
| Other notations | `C:maj` `H` (German B), `Do` `Re`, roman numerals |

- **The slash has two meanings, and they can be told apart.** A note letter after it is a bass note. A number, or a sharp or flat and a number, is a tension. Only `C/b9`-style names need care, as `b` is also a note.
- **Cubase's own names can be read two ways** (26 Dec). It names C with a ♯9 "C#9", C with a b9 "Cb9", C with a ♯11 "C#11" and C with a b13 "Cb13", with no slash. Read as text, those are C♯9, C♭9, C♯11 and C♭13. A project stores the root separately, so reading a `.cpr` is safe, but a name typed or written that way isn't. Names the app writes should avoid that form.
- **Text that looks like a chord but may not be one:** `A`, `B`, `C`, `D` and `E` as section names. BBCSO's markers include A to E. All five would count as chords.
- **Lower case is read as major:** `a` is A major. Some people write `a` for A minor.
- **Section names:** "Verse", "Chorus", "Bridge" and "End" are refused correctly. The owner's rule is that the chord before one keeps sounding through it.

**Sharp and flat symbols.** ♯ and ♭ don't exist in Windows-1252, which Cubase 16 uses for markers. Today's app would write them as UTF-8, and the owner's lyric tests show Cubase misreads that. So `A♭` very likely arrives garbled (**inferred**). Names from Cubase are already agreed to be plain text. The plan should write a chord track's names that way whatever their source.

## 4. When a chord ends

| Case | What we know |
|---|---|
| Another chord follows | It ends there (agreed) |
| "X" | Silence until the next chord (agreed) |
| Last chord, from a `.cpr` | Held to the end of the song, or one bar if nothing is later (owner tested). In GA that is one chord for 92 bars |
| Last chord, from MIDI or Cubase markers | The same rule as a `.cpr`: to the end of the song, or one bar if nothing is later (agreed 2026-12-15, [question 2](#10-questions-for-the-owner)). "To the end of its clip", the old rule, gave it no length when the clip ended on it |
| Range starts inside a chord | The chord is written at the range start, as a name and as notes (agreed, owner tested) |
| Clip split or trimmed inside a chord | The chord in force stays (agreed). The old code's last version did this |
| A gap, a muted clip, or a right trim | Notes stop, and an **X** is written there so the names stop too (agreed 2026-12-15, [question 1](#10-questions-for-the-owner)). Where the next clip starts, the chord in force there is written again, as at a range start |
| Range lies wholly inside one chord | The chord counts as content, so the track is written (agreed). Today's check for an empty track doesn't know that |
| Tempo or time signature changes | Positions are in beats, so they don't matter. "One bar" must use the time signature at that point |

## 5. What the DAWs do with what we export

| What | Status |
|---|---|
| Cubase turns markers into a marker track, with the right names and bars | Verified (owner). Cubase's own auto-save from that test also holds all 13 names |
| Cubase ignores text events | Verified (owner) for the text itself. A track holding only text still arrives, with empty parts (owner, 27 Dec) |
| Reason ignores markers and text | Verified (owner) |
| Reason has no chord track | Verified (owner, 16 Dec) |
| Cubase plays two chords at one position, overlaid, when its chord track is dragged to a MIDI track | Verified (owner, 15 Dec) |
| Block chords arrive correctly in Cubase and Reason | Verified (owner) |
| Cubase turns our block chords back into the same chord names | Verified (owner) for ten of c34's shapes. Cdim fails, as it does from Cubase's own notes |
| The same for dim7, ninths, 11, 13 and altered chords | **Unknown**. The new default voicing plays all their notes (question 4), so it can be tested once built |
| Markers survive a **drag** into Cubase, and land at the drop point | Verified (owner, 2026-12-26, studio test 1): dropped at bar 5, C, F#m, Ab and G7 arrived at bars 5, 6, 7 and 8 |
| **Chord markers dragged into a project that already has a marker track** | Verified (owner, 2026-12-26, studio test 1): they join the project's active marker track, mixed with its own markers, and lose the name of the chord track. A chord track exported as markers is always affected when it's the file's first marker track. Block chords are notes, so they aren't |
| Two marker tracks in one file, into a project with none | Verified (owner, 2026-12-26, studio test 1): Cubase makes two marker tracks and keeps their names, "Chords" and "Sections". Verse arrived at bar 5 and Chorus at bar 7 |
| A second trip through the app | Verified: names come back as an ordinary marker track. Nothing in a MIDI file says it was a chord track |

## 6. Every operation

Every row of [APP.md](../APP.md)'s tables, for a tagged chord track. The labels are those of [What was decided so far](#what-was-decided-so-far), where each has its source. **Agreed** is the owner's decision so far; the owner finished the review on 26 December and may still change any. **Assumed**, **Build's reading** and **Suggestion** were never the owner's decision. **Follows** means it comes from an agreed rule and needs no new one: my reading, for the owner to check. **Open** has no answer yet.

### Clips

| Operation | On a chord track | Status |
|---|---|---|
| Move in time | Allowed if it doesn't overlap. Released on another clip, it goes back to its starting lane and time | Overlap refused: agreed 12 Dec. Going back in time as well: agreed 26 Dec (question 11) |
| Copy, Duplicate | The same; a refused copy makes nothing. Duplicate needs room after the clip | No copy: agreed 10 Dec. Overlap: agreed 12 Dec, never tested (8ab) |
| Trim left edge | The chord in force stays | Agreed 12 Dec, never tested (8ab) |
| Trim right edge | The last chord is cut short, with an X where it stops if nothing follows at once | Agreed; the X agreed 2026-12-15 (question 1) |
| Drag an edge outwards, against a neighbour | Stops where it touches the next clip | The owner's expected behaviour, 15 Dec. The old build stopped a snap step short (owner's report) |
| Split | The right half starts with the chord it was cut through | Follows from the left trim |
| Butt | Closes the gap. Can't overlap | Follows |
| Restore full clip | Refused if it would overlap | Agreed 12 Dec, never tested (8ab) |
| Mute clip | Its chords are silent, and an X is written where it starts | Agreed 2026-12-15 (question 1) |
| Delete clip | Leaves silence, like any gap, with an X | Follows; agreed 2026-12-15 (question 1) |
| Move to another track | Only to another chord track. A drag refused by the lane goes back to the lane it started on, and its time follows the mouse | Agreed 9 Dec, clarified 12 Dec |
| Move to New Track | A new chord track with the same export choice | Agreed. For a track's only clip, see the known fault |

### Tracks and workspace

| Operation | On a chord track | Status |
|---|---|---|
| Mute, solo | As any track | Agreed 6 Dec |
| Merge | Only between chord tracks, and refused if anything overlaps. The target keeps its export choice | Agreed; the last part follows |
| Remove, rename | As any track | Follows |
| Reorder | Chord tracks stay at the top. Reordering among themselves | At the top: agreed 6 Dec. Among themselves: agreed 26 Dec |
| Colour | Fixed violet | Agreed 6 Dec, tested (8w) |
| Export channel | Applies to the block chords | Assumed in the plan; owner tested (8w) |
| Drop or import | Joins by name only if it passes the 75% rule. An exact match replaces | 75%: agreed 9 Dec. Exact match: agreed 12 Dec |
| Drop that overlaps | Agreed on 15 Dec: the file's other tracks come in as usual, and its chords go on a new chord track. The owner's alternative: not a valid drop place for the whole file | Agreed for now, 26 Dec (question 3) |
| Choose a tempo map, New | As any track | Follows |

### Ranges, ways out and the rest

| Operation | On a chord track | Status |
|---|---|---|
| Add, move, resize, lock, unlock | As any track | Follows |
| Export whole, **Save This Track**, track arrow | In the chosen form. **Both** gives two tracks | Agreed 6 Dec, tested (8w) |
| Keep positions, rebase, separate files, range arrow | The chord in force is written at the start | Agreed, owner tested |
| **Save Track Ranges** | The same. Added since the old branch, so its empty-track check must count a carried chord | Follows |
| **Trim silence** | Block chords count as content; names alone don't | Follows the old build, which passed |
| Simplify CC data, Omnivocal lyrics | No effect | Follows |
| Mirror mode | Tag and export choice work and carry across; clip edits stay blocked | Agreed, owner tested |
| Undo, save and reopen | The tag, export choice and old position are kept. Needs a new session version | Agreed 6 Dec; kept across a relaunch, tested (8w) |

## 7. What has changed since the old branch

| Change | Effect on the old code or plan |
|---|---|
| Track menu on the colour box | Built separately, without the chord actions. The old menu code can't be merged |
| Dragging one track out, **Save Track Ranges** | Both ask `has_own_events` whether a track has anything. It doesn't count a chord carried in from before, and knows nothing of block chords made at export. Leaving empty tracks out of every range export is a separate roadmap item, with chord rules already agreed in its plan |
| **Trim silence** | A range with no notes or lyrics now keeps its full length if it holds markers. Block chords made at export would have to count as notes |
| Cubase lyrics | Exports now prepare their tracks before building. The old export code would have to fit round that |
| Text encoding | Text from a project is written as Windows-1252, or UTF-8 when it doesn't fit. Chord names should stay plain ASCII |
| Track names | Cubase reads them as Mac Roman. The old second track, "<name> (notes)", would go out as UTF-8, so an accented name would arrive wrong |

A trial merge of the old branch conflicts in seven of the app's source files. It can't be merged, and shouldn't be.

## 8. The old plan and code

### Wrong or missing in the current plan

- It lists the accepted spellings, but not Cubase's own.
- It says the decoding is done. Only 18 shapes are, and the spelling of real projects is unchecked.
- Its agreed rule (6 Dec) says the last chord lasts to the end of its clip. A Cubase marker clip ends on that chord. Replaced by the owner's answer to question 2 (15 Dec).
- It says nothing about track versions, folder mute, a single muted chord or doubled chords.
- Its tagging rule, agreed on 6 December, takes only a track whose events are all markers or text. So a marker track that also holds a key signature or copyright text can't be tagged. The owner changed this on 26 December: such a track can be tagged (question 9).
- It has no table of operations. Section 6 is one.

### Worth reusing

| What | Condition |
|---|---|
| The Cubase byte layout, its notes and the c34 fixtures | Bring across. They exist only on the old branch |
| `decode_chord` and the scale reader in `cpr_format.py` | Add versions and folder mute, and let one bad chord be skipped |
| The parser and voicing in `core/chords.py` | Add the missing spellings. The voicing passed the owner's tests; the new default moves its bass note to between C1 and B1 (question 4) |
| Naming a chord from its stored notes | Replace the table of 18 with a rule that uses the chord type as well as the intervals, as dim7 needs both (section 2) |
| The parser and decoding tests | Yes |
| The tag, sorting, violet look and export choices | The behaviour passed the owner's tests. Rewrite them on today's code, as the old code conflicts with it |
| The clip-rule code | Not as it is. Build them from the table in section 6, once the owner has reviewed it |

### Why it was abandoned

The old branch's `TOMBSTONE.md` gives the full record. In short: chords were put in ordinary clips, every clip edit then needed its own rule, and each rule was found by the owner in testing. The tests were written from the same plan, so they passed.

## 9. Studio tests

Four tests, in Cubase 16. The fourth was added on 26 December, after dim7 turned out to be stored in a way the old decoder misreads. Cut from ten on 24 December, after each was checked against the projects already saved and the owner's earlier results.

- [ ] **1. Names by drag.** In a new empty project, drag `samples/chord-track/facts/3-two-marker-tracks.mid` from the Finder to bar 5. It holds the chords C, F#m, Ab and G7, one per bar, the sections Verse and Chorus, and a bass part.
  - Write down which marker names arrive, at which bars, and on how many marker tracks.
  - If markers arrived, drag the same file in again at bar 13. Do they join the marker track, make a new one, or go missing?
  - If none arrived, use **File ▸ Import ▸ MIDI File** instead and write down the same things.
  - **Result (owner, 2026-12-26):** the drag works. Two marker tracks: "Chords" with the four chord names at bars 5 to 8, and "Sections" with Verse at bar 5 and Chorus at bar 7. The owner's timeline shows these as bars 4 to 7, because of its one-bar offset. 
  - **Second drag, at bar 13 (owner, 2026-12-26):** nothing was lost. The chords joined the existing Chords track, but Sections was duplicated: a second Sections track holds the new Verse and Chorus. Saved as `samples/project-cubase-phases/Tier 4/Cubase 16/c35-markers.cpr`, which shows the same, with every marker on the right bar. The extra test below explains it.
  - **Extra, into a project that already has a marker track (owner, 2026-12-26):** the project had one marker track, "Sections", holding one marker. The chords went into **that** track, beside the marker already there, and the name "Chords" was lost. Verse and Chorus arrived on a second, new "Sections" track. So Cubase puts a file's first marker track into the project's **active** marker track (the one whose box is ticked), whatever either is called, and makes new tracks for the rest. The owner confirmed that it is the active one the same day: with two marker tracks in the project and the second one active, the chords went into the second (`c35-markers-exisiting-marker-track-2.cpr`). Saved as `c35-markers-exisiting-marker-track.cpr`, in the same folder, which shows the same.

  *Decides whether names survive a drag, and what happens when a project has both chords and markers.*
- [ ] **2. `c35-chords`.** In a new project, put one chord in each bar of the chord track. Leave a bar empty if Cubase doesn't offer its chord.

  | Bar | Chord |
  |---|---|
  | 1 | Cdim7 |
  | 2 | C7/9 |
  | 3 | C7/♯9 |
  | 4 | C7/13 |
  | 5 | Eb/Bb, forced to flats as for c34f |
  | 6 | F, then select it and try **Edit ▸ Mute** |
  | 7 | C |

  Save it as `c35-chords.cpr` in `samples/project-cubase-phases/Tier 4/Cubase 16/`, with a screenshot of the chord track beside it. Say whether F could be muted.

  - **Result (owner, 2026-12-26),** read from the saved `c35-chords.cpr`. No screenshot yet.
    - Bars 2, 3, 4 and 7 (C7/9, C7/♯9, C7/13, C) hold the right notes.
    - Bar 6: F is stored as muted, so a single chord can be muted.
    - Bars 1 and 8: Cubase offered B#dim7, not Cdim7. The owner got Cdim7 by forcing the spelling, and put it in bar 8. Both are stored as C, D#, F# and B, but the owner dragged them to a MIDI track and Cubase wrote C, D#, F# and **A**, a true dim7, with a C bass. So the old decoder misreads dim7 (section 2).
    - Bar 5: the notes of Eb/Bb are right. The owner didn't force the flats this time, which is why the file holds no flat spelling. How a forced flat bass note is stored is still unknown; it moves to test 4.
    - Forcing Cdim7 changed one byte of the chord data (byte 3) from `ff` to `00`. The forced sharps in c34b, c34f, c34r and c34t have `01` there. So that byte probably holds the forced spelling (**inferred**).

  *Checks the reading of bigger chords and flat bass notes, and shows how a single muted chord is stored.*
- [ ] **3. `c35-version`.** With `c35-chords` open, use Save As to make `c35-version.cpr` in the same folder. Make a new track version of the chord track, put Am in bar 1 and Dm in bar 2, and save with that version active.

  - **Result (owner's project, read 2026-12-26):** it answers the question. The active version holds Am in bar 1 and Dm in bar 2, then bars 3 to 8 of `c35-chords`. The hidden version holds all eight chords of `c35-chords`. The file keeps the two apart (section 2), so hidden versions can be left out. The muted F is still stored as muted in both.

  *Decides how to leave out hidden versions. No project we have holds one.*

- [ ] **4. `c35-types`.** In a new project, go through the chord types the Chord Editor offers. Put each one that isn't in this list on the chord track, on C, one per bar: maj, min, sus2, sus4, dim, aug, 6, min6, 7, maj7, min7, minj7, min7/b5, dim7, sus2/7. Add Eb/Bb at the end, forced to flats as for c34f. Then drag them all onto a MIDI track. Save it as `c35-types.cpr` in the same folder, with a screenshot of the chord track.

  - **First part (owner, 2026-12-26), incomplete:** "I've saved every MAJOR chord option it offered." The owner will do the others in further projects. Read from `c35-types.cpr`, which holds 32 chords on C, all dragged to a MIDI track:
    - All 32 are stored with the right intervals, checked against the name Cubase gave each dragged part. No new type number appears.
    - Cubase's dragged notes match the stored chord for only 10 of them (section 2). So for chords with tensions, the check has to be the name, not the notes.
    - The old reader would have dropped 25 of the 32, as it had no name for them.
    - Bars 15, 22 and 32 are empty, and bars 33 and 35 repeat the chords in bars 7 and 8.
    - The file also holds the eight `c35-chords` chords as a hidden track version.
  - **Second part (owner, 2026-12-26):** the minor chords "and other variations". The owner reports that "the range of possible chords is restricted with these, and many are spelled in maj/minor form however they're entered". Read from `c35-types2.cpr`, which holds 23 chords, all dragged to a MIDI track:
    - Eb/Bb, forced to flats, is in bar 1. The other 22 are on C: min, min7, min(b9), min6, dim, dim7, dim7/b9, min7/b5/b9, sus4, sus4/7, sus4/7/9, sus2, sus2/7, aug, maj7/♯5, and aug and maj7/♯5 with tensions.
    - 21 of the 23 are stored with the right intervals for the name Cubase gives them. The other two are dim7 and dim7/b9, which need the dim7 correction (section 2).
    - Cubase's dragged notes are the chord's own for 13 of the 23, counting dim7 as corrected. The other 10 all have tensions, and Cubase left some or all of them out.
    - Cubase still names the dragged dim7 part "B#dim7", though its spelling is stored as forced.
    - The eight `c35-chords` chords are in this file too, as a hidden track version.

  *Decides whether every chord type can be read. Cubase's own notes were meant to show what each one really is; for chords with tensions, its name for the chord does that instead.*

- [x] **5. `c36-spelling`** (added 2026-12-27). `6-spelling.mid` turned into chord events: each black-key major and minor chord after C, E and F, some again with other neighbours, and runs of black-key chords. The same 84 bars three times, in C, E and F major, with **Automatic Scales** off.

  - **Why.** The owner's first check of part 1 found G# where Cubase shows A♭. The owner, 2026-12-27: "we already know cubase spellings are influenced by scale, and even more strongly by previous chord". The test was built to show that.
  - **Result (owner's screenshots and project, 2026-12-27):** all 252 chords are spelled the same way every time, whatever the scale or the chord before. The names Cubase gives the dragged parts match the chord track in the screenshots (bars 0 to 92).
- [x] **6. `c36-spelling-types`** (added 2026-12-27). `7-spelling-types.mid`: 16 chord types on all 12 roots, in two different orders, with **Automatic Scales** on.

  - **Result (owner's screenshot and project, 2026-12-27):** 376 chords; Cubase made none for 8 of the 384 bars. 184 chords came up twice, 182 of them after different chords and 148 in different scales. None changed its spelling. The owner agreed the same day that the app follows this table:

    | Chord types | C♯ | D♯ | F♯ | G♯ | A♯ |
    |---|---|---|---|---|---|
    | maj, maj7, maj7/♯5, aug, sus2, sus2/7, sus4/7, minj7 | D♭ | E♭ | G♭ | A♭ | B♭ |
    | 7, sus4 | D♭ | E♭ | F♯ | A♭ | B♭ |
    | min, min6, min7 | C♯ | E♭ | F♯ | G♯ | B♭ |
    | dim, min7/♭5, dim7 | C♯ | D♯ | F♯ | G♯ | A♯ |

    dim7 also writes C as B♯ and F as E♯. Other white keys are plain.
  - **Not reproduced.** The owner, 2026-12-27: "When I saw spelling changes before it seemed to be after the bar with the scale change, but I can't repro it here - even if I turn off the auto scales." In tests 5 and 6, no chord at a scale change (188) or straight after one (187) differs from the table. If it's seen again, keep that project: it would show what the table misses.
- [x] **7. `c36-spelling-bass`** (added 2026-12-27). `8-spelling-bass.mid`: major, minor and 7 chords on all 12 roots, over their other notes. *Shows how Cubase spells a slash bass.*

  - **Result (owner's project, 2026-12-27):** 80 chords, none forced. The app's guess, a flat only beside a flat root, was wrong for 7 of them. Two rules give Cubase's name for all 80:
    - The bass takes the letter of its place in the chord: a third is two letters above the root, a fifth four, a seventh six. So Gm/B♭, C/B♭ and D♭/C♭, not Gm/A♯, C/A♯ and D♭/B.
    - A major chord over its flat seventh is spelled as a 7 chord. This shows only on F♯: F♯/E, though the chord alone is G♭. Cubase also names a 7 chord over its own seventh this way: C7/B♭ comes out as C/B♭.
  - **The app** follows both. It also uses the first for the other chord types' own notes, which is an **assumption**. A bass note outside the chord keeps the old guess. A forced chord writes its bass in the forced spelling: Cubase shows C/A♯ in c34b.
  - Cubase made no chord for bars 3, 5, 16 and 44. Each repeats the chord before it over another bass note, such as D/A then D/F♯.

**Dropped on 24 December:**

| Old test | Why it isn't needed |
|---|---|
| 1 and 2, two separate files | One file answers both. `1-names-and-notes.mid` isn't needed |
| 3, every chord type | Dropped because any combination was thought to be readable from its stored intervals. dim7 showed that's wrong, so it's back as test 4, for the types we haven't seen |
| 4, a base project | Each new project carries its own comparison |
| 7, a muted folder | Rare. Until it's read, the chord track would arrive unmuted, and one click mutes it. A known gap for the plan |
| 8, flat bass notes | One chord in test 2 covers it |
| 9, a linear chord track | Rare. A known gap for the plan: its chords could arrive at the wrong positions |
| 10, spelling in `vocalfun001` | Dropped too soon: the spelling was wrong. Answered by tests 5 and 6 |

## 10. Questions for the owner

Only what the decisions above left open. **The owner agreed all three recommendations on 2026-12-15,** subject to their review of the whole design. **Question 3 was reopened the same day.** On 2026-12-26 the owner answered questions 1 to 4 again, and 5 to 8.

1. **Where a chord stops early, should the names say so?** After a trim, a gap or a muted clip, the block chords go silent, but the last name stays in force in the other app. *Agreed:* write an **X** there, so the names match the notes. *Confirmed 2026-12-26:* "ok".
2. **How long should the last chord of a marker file last, when the file ends on it?** *Agreed:* the rule already agreed for Cubase projects: to the end of the song, or one bar if nothing is later. *Confirmed 2026-12-26:* "ok".
3. **When a dropped file's chords would overlap those already there, what happens to its other tracks?** *Agreed, then reopened:* they come in as usual, and its chords go on a new chord track, as they do when they fail the 75% rule. The owner found this messy. *The owner's alternative, not taken up for now:* such a position is not a valid drop place for the whole file, and the user moves along the timeline to where it is. *The owner, 2026-12-26:* "Yes keep it like that for now - I don't have a better idea yet". Asked which was meant, the owner chose "New chord track", so the 15 December answer stands for now.

**Reopened in the review, answered 2026-12-26:**

4. **Block chord voicing.** New on 26 December: for many chords with tensions, Cubase's own notes leave out the tension or play a different note (section 2). The 7 December decision was to write names "so the notes match what Cubase plays". The old plan gives the owner's reason (8 December): "Cubase's own MIDI export shows what Cubase really means by a name." For these chords, block chords made from the name would be the true chord, and wouldn't match Cubase. *The owner, 2026-12-26:* the tests used Cubase's Piano voicing (section 2). "We should work out one or more voicing schemes - a default that just voices all notes in the chord is a reasonable starting point". On where the notes go: "I dunno, make sensible guessed octave 3 or 4 centre +1 upper, and -1 or -2 under. Right? How would I know how to voice these - Cubase examples give a baseline".
   - *Cubase's baseline (measured 2026-12-26,* on `c35-types`, `c35-types2`, c34r, c34b and c34t, 89 chords, C3 = note 60*):* the bass is always between C1 and B1. The other notes lie between E2 and E4.
   - *Agreed 2026-12-26* ("Yes, use that")*:* the default is every note of the chord once, close together, with the root between F♯2 and F3, and one bass note between C1 and B1 (the root, or the slash bass). The top note is then E4 at most, as in Cubase. The bass sits one or two octaves under the root. *Corrected the same day:* this said it was December's voicing with only the bass moved. It isn't: December stacked tensions above the chord, up to D5, and keeping to E4 puts them inside the octave. Asked again in the later plan (`git show 42dae0b:docs/plans/0.6.0/chord-track.md`, question 5), the owner agreed the same day to build the close voicing and judge it by ear in the rough version.
   - *Agreed 2026-12-26:* this one voicing only for now. Others stay on the roadmap as a later enhancement.
5. **The scale track.** *The owner, 2026-12-26:* "Keep them, they're still useful info if dragged elsewhere, or if user is examining structure in the App." So December's decision stands: a separate, untagged text track, "<name> (scales)".
6. **Two chords at one position,** as Cubase allows. What should the app do with them? *The owner, 2026-12-26:* "Play Both - But we should have a visual/name indication - even if Cubase often doesn't". This changes December's principle that at most one chord is in force. *Agreed 2026-12-26:* one box shows both names, for example "D + G", or "D ×2" when the same chord is there twice, as in GA. A note both chords share is played once. For the plan: that both chords are written again at a range start or after a trim.

**From the studio tests, for the plan:**

7. **Chord markers mix with a project's own markers in Cubase** (test 1). Is that acceptable for the marker export, or should the app do or say something about it? *The owner, 2026-12-26:* "That's fine, it's normal marker drag behaviour, right? - from any MIDI file? - we should just document it". The test supports that: the file dragged was a plain MIDI file, with nothing in it to mark it as the app's.
8. **Several marker tracks in a Cubase project** come into the app as one, with their names lost (section 1). Should the reader keep them apart as part of this feature? *The owner, 2026-12-26:* "You keep separate marker tracks in the App when reading Cubase projects don't you? Just as you allow tracks from multiple files. It's only export/drag-out where the option is an issue - so we need to decide what to do there."
   - Today the app doesn't: only marker tracks from MIDI files stay separate. The reader needs changing to match what the owner expects. In `c35-markers.cpr`, the Chords track would then be all chords, and pass the 75% rule on its own.
   - Export already writes each marker track separately, with its name (run on `3-two-marker-tracks.mid`, 2026-12-26). *Agreed 2026-12-26:* leave that as it is. Cubase then does what test 1 showed.

**Other points, put to the owner and answered on 2026-12-26:**

9. **A marker track that also holds a key signature or copyright text:** it can be tagged. Those extras are ignored when deciding, and kept on the track. The 75% rule still applies.
10. **A single chord muted in Cubase:** it comes in as silence, with an X written there, as for a muted clip. Its name is lost, and the import says how many were muted.
11. **A chord clip released on top of another:** it goes back where it started, same track and same time, with no undo step.
12. **December's assumptions:** the owner agreed three: block chords at velocity 80, reordering chord tracks among themselves, and block chord notes made from the names each time rather than stored.

## How this was checked

- **Read:** `import_smf`, `import_cubase`, `import_dawproject`, `events`, `document`, `export_smf`, `placement`, `mirror` and `ranges` in `core/`; the parts of `session`, `controller`, `timeline`, `track_panel`, `main_window` and `export_panel` that deal with markers, clips, menus and exports; and the old branch's chord code, plans, review, tombstone and checklist.
- **Run:** the old decoder over every Cubase project in `samples/`; the old parser over the spellings in section 3; the old import and export on small marker files; today's split, move, trim, merge, copy and range export on chord names; and the old branch's last version against the decisions, for gaps, muted clips, edges, drops, doubled names, the last chord and Move to New Track.
- **Files, rechecked 2026-12-16** (before the c35 projects were made)**:** the old branch was extracted in full (`git archive 8081677`), with the three large Cubase projects that git ignores (BBCSO, `orchestral-import-test-01`, `Scaler3Test-001(14)`) linked in from this copy. Its whole suite passes: 1420 passed, 3 skipped, all three for Windows only, none for a missing file. Every sample on disk, here and in the old branch, was scanned for marker and text tracks and for chord tracks. The "no sample" claims above hold where they can be checked: no Cubase project has two marker tracks, and no chord track holds the chord types listed in section 2. A single muted chord and a linear chord track can't be searched for, because how Cubase stores them isn't known; studio test 2 covers the muted chord; the linear one is a known gap. Also: the Cubase 13 and 14 projects (`argontest003`, `Scaler3Test-001(14)`) have no chord track; and `FEMALE CHOIR PAD CHORDS.mid` in `samples/reason-check/` is notes only, with no chord names. The c34 projects, Cubase's block-chord exports (`DTracks/c34*.midi`) and the old test files in `samples/chord-track/` exist only on the old branch.
- **Not checked by me:** anything in Cubase, Reason, Scaler or RapidComposer, and anything on Windows. DAW results are the owner's. Steinberg's help pages refused automated reading; the search for an official account of stacked chords (15 Dec) used search results only.
