"""Range export, boundary handling, modes, trim, track selection."""
import os
from fractions import Fraction as F

import mido
import pytest

from midi_interchange.core.export_smf import ExportMode, ExportOptions, build_exports, choose_ppq, export_paths, \
    has_own_events, save_exports
from midi_interchange.core.ranges import Range, merge_ranges

from helpers import abs_events, cc, conductor, load, note, notes_of, on, off, smf, track, track_by_name

PPQ = 480
Q = PPQ  # one quarter in ticks


def export(ws, mode, ranges, **kw):
    res = build_exports(ws, ExportOptions(mode=mode, ranges=ranges, **kw))
    return [r.midi for r in res]


def basic_ws():
    ev = []
    ev += note(0, 60, 0, Q)              # [0,1)
    ev += note(0, 62, 3 * Q, 3 * Q)      # [3,6) crosses start of [4,8)
    ev += note(0, 64, 5 * Q, Q)          # [5,6) inside
    ev += note(0, 65, 7 * Q, 2 * Q)      # [7,9) crosses end
    ev += note(0, 67, 2 * Q, 10 * Q)     # [2,12) crosses both
    return load(smf([conductor(PPQ), track(ev, "Keys")]))


def test_boundary_clipping_preserve():
    ws = basic_ws()
    mf, = export(ws, ExportMode.PRESERVE, [Range(F(4), F(8))])
    notes = notes_of(track_by_name(mf, "Keys"), mf.ticks_per_beat)
    assert notes == [
        (F(4), F(6), 0, 62),
        (F(4), F(8), 0, 67),
        (F(5), F(6), 0, 64),
        (F(7), F(8), 0, 65),
    ]


def test_boundary_clipping_rebase():
    ws = basic_ws()
    mf, = export(ws, ExportMode.REBASE, [Range(F(4), F(8))])
    notes = notes_of(track_by_name(mf, "Keys"), mf.ticks_per_beat)
    assert notes == [(F(0), F(2), 0, 62), (F(0), F(4), 0, 67), (F(1), F(2), 0, 64), (F(3), F(4), 0, 65)]
    eot = abs_events(track_by_name(mf, "Keys"), mf.ticks_per_beat)[-1]
    assert eot[1].type == "end_of_track" and eot[0] == F(4)  # loop length preserved


def test_partial_notes_can_be_excluded():
    ws = basic_ws()
    mf, = export(ws, ExportMode.REBASE, [Range(F(4), F(8))], partial_notes=False)
    notes = notes_of(track_by_name(mf, "Keys"), mf.ticks_per_beat)
    assert [n[3] for n in notes] == [64, 65]


def test_overlapping_same_pitch_fifo_no_stuck_notes():
    ev = [(0, on(0, 60)), (Q, on(0, 60)), (2 * Q, off(0, 60)), (3 * Q, off(0, 60))]
    ws = load(smf([track(ev, "Ov")]))
    mf, = export(ws, ExportMode.REBASE, [Range(F(1, 2), F(5, 2))])
    notes = notes_of(track_by_name(mf, "Ov"), mf.ticks_per_beat)
    assert notes == [(F(0), F(3, 2), 0, 60), (F(1, 2), F(2), 0, 60)]


def test_unterminated_note_closed_at_clip_end_or_range_end():
    ev = [(0, on(0, 50))] + note(0, 52, Q, Q)  # source track ends at beat 2
    ws = load(smf([track(ev, "Hang")]))
    mf, = export(ws, ExportMode.REBASE, [Range(F(0), F(4))])
    assert (F(0), F(2), 0, 50) in notes_of(track_by_name(mf, "Hang"), mf.ticks_per_beat)
    mf, = export(ws, ExportMode.REBASE, [Range(F(0), F(1))])
    assert (F(0), F(1), 0, 50) in notes_of(track_by_name(mf, "Hang"), mf.ticks_per_beat)


