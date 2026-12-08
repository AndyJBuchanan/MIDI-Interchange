# Build brief: chord track Part B (Cubase chord track reader)

Status: **brief for a build session** (2026-12-08). Part of [the chord track plan](chord-track.md); the plan's "Part B plan", "Findings from the new fixtures" and "Decisions" sections are the authority.

**Read first:** `AGENTS.md`, [chord-track.md](chord-track.md), and `docs/investigation/formats/CUBASE_FILE_FORMAT.md` section 4.12. Build only what is in the plan. If something needs a decision, stop and ask. **Do not commit or push** unless told. **Do not touch Part C** (the colour pop-up).

**Goal:** `import_cubase.py` reads each Cubase chord track as a tagged chord track, plus a scale track. Part A already does everything after that (tagging, sorting to the top, the three export modes, mirroring).

## Step 1: the decoder, in `core/cpr_format.py`, with tests (the gate)

Add chord and scale readers next to `markers()`. All offsets are in an object's body (`o.body_at`). Verified against the fixtures:

- **`MChordEvent`:** f64 tick position at offset 0. The channel byte is at 8. The **root byte is at 9, and the root pitch class is that byte mod 12**. Never use the byte as a note number.
- **`ChordData`** is 20 bytes, one per chord event.
  - **Pairing:** pair each `ChordData` with its event **by containment** (`event.body_at <= chorddata.tag_at < event.end`), not by sort order.
  - **Interval set:** the interval set above the root is the set bits of byte 1 (bit n−1 means n semitones) plus byte 0 flags (`01` adds 9, `02` adds 10, `04` adds 11).
  - **Bass:** byte 5 is `(root − bass) mod 12`, 0 for none, so `bass = (root − byte5) mod 12`.
  - **Not decoded:** bytes 2, 3 and 7. Ignore them and report anything surprising.
