# Reason probe songs

Small songs saved in Reason 14.1 for working out the `.reason` format. Each
r-file changes one thing from the file before it. A `.mid` with the same name is
Reason's own MIDI export of it. What they showed is in the
[format notes](../../docs/investigation/formats/REASON_FILE_FORMAT.md). Preserve
the original files and filenames.

The songs start from an empty song at 120 BPM, 4/4. The End marker is set after
the last note, because Reason's export stops there.

| File | Step |
| --- | --- |
| r01 | Empty song, no tracks |
| r02 | One instrument track, one note clip, one note: C3 (MIDI 60), velocity 100, bar 1 beat 1, one beat long |
| r03 | The note moved to beat 2 |
| r04 | Its velocity changed to 64 |
| r05 | Its pitch changed to D3 |
| r06 | Its length changed to two beats |
| r07 | A second note: E3, velocity 90, bar 2 beat 1, half a beat |
| r08 | Track renamed `Lead`, clip renamed `Riff` |
| r09 | r08 saved again with no change |
| r10 | Clip moved to bar 5 |
| r11 | Clip's start trimmed by one beat |
| r12 | Clip's end trimmed by one sixteenth |
| r13 | Clip muted |
| r14 | Clip unmuted, track muted |
| r15 | Track unmuted; a second note lane added, with one clip, and muted |
| r15e | r15 with a different instrument on the track |
| r16 | Lane unmuted; a mod wheel move and a pitch bend in the clip with notes |
| r17 | Tempo clip on the Transport track, bars 3 to 18, at 90 BPM. The song's 120 applies outside it |
| r18 | The same clip as a ramp: 120 at bar 3 to 90 at bar 5 |
| r19 | Time signature clip, 3/4, bars 5 to 23. The song's 4/4 applies outside it |
| r20 | A second instrument track with one clip |
| r20s | r20 with the new track soloed in the sequencer |
| r20x | r20 with it soloed in the mixer |
| r21 | A drum machine track with a one-bar pattern, not converted to notes |
| r22 | That pattern converted to notes in Reason |
| r23 | A Player device on the first track |
| r24 | Blocks on. Block 1 (two bars) holds one note, A3, on a `Lead` lane, and is placed at bars 25 and 27 |
| r26 | Six mod wheel lines, from straight to the strongest curve, rising and falling |
| r27 | Pitch bend at full strength both ways, with the strongest curves |

There is no r25: it was to test embedded samples, but factory sounds aren't
embedded in a song.

`mute-tests` has clips, lanes and Blocks that overlap and are muted in different
ways. `rampy` is a larger song.