def test_controller_state_carried_in_original_order():
    ev = [(0, cc(0, 0, 1)), (1, cc(0, 32, 2)), (2, mido.Message("program_change", channel=0, program=10)),
          (Q, cc(0, 7, 90)), (2 * Q, cc(0, 7, 70)), (2 * Q, cc(0, 64, 127)),
          (2 * Q, mido.Message("pitchwheel", channel=0, pitch=500)),
          (2 * Q, cc(0, 123, 0)),  # all notes off: must NOT be carried
          (Q, mido.MetaMessage("key_signature", key="D"))]
    ev += note(0, 60, 5 * Q, Q)
    ws = load(smf([track(ev, "St")]))
    mf, = export(ws, ExportMode.REBASE, [Range(F(4), F(8))])
    evs = [(t, m) for t, m in abs_events(track_by_name(mf, "St"), mf.ticks_per_beat)
           if m.type not in ("track_name", "end_of_track")]
    at0 = [m for t, m in evs if t == 0]
    kinds = [(m.type, getattr(m, "control", None)) for m in at0]
    assert kinds == [("control_change", 0), ("control_change", 32), ("program_change", None),
                     ("key_signature", None), ("control_change", 7), ("control_change", 64),
                     ("pitchwheel", None)]
    assert [m.value for m in at0 if m.type == "control_change" and m.control == 7] == [70]
    assert not any(m.type == "control_change" and m.control == 123 for _, m in evs)


def test_tempo_and_timesig_state_at_range_start():
    cond = conductor(PPQ, tempos=((0, 100.0), (6 * Q, 140.0)), sigs=((0, 4, 4), (4 * Q, 3, 4)))
    ws = load(smf([cond, track(note(0, 60, 0, 12 * Q), "N")]))
    mf, = export(ws, ExportMode.REBASE, [Range(F(5), F(9))])
    c = abs_events(mf.tracks[0], mf.ticks_per_beat)
    tempos = [(t, round(mido.tempo2bpm(m.tempo))) for t, m in c if m.type == "set_tempo"]
    sigs = [(t, m.numerator, m.denominator) for t, m in c if m.type == "time_signature"]
    assert tempos == [(F(0), 100), (F(1), 140)]
    assert sigs == [(F(0), 3, 4)]


def test_lyrics_and_meta_in_range_only():
    lyr = [(i * Q, mido.MetaMessage("lyrics", text=w)) for i, w in enumerate("a b c d e f".split())]
    lyr += [(2 * Q, mido.Message("sysex", data=[1, 2])), (3 * Q, mido.UnknownMetaMessage(type_byte=0x60, data=(9,)))]
    ws = load(smf([track(lyr, "Lyr")]))
    mf, = export(ws, ExportMode.REBASE, [Range(F(2), F(4))])
    evs = abs_events(track_by_name(mf, "Lyr"), mf.ticks_per_beat)
    assert [(t, m.text) for t, m in evs if m.type == "lyrics"] == [(F(0), "c"), (F(1), "d")]
    assert any(m.type == "sysex" and t == 0 for t, m in evs)
    assert any(isinstance(m, mido.UnknownMetaMessage) and t == 1 for t, m in evs)


def test_half_open_boundary():
    ev = note(0, 60, 4 * Q, Q) + note(0, 61, 3 * Q, Q)  # one starts at end of range, one ends at start
    ws = load(smf([track(ev, "H")]))
    mf, = export(ws, ExportMode.PRESERVE, [Range(F(0), F(4))])
    notes = notes_of(track_by_name(mf, "H"), mf.ticks_per_beat)
    assert notes == [(F(3), F(4), 0, 61)]


def test_multiple_disjoint_ranges_preserve_and_merge():
    ws = basic_ws()
    assert merge_ranges([Range(F(4), F(6)), Range(F(0), F(1)), Range(F(6), F(8))]) == [(0, 1), (4, 8)]
    mf, = export(ws, ExportMode.PRESERVE, [Range(F(0), F(1)), Range(F(10), F(11))])
    notes = notes_of(track_by_name(mf, "Keys"), mf.ticks_per_beat)
    assert notes == [(F(0), F(1), 0, 60), (F(10), F(11), 0, 67)]


def test_concatenate_in_user_order():
    ev = note(0, 60, 0, Q) + note(0, 70, 8 * Q, Q)
    ws = load(smf([track(ev, "C")]))
    mf, = export(ws, ExportMode.REBASE, [Range(F(8), F(12)), Range(F(0), F(2))])
    notes = notes_of(track_by_name(mf, "C"), mf.ticks_per_beat)
    assert notes == [(F(0), F(1), 0, 70), (F(4), F(5), 0, 60)]
    assert abs_events(track_by_name(mf, "C"), mf.ticks_per_beat)[-1][0] == F(6)


