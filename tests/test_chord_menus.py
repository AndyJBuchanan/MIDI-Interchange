"""Chord tracks in the window: their order, menu items that say why they can't be used, and the count of names
that block chords leave out (docs/plans/0.6.0/chord-track.md, part 2)."""
from __future__ import annotations

from fractions import Fraction as F

import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import QPoint  # noqa: E402
from PySide6.QtWidgets import QApplication, QMenu  # noqa: E402

from test_chord_lanes import by, cw, names_file, order, stacks, state, tag, track_menu  # noqa: E402,F401
from test_range_drag_out import drags  # noqa: E402,F401
from test_track_drag_out import add, drag, saves, status  # noqa: E402,F401
from test_ui_assembly import app, win  # noqa: E402,F401

from midi_interchange.core.chords import EXPORTS  # noqa: E402
from midi_interchange.core.export_smf import ExportMode, ExportOptions, build_exports  # noqa: E402
from midi_interchange.ui import main_window  # noqa: E402
from midi_interchange.ui.export_panel import start_file_drag  # noqa: E402


# -- the order ---------------------------------------------------------------------

def test_chord_tracks_are_reordered_among_themselves(cw):
    ctl = cw.ctl
    ctl.import_payloads([names_file({0: "Em"}, 4, "Third", "t.mid")])
    ctl.set_chord_track(by(cw, "Third").id, True)
    assert order(cw) == ["Chords", "More", "Third", "Bass", "Keys"]
    for name, index, want in (("Third", 0, ["Third", "Chords", "More"]), ("Third", 1, ["Chords", "Third", "More"]),
                              ("Chords", 4, ["Third", "More", "Chords"]), ("More", -1, ["More", "Third", "Chords"])):
        before, undo = state(cw), len(ctl._undo)
        ctl.move_track(by(cw, name).id, index)
        assert order(cw) == [*want, "Bass", "Keys"] and len(ctl._undo) == undo + 1
        after = state(cw)
        ctl.undo()
        assert state(cw) == before
        ctl.redo()
        assert state(cw) == after
    was = state(cw), stacks(cw)
    cw.said.clear()
    ctl.move_track(by(cw, "Chords").id, 4)                          # as far down as it goes already
    assert (state(cw), stacks(cw)) == was and not cw.said
    names = [t.name for t in ctl.build_exports()[0].midi.tracks[1:]]
    assert names == ["More", "Third", "Chords", "Bass", "Keys"]
    for name in ("Chords", "Third", "More"):                        # the order at the top isn't the place below
        ctl.set_chord_track(by(cw, name).id, False)
    assert order(cw) == ["Bass", "Keys", "Chords", "More", "Third"]


@pytest.mark.parametrize("name, to, line, want", [
    ("More", 0, 0, ["More", "Chords", "Bass", "Keys"]),
    ("Chords", 2, 2, ["More", "Chords", "Bass", "Keys"]),
    ("Chords", 4, 2, ["More", "Chords", "Bass", "Keys"]),           # below the ordinary tracks: last of the chord tracks
    ("Keys", 0, 2, ["Chords", "More", "Keys", "Bass"]),             # above the chord tracks: just below them
    ("Bass", 4, 4, ["Chords", "More", "Keys", "Bass"])])
def test_the_grip_shows_where_the_track_will_land(cw, name, to, line, want):
    panel, tl = cw.track_panel, cw.timeline
    grip = panel.header(by(cw, name).id).grip
    at = panel.mapToGlobal(QPoint(5, tl.header_h() + tl._ensure_rows()[to] + (1 if to == 0 else -1)))
    grip.pressed.emit(at)
    grip.moved.emit(at)
    assert panel._drop_index == line and panel._indicator().geometry().y() == tl.row_y(line) - panel._voffset - 1
    grip.released.emit(at)
    assert order(cw) == want and not cw.said


@pytest.mark.parametrize("name, to, row", [("More", 0, 0), ("Chords", 2, 1), ("Keys", 0, 2), ("Bass", 9, 8)])
@pytest.mark.parametrize("start", [0, 30, 1000])
def test_a_reordered_track_is_shown(cw, name, to, row, start):
    """The view keeps the track at its top in place, which would hide one moved above it."""
    cw.ctl.import_payloads([names_file({0: "Em"}, 4, f"Extra {i}", f"{i}.mid") for i in range(5)])
    cw.resize(1000, 420)
    QApplication.processEvents()
    tl, bar = cw.timeline, cw.timeline.verticalScrollBar()
    assert bar.maximum() > 2 * tl.lane_h
    bar.setValue(start)
    cw.ctl.move_track(by(cw, name).id, to)
    assert order(cw).index(name) == row
    assert tl.header_h() <= tl.lane_top(row) and tl.lane_top(row) + tl.row_h(row) <= tl.viewport().height()


# -- greyed items ------------------------------------------------------------------

