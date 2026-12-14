# Cubase progressive fixtures

Small Cubase projects that each differ from the previous file by one change,
for reverse-engineering the native `.cpr` format. The steps are below; what they
showed is in the [format notes](../../docs/investigation/formats/CUBASE_FILE_FORMAT.md),
which also list the projects still wanted (section 7).
Preserve the original files and filenames.

Each tier has a `Cubase15` (15.0.30) and a `Cubase16` (16.0.5) folder, saved
from the same steps. The project starts at 120 BPM, 4/4, with one Padshop
instrument track.

## Tier 1 (2026-11-14)

- `c01`–`c09.cpr`: the tier 1 steps. Each changes the file before it:

  | File | Step |
  | --- | --- |
  | c01 | Empty project, no tracks |
  | c02 | One instrument track, one MIDI part, one note: C3 (MIDI 60), velocity 100, bar 1 beat 1, one beat long |
  | c03 | The note moved to beat 2 |
  | c04 | Its velocity changed to 64 |
  | c05 | Its pitch changed to D3 |
  | c06 | Its length changed to two beats |
  | c07 | A second note: E3, velocity 90, bar 2 beat 1, half a beat |
  | c08 | Track renamed `Lead`, part renamed `Riff` |
  | c09 | c08 saved again with no change |

- `c02-1.cpr`: `c02` with a one-bar display offset (the project starts with a
  blank bar before bar 1). Every other file has offset 0.
- `c02.midi`, `c07.midi`: Cubase MIDI exports of the whole project, with Export
  Inserts off. The 15 and 16 exports are byte-identical.

All files are `RIF2` (64-bit chunk sizes). `c09` is `c08` saved again without
changes; the 53–66 bytes that differ are per-save noise to filter out of
other diffs.

## Tier 2 (2026-11-14)

Cubase 16.0.5 only (tier 1 showed the musical encoding matches 15).
`c10`–`c18.cpr`, with MIDI exports for the ✱ steps (`c10`, `c12`, `c13`,
`c14`, `c16`, `c17`, `c18`). c10 moves the part to bar 5; c11 trims its start by
one beat and c12 its end; c13 mutes the part; c14 mutes the track instead. The c12 end trim is one sixteenth, so the part is
1.2.3 long (bars.beats.sixteenths) from 5.2. c15 is an independent copy at bar
9; c16 a shared copy there. c17 adds a MIDI track (not an instrument track) on
channel 2; `c17s` and `c17m` are c17 with the Lead track soloed and with
the MIDI track muted. c18 puts both tracks in a folder; `c18fm` is c18 with
the folder muted. `c18is` is c17 with the
instrument track moved To New Instrument Stack instead (only instrument tracks
can be stacked, so the stack holds one track and the MIDI track stays outside).

## Tier 3 (2026-11-15)

Cubase 16.0.5. `c19`–`c26.cpr`, with MIDI exports for c19–c22 and c24–c26.
Built on tier 2 (the Lead track keeps its bar 9 copy; the MIDI track is on
channel 2). c19 jumps to 90 BPM at bar 3, and c20 makes that a ramp from bar 3 to bar 5. c21
changes to 3/4 at bar 5. c22 adds markers `Verse` (bar 2) and `Chorus` (bar 6),
and c23 a cycle marker `Intro` over bars 1 to 3. c24's CC1 ramp and pitch bend, and c25's program change and
sustain, are in the MIDI track's part at bar 1. c26 switches the Lead track to
linear time base.

## Tier 5 (2026-12-13 and 2026-12-14)

Lyrics, Cubase 16.0.5, each with its MIDI export.

- `lyrics-test`: one Omnivocal track with two parts. A three-syllable word ("wonderful"),
  "café" in one part and "cafe" in the other, and a lyric on a muted note.
- `lyrics-test-2`: two tracks with notes off the grid, the second on linear time base.
  "don’t" with a curly apostrophe, "cœur" and "歌", which the export writes as "?".
- `held-sounds`: six tracks. "Omnivocal 01" has "twinkle" over three notes, with a hyphen typed
  on the second. Tracks A to E came in from a test MIDI file: A to D have lyrics with sounds
  in brackets already, and E has words only.

## Verify (2026-11-15)

Real projects from the user's spot test. Committed: `Beat003vs.cpr` (15.0.30;
Omnivocal lyric properties, varied mixer tail), `seqtest-001.cpr` (16.0.5; a
drum and a melodic Pattern Editor track) and `vocalfun001(16).cpr` (16.0.5;
Omnivocal score lyrics, a Drum Track, an ARA Synthesizer V track; its MIDI
export was added 2026-12-13). Kept local
and ignored by git (size): BBCSO Woodwinds (15.0.10, 25 MB), an orchestral
project (15.0.5, 173 MB) and Scaler3Test (14.0.20). Tests skip files that are
absent.
