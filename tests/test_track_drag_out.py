"""One track out: the drag handle on its header, Save This Track… and Save Track Ranges….

The native drag and the save dialog are stubbed; the files are read back. The shared window holds Bass
(pitches 40-43) and Keys (70-73): one note on each of beats 0-3, half a beat long.
"""
from __future__ import annotations

import os
from fractions import Fraction as F

import mido
import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import QEvent, QPoint, QPointF, Qt  # noqa: E402
from PySide6.QtGui import QMouseEvent  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox  # noqa: E402

from helpers import cc, conductor, note, smf, to_bytes, track  # noqa: E402
from test_mirror_mode import by_name, mid, mirrored, song  # noqa: E402,F401
from test_range_drag_out import Drags, drags, length, notes  # noqa: E402,F401
from test_track_menu import MIRROR_ITEMS, action, activate, click, deliver_deletes, header, open_menu, texts  # noqa: E402
from test_ui_assembly import app, win  # noqa: E402,F401

from midi_interchange.core.export_smf import ExportMode  # noqa: E402
from midi_interchange.core.names import safe_filename, saveable_filename  # noqa: E402
from midi_interchange.interchange.payload import Payload  # noqa: E402
from midi_interchange.ui import theme  # noqa: E402
from midi_interchange.ui.main_window import SAVE_TRACK_RANGES  # noqa: E402
from midi_interchange.ui.track_panel import BOX_MIN_LANE  # noqa: E402

TIP = "Drag this track out as MIDI"
EMPTY = "Nothing to export: the clips on this track are muted or empty"
NOT_IN_RANGES = "Nothing to export: this track has nothing in the ranges"
GONE = "Nothing to export: the track has gone"
SAVE = "Save This Track…"
BASS = [(0, 40), (1, 41), (2, 42), (3, 43)]
JOINED = [ExportMode.REBASE, ExportMode.PRESERVE]


def handle(w, name):
    h = header(w, name)
    shown = [x for x in (h.drag_low, h.drag_top) if x.isVisibleTo(h)]
    assert len(shown) == 1, "exactly one handle"
    return shown[0]


def send(widget, kind, pos, buttons=Qt.LeftButton):
    pos = QPointF(pos)
    e = QMouseEvent(kind, pos, widget.mapToGlobal(pos), Qt.NoButton if kind == QEvent.MouseMove else Qt.LeftButton,
                    buttons, Qt.NoModifier)
    QApplication.sendEvent(widget, e)


def drag(w, name):
    h = handle(w, name)
    p = h.rect().center()
    send(h, QEvent.MouseButtonPress, p)
    for i in range(1, 7):
        send(h, QEvent.MouseMove, p + QPoint(10, 10) * i)
    send(h, QEvent.MouseButtonRelease, p + QPoint(60, 60), Qt.NoButton)
    QApplication.processEvents()


def status(w):
    return w.statusBar().currentMessage()


def add(w, start, end, name="", locked=None):
    """A range; ``locked``: the names of the tracks ticked in it, or None for an unlocked one."""
    r = w.ctl.add_range(F(start), F(end))
    if name:
        w.ctl.update_range(r.id, name=name)
    if locked is not None:
        w.ctl.set_range_locked(r.id, True)
        for t in w.ctl.ws.tracks:
            w.ctl.set_range_track_included(r.id, t.id, t.name in locked)
    return r


def load_track(w, events, name="Pad"):
    w.ctl.new_document()
    w.ctl.import_payloads([Payload("m.mid", smf([conductor(480), track(events, name=name)]))])
    QApplication.processEvents()
    return w.ctl.ws.tracks[0]


def program(number):
    return mido.Message("program_change", channel=0, program=number)


def ranges_state(ctl):
    return [(r.id, r.start, r.end, r.name, set(r.excluded), r.track_locked) for r in ctl.ws.ranges]


class Saves:
    """Stands in for the save dialog: saves under the suggested name, in ``folder``."""

    def __init__(self, folder):
        self.folder = folder
        self.suggested: list[str] = []
        self.quiet: list[bool] = []          # the dialog was told not to ask before replacing
        self.on_open = None

    def ask(self, _parent, _title, default, _filter="", options=None):
        self.suggested.append(os.path.basename(default))
        self.quiet.append(options == QFileDialog.Option.DontConfirmOverwrite)
        if self.on_open:
            self.on_open()
        return str(self.folder / os.path.basename(default)), ""

    @property
    def files(self):
        return sorted(p.name for p in self.folder.iterdir())

    def read(self, name):
        return (self.folder / name).read_bytes()


