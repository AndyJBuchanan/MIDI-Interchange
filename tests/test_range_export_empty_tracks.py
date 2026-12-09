"""Range exports leave out tracks with nothing in the range (docs/plans/0.6.0/range-export-empty-tracks.md).

Content is notes (partial notes included), block chords and every event inside the range; state carried in
from before the range start (program, controllers, key signature) is not, and a chord track's carried chord
name is. Whole exports are unchanged. ``written_tracks`` must agree with what ``build_exports`` writes.
The window side (greyed arrow, status bar, track count) is in test_range_drag_out.py."""
from fractions import Fraction as F

import mido
import pytest

from helpers import cc, conductor, load, note, notes_of, smf, track, track_by_name
from test_chord_track import chord_events, tag, track_names

from midi_interchange.core.export_smf import ExportMode, ExportOptions, build_exports, written_tracks
from midi_interchange.core.ranges import Range

Q = 480
RANGE_MODES = [ExportMode.REBASE, ExportMode.PRESERVE, ExportMode.SEPARATE]


def pc(ch, program):
    return mido.Message("program_change", channel=ch, program=program)


def beats(*spans):
    return [(int(s * Q), m) for s, m in spans]


def ws_of(*tracks):
    return load(smf([conductor(Q)] + list(tracks)))


def export(ws, mode, *spans, **kw):
    """Range export; returns the files and checks that ``written_tracks`` names the tracks they hold."""
    ws.ranges = [Range(F(s), F(e)) for s, e in spans]
    opts = ExportOptions(mode=mode, **kw)
    files = [r.midi for r in build_exports(ws, opts)]
    in_files = {n.removesuffix(" (notes)") for mf in files for n in track_names(mf)}
    assert [t.name for t in written_tracks(ws, opts)] == [t.name for t in ws.tracks if t.name in in_files]
    return files


def pitches(mf, name):
    return [(s, e, p) for s, e, _c, p in notes_of(track_by_name(mf, name), mf.ticks_per_beat)]


