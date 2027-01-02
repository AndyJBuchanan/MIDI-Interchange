# Interoperability Findings

Hand-testing results and clipboard investigation after the v0.1.0-pre release. The summary table is the README's [Works with](../../README.md#works-with); this page keeps the detail and the open questions.

**The general rule** (owner, 2026-12-12; a guide, not a test result for any one app): most music apps accept MIDI dragged into them, but far fewer let you drag MIDI out. Virtually all of them import and export standard MIDI files.

## Drag-and-drop on macOS (tested by hand, 2026-11-09)

What the words mean:

- **Drag into MIDI Interchange:** MIDI is dragged from the other app into MIDI Interchange and imported.
- **Drag from MIDI Interchange:** MIDI is dragged from MIDI Interchange into the other app and imported there.
- **Works:** tested successfully, not merely accepted as a drop.
- **Not yet confirmed:** that direction hasn't been verified.
- **Doesn't work:** the app doesn't appear to support that drag.

Not every combination of tracks, clips or selections has been tried.

| Application | Into MIDI Interchange | From MIDI Interchange | Notes |
|---|---|---|---|
| Cubase 16 | Works | Works | Dragging several selected clips out of Cubase brings only one into MIDI Interchange; see below |
| Reason 14 | Doesn't work | Works | Reason doesn't drag MIDI out, but it exports it (owner, 2026-12-12). It splits a multi-channel track by channel; see below |
| RapidComposer 6 | Doesn't work | Not yet confirmed | RapidComposer doesn't drag MIDI out, but it exports it (owner, 2026-12-12) |
| Scaler 3 | Works | Works | Where it applies, e.g. the main page |
| Staccato.ai | Works | Works | Fine in both directions |
| Logic Pro | Doesn't work | Works | Logic doesn't drag MIDI out |

No app needed macOS file promises or any other native adapter: everything that worked did so with plain file URLs.

### Tempo in a clip dragged out of Cubase 16 (2027-01-01)

A clip dragged out holds one tempo and one time signature: those in force where it sat in the song. Checked by reading four clips the owner dragged out, `A.mid` to `D.mid` in `samples/project-cubase-phases/Tier 6/Cubase 16/`. None of them spans a tempo or time signature change, so what a clip that does would hold isn't known.

### Reason: unexpected automation lane after channel override (2026-11-13)

Studio test: a range containing clips on several original MIDI channels was exported with a track override to channel 9. Reason imported the notes on the intended channel, but also displayed an unwanted **Controller #254** automation lane.

The matching original-channel and overridden drag files were inspected: the lead track's events and timestamps were identical apart from their channel numbers. The override added no events. A diagnostic copy with all note-off velocities zeroed produced the same result in Reason, so changing release velocities did not remove the lane. Its exact cause remains unknown; do not identify #254 as release velocity on this evidence.

Known, non-blocking interoperability issue, accepted by the user. Workaround: delete the unwanted automation lane in Reason. No MIDI filtering or further investigation is planned in this feature.

### Controller data in an imported MIDI file (tested by hand, 2026-11-18)

Found while testing **Simplify controller data**, which worked in both. The versions weren't noted.

| Application | What it does with controller data |
|---|---|
| Cubase | Imports it as steps. The lane can be switched to ramp mode, where the simplified data matches the original curves very well |
| Reason | Imports it as steps, with no known way to turn them into curves. Simplified data gives far fewer points |

Reason's own **Automation Cleanup** preference also removes points. Whether it applies to controller data imported from MIDI hasn't been tested.

### One range dragged out by its arrow (tested by hand, 2026-12-05)

With several ranges set, one was dragged into Cubase and into Reason. In both, only that range arrived, at the drop point, with the right name and tracks. A locked range brought its own choice of tracks.

### One track dragged out by its arrow (tested by hand, 2026-12-13)

A whole track was dragged into Cubase and into Reason and dropped at bar 1. In both, one track arrived, named after it, with its parts at the right bars.

### Ranges and whole exports without their empty tracks (tested by hand, 2026-12-31)