def test_concatenation_boundary_note_off_before_next_on():
    # Note sustained to end of range 1; same pitch starts at start of range 2.
    ev = note(0, 60, 0, 8 * Q) + note(0, 60, 16 * Q, Q)
    ws = load(smf([track(ev, "B")]))
    mf, = export(ws, ExportMode.REBASE, [Range(F(0), F(4)), Range(F(16), F(17))])
    notes = notes_of(track_by_name(mf, "B"), mf.ticks_per_beat)
    assert notes == [(F(0), F(4), 0, 60), (F(4), F(5), 0, 60)]


def test_separate_files(tmp_path):
    ws = basic_ws()
    res = build_exports(ws, ExportOptions(mode=ExportMode.SEPARATE,
                                          ranges=[Range(F(0), F(2), "Intro"), Range(F(4), F(8))]))
    assert [r.label for r in res] == ["Intro", "Range 2"]
    paths = save_exports(res, str(tmp_path / "out.mid"))
    assert [os.path.basename(p) for p in paths] == ["out - Intro.mid", "out - Range 2.mid"]
    mf = mido.MidiFile(paths[1])
    assert notes_of(track_by_name(mf, "Keys"), mf.ticks_per_beat)[0] == (F(0), F(2), 0, 62)


def test_track_selection_and_disabled_tracks():
    ws = load(smf([track(note(0, 60, 0, Q), "A"), track(note(1, 60, 0, Q), "B"), track(note(2, 60, 0, Q), "C")]))
    ws.tracks[1].muted = True
    mf = build_exports(ws)[0].midi
    names = [m.name for t in mf.tracks for m in t if m.type == "track_name"]
    assert names == ["A", "C"]
    mf = build_exports(ws, ExportOptions(track_ids=[ws.tracks[1].id]))[0].midi
    assert [m.name for t in mf.tracks for m in t if m.type == "track_name"] == ["B"]
    assert ws.tracks[1].muted is True  # individual export does not change state


def test_renamed_and_reordered_tracks():
    ws = load(smf([track(note(0, 60, 0, Q), "A"), track(note(1, 60, 0, Q), "B")]))
    ws.tracks[0].name = "Lead"
    ws.move_track(ws.tracks[1].id, 0)
    mf = build_exports(ws)[0].midi
    assert [m.name for t in mf.tracks for m in t if m.type == "track_name"] == ["B", "Lead"]


def test_whole_trim_keeps_alignment():
    ws = load(smf([conductor(PPQ, tempos=((0, 100.0), (4 * Q, 130.0))),
                   track(note(0, 60, 8 * Q, Q), "A"), track(note(1, 40, 10 * Q, 2 * Q), "B")]))
    mf, = export(ws, ExportMode.WHOLE, [], trim=True)
    a = notes_of(track_by_name(mf, "A"), mf.ticks_per_beat)
    b = notes_of(track_by_name(mf, "B"), mf.ticks_per_beat)
    assert a == [(F(0), F(1), 0, 60)] and b == [(F(2), F(4), 1, 40)]
    tempos = [(t, round(mido.tempo2bpm(m.tempo))) for t, m in abs_events(mf.tracks[0], mf.ticks_per_beat)
              if m.type == "set_tempo"]
    assert tempos == [(F(0), 130)]
    assert abs_events(track_by_name(mf, "A"), mf.ticks_per_beat)[-1][0] == F(4)  # trailing trimmed


def test_trim_within_ranges():
    ws = load(smf([track(note(0, 60, 9 * Q, Q), "A")]))
    mf, = export(ws, ExportMode.REBASE, [Range(F(8), F(16))], trim=True)
    assert notes_of(track_by_name(mf, "A"), mf.ticks_per_beat) == [(F(0), F(1), 0, 60)]


def test_clip_offset_applied():
    ws = load(smf([track(note(0, 60, 0, Q), "A")]))
    ws.tracks[0].clips[0].offset = F(4)
    mf = build_exports(ws)[0].midi
    assert notes_of(track_by_name(mf, "A"), mf.ticks_per_beat) == [(F(4), F(5), 0, 60)]
    mf, = export(ws, ExportMode.REBASE, [Range(F(4), F(8))])
    assert notes_of(track_by_name(mf, "A"), mf.ticks_per_beat) == [(F(0), F(1), 0, 60)]


