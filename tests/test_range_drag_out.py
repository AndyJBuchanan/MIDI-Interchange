"""Per-range drag-out (docs/plans/0.6.0/per-range-drag-out.md): the arrow in each range header drags that
range alone out as one MIDI file from bar 1. The native drag is stubbed; the files are read back.

The shared window holds Bass (pitches 40-43) and Keys (70-73): one note on each of beats 0-3, half a beat
long.
"""
from __future__ import annotations

import os
from fractions import Fraction as F

import mido
import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import QEvent, QPoint, QPointF, Qt  # noqa: E402
from PySide6.QtGui import QColor, QDrag, QMouseEvent  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from helpers import cc, conductor, note, notes_of, smf, track  # noqa: E402
from test_mirror_mode import mid, mirrored, song  # noqa: E402,F401
from test_ui_assembly import app, win  # noqa: E402,F401

from midi_interchange.core.export_smf import ExportMode  # noqa: E402
from midi_interchange.interchange import drag_export  # noqa: E402
from midi_interchange.interchange.payload import Payload  # noqa: E402
from midi_interchange.ui import theme  # noqa: E402
from midi_interchange.ui.timeline import EDGE_PX  # noqa: E402

TIP = "Drag this range out as MIDI"
NOTHING = "Nothing to export"


class Drags:
    """Stands in for the native drag: records each one's files and what the app looked like during it."""

    def __init__(self, w):
        self.w = w
        self.files: list[str] = []
        self.during: list[tuple] = []
        self.on_exec = None

    def exec(self, drag):
        tl = self.w.timeline
        self.files.extend(os.path.normpath(u.toLocalFile()) for u in drag.mimeData().urls())
        self.during.append((self.w.ctl.file_drag_active, tl._arrow_press, tl._press_pos, tl.gesture_active))
        assert drag.source() is not None, "the app must recognise its own drag when it passes over it"
        assert not drag.pixmap().isNull()
        if self.on_exec:
            self.on_exec()
        return Qt.CopyAction

    @property
    def names(self):
        return [os.path.basename(p) for p in self.files]


@pytest.fixture
def drags(win, monkeypatch, tmp_path):
    d = Drags(win)
    monkeypatch.setattr(drag_export, "_DIR", str(tmp_path / "drag"))      # not the user's drag folder
    monkeypatch.setattr(QDrag, "exec", lambda self, *a, **k: d.exec(self))
    return d


def prepare(w, ppb=60.0):
    tl = w.timeline
    tl.set_zoom(ppb, 0)
    tl.horizontalScrollBar().setValue(0)
    tl.verticalScrollBar().setValue(0)
    QApplication.processEvents()
    return tl


def add(w, start, end, name=""):
    r = w.ctl.add_range(F(start), F(end))
    if name:
        w.ctl.update_range(r.id, name=name)
    return r


def drag_arrow(w, r):
    """Press the range's arrow and drag it down into the lanes, with real mouse events."""
    tl = w.timeline
    vp = tl.viewport()
    p0 = tl.drag_rect(r).center().toPoint()
    p1 = p0 + QPoint(-30, 60)
    QTest.mousePress(vp, Qt.LeftButton, Qt.NoModifier, p0)
    for i in range(1, 7):
        QTest.mouseMove(vp, p0 + (p1 - p0) * i / 6)
    QTest.mouseRelease(vp, Qt.LeftButton, Qt.NoModifier, p1)
    QApplication.processEvents()


def hover(w, pos: QPointF):
    w.timeline._update_cursor(pos, Qt.NoModifier)
    return w.timeline.viewport().cursor().shape(), w.timeline.viewport().toolTip()


def notes(path) -> dict[str, list]:
    mf = mido.MidiFile(path)
    out = {}
    for t in mf.tracks[1:]:
        name = next(m.name for m in t if m.type == "track_name")
        out[name] = [(F(n[0]), n[3]) for n in notes_of(t, mf.ticks_per_beat)]
    return out


def length(path) -> F:
    mf = mido.MidiFile(path)
    return max(F(sum(m.time for m in t), mf.ticks_per_beat) for t in mf.tracks)


def snapshot(ctl):
    return [(r.id, r.start, r.end, r.name) for r in ctl.ws.ranges], len(ctl._undo)


