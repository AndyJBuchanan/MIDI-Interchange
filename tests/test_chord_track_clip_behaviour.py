"""Chord track clip behaviour (docs/plans/0.6.0/chord-track-clip-behaviour.md).

A chord track holds one chord at a time, so: its clips can't overlap; a clip trimmed at the left starts
with the chord in force there; a refused drag goes back to where it began; a chord clip taken to a new
track makes a new chord track; and its events are always written as markers.

The shared window holds Bass and Keys (see test_ui_assembly); each test adds its chord tracks. A chord clip
here is 16 beats long, with a chord every 4."""
from fractions import Fraction as F

import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402

from helpers import conductor, note, smf, track, track_by_name  # noqa: E402
from test_chord_track import chord_events, chord_song, pitches_of, tag, track_names, workspace  # noqa: E402
from test_chord_track_refuses_clips import (COPY, PROG, _drag_path, clean, clip_menu_of, history,  # noqa: E402
                                            lane_pt, named, say, state, tagged, with_redo_entry)
from test_chord_track_ui import CHANGES, action, track_menu  # noqa: E402
from test_ui_assembly import _alt_drag, app, win, win_pos  # noqa: E402,F401

from midi_interchange.core import chords  # noqa: E402
from midi_interchange.core.document import (CLIP_INTO_CHORDS, CLIP_OUT_OF_CHORDS,  # noqa: E402
                                            CLIP_OVERLAPS_CHORDS, clip_overlap_problem)
from midi_interchange.core.export_smf import ExportMode, ExportOptions, build_exports, written_tracks  # noqa: E402
from midi_interchange.core.placement import Placement, plan_drop  # noqa: E402
from midi_interchange.core.ranges import Range  # noqa: E402
from midi_interchange.interchange.payload import Payload  # noqa: E402

MOVE = Qt.AltModifier
MODES = ('text', 'blocks', 'both')
RANGE_MODES = [ExportMode.REBASE, ExportMode.PRESERVE, ExportMode.SEPARATE]


def ids(w):
    return [t.name for t in w.ctl.ws.tracks]


def spans(t):
    return [(c.start, c.end) for c in t.clips]


def far_prog(w, start=40, **kw):
    """A second chord track whose clip is clear of the first one's (0 to 16)."""
    t = tagged(w, 'Prog', PROG, **kw)
    w.ctl.move_clip_live(t.clips[0].id, F(start))
    return t


def refused(w, edit, reason=CLIP_OVERLAPS_CHORDS):
    """Run an edit that must be refused: nothing changes, no undo or redo entry, and the reason is said.
    (It undoes a step first, which replaces the track objects: look tracks up again afterwards.)"""
    with_redo_entry(w)
    before, steps = state(w), history(w)
    clean(w)
    edit()
    assert state(w) == before and history(w) == steps and say(w) == reason


# -- 1. overlap is refused -------------------------------------------------------------------------------

def test_the_rule_is_for_chord_tracks_and_touching_is_not_overlapping(win):
    t, bass = tagged(win), named(win, 'Bass')                          # a clip from 0 to 16
    for span in ((0, 16), (15, 20), (4, 8), (-4, 1), (-4, 40)):
        assert clip_overlap_problem(t, [span]) == CLIP_OVERLAPS_CHORDS
        assert clip_overlap_problem(bass, [span]) is None
    assert clip_overlap_problem(t, [(16, 20), (-4, 0)]) is None
    assert clip_overlap_problem(t, [(16, 20), (15, 17)]) == CLIP_OVERLAPS_CHORDS
    assert clip_overlap_problem(t, [(0, 16)], staying=[]) is None


def test_moving_a_chord_clip_onto_another_is_refused_and_touching_is_allowed(win):
    t = tagged(win)
    dup = win.ctl.duplicate_clip(t.clips[0].id, F(20))
    refused(win, lambda: win.ctl.move_clip_live(dup, F(15)))
    win.ctl.move_clip_live(dup, F(16))
    assert spans(named(win, 'Changes')) == [(0, 16), (16, 32)]


def test_duplicate_is_refused_when_the_copy_would_land_on_the_next_clip(win):
    t = tagged(win)
    first = t.clips[0].id
    assert win.ctl.duplicate_clip(first) is not None                   # straight after it: touching
    assert spans(t) == [(0, 16), (16, 32)]
    refused(win, lambda: win.ctl.duplicate_clip(first))


def test_a_copy_to_another_chord_track_is_refused_on_top_of_a_clip_there(win):
    a = tagged(win)
    b = far_prog(win)
    refused(win, lambda: win.ctl.duplicate_clip(a.clips[0].id, F(40), b.id))       # the same extent is no exception
    refused(win, lambda: win.ctl.duplicate_clip(a.clips[0].id, F(30), b.id))
    assert win.ctl.duplicate_clip(a.clips[0].id, F(24), b.id) is not None