@pytest.fixture
def saves(monkeypatch, tmp_path):
    folder = tmp_path / "saved"
    folder.mkdir()
    s = Saves(folder)
    monkeypatch.setattr(QFileDialog, "getSaveFileName", s.ask)
    return s


def ranges_item(w, name):
    """The Save Track Ranges item, by its wording for the mode now, from a freshly opened menu."""
    menu = open_menu(w, name)
    menu.close()
    activate(w)
    return action(menu, SAVE_TRACK_RANGES[w.ctl.export_mode])


# -- the handle: what it gives ----------------------------------------------------------------------
@pytest.mark.parametrize("mode", list(ExportMode))
@pytest.mark.parametrize("with_ranges", [False, True])
def test_the_whole_track_from_bar_one_in_every_mode_and_save_this_track_is_the_same(win, drags, saves, mode, with_ranges):
    ctl = win.ctl
    bass = ctl.ws.tracks[0]
    ctl.duplicate_clip(bass.clips[0].id, F(32))             # a part at bar 9
    if with_ranges:
        add(win, 1, 2, "Verse")
        add(win, 2, 3, "Other", locked=["Keys"])
    ctl.set_export_mode(mode)
    before = len(ctl._undo), ranges_state(ctl)
    drag(win, "Bass")
    assert drags.names == ["Bass.mid"] and status(win) == "Dragged Bass.mid"
    assert notes(drags.files[0]) == {"Bass": BASS + [(b + 32, p) for b, p in BASS]}
    assert drags.during == [(True, None, None, False)] and not ctl.file_drag_active
    menu = open_menu(win, "Bass")
    menu.close()
    action(menu, SAVE).trigger()
    assert saves.suggested == ["Bass.mid"] and saves.files == ["Bass.mid"]
    with open(drags.files[0], "rb") as f:
        assert saves.read("Bass.mid") == f.read()
    assert (len(ctl._undo), ranges_state(ctl)) == before and ctl.export_mode is mode


@pytest.mark.parametrize("how", ["muted", "other soloed"])
def test_mute_and_solo_do_not_matter(win, drags, how):
    ctl = win.ctl
    bass, keys = ctl.ws.tracks
    ctl.set_mute(bass.id, True) if how == "muted" else ctl.toggle_solo(keys.id)
    assert bass not in ctl.ws.global_tracks()
    assert handle(win, "Bass").color is theme.TEXT, "it still works, so it isn't dimmed with the name"
    drag(win, "Bass")
    assert notes(drags.files[0]) == {"Bass": BASS}


def test_one_muted_clip_among_several_is_left_out(win, drags):
    ctl = win.ctl
    bass = ctl.ws.tracks[0]
    ctl.duplicate_clip(bass.clips[0].id, F(8))
    ctl.toggle_clip_mute(bass.clips[0].id)
    drag(win, "Bass")
    assert notes(drags.files[0]) == {"Bass": [(b + 8, p) for b, p in BASS]}


def greyed(w, name):
    h = handle(w, name)
    assert h.isEnabled(), "a disabled widget couldn't say why"
    assert (h.color is theme.DISABLED) == (h.toolTip() != TIP)
    assert h.color in (theme.DISABLED, theme.TEXT)
    return h.color is theme.DISABLED