# -- what is exported -------------------------------------------------------------------------------
@pytest.mark.parametrize("mode", list(ExportMode))
def test_only_the_chosen_range_from_bar_one_in_every_export_mode(win, drags, mode):
    prepare(win)
    add(win, 0, 1, "Intro")
    verse = add(win, 2, 4, "Verse")
    win.ctl.set_export_mode(mode)
    drag_arrow(win, verse)
    assert drags.names == ["Verse.mid"]
    assert notes(drags.files[0]) == {"Bass": [(0, 42), (1, 43)], "Keys": [(0, 72), (1, 73)]}
    assert length(drags.files[0]) == 2
    assert win.ctl.export_mode is mode
    assert win.statusBar().currentMessage() == "Dragged Verse.mid"


def test_file_names_follow_the_labels_among_all_ranges(win, drags):
    prepare(win)
    first, second, third = add(win, 0, 1), add(win, 1, 2, "Chorus"), add(win, 2, 3)
    for r in (third, first, second):
        drag_arrow(win, r)
    assert drags.names == ["Range 3.mid", "Range 1.mid", "Chorus.mid"]


def test_locked_range_uses_its_own_tracks_and_unlocked_follows_mute_and_solo(win, drags):
    prepare(win)
    ctl = win.ctl
    bass, keys = ctl.ws.tracks
    locked, loose = add(win, 0, 1, "Locked"), add(win, 2, 3, "Loose")
    ctl.set_range_locked(locked.id, True)
    ctl.set_range_track_included(locked.id, bass.id, False)
    ctl.set_mute(keys.id, True)
    drag_arrow(win, locked)
    drag_arrow(win, loose)
    assert [list(notes(p)) for p in drags.files] == [["Keys"], ["Bass"]]
    ctl.set_mute(keys.id, False)
    ctl.toggle_solo(keys.id)
    drag_arrow(win, loose)
    assert list(notes(drags.files[-1])) == ["Keys"]


def test_a_range_with_no_tracks_has_a_greyed_arrow_that_drags_nothing(win, drags):
    tl = prepare(win)
    r = add(win, 0, 4)
    arrow = tl.drag_rect(r)
    corner = lambda: tl.viewport().grab().toImage()  # noqa: E731

    def brightest():
        img = corner()
        dpr = img.devicePixelRatio()
        return max(QColor(img.pixelColor(int(x * dpr), int(y * dpr))).lightness()
                   for x in range(int(arrow.left()), int(arrow.right()))
                   for y in range(int(arrow.top()), int(arrow.bottom())))

    lit = brightest()
    assert hover(win, arrow.center()) == (Qt.OpenHandCursor, TIP)
    win.ctl.set_range_tracks(r.id, False)
    QApplication.processEvents()
    assert brightest() < lit and lit >= theme.TEXT.lightness() - 20
    shape, tip = hover(win, arrow.center())
    assert shape == Qt.OpenHandCursor and "no tracks" in tip
    drag_arrow(win, r)
    assert drags.files == [] and win.statusBar().currentMessage().startswith(NOTHING)
    assert not win.ctl.file_drag_active


def arrow_lightness(w, r):
    """The brightest pixel of a range's drag-out arrow, as painted."""
    tl = w.timeline
    QApplication.processEvents()
    arrow = tl.drag_rect(r)
    img = tl.viewport().grab().toImage()
    dpr = img.devicePixelRatio()
    return max(QColor(img.pixelColor(int(x * dpr), int(y * dpr))).lightness()
               for x in range(int(arrow.left()), int(arrow.right()))
               for y in range(int(arrow.top()), int(arrow.bottom())))


# Range exports leave out tracks with nothing in the range (docs/plans/0.6.0/range-export-empty-tracks.md).
def test_a_range_with_nothing_in_it_has_a_greyed_arrow_that_drags_nothing(win, drags):
    tl = prepare(win)
    r = add(win, 8, 12)                                     # Bass and Keys play only beats 0-3
    assert len(win.ctl.range_included_tracks(r.id)) == 2 and not win.ctl.range_has_export(r.id)
    grey = arrow_lightness(win, r)
    shape, tip = hover(win, tl.drag_rect(r).center())
    assert shape == Qt.OpenHandCursor and tip == "Nothing to drag out: no included track has anything in this range"
    drag_arrow(win, r)
    assert drags.files == [] and win.statusBar().currentMessage().startswith(NOTHING)
    assert not win.ctl.file_drag_active
    win.ctl.update_range(r.id, start=F(0), end=F(4))       # now it has notes: lit, and it drags
    assert win.ctl.range_has_export(r.id)
    assert grey < arrow_lightness(win, r)
    assert hover(win, tl.drag_rect(r).center()) == (Qt.OpenHandCursor, TIP)
    drag_arrow(win, r)
    assert drags.names == ["Range 1.mid"]


