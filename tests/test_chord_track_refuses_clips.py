"""A chord track refuses clips from other tracks (docs/plans/0.6.0/chord-track-refuses-non-chord-clips.md).

The rule: clip edits are allowed only within a chord track and between tagged chord tracks. Nothing from a
non-chord track enters a chord track; a chord clip goes to no normal track, and on a new track it makes a
chord track (see test_chord_track_clip_behaviour.py, which also covers overlap). A refusal changes nothing,
makes no undo step and says why in the status bar.

The shared window holds Bass and Keys (see test_ui_assembly); each test adds its chord tracks."""
from fractions import Fraction as F

import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import QPoint, Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication, QMenu  # noqa: E402

from test_chord_track import chord_song  # noqa: E402,F401
from test_chord_track_ui import CHANGES, action, add_chords, track_menu  # noqa: E402,F401
from test_ui_assembly import _alt_drag, app, part, win  # noqa: E402,F401

from midi_interchange.core import chords  # noqa: E402
from midi_interchange.core.document import CLIP_INTO_CHORDS, CLIP_OUT_OF_CHORDS, clip_move_problem  # noqa: E402
from midi_interchange.core.placement import Placement  # noqa: E402
from midi_interchange.interchange.payload import Payload  # noqa: E402
from midi_interchange.ui import main_window  # noqa: E402

PROG = ((0, 'Dm'), (4, 'G'), (8, 'C'), (12, 'Am'))


def named(w, name):
    return next(t for t in w.ctl.ws.tracks if t.name == name)


def tagged(w, name='Changes', items=CHANGES, mode='text'):
    t = add_chords(w, *items, name=name)
    assert w.ctl.set_chord_track(t.id, True)
    w.ctl.set_chord_export(t.id, mode)
    return t


def state(w):
    return [(t.name, [(c.id, c.start) for c in t.clips]) for t in w.ctl.ws.tracks]


def say(w):
    return w.statusBar().currentMessage()


def clean(w):
    """Clear the status bar and return how deep the undo stack is."""
    w.statusBar().clearMessage()
    return len(w.ctl._undo)


# -- the helper ---------------------------------------------------------------------------------

def test_helper_allows_same_track_chord_to_chord_and_plain_to_plain(win):
    t1, t2 = tagged(win), tagged(win, 'Prog', PROG)
    bass, keys = named(win, 'Bass'), named(win, 'Keys')
    assert clip_move_problem(t1, t1) is None and clip_move_problem(bass, bass) is None
    assert clip_move_problem(t1, t2) is None and clip_move_problem(bass, keys) is None
    assert clip_move_problem(bass, None) is None


def test_helper_refuses_when_exactly_one_is_a_chord_track(win):
    t = tagged(win)
    bass = named(win, 'Bass')
    assert clip_move_problem(bass, t) == CLIP_INTO_CHORDS
    assert clip_move_problem(t, bass) == CLIP_OUT_OF_CHORDS
    assert clip_move_problem(t, None) is None                         # a new track: it becomes a chord track


def test_untagging_makes_the_track_accept_clips_again(win):
    t = tagged(win)
    win.ctl.set_chord_track(t.id, False)
    bass = named(win, 'Bass')
    assert clip_move_problem(bass, t) is None and clip_move_problem(t, bass) is None


# -- route 1: Merge Into ------------------------------------------------------------------------

def test_merge_a_notes_track_into_a_chord_track_is_refused(win):
    t, bass = tagged(win), named(win, 'Bass')
    before, depth = state(win), clean(win)
    win.ctl.merge_tracks(bass.id, t.id)
    assert state(win) == before and len(win.ctl._undo) == depth and say(win) == CLIP_INTO_CHORDS


def test_merge_a_marker_only_track_from_outside_into_a_chord_track_is_refused(win):
    t = tagged(win)
    loose = add_chords(win, *PROG, name='Loose')
    before, depth = state(win), clean(win)
    win.ctl.merge_tracks(loose.id, t.id)
    assert state(win) == before and len(win.ctl._undo) == depth and say(win) == CLIP_INTO_CHORDS


def test_merge_a_chord_track_into_a_normal_track_is_refused(win):
    t, bass = tagged(win), named(win, 'Bass')
    before, depth = state(win), clean(win)
    win.ctl.merge_tracks(t.id, bass.id)
    assert state(win) == before and len(win.ctl._undo) == depth and say(win) == CLIP_OUT_OF_CHORDS