def test_unsnapped_range_increases_ppq_exactly():
    ws = load(smf([track(note(0, 60, 0, 4 * Q), "A")], ppq=96))
    mf, = export(ws, ExportMode.PRESERVE, [Range(F(1, 7), F(2))])
    assert mf.ticks_per_beat % 7 == 0
    assert notes_of(track_by_name(mf, "A"), mf.ticks_per_beat)[0][:2] == (F(1, 7), F(2))


def test_choose_ppq_fallback():
    assert choose_ppq([480], [F(1, 7919)]) == 480
    assert choose_ppq([96, 120], []) == 480


def test_no_ranges_falls_back_to_whole():
    ws = basic_ws()
    mf, = export(ws, ExportMode.REBASE, [])
    assert len(notes_of(track_by_name(mf, "Keys"), mf.ticks_per_beat)) == 5


# -- Trim: ranges without notes or lyrics, and the last lyric ------------------------
def lyric(beat, text):
    return (int(beat * Q), mido.MetaMessage("lyrics", text=text))


def lyrics_of(mf, name):
    return [(t, m.text) for t, m in abs_events(track_by_name(mf, name), mf.ticks_per_beat) if m.type == "lyrics"]


def end_of(mf):
    return max(abs_events(t, mf.ticks_per_beat)[-1][0] for t in mf.tracks)


RANGES = [Range(F(0), F(4), "Notes"), Range(F(4), F(8), "Other")]


@pytest.mark.parametrize("msg", [cc(0, 7, 90), mido.MetaMessage("marker", text="m")], ids=["controllers", "markers"])
def test_trim_keeps_a_range_without_notes_or_lyrics_at_full_length(msg):
    ws = load(smf([track(note(0, 60, Q, Q) + [(5 * Q, msg)], "A")]))
    joined, = export(ws, ExportMode.REBASE, RANGES, trim=True)
    assert end_of(joined) == 5 and notes_of(joined.tracks[1], joined.ticks_per_beat) == [(F(0), F(1), 0, 60)]
    assert (F(2), msg.type) in [(t, m.type) for t, m in abs_events(joined.tracks[1], joined.ticks_per_beat)]
    placed, = export(ws, ExportMode.PRESERVE, RANGES, trim=True)
    assert end_of(placed) == 8
    first, second = export(ws, ExportMode.SEPARATE, RANGES, trim=True)
    assert (end_of(first), end_of(second)) == (1, 4)
    alone = load(smf([track([(5 * Q, msg), (6 * Q, msg)], "A")]))
    whole, = export(alone, ExportMode.WHOLE, [], trim=True)
    assert end_of(whole) == 6


def test_trim_removes_a_range_with_nothing_of_its_own():
    """Settings carried in from before the range are not its own."""
    ws = load(smf([track([(0, cc(0, 7, 90))] + note(0, 60, Q, Q), "A")]))
    joined, = export(ws, ExportMode.REBASE, RANGES, trim=True)
    placed, = export(ws, ExportMode.PRESERVE, RANGES, trim=True)
    assert end_of(joined) == 1 and end_of(placed) == 2
    assert [end_of(m) for m in export(ws, ExportMode.SEPARATE, RANGES, trim=True)] == [1]       # no file for "Other"


@pytest.mark.parametrize("words", [[(2, "one")], [(2, "one"), (3, "two")]], ids=["one", "two"])
def test_trim_keeps_the_last_lyric(words):
    ws = load(smf([track([lyric(*w) for w in words] + [(10 * Q, cc(0, 7, 1))], "L")]))
    want = [(F(b - 2), x) for b, x in words]
    r = [Range(F(0), F(4))]
    for mode, at in ((ExportMode.WHOLE, 0), (ExportMode.REBASE, 0), (ExportMode.SEPARATE, 0), (ExportMode.PRESERVE, 2)):
        mf, = export(ws, mode, r, trim=True)
        assert lyrics_of(mf, "L") == [(t + at, x) for t, x in want], mode
        assert end_of(mf) == want[-1][0] + at, mode