def test_the_arrow_follows_clip_changes_and_undo(win):
    prepare(win)
    ctl = win.ctl
    bass, keys = ctl.ws.tracks
    r = add(win, 0, 4)
    assert [t.name for t in ctl.range_export_tracks(r.id)] == ["Bass", "Keys"]
    ctl.toggle_clip_mute(bass.clips[0].id)
    assert [t.name for t in ctl.range_export_tracks(r.id)] == ["Keys"]
    ctl.checkpoint()
    ctl.move_clip(keys.id, keys.clips[0].id, F(8))
    assert not ctl.range_has_export(r.id)
    ctl.undo()
    assert [t.name for t in ctl.range_export_tracks(r.id)] == ["Keys"]
    assert ctl.range_export_tracks(r.id)[0] is ctl.ws.tracks[1]      # the current track, not a stale copy
    ctl.set_trim(True)
    assert ctl.range_has_export(r.id)


def test_a_range_drag_out_leaves_out_a_track_with_nothing_in_the_range(win, drags):
    prepare(win)
    win.ctl.import_payloads([Payload("late.mid", smf([conductor(480), track(note(2, 90, 8 * 480, 480), name="Late")]))])
    early, late = add(win, 0, 4, "Early"), add(win, 8, 12, "Late")
    drag_arrow(win, early)
    drag_arrow(win, late)
    assert [list(notes(p)) for p in drags.files] == [["Bass", "Keys"], ["Late"]]
    assert [t.name for t in win.ctl.range_export_tracks(late.id)] == ["Late"]


def test_the_saved_new_bug_case_has_no_empty_melody_track(win, drags):
    """samples/chord-track/new-bug: a second Melody that ends before the range was written as an empty track
    holding only its program change. Range 3.3.000 to 5.3.000 is beats 10 to 18."""
    from pathlib import Path
    sample = Path(__file__).parents[1] / "samples/chord-track/new-bug/before.mid"
    win.ctl.new_document()
    win.ctl.import_payloads([Payload("before.mid", sample.read_bytes())])
    ctl = win.ctl
    chords_t = next(t for t in ctl.ws.tracks if t.name == "Chords")
    assert ctl.set_chord_track(chords_t.id, True)
    assert [t.name for t in ctl.ws.tracks] == ["Chords", "Chords (notes)", "Melody", "Melody"]
    prepare(win)
    r = add(win, 10, 18)
    drag_arrow(win, r)
    [path] = drags.files
    mf = mido.MidiFile(path)
    names = [next(m.name for m in t if m.type == "track_name") for t in mf.tracks[1:]]
    assert names == ["Chords", "Chords (notes)", "Melody"]
    got = notes(path)
    assert got["Melody"] and got["Chords (notes)"]
    assert [m.text for m in mf.tracks[1] if m.type == "marker"] == ["F", "G7/B", "Cmaj7"]


@pytest.mark.parametrize("mode", [ExportMode.REBASE, ExportMode.PRESERVE, ExportMode.SEPARATE])
def test_save_and_the_drag_tile_say_nothing_to_export_for_ranges_with_nothing(win, drags, monkeypatch, mode):
    from PySide6.QtWidgets import QFileDialog
    prepare(win)
    add(win, 8, 12)
    win.ctl.set_export_mode(mode)
    asked = []
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: asked.append(a) or ("", ""))
    win.save_midi()
    assert asked == [] and win.statusBar().currentMessage().startswith(NOTHING)
    win.statusBar().clearMessage()
    from midi_interchange.ui.export_panel import start_file_drag
    start_file_drag(win.export_panel.drag_tile, win.ctl, None, win.export_panel.message.emit, lambda _p: None)
    assert drags.files == [] and win.statusBar().currentMessage().startswith(NOTHING)


def test_the_export_panel_counts_the_tracks_a_range_export_writes(win):
    prepare(win)
    win.ctl.import_payloads([Payload("late.mid", smf([conductor(480), track(note(2, 90, 8 * 480, 480), name="Late")]))])
    panel = win.export_panel
    assert panel.summary.text().startswith("3 of 3 tracks")          # no ranges: a whole export
    r = add(win, 8, 12)
    win.ctl.set_export_mode(ExportMode.REBASE)
    assert panel.summary.text().startswith("1 of 3 tracks")
    assert panel.drag_tile.subtitle.startswith("1 track ·")
    win.ctl.update_range(r.id, start=F(0), end=F(12))
    assert panel.summary.text().startswith("3 of 3 tracks")
    win.ctl.update_range(r.id, start=F(16), end=F(20))
    assert panel.summary.text().startswith("0 of 3 tracks")
    win.ctl.set_export_mode(ExportMode.WHOLE)
    assert panel.summary.text().startswith("3 of 3 tracks")