Tracks with nothing to write are left out of the file. The owner ran these from the test checklist, and all arrived as expected. The versions weren't noted.

| What was exported | Into | What arrived |
|---|---|---|
| A range with notes on one of two tracks | Cubase and Reason | Only the track with notes |
| Bars 1 to 4 of `SelfDef000(14)`, from the Reason song and from Reason's own MIDI export of it | Reason | The same five tracks from both |
| The whole of that MIDI export | Reason | Every track but **Transport**, which has no notes |
| Bars 1 to 4 of `Ditty-04-Macbook.cpr`, where **Intimate Strings** has only controllers | Cubase | **Intimate Strings**, with its controllers; not **Epic Choir**, which starts later |
| A bar where a chord track set to **Both** has only X, with a bass part | Cubase | Only the bass |
| A whole export whose last clip is muted | Cubase | Only the sounding clip, ending where it ends |

**What Reason writes:** its MIDI export puts an instrument name and a MIDI port event at bar 1 of every track, even one with no notes. So neither counts as content here.

### Lyrics in a MIDI file and Cubase 16 (tested by hand, 2026-12-13 and 2026-12-14)

| What | What Cubase 16 does |
|---|---|
| Accents it exports | Written as Windows-1252, an older form for Western European languages, with stray zero bytes after the word |
| Characters that form doesn't have, such as 歌 | Exported as "?". The word is correct in the project itself |
| Accents it imports | Read back correctly from Windows-1252, as are a curly apostrophe and "œ". UTF-8 arrives wrong: "歌" shows as "æ­Œ" |
| A marker with a curly apostrophe, written as Windows-1252 | Arrives correctly |
| Accents in a **track name** (Mac) | Read as Mac Roman, unlike lyrics. UTF-8 "Café" shows as "Caf√©". Of three copies of one name, only the Mac Roman one was right |
| Sounds in brackets after a word, `cat[d ao g]` | Read and used on an Omnivocal track, even when deliberately wrong. The brackets also show in the lyric |
| A word over several notes, with no lyric on the later ones, which is how its own MIDI export writes it | Not held, and the next word starts early |
| The same with a hyphen as the lyric of each later note | A whole word is held over the notes. An underscore or a tilde doesn't do this. An unfinished syllable ends at the hyphen: "twin", "-", "kle" sings "klee", though its own export of a correct "twinkle" has the same lyrics |
| Sounds in brackets on the word, and a hyphen on the later note | Not held. The hyphen is sung as an "uh" |
| Sounds shared between the notes, `Living[l ih]` then `[v ih ng]` | Held, and the closest to the original project. Works for an unfinished syllable too. A gliding vowel sung on both notes, as in "down", ends slightly differently. Sent to Cubase, saved, read by the app and sent again, it sounds the same |
| An unfinished syllable with sounds in brackets, `twin[t w ih]` with no space after it | Sung correctly, but stored as a whole word, so it's no longer linked to "kle". Without brackets, "twin" is stored as a first syllable |
| All the sounds on the first note, and only the last vowel on the later one | Wrong |
| Sounds in a separate text event beside the lyric | Ignored |

In its projects, Cubase stores a held word in one of three ways: a length on the lyric, a lyric that is only a hyphen on the later note, or, for an unfinished syllable, nothing at all. It holds that one until the next lyric.

Not tested yet: how Cubase writes an accented track name in its own MIDI export, lyrics in languages other than English, and any of this on Windows.

### Chord names and chords (tested by hand, 2026-12-06 to 2026-12-26)

From the owner's tests on the abandoned `feature/chord-track` branch (its plan and tombstone, at `8081677`), and since. The detail is in [CHORD_TRACK_FINDINGS.md](CHORD_TRACK_FINDINGS.md).