def test_trim_keeps_lyrics_where_each_joined_range_ends():
    ws = load(smf([track([lyric(1, "a"), lyric(2, "b"), lyric(5, "c")], "L"), track(note(0, 60, Q, Q), "N")]))
    mf, = export(ws, ExportMode.REBASE, RANGES, trim=True)         # "b" where a note ends; "c" alone in its range
    assert lyrics_of(mf, "L") == [(F(0), "a"), (F(1), "b"), (F(1), "c")] and end_of(mf) == 1


@pytest.mark.parametrize("mode", [ExportMode.REBASE, ExportMode.SEPARATE, ExportMode.PRESERVE])
def test_a_lyric_at_the_ranges_own_end_stays_out(mode):
    ws = load(smf([track(note(0, 60, 0, 6 * Q) + [lyric(1, "in"), lyric(4, "out")], "A")]))
    for trim in (False, True):
        mf, = export(ws, mode, [Range(F(0), F(4))], trim=trim)      # the note runs to the range's end
        assert lyrics_of(mf, "A") == [(F(1), "in")] and end_of(mf) == 4


def test_a_lyric_hidden_at_a_clips_trimmed_end_stays_hidden():
    ws = load(smf([track([lyric(0, "a"), lyric(2, "hidden"), lyric(4, "z")], "L"),
                   track([lyric(0, "x"), lyric(2, "end")], "M")]))
    ws.tracks[0].clips[0].trim_end = F(2)
    mf, = export(ws, ExportMode.WHOLE, [], trim=True)
    assert lyrics_of(mf, "L") == [(F(0), "a")] and lyrics_of(mf, "M") == [(F(0), "x"), (F(2), "end")]


def trimmed_clip(trim, *, extra=()):
    """An 8-beat note from beat 0 (and ``extra``) in a clip showing only ``trim``; another track plays throughout."""
    ws = load(smf([track(note(0, 60, 0, 8 * Q) + list(extra), "Cut"), track(note(1, 40, 0, 12 * Q), "Other")]))
    clip = ws.tracks[0].clips[0]
    clip.trim_start, clip.trim_end = (F(x) for x in trim)
    return ws


def add_marker(ws, beat):
    """A second clip on the first track, holding one marker, so that the track is written there."""
    extra = load(smf([track([(0, mido.MetaMessage("marker", text="here"))], "x")]))
    clip = extra.tracks[0].clips[0]
    clip.offset, clip.source_id = F(beat), ws.sources[0].id
    ws.tracks[0].clips.append(clip)


@pytest.mark.parametrize("trim", [False, True])
@pytest.mark.parametrize("mode", [ExportMode.REBASE, ExportMode.PRESERVE, ExportMode.SEPARATE])
@pytest.mark.parametrize("shown, span", [((0, 2), (4, 6)), ((0, 4), (4, 6)), ((6, 8), (2, 4)), ((4, 8), (2, 4))],
                         ids=["end cut", "end cut at the range", "start cut", "start cut at the range"])
def test_a_note_hidden_by_a_clips_trim_is_not_in_a_range_beyond_it(mode, trim, shown, span):
    """It used to leave a note-on with no note-off after it, which hangs in a DAW."""
    ws = trimmed_clip(shown)
    mf, = export(ws, mode, [Range(*map(F, span))], trim=trim)
    assert [t.name for t in mf.tracks[1:]] == ["Other"]             # nothing there, so the track is left out
    add_marker(ws, span[0] + 1)
    mf, = export(ws, mode, [Range(*map(F, span))], trim=trim)
    assert not [m for m in track_by_name(mf, "Cut") if m.type in ("note_on", "note_off")]
    at = span[0] if mode is ExportMode.PRESERVE else 0
    assert notes_of(track_by_name(mf, "Other"), mf.ticks_per_beat) == [(F(at), F(at + 2), 1, 40)]
    assert end_of(mf) == at + 2