def test_move_clip_to_track_between_chord_tracks_is_refused_on_top_of_a_clip_there(win):
    a, b = tagged(win), tagged(win, 'Prog', PROG)
    cid = b.clips[0].id
    refused(win, lambda: win.ctl.move_clip_to_track(cid, a.id))
    win.ctl.move_clip_live(cid, F(16))
    win.ctl.move_clip_to_track(cid, a.id)
    assert spans(named(win, 'Changes')) == [(0, 16), (16, 32)] and ids(win) == ['Changes', 'Bass', 'Keys']


def test_merge_into_is_refused_if_any_clip_would_overlap(win):
    a = tagged(win)
    b = far_prog(win)
    clear = win.ctl.duplicate_clip(b.clips[0].id, F(8))                # one clear, one on top of a's clip
    refused(win, lambda: win.ctl.merge_tracks(b.id, a.id))
    win.ctl.delete_clip(clear)
    win.ctl.merge_tracks(b.id, a.id)
    assert spans(named(win, 'Changes')) == [(0, 16), (40, 56)] and ids(win) == ['Changes', 'Bass', 'Keys']
    win.ctl.undo()
    assert ids(win) == ['Changes', 'Prog', 'Bass', 'Keys']


def test_clips_moved_between_chord_tracks_keep_their_own_event_type(win):
    """D8: only the export writes markers; what is stored doesn't change."""
    from test_chord_track_ui import add_chords  # noqa: PLC0415
    a = tagged(win)
    b = add_chords(win, *PROG, name='Prog', kind='text')
    assert win.ctl.set_chord_track(b.id, True)
    win.ctl.move_clip_live(b.clips[0].id, F(16))
    win.ctl.merge_tracks(b.id, a.id)
    assert [{e.msg.type for e in c.events} for c in a.clips] == [{'marker'}, {'text'}]


def test_restore_full_clip_is_refused_over_a_neighbour(win):
    t = tagged(win)
    first = t.clips[0].id
    win.ctl.trim_clip_live(first, 'end', F(8))
    dup = win.ctl.duplicate_clip(first)                                # its visible 8 beats, at 8 to 16
    assert spans(t) == [(0, 8), (8, 16)]
    refused(win, lambda: win.ctl.restore_clip(first))
    win.ctl.restore_clip(dup)                                          # this one has room
    assert spans(named(win, 'Changes')) == [(0, 8), (8, 24)]


def test_a_split_clip_can_still_be_split_and_its_halves_not_restored_over_each_other(win):
    t = tagged(win)
    right = win.ctl.split_clip(t.clips[0].id, F(8))
    assert spans(t) == [(0, 8), (8, 16)]
    refused(win, lambda: win.ctl.restore_clip(right))


def test_butting_a_clip_up_is_refused_if_it_would_land_on_another(win):
    """Only possible where a track already held overlapping clips when it was tagged."""
    from test_chord_track_ui import add_chords  # noqa: PLC0415
    t = add_chords(win, *CHANGES)
    c = t.clips[0].id
    middle = win.ctl.duplicate_clip(c, F(8))
    win.ctl.duplicate_clip(c, F(24))
    win.ctl.set_chord_track(t.id, True)
    assert spans(t) == [(0, 16), (8, 24), (24, 40)]
    refused(win, lambda: win.ctl.snap_clip_to_previous(middle))


def test_normal_tracks_still_overlap_freely(win):
    tagged(win)
    bass = named(win, 'Bass')
    assert win.ctl.duplicate_clip(bass.clips[0].id, F(1)) is not None
    win.ctl.merge_tracks(named(win, 'Keys').id, bass.id)
    assert len(bass.clips) == 3 and bass.overlaps()


# -- dropping a file

def drop(w, t, beat, *items, name='Changes', end=16):
    w.ctl.import_payloads([Payload('d.mid', chord_song(*items, name=name, end=end))], Placement(F(beat), t.id))


def test_a_drop_that_would_overlap_is_refused_as_a_whole(win):
    t = tagged(win)
    refused(win, lambda: drop(win, t, 8, *PROG))
    drop(win, t, 16, *PROG)                                            # touching
    assert spans(named(win, 'Changes')) == [(0, 16), (16, 32)]


def test_a_refused_drop_brings_in_none_of_the_files_other_tracks(win):
    t = tagged(win)
    mixed = smf([conductor(480), track(chord_events(*PROG), 'Changes'), track(note(0, 50, 0, 480), 'Bass'),
                 track(note(0, 50, 0, 480), 'Extra')])
    refused(win, lambda: win.ctl.import_payloads([Payload('m.mid', mixed)], Placement(F(4), t.id)))
    assert len(win.ctl.ws.sources) == 3