@pytest.mark.parametrize("how", ["every clip muted", "empty half of a split"])
def test_nothing_to_drag_greys_the_handle_and_it_says_why(win, drags, how):
    ctl = win.ctl
    if how == "every clip muted":
        ctl.toggle_clip_mute(ctl.ws.tracks[0].clips[0].id)
        name = "Bass"
    else:
        t = load_track(win, [(0, cc(0, 7, 90)), *note(0, 60, 0, 480), (12 * 480, mido.MetaMessage("text", text="end"))])
        ctl.trim_clip_live(t.clips[0].id, "end", F(8), True)         # the text goes
        ctl.split_clip(t.clips[0].id, F(4))
        assert not greyed(win, "Pad")
        ctl.delete_clip(ctl.ws.tracks[0].clips[0].id)                # only the empty half is left
        name = "Pad"
    QApplication.processEvents()
    h = handle(win, name)
    assert greyed(win, name) and h.toolTip() == EMPTY
    undo = len(ctl._undo)
    drag(win, name)
    assert drags.files == [] and status(win) == EMPTY and not ctl.file_drag_active
    win.statusBar().clearMessage()
    QTest.mouseClick(h, Qt.LeftButton)
    assert status(win) == EMPTY and len(ctl._undo) == undo
    menu = open_menu(win, name)
    assert not action(menu, SAVE).isEnabled()
    menu.close()
    ctl.undo()
    QApplication.processEvents()
    assert not greyed(win, name)


def test_trim_starts_at_the_first_note_and_leaves_a_track_without_notes_alone(win, drags):
    load_track(win, note(0, 60, 4 * 480, 480) + [(8 * 480, cc(0, 7, 1))])
    win.ctl.set_trim(True)
    drag(win, "Pad")
    assert notes(drags.files[0]) == {"Pad": [(0, 60)]} and length(drags.files[0]) == 1
    load_track(win, [(4 * 480, cc(0, 7, 1)), (8 * 480, cc(0, 7, 2))])
    drag(win, "Pad")
    assert length(drags.files[1]) == 8


def test_trim_keeps_the_last_lyric(win, drags):
    load_track(win, [(i * 480, mido.MetaMessage("lyrics", text=x)) for i, x in ((4, "one"), (6, "two"))])
    win.ctl.set_trim(True)
    drag(win, "Pad")
    assert [m.text for t in mido.MidiFile(drags.files[0]).tracks for m in t if m.type == "lyrics"] == ["one", "two"]


def test_simplify_and_the_export_channel_apply(win, drags):
    t = load_track(win, note(0, 60, 0, 1920) + [(x, cc(0, 1, 64)) for x in range(0, 1920, 120)])
    drag(win, "Pad")
    win.ctl.set_simplify_controllers(True)
    win.ctl.set_export_channel(t.id, 5)
    drag(win, "Pad")
    found = [[m for tr in mido.MidiFile(p).tracks for m in tr if not m.is_meta] for p in drags.files]
    assert [sum(m.type == "control_change" for m in x) for x in found] == [16, 1]
    assert [{m.channel for m in x} for x in found] == [{0}, {4}]


# -- file names -------------------------------------------------------------------------------------
def test_file_names_dragged_and_saved(win, drags, saves):
    ctl = win.ctl
    bass = ctl.ws.tracks[0].id
    add(win, 0, 4, "A/B: 1.5")
    for name in ("Bass/Low", "Synth 1.5"):
        ctl.rename_track(bass, name)
        drag(win, name)
        win.save_track(bass)
        win.save_track_ranges(bass)
    assert drags.names == ["Bass_Low.mid", "Synth 1_5.mid"]
    assert saves.suggested == ["Bass_Low.mid", "Bass_Low - A_B_ 1.5.mid", "Synth 1.5.mid", "Synth 1.5 - A_B_ 1.5.mid"]
    assert saves.files == sorted(saves.suggested)


def test_saveable_filename():
    assert saveable_filename('a/b\\c:d*e?f"g<h>i|j\tk') == "a_b_c_d_e_f_g_h_i_j_k"
    assert saveable_filename(" Synth 1.5, (é) & 100% ") == "Synth 1.5, (é) & 100%"
    assert saveable_filename("  ") == "MIDI" and saveable_filename("", "range") == "range"
    assert safe_filename("Synth 1.5") == "Synth 1_5"          # drags keep the stricter rule


@pytest.mark.parametrize("typed_on", ["Bass", "Keys"])
def test_a_name_still_being_typed_is_saved_first(win, drags, typed_on):
    ctl = win.ctl
    activate(win)
    field = header(win, typed_on).name_edit
    click(win, field)
    field.selectAll()
    QTest.keyClicks(field, "Low")
    undo = len(ctl._undo)
    drag(win, "Bass")
    assert drags.names == ["Low.mid" if typed_on == "Bass" else "Bass.mid"]
    assert "Low" in [t.name for t in ctl.ws.tracks] and len(ctl._undo) == undo + 1
    ctl.undo()
    assert [t.name for t in ctl.ws.tracks] == ["Bass", "Keys"]