@pytest.mark.parametrize("shown, span", [((0, 2), (4, 6)), ((6, 8), (2, 4))], ids=["end cut", "start cut"])
def test_trim_does_not_count_a_note_hidden_by_a_clips_trim(shown, span):
    ws = trimmed_clip(shown)
    del ws.tracks[1]
    hidden, seen = Range(*map(F, span)), Range(F(shown[0]), F(shown[1]))
    joined, = export(ws, ExportMode.REBASE, [seen, hidden, seen], trim=True)
    assert notes_of(track_by_name(joined, "Cut"), joined.ticks_per_beat) == [(F(0), F(2), 0, 60), (F(2), F(4), 0, 60)]
    assert end_of(joined) == 4
    placed, = export(ws, ExportMode.PRESERVE, [seen, hidden], trim=True)
    assert notes_of(track_by_name(placed, "Cut"), placed.ticks_per_beat) == [(F(shown[0]), F(shown[1]), 0, 60)]
    assert end_of(placed) == shown[1]


@pytest.mark.parametrize("mode", [ExportMode.REBASE, ExportMode.PRESERVE, ExportMode.SEPARATE])
def test_settings_from_a_shortened_clip_still_reach_a_later_range(mode):
    ws = trimmed_clip((0, 2), extra=[(0, mido.Message("program_change", channel=0, program=5)), (Q, cc(0, 7, 90)),
                                     (3 * Q, cc(0, 7, 10))])         # the last is past the trim: hidden
    mf, = export(ws, mode, [Range(F(4), F(6))])
    assert [t.name for t in mf.tracks[1:]] == ["Other"]             # settings from before don't keep a track
    add_marker(ws, 5)
    mf, = export(ws, mode, [Range(F(4), F(6))])
    got = [(t, m.type, getattr(m, "program", None) or getattr(m, "value", None))
           for t, m in abs_events(track_by_name(mf, "Cut"), mf.ticks_per_beat) if not m.is_meta]
    at = F(4 if mode is ExportMode.PRESERVE else 0)
    assert got == [(at, "program_change", 5), (at, "control_change", 90)]


def test_has_own_events_agrees_with_what_an_export_holds():
    """The quick check against the real cutting, for notes held in, clip trims and stray releases."""
    from midi_interchange.core.export_smf import _extract, _Segment
    import random
    rnd, seen = random.Random(7), set()
    for _ in range(1500):
        ev = []
        for _ in range(rnd.randint(1, 4)):
            t = rnd.randint(0, 8) * Q
            ev += rnd.choice([note(0, 60, t, rnd.randint(0, 4) * Q), [(t, cc(0, 7, 1))], [(t, on(0, 60))],
                              [(t, off(0, 60))], [(t, mido.MetaMessage("text", text="x"))]])
        ws = load(smf([track(ev + [(9 * Q, off(0, 1))], "A")]))
        tr = ws.tracks[0]
        clip = tr.clips[0]
        a, b = sorted(rnd.sample(range(10), 2))
        if rnd.random() < .6:
            clip.trim_start, clip.trim_end = F(a), F(b)
        clip.offset = F(rnd.randint(-2, 3))
        s = F(rnd.randint(0, 8))
        e = s + rnd.randint(1, 5)
        # not the settings from before, nor one exactly at the range's start
        for partial in (False, True):
            want = any(i.key[1] != 0 and not (i.time == 0 and i.msg.type == "control_change")
                       for i in _extract(tr, _Segment(s, e, F(0)), 0, partial))
            assert has_own_events(tr, s, e, partial_notes=partial) is want
        seen.add(want)
        clip.muted = True
        assert not has_own_events(tr, s, e) and not has_own_events(tr)
    assert seen == {True, False}


def test_separate_files_whose_names_differ_only_in_capitals_are_two_files(tmp_path):
    ws = basic_ws()
    res = build_exports(ws, ExportOptions(mode=ExportMode.SEPARATE, ranges=[
        Range(F(0), F(2), "Verse"), Range(F(4), F(8), "verse"), Range(F(0), F(1), "A/B 1.5")]))
    for label_only, want in ((False, ["out - Verse.mid", "out - verse (2).mid", "out - A_B 1.5.mid"]),
                             (True, ["Verse.mid", "verse (2).mid", "A_B 1_5.mid"])):
        folder = tmp_path / str(label_only)
        folder.mkdir()
        path = str(folder / "out.mid")
        planned = export_paths(res, path, label_only)
        assert [os.path.basename(p) for p in planned] == want and not os.listdir(folder)
        assert save_exports(res, path, label_only) == planned
        assert sorted(os.listdir(folder)) == sorted(want)
