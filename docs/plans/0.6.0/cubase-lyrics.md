# Feature: lyrics from Cubase projects

Status: **design agreed by the owner** (2026-12-14). Fresh sessions reviewed it on 2026-12-13 and, after the pronunciation part was redesigned, on 2026-12-14. The owner's answers are included. Not to be built until the owner says so. For 0.6.0, on its own branch, `feature/cubase-lyrics`, from `release/0.6.0`.

## What changes

1. **Lyrics come in with the notes** when a Cubase 16 project is opened directly. Today only those in a MIDI file do.
2. **The pronunciation of each word comes in with it,** shown under the word. A new export tick box, **Include pronunciation**, sends it on to Cubase 16.
3. **Source Info says what was left out,** with lyrics and score symbols no longer mixed together.
4. **Accents and special characters:** words from a Cubase MIDI export show correctly in the app, and a marker or track name with a curly apostrophe no longer stops exporting or saving.

## Behaviour

### Lyrics

- **They match Cubase's own MIDI export:** same text, same position, and each lyric just before the note it's sung on. That export is the baseline (owner, 2026-12-13): do what it does unless there's a compelling reason not to.
- **Spacing:** a space follows each whole word and the last syllable of a split one. An unfinished word has none: "twin", then "kle ".
- **A word held over several notes** is written once, on the first. A range, trim or split that starts on a later note has no lyric there, as with lyrics from a MIDI file today.
- **They belong to the clip,** like its notes. They move, copy, trim, split, mute and export with it. Words hidden by a trimmed part stay hidden, and come back with **Restore full clip**.
- **Muted notes:** the note isn't imported, as now, but its lyric is. That's what Cubase's export does.
- **A lyric with no note at its position** is kept.
- **Any track counts,** not only Omnivocal ones, if its lyrics are stored in this form.
- **A lyric that can't be read** is left out and reported. It never stops the notes coming in.
- **Verses need no rule.** A second verse is more lyrics further along the timeline (owner, 2026-12-13).

### Accents and special characters

Cubase's project stores words as UTF-8, which holds any language. Its MIDI export writes them as **Windows-1252**, an older form for Western European languages, and Cubase reads accents back in that form, not UTF-8.

| Word | What Cubase exports | What the app writes |
|---|---|---|
| café, naïve, über | Windows-1252 | The same |
| don’t (curly apostrophe), cœur | Windows-1252 | The same |
| 歌 | "?" in the MIDI file. The word is correct in the Cubase project itself (owner, 2026-12-13). | UTF-8, so the word isn't lost. Cubase is expected to show it wrongly if this MIDI is taken back in, as it did with UTF-8 accents, but that hasn't been tested (manual check 3). |

- **An accent stored as a separate character** is joined to its letter first, so it fits Windows-1252.
- **Stray zero bytes:** Cubase adds one or more after a word with special characters. It looks like a fault in its export, so they aren't copied.
- **In the app:** text that isn't UTF-8 is now shown as Windows-1252, and zero bytes at its end aren't shown. Today "don’t" from a Cubase MIDI export shows wrongly. Only what's shown changes: the bytes of an imported MIDI file are still exported exactly as they came.
- **Accepted:** a capital accented letter directly before a curly apostrophe or similar ("CAFÉ’S") shows wrongly, because those two bytes are also valid UTF-8. It still exports correctly.

**The fault being fixed with this** (owner agreed, 2026-12-13): a marker from a project with a character outside Latin-1, such as "don’t", makes MIDI export and saving the session fail. A track name like that makes export fail. Markers and unchanged track names from a project now follow the table above. A name edited in the app is still written as UTF-8, as now.

### Pronunciation

Cubase stores the sounds of each word as well as its spelling. They belong to the word, so they always follow the vocal (owner, 2026-12-13).

- **Where they're kept:** in the lyric itself, in brackets after the word: `Living[l ih v ih ng]`. So whatever happens to a clip happens to its sounds too. There's no second track.
- **Why brackets:** Cubase 16 reads them. The owner imported a file with deliberately wrong sounds, "cat[d ao g]", and Cubase used them. Sounds in a separate text event beside the lyric were ignored (2026-12-14).
- **Notation:** Cubase stores two, and the mnemonic one is used, as in the test and the Omnivocal beta:

