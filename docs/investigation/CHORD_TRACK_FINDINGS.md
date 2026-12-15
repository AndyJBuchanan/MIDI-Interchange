# Chord track: what we know, and what we don't

Gathered 2026-12-14 on `release/0.6.0` at `a4d23b9`, before any new plan. No app code was changed. The [chord track plan](../plans/0.6.0/chord-track.md) and the abandoned branch `feature/chord-track` were treated as claims to check.

**The labels:**

- **Verified:** checked against the real thing: a real project or DAW export, the owner's own test, or the code run here.
- **Inferred:** the evidence points that way, but nobody has checked it directly.
- **Unknown:** no evidence either way.

"Old code" means the abandoned branch at `490549a`, run in a scratch copy. Nothing in this document was tested in a DAW by me; DAW results are the owner's.

**Corrected the same day.** The first version asked the owner again about things decided in December, and recommended a design that would have undone them. [What was decided so far](#what-was-decided-so-far) now comes first, and the questions and tests hold only what those decisions leave open.

**The design is open again.** The decisions recorded here are the starting point, not settled. The owner will review all of them before the plan is written, including the three answered on 2026-12-15, and may change any of them. "Agreed" in this document means agreed so far.

**Answered 2026-12-15.** The owner agreed all three recommendations in [section 10](#10-questions-for-the-owner), subject to their review. Sections 4 and 6 show them as agreed so far. The [studio tests](#9-studio-tests) are still to run.

Sections: [What was decided so far](#what-was-decided-so-far) · [What matters most](#what-matters-most) · [How chords get in](#1-how-chords-get-in) · [Cubase's stored chords](#2-how-cubase-stores-chords) · [Reading names](#3-reading-chord-names) · [Chord ends](#4-when-a-chord-ends) · [What the DAWs do](#5-what-the-daws-do-with-what-we-export) · [Every operation](#6-every-operation) · [Changes since the old branch](#7-what-has-changed-since-the-old-branch) · [The old plan and code](#8-the-old-plan-and-code) · [Studio tests](#9-studio-tests) · [Questions, answered](#10-questions-for-the-owner)

## What was decided so far

These are the owner's decisions between 6 and 12 December, taken from the old branch's documents and checked against them line by line on 2026-12-15. They are where the new design starts, for the owner to review. As the [chord track plan](../plans/0.6.0/chord-track.md) says, the design itself is open again, and any of them may change.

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
| What a chord track is | A track holding chord names as marker or text events, carrying a chord role. At any moment at most one chord is in force | Agreed 6 Dec; the one-chord principle 12 Dec | Plan: What a chord track is; Clip rules: The principle |
| Two ways in | Tag a track yourself, or read a Cubase `.cpr`, which makes the track already tagged | Agreed 6 Dec | Plan: What a chord track is |
| Tagging | Any track whose events are **all** marker or text events, from any source, and at least 75% chord names. X counts as a chord name. Checked once, at tagging, not on later edits | Agreed 6 Dec. Tested (8w) | Plan: lines on tagging; Decisions: Tag rule |
| A track that can't be tagged | Its tag item is greyed out, with the reason as the tooltip only (for example "Only 12 of 40 events are chord names") | Agreed 6 Dec, from testing | Plan: Decisions |
| Names that aren't chords | Skipped in block chords, with a count in the status bar. The chord before keeps sounding through them | Agreed 6 Dec ("Confirmed") | Plan: What a chord track is; Decisions |
| Look and place | Fixed violet, a CHORDS tag, colour picker disabled. Always at the top of the list, in the window and in exports. Untagging puts the track back where it was | Agreed 6 Dec. Tested (8w) | Plan: Look, Ordering |
| Several chord tracks | Allowed, kept in their order at the top | Agreed 6 Dec | Plan: Ordering |
| Reordering chord tracks among themselves | Allowed | **Assumed** | Plan: Ordering; Defaults I'm assuming |
| What the lane shows | On marker export: chord boxes with names. On block chords: the notes, with each chord's name as a small label, "what you see is what exports" | Agreed 6 Dec | Plan: What the workspace shows |
| Where the preview's notes come from | Made from the names, not stored, so renaming a chord updates them | **Assumed** | Plan: What the workspace shows; Defaults |
| The marker row | A tagged track's names leave the marker row and show only on its lane. Untagging puts them back | Agreed 6 Dec. Tested (8w) | Plan: What the workspace shows |
| Exports | Marker events (the default), block chords, or both. The names are always written as markers, even those that came in as text. The clips keep their own event type. Applies to whole and range exports, **Save This Track** and drags | Agreed 6 Dec; markers always 12 Dec. Three choices tested (8w); always-markers never tested (8ab) | Plan: Export mode, Decisions; Clip rules §5 |
| Start of a range | The chord in force at the range start (X included) is written there, unless a chord starts exactly there. Text that isn't a chord isn't carried. The block chords are cut to the range and sound from its start | Agreed 6 Dec. Tested (8w groups 5 and 5b) | Plan: Decision on range start |
| Gaps and X | Silence | Agreed 6 Dec | Plan: Export mode |
| Last chord, from markers or text | "To the end of its clip or range". Replaced on 15 December (question 2) | Agreed 6 Dec, then replaced | Plan: Export mode |
| Last chord, from a Cubase project | Held to the song end, the latest end of the project's other imported tracks, or one bar after the last chord if nothing is later. The bar uses the time signature there | Agreed 8 Dec | Plan: Part B decisions |
| Voicing | One fixed rule, no options: close position from the root around C3, tensions above, and one bass note an octave below the root (or the slash bass) | Agreed 6 Dec. Tested (8w) | Plan: Export mode |
| Velocity 80 | Fixed | **Assumed** | Plan: Export mode ("assumed"); Defaults |
| Channel of the block chords | The track's export channel | **Assumed** in the plan; tested by the owner (8w: channel 1, then 5) | Plan: Export mode; Checklist 8w |
| Names from Cubase | Short plain text (`Cm7b5`, `C/E`, `X`), written from the stored chord shape, so the notes match what Cubase plays (Cubase's "C9" becomes `Cadd9`) | Agreed 7 Dec. Tested (8x) | Plan: Part B decisions |
| Scale names from Cubase | A separate, untagged text track, "<name> (scales)", that follows the chord track's mute | Agreed 7 and 8 Dec | Plan: Part B decisions |
| Other clips | A clip from an ordinary track can't go on a chord track, and a chord clip can't go on an ordinary track. Between chord tracks, move, copy and merge are allowed | Agreed 9 Dec. Mostly run (8aa), problems found | Refusals |
| A chord clip to a new track | Makes a new tagged chord track with the same export choice. Refused on 9 December, allowed on 12 December | Agreed 12 Dec. Never tested (8ab) | Clip rules §4 |
| Overlap | Refused for move, copy, Duplicate, drop, Merge Into, Move Clip to Track and **Restore Full Clip**. Touching is allowed. A drop that covers a clip exactly replaces it | Agreed 12 Dec. Never tested (8ab); failed in use | Clip rules §1 |
| Trimming the left edge | The chord in force at the new edge stays | Agreed 12 Dec, from the owner's test comment. Never tested (8ab) | Clip rules §2; Checklist 8aa |
| A drag refused by the lane | The clip goes back to the lane the drag **started on**. Its time still follows the mouse | Agreed 9 Dec, clarified 12 Dec | Refusals: D5; Clip rules §3 |
| A refused copy-drag | Makes no copy and leaves no undo step | Agreed 10 Dec ("Yes, make no copy") | Refusals: D5 |
| A drag released on top of another clip | Goes back to its starting lane **and time**, with no undo step | **Build's reading** | Clip rules: How the build reads the plan |
| Dragging a clip edge out over a neighbour | Refused, and the edge jumps back to where the drag began | **Build's reading.** The owner's report on it: "clips do not trim out as far as needed when next to a clip" | Clip rules: How the build reads the plan; Tombstone item 6 |
| What that edge should do | Stop at the neighbour | **Suggestion** (the tombstone's) | Tombstone: If chords are ever tried again |
| A dropped file whose chords overlap | Brings in nothing, not even the file's other tracks. Replaced on 15 December (question 3) | **Build's reading** | Clip rules: How the build reads the plan |
| A file dropped in | Its track joins a chord track of the same name only if it could be tagged itself; otherwise it becomes a new track | Agreed 9 Dec | Refusals |
| Mirror mode | Tagging and the export choice work while mirroring and carry across re-imports. A Cubase chord track is tagged again on every re-import. Clip moves and drops stay blocked | Agreed 6 and 9 Dec. Tested (8w) | Plan: Mirror mode; Refusals: D6 |
| Saved sessions | The tag, the export choice and the original position are kept. Old sessions holding overlapping chord clips: "don't care, the feature is not shipped" | Agreed 6 and 12 Dec. Kept across a relaunch: tested (8w group 7) | Plan: Decisions; Clip rules §1 |
| **Not in this feature** | Converting to an ordinary note track and editing chords ("Not part of the chord track feature"); voicing options and reading chords from clip names (enhancements) | On the [roadmap](../ROADMAP.md) as later work, noted 6 Dec. The plan listed the first two as assumptions | Roadmap: Later; Plan: Defaults |
| Where its actions are | On the track menu, on the colour box | Roadmap. The track menu has since been built on `release/0.6.0` (#34) | Roadmap |

**How far the clip rules got.** The first round (9 December) was mostly run in 8aa, and problems were found. The second round (12 December: overlap, left trim, drag return, new track, always markers) was built in `490549a`, **failed in use, and 8ab was never run**. The owner's verdict was "it simply breaks all over the place". The tombstone warns that this general report "wasn't taken further": only the edge drag and Move to New Track were reproduced, "Don't assume they are all of it." So the conflicts listed below are the ones found, not all there are.

### Where the old build was wrong or conflicted

I ran the last version of the old code (`490549a`) against the decisions.

| What the old build did | Against | Status |
|---|---|---|
| A clip edge dragged past its neighbour jumps back to where it began | The owner's report: "clips do not trim out as far as needed when next to a clip". Refusing the drag was the build's reading. The tombstone suggests stopping at the neighbour; that isn't agreed | Run: from bar 2.3, dragged past bar 3, it went back to 2.3 |
| A drop whose chords would overlap brings in **nothing**, not even the file's other tracks | Never decided. The build session read "changes nothing" that way. A chord track that fails the 75% rule becomes a new track instead, so the two rules differ | Run: the file's Bass track was refused too. Answered: [question 3](#10-questions-for-the-owner) |
| Names and notes disagree at a gap. The notes stop, but the last name stays in force in the other app | "Gaps are silence", and names should match the block chords | Run, with a gap and with a muted clip. Answered: [question 1](#10-questions-for-the-owner) |
| Two names at one position are both exported, but only the second sounds | One chord in force at a time | Run. Real: GA has two |
| The last chord of a marker file makes no notes | It should sound, as it does from a Cubase project | Run. Answered: [question 2](#10-questions-for-the-owner) |
| Move to New Track on a track's only clip adds an undo step and shows no change | The owner: it "does not move the clip to a new track" | Run. Ordinary tracks do the same; it's on the roadmap as a known fault |
| Scale names go out as text | Cubase ignores text, so they arrive nowhere. That is the decision so far, for the owner's review | Read in the code |
| Only 18 chord shapes have names | "Every chord must parse" | Run |

### What was never considered

Cubase track versions, a chord track in a muted folder, a single muted chord, chord shapes outside the test projects, and a marker file that ends on its last chord. None of the old plans mention them.

## What matters most

1. **The old code loses the last chord of a real Cubase marker file.** In all but one of our Cubase exports the marker track ends exactly on the last marker, so the last chord would have no length and make no notes. I ran the old code on a file that ends that way, and it lost the chord. The old test files were hand-made with a spare bar at the end, which hid it.
2. **The old reader knows only 18 chord shapes.** It drops any other, including a plain dim7 and a true ninth (with its seventh). It warns, but the chord is gone.
3. **The old parser can't read Cubase's own spelling.** `C7/b9`, `Csus2/7`, `Cmin7/b5` and `Cminj7` are how Cubase shows chords, and all four are refused. Cubase uses the slash for tensions as well as bass notes.
4. **Sharps and flats from real projects may be wrong.** `vocalfun001` reads as D#, G# and A# while its scales are E♭ and B♭ major. What Cubase shows there hasn't been checked.
5. **The clip rules were found one at a time.** Section 6 now gives every operation its answer so far. The three cases that had none were [put to the owner](#10-questions-for-the-owner) and agreed, subject to their review.

## 1. How chords get in

| What | Status | Evidence |
|---|---|---|
| Cubase's MIDI export leaves the chord track out | Verified | GA, Ditty and `vocalfun001` have chord tracks; their exports hold no chord names |
| Cubase writes markers into the first track, with the tempo | Verified | Every marker export in `samples/` (indy, i-summer, BBCSO, c22, c24 to c26) |
| That track usually ends on its last marker | Verified | indy, BBCSO, c22, c24, c25 and c26. The exception is i-summer, which ends later; how it was made isn't recorded |
| Markers from `.cpr` and DAWproject files also end on the last one in our app | Verified | Run on indy: last marker and clip end are both at beat 196 (`.cpr`) and 164 (DAWproject) |
| Chord markers and section markers from Cubase share one track | Inferred | Its exports have one marker track. No sample has two marker tracks in the project |
| A key signature or copyright text on the marker track blocks tagging | Verified | Run with the old code: "Only a track that holds just markers or text can be a chord track" |
| Scaler 2 writes chord names as markers in the same file as its notes | Inferred | [Scaler forum](https://forum.scalermusic.com/t/drag-doesnt-seem-to-include-slash-notes-for-midi-markers/7661): an option, which left out the slash part |
| Scaler 3 and RapidComposer: whether, where and how they write chord names | **Unknown** | No sample. If the names share a track with notes, the old tagging rule refuses that track |
| DAWproject files from Cubase carry chords | Verified: no | GA, Ditty and indy hold no chord elements |
| Reason has chord names to read | **Unknown** | No evidence found of a chord track in Reason |
| Dragging chords from Cubase's chord track to the Finder or the app | **Unknown** | Asked in the 0.4.0 plan; no answer recorded |

## 2. How Cubase stores chords

The byte layout is in section 4.12 of the old branch's `CUBASE_FILE_FORMAT.md`. I ran its decoder over every Cubase project in `samples/`. Its chord tests also pass, except one that needs a file missing from my copy.

| What | Status | Evidence |
|---|---|---|
| Position | Verified | Eight fixtures with screenshots. Off-grid positions are kept: `vocalfun001` has chords a few ticks off the bar |
| Root note | Verified | All 12 roots in c34r |
| Slash bass | Verified for sharps | Nine slash chords in c34b, and Cubase's notes agree |
| Slash bass written with flats | **Unknown** | The old reader assumes it follows the root's spelling |
| Notes of the 18 known shapes | Verified | Fixtures, and Cubase's own "Chords to MIDI" notes for c34r, c34b and c34t |
| Every other type and tension | **Unknown** | dim7, 7sus4, true ninths, 11, 13, #9, b13, 7#5 and 6/9 appear in no project we have |
| "X", no chord | Verified | Ten in the fixtures |
| Spelling forced to a flat | Verified | Two chords only, Eb and Ab in c34f |
| Spelling of a chord nobody forced | **Unknown** | See [What matters most](#what-matters-most), 4. Cubase may take it from the scale |
| Names in real projects match what Cubase shows | Inferred | All 120 decode to a name. Only GA's last, `G7/A`, was compared by the owner |
| The chords fit the music | Verified for four projects | Share of note time that falls on the chord's notes: Beat003vs 99%, vocalfun 83%, GA 79%, Ditty 78%. Moving the chords to any other pitch fits worse. BBCSO's four chords don't fit, so they look like leftovers |
| Two chords at one position | Verified, it happens | GA has a doubled D at bars 11 and 21. The first gets no length, so only one sounds, but both names export |
| Chord track mute | Verified by one fixture | c34m. The real projects match what the owner said is muted |
| One chord muted on its own | **Unknown** | No sample |
| Chord track inside a muted folder | **Unknown** | The old reader ignores the folder, though other tracks take their folder's mute |
| Inactive track versions | Inferred, a fault | Chord tracks can have versions ([Sound On Sound](https://www.soundonsound.com/techniques/cubases-track-versions)). The old reader takes every chord found inside the track, so it would mix in the hidden ones. The note reader already avoids this |
| Linear time base | **Unknown** | None of ours is linear. Whether Cubase offers it for a chord track isn't known |
| Scale names and roots | Verified | Fourteen scale events in four fixtures. Real projects also hold "Blues 1" and "Melodic Minor" |
| Cubase's own voicing | Verified: can't be copied | It depends on the chord before |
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
| Cubase ignores text events | Verified (owner) |
| Reason ignores markers and text | Verified (owner) |
| Block chords arrive correctly in Cubase and Reason | Verified (owner) |
| Cubase turns our block chords back into the same chord names | Verified (owner) for ten of c34's shapes. Cdim fails, as it does from Cubase's own notes |
| The same for dim7, ninths, 11, 13 and altered chords | **Unknown**, and it decides nothing: the voicing is agreed |
| Markers survive a **drag** into Cubase, and land at the drop point | **Unknown.** The steps for it were written but never run |
| Two marker tracks in one file | **Unknown** |
| A second trip through the app | Verified: names come back as an ordinary marker track. Nothing in a MIDI file says it was a chord track |

## 6. Every operation

Every row of [APP.md](../APP.md)'s tables, for a tagged chord track. The labels are those of [What was decided so far](#what-was-decided-so-far), where each has its source. **Agreed** is the owner's decision so far; the owner will review every row and may change any. **Assumed**, **Build's reading** and **Suggestion** were never the owner's decision. **Follows** means it comes from an agreed rule and needs no new one: my reading, for the owner to check. **Open** has no answer yet.

### Clips

| Operation | On a chord track | Status |
|---|---|---|
| Move in time | Allowed if it doesn't overlap. Released on another clip, it goes back to its starting lane and time | Overlap refused: agreed 12 Dec. Going back in time as well: build's reading |
| Copy, Duplicate | The same; a refused copy makes nothing. Duplicate needs room after the clip | No copy: agreed 10 Dec. Overlap: agreed 12 Dec, never tested (8ab) |
| Trim left edge | The chord in force stays | Agreed 12 Dec, never tested (8ab) |
| Trim right edge | The last chord is cut short, with an X where it stops if nothing follows at once | Agreed; the X agreed 2026-12-15 (question 1) |
| Drag an edge outwards, against a neighbour | No agreed answer. The owner reported that clips "do not trim out as far as needed when next to a clip". The old build refused the drag (build's reading); the tombstone suggests stopping at the neighbour | Open |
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
| Reorder | Chord tracks stay at the top. Reordering among themselves | At the top: agreed 6 Dec. Among themselves: assumed |
| Colour | Fixed violet | Agreed 6 Dec, tested (8w) |
| Export channel | Applies to the block chords | Assumed in the plan; owner tested (8w) |
| Drop or import | Joins by name only if it passes the 75% rule. An exact match replaces | 75%: agreed 9 Dec. Exact match: agreed 12 Dec |
| Drop that overlaps | The file's other tracks come in as usual, and its chords go on a new chord track, as when they fail the 75% rule | Agreed 2026-12-15 (question 3) |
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
- Its tagging rule, agreed on 6 December, takes only a track whose events are all markers or text. So a marker track that also holds a key signature or copyright text can't be tagged. That is a point for the owner's review, not a fault in the plan.
- It has no table of operations. Section 6 is one.

### Worth reusing

| What | Condition |
|---|---|
| The Cubase byte layout, its notes and the c34 fixtures | Bring across. They exist only on the old branch |
| `decode_chord` and the scale reader in `cpr_format.py` | Add versions and folder mute, and let one bad chord be skipped |
| The parser and voicing in `core/chords.py` | Add the missing spellings. The voicing passed the owner's tests |
| Naming a chord from its stored notes | Replace the table of 18 with a rule that covers every combination |
| The parser and decoding tests | Yes |
| The tag, sorting, violet look and export choices | The behaviour passed the owner's tests. Rewrite them on today's code, as the old code conflicts with it |
| The clip-rule code | Not as it is. Build them from the table in section 6, once the owner has reviewed it |

### Why it was abandoned

The old branch's `TOMBSTONE.md` gives the full record. In short: chords were put in ordinary clips, every clip edit then needed its own rule, and each rule was found by the owner in testing. The tests were written from the same plan, so they passed.

## 9. Studio tests

One session in Cubase 16. The MIDI files are in `samples/chord-track/facts/`. Save new projects and screenshots in `samples/project-cubase-phases/Tier 4/Cubase 16/`. If Cubase doesn't offer something, write "not offered" and carry on.

Five tests from the first version are gone, because the owner had already tested or decided what they asked: ♯ and ♭ symbols, bigger chords back to chords, GA's block chords, GA's names, and dragging chords out of Cubase. Files 2, 4 and 5 aren't needed.

- [ ] **1. Names by drag.** In a Cubase project that already has a marker track, drag `1-names-and-notes.mid` from the Finder to bar 5. Do C, F#m, Ab and G7 arrive as markers, and at which bars?
  *Decides whether names survive a drag or need File ▸ Import.*
- [ ] **2. Two marker tracks.** In an empty project, import `3-two-marker-tracks.mid`. Is there one marker track or two? It holds a chord track and a Sections track.
  *Decides what happens when a project with both markers and a chord track is exported whole.*
- [ ] **3. `c35-types`.** On the chord track, add every chord type the Chord Editor lists, all on C, one per bar. Then add C7 with each tension it offers, one per bar. End on a chord, not X. Take a screenshot.
  *Decides whether every chord can be read.*
- [ ] **4. `c35-base`.** C, F, G, C in bars 1 to 4. Start each of the next five from this one, with Save As.
- [ ] **5. `c35-version`.** Make a second track version of the chord track, holding Am, Dm, Em, Am. Save with it active.
  *Decides how to leave out hidden versions.*
- [ ] **6. `c35-mute-one`.** Mute only the F chord.
  *Decides whether single chords can be muted, and how to tell.*
- [ ] **7. `c35-folder`.** Put the chord track in a folder and mute the folder.
  *Decides whether the folder's mute applies.*
- [ ] **8. `c35-flats`.** Change the chords to Eb/Bb, Ab/C, Bbm7 and C, forcing flats as you did for c34f. Take a screenshot.
  *Decides how a flat bass note is stored.*
- [ ] **9. `c35-linear`.** Only if the chord track has the musical/linear switch: change the tempo to 90 at bar 3, then switch it to linear.
  *Decides whether linear chord tracks exist.*
- [ ] **10. Spelling.** Open `vocalfun001(16).cpr` and take a screenshot of its chord track. The app reads C, D#, F7, G#, A#, C, D#, F7, G#, A#. Does Cubase show those, or flats?
  *Decides whether spelling must follow the scale.*
- [ ] **11. Other apps.** From Scaler 3 and from RapidComposer, save a short progression as MIDI, with a seventh and a slash chord in it. Turn on any option to include chord names.
  *Decides whether their chord names can be tagged.*

## 10. Questions for the owner

Only what the decisions above left open. **The owner agreed all three recommendations on 2026-12-15,** subject to their review of the whole design.

1. **Where a chord stops early, should the names say so?** After a trim, a gap or a muted clip, the block chords go silent, but the last name stays in force in the other app. *Agreed:* write an **X** there, so the names match the notes.
2. **How long should the last chord of a marker file last, when the file ends on it?** *Agreed:* the rule already agreed for Cubase projects: to the end of the song, or one bar if nothing is later.
3. **When a dropped file's chords would overlap those already there, what happens to its other tracks?** *Agreed:* they come in as usual, and its chords go on a new chord track, as they do when they fail the 75% rule.

## How this was checked

- **Read:** `import_smf`, `import_cubase`, `import_dawproject`, `events`, `document`, `export_smf`, `placement`, `mirror` and `ranges` in `core/`; the parts of `session`, `controller`, `timeline`, `track_panel`, `main_window` and `export_panel` that deal with markers, clips, menus and exports; and the old branch's chord code, plans, review, tombstone and checklist.
- **Run:** the old decoder over every Cubase project in `samples/`; the old parser over the spellings in section 3; the old import and export on small marker files; today's split, move, trim, merge, copy and range export on chord names; and the old branch's last version against the decisions, for gaps, muted clips, edges, drops, doubled names, the last chord and Move to New Track.
- **Not checked:** anything in Cubase, Reason, Scaler or RapidComposer, and anything on Windows. Steinberg's help pages refused automated reading, so nothing here rests on the manual.