def test_trim_applies(win, drags):
    prepare(win)
    r = add(win, F(3, 2), 4, "Late")             # the first note inside starts half a beat in
    drag_arrow(win, r)
    win.ctl.set_trim(True)
    drag_arrow(win, r)
    plain, trimmed = drags.files
    assert notes(plain)["Bass"] == [(F(1, 2), 42), (F(3, 2), 43)] and length(plain) == F(5, 2)
    assert notes(trimmed)["Bass"] == [(0, 42), (1, 43)] and length(trimmed) == F(3, 2)


def test_simplify_applies(win, drags):
    ev = note(0, 60, 0, 1920) + [(t, cc(0, 1, 64)) for t in range(0, 1920, 120)]
    win.ctl.new_document()
    win.ctl.import_payloads([Payload("m.mid", smf([conductor(480), track(ev, name="Mod")]))])
    prepare(win)
    r = add(win, 0, 4)
    drag_arrow(win, r)
    win.ctl.set_simplify_controllers(True)
    drag_arrow(win, r)
    count = [sum(1 for t in mido.MidiFile(p).tracks for m in t if m.type == "control_change") for p in drags.files]
    assert count == [16, 1]


# -- where the arrow is -----------------------------------------------------------------------------
def test_arrow_sits_inside_the_right_edge_clear_of_the_padlock_and_edge(win):
    tl = prepare(win)
    r = add(win, 2, 8)
    arrow, lock = tl.drag_rect(r), tl.lock_rect(r)
    assert tl.range_top() < arrow.top() and arrow.bottom() < tl.header_h()
    assert arrow.left() > lock.right()
    assert 0 < tl.x_of(8.0) - arrow.right() <= 8
    y = arrow.center().y()
    assert tl._hit(arrow.center()) == ("dragout", r.id)
    assert tl._hit(lock.center()) == ("lock", r.id)
    for dx in (-EDGE_PX, 0, EDGE_PX):                       # the whole edge grab zone still resizes
        assert tl._hit(QPointF(tl.x_of(8.0) + dx, y)) == ("edge", r.id, "end")


def test_arrow_stays_in_view_when_the_range_runs_off_screen(win):
    tl = prepare(win)
    r = add(win, 2, 200)
    w = tl.viewport().width()
    assert tl.x_of(200.0) > w
    arrow = tl.drag_rect(r)
    assert w - 8 <= arrow.right() <= w and arrow.left() > tl.lock_rect(r).right()
    tl.horizontalScrollBar().setValue(600)                  # both ends off screen
    assert tl.x_of(2.0) < 0
    arrow = tl.drag_rect(r)
    assert w - 8 <= arrow.right() <= w and tl._hit(arrow.center()) == ("dragout", r.id)
    tl.horizontalScrollBar().setValue(int(200 * tl.ppb) - 100)     # only the tail is visible
    assert abs(tl.x_of(200.0) - tl.drag_rect(r).right() - 6) <= 1
    tl.horizontalScrollBar().setValue(int(200 * tl.ppb) - 25)      # too little of it for an arrow
    assert tl.drag_rect(r) is None


def test_a_narrow_range_keeps_the_padlock_and_hides_the_arrow(win):
    tl = prepare(win, 20.0)
    r = add(win, 4, 6)                                      # 40 px
    assert tl.lock_rect(r) is not None and tl.drag_rect(r) is None
    tl.set_zoom(22.0, 0)                                    # 44 px: room for both
    lock, arrow = tl.lock_rect(r), tl.drag_rect(r)
    assert arrow is not None and arrow.left() >= lock.right() + 3
    win.timeline.viewport().grab()                          # paints with and without an arrow
    tl.set_zoom(20.0, 0)
    tl.viewport().grab()


# -- the mouse --------------------------------------------------------------------------------------
def test_a_click_selects_the_range_and_says_to_drag(win, drags):
    tl = prepare(win)
    first, second = add(win, 0, 1), add(win, 2, 4)
    win.ctl.select_range(first.id)
    before = snapshot(win.ctl)
    QTest.mouseClick(tl.viewport(), Qt.LeftButton, Qt.NoModifier, tl.drag_rect(second).center().toPoint())
    assert win.ctl.selected_range_id == second.id
    assert snapshot(win.ctl) == before and drags.files == []
    assert win.statusBar().currentMessage() == "Drag the arrow to drag Range 2 out as MIDI"
    assert tl._arrow_press is None and not tl.gesture_active