| What | What the DAW does |
|---|---|
| Chord names as marker events in a MIDI file | Cubase makes a marker track of them, with the right names at the right bars. Reason ignores them (2026-12-06) |
| A file with two marker tracks, dragged from the Finder | Cubase makes two marker tracks, each with its own name, and every marker lands at the right bar from the drop point (2026-12-26) |
| The same file dragged in again, later in the project | Nothing is lost. The markers of its first marker track join the project's active one; its second marker track arrives as a duplicate, with the same name (2026-12-26) |
| The same file dragged into a project with its own marker track, of another name | The file's first marker track goes into the project's active marker track (the one whose box is ticked), mixed with its markers, and loses its own name. The second arrives as a new track (2026-12-26) |
| A chord track exported as markers, into a project with a marker track | Follows from the row above, and the owner agreed to document it rather than work round it (2026-12-26): its names join the project's active marker track, and its own name is lost. Block chords are notes, so they arrive on their own track |
| Chord names as text events | Cubase and Reason both ignore them (2026-12-06) |
| Block chords from a chord track | They arrive correctly in Cubase and Reason (2026-12, and again with the closer voicing now used, 2026-12-30). Cubase named all 32 chords of `c35-types.cpr` again from the notes, each as the chord it was made from: C, C7, Cmaj7 and C6, with ♭9, 9, ♯9, ♯11, ♭13 and 13, and pairs of them (owner's pictures, 2026-12-30). The scales beside them were the project's own 17 as well. Before that, it named ten simple chords as they were. Not tested with minor, dim7, aug or sus chords that have tensions |
| Block chords made from a Cdim | Cubase doesn't name them Cdim again, and fails the same way with its own Cdim notes |
| Two chords at one position on Cubase's chord track | Cubase accepts both. Dragging the chord track to a MIDI or instrument track gives both, overlaid (owner: "I get both clips, overlaid"). The owner didn't expect this (2026-12-15). No official explanation found |
| Chords with tensions, dragged from Cubase's chord track to a MIDI track | Cubase names each part after its chord, but the notes aren't always the chord's own. For many it leaves the tension out or plays another note: Cb9 gave C, E, G, A. The same chord can come out differently in two places. Chords without tensions came out right (2026-12-26, `c35-types.cpr` and `c35-types2.cpr`, with the Piano voicing and all its styles ticked; Basic and Guitar not tried) |
| Minor, dim, aug and sus chords entered on Cubase's chord track | Fewer options than for major chords, and many are spelled in major or minor form however they're entered (owner, 2026-12-26) |
| A chord track in Reason | Reason has none (owner, 2026-12-16) |

### Cubase's own chord track, dragged back into Cubase 16 (tested by hand, 2026-12-27)

A project with a chord track and two scales, dragged out with **Drag MIDI out** into Cubase:

- The 13 chord names arrive as markers on a marker track, each at the same bar as the original chord.
- The scales, sent as text events on their own track, arrive as a MIDI track with one empty part for each scale, a bar long. The scale names aren't shown.

### DAWs and their hosted plugins (tested by hand, macOS, reported 2026-11-10)

Dragging MIDI between a DAW and a VST plugin running inside it (for example Scaler 3 or RapidComposer as a plugin). The plugin-to-host column is assumed still true, and wasn't rechecked on 2026-12-12:

| Host | Plugin → host sequencer | Host sequencer → plugin | Notes |
|---|---|---|---|
| Cubase 16 | Works | Works | From the Project window only **one** MIDI part goes, however many are selected, the same as dragging to the desktop or to MIDI Interchange (see the Cubase section below) |
| Reason 14 | Works | Doesn't work | Reason takes MIDI dragged out of a hosted VST into its sequencer, but can't drag sequencer MIDI into the plugin |

These aren't MIDI Interchange bugs or feature requests. They are more evidence that MIDI drag-and-drop between music apps is inconsistent and often one-way, even inside a single host. See [Reasons worth keeping](../APP.md#reasons-worth-keeping).

### Esc during incoming drags (studio report, 2026-11-12)

| Source → destination | Esc cancels the drag |
|---|---|
| Finder → Finder | Yes |
| Finder → MIDI Interchange | No; file stays attached to the pointer |
| Cubase → Finder | No |
| Cubase → MIDI Interchange | No |

The Cubase result also occurs without MIDI Interchange involved. The Finder → MIDI Interchange difference remains unresolved; these observations do not establish its cause. The current drag-in auto-scroll code restores the timeline on a drag-leave event, but does not itself cancel the native source drag.

Investigation deferred to [future work](../ROADMAP.md#later-after-more-real-world-use) by user agreement (2026-11-12); no further investigation in the current drag-in auto-scroll work.

Qt's [`QDrag.cancel()`](https://doc.qt.io/qt-6/qdrag.html#cancel) cancels Qt-initiated drags and is documented as implemented only on Windows and X11. It provides no supported way here to cancel another application's macOS drag. Any replacement behaviour (such as rejecting a drop after Esc without ending the source drag) would need an explicit plan change and must not be described as native drag cancellation.

## Clipboard investigation

Captured on macOS with the Clip-Test utility (`../Clip-Test`), by copying clips in each app. Raw captures are in `../Clip-Test-Results` (not in this repo).

**Short answer: none of the three DAWs puts usable MIDI on the system clipboard, and none offers a practical route to it. Clipboard import isn't worth building for these apps.**

### Cubase 16: a pointer, not data

- One item, type `com.steinberg.pasteboardtype.0x105020168`, **8 bytes** whatever was copied: one clip, many clips or a range selection.
- The 8 bytes are a little-endian 64-bit value, for example `0x0aa6bf5080`, `0x0a8db7a400`, `0x0a8db7aa00`. They are heap addresses inside Cubase's own process. The type name itself (`0x105020168`) also looks like an address.
- The clipboard only says "Cubase has something copied"; the MIDI stays in Cubase's memory. Another process can't use a pointer into Cubase.
- **Verdict:** nothing to reverse engineer. Not viable.

### Reason 14: proprietary, compressed or encrypted

- One item, type `se.propellerheads.smuggler.clippingtype.XSSN`. Sizes vary with content: 724 bytes for 1 clip, 3,372 for 3 clips.
- The layout:
  - **Header:** the ASCII text `Propellerheads Reason Clipboard` followed by `0x1A`.
  - **Padding:** zeros up to offset `0x78`.
  - **Two fixed words:** `e7 1f de 31` (the same in every capture) and `00 00 40 00`.
  - **Payload:** the rest.
- The payload is high-entropy: 7.6 to 7.9 bits per byte, and zlib can't shrink it at all. It isn't zlib, raw deflate, gzip, LZMA or bzip2 at any offset tried. That points to encryption, or compression followed by encryption. Reason's song files are known to be obfuscated in a similar way.
- **Verdict:** the MIDI is probably in there, but getting it out would mean breaking Reason's encryption. That's fragile, could break with any Reason update, and may conflict with its licence terms. Not practical. Opening the Reason song directly, or exporting MIDI from Reason, covers the need.

### Logic Pro: a text listing, no notes

- Logic writes only plain text (`public.utf8-plain-text`, plus the legacy `NSStringPboardType` alias). Its own clipboard format never reaches the system pasteboard.
- The text is a tab-separated listing of the copied regions: position in bars, beats, divisions and ticks; region name; track number; and length. For example:
  `39 1 1 1  Liverpool  2  4 0 0 0`
- There are **no notes**, so it can't be turned into MIDI. At most it could place empty regions.
- **Untested idea:** copying rows from Logic's *Event List* editor may give one text line per note event. If so, those lines could be parsed into MIDI. That's fragile, depends on the display settings, and is only worth a look if Logic matters a lot, since Logic can't drag MIDI out.
- **Verdict:** not viable for regions. Event List text might be worth one quick capture.

### What other apps do (web research, 2026-11-09)

- **There is one documented cross-app MIDI clipboard convention: `public.midi-audio` (macOS) holding a Standard MIDI File.**
  - **Sibelius and Pro Tools** use it, from Sibelius 2024.3 with a current Pro Tools. Copying MIDI in either one puts standard MIDI on the public clipboard. Sibelius has *Paste MIDI* (Home ▸ Paste ▸ Paste MIDI).
  - Avid says any other app using `public.midi-audio` the same way can copy and paste with both.
  - Its Sibelius forum suggested, around launch, that only Pro Tools did this so far.
- **Finale** (discontinued in 2024) was reported to put generic MIDI on the OS clipboard.
- **Dorico** accepts MIDI pasted from the clipboard but, as of 2020, didn't put MIDI on it. Its drag and clipboard formats are reportedly the same.
- **Logic**'s clipboard text was described as a byte dump; the captures above show a region listing.
- **No source describes copying several DAW clips to the clipboard as MIDI.** Multi-clip interchange in the reports is always by exported file.

What this means for MIDI Interchange:

- `public.midi-audio` is the one format worth supporting. It's cheap:
  - **Paste:** the drop code already finds any format whose bytes start with `MThd`, so a Paste command could reuse `extract_payloads()` on the clipboard's mime data.
  - **Copy:** put the export SMF on the clipboard as `public.midi-audio`.
- **Not yet tested:** it would let MIDI Interchange exchange MIDI with Pro Tools and Sibelius by copy and paste. Clip-Test should confirm what Pro Tools or Sibelius really writes before anything is built.

Sources: [Avid: Copy and paste music between Sibelius and Pro Tools](https://www.avid.com/resource-center/sibelius-pro-tools-copy-paste), [Sibelius forum: copy and paste MIDI data between Sibelius and Pro Tools](https://www.sibelius.com/cgi-bin/helpcenter/chat/chat.pl?com=thread&start=769447&groupid=3&guest=1), [Steinberg forum: Pasting midi between apps](https://forums.steinberg.net/t/pasting-midi-between-apps/127746).

### Conclusion

There is still no MIDI clipboard format that DAWs share in practice. Cubase, Reason and Logic keep copy and paste internal to themselves. The only documented public convention is `public.midi-audio`, used by Pro Tools and Sibelius. Drag and drop with file URLs remains the working route. Clipboard support in MIDI Interchange is only worth considering as `public.midi-audio` copy and paste, and only after a Clip-Test capture from Pro Tools or Sibelius confirms it. Clip-Test flags `MThd` data and file URLs automatically.

### Exports with the song title in the tempo track (tested by hand, macOS, 2026-11-10)

Since 2026-11-10 an export whose clips all come from one song names its first (tempo-only) track after the song, as Staccato.ai's own files do. Tested with the Staccato song exported whole:

| Application | Drag from MIDI Interchange | Open/import the exported file | Notes |
|---|---|---|---|
| Cubase 16 | Works | Works, and sets the tempo | The drag was slow, and Cubase didn't offer to do anything with the tempo; that may be normal for a drag into an existing project |
| Reason 14 | Works | Works, and sets the tempo | Same as Cubase |
| Logic Pro | Not tested (only Cubase and Reason are the drag test targets for now) | Works; a new project takes the tempo | Dragging the exported `.mid` file from the Finder into an existing project imports cleanly but not the tempo: Logic asks about it, then seems to ignore it or fail |

No app showed an extra empty track named after the song. The exported file used is `samples/cubase-check/ExportedFormatNew.mid` (the whole song, tempo track named "Industrial EBM Anthem"). Whether the tempo behaviour on drag is the same without the song title wasn't checked; it's the first time tempo-on-drag was looked at, so don't read it as caused by the title.

## Open issues

### Reason splits multi-channel tracks — importer behaviour

**Confirmed 2026-11-10 on the studio Mac.** Dragging from MIDI Interchange into Reason 14 works, for the whole workspace and by range. But a track whose clips use more than one MIDI channel arrives in Reason as **one track per channel**, all with the same name, and Reason adds the channel to each track's name. It went unnoticed before because most files use only channel 1 or 10.

- How it shows up in clip assembly: clips keep their own channel when moved. Staccato.ai files, for example, put same-named tracks on different channels, so assembling them gives a multi-channel track.
- MIDI Interchange's export is not at fault: `tests/test_export_assembly.py` proves an assembled track is written as one track holding every note, and `samples/reason-check/` has a one-channel and a two-channel assembled file that show the difference in Reason.
- Reason's own export confirms its model (`samples/non-synthetic/Nov01-01-000-Reason.mid`, exported from the Staccato song after a drag-in): every track is written on **channel 1**, the original channel is kept only in the track name ("… Ch4", "… Ch8", "… Ch10"), it writes at **15360 PPQ**, and adds note-less "Transport" and "Master Section" tracks. MIDI Interchange imports it cleanly.
- Other importers may do the same. Workaround for now: assemble clips that share a channel, or set channels in the source DAW first.
- Since built (0.3.0): a track's **Export MIDI channel** puts everything on it on one channel. Channel changes for single clips aren't built.


### Cubase: several selected clips drag in as one — Cubase limitation

**Settled (2026-11-09): Cubase exports only one clip per drag, whatever the destination.** MIDI Interchange isn't losing anything. Confirmed again on 2026-11-10 with a VST hosted in Cubase as the destination: one part, the same as the desktop and MIDI Interchange.

What the tests showed:

- Dragging several clips from Cubase 16, on one track or across tracks, produces **one** `.mid` file even when dropped on the Finder. That file holds only the primary (clicked) clip, not a merge.
- **Clip-Test "Read last drag" sees nothing from Cubase.** After every Cubase drag the drag pasteboard was empty (0 items), though its change count had moved on. Cubase seems to fill the drag pasteboard lazily and clear it when the drag ends, so its drags can't be inspected afterwards. Raw captures are in `../Drag-Test-Results`.
- As controls, the same tool showed the expected contents for other drags:
  - four MIDI files dragged together from the Finder: four items, one file URL each;
  - a drag out of MIDI Interchange: one temp `.mid` plus Qt's own types;
  - single MIDI files dragged from the Finder.
- Dragging the file Cubase created from the Finder into MIDI Interchange works as expected.
- MIDI Interchange imports every file URL in a drop ([drag_import.py](../../midi_interchange/interchange/drag_import.py) `extract_payloads()`), and the Finder test above confirms that multi-file drops arrive.

What others report: Steinberg forum users have described the same thing since at least Cubase 8.5: dragging one part to the desktop gives a `.mid` file, but a multi-part selection "only will make a midi file for one of them". The suggested workarounds are one part at a time, or File ▸ Export ▸ MIDI File. Steinberg's own help documents dragging a single part only. No official multi-part drag support, setting or fix was found.

Ways to move several Cubase clips into MIDI Interchange (for users):

1. **Drag them one at a time.** Each lands as its own track (works today).
2. **File ▸ Export ▸ MIDI File in Cubase**, after soloing or selecting the tracks you want and setting the locators to cover the clips. Then drag or open that file in MIDI Interchange, which handles multi-track Type 1 files and lets you pick ranges and tracks. Not yet tried with Cubase 16's export options.
3. **Untested:** in Cubase, glue the parts on a track into one part, then drag that part. That only helps for parts on the same track.

Dragged parts also **lose their position**: tested 2026-11-09, a Cubase part at bar 9 arrives at bar 1. That's normal for a dragged clip; a MIDI file has no field for it.

**Response in MIDI Interchange (feature/clip-assembly):** drop each part where it belongs. The insertion cursor shows the track and bar; a part whose track name matches the track under the cursor joins it, otherwise it becomes a new track at that bar. Clips can be Option-dragged between tracks, copied, butted against the previous clip, and tracks merged. See the README "Using it" table.

Sources: [Steinberg forum: How do I export a single midi part?](https://forums.steinberg.net/t/how-do-i-export-a-single-midi-part/75973), [Steinberg forum: Midi export seems impossible with Cubase 12](https://forums.steinberg.net/t/midi-export-seems-impossible-with-cubase-12/807297), [Steinberg help: Exporting MIDI Parts as MIDI Files (Cubase 12)](https://archive.steinberg.help/cubase_pro/v12/en/cubase_nuendo/topics/parts_events/parts_and_events_midi_files_exporting_t.html).

### New Document / Clear All

Done on feature/clip-assembly: File ▸ New (⌘N, also on the toolbar) empties the workspace as one undoable step and keeps the export settings.
