# Handover: MIDI Interchange, chord-track feature

Written 2026-12-09 by a Claude session (Sonnet 5.5) asked to clean up after a bad previous session. **Status: DRAFT for the owner's review. Not committed.** Every statement is tagged by how I know it:

- **[read]** I read it in a file in this checkout.
- **[ran]** I ran something this session and saw the result.
- **[owner]** the owner said it in a project doc or in this session's request.
- **[unverified]** I could not check it. Do not rely on it.

I have no record of what went wrong in the previous session; the owner's message says only that it "was a total disaster". Section 9 lists what I could and could not establish.

---

## 1. First rules for any new session

1. Read `AGENTS.md` (the project rules; `CLAUDE.md` is a one-line stub that imports it) and `~/.claude/CLAUDE.md` (global: **plan first, agree the plan with the owner, then code; build straight away only if told**). [read]
2. **Do only what the owner asked.** Test notes or a checklist upload are not instructions: summarise and wait. [read, AGENTS.md]
3. **No code edits until a plan is agreed and the owner says to build.** "Pick up" a feature means choose it, nothing more. Only items under "Agreed, not started" in `docs/ROADMAP.md` can be picked. [read]
4. **Commit only when told. Push only when asked.** Stage files by name, never `git add -A` or `git add .`. Run `git status` first. [read]
5. Don't switch branches, reset, or delete branches without asking. [read]
6. Before any GitHub action: `gh api user --jq .login` must print `AndyJBuchanan`. Never guess or look up credentials. [read]
7. **The owner's hand-testing happens on a Mac with the DAWs (Reason, Cubase).** Never search this Mac for the owner's test files or logs. The owner ticks checklist boxes; an agent does not. What the owner says about a DAW's behaviour stands over manuals and web results. [read]
8. Windows is tested only at release time. [read]
9. Describe the app as a **MIDI palette** for moving MIDI between apps. It is not a DAW or an arranger: avoid "arrange", "compose", "build a piece". [read]
10. Commit messages end with the attribution line the session supplies. [read]
11. Tests: `.venv/bin/python -m pytest -q`. For anything needing the main window, `from test_ui_assembly import app, win`; never build `MainWindow()` by hand. After adding UI tests, run the full suite several times (Qt crashes are intermittent). [read]
12. Reporting: say what was done and checked, quote failures, say what was skipped. Don't claim a state you haven't checked. [read]

## 2. Where the project stands (checked this session)

