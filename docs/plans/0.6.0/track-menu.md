# Feature: track menu on the colour pop-up

Status: **agreed by the owner and reviewed for missing cases by a fresh session** (2026-12-13). The owner's answers to the review are included. Not to be built until the owner says so. For 0.6.0, on its own branch, `feature/track-menu`, from `release/0.6.0`.

## What changes

Today a track's actions are on a right-click menu, separate from the pop-up on its colour box. They become one menu, on the colour box, and three small dots on the box show that it's there.

It was built once before, as `321b48a` on the abandoned chord branch. The owner tested that build and liked it ("a much nicer UI"). This plan is the same menu without the chord track parts, plus the owner's answers of 2026-12-13.

## Behaviour

### Opening it

- **Click the colour box:** the pop-up opens below it, as now.
- **Right-click a track header:** the same pop-up opens at the pointer.
- **Right-click the track name:** the same pop-up, unless the name is being edited. While editing, the field keeps its cut, copy and paste menu. In mirror mode the name is read-only, so it's always the pop-up; ⌘C or Ctrl+C still copies selected text.
- **If a name is being edited** when the pop-up is opened from a colour box or another part of a header, the typed name is saved first, as its own undo step, and then the pop-up is built. So **Merge Into** on another track shows the new name.
- **After right-clicking a name,** the keyboard goes back to the timeline, so **M**, Delete, Tab and Escape work there.
- **Right-click an empty part of a lane:** nothing. Today it opens the track menu.
- **Three dots** sit along the foot of the colour box, inside it, in the colour used for its channel number. The box stays the same size.
- **Tooltip** on the box: "Track menu: colour, export MIDI channel and track actions", then the channel setting as now. While mirroring: "Track menu: mute/solo, save and source info", then the channel setting.

### What it holds

In this order, with the labels used today:

| Item | When |
|---|---|
| Colour swatches, **More colours…** | Not while mirroring |
| **Export MIDI channel** ▸ | Not while mirroring |
| **Follow File's Mute/Solo** | Only while mirroring. Greyed out when nothing differs. |
| **Rename** | Not while mirroring |
| **Merge Into** ▸ | Not while mirroring. Greyed out with only one track. |
| **Use This Track's Tempo Map** | Not while mirroring. Only if the track's file has a tempo map; ticked when it's the one in use. |
| **Save This Track…** | Always |
| **Source Info…** | Always |
| **Remove Track** | Not while mirroring |

**Mute, Move Up and Move Down go.** The header has **M** and the ⋮⋮ handle.

### The clip menu

It holds clip actions only: its **Track:** submenu goes. While mirroring there are no clip actions, so right-clicking a clip does nothing.

### Short lanes

In a track row shorter than 45 pixels, the line with the file name and channels is hidden. Today, at 42 or less, it's drawn over the colour box and would cover the dots. The controller box beside it already hides below 45, so the whole second line now shows or hides together.

The line's tooltip (source details and original track name) goes with it. **Source Info…** has the source details. A row made taller by its controller strip still shows the line.

When the line comes back, its text is shortened again to fit. Today that happens only when the header refreshes, so after a short lane grows the end can be cut off.

## Decisions

| Decision | Who and when |
|---|---|
| What moves, what goes, the clip menu, header-only right-click, dots on the box | Owner, 2026-12-07. Tested by the owner on the old branch. |
| Losing Move Up and Move Down is fine, though the ⋮⋮ drag doesn't scroll the track list. Scrolling is a roadmap suggestion, not part of this. | Owner, 2026-12-13 |
| Right-clicking the name opens the track menu unless the name is being edited. The old build always gave the text menu. | Owner, 2026-12-13 |
| Hide the file name line when there's no room for it | Owner, 2026-12-13 |
| A save that arrives while the pop-up is open, in mirror mode, is applied straight away and the pop-up stays open | Owner, 2026-12-13 |
| From the review: save a name being typed before the menu opens; the mirror mode tooltip; the keyboard goes back to the timeline; losing right-click ▸ Copy on a name while mirroring is fine; shorten the file name line again when it comes back | Owner, 2026-12-13 |