@pytest.mark.parametrize("what", ["track", "range", "tile"])
def test_a_file_that_cannot_be_written_gives_a_message(win, drags, what):
    ctl = win.ctl
    r = add(win, 0, 4, "r" * 300)
    ctl.rename_track(ctl.ws.tracks[0].id, "b" * 300)
    if what == "track":
        drag(win, "b" * 300)
    elif what == "range":
        win.export_panel.drag_range(win.timeline.viewport(), r.id)
    else:
        from midi_interchange.ui.export_panel import start_file_drag
        tile = win.export_panel.drag_tile
        start_file_drag(tile, ctl, None, tile.dragFailed.emit, tile.dragDone.emit)
    assert drags.files == [] and status(win).startswith("Couldn't write the file to drag: ")
    assert "/" not in status(win) and not ctl.file_drag_active


# -- where it is ------------------------------------------------------------------------------------
def fits(h):
    """The file name line, the handle and the controller box don't overlap, and the line's text fits."""
    return (h.info.fontMetrics().horizontalAdvance(h.info.text()) <= h.info.width()
            and h.info.geometry().right() < h.drag_low.geometry().left()
            and h.drag_low.geometry().right() < h.ctl_box.geometry().left())


@pytest.mark.parametrize("width", ["normal", "narrowest"])
def test_one_handle_shows_in_the_right_row(win, width):
    ctl, tl = win.ctl, win.timeline
    ctl.new_document()
    events = [(0, cc(0, 7, 90)), *note(0, 60, 0, 480)]
    ctl.import_payloads([Payload("a very long file name indeed, too long for a track header.mid",
                                 smf([conductor(480), track(events, name="Pad")]))])
    if width == "narrowest":
        win.track_panel.parentWidget().setSizes([1, 1000])
        assert win.track_panel.width() == win.track_panel.minimumWidth()
    h = header(win, "Pad")
    for lane, low in ((28, False), (BOX_MIN_LANE - 1, False), (BOX_MIN_LANE, True), (68, True), (30, False), (68, True)):
        tl.set_lane_height(lane)
        QApplication.processEvents()
        assert handle(win, "Pad") is (h.drag_low if low else h.drag_top), lane
        if low:
            assert fits(h) and "…" in h.info.text(), lane
            assert h.drag_low.geometry().bottom() < h.height()
        else:
            top = h.drag_top.geometry()
            assert h.name_edit.geometry().right() < top.left() and top.right() < h.remove_btn.geometry().left()
            assert h.name_edit.width() >= 40
    ctl.set_track_controller(h.track_id, "cc7")             # a strip makes a short lane tall enough
    tl.set_lane_height(40)
    QApplication.processEvents()
    assert tl.row_h(0) >= BOX_MIN_LANE and handle(win, "Pad") is h.drag_low and fits(h)


def test_a_new_tracks_header_has_one_handle(win):
    bass = win.ctl.ws.tracks[0]
    win.ctl.duplicate_clip(bass.clips[0].id)
    win.ctl.move_clip_to_track(bass.clips[-1].id, None)
    QApplication.processEvents()
    assert len(win.ctl.ws.tracks) == 3
    for t in win.ctl.ws.tracks:
        h = win.track_panel.header(t.id)
        assert [x.isVisibleTo(h) for x in (h.drag_low, h.drag_top)] == [True, False]


# -- the mouse --------------------------------------------------------------------------------------
def test_a_click_says_to_drag_and_changes_nothing(win, drags):
    undo = len(win.ctl._undo)
    h = handle(win, "Bass")
    assert h.toolTip() == TIP and h.cursor().shape() == Qt.OpenHandCursor
    QTest.mouseClick(h, Qt.LeftButton)
    assert status(win) == "Drag the arrow to drag Bass out as MIDI"
    assert drags.files == [] and len(win.ctl._undo) == undo