def test_a_drop_covering_a_clip_exactly_still_replaces_it(win):
    t = tagged(win)
    old = t.clips[0].id
    drop(win, t, 0, *PROG)
    assert spans(t) == [(0, 16)] and t.clips[0].id != old
    assert [e.msg.text for e in t.clips[0].events] == ['Dm', 'G', 'C', 'Am']
    win.ctl.trim_clip_live(t.clips[0].id, 'end', F(12))                # visible edges no longer match
    refused(win, lambda: drop(win, t, 0, *PROG))


def test_two_files_dropped_together_cant_overlap_each_other(win):
    t = tagged(win)
    files = [Payload(f'{i}.mid', chord_song(*PROG, name='Changes', end=16)) for i in range(2)]
    refused(win, lambda: win.ctl.import_payloads(files, Placement(F(16), t.id)))


def test_the_drop_preview_gives_the_reason(win):
    t = tagged(win)
    tl = win.timeline
    payloads = [Payload('d.mid', chord_song(*PROG, name='Changes', end=16))]
    win._drag_payloads = payloads
    win._drag_parsed = win.ctl.parse_payloads(payloads)[0]
    vp = tl.viewport()
    win._preview_drop(win_pos(win, vp, lane_pt(win, 0, 8.0)), False)
    assert tl._drop_ind[2] == CLIP_OVERLAPS_CHORDS
    win._preview_drop(win_pos(win, vp, lane_pt(win, 0, 16.0)), False)
    assert tl._drop_ind[2].startswith('Onto “Changes”')
    assert not plan_drop(win.ctl.ws, win._drag_parsed, Placement(F(16), t.id)).refused


# -- the menus

def test_the_clip_menu_greys_out_what_would_overlap_with_the_reason(win, monkeypatch):
    a, b = tagged(win), tagged(win, 'Prog', PROG)
    menu = clip_menu_of(win, a, monkeypatch)
    assert action(menu, 'Duplicate Clip (after it)').isEnabled()
    item = action(action(menu, 'Move Clip to Track').menu(), 'Prog')
    assert not item.isEnabled() and item.toolTip() == CLIP_OVERLAPS_CHORDS
    win.ctl.move_clip_live(b.clips[0].id, F(16))
    assert action(action(clip_menu_of(win, a, monkeypatch), 'Move Clip to Track').menu(), 'Prog').isEnabled()

    win.ctl.trim_clip_live(a.clips[0].id, 'end', F(8))
    win.ctl.duplicate_clip(a.clips[0].id)
    menu = clip_menu_of(win, a, monkeypatch)                           # the first clip, with one right after it
    for text in ('Duplicate Clip (after it)', 'Restore Full Clip'):
        item = action(menu, text)
        assert not item.isEnabled() and item.toolTip() == CLIP_OVERLAPS_CHORDS, text
    assert menu.toolTipsVisible()


def test_the_merge_into_menu_greys_out_what_would_overlap_with_the_reason(win):
    a, b = tagged(win), tagged(win, 'Prog', PROG)
    item = action(action(track_menu(win, b.id), 'Merge Into').menu(), 'Changes')
    assert not item.isEnabled() and item.toolTip() == CLIP_OVERLAPS_CHORDS
    win.ctl.move_clip_live(b.clips[0].id, F(16))
    assert action(action(track_menu(win, b.id), 'Merge Into').menu(), 'Changes').isEnabled()
    assert a.is_chords


# -- dragging onto another clip

def test_a_drag_released_on_top_of_a_clip_changes_nothing_and_says_why(win):
    t = tagged(win)
    win.ctl.duplicate_clip(t.clips[0].id, F(24))                       # clips at 0-16 and 24-40
    seen = []
    win.ctl.message.connect(seen.append)
    refused(win, lambda: _drag_path(win, [lane_pt(win, 0, 1.0), lane_pt(win, 0, 5.0), lane_pt(win, 0, 12.0)]))
    assert seen.count(CLIP_OVERLAPS_CHORDS) == 1


def test_a_drag_can_pass_over_a_clip_to_the_far_side(win):
    t = tagged(win)
    cid = t.clips[0].id
    win.ctl.duplicate_clip(cid, F(20))                                 # clips at 0-16 and 20-36
    depth = clean(win)
    _drag_path(win, [lane_pt(win, 0, 1.0), lane_pt(win, 0, 3.0), lane_pt(win, 0, 12.0), lane_pt(win, 0, 37.0)])
    t = named(win, 'Changes')
    assert spans(t) == [(20, 36), (36, 52)] and t.clips[1].id == cid
    assert len(win.ctl._undo) == depth + 1 and say(win) != CLIP_OVERLAPS_CHORDS
    win.ctl.undo()
    assert spans(named(win, 'Changes')) == [(0, 16), (20, 36)]


def test_dragging_onto_a_clip_on_another_chord_track_goes_back_to_the_start(win):
    tagged(win)
    far_prog(win, 8)                                                   # lanes: Changes, Prog, Bass, Keys
    refused(win, lambda: _drag_path(win, [lane_pt(win, 0, 1.0), lane_pt(win, 1, 25.0), lane_pt(win, 1, 5.0)]))