| Item | State | How I know |
|---|---|---|
| Current branch | `feature/chord-track` | [ran] `git status` |
| Release branch | `release/0.6.0`, same as `origin/release/0.6.0`, at `303790f` ("Plan: chord track…"). `feature/chord-track` branches from it. | [ran] |
| Feature branch vs remote | Local is **2 commits ahead** of `origin/feature/chord-track`: `321b48a` (Part C) and `7061155` (range-start chord carry). Not pushed. | [ran] |
| Commits on the feature branch since `release/0.6.0` | **11** (the 17 I first wrote counted from `main` and included release-branch commits) | [ran] |
| Test suite | **1198 passed, 3 skipped, 0 failed**, 46 s, run once, with the uncommitted checklist change. Not repeated four times. | [ran] |
| Uncommitted | `docs/development/TEST_CHECKLIST.md` modified (see section 6). Untracked: `samples/chord-track/new-bug/` (the new bug, section 7), `samples/project-cubase-phases/Tier 4/Cubase 16/c34-reimport-no-dim.png`, `samples/project-cubase-phases/Verify/orchestral-import-test-01.cpr.7z` | [ran] |
| Version in code | `0.6.0` on the release branch (bump commit `89236fe`) | [read] git log |
| Latest published release | 0.5.0 (merged to `main`, PR #31) | [read] git log; **[unverified]** against GitHub |

Release 0.6.0 so far contains: per-range drag-out (merged, PR #32, owner-tested) and the chord track on its feature branch (not merged, not fully tested).

## 3. The process, in order (AGENTS.md)

1. **Pick**: owner chooses from "Agreed, not started" in `docs/ROADMAP.md`.
2. **Discuss and plan**: plan goes in `docs/plans/<release>/<feature>.md` and is agreed by the owner. Planning uses the most capable model.
3. **Implement and test**: only when the owner says to build, on a feature branch from the current release branch. Building is normally done in a separate session, from a complete brief, on the right model for the implementation's complexity (not automatically a cheaper one; the brief recommends one and the owner confirms).
4. **Manual test**: owner, using `docs/development/TEST_CHECKLIST.md`. Each feature adds a numbered section before section 9, headed with its branch.
5. **Commit**: when told. 6. **Push**: when asked, then open the PR into the release branch (merge commit). Before pushing a feature branch, run `git log origin/<release>..<release>` and tell the owner about any unpushed release-branch commits.

When a feature is finished: remove it from the roadmap and set its plan's status to built, on the feature branch. Releases follow `.claude/skills/release/SKILL.md`.

Docs for a feature, once its branch exists, go on that feature branch. [read]

## 4. The chord-track feature

Authority: `docs/plans/0.6.0/chord-track.md` (the plan; its dated "Decisions" sections override its earlier text). Supporting: `chord-track-part-b-build-brief.md`, `1735388-review.md` (Codex's review), `../0.4.0/cubase-chord-track.md` (older notes, superseded where they differ), `docs/investigation/formats/CUBASE_FILE_FORMAT.md` section 4.12.

### What it is (agreed) [read]

A chord track is a track of marker/text events carrying `role = 'chords'`. It can be tagged from any marker/text-only track if at least 75% of events parse as chord names, or created already tagged by the Cubase `.cpr` reader. Per track, export is **Text events (as imported)** (default), **Block chords (notes)**, or **Both** (events plus a note track named "<name> (notes)"). Block chords: close position from the root near C3 (MIDI 60), tensions above, one bass note an octave below the root (the slash bass for slash chords), velocity 80, on the track's export channel, held until the next chord, last chord to the clip or range end. Chord tracks sort to the top of the list and in exports; untagging restores the old position. Fixed violet accent, a CHORDS tag, no colour choice. Tagging and the export choice work while mirroring.

### Parts

- **Part A** (parser, tagging, sorting, block-chord export, lane drawing, mirror): built, committed, owner-tested in checklist 8w (round 1 on 2026-12-06 plus a retest). [read]
- **Part B** (read Cubase chord tracks and scale events): built and committed (`1735388`, then `6fe66fb` fixing Codex's last-chord finding). Owner tested c34 and the chord-name fixtures (8x groups 1 to 3 ticked in the working tree), but groups 4 (partly), 5, 6 and 7 are unticked. [read]
- **Part C** (track right-click menu moves onto the colour-box pop-up; Mute, Move Up, Move Down removed from the menu; clip menu loses its "Track:" submenu): built and committed (`321b48a`). **Checklist 8y is entirely unticked: Part C has had no manual test.** README and all ten README screenshots were changed in that commit. [read]
- Also committed after Part C: `7061155`, a range export of a chord track's text events writes the chord in force at the range start (owner request, round 1). [read]

### Code map [read]

- `midi_interchange/core/chords.py`: parser (`parse_chord`), 75% rule (`tag_problem`), `voicing`, `chord_name`/`SHAPE_SUFFIX` (Cubase shapes to names), `clip_chords`, `sounding_chords`.
- `core/document.py`: `Track.role`, `chord_export`, `chord_origin`; `chords_first`, `set_chord_role`, `clamp_index`, `normalise_order`.
- `core/export_smf.py`: `_chord_items`, `_notes_twin`, `carry_chord` in `_extract_clips`; `_build_exports`, `export_tracks`.
- `core/cpr_format.py`: `chord_track_events`, `chord_events`, `scale_events`. `core/import_cubase.py`: `_chord_tracks`, constant `CHORD_EVENT_TYPE` (now `marker`).
- `core/session.py`: schema version 7 (adds the three chord fields).
- UI: `ui/track_panel.py` (colour-box pop-up, `fill_track_actions`), `ui/controller.py`, `ui/main_window.py`, `ui/timeline.py` (lane drawing).
- Tests: `tests/test_chord_track.py`, `test_chord_track_ui.py`, `test_import_cubase_chords.py`, `test_track_menu.py`, `test_mirror_mode.py`.

## 5. Checking the feature against the design

What I verified myself:

| Claim | Result |
|---|---|
| Whole suite passes | [ran] 1198 passed, 3 skipped |
| Voicing rule matches the plan (root F#2 to F3 range, bass an octave below the root or the slash note) | [read] `chords.voicing`; consistent with checklist figures, e.g. G7/B lowest note B1 (47) |
| 75% rule, `TAGGABLE_KINDS` marker/cue_marker/text, role stored, session schema 7 | [read] `chords.py`, `session.py` |
| Last-chord fix (Codex finding): the imported clip now runs to the song end | [ran] importing GA: chord clip 0 to beat 544, i.e. the end of bar 136, same as the checklist says. c34r: clip ends at beat 68 (one bar after the final X at beat 64), as the checklist says |
| Real-project chord counts in checklist 8x group 6: GA 19, Ditty 42, Beat003vs 45, vocalfun 10; first GA chords G, G, D, D; every name parses, no warnings | [ran] all match |
| The chord tracks of Ditty, Beat003vs, vocalfun and BBCSO import as **muted** | [ran]. The checklist asks the owner to confirm in Cubase; the plan says the mute bit was confirmed only on c34m. **[unverified]** |
| Scale tracks import: GA 5 scale events, Ditty 1, c34m 2, c34r 1 ("C No Scale") | [ran] |

### Code review of all 11 commits against the plan (2026-12-09)

I read the full diff of every non-test file (`chords.py`, `export_smf.py`, `document.py`, `mirror.py`, `session.py`, `cpr_format.py`, `import_cubase.py`, `controller.py`, `main_window.py`, `track_panel.py`, `timeline.py`, `theme.py`), the format doc changes and the list of tests. **Not reviewed:** the test bodies line by line, the README prose, and anything that needs the GUI or a DAW.

**Matches the plan [read/ran]:** voicing; 75% rule; tag only marker/text tracks; stored role (schema 7, with a correct 1 to 6 upgrade path); tagged tracks sort to the top in the window, undo/redo and exports; three export modes with the "(notes)" twin; last chord held to clip or range end; muted clips skipped; trim counts block chords; range-start chord carry (X counted, non-chord text not carried, no double at an exact start); mirror carries tag, mode and place and keeps a reader-tagged track tagged; text events leave the marker row; Part C menu contents, no Mute/Move Up/Move Down, no lane menu, clip menu without the Track submenu, chord pop-up with no swatches, mirror pop-up limited as decided; Cubase reader names from stored shape, scale track separate and untagged, scale track follows the chord mute, clip runs to song end.

**Findings, most serious first. None has been changed.**

1. **Notes can be moved into a chord track and silently vanish from the export (design gap; I reproduced it [ran]).** Nothing stops Merge Into, Move Clip to Track, dragging a clip onto its lane, or dropping a file onto it. I merged a Melody track (one note, pitch 72) into a chord track set to Block chords: the export contained only the chord notes, no pitch 72 and no warning. The plan is silent on this. Needs a decision (Q6).
2. **[CLOSED by the owner, 2026-12-09: they really are muted]** Cubase chord-track mute reading. The reader takes one bit of one field as "muted", confirmed only on `c34m`. Four of the five real projects (Ditty, Beat003vs, vocalfun, BBCSO) import their chord track as muted, GA does not [ran]. A muted track is left out of every export, so a wrong reading silently drops chords. The format doc says "not confirmed in Cubase". Needs your check in Cubase (checklist 8x group 6, last step).
3. **An unplanned change to Cubase import rules.** In `import_cubase.py`, "all tracks disabled" and "no supported MIDI parts" used to count only non-auxiliary tracks or markers; now any track counts. The build brief said to change nothing else in the reader. Existing tests pass, but the new edge (a project whose only enabled tracks have no channel data) imports instead of raising, and I found no test for it. Needs a decision (Q7).
4. **Scale names always use sharps** (`_SHARP_NAMES` for the root). A scale in a flat key may show differently in Cubase. Not checked against a fixture. Low.
5. **One bad chord fails the whole project import.** `chord_events` and `scale_events` raise `ValueError` for a chord without exactly one 20- or 24-byte `ChordData`, or a scale without a name; `import_cubase` turns that into "Could not read Cubase project" [read]. Unknown chord *shapes* are skipped with a warning, as planned. Whole-file failure is allowed by the project rule "fail cleanly". Low; mention only.
6. **Plan and brief text now contradict the code and format doc.** Brief and plan say the bass is `ChordData` byte 5 and the scale root is at body offset 9. The code and `CUBASE_FILE_FORMAT.md` 4.12 use byte 4 and "the u32 before the last 4 bytes", with the reasons recorded; the format doc says the plan is wrong. Also stale in the same doc: the object table still says `ChordData` "Hypothesis only", `MScaleEvent` "Not decoded" and `MChordTrackEvent` "reported as skipped". Docs only.
7. **No test covers finding 1, finding 3, or the name field's own right-click menu** (Part C plan says it keeps its text menu).
8. **Part C has never been run by the owner**, and its README screenshots were regenerated.

Known open correctness question: **`Cdim` block chords are not recognised when converted back to chords in Cubase** (section 6, item 4). Cause unknown.

## 6. The manual checklist: what is wrong with it

File: `docs/development/TEST_CHECKLIST.md`. 587 lines. Sections 8w (Part A, owner round 1), 8x (Part B), 8y (Part C, untested). **Nothing in it can be trusted as current until the points below are settled.**

1. **Uncommitted working-tree edits.** `git diff` shows boxes ticked and text changed: two "Fixed, retest" items in 8w ticked; 8x groups 1 to 3 and part of 4 ticked; the 8x intro rewritten about Cubase's bar offset; a new Cdim item; three new unticked items (c34r, c34r timeline, GA). I do not know who ticked them. AGENTS.md says the owner ticks. **Question for the owner (Q3).**
2. **Section 8w is out of date after Part C.** Group 3 (ticked) tests Move Up / Move Down greyed-out behaviour; group 8's list of mirror-mode menu items includes Mute. Part C removed those items from the menu (plan, "Part C: decisions"; 8y says it "replaces" them). The old steps are still ticked and would now be impossible to run. Also many 8w steps say "right-click a track"; after Part C that works only on a track *header*.
3. **8x group 7** (marker vs text events) is a decision request, not a test: the owner is to compare and choose. The plan leaves it open. The plan also records that Cubase ignores text events completely and Reason ignores both. **Q4.**
4. **8x group 4, Cdim item.** An open investigation written as a checkbox, with a next step for the owner in Cubase. Our Cdim is C2, C3, Eb3, Gb3, which is Cm7b5's notes without the Bb. Cubase recognised the other chords but gave no chord for bar 7. Evidence: `c34-reimport-no-dim.png` (untracked).
5. **8x intro** says the app "doesn't apply" the project's display bar offset and that Cubase's bar N is the app's bar N+1 for the c34 projects. The code does record an offset (`Source.display_bar_offset`, "recorded, not applied") [read]; the specific "bar 7 vs bar 8" claims for c34 I did not verify against Source Info.
6. **Numbers checked** [ran]: GA first chords, counts, chord-clip ends, as in section 5. The GA wording about "a little past the end of hbar Sample Pack Kit" and `MIDI 01`'s edge for c34r need the GUI. **[unverified]**
7. **8y (Part C) is complete but untried.** It contains steps for features that the owner has never seen working.
8. The checklist's own header says feature sections go "before section 9, headed with its branch". 8w, 8x and 8y follow that.

## 7. The new bug (`samples/chord-track/new-bug/`)

Files: `before.mid`, `after.mid`, `dragged-out.mid`, `empty-track-was-exported.png`. No written description exists; this is my reading of the evidence. **[read]/[ran]**

- The workspace (screenshot) holds a chord track `Chords` (blocks/both), a `Melody` track, and a second `Melody` track that came from an earlier dragged-out file, `Range 1.mid`, whose three notes sit in bars 1 to 2. A range is set 3.3.000 to 5.3.000 with all tracks ticked.
- `dragged-out.mid` (the range dragged out) holds `Chords`, `Chords (notes)`, a `Melody` with three notes, and a **second `Melody` that has no notes** (only a program change). That empty track is what the file name refers to, I believe.
- I reproduced the same behaviour with plain tracks and no chords [ran]: with ranges set, a track that is included in the range but has no notes in it is exported as an empty track, in Rebase, Separate and Preserve modes. **So this is not chord-specific.** It is existing behaviour of range export.
- What the docs say: `tests/test_range_exclusion.py` (module docstring) records the rule "a track is silent in a range that excludes it … and is left out of the file when no range includes it". No document I read says what should happen to a track that is *included* but holds nothing in the range. The README says the left-out section is hatched and "the range still takes its time there, but that track is silent." [read]
- **Intended behaviour is not recorded anywhere I found, so I have not guessed it. Q2.**

## 8. Conflicts, contradictions and stale text found

Resolved by evidence:
- Roadmap lists the chord track and Part C under "Agreed, not started" although both are built. This follows AGENTS ("when a feature is finished, remove it"): the feature is not finished. Not a conflict.

**Needing the owner (nothing here has been changed):**

1. `docs/plans/0.6.0/chord-track.md` header says "plan accepted… Build brief not written yet… No branch yet", and its "Defaults I'm assuming" says "Cubase scale events are left out at first". Both contradict the later Part B decisions and the code (a build brief exists, the branch exists, scale events are imported as a separate track). Part B's own heading still says "plan not yet agreed as a whole". Should the plan's status be rewritten, and is Part B agreed? **Q5.**
2. Plan Part A says Move Up/Move Down are in the track menu; Part C removes them (agreed 2026-12-07). The Part A text was not updated. Same stale text in the checklist (section 6, item 2).
3. `docs/ROADMAP.md` is dated 2026-12-05 and predates the chord-track entries' later decisions. AGENTS says the roadmap is the only list of features. Update only when the feature finishes, or sooner? (low priority)
4. `samples/README.md` links to `../docs/plans/cubase-import.md` and `reason-import.md`; the files are now under `docs/plans/0.4.0/`. [read]
5. (Resolved 2026-12-09: AGENTS.md now says building uses the right model for the complexity, not automatically a cheaper one.)
6. Memory note `docs-live-in-agents-md` says "No 0.6.0 release branch exists yet"; it exists. Memory `daw-assumptions-check-with-user` links to a missing note `cubase-reader-fixture-workflow`. Memory only; project unaffected.
7. The Part B build brief told the build session "do not commit or push", yet several chord-track commits exist. I cannot tell whether the owner told the sessions to commit. **Q1.**

## 9. What I could not establish

- What exactly happened in the previous session, and whether any commit on the branch was made without the owner's say-so.
- Who ticked the uncommitted checklist boxes.
- The intended behaviour for the empty-track bug.
- Anything that needs the GUI or a DAW.
- Whether `origin` reflects what the owner thinks is published; I did not contact GitHub.

## 10. Owner's answers (2026-12-09) and what is still open

- **Q2 answered: leave the empty track out.** An included track with no notes in the range is not written. **Not yet planned or built.** Still to settle in the plan: whether "no notes" means a track holding only carried state (program change, controllers) is also left out; whether it applies to chord tracks (blocks or text) with nothing in the range; whether it applies to Preserve and Separate modes and to the per-range drag-out (my reproduction shows all modes behave the same today); whether it belongs on this branch or a `fix/` branch. It touches `core/export_smf.py` (`_build_exports`, `_segmented`) and tests that may expect the empty track (check `tests/test_range_exclusion.py`, `test_export_assembly.py`, `test_range_drag_out.py`).
- **Q3 answered: the working-tree ticks are the owner's and stand.** They are still uncommitted; commit only when told.
- **Q5 answered: Part B is agreed as a whole.** The chord-track plan's stale header, the "scale events left out" default and the Part B heading were corrected (uncommitted edit to `docs/plans/0.6.0/chord-track.md`).
- **Checklist rewrite: a draft was requested.** See `docs/development/TEST_CHECKLIST-draft-delete-me.md` (git-ignored). `TEST_CHECKLIST.md` itself is unchanged by this session.
- **Q6 answered: refuse the move.** Merge Into, Move Clip to Track, lane drag (including Option-drag copy) and dropping a file onto a chord track are to be blocked, with a status-bar reason; untag first to put notes there. **Not yet planned or built.** Plan must settle: whether chord-event clips may still move between chord tracks; what a drop on a chord track's lane or header does (new track instead?); mirror mode; tests.
- **Q7 answered: keep the Cubase import-rule change** (any track, including chord and scale tracks, counts). Add a test for the edge case when next in that code.
- **Mute check answered by the owner: the chord tracks in Ditty, Beat003vs, vocalfun and BBCSO really are muted in Cubase.** So the mute bit reading is now supported by five projects, not one fixture; review finding 2 is closed. The format doc's "not confirmed in Cubase" line and checklist 8x group 6 last step are now out of date.
- **Q1 still open:** what went wrong in the previous session, and whether the 11 commits (especially `321b48a` Part C and `7061155`) are as wanted.
- **Q4 still open:** marker or text events for imported Cubase chords (checklist 8x group 7); also the Cdim re-import question (8x group 4).

## 11. Suggested next steps (for the owner to choose; nothing started)

1. Settle Q1 to Q5.
2. Rewrite the checklist: retire or reword the Part A steps Part C made impossible, turn the Cdim and marker-vs-text items into decisions outside the checklist, and keep only steps an owner can run and tick. Owner reviews before commit.
3. Write a plan for the two agreed fixes (empty track left out of range exports; refuse non-chord clips into a chord track) for the owner to agree before any code. (The code review itself is done, section 5.)
4. Run Part C's manual test (8y) and the unticked 8x groups 4 to 7.
5. Settle the empty-track behaviour, plan it, then fix it.
6. Update the plan status and roadmap, push the two local commits when asked, open the PR into `release/0.6.0`.

## 12. Plans agreed 2026-12-09 (nothing built)

- `docs/plans/0.6.0/chord-track-refuses-non-chord-clips.md` (on `feature/chord-track`, uncommitted): agreed, all design questions answered.
- `docs/plans/0.6.0/range-export-empty-tracks.md`: agreed. Its code goes on `feature/chord-track` for now.
- The owner has **not yet said to build**. Building is normally a separate session from a complete brief, on the model that suits the complexity (AGENTS.md).

## 13. Empty-range fix built (2026-12-09)

Built by an Opus 5.5 session as `a72160d` (local, not pushed; the owner approved the commit in that session). Reviewed by me: behaviour matches `range-export-empty-tracks.md`, full suite 1256 passed and 3 skipped on four runs. The song-title behaviour and the recaptured `session-v1/v3-exports.json` reference exports are now recorded in the plan. Checklist section 8z is unticked, for the owner. Still to do: the chord-track clip refusal (brief written, model approved: Sonnet 5.5 with a review gate), then the owner's manual tests (8y, 8z, rest of 8x).