def test_a_small_wobble_is_not_a_drag(win, drags):
    h = handle(win, "Bass")
    p = h.rect().center()
    send(h, QEvent.MouseButtonPress, p)
    send(h, QEvent.MouseMove, p + QPoint(QApplication.startDragDistance() - 1, 0))
    send(h, QEvent.MouseButtonRelease, p, Qt.NoButton)
    assert drags.files == []


def test_the_second_press_of_a_double_click_can_drag(win, drags):
    h = handle(win, "Bass")
    p = h.rect().center()
    QTest.mouseClick(h, Qt.LeftButton)
    send(h, QEvent.MouseButtonDblClick, p)
    send(h, QEvent.MouseMove, p + QPoint(40, 40))
    send(h, QEvent.MouseButtonRelease, p + QPoint(40, 40), Qt.NoButton)
    assert drags.names == ["Bass.mid"] and status(win) == "Dragged Bass.mid", "the release must not read as a click"


def test_right_click_opens_the_track_menu(win, drags):
    from test_track_menu import ITEMS, right_click
    activate(win)
    _menu, found = right_click(win, handle(win, "Bass"))
    assert found == ITEMS and drags.files == []


def test_dropping_it_back_on_the_app_does_nothing(win, drags):
    from PySide6.QtCore import QMimeData, QUrl
    ctl = win.ctl
    seen = []

    class Drop:                      # what the window sees of its own drag
        def source(self): return win.track_panel
        def mimeData(self):
            m = QMimeData()
            m.setUrls([QUrl.fromLocalFile(drags.files[0])])
            return m
        def position(self): return QPointF(600, 300)
        def modifiers(self): return Qt.NoModifier
        def acceptProposedAction(self): pass
        def ignore(self): pass

    drags.on_exec = lambda: (win.dragEnterEvent(Drop()), win.dropEvent(Drop()), seen.append(True))
    before = [(t.id, [c.id for c in t.clips]) for t in ctl.ws.tracks], len(ctl._undo)
    drag(win, "Bass")
    assert seen and ([(t.id, [c.id for c in t.clips]) for t in ctl.ws.tracks], len(ctl._undo)) == before


# -- Save Track Ranges: when it is offered ----------------------------------------------------------
def test_its_wording_follows_the_export_setting_and_it_sits_below_save_this_track(win):
    add(win, 0, 4)
    for mode, text in ((ExportMode.REBASE, "Save Track Ranges (concatenated)…"),
                       (ExportMode.PRESERVE, "Save Track Ranges (positional)…"),
                       (ExportMode.SEPARATE, "Save Track Ranges (separate files)…"),
                       (ExportMode.WHOLE, "Save Track Ranges…")):
        win.ctl.set_export_mode(mode)
        menu = open_menu(win, "Bass")
        menu.close()
        found = texts(menu)
        assert found[found.index(SAVE) + 1] == text and sum("Track Ranges" in x for x in found) == 1
        assert action(menu, text).isEnabled() == (mode is not ExportMode.WHOLE)


@pytest.mark.parametrize("case", ["no ranges", "zero length", "outside the clips"])
def test_greyed_and_refused_when_there_is_nothing_in_the_ranges(win, saves, case):
    if case == "zero length":
        win.ctl.update_range(add(win, 0, 4).id, end=F(0))
    elif case == "outside the clips":
        add(win, 8, 12)
    assert not ranges_item(win, "Bass").isEnabled()
    win.save_track_ranges(win.ctl.ws.tracks[0].id)
    assert saves.suggested == [] and status(win) == NOT_IN_RANGES


@pytest.mark.parametrize("event", [cc(0, 7, 90), program(3), mido.MetaMessage("marker", text="m"),
                                   mido.MetaMessage("lyrics", text="la")], ids=lambda m: m.type)
def test_any_event_inside_a_range_counts_but_a_carried_one_does_not(win, event):
    load_track(win, [(480, event), *note(0, 60, 40 * 480, 480)])
    r = add(win, 0, 4)
    assert ranges_item(win, "Pad").isEnabled()
    win.ctl.update_range(r.id, start=F(1))                      # exactly at the start: a setting doesn't count
    assert ranges_item(win, "Pad").isEnabled() == event.is_meta
    win.ctl.update_range(r.id, start=F(4), end=F(8))
    assert not ranges_item(win, "Pad").isEnabled()


