# Feature: lyrics from Cubase projects

Status: **agreed by the owner** (2026-12-13). Still to be reviewed for missing cases by a fresh session, and not to be built until the owner says so. For 0.6.0, on its own branch, `feature/cubase-lyrics`, from `release/0.6.0`.

## What changes

1. **Lyrics come in with the notes** when a Cubase 16 project is opened directly. Today only those in a MIDI file do.
2. **Pronunciation can come in as a separate text track,** behind a flag in the code. Whether it's on is decided once the owner has seen real examples.
3. **Source Info says what was left out,** with lyrics and score symbols no longer mixed together.

## Behaviour

### Lyrics

- **They match Cubase's own MIDI export:** same text, same position, and each lyric just before the note it's sung on. That export is the baseline (owner, 2026-12-13): do what it does unless there's a compelling reason not to.
- **Spacing:** a space follows each whole word and the last syllable of a split one. An unfinished word has none: "twin", then "kle ".
- **A word held over several notes** is written once, on the first. A range, trim or split that starts on a later note has no lyric there, as with lyrics from a MIDI file today.
- **They belong to the clip,** like its notes. They move, copy, trim, split, mute and export with it. Words hidden by a trimmed part stay hidden, and come back with **Restore full clip**.
- **Muted notes:** the note isn't imported, as now, but its lyric is. That's what Cubase's export does.
- **A lyric with no note at its position** is kept.
- **Accented letters** are written as Latin-1, as Cubase's export does, because that's the only form Cubase reads correctly. UTF-8 arrives as "cafÃ©" (owner's test, 2026-12-13).
  - **A word that Latin-1 can't hold,** such as one in Japanese or with a curly apostrophe ("don’t"), is written as UTF-8. The app shows it correctly and nothing is lost, but Cubase will garble it. What Cubase's own export does with these isn't known (manual check 7).
  - The stray zero byte Cubase adds after an accented word isn't copied. It looks like a fault in its export.
- **Any track counts,** not only Omnivocal ones, if its lyrics are stored in this form.
- **A lyric that can't be read** is left out and reported. It never stops the notes coming in.
- **Verses need no rule.** A second verse is more lyrics further along the timeline (owner, 2026-12-13).

### Pronunciation track

With the flag on, each track whose lyrics have a pronunciation gets a second track directly below it.

| | |
|---|---|
| **Name** | "Omnivocal Reeve (pronunciation)" |
| **Contents** | One text event for each lyric, at the same position. No notes, so it's a meta track. |
| **Text** | The sounds with spaces between them. "Living" gives `l ih v ih ng`. |
| **Clips** | One for each part that has any, with the same position, length, trims, name and mute |
| **Track mute and solo** | Copied from the vocal track, so a soloed vocal doesn't silence it |
| **Type of event** | Text, not lyrics, so a singing app doesn't take it for words to sing |

It's an ordinary track after that. Nothing links it to the vocal: moving one leaves the other where it is.

Cubase stores the sounds in two notations:

| Word | Mnemonic | X-SAMPA |
|---|---|---|
| Living | `l ih v ih ng` | `l I v I N` |
| the | `dh ah` | `D V` |
| star | `s t aa r` | `s t A r\` |

The mnemonic one is used (owner, 2026-12-13). It's the notation the Omnivocal beta showed in brackets, as in "Kettles[k eh]".

**The flag:** it's on while the owner tests the branch, so there's something to judge. The owner then picks the setting it ships with, before the feature merges. It has no control in the app. It may become a setting if a settings page is made.

### Source Info

| Project has | What it says |
|---|---|
| Lyrics, all read | Nothing |
| Pronunciation, flag off | "The pronunciation stored with lyrics is not imported" |
| Lyrics that couldn't be read | "Some lyrics could not be read and are not imported" |
| Score symbols or articulation texts | Today's message, and only for these |
| Lyrics from the Omnivocal beta in Cubase 15 | "Lyrics made with the Cubase 15 Omnivocal beta are not imported" |

The language stored with each lyric isn't imported or mentioned.

## Decisions

| Decision | Who and when |
|---|---|
| Spaces as Cubase exports them | Owner, 2026-12-13. Confirmed by the export of `vocalfun001(16)`. |
| Held words aren't repeated after a cut | Owner, 2026-12-13 |
| No rule for verses | Owner, 2026-12-13 |
| Pronunciation as a separate text track, behind a flag; on or off decided from examples | Owner, 2026-12-13 |
| Lyrics on muted notes are kept, as Cubase's MIDI export does. That export is the baseline unless there's a compelling reason otherwise. | Owner, 2026-12-13, changing the earlier answer once the export was seen |
| Accents written as Latin-1 | From the owner's test, 2026-12-13, and the baseline rule. UTF-8 for words Latin-1 can't hold is a suggestion the owner hasn't seen yet. |
| Beta lyrics aren't read, but are reported | Owner, 2026-12-13 |
| The pronunciation track's name, place, mute and solo, and the mnemonic notation | Owner agreed with the plan, 2026-12-13 |

**Not in this feature:** editing lyrics, the beta's lyrics, articulations as text (a separate idea), and a settings page.

## What was checked

Code read: `core/import_cubase.py`, `core/cpr_format.py`, `core/events.py`, `core/placement.py`, `core/mirror.py`, the rules at the top of `core/export_smf.py`, the lyric drawing in `ui/timeline.py`, and [APP.md](../../APP.md).

- **All 69 lyrics in `vocalfun001(16).cpr` match Cubase 16's MIDI export of it exactly,** in text (with the spaces) and position. In the export, every lyric comes before its note.
- Omnivocal Reeve and Omnivocal Sophie each have 11 muted notes, which aren't in the export. None has a lyric.
- The beta's lyrics can be told apart: of all the `.cpr` samples, only `Beat003vs.cpr` has text stored that way (20 notes). The exception is `orchestral-import-test-01.cpr`, which was too big for the check and wasn't scanned.

**From the owner's small project,** `samples/project-cubase-phases/Tier 5/lyrics-test.cpr` (Cubase 16.0.5), against its MIDI export:

| Question | Result |
|---|---|
| The middle syllable of a long word | Confirmed. "won-der-ful" is `syllableType` 1, 2, 3, and exports as "won", "der", "ful ". |
| Accented letters | UTF-8 in the project. The export has Latin-1 and a stray zero byte: `63 61 66 E9 20 00`. Cubase reads Latin-1 back correctly, and not UTF-8 (owner's screenshots of `accent-test.mid`: café, naïve, über). |
| A lyric on a muted note | **Exported,** though the note isn't: "silent " at both places |
| Words hidden by a trimmed part | Not tested: the project has no trimmed part. It doesn't change the design, because the app already leaves out text outside a clip's edges. |

The stored pronunciation is whatever Cubase worked out, right or wrong. It gives "café" as `k ae f`, without the last sound, and "cafe" as `k ah f ey`. The app brings it in as it is.

## Every operation in APP.md

"As now" means the same as for lyrics from a MIDI file. The last column applies only with the flag on.

| Operation | Lyrics | Pronunciation track |
|---|---|---|
| Move, copy, duplicate, butt a clip | As now: they travel with it | Stays put. Its clips can be moved the same way. |
| Trim, split, restore | As now. A held word isn't repeated after the cut. | Unaffected by a cut to the vocal |
| Mute or delete a clip | As now | Unaffected. A part muted in Cubase arrives muted on both. |
| Move to another track or New Track | As now | Its clips can be moved to the vocal track, which joins the two |
| Mute, solo a track | As now | Has its own. Soloing the vocal in the app silences it. |
| Merge, remove, reorder tracks | As now | Not removed or moved with the vocal |
| Rename, colour, export channel | No effect on lyrics | Its own. An export channel does nothing, as it has no notes. |
| Drop or import | A drop on a matching track brings the lyrics too, and replaces an identical clip as now | Matches a track of its own name, or is new. Several projects laid end to end line up by track position, so an extra track in one can shift its later tracks. |
| Choose a tempo map, New | No change | No change |
| Add, move, lock a range | No change | Joins every range, like any new track |
| Export whole or ranges, Save This Track, Save Track Ranges, drag out | As now: each lyric inside exports | One more track in the file, with text and no notes. On its own, a file of text only. |
| Trim silence | Lyrics count as content, so a range's content can start or end at one | Text doesn't count as content. Alone, the track is kept at its full length. |
| Mirror mode | Each save brings the lyrics as they are then | Comes back with each save, matched by name. If the vocal loses its lyrics, the track goes. |
| Undo, save and reopen | Nothing new. A session saved before this keeps its clips without lyrics until the project is imported again. | Nothing new |

## How to build it

### How Cubase stores a lyric

A lyric is an `MScoreEvent`, framed among the part's events. `decode_part_events` steps over these today and only counts them.

| Where | What |
|---|---|
| Body + 2 | f64 position in ticks, from the part's content start |
| Body + 36 in Cubase 16 (+ 32 in the 15.0.10 file) | Property list, read by `_props`. `rAcS` holds a `CmAttribCollection`. |
| Inside that | `ScLyricAttrib` is a lyric. `ScTextAttrib` and `ScCoordAttrib` are articulations and symbols (all 669 in the BBCSO file). |

`ScLyricAttrib` is named records ([format notes](../../investigation/formats/CUBASE_FILE_FORMAT.md), section 2.5):

| Record | Use |
|---|---|
| `plainText` | The word or syllable |
| `syllableType` | 0 whole word, 1 first, 2 middle, 3 last |
| `phonemeSegment` | A list, one entry for each sound, with `xsampa` and `mnemonic` strings. These end with a byte order mark to strip. |
| `duration`, `isDurationSet`, `language`, `lineLocation`, `lineType`, `voiceLyricLineNumber`, `Visibility`, `SuppressPlayback` | Not used |

### Steps

1. **`core/cpr_format.py`**
   - `decode_part_events` also collects the `MScoreEvent` objects it steps over, in `info`.
   - A small reader for the named records, and a function that returns a score event's lyric (position, text, syllable type, sounds), or None if it isn't one. Find `ScLyricAttrib` through the objects the walker has already parsed, not by searching bytes.
2. **`core/import_cubase.py`**
   - `_clip_events` adds lyrics to `out` **before** the notes, so that the sort puts each lyric ahead of its note. Use the same position conversion as the notes, so linear time base works.
   - `mido` holds meta text as Latin-1. So a word that fits Latin-1 goes in as it is, and any other goes in as its UTF-8 bytes read as Latin-1. `display_text` already shows both correctly (tried on five words). Don't use `encode_meta_text`, which always writes UTF-8.
   - Catch errors for each lyric on its own.
   - Return the pronunciation events beside the clip's events. Shared parts are kept in `shared`, so both go in, and both get the shift for a part extended before its content.
   - Build the second track from them. Don't add it to `track_names`, which lists Cubase's own tracks.
   - The flag is a constant at the top of the file, plus a `pronunciation` argument that defaults to it, so tests can use both settings.
   - Split the score warning as in the table above, and add the beta one: a note whose properties hold a `CmString` that isn't empty.

Nothing changes in the model, the session file, the export code or the window.

## Tests

In `tests/test_import_cubase.py`, with the `verify` helper, which skips a file that isn't there:

- Every lyric in `vocalfun001(16).cpr` equals its `.midi` export, in text and position, and comes before its note.
- No lyric on the later notes of a held word.
- `Beat003vs`: same notes as before, no lyrics, and the beta message.
- BBCSO: no lyrics, the symbols message, and no beta message.
- Flag off: no extra track, and its message. Flag on: tracks named and placed as above, text not lyrics, the same clip positions, trims and mutes.
- A muted or soloed vocal passes that on to its pronunciation track.
- `Tier 5/lyrics-test.cpr` against its export: the same words and positions, with "silent" there twice and its notes absent. The accented word is compared without the stray byte. Pronunciation: `k ae f` and `k ah f ey`.
- Built by hand, as no sample has them: a lyric with no note, words that Latin-1 can't hold (a curly apostrophe, Japanese), shown correctly in the app, and a damaged lyric that leaves the notes intact.
- Trim, split and range export of an imported clip keep the right words.
- The saved session keeps the lyrics.
- Mirroring: a second read matches both tracks by name.

Run the full suite four times.

## Documents, on the feature branch

- **README:** the Cubase row in the table of what each project brings, and the **Lyrics** note.
- **[APP.md](../../APP.md):** the **Lyrics** paragraph, the flag under "In the code, with no control", and **Features**.
- **[Cubase format notes](../../investigation/formats/CUBASE_FILE_FORMAT.md):** sections 4.13 and 4.15, what the lyric records hold, and the stray zero byte in section 6.2.
- **[TEST_CHECKLIST.md](../../development/TEST_CHECKLIST.md):** the steps below.
- **[Interop findings](../../investigation/INTEROP_FINDINGS.md):** Cubase 16 reads lyrics in a MIDI file as Latin-1, not UTF-8.
- **Samples:** commit `Verify/vocalfun001(16).midi`, and `lyrics-test.cpr` and `lyrics-test.midi` from `Tier 5/`. Leave out its `Auto Saves` folder.
- **When finished:** remove the roadmap entry, and delete this plan.

## Manual checks for the owner

For **Being tested now**. The builder tries each step first, or marks it "not tried".

1. Open `vocalfun001(16).cpr`. The words show under the notes on the five Omnivocal tracks.
2. Drag an Omnivocal track into Cubase. The words arrive on the right notes.
3. Split a vocal clip and move one half. Its words go with it.
4. Look at the pronunciation tracks in the app, then drag one into Cubase and into Reason. Note what each does with it, then decide whether the flag ships on or off.
5. Mirror the project, change a word in Cubase and save. The new word appears.
6. Open `Beat003vs.cpr`. Source Info says its lyrics aren't imported.
7. Open `lyrics-test.cpr` and drag its track into Cubase: "café" arrives with its accent. Then, in Cubase, change a word to "don’t" with a curly apostrophe (Option-Shift-]), save, and export the MIDI file. Keep both files, so we can see what Cubase writes.

## Building it

**Recommended model: Sonnet 5.5**, for the owner to confirm. The storage format is already worked out, the change is mostly in two files, and Cubase's own export gives an exact check of the result. Build it in one part, in a separate session.