def test_merge_between_chord_tracks_works_and_keeps_each_clips_event_type(win):
    a = tagged(win)
    b = add_chords(win, *PROG, name='Prog', kind='text')
    assert win.ctl.set_chord_track(b.id, True)
    win.ctl.move_clip_live(b.clips[0].id, F(16))                      # clear of the other: they can't overlap
    clean(win)
    win.ctl.merge_tracks(b.id, a.id)
    assert [t.name for t in win.ctl.ws.tracks] == ['Changes', 'Bass', 'Keys']
    kinds = {e.msg.type for c in a.clips for e in c.events}
    assert kinds == {'marker', 'text'} and len(a.clips) == 2
    win.ctl.undo()
    assert [t.name for t in win.ctl.ws.tracks] == ['Changes', 'Prog', 'Bass', 'Keys']


def test_merge_between_normal_tracks_still_works(win):
    win.ctl.merge_tracks(named(win, 'Keys').id, named(win, 'Bass').id)
    assert [t.name for t in win.ctl.ws.tracks] == ['Bass']


def test_the_review_reproduction_can_no_longer_be_made(win):
    """A Melody merged into a Block-chords track used to lose its notes silently on export."""
    win.ctl.import_payloads([Payload('m.mid', part('Melody', 72))])
    t = tagged(win, mode='blocks')
    melody = named(win, 'Melody')
    win.ctl.merge_tracks(melody.id, t.id)
    assert named(win, 'Melody') is melody and not any(c for c in t.clips if c in melody.clips)
    assert all(e.msg.type in chords.TAGGABLE_KINDS for c in t.clips for e in c.events)


# -- route 2: Move Clip to Track ------------------------------------------------------------------

def test_move_clip_to_track_into_a_chord_track_is_refused(win):
    t, bass = tagged(win), named(win, 'Bass')
    before, depth = state(win), clean(win)
    win.ctl.move_clip_to_track(bass.clips[0].id, t.id)
    assert state(win) == before and len(win.ctl._undo) == depth and say(win) == CLIP_INTO_CHORDS


def test_move_clip_to_track_from_a_chord_track_to_a_normal_track_is_refused_but_to_a_new_one_works(win):
    t, bass = tagged(win), named(win, 'Bass')
    cid = t.clips[0].id
    before, depth = state(win), clean(win)
    win.ctl.move_clip_to_track(cid, bass.id)
    assert state(win) == before and len(win.ctl._undo) == depth and say(win) == CLIP_OUT_OF_CHORDS
    win.statusBar().clearMessage()
    win.ctl.move_clip_to_track(cid, None)
    new = named(win, 'Changes')                                       # the emptied track has gone
    assert new.is_chords and new.id != t.id and [c.id for c in new.clips] == [cid]
    assert len(win.ctl._undo) == depth + 1 and not say(win)


def test_move_clip_to_track_between_chord_tracks_and_between_normal_tracks_works(win):
    a, b = tagged(win), tagged(win, 'Prog', PROG)
    cid = b.clips[0].id
    win.ctl.move_clip_live(cid, F(16))                                # clear of the other: they can't overlap
    win.ctl.move_clip_to_track(cid, a.id)
    assert any(c.id == cid for c in a.clips) and 'Prog' not in [t.name for t in win.ctl.ws.tracks]
    keys = named(win, 'Keys')
    win.ctl.move_clip_to_track(named(win, 'Bass').clips[0].id, keys.id)
    assert [t.name for t in win.ctl.ws.tracks] == ['Changes', 'Keys']
    win.ctl.move_clip_to_track(keys.clips[0].id, None)               # a normal clip to a new track
    assert len(win.ctl.ws.tracks) == 3


# -- routes 3: live move and copy ----------------------------------------------------------------

def test_move_clip_live_across_the_chord_boundary_is_refused_but_moves_within(win):
    t, bass = tagged(win), named(win, 'Bass')
    before = state(win)
    win.ctl.move_clip_live(bass.clips[0].id, F(2), t.id)
    win.ctl.move_clip_live(t.clips[0].id, F(2), bass.id)
    assert state(win) == before
    win.ctl.move_clip_live(t.clips[0].id, F(2))
    assert t.clips[0].start == 2


def test_duplicate_clip_with_a_destination_follows_the_rule(win):
    a, b, bass = tagged(win), tagged(win, 'Prog', PROG), named(win, 'Bass')
    before, depth = state(win), clean(win)
    assert win.ctl.duplicate_clip(bass.clips[0].id, F(4), a.id) is None
    assert win.ctl.duplicate_clip(a.clips[0].id, F(4), bass.id) is None
    assert state(win) == before and len(win.ctl._undo) == depth
    assert win.ctl.duplicate_clip(a.clips[0].id, F(40), b.id) is not None and len(b.clips) == 2
    assert win.ctl.duplicate_clip(a.clips[0].id, F(40)) is not None and len(a.clips) == 2   # within
    assert win.ctl.duplicate_clip(bass.clips[0].id, F(40), named(win, 'Keys').id) is not None