def test_a_held_note_counts_and_a_muted_clip_does_not(win):
    t = load_track(win, note(0, 60, 0, 6 * 480))
    add(win, 4, 8)
    assert ranges_item(win, "Pad").isEnabled()
    win.ctl.toggle_clip_mute(t.clips[0].id)
    assert not ranges_item(win, "Pad").isEnabled()


def test_a_note_hidden_by_a_clips_trim_does_not_count(win):
    t = load_track(win, note(0, 60, 0, 8 * 480))
    win.ctl.trim_clip_live(t.clips[0].id, "end", F(2), True)
    add(win, 4, 8)
    assert not ranges_item(win, "Pad").isEnabled()


@pytest.mark.parametrize("opener", ["box", "right click"])
def test_a_range_position_being_typed_is_saved_before_the_menu_is_built(win, opener):
    from test_track_menu import right_click
    ctl = win.ctl
    r = add(win, 8, 12)
    activate(win)
    field = win.export_panel.start_edit
    click(win, field)
    field.selectAll()
    QTest.keyClicks(field, "1.1.0")
    undo = len(ctl._undo)
    if opener == "box":
        menu = open_menu(win, "Bass")
        menu.close()
    else:
        menu, _found = right_click(win, header(win, "Bass"), QPoint(3, header(win, "Bass").height() - 3))
    assert (r.start, r.end) == (0, 12) and len(ctl._undo) == undo + 1
    assert action(menu, SAVE_TRACK_RANGES[ctl.export_mode]).isEnabled()
    ctl.undo()
    assert ctl.ws.ranges[0].start == 8


def test_a_range_name_being_typed_is_in_the_suggested_name(win, saves):
    add(win, 0, 4, "Verse")
    activate(win)
    field = win.export_panel.name_edit
    click(win, field)
    field.selectAll()
    QTest.keyClicks(field, "Hook")
    ranges_item(win, "Bass").trigger()
    assert saves.suggested == ["Bass - Hook.mid"]


# -- Save Track Ranges: which ranges count, and what is saved ---------------------------------------
@pytest.mark.parametrize("how", ["muted", "other soloed"])
@pytest.mark.parametrize("mode", [m for m in ExportMode if m is not ExportMode.WHOLE])
def test_unlocked_ranges_count_whatever_is_muted_and_locked_ones_need_the_tick(win, saves, how, mode):
    ctl = win.ctl
    bass, keys = ctl.ws.tracks
    add(win, 0, 1, "Loose")
    add(win, 1, 2, "Ticked", locked=["Bass"])
    add(win, 2, 4, "Unticked", locked=["Keys"])
    ctl.set_mute(bass.id, True) if how == "muted" else ctl.toggle_solo(keys.id)
    ctl.set_export_mode(mode)
    before = ranges_state(ctl), len(ctl._undo)
    ranges_item(win, "Bass").trigger()
    assert (ranges_state(ctl), len(ctl._undo)) == before
    if mode is ExportMode.SEPARATE:
        assert saves.suggested == ["Bass.mid"] and saves.files == ["Bass - Loose.mid", "Bass - Ticked.mid"]
        assert [notes(saves.folder / f)["Bass"] for f in saves.files] == [[(0, 40)], [(0, 41)]]
    else:
        assert saves.files == ["Bass - Loose + Ticked.mid"]
        path = saves.folder / saves.files[0]
        assert notes(path) == {"Bass": [(0, 40), (1, 41)]} and length(path) == 4


def test_concatenated_tracks_saved_one_by_one_line_up_until_trim(win, saves):
    ctl = win.ctl
    ctl.duplicate_clip(ctl.ws.tracks[1].clips[0].id, F(8))        # Keys again at bar 3
    add(win, 4, 8, "Gap")                                         # nothing in it
    add(win, 8, 12, "Keys only")
    add(win, 0, 4, "Both")
    for name in ("Bass", "Keys"):
        ranges_item(win, name).trigger()
    assert saves.suggested == ["Bass - Both.mid", "Keys - Keys only + Both.mid"]
    bass, keys = (saves.folder / f for f in saves.suggested)
    assert length(bass) == length(keys) == 12
    assert notes(bass)["Bass"] == [(8 + b, p) for b, p in BASS]
    assert [b for b, _p in notes(keys)["Keys"]] == [4, 5, 6, 7, 8, 9, 10, 11]
    ctl.set_trim(True)
    ranges_item(win, "Bass").trigger()
    assert notes(bass)["Bass"] == BASS and length(bass) == F(7, 2)     # the silent ranges are gone