@pytest.mark.parametrize('to', [5.0, 12.0])
def test_a_copy_drag_on_top_of_the_original_makes_no_copy(win, to):
    tagged(win)
    refused(win, lambda: _drag_path(win, [lane_pt(win, 0, 1.0), lane_pt(win, 0, 21.0), lane_pt(win, 0, to)], COPY))


def test_a_copy_drag_clear_of_the_original_copies_in_one_step(win):
    t = tagged(win)
    depth = clean(win)
    _drag_path(win, [lane_pt(win, 0, 1.0), lane_pt(win, 0, 5.0), lane_pt(win, 0, 17.0)], COPY)
    assert spans(t) == [(0, 16), (16, 32)] and len(win.ctl._undo) == depth + 1


def trim_path(win, beats, mods=MOVE):
    _drag_path(win, [lane_pt(win, 0, b) for b in beats], mods)


def test_a_trim_dragged_out_over_a_neighbour_is_refused(win):
    """Un-trimming by dragging the edge, as Restore Full Clip does it."""
    t = tagged(win)
    win.ctl.split_clip(t.clips[0].id, F(8))                            # 0-8 and 8-16, each hiding the rest
    win.ctl.move_clip_live(t.clips[1].id, F(10))                       # 0-8 and 10-18
    edge = 8 - 2 / win.timeline.ppb                                    # just inside the first clip's right edge
    refused(win, lambda: trim_path(win, [edge, 9.0, 13.0]))
    assert spans(named(win, 'Changes')) == [(0, 8), (10, 18)]
    trim_path(win, [edge, 13.0, 10.0])                                 # up to the neighbour is fine
    assert spans(named(win, 'Changes')) == [(0, 10), (10, 18)]


def test_a_refused_trim_is_back_at_its_start_while_the_drag_goes_on(win):
    t = tagged(win)
    win.ctl.split_clip(t.clips[0].id, F(8))
    win.ctl.move_clip_live(t.clips[1].id, F(10))
    vp, edge = win.timeline.viewport(), lane_pt(win, 0, 8 - 2 / win.timeline.ppb)
    QTest.mousePress(vp, Qt.LeftButton, MOVE, edge)
    QTest.mouseMove(vp, lane_pt(win, 0, 9.0))
    assert spans(t) == [(0, 9), (10, 18)]
    QTest.mouseMove(vp, lane_pt(win, 0, 13.0))
    assert spans(t) == [(0, 8), (10, 18)]
    QTest.mouseRelease(vp, Qt.LeftButton, MOVE, lane_pt(win, 0, 13.0))


# -- 3. a refused drag returns to where it began -----------------------------------------------------------

def test_a_clip_refused_after_crossing_another_lane_is_back_on_its_own_lane(win):
    tagged(win)                                                        # lanes: Changes, Bass, Keys
    keys, bass = named(win, 'Keys'), named(win, 'Bass')
    cid = keys.clips[0].id
    clean(win)
    _drag_path(win, [lane_pt(win, 2), lane_pt(win, 1, 5.0), lane_pt(win, 0, 9.0)])
    assert ids(win) == ['Changes', 'Bass', 'Keys'] and len(bass.clips) == 1
    assert [(c.id, c.start) for c in keys.clips] == [(cid, 8)]         # its own lane; the time followed
    assert say(win) == CLIP_INTO_CHORDS


def test_the_owners_case_a_marker_clip_from_below_a_normal_track(win):
    """8aa group 1: the clip used to be left on the track below the chord track."""
    from test_chord_track_ui import add_chords  # noqa: PLC0415
    tagged(win)
    loose = add_chords(win, *PROG, name='Loose')                       # lanes: Changes, Bass, Keys, Loose
    _alt_drag(win.timeline, lane_pt(win, 3), lane_pt(win, 0, 1.0), MOVE)
    assert ids(win) == ['Changes', 'Bass', 'Keys', 'Loose'] and len(loose.clips) == 1


def test_a_refused_drag_that_ends_at_its_start_leaves_no_undo_step(win):
    tagged(win)
    refused(win, lambda: _drag_path(win, [lane_pt(win, 2), lane_pt(win, 1), lane_pt(win, 0)]), CLIP_INTO_CHORDS)


def test_a_chord_clip_refused_after_crossing_another_chord_lane_is_back_on_its_own_lane(win):
    a = tagged(win)
    b = far_prog(win)                                                  # lanes: Changes, Prog, Bass, Keys
    clean(win)
    _drag_path(win, [lane_pt(win, 0), lane_pt(win, 1, 5.0), lane_pt(win, 2, 9.0)])
    assert spans(a) == [(8, 24)] and len(b.clips) == 1 and say(win) == CLIP_OUT_OF_CHORDS