# -- the timeline drag ------------------------------------------------------------------------------

def lane_pt(win, lane, beat=1.0):
    tl = win.timeline
    return QPoint(int(tl.x_of(beat)), tl.header_h() + lane * tl.lane_h + tl.lane_h // 2)


def test_dragging_a_notes_clip_onto_the_chord_lane_leaves_it_on_its_lane_and_says_why(win):
    """D5: the refused lane counts as the clip's current track, so only the time follows the drag."""
    t = tagged(win)                                                   # lanes: Changes, Bass, Keys
    bass, chord_clips = named(win, 'Bass'), list(t.clips)
    clean(win)
    _alt_drag(win.timeline, lane_pt(win, 1), lane_pt(win, 0, 9.0), Qt.AltModifier)
    assert [x.name for x in win.ctl.ws.tracks] == ['Changes', 'Bass', 'Keys']
    assert len(bass.clips) == 1 and t.clips == chord_clips
    assert say(win) == CLIP_INTO_CHORDS


def _drag_path(win, points, mods=Qt.AltModifier):
    vp = win.timeline.viewport()
    QTest.mousePress(vp, Qt.LeftButton, mods, points[0])
    for p in points[1:]:
        QTest.mouseMove(vp, p)
    QTest.mouseRelease(vp, Qt.LeftButton, mods, points[-1])
    QApplication.processEvents()


def test_a_refusal_is_reported_once_when_the_drag_is_released_on_the_refusing_lane(win):
    tagged(win)
    seen = []
    win.ctl.message.connect(seen.append)
    _drag_path(win, [lane_pt(win, 1), lane_pt(win, 0, 5.0), lane_pt(win, 0, 9.0)])
    assert seen.count(CLIP_INTO_CHORDS) == 1


def test_no_refusal_is_reported_when_the_drag_ends_on_an_allowed_lane(win):
    tagged(win)                                                       # lanes: Changes, Bass, Keys
    seen = []
    win.ctl.message.connect(seen.append)
    _drag_path(win, [lane_pt(win, 1), lane_pt(win, 0, 5.0), lane_pt(win, 2, 9.0)])
    assert CLIP_INTO_CHORDS not in seen and say(win) != CLIP_INTO_CHORDS
    assert [t.name for t in win.ctl.ws.tracks] == ['Changes', 'Keys']   # the move onto Keys worked


def test_copy_dragging_a_notes_clip_onto_the_chord_lane_makes_no_copy(win):
    t = tagged(win)
    bass = named(win, 'Bass')
    _alt_drag(win.timeline, lane_pt(win, 1), lane_pt(win, 0, 1.0), Qt.AltModifier | Qt.ControlModifier)
    assert len(t.clips) == 1 and len(bass.clips) == 1 and say(win) == CLIP_INTO_CHORDS


def test_dragging_a_chord_clip_to_a_normal_lane_is_refused_but_below_the_last_lane_works(win):
    t = tagged(win)
    names = [x.name for x in win.ctl.ws.tracks]
    _alt_drag(win.timeline, lane_pt(win, 0), lane_pt(win, 1), Qt.AltModifier)
    assert [x.name for x in win.ctl.ws.tracks] == names and len(t.clips) == 1
    assert say(win) == CLIP_OUT_OF_CHORDS
    win.statusBar().clearMessage()
    _alt_drag(win.timeline, lane_pt(win, 0), lane_pt(win, 3), Qt.AltModifier)
    new = named(win, 'Changes')                                       # the emptied track has gone
    assert [x.name for x in win.ctl.ws.tracks] == names and len(new.clips) == 1
    assert new.is_chords and new.id != t.id and not say(win)


def test_dragging_a_chord_clip_within_its_track_and_to_another_chord_track_works(win):
    a, b = tagged(win), tagged(win, 'Prog', PROG)                      # lanes: Changes, Prog, Bass, Keys
    _alt_drag(win.timeline, lane_pt(win, 0), lane_pt(win, 0, 3.0), Qt.AltModifier)
    assert a.clips[0].start == 2
    cid = b.clips[0].id
    win.ctl.move_clip_live(cid, F(20))                                # clear of the other: they can't overlap
    _alt_drag(win.timeline, lane_pt(win, 1, 21.0), lane_pt(win, 0, 21.0), Qt.AltModifier)
    assert any(c.id == cid for c in a.clips) and not say(win).startswith('A chord track')


def test_normal_drags_still_work_with_a_chord_track_present(win):
    tagged(win)
    _alt_drag(win.timeline, lane_pt(win, 2), lane_pt(win, 1, 9.0), Qt.AltModifier)
    assert [t.name for t in win.ctl.ws.tracks] == ['Changes', 'Bass']
    assert [c.start for c in named(win, 'Bass').clips] == [0, 8]


# -- a refused copy-drag makes no copy (owner, 2026-12-10) ------------------------------------------

COPY = Qt.AltModifier | Qt.ControlModifier


def history(w):
    return len(w.ctl._undo), len(w.ctl._redo)


def with_redo_entry(w):
    """Leave one step to redo, so a drag that clears the redo stack shows up."""
    w.ctl.set_mute(named(w, 'Keys').id, True)
    w.ctl.undo()
    assert w.ctl.can_redo()


@pytest.mark.parametrize('from_lane, to_lane, reason', [
    (1, 0, CLIP_INTO_CHORDS),              # notes clip onto the chord lane
    (0, 1, CLIP_OUT_OF_CHORDS),            # chord clip onto a normal lane
])
def test_a_sideways_copy_drag_onto_a_refusing_lane_makes_no_copy(win, from_lane, to_lane, reason):
    tagged(win)                                                       # lanes: Changes, Bass, Keys
    with_redo_entry(win)
    before, depth = state(win), history(win)
    clean(win)
    _alt_drag(win.timeline, lane_pt(win, from_lane), lane_pt(win, to_lane, 9.0), COPY)
    assert state(win) == before and history(win) == depth and say(win) == reason


@pytest.mark.parametrize('from_lane, allowed_lane, refused_lane, reason', [
    (1, 2, 0, CLIP_INTO_CHORDS),
    (0, 0, 1, CLIP_OUT_OF_CHORDS),
    (0, 3, 1, CLIP_OUT_OF_CHORDS),         # the copy had gone onto a new chord track
    (1, 3, 0, CLIP_INTO_CHORDS),           # the copy had gone onto a new track
])
def test_a_copy_drag_that_ends_refused_after_the_copy_was_made_takes_it_back(
        win, from_lane, allowed_lane, refused_lane, reason):
    tagged(win)
    with_redo_entry(win)
    before, depth = state(win), history(win)
    clean(win)
    _drag_path(win, [lane_pt(win, from_lane), lane_pt(win, allowed_lane, 9.0),
                     lane_pt(win, refused_lane, 13.0)], COPY)
    assert state(win) == before and history(win) == depth and say(win) == reason
    win.ctl.redo()                                                    # the earlier redo still works
    assert named(win, 'Keys').muted


def test_a_copy_drag_that_passes_a_refusing_lane_and_ends_allowed_copies_normally(win):
    tagged(win)
    depth = clean(win)
    _drag_path(win, [lane_pt(win, 1), lane_pt(win, 0, 5.0), lane_pt(win, 2, 9.0)], COPY)
    assert [c.start for c in named(win, 'Bass').clips] == [0]
    assert [c.start for c in named(win, 'Keys').clips] == [0, 8]
    assert len(named(win, 'Changes').clips) == 1 and len(win.ctl._undo) == depth + 1
    assert say(win) != CLIP_INTO_CHORDS


# -- the menus ----------------------------------------------------------------------------------------

def clip_menu_of(win, track, monkeypatch):
    shown = []

    class Recording(QMenu):
        def exec(self, *a):
            shown.append(self)
    monkeypatch.setattr(main_window, 'QMenu', Recording)
    win.clip_menu(track.id, track.clips[0].id, QPoint(5, 5))
    return shown[0]


def test_the_move_clip_menu_greys_refused_destinations_with_the_reason(win, monkeypatch):
    t, bass = tagged(win), named(win, 'Bass')
    sub = action(clip_menu_of(win, bass, monkeypatch), 'Move Clip to Track').menu()
    items = {a.text(): a for a in sub.actions() if a.text()}
    assert not items['Changes'].isEnabled() and items['Changes'].toolTip() == CLIP_INTO_CHORDS
    assert items['Keys'].isEnabled() and items['New Track'].isEnabled()
    sub = action(clip_menu_of(win, t, monkeypatch), 'Move Clip to Track').menu()
    items = {a.text(): a for a in sub.actions() if a.text()}
    assert not items['Bass'].isEnabled() and items['Bass'].toolTip() == CLIP_OUT_OF_CHORDS
    assert items['New Track'].isEnabled()                             # it makes a new chord track
    items['Bass'].trigger()                                           # a greyed-out item does nothing
    assert len(t.clips) == 1 and len(named(win, 'Bass').clips) == 1


def test_the_move_clip_menu_allows_another_chord_track(win, monkeypatch):
    a = tagged(win)
    prog = tagged(win, 'Prog', PROG)
    win.ctl.move_clip_live(prog.clips[0].id, F(16))                   # clear of the other: they can't overlap
    sub = action(clip_menu_of(win, a, monkeypatch), 'Move Clip to Track').menu()
    items = {x.text(): x for x in sub.actions() if x.text()}
    assert items['Prog'].isEnabled() and not items['Bass'].isEnabled()


def test_the_merge_into_menu_greys_refused_destinations_with_the_reason(win):
    t, bass = tagged(win), named(win, 'Bass')
    sub = action(track_menu(win, bass.id), 'Merge Into').menu()
    items = {a.text(): a for a in sub.actions()}
    assert not items['Changes'].isEnabled() and items['Changes'].toolTip() == CLIP_INTO_CHORDS
    assert items['Keys'].isEnabled()
    sub = action(track_menu(win, t.id), 'Merge Into').menu()
    items = {a.text(): a for a in sub.actions()}
    assert not items['Bass'].isEnabled() and items['Bass'].toolTip() == CLIP_OUT_OF_CHORDS


# -- route 4: dropping a file ---------------------------------------------------------------------------

def test_a_notes_track_named_like_the_chord_track_becomes_a_new_track(win):
    t = tagged(win)
    win.ctl.import_payloads([Payload('c.mid', part('Changes', 60))], Placement(F(16), t.id))
    assert len(t.clips) == 1 and [x.name for x in win.ctl.ws.tracks].count('Changes') == 2
    assert len(named(win, 'Bass').clips) == 1


def test_a_chord_marker_track_at_75_percent_or_more_joins_the_chord_track(win):
    t = tagged(win)
    song = chord_song(*PROG, name='Changes', end=16)
    win.ctl.import_payloads([Payload('c.mid', song)], Placement(F(16), t.id))
    assert [x.name for x in win.ctl.ws.tracks] == ['Changes', 'Bass', 'Keys'] and len(t.clips) == 2
    three_of_four = chord_song((0, 'Dm'), (4, 'G'), (8, 'C'), (12, 'Verse'), name='Changes', end=16)
    win.ctl.import_payloads([Payload('d.mid', three_of_four)], Placement(F(32), t.id))
    assert len(t.clips) == 3


def test_a_chord_marker_track_below_75_percent_becomes_a_new_track(win):
    t = tagged(win)
    weak = chord_song((0, 'Dm'), (4, 'Verse'), (8, 'Chorus'), (12, 'Bridge'), name='Changes', end=16)
    win.ctl.import_payloads([Payload('w.mid', weak)], Placement(F(16), t.id))
    assert len(t.clips) == 1 and [x.name for x in win.ctl.ws.tracks].count('Changes') == 2


def test_other_tracks_in_the_file_still_match_normally(win):
    from helpers import conductor, smf, track  # noqa: PLC0415
    from test_chord_track import chord_events  # noqa: PLC0415
    t = tagged(win)
    notes = track(part_events('Bass', 50), 'Bass')
    mixed = smf([conductor(480), track(chord_events(*PROG), 'Changes'), notes])
    win.ctl.import_payloads([Payload('mix.mid', mixed)], Placement(F(16), t.id))
    assert len(t.clips) == 2 and len(named(win, 'Bass').clips) == 2 and len(win.ctl.ws.tracks) == 3


def test_a_drop_on_a_normal_track_ignores_chord_tracks_it_does_not_name(win):
    tagged(win)
    bass = named(win, 'Bass')
    win.ctl.import_payloads([Payload('b2.mid', part('Bass', 45))], Placement(F(16), bass.id))
    assert [c.start for c in bass.clips] == [0, 16]


def part_events(name, pitch):
    from helpers import note  # noqa: PLC0415
    ev = []
    for b in range(4):
        ev += note(0, pitch + b, b * 480, 240)
    return ev


# -- mirror mode is untouched ----------------------------------------------------------------------------

def test_mirror_mode_still_blocks_clip_moves_with_its_own_message(win):
    t, bass = tagged(win), named(win, 'Bass')
    win.ctl.mirroring = True
    try:
        before = state(win)
        win.ctl.move_clip_to_track(bass.clips[0].id, named(win, 'Keys').id)
        win.ctl.merge_tracks(named(win, 'Keys').id, bass.id)
        assert state(win) == before
    finally:
        win.ctl.mirroring = False
    assert t.is_chords