def two_tracks():
    """Lead plays all through; Melody (program 5 at bar 1) plays only in beats 0-3."""
    lead = track(sum((note(0, 60 + b % 12, b * Q, Q // 2) for b in range(16)), []), "Lead")
    melody = track(beats((0, pc(1, 5))) + note(1, 72, 0, Q) + note(1, 74, 2 * Q, Q), "Melody")
    return ws_of(lead, melody)


# -- the reproduction -----------------------------------------------------------------------------------
@pytest.mark.parametrize("mode", RANGE_MODES)
def test_a_track_with_no_notes_in_the_range_is_left_out_in_every_range_mode(mode):
    ws = two_tracks()
    [mf] = export(ws, mode, (8, 12))
    assert track_names(mf) == ["Lead"]
    assert len(pitches(mf, "Lead")) == 4


@pytest.mark.parametrize("mode", RANGE_MODES)
def test_a_track_with_notes_in_the_range_still_carries_its_program(mode):
    ws = two_tracks()
    [mf] = export(ws, mode, (2, 6))
    assert track_names(mf) == ["Lead", "Melody"]
    assert [m.program for m in track_by_name(mf, "Melody") if m.type == "program_change"] == [5]


def test_carried_state_alone_is_not_content():
    ev = beats((0, pc(0, 9)), (0, cc(0, 7, 90)), (0, mido.Message("pitchwheel", channel=0, pitch=300)),
               (0, mido.MetaMessage("key_signature", key="D"))) + note(0, 60, 0, Q)
    ws = ws_of(track(ev, "State"), track(note(0, 50, 4 * Q, Q), "Other"))
    for mode in RANGE_MODES:
        [mf] = export(ws, mode, (4, 8))
        assert track_names(mf) == ["Other"], mode


@pytest.mark.parametrize("msg", [cc(0, 1, 64), mido.MetaMessage("lyrics", text="la"),
                                 mido.MetaMessage("marker", text="Verse"), mido.MetaMessage("text", text="hi"),
                                 mido.Message("pitchwheel", channel=0, pitch=100)],
                         ids=["cc", "lyric", "marker", "text", "pitchwheel"])
@pytest.mark.parametrize("mode", RANGE_MODES)
def test_an_event_of_its_own_inside_the_range_keeps_a_track(mode, msg):
    ev = beats((0, pc(0, 3)), (5, msg))
    ws = ws_of(track(ev, "Events"), track(note(0, 50, 4 * Q, Q), "Other"))
    [mf] = export(ws, mode, (4, 8))
    assert track_names(mf) == ["Events", "Other"]
    assert any(m.type == msg.type for m in track_by_name(mf, "Events"))


@pytest.mark.parametrize("mode", RANGE_MODES)
def test_a_partial_note_across_the_range_start_keeps_a_track(mode):
    ws = ws_of(track(note(0, 60, 2 * Q, 4 * Q), "Long"), track(note(0, 50, 5 * Q, Q), "Other"))
    [mf] = export(ws, mode, (4, 8))
    assert track_names(mf) == ["Long", "Other"]
    [(s, e, p)] = pitches(mf, "Long")
    assert e - s == 2 and p == 60


def test_a_partial_note_left_out_by_the_partial_notes_option_leaves_nothing():
    ws = ws_of(track(note(0, 60, 2 * Q, 4 * Q), "Long"), track(note(0, 50, 5 * Q, Q), "Other"))
    [mf] = export(ws, ExportMode.REBASE, (4, 8), partial_notes=False)
    assert track_names(mf) == ["Other"]


def test_a_note_ending_exactly_at_the_range_start_is_not_content():
    ws = ws_of(track(note(0, 60, 2 * Q, 2 * Q), "Before"), track(note(0, 50, 5 * Q, Q), "Other"))
    [mf] = export(ws, ExportMode.REBASE, (4, 8))
    assert track_names(mf) == ["Other"]


# -- several ranges -------------------------------------------------------------------------------------
def three_tracks():
    """Each has a program change at bar 1; Early plays at beat 5, Late at beat 13, Never not at all."""
    return ws_of(track(beats((0, pc(0, 1))) + note(0, 60, 5 * Q, Q), "Early"),
                 track(beats((0, pc(1, 2))) + note(1, 70, 13 * Q, Q), "Late"),
                 track(beats((0, pc(2, 3))), "Never"))


@pytest.mark.parametrize("mode", [ExportMode.REBASE, ExportMode.PRESERVE])
def test_a_track_in_two_ranges_is_written_once_with_the_notes_of_the_range_that_has_them(mode):
    ws = three_tracks()
    [mf] = export(ws, mode, (4, 8), (12, 16))
    assert track_names(mf) == ["Early", "Late"]
    early, late = (1, 5) if mode is ExportMode.REBASE else (5, 13)
    assert pitches(mf, "Early") == [(early, early + 1, 60)]
    assert pitches(mf, "Late") == [(late, late + 1, 70)]


def test_separate_files_judge_each_range_alone():
    ws = three_tracks()
    first, second = export(ws, ExportMode.SEPARATE, (4, 8), (12, 16))
    assert track_names(first) == ["Early"] and track_names(second) == ["Late"]


@pytest.mark.parametrize("mode", RANGE_MODES)
def test_a_range_with_nothing_writes_no_file(mode):
    ws = three_tracks()
    assert export(ws, mode, (16, 20)) == []
    assert written_tracks(ws, ExportOptions(mode=mode)) == []


def test_an_empty_range_beside_one_with_content_still_writes_the_other():
    ws = three_tracks()
    [mf] = export(ws, ExportMode.REBASE, (20, 24), (4, 8))
    assert track_names(mf) == ["Early"]
    assert pitches(mf, "Early") == [(5, 6, 60)]          # the empty range still takes its time first
    [mf] = export(ws, ExportMode.PRESERVE, (20, 24), (4, 8))
    assert track_names(mf) == ["Early"] and pitches(mf, "Early") == [(5, 6, 60)]
    files = export(ws, ExportMode.SEPARATE, (20, 24), (4, 8))
    assert [track_names(mf) for mf in files] == [["Early"]]


def test_trimmed_separate_range_with_nothing_writes_no_file():
    ws = three_tracks()
    files = export(ws, ExportMode.SEPARATE, (4, 8), (20, 24), trim=True)
    assert [track_names(mf) for mf in files] == [["Early"]]


def test_an_excluded_track_is_still_left_out_and_order_is_kept():
    ws = three_tracks()
    ws.ranges = [Range(F(4), F(16))]
    ws.ranges[0].excluded = {ws.tracks[0].id}
    [mf] = [r.midi for r in build_exports(ws, ExportOptions(mode=ExportMode.REBASE))]
    assert track_names(mf) == ["Late"]


# -- whole exports are unchanged ------------------------------------------------------------------------
def test_whole_export_still_writes_every_track_even_an_all_muted_one():
    ws = three_tracks()
    ws.tracks[1].clips[0].muted = True
    ws.ranges = [Range(F(0), F(4))]
    for opts in (ExportOptions(mode=ExportMode.WHOLE), ExportOptions(mode=ExportMode.WHOLE, trim=True)):
        [res] = build_exports(ws, opts)
        assert track_names(res.midi) == ["Early", "Late", "Never"]
        assert [t.name for t in written_tracks(ws, opts)] == ["Early", "Late", "Never"]


def test_ranges_with_whole_mode_and_no_ranges_in_a_range_mode_are_whole_exports():
    ws = three_tracks()
    ws.ranges = []
    [res] = build_exports(ws, ExportOptions(mode=ExportMode.REBASE))
    assert track_names(res.midi) == ["Early", "Late", "Never"]


# -- chord tracks ---------------------------------------------------------------------------------------
def chord_ws(*items):
    """A chord track (markers) and a Lead that plays all 16 beats."""
    lead = track(sum((note(0, 80, b * Q, Q // 2) for b in range(16)), []), "Lead")
    chords_trk = track(chord_events(*items), "Chords")
    chords_trk[-1] = mido.MetaMessage("end_of_track", time=16 * Q - sum(m.time for m in chords_trk[:-1]))
    ws = ws_of(chords_trk, lead)
    return ws, ws.tracks[0]


@pytest.mark.parametrize("mode", RANGE_MODES)
def test_block_mode_with_no_chord_sounding_in_the_range_is_left_out(mode):
    ws, t = chord_ws((0, "C"), (4, "X"), (12, "G"))
    tag(ws, t, "blocks")
    [mf] = export(ws, mode, (5, 11))
    assert track_names(mf) == ["Lead"]
    [mf] = export(ws, mode, (2, 6))
    assert track_names(mf) == ["Chords", "Lead"]


@pytest.mark.parametrize("mode", RANGE_MODES)
def test_text_mode_with_a_carried_chord_is_kept(mode):
    ws, t = chord_ws((0, "C"), (8, "G"))
    tag(ws, t, "text")
    [mf] = export(ws, mode, (2, 6))                      # no chord name of its own in the range
    assert track_names(mf) == ["Chords", "Lead"]
    assert [m.text for m in track_by_name(mf, "Chords") if m.type == "marker"] == ["C"]


def test_text_mode_before_the_first_chord_has_nothing_and_is_left_out():
    ws, t = chord_ws((8, "C"), (12, "G"))
    tag(ws, t, "text")
    [mf] = export(ws, ExportMode.REBASE, (0, 6))
    assert track_names(mf) == ["Lead"]


def test_an_untagged_marker_track_carries_nothing_and_is_left_out():
    ws, _t = chord_ws((0, "C"), (8, "G"))
    [mf] = export(ws, ExportMode.REBASE, (2, 6))
    assert track_names(mf) == ["Lead"]


@pytest.mark.parametrize("mode", RANGE_MODES)
def test_both_mode_judges_the_events_and_the_notes_twin_each_alone(mode):
    ws, t = chord_ws((0, "C"), (4, "X"), (12, "G"))
    tag(ws, t, "both")
    [mf] = export(ws, mode, (5, 11))                     # the carried X is written; it sounds nothing
    assert track_names(mf) == ["Chords", "Lead"]
    assert [m.text for m in track_by_name(mf, "Chords") if m.type == "marker"] == ["X"]
    [mf] = export(ws, mode, (2, 6))
    assert track_names(mf) == ["Chords", "Chords (notes)", "Lead"]
    ws2, t2 = chord_ws((8, "C"), (12, "G"))
    tag(ws2, t2, "both")
    [mf] = export(ws2, mode, (0, 6))                     # before the first chord: neither
    assert track_names(mf) == ["Lead"]


def test_a_range_with_only_an_empty_chord_track_writes_no_file():
    ws, t = chord_ws((8, "C"))
    ws.remove_track(ws.tracks[1].id)
    tag(ws, t, "blocks")
    for mode in RANGE_MODES:
        assert export(ws, mode, (0, 6)) == [], mode