def test_a_copy_refused_after_crossing_another_lane_makes_no_copy(win):
    tagged(win)
    refused(win, lambda: _drag_path(win, [lane_pt(win, 2), lane_pt(win, 1, 9.0), lane_pt(win, 0, 9.0)], COPY),
            CLIP_INTO_CHORDS)


def test_a_clip_can_go_on_to_an_allowed_lane_after_a_refusing_one(win):
    tagged(win)
    depth = clean(win)
    _drag_path(win, [lane_pt(win, 2), lane_pt(win, 1, 5.0), lane_pt(win, 0, 5.0), lane_pt(win, 1, 9.0)])
    assert ids(win) == ['Changes', 'Bass'] and [c.start for c in named(win, 'Bass').clips] == [0, 8]
    assert len(win.ctl._undo) == depth + 1


def test_undoing_in_the_middle_of_a_refused_drag_is_safe(win):
    t = tagged(win)
    win.ctl.duplicate_clip(t.clips[0].id, F(24))
    before = state(win)
    mark = win.ctl.history_mark()
    win.ctl.checkpoint()
    win.ctl.move_clip_live(t.clips[0].id, F(4))
    win.ctl.undo()
    win.ctl.abandon_gesture(mark)
    assert state(win) == before and len(win.ctl._undo) == len(mark[0])


# -- 4. a new chord track ----------------------------------------------------------------------------------

def two_clips(w, mode='blocks'):
    t = tagged(w, mode=mode)
    return t, w.ctl.duplicate_clip(t.clips[0].id, F(16))


def check_new_chord_track(w, t, cid, start, mode):
    ws = w.ctl.ws
    assert ids(w) == ['Changes', 'Changes', 'Bass', 'Keys'] and ws.tracks[0] is t   # with the chord tracks, on top
    new = ws.tracks[1]
    assert new.is_chords and new.chord_export == mode and new.auxiliary
    assert [(c.id, c.start) for c in new.clips] == [(cid, start)] and len(t.clips) == 1


@pytest.mark.parametrize('mode', MODES)
def test_dragging_a_chord_clip_below_the_last_lane_makes_a_new_chord_track(win, mode):
    t, cid = two_clips(win, mode)                                      # lanes: Changes, Bass, Keys
    depth = clean(win)
    _alt_drag(win.timeline, lane_pt(win, 0, 17.0), lane_pt(win, 3, 21.0), MOVE)
    check_new_chord_track(win, t, cid, 20, mode)
    assert len(win.ctl._undo) == depth + 1 and not say(win)
    win.ctl.undo()
    assert ids(win) == ['Changes', 'Bass', 'Keys'] and spans(win.ctl.ws.tracks[0]) == [(0, 16), (16, 32)]


def test_the_new_chord_track_stays_under_the_mouse_until_the_drag_ends(win):
    """Sorted to the top at once, the lanes would shift under the mouse and the next move would be
    refused by a normal track."""
    t, cid = two_clips(win)
    seen = []
    win.ctl.tracksChanged.connect(lambda: seen.append([x.is_chords for x in win.ctl.ws.tracks]))
    _drag_path(win, [lane_pt(win, 0, 17.0), lane_pt(win, 3, 19.0), lane_pt(win, 3, 21.0), lane_pt(win, 3, 25.0)])
    assert [True, False, False, True] in seen and seen[-1] == [True, True, False, False]
    check_new_chord_track(win, t, cid, 24, 'blocks')


def test_moving_on_from_a_new_chord_track_leaves_none_behind(win):
    t, cid = two_clips(win)
    _drag_path(win, [lane_pt(win, 0, 17.0), lane_pt(win, 3, 21.0), lane_pt(win, 0, 25.0)])
    assert ids(win) == ['Changes', 'Bass', 'Keys'] and spans(t) == [(0, 16), (24, 40)]
    clean(win)
    _drag_path(win, [lane_pt(win, 0, 25.0), lane_pt(win, 3, 25.0), lane_pt(win, 2, 29.0)])    # ends on Keys: refused
    assert ids(win) == ['Changes', 'Bass', 'Keys'] and say(win) == CLIP_OUT_OF_CHORDS


def test_copy_dragging_a_chord_clip_below_the_last_lane_copies_it_onto_a_new_chord_track(win):
    t = tagged(win, mode='both')
    _alt_drag(win.timeline, lane_pt(win, 0), lane_pt(win, 3), COPY)    # straight down: over the original's time
    assert ids(win) == ['Changes', 'Changes', 'Bass', 'Keys'] and spans(t) == [(0, 16)]
    new = win.ctl.ws.tracks[1]
    assert new.is_chords and new.chord_export == 'both' and spans(new) == [(0, 16)]


def test_a_track_s_only_chord_clip_moves_to_a_new_chord_track_and_the_old_one_goes(win):
    t = tagged(win, mode='blocks')
    _alt_drag(win.timeline, lane_pt(win, 0), lane_pt(win, 3, 5.0), MOVE)
    new = win.ctl.ws.tracks[0]
    assert ids(win) == ['Changes', 'Bass', 'Keys'] and new.id != t.id
    assert new.is_chords and new.chord_export == 'blocks' and spans(new) == [(4, 20)]


