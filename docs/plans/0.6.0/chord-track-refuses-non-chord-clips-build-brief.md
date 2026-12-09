# Build brief: a chord track refuses clips from other tracks

Status: **brief awaiting the owner's approval of the model below (2026-12-09).** Plan (the authority): [chord-track-refuses-non-chord-clips.md](chord-track-refuses-non-chord-clips.md), agreed 2026-12-09. Branch: `feature/chord-track`. Do not start until the owner says to build. **Run after, not alongside, the empty-range build:** both touch `ui/controller.py` and `ui/timeline.py`, and two writers must never touch the same files.

## Recommended model: Sonnet 5.5 (`claude-sonnet-5-5`), with one review gate

**Why.**
- The rule is fully decided and small: one helper, "may this clip go from this track to that track", applied at each place a clip changes track. Allowed when source and destination are the same, or both are tagged chord tracks, or neither is; refused when exactly one is.
- The work is mostly mechanical: call the helper at six known sites (listed below), grey out menu items, add a plan_drop filter, write tests. Each site has an existing neighbouring test to copy.
- A mistake here is loud, not silent: a refused move that should be allowed, or the reverse, shows up in a test or in the first manual try. Data is not silently lost in the way the empty-range change could lose it.
- It is cheaper and fast enough, and the plan leaves no design question open.

**What would make me choose Opus 5.5 instead.**
- The riskiest step is the timeline drag (`Timeline` live clip move, which checkpoints once, handles copy-drag and the "below the last lane" new-track case). If you want the drag step done by a stronger model, do that step with Opus and the rest with Sonnet, or build the whole brief with Opus.
- The project already had one intermittent-crash episode from a hand-built window in a Sonnet-written UI test (the 2026-11-18 note in AGENTS.md). Sonnet must follow the fixture rule below; if you would rather not take that risk, choose Opus.

**Review gate whichever model builds:** I look at the timeline drag and `plan_drop` diffs before anything is ticked, because those are where the rule can leak.

**Owner decides.** Say "Sonnet 5.5", "Opus 5.5", or a split, or ask me to explain further.

## Read first

`AGENTS.md`, the plan above, [chord-track.md](chord-track.md) (Part A behaviour, Part C decisions), and `docs/development/DEVELOPMENT.md`. Read `tests/test_chord_track_ui.py`, `tests/test_track_menu.py` and the drop tests in `tests/test_ui_assembly.py` before writing tests.

## What to build (only what the plan says)

The rule: **clip edits are allowed only within a chord track and between tagged chord tracks.**
- **In:** a clip from a non-chord track may not go into a chord track.
- **Within:** a chord track's own clips can be moved, trimmed, split, copied, deleted and muted inside it.
- **Between chord tracks:** moving, copying and merging between tagged chord tracks is allowed, and each clip keeps its own event type (marker or text).
- **Out:** a chord track's clip may not go to a normal track, and not to a new track either ("Move Clip to Track ▸ New Track", or dragging below the last lane).
- A **dropped file's track** joins a same-named chord track only if it passes `chords.tag_problem` (all markers or text, at least 75% chord names); otherwise it becomes a new track as usual.

Steps:
1. `core/document.py`: one helper and the message strings. Every path below uses it; no path re-implements the rule.
2. `ui/controller.py`: `merge_tracks`, `move_clip_to_track` (including the New Track case), `move_clip_live` and `duplicate_clip` with a destination use the helper. A refusal makes **no undo step**, changes nothing, and emits the reason to the status bar.
3. `ui/timeline.py` clip drag: a lane that refuses the clip is treated as the current track, so the clip stays on its previous lane with no special cursor; the reason is said once on release. The "below the last lane" new-track route is refused for a chord clip.
4. `ui/main_window.py`: in the clip menu's "Move Clip to Track" list (and "New Track" for a chord clip) and the track menu's "Merge Into" list, refusing destinations are greyed out with the reason as the tooltip.
5. `core/placement.py` `plan_drop`: a chord track is a match candidate for an imported track only if that track passes `chords.tag_problem`. **Do not change `assign_tracks`**; `core/mirror.py` uses it and must behave exactly as before.
6. Unchanged: mirror mode (moves and drops stay blocked there), tagging, export, loading old sessions (no migration, no export warning), anything not named above.

## Constraints

- **Do not commit or push.** Stage nothing.
- **Reuse the fixtures:** `from test_ui_assembly import app, win`. **Never build `MainWindow()` by hand** in a test (it made the whole suite segfault intermittently, 2026-11-18). After adding UI tests, run the **full suite four times**: `.venv/bin/python -m pytest -q`. Baseline today: 1198 passed, 3 skipped.
- If something needs a decision, stop and ask. Do not fix anything beyond the plan.
- Regression test for each behaviour. Existing tests that now fail because of the rule are listed for the owner, not silently edited.
- Docs on this branch, in the same change: README (the track menu and chord track text), the chord-track plan (add the rule to the behaviour section), a new numbered section in `docs/development/TEST_CHECKLIST.md` before section 9 headed `feature/chord-track`, left **unticked**.

## Tests (from the plan)

Within a chord track and between two chord tracks: move, copy and merge work. A chord clip to a normal track, to a new track, or merged into a normal track: refused. A notes clip into a chord track: refused, including a marker/text-only clip from a non-chord track. Drops: a notes track named like the chord track becomes a new track; a marker `Chords` track at 75% or more joins; one below 75% becomes a new track; other tracks in the file match normally. Menu items greyed with the tooltip. Mirror mode unchanged and the chord-track mirror tests still pass. The reproduction from the review (a Melody merged into a block-chords chord track) can no longer be made.

## Report back

What was built; the results of each of the four full-suite runs; any existing test that had to be listed; anything left alone and why; whether the files changed match the files the plan names.