def test_a_drag_exports_once_without_moving_the_range_or_making_an_undo_step(win, drags):
    tl = prepare(win)
    r = add(win, 2, 4)
    before = snapshot(win.ctl)
    drag_arrow(win, r)
    assert drags.names == ["Range 1.mid"] and snapshot(win.ctl) == before
    # during the native drag the app knows about it, and the timeline holds no press or gesture
    assert drags.during == [(True, None, None, False)]
    assert not win.ctl.file_drag_active and tl._arrow_press is None and not tl.gesture_active
    assert win.statusBar().currentMessage() == "Dragged Range 1.mid", "the release must not read as a click"


def test_a_small_wobble_is_not_a_drag(win, drags):
    tl = prepare(win)
    r = add(win, 2, 4)
    p = tl.drag_rect(r).center().toPoint()
    step = QPoint(QApplication.startDragDistance() - 2, 0)
    QTest.mousePress(tl.viewport(), Qt.LeftButton, Qt.NoModifier, p)
    QTest.mouseMove(tl.viewport(), p - step)
    QTest.mouseRelease(tl.viewport(), Qt.LeftButton, Qt.NoModifier, p - step)
    assert drags.files == []


def test_a_double_click_does_not_edit_the_range_and_the_second_press_can_drag(win, drags):
    tl = prepare(win)
    r = add(win, 2, 4)
    edits = []
    tl.rangeEditRequested.connect(edits.append)
    pt = tl.drag_rect(r).center()
    QTest.mouseClick(tl.viewport(), Qt.LeftButton, Qt.NoModifier, pt.toPoint())

    def send(kind, pos, buttons):
        e = QMouseEvent(kind, pos, tl.viewport().mapToGlobal(pos), Qt.LeftButton, buttons, Qt.NoModifier)
        QApplication.sendEvent(tl.viewport(), e)

    send(QEvent.MouseButtonDblClick, pt, Qt.LeftButton)
    send(QEvent.MouseMove, pt + QPointF(-40, 40), Qt.LeftButton)
    send(QEvent.MouseButtonRelease, pt + QPointF(-40, 40), Qt.NoButton)
    assert edits == [] and drags.names == ["Range 1.mid"] and len(win.ctl.ws.ranges) == 1


def test_right_click_on_the_arrow_gives_the_range_menu(win, monkeypatch):
    tl = prepare(win)
    first, second = add(win, 0, 1), add(win, 2, 4)
    win.ctl.select_range(first.id)
    shown = []

    class Menu:
        def exec(self, _pos):
            shown.append("exec")

    monkeypatch.setattr(tl, "range_menu", lambda rid: shown.append(rid) or Menu())
    QTest.mouseClick(tl.viewport(), Qt.RightButton, Qt.NoModifier, tl.drag_rect(second).center().toPoint())
    assert shown == [second.id, "exec"] and win.ctl.selected_range_id == second.id


def test_overlapping_ranges_the_selected_ones_arrow_wins(win, drags):
    tl = prepare(win)
    a, b = add(win, 0, 4, "A"), add(win, 1, 4, "B")          # the same right end: the arrows coincide
    for r in (a, b):
        win.ctl.select_range(r.id)
        drag_arrow(win, r)
    assert drags.names == ["A.mid", "B.mid"]


# -- mirroring --------------------------------------------------------------------------------------
def test_the_arrow_works_while_mirroring_and_a_save_mid_drag_waits(mirrored, drags):
    w, ctl = mirrored.win, mirrored.ctl
    prepare(w)
    r = add(w, 0, 2, "Verse")
    undo = len(ctl._undo)
    seen = []

    def save_mid_drag():
        mirrored.saved(song(Bass=40, Keys=60, Lead=70))
        seen.append([t.name for t in ctl.ws.tracks])

    drags.on_exec = save_mid_drag
    drag_arrow(w, r)
    assert drags.names == ["Verse.mid"] and list(notes(drags.files[0])) == ["Bass", "Keys"]
    assert seen == [["Bass", "Keys"]], "the save must not be applied during the drag"
    w._apply_mirror_pending()
    assert [t.name for t in ctl.ws.tracks] == ["Bass", "Keys", "Lead"] and len(ctl._undo) == undo
