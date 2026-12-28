"""Chord tracks in the window: tagging, the lane, and every clip edit and way onto a track, with real drags."""
from __future__ import annotations

import random
from dataclasses import replace
from fractions import Fraction as F
from pathlib import Path

import mido
import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import QPoint, Qt  # noqa: E402
from PySide6.QtGui import QColor, QImage  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication, QMenu  # noqa: E402

from helpers import conductor, note, smf, track  # noqa: E402
from test_chord_export import marks  # noqa: E402
from test_ui_assembly import app, win  # noqa: E402,F401

from midi_interchange.core import chords  # noqa: E402
from midi_interchange.core.placement import Placement  # noqa: E402
from midi_interchange.interchange.payload import Payload  # noqa: E402
from midi_interchange.interchange.readers import payload_from_path, read_payload  # noqa: E402
from midi_interchange.ui import theme  # noqa: E402

SAMPLES = Path(__file__).parents[1] / "samples"
ALT, CTRL = Qt.AltModifier, Qt.ControlModifier
PPQ = 480


def names_file(names, end=None, name="Chords", file="c.mid", sigs=((0, 4, 4),), bass=None):
    """A file with one marker track, which ends on its last marker, and perhaps a bass ``bass`` beats long."""
    tracks = [conductor(PPQ, sigs=sigs), track(marks(names), name)]
    if bass:
        tracks.append(track(note(0, 40, 0, int(bass * PPQ)), "Low"))
    if end is not None:
        tracks[1][-1].time = int(end * PPQ) - sum(m.time for m in tracks[1])
    return Payload(file, smf(tracks))


@pytest.fixture
def cw(win):
    """``win`` (Bass and Keys, four beats each) with two chord tracks: "Chords", C F G at 0, 4 and 8 up
    to beat 12, and "More", Am at 0 up to beat 4. Room for every lane."""
    win.ctl.import_payloads([names_file({0: "C", 4: "F", 8: "G"}, 12)])
    win.ctl.import_payloads([names_file({0: "Am"}, 4, "More", "m.mid")])
    for name in ("Chords", "More"):
        win.ctl.set_chord_track(by(win, name).id, True)
    win.said = []
    win.ctl.message.connect(win.said.append)
    win.timeline.verticalScrollBar().setValue(0)
    QApplication.processEvents()
    return win


def by(w, name):
    return next(t for t in w.ctl.ws.tracks if t.name == name)


def order(w):
    return [t.name for t in w.ctl.ws.tracks]


def places(w, name):
    return sorted((c.start, c.end) for c in by(w, name).clips)


def state(w):
    ws = w.ctl.ws
    return [(t.id, t.name, t.is_chords, t.chord_export, t.chord_place, t.color, t.muted, t.soloed,
             sorted((c.id, c.offset, c.trim_start, c.trim_end, c.length, c.muted) for c in t.clips)) for t in ws.tracks]


def stacks(w):
    return list(map(id, (s for s, _ in w.ctl._undo))), list(map(id, (s for s, _ in w.ctl._redo)))