| Word | Mnemonic | X-SAMPA |
|---|---|---|
| Living | `l ih v ih ng` | `l I v I N` |
| the | `dh ah` | `D V` |
| star | `s t aa r` | `s t A r\` |

- **They're whatever Cubase stored,** right or wrong. It gives "café" as `k ae f`, without the last sound, and "cafe" as `k ah f ey`.
- **A word with no stored sounds,** such as 歌, has no brackets.
- **If a word's sounds can't be read,** the word still comes in, without any of its sounds, and Source Info says so. That includes a sound with no mnemonic form, or one with a bracket in it.
- **Spacing** is as for the words: "twin[t w ih ng]", then "kle[k ah l] ".

**In the lanes,** the word shows without its brackets, with the sounds on a line below it, dimmer.

| Lane height | Shows |
|---|---|
| 68 pixels (the normal height) or more | Words, with their sounds below |
| 40 to 67 | Words only |
| Under 40 | Neither, as now |

- **The notes make room:** where sounds show, the note area ends above the two lines, so low notes don't run through them. At the normal height that leaves the notes about 24 of their 44 pixels. Other tracks, and lanes showing words only, are as now.
- **Words stay level:** if any clip on a track has sounds, all its words go on the upper line, including words without sounds and those from a MIDI file.
- **A clip's last word and its sounds stop at the clip's edge.** Today a last word can run up to 200 pixels past it, over the next clip. This applies to lyrics and text from any file.
- **On a greyed track,** the sounds use the existing fainter grey, so they still differ from the words.

The exact height can change once the owner has seen it.

**The tick box** sits beside **Simplify controller data**, which is renamed **Simplify CC data** to save space (owner, 2026-12-14). The summary beside them ("8 of 8 tracks…") shortens with "…" when the row is tight, and its tooltip has the full text. So the new box doesn't make the window's narrowest width any larger:

| **Include pronunciation** | What's exported |
|---|---|
| Off (default) | Words only, the same as Cubase's own MIDI export |
| On | The sounds too, in brackets, for Cubase 16. Other apps would show the brackets as part of the word. |

- **It applies to every way out:** **Save MIDI…**, the drag tile, range arrows, track handles, **Save This Track…** and **Save Track Ranges…**.
- **It's off after a restart,** like **Simplify CC data**, so a forgotten tick doesn't put brackets into another app's lyrics. **New** leaves it as it is, like the other export settings.
- **It's greyed when no clip has sounds.** The tick is kept, and its tooltip says why it's greyed.
- **It changes only lyrics read from a Cubase project.** Lyrics from a MIDI file are always exported as they came, and shown as they are, even if they have brackets of their own. So a file exported with the sounds and brought back in shows the brackets, and the tick box doesn't remove them. Accepted.

### Source Info

| Project has | What it says |
|---|---|
| Lyrics, all read | Nothing |
| Lyrics that couldn't be read | "Some lyrics could not be read and are not imported" |
| Words whose sounds couldn't be read | "The pronunciation of some lyrics could not be read and is not imported" |
| Score symbols or articulation texts | Today's message, and only for these |
| Text in the **Text** field of notes, which is where the Cubase 15 Omnivocal beta kept its lyrics | "Text stored on notes, such as Cubase 15 Omnivocal beta lyrics, is not imported" |

The language stored with each lyric isn't imported or mentioned.

## Decisions

All are the owner's, 2026-12-13 unless dated.

| Decision | Notes |
|---|---|
| Cubase's MIDI export is the baseline unless there's a compelling reason otherwise | So lyrics on muted notes are kept. This changed an earlier answer, once the export was seen. |
| Spaces as Cubase exports them | |
| Held words aren't repeated after a cut | |
| No rule for verses | Asked again after the review's question about stacked lines; the answer stands |
| Sounds always follow the vocal, so they're kept inside the lyric | 2026-12-13 and 2026-12-14. Replaces the separate track and the flag agreed earlier. |
| Shown under the word; **Include pronunciation** tick box, off by default | 2026-12-14 |
| The notes make room for the sounds, words stay level, and a clip's last word stops at its edge | 2026-12-14, from the second review |
| A word whose sounds can't be read still comes in | 2026-12-14, from the second review |
| **Simplify controller data** becomes **Simplify CC data** | 2026-12-14 |
| No allowance for an older version of the app opening a newer session | 2026-12-14. Sessions aren't meant to carry between versions that way. |
| Beta lyrics aren't read, but are reported, with the wording above | Reading them is on the roadmap as a suggestion |
| The fault with special characters in markers and track names is fixed here | |

**Details the owner was told about and hasn't objected to:** the tick box being off after a restart and greyed when there are no sounds, and text being shown as Windows-1252.

**Not in this feature:** editing lyrics or sounds, the beta's lyrics, articulations as text (a separate idea), and a settings page. Nor is the fault where a lyric or text event of exactly 128 bytes stops a saved session reopening: it's too unlikely to matter. If it's ever wanted, the easy fix is to pad such a text to 129 bytes (owner, 2026-12-14).

## What was checked

Code read: `core/import_cubase.py`, `core/cpr_format.py`, `core/events.py`, `core/placement.py`, `core/mirror.py`, `core/document.py`, `core/export_smf.py`, `interchange/readers.py`, `ui/controller.py`, `ui/export_panel.py`, `ui/session.py`, the lyric drawing in `ui/timeline.py`, and [APP.md](../../APP.md).

| Project | Result against Cubase 16's MIDI export |
|---|---|
| `Verify/vocalfun001(16).cpr` | All 69 lyrics the same, in text and position. Every lyric comes before its note. Two tracks have 11 muted notes each, none with a lyric. |
| `Tier 5/lyrics-test.cpr` | All 10 the same. It has a three-syllable word, an accent, and a lyric on a muted note. |
| `Tier 5/lyrics-test-2.cpr` | 6 of 8 the same, with notes off the grid on both tracks and linear time base on one. The other two are 歌: correct in the project, but "?" in the exported MIDI file. |

- **Every lyric is at exactly its note's position,** off the grid and on linear time base too, where both are in seconds.
- The tempo of `lyrics-test-2` is 120, so no linear sample with lyrics has another tempo. The notes' conversion is already tested at others, and lyrics use the same one.
- **Text on notes:** of all the `.cpr` samples, only `Beat003vs.cpr` has any (20 notes).
- **Sounds in brackets** were tested by the owner with whole words on an Omnivocal track in Cubase 16.
- **The fault was reproduced** by putting such names into a sample project: a marker "don’t" stops export and saving, and track names "don’t" and "歌" stop export.

**Not tested:**
- Split words with sounds in brackets, such as "twin[t w ih ng]" and "kle[k ah l] " (manual check 5).
- Words hidden by a trimmed part, shared copies, parts extended before their content, and muted parts. Lyrics use the same handling as the notes in these.
- Lyrics in languages other than English. Every sample lyric is marked English.
- Lyrics in a RIFF project file (older projects re-saved in Cubase 16).
- Whether Cubase reads a curly apostrophe or "œ" back correctly (manual check 3).

## Every operation in APP.md

"As now" means the same as for lyrics from a MIDI file. The sounds are part of the lyric, so wherever a lyric goes, they go.

| Operation | Lyrics and their sounds |
|---|---|
| Move, copy, duplicate, butt a clip | As now: they travel with it |
| Trim, split, restore | As now. A held word and its sounds aren't repeated after the cut. |
| Mute or delete a clip | As now |
| Move to another track or New Track | As now. The tick box still applies, as it goes by the file a clip came from, not its track. |
| Mute, solo, merge, remove, reorder tracks | As now |
| Rename, colour, export channel | No effect |
| Drop or import, files end to end | As now. A drop on a matching track replaces an identical clip, sounds included. No extra tracks, so matching and end to end work as before. |
| Choose a tempo map | No change |
| New | No change. The tick stays as it is. |
| Add, move, resize, lock a range | No change |
| Export whole or ranges, separate files | Each lyric inside exports, with its sounds only if the box is ticked |
| Save This Track, Save Track Ranges, drag out | The same |
| Trim silence | Lyrics count as content, so a range's content can start or end at one. The box makes no difference to where it's cut. |
| Simplify CC data | No effect |
| Mirror mode | Each save brings the words and sounds as they are then, including a pronunciation corrected in Cubase. The box can be changed while mirroring, like the other export settings. |
| Undo | Nothing new. The box isn't undone, like the other export settings. |
| Save and reopen | Words and sounds are saved with the clip. The box isn't. A session saved before this keeps its clips without lyrics until the project is imported again. |

## How to build it

### How Cubase stores a lyric

A lyric is an `MScoreEvent`, framed among the part's events. `decode_part_events` steps over these today and only counts them.

| Where | What |
|---|---|
| Body + 2 | f64 position from the part's content start: ticks, or seconds in a linear part |
| Body + 28 + `wk.w` | Property list, read by `_props`. `wk.w` is the tag width: 8 in RIF2 files, 4 in RIFF. **Don't go by the Cubase version:** `orchestral-import-test-01.cpr` is 16.0.5 and RIFF. `rAcS` holds a `CmAttribCollection`. |
| Inside that | `ScLyricAttrib` is a lyric. `ScTextAttrib` and `ScCoordAttrib` are articulations and symbols (all 669 in the BBCSO file). |

`ScLyricAttrib` is a u32 count and that many named records ([format notes](../../investigation/formats/CUBASE_FILE_FORMAT.md), section 2.5):

| Record | Use |
|---|---|
| `plainText` | The word or syllable |
| `syllableType` | 0 whole word, 1 first, 2 middle, 3 last |
| `phonemeSegment` | The sounds. Type 2, list kind `0x0005`, which the format notes don't describe yet: a u32 count, then for each sound a u32 record count and its records, `xsampa` and `mnemonic`. These strings end with a zero byte and a byte order mark to strip. The list can be empty, and the whole record can be missing, as it is for 歌. |
| `duration`, `isDurationSet`, `language`, `lineLocation`, `lineType`, `voiceLyricLineNumber`, `Visibility`, `SuppressPlayback` | Not used |

### Steps

1. **`core/events.py`**
   - A function that gives the string `mido` should hold for a word: join separate accents (NFC), then its Windows-1252 bytes, or its UTF-8 bytes if it doesn't fit, read as Latin-1.
   - `display_text` tries UTF-8, then Windows-1252, then Latin-1, and drops zero bytes at the end.
2. **`core/cpr_format.py`**
   - `decode_part_events` also collects the score events it steps over, in `info`. The objects `try_object` returns there have no children: look each one up in `wk.objects` by its `tag_at`.
   - A small reader for the named records, and a function that returns a score event's lyric (position, text, syllable type, sounds), or None if it isn't one.
3. **`core/import_cubase.py`**
   - `_clip_events` adds lyrics to `out` **before** the notes, so that the sort puts each lyric ahead of its note. Use the same position conversion as the notes.
   - Catch errors for each lyric on its own.
   - Add the sounds to the word: `word[sounds]`, then the space if there is one. If a word has no sounds but contains a bracket anywhere, add an empty `[]`, so that removing the last brackets never takes part of the word.
   - Split the score warning as in the table above. For text on notes, look only at the property whose key is stored as bytes `C2 CA D3 C6`, holding a `CmString` that isn't empty, and check it before muted notes are skipped.
   - `_markers` uses the new function for marker names.
4. **`core/import_dawproject.py`:** its markers have the same fault. Use the same function.
5. **`core/export_smf.py`**
   - In `encode_meta_text`, an unchanged name that `mido` can't hold goes through the new function.
   - `ExportOptions` gets `include_pronunciation`, off by default. When it's off, `build_exports` works from copies of the tracks in which the last brackets are removed from the lyrics of clips whose source has `input_format` "cubase". When it's on, only an empty `[]` is removed. Make new events and lists: the originals are shared and must not change. Copy only clips that have such lyrics.
   - Keep the function that splits a lyric into word and sounds in `core/events.py`, so the export and the drawing use the same one.
6. **`ui/timeline.py`:** `build_render` splits the lyrics of clips from Cubase projects, so it needs the clip's source as well. `_paint_texts` draws the second line and moves the first up to make room. Both lines are cut short at the next word, as now, or at the clip's edge, which is new. `track_layout` ends the note area above the two lines on tracks with sounds, so that drawing and clicking both follow it.
7. **`ui/controller.py` and `ui/export_panel.py`:** rename the Simplify box, let the summary shorten, and add the setting and tick box, done the same way as `simplify_controllers`. `ExportOptions` is made in four places in the controller, and all need it. Work out whether any clip has sounds once per change to the tracks, not on each repaint.

Nothing changes in the model, the session file, or how drops and mirroring work.

## Tests

The reading tests go in `tests/test_import_cubase.py`, and the rest beside the tests for what they cover. The `verify` helper looks only in `Verify/`, so the `Tier 5` files need their own path.

**Against the exports,** comparing bytes after dropping zero bytes at the end:
- All of `vocalfun001(16)` and `lyrics-test`, in text and position, each lyric before its note. "silent" is there twice, and its notes aren't.
- `lyrics-test-2`: off the grid, linear time base, "don’t" and "cœur". 歌 is UTF-8 where Cubase has "?".
- No lyric on the later notes of a held word.

**Other samples:**
- `Beat003vs`: same notes as before, no lyrics, and the message about text on notes.
- BBCSO: no lyrics, the symbols message, and not the other one.

**Pronunciation:**
- Box off: the exports above match Cubase's. Box on: `Living[l ih v ih ng] `, `twin[t w ih ng]` then `kle[k ah l] `, `café[k ae f] `, `cafe[k ah f ey] `, and 歌 without brackets.
- The box applies to all six ways out, in every export mode, with Trim on and off, and to an untrimmed and a trimmed clip.
- A MIDI file with "cat[d ao g]" exports unchanged with the box on and off, and so does its clip after a move to a Cubase track.
- A Cubase word with brackets of its own keeps them, with and without sounds, including one that ends in "] ".
- Damaged sounds, a sound with no mnemonic, and a sound with a bracket in it: the word comes in alone, with the message.
- Exporting leaves the workspace's events as they were.
- The box: off after a restart, kept by **New**, greyed with no sounds, available again after an import, and usable while mirroring.
- The lane shows both lines, words only, or neither, at the heights above, with no brackets. A track with no sounds is drawn as before, apart from a last word stopping at the clip's edge.
- With sounds showing, notes end above the text, words without sounds are level with the others, and nothing is drawn past the clip's edge.
- The export row's narrowest width is no larger than before, with several joined ranges.

**Built by hand or patched,** as no sample has them: a lyric with no note, a separate accent, a damaged lyric that leaves the notes intact, a trimmed, shared, muted and extended part, a RIFF file, inactive track versions, and `include_disabled`.

**Special characters:**
- `display_text` for UTF-8, Windows-1252 and zero bytes at the end, and an imported MIDI file still exports its original bytes.
- A marker "don’t" from a Cubase project and from a DAWproject file: exports, and saves and reopens with the session.
- Track names "don’t" and "歌" export.

**In the app:** trim, split and range export of an imported clip keep the right words and sounds, the saved session keeps both, and a mirrored save brings a changed word.

Run the full suite four times.

## Documents, on the feature branch

- **README:** the Cubase row in the table of what each project brings, the **Lyrics** note, the new tick box where **Simplify controller data** is described, the other places that name the Trim and Simplify boxes, and the quick reference.
- **The new name, Simplify CC data:** README, APP.md, the roadmap and the test checklist. Published release notes and old findings keep the old name.
- **Screenshots:** the export panel gets a new box, so every picture showing it changes. Remake them with `tools/make_readme_screenshots.py`.
- **[APP.md](../../APP.md):** the **Lyrics** paragraph, the export rows, what **Save and reopen** leaves out, and **Features**.
- **[Cubase format notes](../../investigation/formats/CUBASE_FILE_FORMAT.md):** sections 4.13 and 4.15, the lyric records, the `0x0005` list in section 2.5, and in section 6.2 the stray zero bytes and the lost characters.
- **[Interop findings](../../investigation/INTEROP_FINDINGS.md):** Cubase 16 writes lyrics in a MIDI file as Windows-1252, and doesn't read UTF-8. It reads sounds in brackets after a word, but not in a text event beside it.
- **[TEST_CHECKLIST.md](../../development/TEST_CHECKLIST.md):** the steps below.
- **Release notes for 0.6.0:** the fix for markers and track names, as it affects 0.5.0. Put it in the pull request's description too.
- **Samples:** commit `Verify/vocalfun001(16).midi`, and `lyrics-test` and `lyrics-test-2` (`.cpr` and `.midi`) from `Tier 5/`. Leave out its `Auto Saves` folder.
- **When finished:** remove the roadmap entry, and delete this plan.

## Manual checks for the owner

For **Being tested now**. The builder tries each step first, or marks it "not tried".

1. Open `vocalfun001(16).cpr`. The words show along the bottom of the clips on the five Omnivocal tracks, with their sounds below and the notes clear of both. Make the lanes shorter: the sounds go first, then the words.
2. Drag an Omnivocal track into Cubase. The words arrive on the right notes.
3. Open `lyrics-test-2.cpr` and drag its first track into Cubase. "don’t" and "cœur" arrive correctly. See what 歌 arrives as: it may be wrong, as Cubase doesn't read UTF-8 accents.
4. Split a vocal clip and move one half. Its words and sounds go with it.
5. In Cubase, change the pronunciation of a word so it's clearly wrong, and save. Open the project in the app, tick **Include pronunciation**, and drag the track back to an Omnivocal track in Cubase: it sings the wrong sounds, and the lyrics show no brackets. Include a split word, such as "twinkle" over two notes. With the box off, Cubase works out its own.
6. Mirror the project, change a word in Cubase and save. The new word appears.
7. Open `Beat003vs.cpr`. Source Info says that text stored on notes isn't imported.
8. In Cubase, name a marker "don’t" with a curly apostrophe (Option-Shift-]) and save. Open the project in the app and save it as MIDI: it works.
9. Rename a track "Café" in the app and drag it into Cubase. Note what name arrives. This isn't changed by the feature; it shows whether edited names need the same treatment.

## Building it

**Recommended model: Opus 5.5**, for the owner to confirm. The reader itself is simple and has an exact check. But the work now also touches how all text is shown, what every export writes, and how names export, where a mistake would affect more than lyrics. Build it in one part, in a separate session.