- **Chord names are built from the interval set**, not from Cubase's type index, in short ASCII forms our parser reads. Add a function in `core/chords.py` mapping root, interval set and bass to a name:
  - `{4,7}` is the plain root; `{3,7}` is `m`; `{4,7,10}` is `7`; `{4,7,11}` is `maj7`; `{3,7,10}` is `m7`.
  - `{3,6,10}` is `m7b5`; `{3,6}` is `dim`; `{4,8}` is `aug`; `{5,7}` is `sus4`; `{2,7}` is `sus2`.
  - `{2,7,10}` is `7sus2`; `{4,7,9}` is `6`; `{3,7,9}` is `m6`.
  - `{2,4,7}` is `add9` (Cubase calls it "C9"); `{2,3,7}` is `madd9` (Cubase's "Cmin9").
  - `{1,4,7,10}` is `7b9`; `{4,6,7,10}` is `7#11`; `{3,7,11}` is `m(maj7)`.
  - No chord (`00 00 ff ff`) is `X`. A bass adds `/<note>`.
  - Root names use sharps (spelling isn't decoded). See "Spelling" below.
- **Never guess.** A shape not in the table is not named. Before building, dump every distinct shape in the real projects (GA, Ditty, Beat003vs, vocalfun, BBCSO, in `samples/`) and **tell the owner any shape the table doesn't cover**. Add rows only for shapes whose notes you can verify.
- **`MScaleEvent`:** f64 position at offset 0; **root pitch class at offset 9**; then a `CmString` whose text is the scale name ("Major", "Aeolian (nat. minor)", "Harmonic Minor", "Dorian", "Hungarian", "Pentatonic", "No Scale"). Display text is `"<root> <name>"`, for example "E Hungarian" and "C No Scale".
- **Spelling:** in `c34f.cpr` the forced-flat chords (Eb, Ab) carry an extra byte (`fd`, `fc` at `ChordData` offset 7) that the forced-sharp ones lack. Try to confirm that this means "flat spelling". If it is clear, write flat names for those chords. If not, keep sharps and report.

**Tests for step 1** use the fixtures in `samples/project-cubase-phases/Tier 4/Cubase 16/` (note the space; the older tiers use `Cubase16`). Expected chords, one bar (1920 ticks) each unless noted:

| Fixture | Expected |
|---|---|
| `c34` | bars 0–12: C, Cm, C7, Cmaj7, Cm7, Cm7b5, Cdim, Caug, Csus4, C/E, C#m, C#m, X |
| `c34r` | C, C#, D, D#, E, F, F#, G, G#, A, A#, B, Cmaj7, Dmaj7, Gmaj7, Cmaj7, X (17 chords, bars 0–16) |
| `c34b` | C/E, C/G, C/A#, C/D, C/F#, D/F#, D/A, G/B, C, X |
| `c34t` | bar 0 C6, 1 Cm6, 2 Cadd9, 4 Cmadd9, 7 Csus2, 8 C7sus2, 9 C7b9, 10 C7#11, 11 Cm(maj7), 12 X |
| `c34f` | five chords at bars 0, 1, 3, 4, 5: Eb, Ab, D#, G#, X |
| `c34c` | chords C, C#, D, D#, E, F, X; scales C Major, C Aeolian (nat. minor), C Harmonic Minor, C Dorian, E Hungarian, C Pentatonic at bars 0–5 |
| `c34`, `c34s`, `c34f` | scale events: read the names from `c34.png`, `c34s.png` and `c34f.png` and check; don't assume |

- **Check against Cubase's own notes.** `samples/project-cubase-phases/DTracks/c34r.midi`, `c34b.midi` and `c34t.midi` are Cubase's block chords, played with the Piano library, Adaptive Voicings and Add Root Note. For each bar, the pitch classes in Cubase's notes (ignore doubled notes and octaves) must all be in our chord's pitch classes. Our chord may have **extra notes only for the fifth in C7b9 and C7#11**, which Cubase's Open Jazz voicing leaves out.
- **Gate:** if any fixture chord doesn't decode to its expected name, **stop and report with the bytes**. Don't build step 2 on a partly understood decode.

## Step 2: the reader, in `core/import_cubase.py`

- **Find chord tracks:** `MChordTrackEvent` objects (not in `cf.TRACK_EVENTS`, so check how `cf.track_name` and `cf.track_state_flags` behave on them; the track is named "Chord Track" in the fixtures). Each chord event belongs to the chord track whose span contains it.
- **One tagged track per chord track:** `Track(role='chords', chord_export='text', auxiliary=True)`, one `Clip`, named after the Cubase track, `original_name` set, same pattern as the "Markers" track at `import_cubase.py:~337`.
- **Event type is a single constant** at the top of the module, **starting at `marker`** (owner's lean; undecided; the owner will compare in practice). Chord text goes in the event text; times through the existing `_ticks()`.
- **Mute:** from the track's state flags, as for other tracks (`c34m` is muted).
- **Placement:** make sure the track ends up at the top and `chord_origin` is its index in the source's track list. Look at `chords_first` (`document.py:218`), `set_chord_role` (`document.py:523`), and where imported tracks are added to the workspace, so an imported chord track behaves like a tagged one.
- **Scale track:** per chord track, a separate **untagged auxiliary track named `"<chord track name> (scales)"`** with one **text** event per scale (`"E Hungarian"`) at its position. Skip it when there are no scale events.
- **Warnings:** remove "Chord track events are not imported". If chords are skipped because the shape isn't named, warn with the count. Don't add a scale-events warning (they are imported).
- **Don't change** anything else in the reader. Markers, other tracks and the other warnings stay as they are.

## Step 3: tests, docs

- **Import tests** (follow `tests/test_import_cubase.py`): role, `chord_export == 'text'`, event count, positions, names, mute (`c34m`), scale track present for `c34c` and `c34s`.
- **Real-world projects** import with a chord track each and every chord name parses with `chords.parse_chord`. The 2026-11-16 counts were GA 19, Ditty 42, Beat003vs 45, vocalfun 10, BBCSO 1; **recheck them rather than trust them**.
- **Part A behaviour on an imported track:** tag status, sorted to the top, exports as text, as blocks and as both (reuse the `win` fixture from `test_ui_assembly`; never build a `MainWindow()` by hand).
- **Mirror:** import a Cubase chord project twice in mirror mode and check the tag and export mode carry over (follow `tests/test_mirror_mode.py`).
- **Regression:** the rest of the Cubase import tests must pass unchanged, except any that expected the old chord warning (none found by grep, but run the suite).
- **Docs:** README (Cubase direct import reads the chord track), `DEVELOPMENT.md`, `samples/README.md` (rows for the new fixtures and `DTracks/`), `CUBASE_FILE_FORMAT.md` section 4.12 (mark what you verified), and a `TEST_CHECKLIST.md` section: import each fixture and compare with its screenshot, the muted case, the mirror case the owner reported failing, and a compare of `marker` against `text` events for the owner to decide. Mark the checklist boxes unticked.
- **Run the full suite four times** (`.venv/bin/python -m pytest -q`). Currently 1120 passed, 3 skipped.

## Report back

What was built, the gate result, any shapes the table doesn't cover, whether the spelling byte is confirmed, the suite results, and what you left alone.
