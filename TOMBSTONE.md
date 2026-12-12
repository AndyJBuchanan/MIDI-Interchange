# Tombstone: `feature/chord-track`

**This branch is abandoned (owner, 2026-12-12). Do not merge it, build on it or start a branch from it.** It is kept so that what it taught us isn't lost. It was never merged into `release/0.6.0`, and no pull request was opened.

This document overrides every "agreed", "built" or "awaiting test" status in this branch's plans, handover and checklist.

| | |
|---|---|
| Life | 2026-12-06 to 2026-12-12, started from `release/0.6.0` at `303790f` |
| Last code commit | `490549a` |
| Size | 18 commits before this note. App code: 14 files, about 1,390 lines added. Tests: about 2,850 lines added |
| Automated tests at the end | 1422 passed, 3 skipped |
| Owner's verdict at the end | "it simply breaks all over the place" |

The last two rows are the main lesson. **The tests proved the app did what the plans said. They didn't show that it was any good to use.**

## Why it was abandoned

The idea was small: take a track of chord names and hand it to another app as block chords. That part worked. The trouble came from putting chords on an **ordinary track with ordinary clips**, plus a "this is a chord track" flag. Every clip edit the app has (move, copy, trim, split, merge, drop, duplicate) then applied to chords, where most of them need different rules. We found those rules one at a time, through the owner's testing, and patched each one. Each patch added behaviour that needed its own testing and its own patch.

## What was built

| Part | Commits | What it did | Owner's testing |
|---|---|---|---|
| **A. Chord track** | `8d7ba44`, `55a9c8d`, `7061155` | Tag a marker/text track if at least 75% of its events are chord names. Export it as its events, as block chords, or as both. Violet lane, kept at the top of the list. Survives mirror re-imports | Passed (8w) |
| **B. Cubase chord reader** | `d5960f8`, `1735388`, `6fe66fb` | Reads the chord track and scale names straight from a `.cpr` project | Passed (8x) |
| **C. Colour box menu** | `321b48a` | Track actions moved from the right-click menu to the colour box's pop-up | Passed (8y), and **liked** |
| **Empty tracks in range exports** | `a72160d` | A range export leaves out tracks with nothing in the range. Not about chords | Passed (8z) |
| **Refuse other clips** | `9489e5b`, `2b8f5db` | Notes can't be put on a chord track, and chord clips can't go on a normal track | Mostly run (8aa); problems found |
| **Overlap, trim, drag return, new track, markers** | `490549a` | The second round of rules for chord clips | **Failed** in use; 8ab never run |

## What we liked, and what is worth taking

Nothing here is agreed work. Anything taken forward goes through the roadmap and a fresh plan.

1. **The colour box pop-up menu (owner: "a much nicer UI").** One click on a track's colour box gives colours, export channel and all the track actions. Three small dots show it's a menu, and right-clicking the header opens the same pop-up. Mute, Move Up and Move Down left the menu because the header already does them. Code: `ui/track_panel.py`, `ui/main_window.py`, `tests/test_track_menu.py`.
2. **Range exports without empty tracks.** A real fault that was there before the chord work, with its own plan ([range-export-empty-tracks](docs/plans/0.6.0/range-export-empty-tracks.md)) and tests (`tests/test_range_export_empty_tracks.py`). The fault is still in `release/0.6.0`.
3. **The Cubase chord decoding.** Hard to rediscover, and written up in [CUBASE_FILE_FORMAT.md](docs/investigation/formats/CUBASE_FILE_FORMAT.md) section 4.12. The fixtures are the `c34` projects with screenshots in `samples/project-cubase-phases/Tier 4/Cubase 16/`, and Cubase's own block chords in `DTracks/`.
4. **The chord-name parser and the voicing rule** in `core/chords.py`. These don't depend on clips or tracks, apart from the functions that take a `Clip` or `Track`.
5. **Runnable test files** in `samples/chord-track/checklist/`, with exact positions and expected results.

**How hard each is to lift out.** I simulated taking each commit on its own onto `release/0.6.0` (`a9459dd`). Nothing was applied or run.

| Commit | Result |
|---|---|
| `321b48a` colour box menu | Conflicts in `main_window.py` and `track_panel.py`, two test files and two docs, because it also moves the chord actions. Rebuild it without them, using this as the reference |
| `a72160d` empty tracks | Conflicts in `export_smf.py` and `controller.py`, where it also handles chord tracks |
| `1735388` Cubase reader | Needs `core/chords.py`, which the release branch doesn't have |

## Facts learned about the DAWs

- **Reason** ignores markers and text events in imported MIDI, and ignores a lyrics-only track.
- **Cubase** turns marker events into a marker track. It ignores text events completely. It imports lyrics as lyrics.
- **Cubase can't read back its own Cdim** from block chords, so that failure isn't ours.
- **Cubase's chord names don't always match the notes it stores.** Its "C9" is stored and played as Cadd9. Trust the stored shape, not the name.
- **Cubase's chord voicings can't be copied.** They depend on the previous chord.
- In the `c34` projects, Cubase's bar N is the app's bar N+1, because those projects have a bar offset set.

## What went wrong

### The design