@pytest.mark.parametrize('mode', MODES)
def test_new_track_in_the_clip_menu_makes_a_new_chord_track(win, monkeypatch, mode):
    t, cid = two_clips(win, mode)
    t.clips.reverse()                                                  # the menu helper takes the first clip
    item = action(action(clip_menu_of(win, t, monkeypatch), 'Move Clip to Track').menu(), 'New Track')
    assert item.isEnabled()
    depth = clean(win)
    item.trigger()
    check_new_chord_track(win, t, cid, 16, mode)
    assert len(win.ctl._undo) == depth + 1
    win.ctl.undo()
    assert ids(win) == ['Changes', 'Bass', 'Keys']


def test_a_normal_clip_still_makes_a_normal_new_track_at_the_bottom(win):
    tagged(win)
    _alt_drag(win.timeline, lane_pt(win, 1), lane_pt(win, 3, 5.0), MOVE)
    assert ids(win) == ['Changes', 'Keys', 'Bass'] and not win.ctl.ws.tracks[2].is_chords


def test_untagging_a_new_chord_track_puts_it_with_the_normal_tracks(win):
    _t, cid = two_clips(win)
    win.ctl.move_clip_to_track(cid, None)
    new = win.ctl.ws.tracks[1]
    win.ctl.set_chord_track(new.id, False)
    assert win.ctl.ws.tracks[-1] is new and not new.is_chords


# -- 2. a left trim keeps the chord in force ----------------------------------------------------------------

C, AM, FM, G = (48, 60, 64, 67), (45, 57, 60, 64), (53, 65, 69, 72), (43, 55, 59, 62)


def names_in(mf, name='Chords'):
    """[(beat, kind, text)] of a track's marker and text events."""
    out, t = [], 0
    for m in track_by_name(mf, name):
        t += m.time
        if m.type in chords.TAGGABLE_KINDS:
            out.append((t / mf.ticks_per_beat, m.type, m.text))
    return out


def blocks_in(mf, name):
    """{(start, end): chord pitches} of a track's notes."""
    out = {}
    for s, e, p in pitches_of(mf, name):
        out.setdefault((s, e), set()).add(p)
    return {k: tuple(sorted(v)) for k, v in out.items()}


def trimmed_ws(mode, start=None, end=None, items=CHANGES):
    ws, t = workspace(*items, end=16)
    tag(ws, t, mode)
    if start is not None:
        ws.trim_clip(t.clips[0].id, 'start', F(start))
    if end is not None:
        ws.trim_clip(t.clips[0].id, 'end', F(end))
    return ws, t


def check(mf, mode, names, blocks):
    """The export holds these names and these block chords, as far as the mode writes each."""
    if mode != 'blocks':
        assert names_in(mf) == [(b, 'marker', x) for b, x in names]
    if mode != 'text':
        held = blocks_in(mf, 'Chords' if mode == 'blocks' else 'Chords (notes)')
        assert held == {k: chords.voicing(chords.parse_chord(x)) for k, x in blocks.items()}


@pytest.mark.parametrize('mode', MODES)
def test_the_chord_in_force_at_a_trimmed_left_edge_is_kept(mode):
    ws, t = trimmed_ws(mode, start=6)                                  # C 0, Am 4, F 8, G 12; trimmed inside Am
    [res] = build_exports(ws)
    check(res.midi, mode, [(6, 'Am'), (8, 'F'), (12, 'G')], {(6, 8): 'Am', (8, 12): 'F', (12, 16): 'G'})
    assert len(t.clips[0].events) == 4                                 # all still in the clip
    ws.restore_clip(t.clips[0].id)
    [res] = build_exports(ws)
    check(res.midi, mode, [(0, 'C'), (4, 'Am'), (8, 'F'), (12, 'G')],
          {(0, 4): 'C', (4, 8): 'Am', (8, 12): 'F', (12, 16): 'G'})


@pytest.mark.parametrize('mode', MODES)
def test_a_chord_exactly_at_the_trimmed_edge_is_the_only_one_there(mode):
    ws, _t = trimmed_ws(mode, start=8)
    [res] = build_exports(ws)
    check(res.midi, mode, [(8, 'F'), (12, 'G')], {(8, 12): 'F', (12, 16): 'G'})


@pytest.mark.parametrize('mode', MODES)
def test_trimming_past_the_last_chord_keeps_it(mode):
    ws, _t = trimmed_ws(mode, start=14)
    [res] = build_exports(ws)
    check(res.midi, mode, [(14, 'G')], {(14, 16): 'G'})