**Not in this feature:** the chord track's actions (they join this menu when that feature is built), the drag handle on the header, scrolling while reordering, and any change to what an action does.

## Every operation in APP.md

This changes how actions are reached, not what they do. No model field, export or session data changes.

| Operation | What it does to the menu, or the menu to it |
|---|---|
| Move, copy, duplicate, trim, split, butt, restore, mute or delete a clip | No change. The clip menu keeps all its clip actions. |
| Move a clip to another track, or to New Track | No change. A new track's header has the same pop-up. |
| Mute, solo | Mute leaves the menu. **M** and **S**, and their Option/Alt-clicks, are unchanged. |
| Merge tracks | Same action, now in the pop-up. The track whose menu it is goes; the target stays. |
| Remove track | Same action, in the pop-up as well as on ✕ |
| Reorder | Only by dragging ⋮⋮ |
| Rename | Click the name, or **Rename** in the pop-up, which selects the name for typing |
| Colour, export channel | No change |
| Drop or import | No change. Dragging over a lane or header doesn't use these menus. |
| Choose a tempo map | **Use This Track's Tempo Map** moves to the pop-up. The Timing menu and the ruler's right-click menu are unchanged. |
| New | No change |
| Ranges: add, move, resize, rename, delete, lock, unlock | No change. A range's own right-click menu is unchanged. |
| Export whole, export ranges, trim silence, drag out | No change |
| Save This Track | Same action, in the pop-up |
| Mirror mode | The colour box is switched on, where today it's off. Its pop-up has only the three allowed actions. A save that lands while it's open is applied. If the track has gone, its actions change nothing: **Save This Track…** says there are no tracks to export, and the others do nothing. |
| Undo | Same steps as now. Opening or closing the pop-up adds none, but a name still being typed is saved first, which is its usual one step. |
| Save and reopen | Nothing new is saved. Timed saves already wait while any menu is open. Quitting doesn't wait for one, as today. |

## How to build it

Use `git show 321b48a` as a reference only. It doesn't apply cleanly, and it includes chord code.

1. **`ui/main_window.py`**
   - `_add_track_actions` keeps its name. It loses Mute, Move Up and Move Down, and the track panel calls it to fill the action part of the pop-up.
   - Remove `track_menu`, its two signal connections, and the **Track:** submenu in `clip_menu`. While mirroring, `clip_menu` returns without showing anything.
2. **`ui/timeline.py`:** remove `trackContextMenuRequested` and the `lane` case in `_context_menu`.
3. **`ui/track_panel.py`**
   - Draw the dots in a small `QToolButton` subclass for the colour box.
   - `_build_color_menu` adds the track actions after the channel choices. While mirroring it adds only the track actions.
   - `_apply_mirror_state` leaves the colour box enabled.
   - `contextMenuEvent` opens the pop-up at the pointer. Remove the two context menu signals.
   - Hide the info line below `BOX_MIN_LANE`, where the controller box is hidden. Shorten its text again when it's shown: today only `refresh` does that, not `resizeEvent`.
   - Commit a name being edited, in any header, before building the pop-up.
4. **`ui/controller.py`:** the `ms_note` tooltip says "Right-click the track and choose Follow File's Mute/Solo". Point it at the track's menu, on its colour box.

### Two traps

- **A right-click puts the cursor in the name field before the menu is asked for.** The field already has focus when its own mouse press handler runs, so neither that handler nor `hasFocus()` can tell whether the name was being edited. Record it when focus arrives (the focus-in event). If the right-click itself brought the focus, the name wasn't being edited: move the focus to the timeline, then open the pop-up.
  - macOS asks for the menu when the button goes down, Windows when it comes up. Both have to work.
- **The pop-up must belong to the window, not the header.** The old build's belonged to the header. When a mirrored save removed the track while **Source Info** was open from the pop-up, the pop-up was destroyed underneath it. It didn't crash when tried, but don't rely on that. Keep one pop-up and replace it when the next one opens. It must still be readable from the header as `_color_menu`, which existing tests use. Actions look the track up by id, as they do now.