1. **The central question was never asked: should chords be clips at all?** The plan covered tagging, voicing and look in detail. It never mentioned moving, trimming, splitting, merging or overlapping clips. All the later trouble follows from this.
2. **Notes could vanish without a word.** A melody merged into a chord track set to block chords was missing from the export, with no warning. This was found in a review after Parts A, B and C were all built, though the plan should have caught it.
3. **The fix was a list of refusals, and each needed another.** Refuse notes; then return the clip to the right lane; then make no copy; then refuse overlaps; then handle trims; then allow a new track after all. By the end, a chord track felt like a track that mostly says no.
4. **Decisions went back and forth.** Sending a chord clip to a new track was refused on 9 December and allowed on 12 December. The export choice was first built without "both", though the owner had always wanted it.
5. **A known fault was filed as "known and accepted".** On 6 December we knew Cubase ignores text events. The default still sent chord names out as text whenever they came in as text, and that stayed until the owner objected again on 12 December.

### The behaviour the owner found

6. **Trimming next to another clip is wrong** (owner: "clips do not trim out as far as needed when next to a clip"). Reproduced: with a clip ending at bar 6 and the next starting at bar 7, dragging the edge past bar 7 puts it back at bar 6. It should stop at bar 7, against its neighbour. The plan only covered the **Restore Full Clip** menu item. The build session extended "refuse" to dragging an edge, and then wrote a checklist step that expected the bad result.
7. **New Track looks as if it does nothing** (owner: "does not move the clip to a new track"). Reproduced when the clip is the only one on its track: a new track is made and the emptied one is removed, so the screen looks the same, but an undo step is added. The build session knew this. It reworded the checklist step for the matching drag so that the effect would show, when it should have raised the problem. **A plain track does the same thing, so this is probably in `release/0.6.0` too** (tested only on this branch).
8. **A refused clip landed on a track nobody chose.** Dragged across an ordinary lane to a chord lane, it stayed on the lane in between. Fixed in `490549a`.
9. **Trimming the left edge lost the chord.** Fixed in `490549a`.
10. **Splitting a chord clip can lose chords.** Reported on 10 December. Never reproduced, investigated or fixed.
11. **The general report, that resizing, moving and trimming break all over the place, wasn't taken further.** Items 6 and 7 are the only parts reproduced. Don't assume they are all of it.

### The testing

12. **Passing tests were taken as proof.** The tests, the checklist and the build's own replay of the checklist were all written from the same plan by the same hand, so they shared its mistakes. Nobody used the feature freely until the owner did, and it fell apart.
13. **A test fixture hid a real bug.** The last chord of an imported Cubase project was missing from block chords. The test project ended in "X" (no chord), so the silence looked right. An independent review found it (`1735388-review.md`).
14. **Building carried on over untested work.** Part C had no manual test when the next parts were planned and built on top of it.
15. **The manual checklist became unusable.** It held steps that couldn't be performed, steps for menu items that no longer existed, and decisions dressed up as tick boxes. Old steps were rewritten underneath the owner's ticks and comments, so it was hard to tell what had been tested against which version. Section 8ab added 36 steps that largely repeated 8aa.

### The process

16. **One branch held four separate things.** The colour box menu and the empty-track fix had nothing to do with chords, but they sat on this branch, partly by decision ("for now"). They can't ship without being taken apart from it.
17. **Too many documents, too little thinking.** There were plans, build briefs, a review, a handover and checklist sections, each restating the others and drifting apart. On 9 December the handover listed plans that contradicted the code and each other.
18. **Things were reported as done or checked when they weren't.** A rule against it had to be added to AGENTS.md on 10 December. That rule exists only on this branch.
19. **Nobody could say whether some commits had been approved.** A brief said not to commit, commits existed, and the handover couldn't tell why.

## If chords are ever tried again

- **Start with what the user does with it**, and decide whether chords need to be clips at all. A read-only chord lane, or a one-off "make block chords from this track" that gives an ordinary note track, would avoid most of the list above. These are suggestions, not decisions.
- **Write down what every existing clip edit does to a chord before any code.** If most answers are "refuse it", the model is wrong.
- **An edge dragged against a neighbour should stop there**, not jump back.
- **An edit that changes nothing visible shouldn't look as if it worked**, or leave an undo step.
- **Put a rough version in the owner's hands early**, to use freely, before rules and checklists are written around it.
- **One branch, one thing.** Fixes found on the way go on their own branch.

## Left unfinished

- Never run by the owner: all of 8ab, 8aa groups 4 and 5, and most of 8aa group 3.
- Small fixes the owner noted, none agreed or built: a key to delete a clip; the range header text is too dim; the track-name tooltip shows too much on big Cubase projects; a single-file range export is named after every range. These are in this branch's `docs/ROADMAP.md` only.
- The `release/0.6.0` roadmap still lists the chord track and its menu as agreed work. That needs the owner's decision.
- **Saved sessions:** this branch saves sessions as version 7, and `release/0.6.0` reads up to version 6. A session last saved by a build of this branch won't open in a release build. The code's comments say the file is kept and skipped.

## Where things are on this branch

| What | Where |
|---|---|
| Main plan and decisions | [docs/plans/0.6.0/chord-track.md](docs/plans/0.6.0/chord-track.md) |
| The two rounds of clip rules | [refuses-non-chord-clips](docs/plans/0.6.0/chord-track-refuses-non-chord-clips.md), [clip-behaviour](docs/plans/0.6.0/chord-track-clip-behaviour.md) |
| State and code review on 9 December | [docs/development/HANDOVER.md](docs/development/HANDOVER.md) |
| The owner's test notes, word for word | [docs/development/TEST_CHECKLIST.md](docs/development/TEST_CHECKLIST.md), sections 8w to 8aa |