@pytest.mark.parametrize('mode', MODES)
def test_no_chord_in_force_at_the_edge_stays_silent_and_other_text_is_not_a_chord(mode):
    ws, _t = trimmed_ws(mode, start=5, items=((0, 'C'), (4, 'X'), (8, 'F'), (12, 'G')))
    [res] = build_exports(ws)
    check(res.midi, mode, [(5, 'X'), (8, 'F'), (12, 'G')], {(8, 12): 'F', (12, 16): 'G'})
    ws, _t = trimmed_ws(mode, start=5, items=((0, 'C'), (4, 'Verse'), (8, 'F'), (12, 'G')))
    [res] = build_exports(ws)
    check(res.midi, mode, [(5, 'C'), (8, 'F'), (12, 'G')], {(5, 8): 'C', (8, 12): 'F', (12, 16): 'G'})
    ws, _t = trimmed_ws(mode, start=1, items=((2, 'C'), (4, 'Am'), (8, 'F'), (12, 'G')))
    [res] = build_exports(ws)                                          # trimmed before the first chord
    check(res.midi, mode, [(2, 'C'), (4, 'Am'), (8, 'F'), (12, 'G')],
          {(2, 4): 'C', (4, 8): 'Am', (8, 12): 'F', (12, 16): 'G'})


@pytest.mark.parametrize('mode', MODES)
def test_a_right_trim_is_unchanged(mode):
    ws, _t = trimmed_ws(mode, end=10)
    [res] = build_exports(ws)
    check(res.midi, mode, [(0, 'C'), (4, 'Am'), (8, 'F')], {(0, 4): 'C', (4, 8): 'Am', (8, 10): 'F'})


@pytest.mark.parametrize('export_mode', RANGE_MODES)
@pytest.mark.parametrize('mode', MODES)
@pytest.mark.parametrize('lo, hi, names, blocks', [
    (4, 12, [(2, 'Am'), (4, 'F')], {(2, 4): 'Am', (4, 8): 'F'}),       # from before the trimmed edge (6)
    (7, 12, [(0, 'Am'), (1, 'F')], {(0, 1): 'Am', (1, 5): 'F'}),       # from inside the kept chord
    (6, 8, [(0, 'Am')], {(0, 2): 'Am'}),                               # only the kept chord
], ids=['before', 'inside', 'only'])
def test_a_range_export_of_a_left_trimmed_clip_keeps_the_chord(export_mode, mode, lo, hi, names, blocks):
    ws, t = trimmed_ws(mode, start=6)
    ws.ranges = [Range(F(lo), F(hi))]
    opts = ExportOptions(mode=export_mode)
    [res] = build_exports(ws, opts)
    at = lo if export_mode is ExportMode.PRESERVE else 0
    check(res.midi, mode, [(b + at, x) for b, x in names], {(a + at, b + at): x for (a, b), x in blocks.items()})
    assert written_tracks(ws, opts) == [t]


@pytest.mark.parametrize('mode', MODES)
@pytest.mark.parametrize('ranged', [False, True])
def test_the_kept_chord_is_the_trimmed_clips_own_not_the_clip_befores(mode, ranged):
    """Two clips end to end. The first one's last chord is later, in its own clip, than the second one's
    chord in force; it must not take the second one's place."""
    ws, t = trimmed_ws(mode, items=((0, 'C'), (15, 'G')))              # 0-16, G a beat before its end
    first = t.clips[0].id
    second = workspace((0, 'Am'), (12, 'F'), end=16)[1].clips[0]       # placed at 10, trimmed to start at 16
    second.source_id = t.source_id
    t.clips.append(second)
    second.offset, second.trim_start = F(10), F(6)
    assert spans(t) == [(0, 16), (16, 26)]
    if ranged:
        ws.ranges = [Range(F(16), F(26))]
        [res] = build_exports(ws, ExportOptions(mode=ExportMode.PRESERVE))
        check(res.midi, mode, [(16, 'Am'), (22, 'F')], {(16, 22): 'Am', (22, 26): 'F'})
    else:
        [res] = build_exports(ws)
        check(res.midi, mode, [(0, 'C'), (15, 'G'), (16, 'Am'), (22, 'F')],
              {(0, 15): 'C', (15, 16): 'G', (16, 22): 'Am', (22, 26): 'F'})
    assert ws.find_clip(first)


@pytest.mark.parametrize('ranged', [False, True])
def test_a_name_at_the_very_end_of_the_clip_before_doesnt_hide_the_kept_chord(ranged):
    """Files often end on their last marker, so it sits exactly where the next clip starts."""
    ws, t = trimmed_ws('text', items=((0, 'C'), (16, 'G')))
    second = workspace((0, 'Am'), (12, 'F'), end=16)[1].clips[0]
    second.source_id = t.source_id
    t.clips.append(second)
    second.offset, second.trim_start = F(10), F(6)
    if ranged:
        ws.ranges = [Range(F(16), F(26))]
    [res] = build_exports(ws, ExportOptions(mode=ExportMode.PRESERVE))
    assert [x for x in names_in(res.midi) if x[0] >= 16] == [
        (16, 'marker', 'G'), (16, 'marker', 'Am'), (22, 'marker', 'F')]