def at(w, name, beat):
    tl = w.timeline
    i = len(w.ctl.ws.tracks) if name is None else order(w).index(name)
    return QPoint(round(tl.x_of(float(beat))), tl.lane_top(i) + tl.lane_h // 2)


def press(w, p, mods=ALT):
    QTest.mousePress(w.timeline.viewport(), Qt.LeftButton, mods, p)


def move(w, a, b, mods=ALT):
    """As the mouse goes, with the keys still held."""
    for i in range(1, 7):
        QTest.mouseMove(w.timeline.viewport(), a + (b - a) * i / 6)


def release(w, p, mods=ALT):
    QTest.mouseRelease(w.timeline.viewport(), Qt.LeftButton, mods, p)
    QApplication.processEvents()


def drag(w, a, b, mods=ALT):
    press(w, a, mods)
    move(w, a, b, mods)
    release(w, b, mods)


def clip(w, name, i=0):
    return sorted(by(w, name).clips, key=lambda c: c.start)[i]


# -- tagging -----------------------------------------------------------------------

def test_tagging_goes_to_the_top_and_untagging_back(win):
    ctl = win.ctl
    ctl.import_payloads([names_file({0: "C"}, 4)])
    ctl.import_payloads([names_file({0: "F"}, 4, "Late", "l.mid")])
    ctl.move_track(by(win, "Chords").id, 1)
    assert order(win) == ["Bass", "Chords", "Keys", "Late"]
    ctl.set_chord_track(by(win, "Late").id, True)
    assert order(win) == ["Late", "Bass", "Chords", "Keys"]
    before = state(win)
    ctl.set_chord_track(by(win, "Chords").id, True)
    assert order(win) == ["Late", "Chords", "Bass", "Keys"]
    ctl.undo()                                                      # one step
    assert state(win) == before
    ctl.redo()
    ctl.set_chord_track(by(win, "Chords").id, False)                # with the other still at the top
    assert order(win) == ["Late", "Bass", "Chords", "Keys"]
    ctl.set_chord_track(by(win, "Chords").id, True)
    ctl.set_chord_track(by(win, "Late").id, False)
    assert order(win) == ["Chords", "Bass", "Keys", "Late"]
    ctl.set_chord_track(by(win, "Chords").id, False)
    assert order(win) == ["Bass", "Chords", "Keys", "Late"]
    ctl.set_chord_track(by(win, "Late").id, True)
    ctl.remove_track(by(win, "Bass").id)
    ctl.remove_track(by(win, "Keys").id)
    ctl.set_chord_track(by(win, "Late").id, False)                  # its place is past the end now
    assert order(win) == ["Chords", "Late"]
    ctl.set_chord_track(by(win, "Late").id, True)
    by(win, "Late").chord_place = None                              # no old place
    ctl.set_chord_track(by(win, "Late").id, False)
    assert order(win) == ["Chords", "Late"]


def test_tagging_unmutes_the_track_in_the_same_undo_step(win):
    ctl = win.ctl
    ctl.import_payloads([names_file({0: "C", 4: "F"}, 8)])
    tid = by(win, "Chords").id
    ctl.split_clip(by(win, "Chords").clips[0].id, F(4))
    ctl.toggle_clip_mute(clip(win, "Chords", 1).id)
    ctl.set_mute(tid, True)
    follows, locked = ctl.add_range(F(0), F(4)).id, ctl.add_range(F(4), F(8)).id
    ctl.set_range_locked(locked, True)

    def included():
        return [ctl.ws.range(r).includes(tid) for r in (follows, locked)]

    before, undo = state(win), len(ctl._undo)
    said = []
    ctl.rangesChanged.connect(lambda: said.append(included()))
    assert ctl.ws.track(tid).muted and included() == [False, False]
    ctl.set_chord_track(tid, True)
    assert not ctl.ws.track(tid).muted and said[-1:] == [included()] == [[True, False]]     # a locked range keeps its choice
    assert [c.muted for c in sorted(ctl.ws.track(tid).clips, key=lambda c: c.start)] == [False, True]
    assert len(ctl._undo) == undo + 1
    tagged = state(win)
    ctl.undo()
    assert state(win) == before and ctl.ws.track(tid).muted and included() == [False, False]
    ctl.redo()
    assert state(win) == tagged and not ctl.ws.track(tid).muted and included() == [True, False]


@pytest.mark.parametrize("muted", [False, True])
def test_untagging_leaves_the_mute_and_tagging_leaves_solos(win, muted):
    ctl = win.ctl
    ctl.import_payloads([names_file({0: "C"}, 4)])
    tid = by(win, "Chords").id
    ctl.toggle_solo(by(win, "Bass").id)
    ctl.set_mute(tid, True)
    ctl.set_chord_track(tid, True)
    assert [t.name for t in ctl.ws.tracks if t.soloed] == ["Bass"] and not ctl.ws.track(tid).muted
    ctl.set_mute(tid, muted)
    ctl.set_chord_track(tid, False)
    assert ctl.ws.track(tid).muted == muted


def test_a_cubase_chord_track_muted_there_arrives_tagged_and_unmuted(win):
    path = SAMPLES / "project-cubase-phases/Tier 4/Cubase 16/c34m.cpr"
    win.ctl.import_payloads([payload_from_path(str(path))])
    chord, scales = by(win, "Chord Track"), by(win, "Chord Track (scales)")
    assert chord.is_chords and not chord.muted and scales.muted and not scales.is_chords
    assert win.ctl.ws.tracks[0] is chord                # above the tracks that were here
    exported = [t.name for r in win.ctl.build_exports() for t in r.midi.tracks]
    assert "Chord Track" in exported and "Chord Track (scales)" not in exported
    win.ctl.undo()
    assert order(win) == ["Bass", "Keys"]               # one step for the whole import


def test_the_colour_is_fixed_and_the_tracks_own_returns(cw):
    t = by(cw, "Chords")
    own = t.color.lower()
    cw.ctl.set_track_color(t.id, "#ffffff")
    assert t.color.lower() == own and theme.track_color(t) == theme.CHORDS
    head = cw.track_panel.header(t.id)
    assert theme.CHORDS.name() in head.color_btn.styleSheet() and head.chords_tag.isVisible()
    assert not cw.track_panel.header(by(cw, "Bass").id).chords_tag.isVisible()
    cw.ctl.set_chord_track(t.id, False)
    assert own in head.color_btn.styleSheet() and not head.chords_tag.isVisible()


def menu_item(menu, text):
    return next(a for a in menu.actions() if a.text() == text)


def track_menu(w, name):
    return w.track_panel.header(by(w, name).id)._build_color_menu()


def test_the_menu_items(cw):
    menu = track_menu(cw, "Bass")
    item = menu_item(menu, "Chord Track")
    assert not item.isEnabled() and not item.isChecked() and "notes" in item.toolTip() and menu.toolTipsVisible()
    assert "Export Chords As" not in [a.text() for a in menu.actions()]
    menu = track_menu(cw, "Chords")
    texts = [a.text() for a in menu.actions()]
    assert "More colours…" not in texts and menu_item(menu, "Chord Track").isChecked()
    forms = menu_item(menu, "Export Chords As").menu()
    assert [(a.text(), a.isChecked()) for a in forms.actions()] == [("Marker events", True), ("Block chords", False), ("Both", False)]
    undo = len(cw.ctl._undo)
    menu_item(forms, "Both").trigger()
    assert by(cw, "Chords").chord_export == "both" and len(cw.ctl._undo) == undo + 1
    menu_item(menu, "Chord Track").trigger()
    assert not by(cw, "Chords").is_chords and len(cw.ctl._undo) == undo + 2


def test_a_track_whose_clips_overlap_or_with_too_few_names_is_greyed(win):
    ctl = win.ctl
    ctl.import_payloads([names_file({0: "C", 2: "F"}, 4)])
    ctl.duplicate_clip(by(win, "Chords").clips[0].id, F(2))         # an ordinary track lets clips overlap
    before, undo = state(win), stacks(win)
    item = menu_item(track_menu(win, "Chords"), "Chord Track")
    assert not item.isEnabled() and "overlap" in item.toolTip()
    ctl.set_chord_track(by(win, "Chords").id, True)
    assert state(win) == before and stacks(win) == undo
    ctl.import_payloads([names_file({0: "C", 1: "Verse", 2: "F"}, 4, "Few", "f.mid")])
    assert "Only 2 of 3" in menu_item(track_menu(win, "Few"), "Chord Track").toolTip()


# -- the last chord ----------------------------------------------------------------

def tag(w, payload, name="Chords"):
    w.ctl.import_payloads([payload])
    w.ctl.set_chord_track(by(w, name).id, True)
    return by(w, name)


def test_the_last_chord_lasts_to_the_end_of_the_song_or_one_bar(win):
    t = tag(win, names_file({0: "C", 4: "F"}, bass=20))
    assert [(s.start, s.end) for s in chords.track_spans(t)] == [(0, 4), (4, 20)]
    win.ctl.set_chord_track(t.id, False)
    assert by(win, "Chords").clips[0].length == 20                  # untagging leaves it
    win.ctl.undo()
    win.ctl.undo()
    assert by(win, "Chords").clips[0].length == 4                   # undo puts it back
    t = tag(win, names_file({0: "C", 3: "F"}, name="Waltz", file="w.mid", sigs=((0, 3, 4),)), "Waltz")
    assert t.clips[0].length == 6                                   # a bar of the file's own time
    t = tag(win, names_file({0: "C", 4: "X"}, name="Ends on X", file="x.mid", bass=8), "Ends on X")
    assert t.clips[0].length == 8


def test_the_last_chord_of_a_trimmed_clip_and_beside_a_close_clip(win):
    ctl = win.ctl
    ctl.import_payloads([names_file({0: "C", 4: "F"}, bass=20)])
    c = by(win, "Chords").clips[0]
    ctl.duplicate_clip(c.id, F(10))
    ctl.set_chord_track(by(win, "Chords").id, True)
    first, second = clip(win, "Chords"), clip(win, "Chords", 1)
    assert (first.length, first.end) == (20, 10) and (second.start, second.end) == (10, 30)
    ctl.move_clip_live(second.id, F(40))
    ctl.trim_clip_live(first.id, "end", F(18))                      # what was held back can be dragged out
    assert first.end == 18
    ctl.import_payloads([names_file({0: "C", 4: "F"}, name="Trimmed", file="t.mid", bass=20)])
    c = by(win, "Trimmed").clips[0]
    ctl.trim_clip_live(c.id, "end", F(3))
    ctl.set_chord_track(by(win, "Trimmed").id, True)
    assert (c.end, c.length) == (3, 20)


def test_an_older_session_uses_the_files_other_clips(win):
    ctl = win.ctl
    ctl.import_payloads([names_file({0: "C", 4: "F"}, bass=20)])
    ctl.ws.sources = [replace(s, song_length=None) for s in ctl.ws.sources]
    ctl.set_chord_track(by(win, "Chords").id, True)
    assert clip(win, "Chords").length == 20
    ctl.undo()
    ctl.remove_track(by(win, "Low").id)
    ctl.set_chord_track(by(win, "Chords").id, True)
    assert clip(win, "Chords").length == 8


# -- clip edits --------------------------------------------------------------------

def refused(w, was, word=None):
    """The last edit changed nothing, undo and redo included, and said why."""
    assert (state(w), stacks(w)) == was and w.said
    if word:
        assert word in w.said[-1]


def now(w):
    w.said.clear()
    return state(w), stacks(w)


def test_move_and_copy_may_touch_but_not_overlap(cw):
    cw.ctl.import_payloads([Payload("undoable", names_file({0: "C"}, 4, "Spare").data)])
    cw.ctl.undo()                                                   # so that there is something to redo
    c = clip(cw, "Chords")
    was = now(cw)
    assert was[1][1]
    drag(cw, at(cw, "Chords", 2), at(cw, "More", 2))                # onto Am at 0-4
    refused(cw, was, "overlap")
    was = now(cw)
    drag(cw, at(cw, "Chords", 6), at(cw, "Chords", 9), ALT | CTRL)  # a copy on top of its original
    refused(cw, was, "overlap")
    drag(cw, at(cw, "Chords", 6), at(cw, "Chords", 18), ALT | CTRL)
    assert places(cw, "Chords") == [(0, 12), (12, 24)]              # touching
    drag(cw, at(cw, "Chords", 1), at(cw, "More", 5))
    assert places(cw, "More") == [(0, 4), (4, 16)] and places(cw, "Chords") == [(12, 24)]
    assert cw.ctl.ws.find_clip(c.id)[0].name == "More"


def test_dragged_over_an_ordinary_track_it_stays_and_its_time_follows(cw):
    a, b = at(cw, "More", 1), at(cw, "Keys", 9)
    press(cw, a)
    move(cw, a, b)
    assert places(cw, "More") == [(8, 12)] and places(cw, "Keys") == [(0, F(7, 2))]
    move(cw, b, at(cw, "Chords", 21))
    assert places(cw, "Chords") == [(0, 12), (20, 24)]
    move(cw, at(cw, "Chords", 21), at(cw, "Bass", 25))              # back to the lane it came from
    assert places(cw, "More") == [(24, 28)]
    release(cw, at(cw, "Bass", 25))
    assert places(cw, "More") == [(24, 28)] and "chord track" in " ".join(cw.said)
    cw.ctl.undo()
    assert places(cw, "More") == [(0, 4)]


def test_an_ordinary_clip_cannot_go_on_a_chord_track(cw):
    drag(cw, at(cw, "Bass", 1), at(cw, "Chords", 21))
    assert places(cw, "Bass") == [(20, F(47, 2))] and places(cw, "Chords") == [(0, 12)]


def test_trim_stops_at_the_next_clip_off_the_grid_and_at_the_shortest_length(cw):
    ctl, tl = cw.ctl, cw.timeline
    ctl.split_clip(clip(cw, "Chords").id, F(6))
    right = clip(cw, "Chords", 1)
    ctl.move_clip_live(right.id, F(25, 3))
    left = clip(cw, "Chords")
    y = at(cw, "Chords", 0).y()
    a = QPoint(round(tl.x_of(6)) - 2, y)
    drag(cw, a, QPoint(round(tl.x_of(11)), y))
    assert left.end == right.start == F(25, 3)
    ctl.trim_clip_live(left.id, "end", F(6))
    a = QPoint(round(tl.x_of(float(right.start))) + 2, y)
    drag(cw, a, QPoint(round(tl.x_of(1)), y))
    assert right.start == 6 == left.end
    # an edge already touching stays put, though the shortest length would push it further
    ctl.snap = "bar"
    ctl.trim_clip_live(left.id, "start", F(5), bypass_snap=True)
    assert not ctl.trim_can_move(left.id, "end", 1) and ctl.trim_can_move(right.id, "end", -1)
    ctl.trim_clip_live(left.id, "end", F(7))
    assert left.end == 6


def test_duplicate_restore_butt_and_split(cw):
    ctl = cw.ctl
    ctl.split_clip(clip(cw, "Chords").id, F(6))
    left, right = clip(cw, "Chords"), clip(cw, "Chords", 1)
    assert [s.label for s in chords.clip_spans(right)] == ["F", "G"]
    was = now(cw)
    ctl.duplicate_clip(left.id)
    refused(cw, was, "in the way")
    ctl.restore_clip(left.id)
    refused(cw, was, "in the way")
    ctl.duplicate_clip(right.id)
    assert places(cw, "Chords") == [(0, 6), (6, 12), (12, 18)]
    ctl.move_clip_live(right.id, F(30))
    ctl.snap_clip_to_previous(right.id)
    assert places(cw, "Chords") == [(0, 6), (12, 18), (18, 24)]
    ctl.move_clip_live(right.id, F(60))
    ctl.restore_clip(right.id)
    assert (right.start, right.end) == (54, 66)


def test_a_muted_clip_takes_up_its_space(cw):
    cw.ctl.toggle_clip_mute(clip(cw, "More").id)
    was = now(cw)
    drag(cw, at(cw, "Chords", 2), at(cw, "More", 2))
    refused(cw, was, "in the way")


def test_a_short_clip_inside_another_counts_as_an_overlap(cw):
    ctl = cw.ctl
    c = clip(cw, "More")
    c.trim_end = c.trim_start                                       # as short as can be
    assert ctl.ws.fit_problem(c, by(cw, "Chords"), F(5)) and ctl.ws.fit_problem(c, by(cw, "Chords"), F(12)) is None


def test_every_way_onto_a_track_in_both_directions(cw):
    ctl = cw.ctl
    chord, bass = clip(cw, "More"), clip(cw, "Bass")
    for c, dest in ((chord, "Keys"), (bass, "Chords")):
        track_ = by(cw, dest)
        home = ctl.ws.find_clip(c.id)[0]
        edits = (lambda: ctl.move_clip_to_track(c.id, track_.id), lambda: ctl.merge_tracks(home.id, track_.id),
                 lambda: ctl.duplicate_clip(c.id, F(40), track_.id))
        for edit in edits:
            was = now(cw)
            edit()
            refused(cw, was, "chord track")
        for mods in (ALT, ALT | CTRL):                              # a drag stays on its own lane
            drag(cw, at(cw, home.name, 1), at(cw, dest, 41), mods)
            assert not any(s >= 36 for s, _ in places(cw, dest)) and any(s >= 36 for s, _ in places(cw, home.name))
            ctl.undo()
    # and where it is allowed
    ctl.move_clip_live(chord.id, F(20))
    ctl.set_chord_export(by(cw, "Chords").id, "both")
    ctl.merge_tracks(by(cw, "More").id, by(cw, "Chords").id)
    assert places(cw, "Chords") == [(0, 12), (20, 24)] and "More" not in order(cw)
    assert by(cw, "Chords").chord_export == "both"


def test_a_merge_or_menu_move_that_would_overlap_is_refused(cw):
    was = now(cw)
    cw.ctl.merge_tracks(by(cw, "More").id, by(cw, "Chords").id)
    refused(cw, was, "in the way")
    cw.ctl.move_clip_to_track(clip(cw, "More").id, by(cw, "Chords").id)
    refused(cw, was, "in the way")


def test_a_new_track_is_a_chord_track_and_goes_up_when_let_go(cw):
    ctl = cw.ctl
    ctl.set_chord_export(by(cw, "Chords").id, "blocks")
    ctl.split_clip(clip(cw, "Chords").id, F(8))
    a, b = at(cw, "Chords", 9), at(cw, None, 9)
    press(cw, a)
    move(cw, a, b)
    assert order(cw) == ["Chords", "More", "Bass", "Keys", "Chords"]            # below, while it is dragged
    release(cw, b)
    assert order(cw) == ["Chords", "More", "Chords", "Bass", "Keys"]
    new = cw.ctl.ws.tracks[2]
    assert new.is_chords and new.chord_export == "blocks" and new.chord_place is None
    ctl.undo()
    assert order(cw) == ["Chords", "More", "Bass", "Keys"]
    ctl.move_clip_to_track(clip(cw, "Chords", 1).id, None)
    assert order(cw) == ["Chords", "Chords", "More", "Bass", "Keys"]
    assert [t.is_chords for t in ctl.ws.tracks] == [True] * 3 + [False] * 2


def test_a_new_chord_track_is_scrolled_into_view(cw):
    tl = cw.timeline
    cw.ctl.split_clip(clip(cw, "More").id, F(2))
    cw.resize(1200, 420)
    QApplication.processEvents()
    tl.verticalScrollBar().setValue(tl.verticalScrollBar().maximum())
    assert tl.verticalScrollBar().value() > 0
    cw.ctl.set_chord_track(by(cw, "Chords").id, False)
    cw.ctl.set_chord_track(by(cw, "Chords").id, True)
    i = order(cw).index("Chords")
    assert tl.header_h() <= tl.lane_top(i) and tl.lane_top(i) + tl.row_h(i) <= tl.viewport().height()


def test_track_order_is_kept(cw):
    ctl = cw.ctl
    ctl.move_track(by(cw, "Keys").id, 0)
    assert order(cw) == ["Chords", "More", "Keys", "Bass"]          # just below
    was = now(cw)
    ctl.move_track(by(cw, "Keys").id, 0)                            # already there
    assert (state(cw), stacks(cw)) == was
    for index in (0, 3):
        was = now(cw)
        ctl.move_track(by(cw, "More").id, index)
        refused(cw, was, "reordered")
    panel, tl = cw.track_panel, cw.timeline
    grip = panel.header(by(cw, "Bass").id).grip
    top = panel.mapToGlobal(QPoint(5, tl.header_h() + 2))
    grip.pressed.emit(top)
    grip.moved.emit(top)
    assert panel._drop_index == 2
    grip.released.emit(top)
    assert order(cw) == ["Chords", "More", "Bass", "Keys"]


# -- keys during a drag ------------------------------------------------------------

@pytest.mark.parametrize("name, copy", [("Bass", False), ("Chords", False), ("Bass", True)])
def test_keys_wait_until_the_clip_is_let_go(cw, name, copy):
    ctl, tl = cw.ctl, cw.timeline
    r = ctl.add_range(F(40), F(44))
    ctl.checkpoint()
    a, b = at(cw, name, 1), at(cw, name, 25)
    mods = ALT | CTRL if copy else ALT

    def keys():
        before = state(cw), stacks(cw)
        for key in (Qt.Key_M, Qt.Key_Delete, Qt.Key_Backspace):
            QTest.keyClick(tl, key)
        cw.a_undo.trigger()
        cw.a_redo.trigger()
        assert (state(cw), stacks(cw)) == before and ctl.ws.range(r.id)

    press(cw, a, mods)
    keys()                                                          # held, not moved yet
    move(cw, a, b, mods)
    keys()
    release(cw, b, mods)
    moved = state(cw)
    cw.a_undo.trigger()
    assert state(cw) != moved
    cw.a_redo.trigger()
    assert state(cw) == moved
    QTest.mouseMove(tl.viewport(), at(cw, name, 25))
    QTest.keyClick(tl, Qt.Key_M)
    assert any(c.muted for c in by(cw, name).clips)


@pytest.mark.parametrize("name, end", [("Bass", F(7, 2)), ("Chords", 12)])
def test_keys_wait_during_an_edge_drag(cw, name, end):
    tl = cw.timeline
    a = QPoint(round(tl.x_of(float(end))) - 2, at(cw, name, 0).y())
    b = at(cw, name, 2)
    press(cw, a)
    move(cw, a, b)
    before = state(cw), stacks(cw)
    QTest.keyClick(tl, Qt.Key_M)
    cw.a_undo.trigger()
    assert (state(cw), stacks(cw)) == before
    release(cw, b)
    assert clip(cw, name).end == 2
    cw.a_undo.trigger()
    assert clip(cw, name).end == end


# -- drops -------------------------------------------------------------------------

def test_a_file_dropped_on_a_chord_track(cw):
    """One undo step each, and the status bar says what became of the chords."""
    ctl = cw.ctl
    again = names_file({0: "Dm"}, 4, bass=4)
    low = tag_free(ctl, again)
    drops = [(16, [(0, 12), (16, 20)], "2 onto existing “Chords”, “Low”"),
             (16, [(0, 12), (16, 20)], "replacing 2 identical clip(s)"),
             (8, [(0, 12), (16, 20)], "a new chord track because the chords would overlap those on “Chords”")]
    for i, (time, chords_at, words) in enumerate(drops):
        before, undo = state(cw), len(ctl._undo)
        chord = by(cw, "Chords").id
        ctl.import_payloads([again], Placement(F(time), chord))
        assert places(cw, "Chords") == chords_at and words in cw.said[-1] and len(ctl._undo) == undo + 1
        after = state(cw)
        ctl.undo()
        assert state(cw) == before
        ctl.redo()
        assert state(cw) == after
    assert len(low().clips) == 3
    assert [(t.name, t.is_chords) for t in ctl.ws.tracks][:3] == [("Chords", True), ("More", True), ("Chords", True)]


def tag_free(ctl, payload):
    """Import only the file's bass, on a track of its own."""
    source, tracks = read_payload(payload)
    ctl.ws.add_import(source, [t for t in tracks if t.name == "Low"])
    ctl.tracksChanged.emit()
    tid = ctl.ws.tracks[-1].id
    return lambda: ctl.ws.track(tid)


@pytest.mark.parametrize("names, beat, on_lane, words", [
    ({0: "Dm"}, 8, True, "Onto “More” at 3.1"),
    ({0: "Dm"}, 1, False, "New track(s) at 1.2.000: the chords would overlap those on “More”"),
    ({0: "Verse"}, 8, False, "“More” is a chord track, and the file's “More” has too few chord names"),
    (None, 8, True, "if the names match and the chords fit, else new track(s)")])
def test_the_drop_label_over_a_chord_track(cw, names, beat, on_lane, words):
    only = names_file(names or {0: "Dm"}, 4, "More")
    cw._drag_payloads = [only]
    cw._drag_parsed = [read_payload(only)] if names else None
    pos = cw.timeline.viewport().mapTo(cw, at(cw, "More", beat))
    cw._preview_drop(pos.toPointF(), False)
    lane, _t, label = cw.timeline._drop_ind
    assert lane == (order(cw).index("More") if on_lane else None) and words in label
    cw.timeline.set_drop_indicator(None)


def test_the_drop_label_when_only_the_other_tracks_join(cw):
    file = names_file({0: "Dm"}, 4, bass=4)
    tag_free(cw.ctl, file)
    cw._drag_payloads, cw._drag_parsed = [file], [read_payload(file)]
    cw._preview_drop(cw.timeline.viewport().mapTo(cw, at(cw, "Chords", 8)).toPointF(), False)
    lane, _t, label = cw.timeline._drop_ind
    assert lane == order(cw).index("Low")
    assert label.startswith("Onto “Low”") and label.endswith(
        ", 1 new track(s): the chords would overlap those on “Chords”")
    cw.timeline.set_drop_indicator(None)


# -- a long series of edits --------------------------------------------------------

def check(w):
    tracks = w.ctl.ws.tracks
    assert [t.is_chords for t in tracks] == sorted((t.is_chords for t in tracks), reverse=True)
    for t in tracks:
        for c in t.clips:
            has_notes = any(ev.msg.type == "note_on" for ev in c.events)
            assert has_notes != t.is_chords
        if t.is_chords:
            cs = sorted(t.clips, key=lambda c: (c.start, c.end))
            assert all(a.end <= b.start for a, b in zip(cs, cs[1:])), places(w, t.name)


@pytest.mark.parametrize("seed", range(8))
def test_a_long_series_of_edits(cw, seed):
    rng = random.Random(seed)
    ctl, tl = cw.ctl, cw.timeline
    tl.set_lane_height(44)
    start, start_undo = state(cw), len(ctl._undo)
    history = []

    def some_clip(only_chords=False):
        return rng.choice([(t, c) for t in ctl.ws.tracks for c in t.clips if t.is_chords or not only_chords])

    def spot(lane, beat):
        return QPoint(round(tl.x_of(beat)), tl.lane_top(lane) + tl.lane_h // 2)

    def dragged():
        t, c = some_clip(rng.random() < .8)
        lane = ctl.ws.tracks.index(t)
        a = spot(lane, float(c.start + c.end) / 2)
        to = rng.randrange(len(ctl.ws.tracks) + (1 if len(ctl.ws.tracks) < 9 else 0))
        mods = ALT | CTRL if rng.random() < .3 and sum(len(t.clips) for t in ctl.ws.tracks) < 25 else ALT
        b = spot(to, rng.uniform(0, 50))
        if c.end - c.start < 1:
            return
        press(cw, a, mods)
        move(cw, a, spot(rng.randrange(len(ctl.ws.tracks)), rng.uniform(0, 50)), mods)
        QTest.mouseMove(tl.viewport(), b)
        if rng.random() < .2:
            QTest.keyClick(tl, Qt.Key_M)
            cw.a_undo.trigger()
        release(cw, b, mods)

    def edge():
        t, c = some_clip(True)
        if c.end - c.start < 1:
            return
        side = rng.choice(["start", "end"])
        x = round(tl.x_of(float(getattr(c, side)))) + (2 if side == "start" else -2)
        a = QPoint(x, spot(ctl.ws.tracks.index(t), 0).y())
        drag(cw, a, QPoint(round(tl.x_of(rng.uniform(0, 50))), a.y()))

    def menu():
        t, c = some_clip()
        o = rng.choice(ctl.ws.tracks)
        full = sum(len(t.clips) for t in ctl.ws.tracks) > 25
        rng.choice([
            lambda: None if full else ctl.duplicate_clip(c.id), lambda: ctl.restore_clip(c.id),
            lambda: ctl.snap_clip_to_previous(c.id), lambda: ctl.toggle_clip_mute(c.id),
            lambda: ctl.split_clip(c.id, F(rng.randrange(200), 4), True), lambda: ctl.move_clip_to_track(c.id, o.id),
            lambda: ctl.move_clip_to_track(c.id, None if len(ctl.ws.tracks) < 9 else o.id),
            lambda: ctl.merge_tracks(t.id, o.id) if rng.random() < .3 else None,
            lambda: ctl.delete_clip(c.id) if len(t.clips) > 1 else None,
            lambda: ctl.move_track(t.id, rng.randrange(6))])()

    def dropped():
        """The file has chords and a bass of the names here, so nothing but chords lands on a chord track."""
        t = rng.choice([t for t in ctl.ws.tracks if t.is_chords])
        if len(ctl.ws.tracks) < 9 and sum(len(t.clips) for t in ctl.ws.tracks) < 25:
            names = {b: rng.choice(["C", "Am", "X"]) for b in sorted(rng.sample(range(8), 2))}
            ctl.import_payloads([names_file(names, 8, t.name, bass=rng.choice([None, 12]))],
                                Placement(F(rng.randrange(100), 2), t.id))

    for _ in range(90):
        before, undo = state(cw), stacks(cw)
        cw.said.clear()
        rng.choice([dragged, dragged, dragged, edge, edge, menu, menu, menu, dropped])()
        check(cw)
        if any("can't overlap" in m or "Only clips from" in m or "reordered" in m for m in cw.said) and stacks(cw) == undo:
            assert state(cw) == before
        if len(ctl._undo) > len(undo[0]):
            assert len(ctl._undo) == len(undo[0]) + 1
            history.append(before)
        else:
            assert stacks(cw) == undo and state(cw) == before
    assert len(history) > 25
    end = state(cw)
    for was in reversed(history):
        ctl.undo()
        assert state(cw) == was
    assert state(cw) == start and len(ctl._undo) == start_undo
    for _ in history:
        ctl.redo()
    assert state(cw) == end


# -- the lane ----------------------------------------------------------------------

def test_the_names_leave_the_marker_row(cw):
    assert not cw.timeline.marker_row_shown()
    cw.ctl.set_chord_track(by(cw, "Chords").id, False)
    assert [m[1] for m in cw.timeline.header_markers()] == ["C", "F", "G"] and cw.timeline.marker_row_shown()


def grab(w, name):
    tl = w.timeline
    image = tl.viewport().grab().toImage().convertToFormat(QImage.Format_RGB32)
    scale = image.devicePixelRatio()
    top = tl.lane_top(order(w).index(name))
    return lambda beat, dy: QColor(image.pixel(round(tl.x_of(beat) * scale), round((top + dy) * scale)))


def test_the_lane_shows_boxes_or_notes(cw):
    tl = cw.timeline
    tl.set_lane_height(120)
    lay = tl.track_layout(by(cw, "Chords"))
    column = [round(lay.note_top) + i for i in range(2, round(lay.note_h) - 2)]
    boxes = grab(cw, "Chords")
    assert len({boxes(3, dy).name() for dy in column}) == 1         # one box, clear of its name
    cw.ctl.set_chord_export(by(cw, "Chords").id, "blocks")
    notes = grab(cw, "Chords")
    lit = [dy for dy in column if notes(3, dy).lightness() > 130]
    assert 4 <= len(lit) < len(column) - 10
    cw.ctl.set_chord_export(by(cw, "Chords").id, "both")
    both = grab(cw, "Chords")
    assert [both(3, dy).name() for dy in column] == [notes(3, dy).name() for dy in column]


def test_block_chords_have_a_box_each_with_the_name_in_a_band(win):
    """So it shows where one chord ends and the next starts, as the boxes of the names do."""
    tl = win.timeline
    t = tag(win, names_file({0: "C", 4: "F", 8: "X"}, 12))
    win.ctl.set_chord_export(t.id, "blocks")
    tl.set_lane_height(120)
    lay = tl.track_layout(t)
    band, under = round(lay.note_top) + 4, round(lay.note_top + lay.note_h) - 2     # clear of the notes
    at = grab(win, t.name)
    edge = 4 - 0.5 / tl.ppb                                         # between the C's box and the F's
    violet = lambda c: c.blue() - c.green()
    for dy in (band, under):
        assert at(3, dy) == at(7, dy)
        assert violet(at(3, dy)) > violet(at(edge, dy)) + 5         # a gap between the chords
        assert violet(at(3, dy)) > violet(at(11, dy)) + 5           # an X is dimmed
    assert violet(at(3, band)) > violet(at(3, under)) + 10          # the name's band is the stronger
    tl.set_lane_height(30)                                          # too low for notes: the names' boxes
    low = grab(win, t.name)
    win.ctl.set_chord_export(t.id, "markers")
    names = grab(win, t.name)
    assert [low(3, dy) for dy in range(4, 24)] == [names(3, dy) for dy in range(4, 24)]


def test_the_drag_handle_says_when_there_are_no_block_chords(win):
    t = tag(win, names_file({0: "X"}, 4))
    assert win.ctl.track_export_problem(t.id) == ""
    win.ctl.set_chord_export(t.id, "blocks")
    assert "no block chords" in win.ctl.track_export_problem(t.id)
