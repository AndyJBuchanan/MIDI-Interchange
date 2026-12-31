# Release history

One row per published release, newest first. The release skill (`.claude/skills/release/SKILL.md`, step 6) says when to add a row.

| Tag | Version | Commit | Notes |
|---|---|---|---|
| `v0.5.0-pre` | 0.5.0 | `34c82cc` (published 2026-11-23) | Mirror mode, Cubase disabled tracks, linear time-base tracks and active track versions, the Reason current-copy fix, controller display, simplify controller data on export, the session sources dialog. Both platforms built from the tagged commit. The Windows tests were fixed on the release branch first (`b8a7ac2`, test only). |
| `v0.4.0-pre` | 0.4.0 | `fca8e29` (published 2026-11-16) | Open Cubase, Reason and DAWproject projects directly, clip mute and the M key, Z to zoom to fit. Both platform builds installed and smoke-tested from the tagged commit. |
| `v0.3.0-pre` | 0.3.0 | `60f9f3b` (published 2026-11-14) | Session persistence and single-instance file handoff, track export-channel overrides, tempo/marker UI, clip splitting and contextual Shift move/copy. Both platform builds installed and smoke-tested. |
| `v0.2.2-pre` | 0.2.2 | `8a6ddbf` (published 2026-11-12) | Both platforms built from the tagged commit. Clip trims, About box, drag-in auto-scroll, mute/solo with range locks, range file names. 0.2.1 was never released. |
| `v0.2.0-pre` | 0.2.0 | `7145b12` (published 2026-11-10) | Both platforms built from the tagged commit. The Windows tests were fixed on main first (PR #3, test helper only). |
| `v0.1.0-pre` | 0.1.0 | `9092edb` (published 2026-11-09) | First public pre-release. The Windows files were built from the Windows working copy before the commit authors were rewritten. Their code is identical to the tagged commit apart from the macOS-only "⌥-drag" hint text. |

## Old plans

Plans are deleted once their feature is built. Commit `99008ef` has all those written up to then, for 0.2.2 to 0.6.0. List them with `git ls-tree -r --name-only 99008ef docs/plans/`, and read one with `git show 99008ef:docs/plans/0.2.2/mute-solo.md`. Five plans are later: the track menu's, `git show 4024ce7:docs/plans/0.6.0/track-menu.md`; the single-track drag's, `git show 2653f62:docs/plans/0.6.0/track-drag-out.md`; the one for chord tracks, `git show 42dae0b:docs/plans/0.6.0/chord-track.md`, which replaced an earlier one, `git show 928922a:docs/plans/0.6.0/chord-track.md`; the one for leaving out empty tracks, `git show a27ccd1:docs/plans/export-empty-tracks.md`; and the one for Cubase lyrics, `git show 42b8f2c:docs/plans/0.6.0/cubase-lyrics.md`, written before held words were worked out in testing (see the [interop findings](../investigation/INTEROP_FINDINGS.md#lyrics-in-a-midi-file-and-cubase-16-tested-by-hand-2026-12-13-and-2026-12-14)). They are history: [APP.md](../APP.md) says what the app does now.