def test_a_chord_cut_by_the_trim_follows_the_partial_notes_option_as_a_note_does():
    ws, _t = trimmed_ws('blocks', start=6)
    [res] = build_exports(ws, ExportOptions(partial_notes=False))
    assert set(blocks_in(res.midi, 'Chords')) == {(8, 12), (12, 16)}


@pytest.mark.parametrize('mode', MODES)
def test_both_halves_of_a_split_export_every_chord(mode):
    ws, t = trimmed_ws(mode)
    ws.split_clip(t.clips[0].id, F(6))
    [res] = build_exports(ws)
    check(res.midi, mode, [(0, 'C'), (4, 'Am'), (6, 'Am'), (8, 'F'), (12, 'G')],
          {(0, 4): 'C', (4, 6): 'Am', (6, 8): 'Am', (8, 12): 'F', (12, 16): 'G'})


def test_the_lane_draws_the_kept_chord(win, monkeypatch):
    t = tagged(win)
    win.ctl.trim_clip_live(t.clips[0].id, 'start', F(6), True)
    drawn = []
    from midi_interchange.ui import timeline  # noqa: PLC0415
    real = timeline.chords.parse_chord
    monkeypatch.setattr(timeline.chords, 'parse_chord', lambda text: drawn.append(text) or real(text))
    win.timeline.viewport().grab()
    assert 'Am' in drawn[drawn.index('G') + 1:]                        # clip_chords reads them, then each box is drawn
    for mode in MODES:
        win.ctl.set_chord_export(t.id, mode)
        win.timeline.viewport().grab()


# -- 5. events are always written as markers -----------------------------------------------------------------

@pytest.mark.parametrize('kind', ['text', 'cue_marker', 'marker'])
@pytest.mark.parametrize('mode', ['text', 'both'])
@pytest.mark.parametrize('export_mode', [ExportMode.WHOLE, *RANGE_MODES])
def test_a_chord_tracks_events_are_written_as_markers(kind, mode, export_mode):
    ws, t = workspace(*CHANGES, (14, 'Verse'), kind=kind, end=16)
    tag(ws, t, mode)
    if export_mode is not ExportMode.WHOLE:
        ws.ranges = [Range(F(0), F(16))]
    [res] = build_exports(ws, ExportOptions(mode=export_mode))
    assert names_in(res.midi) == [(0, 'marker', 'C'), (4, 'marker', 'Am'), (8, 'marker', 'F'),
                                  (12, 'marker', 'G'), (14, 'marker', 'Verse')]
    assert track_names(res.midi) == ['Chords', 'Chords (notes)'][:1 if mode == 'text' else 2]
    assert {e.msg.type for e in t.clips[0].events} == {kind}           # the clip isn't changed


def test_the_chord_carried_into_a_range_is_a_marker_too():
    ws, t = workspace(*CHANGES, kind='text', end=16)
    tag(ws, t)
    ws.ranges = [Range(F(6), F(12))]
    [res] = build_exports(ws, ExportOptions(mode=ExportMode.REBASE))
    assert names_in(res.midi) == [(0, 'marker', 'Am'), (2, 'marker', 'F')]


def test_names_keep_their_bytes_when_written_as_markers():
    ws, t = workspace((0, 'C°'), (4, 'Dm'), kind='text', end=8)
    raw = t.clips[0].events[0].msg.text
    tag(ws, t)
    [res] = build_exports(ws)
    assert names_in(res.midi)[0] == (0, 'marker', raw)


def test_an_untagged_track_still_exports_text_as_text():
    ws, _t = workspace(*CHANGES, kind='text', end=16)
    [res] = build_exports(ws)
    assert {k for _b, k, _x in names_in(res.midi)} == {'text'}


def test_save_this_track_and_the_range_drag_out_write_markers(win):
    from test_chord_track_ui import add_chords  # noqa: PLC0415
    t = add_chords(win, *CHANGES, kind='text')
    win.ctl.set_chord_track(t.id, True)
    [res] = win.ctl.build_exports(track_ids=[t.id])
    r = win.ctl.add_range(F(0), F(16))
    [ranged], _name = win.ctl.build_range_export(r.id)
    for mf in (res.midi, ranged.midi):
        assert [k for _b, k, _x in names_in(mf, 'Changes')] == ['marker'] * 4


def test_the_first_export_choice_is_marker_events(win):
    t = tagged(win)
    sub = action(track_menu(win, t.id), 'Export Chords As').menu()
    assert [(a.text(), a.isChecked()) for a in sub.actions()] == [
        ('Marker events', True), ('Block chords (notes)', False), ('Both: events and block chords', False)]
    sub.actions()[0].trigger()
    assert t.chord_export == 'text'                                    # the stored value is the same, so old sessions load
