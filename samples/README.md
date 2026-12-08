# Samples

Test fixtures and reference files. Tests that need a file skip when it is
absent, so the suite runs on a fresh clone; the local-only files make it more
thorough on the machine that has them.

| Folder | In git | What it holds |
| --- | --- | --- |
| *(top level)*, `assembly/`, `complex-matching/`, `cubase-check/`, `non-synthetic/` | yes | MIDI files for import, export, assembly and song-matching tests |
| `project-sets/` | yes | Cubase projects with their MIDI and DAWproject exports ([README](project-sets/README.md)) |
| `project-cubase-phases/` | yes, except three large Verify projects | Cubase fixture tiers (c01–c26) and real "Verify" projects ([Cubase plan](../docs/plans/cubase-import.md)). `Verify/` keeps BBCSO, orchestral-import-test and Scaler3Test local (large; ignored by name) |
| `chord-track/` | yes | Small stand-in files for the chord track checklist (TEST_CHECKLIST 8w): chord names as markers and as text, a 75% case, a too-few case and a spellings file. Made for the checklist, not from a DAW |
| `project-cubase-phases/Tier 4/Cubase 16/` | yes | The chord track fixtures (note the space in `Cubase 16`), each with a screenshot: `c34` (13 chords, two scales), `c34s` (c34 with C Major and A Aeolian scales), `c34m` (c34 muted), `c34f` (forced flat and sharp spellings: Eb, Ab, D#, G#), `c34r` (all 12 roots, then Cmaj7s), `c34b` (slash chords), `c34t` (more chord types), `c34c` (scale names) |
| `project-cubase-phases/DTracks/` (`c34r.midi`, `c34b.midi`, `c34t.midi`) | yes | Cubase's own "Chords to MIDI" block chords for c34r, c34b and c34t (Piano library, Adaptive Voicings, Add Root Note), used to check the chord decoding |
| `reason-probe/` | yes | The Reason r-series (r01–r27, saved for decoding, with their Reason MIDI exports and screenshots), `mute-tests` and `rampy` ([Reason plan](../docs/plans/reason-import.md)) |
| `reason-check/` | yes | Real Reason songs with Reason's own MIDI export: the import is compared with each export. Also two assembled MIDI files from the Reason interop findings |
| `local/` | **no** | Files tests use when present but too big to commit (`local/reason/Oct08…`, 58 MB) |
| `_archive/` | **no** | Material not kept in the repo, gathered to be archived elsewhere: the Reason 5–14 songs used for the format probe, re-saved and scratch Cubase files, stray exports, `Auto Saves` and `Track Pictures` folders |

Rules:

- A file a test depends on goes in a committed folder, or in `local/` if it is too big (over about 50 MB, GitHub's warning size).
- Scratch exports, auto-saves and re-saves don't stay in fixture folders: move them to `_archive/` or delete them.
- Cubase `Auto Saves/` folders are ignored everywhere.