Left as it is: in mirror mode, right-clicking the greyed-out ✕ does nothing, as today.

## Tests

New file `tests/test_track_menu.py`, using `app` and `win` from `test_ui_assembly`:

- The pop-up's items and order; Mute, Move Up and Move Down are absent.
- Rename, Merge Into, Save This Track, Source Info and Remove Track each work from the pop-up. Where an action can be undone, it's one step.
- Clicking the box and right-clicking the header give the same items, at the right place.
- Right-clicking the name: the pop-up when it isn't being edited, and the cursor isn't left in the field; the text menu when it is. Use real press events, not only a context menu event, or the first trap is missed. Cover both platforms with `QStyleHints.setContextMenuTrigger`, and put the setting back afterwards.
- After right-clicking a name, the timeline has the keyboard.
- With a name half typed, opening the pop-up from that header's box, and from another header, saves the name in one undo step. The other track's **Merge Into** shows it.
- A lane has no track menu, and the clip menu has no **Track:** submenu.
- The dots show on light and dark colours.
- The info line hides below 45 and comes back above it, including in a row made taller by a controller strip. When it comes back, its text fits.
- While mirroring: the three items only, and the tooltip; a save that keeps the track, and one that removes it, while the pop-up is open; and one that removes it while Source Info is open from the pop-up.

Existing tests that change:

| File | Why |
|---|---|
| `test_mirror_mode.py` | The menu's items, the clip menu while mirroring, and the colour box being enabled. `test_track_headers_are_read_only_but_mute_and_solo_work` clicks the box, which now opens the pop-up: close it, so it isn't left open for later tests. |
| `test_controller_display.py` | It lists the pop-up's submenus: **Merge Into** joins them |
| `test_track_export_channel.py`, `test_timeline_management.py` | Should pass unchanged. If they don't, find out why before editing them. |

Run the full suite four times.

## Documents, on the feature branch

- **README:** the tempo map paragraph, Source Info, the colour box paragraph in Step 2, the menus picture and its caption, mirror mode's Follow File's Mute/Solo, what you can't do while mirroring, and the quick reference rows that say "right-click" for a track action.
- **Screenshots:** every picture with a track header changes. `tools/make_readme_screenshots.py` calls `track_menu`, and replaces `QMenu` only in `main_window`, but the pop-up is built in `track_panel`. Change it to grab the pop-up, then run it to remake them all.
- **[DEVELOPMENT.md](../../development/DEVELOPMENT.md):** the tip on patching `main_window.QMenu` in tests needs to mention `track_panel` for the track menu.
- **[APP.md](../../APP.md):** a row in Features; the reorder and clip menu changes; under "Not in the app", that the ⋮⋮ drag doesn't scroll the track list.
- **[TEST_CHECKLIST.md](../../development/TEST_CHECKLIST.md):** "Right-click a track ▸ Source Info…" becomes the track's header. Add the steps below.
- **When finished:** remove the roadmap entry and delete this plan.

## Manual checks for the owner

For **Being tested now**. The builder tries each step first, or marks it "not tried".

1. The dots are easy to see on light, dark, black and white boxes, with and without a channel number. (Windows: at release time, with a two-digit channel.)
2. Click a colour box and use each action once.
3. Right-click the header, then the name: the same pop-up. Click the name to edit it, then right-click: cut, copy and paste. Close that menu: you can carry on editing.
4. Right-click an empty lane: nothing. Right-click a clip: clip actions only.
5. Make the lanes as short as they go: the box and its dots are clear.
6. Mirror a project, open a pop-up, then save in the DAW: the timeline updates and the pop-up still works.

## Building it

**Recommended model: Sonnet 5.5**, for the owner to confirm. It's a small change in four files, Sonnet built the version that passed the owner's tests, and the two hard parts are spelled out above. Build it in one part, in a separate session.