def clip_menu(w, clip, monkeypatch):
    shown = []

    class Recording(QMenu):
        def exec(self, *a):
            shown.append(self)
    monkeypatch.setattr(main_window, "QMenu", Recording)
    w.clip_menu(w.ctl.ws.find_clip(clip.id)[0].id, clip.id, QPoint(5, 5))
    return shown[0]


def items(menu):
    """{path: (action, its menu)} of everything that can be chosen."""
    out = {}
    for a in menu.actions():
        if a.menu():
            out.update({(a.text(), *k): v for k, v in items(a.menu()).items()})
        elif a.text():
            out[(a.text(),)] = a, menu
    return out


def reason(menu, *path):
    """The tooltip of a greyed item, or None when it can be used."""
    a, of = items(menu)[path]
    assert a.isEnabled() or of.toolTipsVisible()
    return None if a.isEnabled() else a.toolTip()


OVERLAP = "Clips on a chord track can't overlap, and there is one in the way on “{}”"


def test_what_a_clips_menu_offers(cw, monkeypatch):
    ctl = cw.ctl
    chord = by(cw, "Chords").clips[0]                               # 0 to 12
    more = by(cw, "More").clips[0]                                  # 0 to 4
    bass = by(cw, "Bass").clips[0]
    menu = clip_menu(cw, chord, monkeypatch)
    assert reason(menu, "Duplicate Clip (after it)") is None
    assert reason(menu, "Move Clip to Track", "More") == OVERLAP.format("More")
    assert reason(menu, "Move Clip to Track", "Bass") == "A chord track's clips can only go on another chord track"
    assert reason(menu, "Move Clip to Track", "New Track") == "This is the only clip on its track"
    menu = clip_menu(cw, bass, monkeypatch)
    assert reason(menu, "Move Clip to Track", "Chords") == "Only clips from another chord track can go on a chord track"
    assert reason(menu, "Move Clip to Track", "Keys") is None and reason(menu, "Duplicate Clip (after it)") is None
    ctl.move_clip(by(cw, "More").id, more.id, F(12))                # clear of the other, but not of its copy
    ctl.duplicate_clip(more.id, F(17))
    menu = clip_menu(cw, more, monkeypatch)
    assert reason(menu, "Move Clip to Track", "Chords") is None and reason(menu, "Move Clip to Track", "New Track") is None
    assert reason(menu, "Duplicate Clip (after it)") == OVERLAP.format("More")
    ctl.trim_clip_live(more.id, "end", F(14))
    ctl.duplicate_clip(more.id, F(14))
    assert reason(clip_menu(cw, more, monkeypatch), "Restore Full Clip") == OVERLAP.format("More")


def test_what_merge_into_offers(cw):
    menu = track_menu(cw, "Chords")
    assert reason(menu, "Merge Into", "More") == OVERLAP.format("More")
    assert "another chord track" in reason(menu, "Merge Into", "Bass")
    assert "another chord track" in reason(track_menu(cw, "Bass"), "Merge Into", "Chords")
    assert reason(track_menu(cw, "Bass"), "Merge Into", "Keys") is None
    cw.ctl.move_clip(by(cw, "More").id, by(cw, "More").clips[0].id, F(12))
    a, _ = items(track_menu(cw, "More"))[("Merge Into", "Chords")]
    assert a.isEnabled()
    a.trigger()
    assert order(cw) == ["Chords", "Bass", "Keys"] and len(by(cw, "Chords").clips) == 2


def test_a_greyed_item_is_one_that_would_be_refused(cw, monkeypatch):
    """And no other: what each menu offers is what the edit then allows, with chord tracks and without."""
    ctl = cw.ctl
    more = by(cw, "More").clips[0]
    ctl.move_clip(by(cw, "More").id, more.id, F(6))
    ctl.trim_clip_live(by(cw, "Chords").clips[0].id, "end", F(6))
    ctl.duplicate_clip(by(cw, "Chords").clips[0].id, F(8))
    ctl.trim_clip_live(by(cw, "Bass").clips[0].id, "end", F(2))
    QApplication.processEvents()
    kinds = ("Duplicate Clip (after it)", "Restore Full Clip", "Move Clip to Track", "Merge Into")
    seen = {True: 0, False: 0}
    menus = [lambda c=c: clip_menu(cw, c, monkeypatch) for t in ctl.ws.tracks for c in t.clips]
    menus += [lambda n=n: track_menu(cw, n) for n in order(cw)]
    for menu in menus:
        for path in [p for p in items(menu()) if p[0] in kinds]:
            before, was = state(cw), stacks(cw)
            a, _ = items(menu())[path]
            enabled, tip = a.isEnabled(), a.toolTip()
            cw.said.clear()
            a.setEnabled(True)
            a.trigger()
            seen[enabled] += 1
            if enabled:
                assert len(ctl._undo) == len(was[0]) + 1 and not cw.said, path
                ctl.undo()
            else:
                assert stacks(cw) == was and cw.said == [tip], path
            assert state(cw) == before
    assert min(seen.values()) > 10