def test_positional_keeps_each_part_at_its_bar_and_trim_shortens_only_the_end(win, saves):
    ctl = win.ctl
    ctl.duplicate_clip(ctl.ws.tracks[0].clips[0].id, F(8))
    add(win, 1, 2, "A")
    add(win, 8, 16, "B")
    ctl.set_export_mode(ExportMode.PRESERVE)
    path = saves.folder / "Bass - A + B.mid"
    for trim, end in ((False, 16), (True, F(23, 2))):
        ctl.set_trim(trim)
        ranges_item(win, "Bass").trigger()
        assert notes(path)["Bass"] == [(1, 41)] + [(8 + b, p) for b, p in BASS] and length(path) == end


def test_separate_files_leave_out_empty_ranges_and_keep_the_numbers(win, saves, asked):
    ctl = win.ctl
    add(win, 8, 9)
    add(win, 9, 10)
    third = add(win, 0, 2)
    ctl.set_export_mode(ExportMode.SEPARATE)
    ranges_item(win, "Bass").trigger()
    assert saves.suggested == ["Bass - Range 3.mid"] == saves.files         # only one has anything
    add(win, 2, 4)
    add(win, 2, 3, "Verse")
    ranges_item(win, "Bass").trigger()
    assert saves.suggested[1] == "Bass.mid"
    assert saves.files == ["Bass - Range 3.mid", "Bass - Range 4.mid", "Bass - Verse.mid"]
    assert notes(saves.folder / "Bass - Range 4.mid")["Bass"] == [(0, 42), (1, 43)]
    assert [r.name for r in ctl.ws.ranges] == ["", "", "", "", "Verse"] and ctl.ws.ranges[2] is third


def test_a_range_with_only_controllers_is_saved_whole_with_trim(win, saves):
    load_track(win, note(0, 60, 0, 480) + [(5 * 480, cc(0, 7, 90)), (40 * 480, cc(0, 7, 1))])
    add(win, 0, 4, "Notes")
    add(win, 4, 8, "Fade")
    win.ctl.set_trim(True)
    win.ctl.set_export_mode(ExportMode.SEPARATE)
    ranges_item(win, "Pad").trigger()
    assert [length(saves.folder / f"Pad - {x}.mid") for x in ("Notes", "Fade")] == [1, 4]


# -- replacing files --------------------------------------------------------------------------------
@pytest.fixture
def asked(monkeypatch):
    """Stands in for the replace question: records its text and presses ``asked.answer``."""
    class Asked(list):
        answer = "Replace"
    seen = Asked()

    def run(box):
        seen.append(box.text() + "\n" + box.informativeText())
        next(b for b in box.buttons() if b.text().replace("&", "") == seen.answer).click()
        return 0
    monkeypatch.setattr(QMessageBox, "exec", run)
    return seen


@pytest.mark.parametrize("what", ["track ranges", "Save MIDI"])
def test_separate_files_ask_before_replacing_only_what_exists(win, saves, asked, what):
    ctl = win.ctl
    add(win, 0, 2, "Verse")
    add(win, 2, 4, "Chorus")
    ctl.set_export_mode(ExportMode.SEPARATE)
    stem = "Bass" if what == "track ranges" else "Export"
    run = (lambda: win.save_track_ranges(ctl.ws.tracks[0].id)) if what == "track ranges" else win.a_save.trigger
    verse, chorus = saves.folder / f"{stem} - Verse.mid", saves.folder / f"{stem} - Chorus.mid"
    run()
    assert asked == [] and verse.exists() and chorus.exists()
    chorus.unlink()
    verse.write_bytes(b"mine")
    asked.answer = "Cancel"
    run()
    assert len(asked) == 1 and verse.name in asked[0] and chorus.name not in asked[0]
    assert verse.read_bytes() == b"mine" and not chorus.exists(), "no saves nothing"
    asked.answer = "Replace"
    run()
    assert len(asked) == 2 and verse.read_bytes() != b"mine" and chorus.exists()
    run()
    assert verse.name in asked[2] and chorus.name in asked[2]
    assert saves.quiet == [True] * 4, "the dialog's own question would be about a file that isn't written"