def test_the_save_items_say_why_they_are_greyed(win):
    t = tag(win, names_file({0: "X", 4: "X"}, 8))
    ctl = win.ctl
    whole, ranges = "Save This Track…", main_window.SAVE_TRACK_RANGES
    ctl.set_export_mode(ExportMode.WHOLE)
    menu = track_menu(win, "Chords")
    assert reason(menu, whole) is None
    assert "set Export to one of the Ranges choices" in reason(menu, ranges[ExportMode.WHOLE])
    ctl.set_chord_export(t.id, "blocks")
    ctl.set_export_mode(ExportMode.REBASE)
    ctl.add_range(F(0), F(4))
    menu = track_menu(win, "Chords")
    assert "no block chords" in reason(menu, whole)
    assert reason(menu, ranges[ExportMode.REBASE]) == "Nothing to export: this track has nothing in the ranges"
    assert reason(track_menu(win, "Bass"), ranges[ExportMode.REBASE]) is None


# -- names left out of block chords ------------------------------------------------

NAMES = {0: "Intro", 2: "C", 4: ["F", "loud"], 6: "G", 8: "Am", 9: "Dm", 10: "C", 12: "F", 13: "G", 14: "C", 15: "Coda"}
TWO, ONE = "names aren't chords, so the block chords leave them out", "1 name isn't a chord, so the block chords leave it out"


@pytest.fixture
def named(win):
    t = tag(win, names_file(NAMES, 16))
    win.ctl.set_chord_export(t.id, "blocks")
    win.ctl.set_export_mode(ExportMode.WHOLE)
    return win


def count(ws, **options):
    return [len(r.not_chords) for r in build_exports(ws, ExportOptions(**options))]


def test_the_count_is_of_the_names_in_the_exported_part(named):
    ctl, ws = named.ctl, named.ctl.ws
    t = by(named, "Chords")
    assert count(ws) == [3]
    first, second, third = (ctl.add_range(F(a), F(b)) for a, b in ((0, 5), (4, 8), (6, 15)))
    for mode in (ExportMode.REBASE, ExportMode.PRESERVE):
        assert count(ws, mode=mode) == [2]                          # "loud" is in two ranges, and counts once
    assert count(ws, mode=ExportMode.SEPARATE) == [2, 1, 0]         # the end of a range isn't in it
    ctl.set_range_locked(first.id, True)
    ctl.set_range_track_included(first.id, t.id, False)
    assert count(ws, mode=ExportMode.REBASE) == [1]
    assert count(ws, mode=ExportMode.SEPARATE) == [0, 1, 0]
    ctl.trim_clip_live(t.clips[0].id, "start", F(3))
    assert count(ws) == [2] and count(ws, simplify_controllers=True) == [2]
    ctl.split_clip(t.clips[0].id, F(8), True)
    assert count(ws) == [2]
    ctl.toggle_clip_mute(max(t.clips, key=lambda c: c.start).id)
    assert count(ws) == [1]
    assert count(ws, track_ids=[by(named, "Bass").id]) == [0]


def test_markers_leave_nothing_out(named):
    t = by(named, "Chords")
    for choice, n in zip(EXPORTS, (0, 3, 3)):
        named.ctl.set_chord_export(t.id, choice)
        (result,) = named.ctl.build_exports()
        texts = [m.text for trk in result.midi.tracks for m in trk if m.type == "marker"]
        assert len(result.not_chords) == n and ("Intro" in texts) == (choice != "blocks")


def test_every_way_out_says_how_many(named, drags, saves):
    ctl, panel = named.ctl, named.export_panel
    t = by(named, "Chords")
    r = add(named, 0, 3, "Verse")
    ctl.set_export_mode(ExportMode.WHOLE)                           # the first range sets it to the ranges

    def tile():
        start_file_drag(panel.drag_tile, ctl, None, pytest.fail, panel.drag_tile.dragDone.emit)
    ways = [(named.save_midi, "Saved 1 file(s): ", 3), (lambda: named.save_track(t.id), "Saved 1 file(s): Chords.mid", 3),
            (tile, "Dragged 1 file(s)", 3), (lambda: drag(named, "Chords"), "Dragged Chords.mid", 3),
            (lambda: panel.drag_range(panel, r.id), "Dragged Verse.mid", 1),
            (lambda: named.save_track(by(named, "Bass").id), "Saved 1 file(s): Bass.mid", 0)]
    for way, words, n in ways:
        way()
        said = status(named)
        assert said.startswith(words) and said.endswith({0: ".mid", 1: ONE, 3: f"3 {TWO}"}[n]), said
    ctl.set_export_mode(ExportMode.SEPARATE)
    add(named, 4, 5, "Chorus")
    for way in (named.save_midi, lambda: named.save_track_ranges(t.id)):
        way()
        assert status(named).startswith("Saved 2 file(s)") and status(named).endswith(f"2 {TWO}")
    ctl.set_chord_export(t.id, "markers")
    for written in saves.folder.iterdir():
        written.unlink()                                            # or it asks about replacing them
    named.save_midi()
    assert status(named).endswith(".mid")