def test_one_file_is_left_to_the_dialogs_own_question(win, saves, asked):
    add(win, 0, 2, "Verse")
    for _ in range(2):
        win.save_midi()
        win.save_track(win.ctl.ws.tracks[0].id)
        win.save_track_ranges(win.ctl.ws.tracks[0].id)
    assert asked == [] and saves.quiet == [False] * 6


def test_the_question_stays_short_for_many_files(win, saves, asked):
    for _ in range(15):
        add(win, 0, 1)
    win.ctl.set_export_mode(ExportMode.SEPARATE)
    win.save_midi()
    win.save_midi()
    assert "these 15 files" in asked[0] and asked[0].endswith("and 3 more")


# -- mirroring --------------------------------------------------------------------------------------
def test_mirroring_the_handle_and_both_items_work_and_a_save_mid_drag_waits(mirrored, drags, saves):
    w, ctl = mirrored.win, mirrored.ctl
    add(w, 0, 2, "Verse")
    undo = len(ctl._undo)
    seen = []

    def save_mid_drag():
        mirrored.saved(song(Bass=40, Keys=60, Lead=70))
        seen.append([t.name for t in ctl.ws.tracks])
    drags.on_exec = save_mid_drag
    drag(w, "Bass")
    assert drags.names == ["Bass.mid"] and list(notes(drags.files[0])) == ["Bass"]
    assert seen == [["Bass", "Keys"]], "the save must not be applied during the drag"
    w._apply_mirror_pending()
    assert [t.name for t in ctl.ws.tracks] == ["Bass", "Keys", "Lead"]
    menu = open_menu(w, "Bass")
    menu.close()
    assert texts(menu) == MIRROR_ITEMS
    action(menu, SAVE).trigger()
    action(menu, MIRROR_ITEMS[-2]).trigger()
    assert saves.files == ["Bass - Verse.mid", "Bass.mid"] and len(ctl._undo) == undo


def test_mirroring_a_save_between_press_and_drag_that_removes_the_track_starts_no_drag(mirrored, drags):
    w = mirrored.win
    h = handle(w, "Bass")
    p = h.rect().center()
    send(h, QEvent.MouseButtonPress, p)
    mirrored.saved(song(Keys=60))
    send(h, QEvent.MouseMove, p + QPoint(40, 40))          # the header is still waiting to be deleted
    assert drags.files == [] and status(w) == GONE
    deliver_deletes()


@pytest.mark.parametrize("left", [None, "empty"])
def test_mirroring_a_save_under_the_open_menu_that_removes_or_empties_the_track(mirrored, saves, left):
    w, ctl = mirrored.win, mirrored.ctl
    add(w, 0, 2)
    menu = open_menu(w, "Bass")
    assert action(menu, SAVE).isEnabled() and action(menu, MIRROR_ITEMS[-2]).isEnabled()
    mirrored.saved(song(Keys=60))
    if left == "empty":                                     # the track is there, with a muted clip
        mirrored.saved(song(Bass=40, Keys=60))
        bass = by_name(ctl.ws, "Bass")
        menu.close()
        menu = open_menu(w, "Bass")
        bass.clips[0].muted = True
    deliver_deletes()
    menu.close()
    for item, message in ((SAVE, EMPTY), (MIRROR_ITEMS[-2], NOT_IN_RANGES)):
        w.statusBar().clearMessage()
        action(menu, item).trigger()
        assert status(w) == (message if left else GONE)
    assert saves.suggested == []


def test_mirroring_a_save_while_the_dialog_is_open_does_not_change_the_file(mirrored, saves):
    w = mirrored.win
    saves.on_open = lambda: mirrored.saved(song(Keys=60))
    before = to_bytes(w.ctl.build_track_export(w.ctl.ws.tracks[0].id)[0][0].midi)
    w.save_track(w.ctl.ws.tracks[0].id)
    assert [t.name for t in w.ctl.ws.tracks] == ["Keys"] and saves.read("Bass.mid") == before
