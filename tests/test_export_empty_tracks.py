"""Exports leave out tracks with nothing of their own, muted clips, and files with no tracks.

The rule itself is at the top of core/export_smf.py. The first half tests it on files; the second half tests
each way out of the app, its counts and its names, with the native drag and the save dialog stubbed. The
shared window holds Bass (pitches 40-43) and Keys (70-73): one note on each of beats 0-3, half a beat long.
"""
from __future__ import annotations

import os
import random
from dataclasses import replace
from fractions import Fraction as F
from pathlib import Path

import mido
import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication  # noqa: E402

from helpers import abs_events, cc, conductor, load, note, notes_of, on, smf, track, track_by_name  # noqa: E402
from test_chord_export import chord_ws, named  # noqa: E402
from test_mirror_mode import mid, mirrored  # noqa: E402,F401
from test_range_drag_out import Drags, add, drag_arrow, drags, hover, prepare  # noqa: E402,F401
from test_track_drag_out import EMPTY, NOT_IN_RANGES, Saves, drag, handle, load_track, saves, status  # noqa: E402,F401
from test_ui_assembly import app, win  # noqa: E402,F401

from midi_interchange.core import export_smf  # noqa: E402
from midi_interchange.core.chords import EXPORTS  # noqa: E402
from midi_interchange.core.document import Clip  # noqa: E402
from midi_interchange.core.events import Event, held_lyric, is_note_off, is_note_on  # noqa: E402
from midi_interchange.core.export_smf import ExportMode, ExportOptions, build_exports, planned_files  # noqa: E402
from midi_interchange.core.ranges import Range  # noqa: E402
from midi_interchange.interchange.payload import Payload  # noqa: E402

Q = 480
RANGED = [ExportMode.REBASE, ExportMode.PRESERVE, ExportMode.SEPARATE]
TEXT = mido.MetaMessage("text", text="x")
MARKER = mido.MetaMessage("marker", text="m")
SETTINGS = [mido.Message("program_change", channel=0, program=5), cc(0, 7, 90), cc(0, 64, 127),
            mido.Message("pitchwheel", channel=0, pitch=100), mido.Message("aftertouch", channel=0, value=9),
            mido.MetaMessage("key_signature", key="G")]
OWN = [MARKER, TEXT, mido.MetaMessage("lyrics", text="la"), mido.Message("sysex", data=(1, 2)),
       mido.Message("polytouch", channel=0, note=60, value=5), cc(0, 123, 0)]

INSTRUMENT = mido.MetaMessage("instrument_name", name="Piano")
PORT = mido.MetaMessage("midi_port", port=1)
LABELS = [[INSTRUMENT], [PORT], [INSTRUMENT, PORT]]
REASON_MIDI = Path(__file__).parents[1] / "samples" / "reason-check" / "SelfDef000(14).mid"


def ws_of(**tracks):
    """Tracks by name, each a list of (tick, message); Bass sounds on beats 0-7."""
    bass = [e for b in range(8) for e in note(1, 40, b * Q, Q // 2)]
    return load(smf([conductor(Q), track(bass, "Bass"), *(track(ev, name) for name, ev in tracks.items())]))


def export(ws, mode, *ranges, **kw):
    rs = [Range(F(a), F(b), *rest) for a, b, *rest in ranges]
    return [r.midi for r in build_exports(ws, ExportOptions(mode=mode, ranges=rs, **kw))]


def names(mf):
    return [t.name for t in mf.tracks[1:]]


def end_of(mf):
    return max(abs_events(t, mf.ticks_per_beat)[-1][0] for t in mf.tracks)


def clip_of(ws, name, i=0):
    return next(t for t in ws.tracks if t.name == name).clips[i]


def add_clip(ws, name, events, at, length, muted=False, source_id=None):
    """A second clip on a track, holding (tick, message) events."""
    clip = load(smf([track([*events, (length * Q, TEXT)], "x")])).tracks[0].clips[0]
    clip = Clip(id=f"extra-{at}", events=[e for e in clip.events if e.time < length], length=F(length), offset=F(at),
                muted=muted, source_id=source_id or ws.sources[0].id)
    next(t for t in ws.tracks if t.name == name).clips.append(clip)
    return clip


# -- ranges ----------------------------------------------------------------------------------------
@pytest.mark.parametrize("trim", [False, True])
@pytest.mark.parametrize("mode", RANGED)
def test_a_track_with_nothing_in_the_ranges_is_left_out(mode, trim):
    ws = ws_of(Later=[(0, SETTINGS[0]), *note(0, 60, 12 * Q, Q)], Plays=note(0, 62, 5 * Q, Q))
    mf, = export(ws, mode, (4, 8), trim=trim)
    assert names(mf) == ["Bass", "Plays"]


@pytest.mark.parametrize("mode", RANGED)
@pytest.mark.parametrize("msg", SETTINGS, ids=lambda m: m.type)
def test_settings_before_a_range_or_exactly_at_its_start_dont_keep_a_track_but_later_ones_do(mode, msg):
    for beat, kept in ((3, False), (4, False), (F(9, 2), True), (7, True), (8, False)):
        mf, = export(ws_of(Set=[(int(beat * Q), msg)]), mode, (4, 8))
        assert names(mf) == ["Bass", "Set"][:1 + kept], beat


@pytest.mark.parametrize("mode", RANGED)
@pytest.mark.parametrize("msg", OWN, ids=lambda m: m.type)
def test_any_other_event_keeps_a_track_from_the_first_instant(mode, msg):
    for beat, kept in ((3, False), (4, True), (7, True), (8, False)):
        mf, = export(ws_of(Own=[(beat * Q, msg)]), mode, (4, 8))
        assert names(mf) == ["Bass", "Own"][:1 + kept], beat


@pytest.mark.parametrize("trim", [False, True])
@pytest.mark.parametrize("mode", list(ExportMode))
@pytest.mark.parametrize("msgs", LABELS, ids=["instrument", "port", "both"])
def test_an_instrument_name_or_port_never_keeps_a_track_but_a_written_track_keeps_them(mode, msgs, trim):
    for beat in (3, 4, 5, F(13, 2)):
        labels = [(int(beat * Q), m) for m in msgs]
        mf, = export(ws_of(Only=labels, Plays=[*labels, *note(0, 62, 5 * Q, Q)]), mode, (4, 8), trim=trim)
        assert names(mf) == ["Bass", "Plays"], beat
        start = 0 if mode is ExportMode.WHOLE else 4
        got = [m for m in track_by_name(mf, "Plays") if m.type in ("instrument_name", "midi_port")]
        assert [m.copy(time=0) for m in got] == (msgs if beat >= start else []), beat
        assert export(load(smf([track(labels, "Only")])), mode, (4, 8), trim=trim) == [], beat


def test_only_those_two_are_ignored():
    """The other names a file can hold still count, as text does."""
    for msg in (mido.MetaMessage("device_name", name="x"), mido.MetaMessage("copyright", text="x"),
                mido.MetaMessage("channel_prefix", channel=1)):
        for mode in ExportMode:
            assert names(export(ws_of(Own=[(5 * Q, msg), (5 * Q, PORT)]), mode, (4, 8))[0]) == ["Bass", "Own"]


def test_a_trimmed_clip_and_a_joined_range_with_only_those_two_have_nothing():
    ws = ws_of(Cut=[*note(0, 60, 0, Q), (4 * Q, INSTRUMENT), (5 * Q, PORT), (8 * Q, TEXT)])
    clip_of(ws, "Cut").trim_start, clip_of(ws, "Cut").trim_end = F(3), F(6)
    assert names(export(ws, ExportMode.WHOLE)[0]) == ["Bass"]
    ws = load(smf([track([*note(0, 60, 0, 4 * Q), (5 * Q, INSTRUMENT), (6 * Q, PORT)], "A")]))
    assert end_of(export(ws, ExportMode.REBASE, (0, 4), (4, 8))[0]) == 8
    assert end_of(export(ws, ExportMode.REBASE, (0, 4), (4, 8), trim=True)[0]) == 4         # Trim removes the second


@pytest.mark.parametrize("form", EXPORTS)
def test_a_chord_track_with_only_those_two_has_nothing(form):
    ws = chord_ws({0: "C", 4: "X"}, end=16, bass=100, export=form)
    seq = len(ws.tracks[0].clips[0].events)
    ws.tracks[0].clips[0].events += [Event(F(9), INSTRUMENT, seq), Event(F(10), PORT, seq + 1)]
    ws.tracks[0].clips[0].events.sort(key=lambda e: (e.time, e.seq))
    for mode in RANGED:
        assert names(export(ws, mode, (8, 12))[0]) == ["Bass"]


def test_a_midi_file_from_reason_sends_only_the_tracks_with_something_in_the_range():
    ws = load(REASON_MIDI.read_bytes())
    assert len(ws.tracks) == 12
    for mode in RANGED:
        mf, = export(ws, mode, (0, 16))
        assert len(names(mf)) == 5
        assert all(notes_of(t, mf.ticks_per_beat) for t in mf.tracks[1:])


def test_a_note_held_from_before_keeps_a_track_and_its_settings_come_too():
    ws = ws_of(Pad=[(0, SETTINGS[0]), *note(0, 60, 0, 6 * Q)])
    mf, = export(ws, ExportMode.REBASE, (4, 8))
    pad = track_by_name(mf, "Pad")
    assert notes_of(pad, mf.ticks_per_beat) == [(0, 2, 0, 60)] and [m.program for m in pad if m.type == "program_change"] == [5]
    assert names(export(ws, ExportMode.REBASE, (4, 8), partial_notes=False)[0]) == ["Bass"]     # then it's omitted


def test_the_range_starts_where_trim_starts_it():
    """The setting is where the first note is, so Trim makes that the start."""
    ws = load(smf([track(note(0, 60, 2 * Q, Q), "A"), track([(2 * Q, cc(0, 7, 1))], "B")]))
    assert names(export(ws, ExportMode.REBASE, (0, 4))[0]) == ["A", "B"]
    assert names(export(ws, ExportMode.REBASE, (0, 4), trim=True)[0]) == ["A"]
    assert names(export(ws, ExportMode.PRESERVE, (0, 4), trim=True)[0]) == ["A", "B"]       # nothing is cut there
    whole, = export(ws, ExportMode.WHOLE, trim=True)
    assert names(whole) == ["A", "B"]                                                       # not a range


@pytest.mark.parametrize("mode", RANGED)
def test_each_range_is_judged_by_its_own_start_even_when_two_touch(mode):
    ws = ws_of(Set=[(4 * Q, cc(0, 7, 90))])
    assert all(names(mf) == ["Bass"] for mf in export(ws, mode, (0, 4), (4, 8)))
    assert any("Set" in names(mf) for mf in export(ws, mode, (0, 6), (4, 8)))               # inside the first


def test_joined_ranges_write_a_track_once_if_any_range_has_something():
    ws = ws_of(Solo=note(0, 60, 5 * Q, Q))
    for mode, at in ((ExportMode.REBASE, 5), (ExportMode.PRESERVE, 5)):
        mf, = export(ws, mode, (0, 2), (2, 4), (4, 8))
        assert names(mf) == ["Bass", "Solo"]
        assert notes_of(track_by_name(mf, "Solo"), mf.ticks_per_beat) == [(at, at + 1, 0, 60)]
    first, last = export(ws, ExportMode.SEPARATE, (0, 2), (4, 8))
    assert (names(first), names(last)) == (["Bass"], ["Bass", "Solo"])


@pytest.mark.parametrize("mode", RANGED)
def test_a_range_that_excludes_the_only_track_with_something_does_not_count(mode):
    ws = ws_of(Solo=note(0, 60, 5 * Q, Q))
    rs = [Range(F(0), F(2)), Range(F(4), F(8), excluded={next(t.id for t in ws.tracks if t.name == "Solo")})]
    for r in build_exports(ws, ExportOptions(mode=mode, ranges=rs)):
        assert names(r.midi) == ["Bass"]


def test_a_silent_range_keeps_its_length_unless_trim_is_on():
    ws = load(smf([track(note(0, 60, 0, Q) + note(0, 60, 8 * Q, Q), "A")]))
    spans = (0, 4), (4, 8), (8, 12)
    assert end_of(export(ws, ExportMode.REBASE, *spans)[0]) == 12
    assert end_of(export(ws, ExportMode.REBASE, *spans, trim=True)[0]) == 2
    assert end_of(export(ws, ExportMode.PRESERVE, *spans, trim=True)[0]) == 9
    assert len(export(ws, ExportMode.SEPARATE, *spans)) == 2


def test_trim_removes_a_range_with_only_settings_at_its_start():
    ws = load(smf([track([(4 * Q, cc(0, 7, 1)), *note(0, 60, 0, 4 * Q)], "A")]))
    assert end_of(export(ws, ExportMode.REBASE, (0, 4), (4, 8), trim=True)[0]) == 4
    ws = load(smf([track([(5 * Q, cc(0, 7, 1)), *note(0, 60, 0, 4 * Q)], "A")]))
    assert end_of(export(ws, ExportMode.REBASE, (0, 4), (4, 8), trim=True)[0]) == 8         # a later one keeps it


def test_with_trim_an_event_outside_the_kept_part_keeps_its_track_only_where_it_is_written():
    for msg in (MARKER, cc(0, 7, 1)):
        ws = load(smf([track(note(0, 60, 2 * Q, Q), "A"), track([(Q, msg)], "Before"), track([(6 * Q, msg)], "After")]))
        for mode in (ExportMode.REBASE, ExportMode.SEPARATE, ExportMode.WHOLE):
            assert names(export(ws, mode, (0, 8), trim=True)[0]) == ["A"], mode
        mf, = export(ws, ExportMode.PRESERVE, (0, 8), trim=True)
        assert names(mf) == ["A", "Before", "After"]
        assert (6, msg.type) in [(t, m.type) for t, m in abs_events(track_by_name(mf, "After"), mf.ticks_per_beat)]


def test_a_lyric_exactly_where_trim_ends_keeps_its_track():
    lyric = mido.MetaMessage("lyrics", text="end")
    ws = load(smf([track(note(0, 60, Q, 2 * Q), "A"), track([(3 * Q, lyric)], "Words")]))
    for mode in ExportMode:
        mf, = export(ws, mode, (0, 8), trim=True)
        assert names(mf) == ["A", "Words"] and [m.text for m in track_by_name(mf, "Words") if m.type == "lyrics"] == ["end"]


# -- Trim never cuts to nothing ------------------------------------------------------------------------
def only_unwritten(kind):
    """Alone has one thing, on beat 2, that an export cut to just that instant wouldn't write; Mod has controllers
    around it."""
    what = note(0, 60, 2 * Q, 0) if kind == "note" else [(2 * Q, mido.MetaMessage("lyrics", text=held_lyric(True, True)))]
    ws = load(smf([conductor(Q), track(what, "Alone"), track([(3 * Q // 2, cc(0, 1, 10)), (3 * Q, cc(0, 1, 90))], "Mod")]))
    ws.sources[0] = replace(ws.sources[0], input_format="cubase")
    return ws


def controllers(mf):
    return [(t, m.value) for t, m in abs_events(track_by_name(mf, "Mod"), mf.ticks_per_beat) if m.type == "control_change"]


@pytest.mark.parametrize("omnivocal", [False, True])
@pytest.mark.parametrize("mode", list(ExportMode))
def test_trim_keeps_a_range_whose_only_note_has_no_length(mode, omnivocal):
    ws = only_unwritten("note")
    mf, = export(ws, mode, (1, 4), trim=True, omnivocal_lyrics=omnivocal)
    start = 1 if mode in (ExportMode.REBASE, ExportMode.SEPARATE) else 0
    assert names(mf) == ["Alone", "Mod"]
    assert controllers(mf) == [(F(3, 2) - start, 10), (3 - start, 90)]
    assert [t for t, m in abs_events(track_by_name(mf, "Alone"), mf.ticks_per_beat) if is_note_on(m)] == [2 - start]
    assert end_of(mf) == end_of(export(ws, mode, (1, 4), omnivocal_lyrics=omnivocal)[0])


@pytest.mark.parametrize("mode", list(ExportMode))
def test_trim_keeps_a_range_whose_only_lyric_isnt_written(mode):
    ws = only_unwritten("hyphen")
    mf, = export(ws, mode, (1, 4), trim=True, omnivocal_lyrics=True)
    start = 1 if mode in (ExportMode.REBASE, ExportMode.SEPARATE) else 0
    assert names(mf) == ["Mod"] and controllers(mf) == [(F(3, 2) - start, 10), (3 - start, 90)]
    assert end_of(mf) == end_of(export(ws, mode, (1, 4), omnivocal_lyrics=True)[0])


@pytest.mark.parametrize("kind", ["note", "hyphen"])
def test_trim_still_cuts_the_other_joined_ranges(kind):
    """A range kept whole keeps its own length only; a range with real notes is cut to them."""
    ws = only_unwritten(kind)
    add_clip(ws, "Mod", note(0, 62, Q, Q), 8, 4)
    mf, = export(ws, ExportMode.REBASE, (8, 12), (1, 4), trim=True, omnivocal_lyrics=True)
    assert end_of(mf) == 1 + 3 and controllers(mf)[-1] == (1 + 2, 90)
    # alone with an unwritten lyric, a range has nothing of its own, and Trim still removes it
    ws.tracks[1].clips.pop(0)
    got = export(ws, ExportMode.SEPARATE, (8, 12), (1, 4), trim=True, omnivocal_lyrics=True)
    assert len(got) == (2 if kind == "note" else 1)


def test_where_trim_cuts_is_unchanged_when_the_part_it_keeps_has_something():
    """The unwritten lyric still counts towards the cut, as it does with Omnivocal lyrics off (docs/APP.md)."""
    ws = only_unwritten("hyphen")
    add_clip(ws, "Mod", note(0, 62, 0, Q // 2), 3, 1)
    for omnivocal in (False, True):
        assert end_of(export(ws, ExportMode.REBASE, (1, 4), trim=True, omnivocal_lyrics=omnivocal)[0]) == F(3, 2)


@pytest.mark.parametrize("partial", [True, False])
def test_trim_with_only_a_note_held_from_before(partial):
    """Left out by ``partial_notes``, the note leaves only the controllers, and the range is kept whole."""
    ws = load(smf([track(note(0, 60, 0, 2 * Q), "Alone"), track([(3 * Q, cc(0, 1, 90))], "Mod")]))
    mf, = export(ws, ExportMode.REBASE, (1, 4), trim=True, partial_notes=partial)
    assert (names(mf), end_of(mf)) == ((["Alone"], 1) if partial else (["Mod"], 3))


@pytest.mark.parametrize("block", range(4))
def test_trim_never_loses_a_file_or_a_range(block):
    """Whatever has something without Trim still has it with Trim, in random workspaces with Cubase lyrics."""
    checked = 0
    for seed in range(block * 50, block * 50 + 50):
        rng = random.Random(seed)
        ws = random_ws(rng)
        ws.sources[0] = replace(ws.sources[0], input_format="cubase")
        clip = next(c for t in ws.tracks if not t.is_chords for c in t.clips)
        for _ in range(rng.randrange(1, 4)):
            text = rng.choice([held_lyric(True, True), "sun[s ah n] "])
            clip.events.append(Event(F(rng.randrange(0, 20), 2), mido.MetaMessage("lyrics", text=text), len(clip.events)))
        clip.events.sort(key=lambda e: e.time)
        for omnivocal in (False, True):
            alone = [{"mode": ExportMode.REBASE, "ranges": [r]} for r in ws.ranges]
            for kw in [*({"mode": m} for m in ExportMode), *alone]:
                full, cut = (build_exports(ws, ExportOptions(trim=t, omnivocal_lyrics=omnivocal, **kw)) for t in (False, True))
                assert [r.label for r in full] == [r.label for r in cut], (seed, omnivocal, kw)
                checked += len(full)
    assert checked > 50


# -- whole exports and muted clips -------------------------------------------------------------------
def test_a_muted_last_clip_does_not_lengthen_a_whole_export_and_a_muted_track_is_left_out():
    ws = ws_of(Gone=note(0, 60, 20 * Q, Q))
    clip_of(ws, "Gone").muted = True
    add_clip(ws, "Bass", note(1, 45, 0, Q), 12, 4, muted=True)
    mf, = export(ws, ExportMode.WHOLE)
    assert names(mf) == ["Bass"] and end_of(mf) == F(15, 2)
    ws.tracks[0].clips[-1].muted = False
    assert end_of(export(ws, ExportMode.WHOLE)[0]) == 16


@pytest.mark.parametrize("form", EXPORTS)
def test_a_muted_clip_after_the_last_chord_adds_no_length_and_no_x(form):
    ws = chord_ws({0: "C", 4: "F"}, end=8, bass=0, export=form)
    before = export(ws, ExportMode.WHOLE)[0]
    late = chord_ws({0: "G"}, end=8, bass=0).tracks[0].clips[0]
    ws.tracks[0].clips.append(replace(late, id="late", offset=F(12), muted=True, source_id=ws.sources[0].id))
    after = export(ws, ExportMode.WHOLE)[0]
    assert end_of(after) == end_of(before) == 8
    assert [list(t) for t in after.tracks] == [list(t) for t in before.tracks]


def test_only_written_tracks_set_the_length_and_the_last_x():
    ws = chord_ws({0: "C"}, end=4, bass=0)
    empty = Clip(id="empty", events=[], length=F(60), source_id=ws.sources[0].id)
    ws.tracks.append(replace(ws.tracks[0], id="t2", name="Empty", clips=[empty], is_chords=False))
    mf, = export(ws, ExportMode.WHOLE)
    assert end_of(mf) == 4 and named(mf) == [(0, "C")]                      # an X at beat 4 would need more song
    ws.tracks[0].clips.append(Clip(id="e2", events=[], length=F(2), offset=F(4), source_id=ws.sources[0].id))
    mf, = export(ws, ExportMode.WHOLE)
    assert end_of(mf) == 6 and named(mf) == [(0, "C"), (4, "X")]            # the last unmuted clip of a written track


def test_a_later_tempo_change_still_sets_the_length():
    ws = load(smf([conductor(Q, tempos=((0, 120), (20 * Q, 90))), track(note(0, 60, 0, Q), "A"),
                   track(note(0, 60, 40 * Q, Q), "Muted")]))
    clip_of(ws, "Muted").muted = True
    mf, = export(ws, ExportMode.WHOLE)
    assert abs_events(mf.tracks[0], mf.ticks_per_beat)[-1][0] == 20


def test_a_whole_export_leaves_out_a_track_trimmed_to_its_settings_and_keeps_one_with_only_settings():
    ws = ws_of(Cut=[(0, SETTINGS[0]), *note(0, 60, Q, Q), (6 * Q, TEXT)], Setup=[(0, SETTINGS[0])])
    clip_of(ws, "Cut").trim_start, clip_of(ws, "Cut").trim_end = F(3), F(5)
    assert names(export(ws, ExportMode.WHOLE)[0]) == ["Bass", "Setup"]


@pytest.mark.parametrize("mode", list(ExportMode))
def test_a_muted_clip_affects_neither_the_song_title_nor_the_resolution(mode):
    ws = ws_of()
    ws.sources[0] = replace(ws.sources[0], song="One")
    other = replace(ws.sources[0], id="other", song="Two", ppq=960 * 7)
    ws.sources.append(other)
    clip = add_clip(ws, "Bass", note(1, 45, 0, Q), 1, 2, source_id="other")
    mf, = export(ws, mode, (0, 8))
    assert mf.tracks[0].name == "" and mf.ticks_per_beat == 960 * 7
    clip.muted = True
    mf, = export(ws, mode, (0, 8))
    assert mf.tracks[0].name == "One" and mf.ticks_per_beat == Q


def test_the_song_title_comes_from_the_tracks_written():
    ws = ws_of(Later=note(0, 60, 20 * Q, Q))
    ws.sources[0] = replace(ws.sources[0], song="One")
    ws.sources.append(replace(ws.sources[0], id="other", song="Two"))
    clip_of(ws, "Later").source_id = "other"
    assert export(ws, ExportMode.WHOLE)[0].tracks[0].name == ""
    assert export(ws, ExportMode.REBASE, (0, 8))[0].tracks[0].name == "One"


# -- chord tracks ------------------------------------------------------------------------------------
BOTH = ["Chords", "Chords (notes)"]


@pytest.mark.parametrize("mode", RANGED)
@pytest.mark.parametrize("span, kept", [((1, 3), BOTH), ((4, 8), []), ((6, 8), []), ((9, 11), ["Chords"]), ((20, 24), [])],
                         ids=["under a held chord", "only an X", "silence", "other text", "after the end"])
def test_each_half_of_both_is_judged_alone_and_they_count_as_one(mode, span, kept):
    ws = chord_ws({0: "C", 4: "X", 5: "X", 10: "Verse"}, end=16, bass=100)
    f, = planned_files(ws, ExportOptions(mode=mode, ranges=[Range(*map(F, span))]))
    assert [t.name for t in f.tracks] == [*kept, "Bass"] and len(f.track_ids) == (2 if kept else 1)
    assert names(export(ws, mode, span)[0]) == [*kept, "Bass"]


def test_a_whole_export_of_both_with_only_an_x_has_no_notes_track():
    ws = chord_ws({0: "C", 4: "X"}, end=8, bass=0)
    ws.tracks[0].clips[0].trim_start = F(4)
    assert names(export(ws, ExportMode.WHOLE)[0]) == ["Chords"]
    ws.tracks[0].chord_export = "blocks"
    assert export(ws, ExportMode.WHOLE) == []


def test_names_that_arent_chords_count_only_on_tracks_written():
    opts = ExportOptions(mode=ExportMode.REBASE, ranges=[Range(F(8), F(12))])
    ws = chord_ws({0: "C", 1: "F", 2: "G", 8: "Verse"}, end=16, bass=100, export="blocks")
    r, = build_exports(ws, opts)
    assert len(r.not_chords) == 1 and names(r.midi) == ["Chords", "Bass"]                   # G is held there
    ws = chord_ws({0: "C", 1: "F", 2: "G", 4: "X", 8: "Verse"}, end=16, bass=100, export="blocks")
    r, = build_exports(ws, opts)
    assert not r.not_chords and names(r.midi) == ["Bass"]


# -- lyrics that aren't written ----------------------------------------------------------------------
def held_words(typed=False):
    """A Cubase project's track: the word "sun " on beat 0, held on beat 2."""
    lyr = [(0, mido.MetaMessage("lyrics", text="sun[s ah n] ")),
           (2 * Q, mido.MetaMessage("lyrics", text=held_lyric(True, typed)))]
    ws = load(smf([conductor(Q), track(lyr, "Words"), track(note(0, 40, 0, 8 * Q), "Bass")]))
    ws.sources[0] = replace(ws.sources[0], input_format="cubase")
    return ws


@pytest.mark.parametrize("mode", RANGED)
@pytest.mark.parametrize("omnivocal, typed, kept", [(False, False, False), (True, False, False), (True, True, False),
                                                    (False, True, True)])
def test_a_held_mark_that_isnt_written_does_not_keep_a_track(mode, omnivocal, typed, kept):
    ws = held_words(typed)
    mf, = export(ws, mode, (1, 4), omnivocal_lyrics=omnivocal)
    assert names(mf) == ["Words", "Bass"][not kept:]
    assert names(export(ws, mode, (0, 4), omnivocal_lyrics=omnivocal)[0]) == ["Words", "Bass"]


# -- nothing at all, and the rule against random workspaces --------------------------------------------
@pytest.mark.parametrize("trim", [False, True])
@pytest.mark.parametrize("mode", list(ExportMode))
def test_nothing_to_write_gives_no_file(mode, trim):
    ws = ws_of()
    if mode is ExportMode.WHOLE:
        clip_of(ws, "Bass").muted = True
    assert export(ws, mode, (20, 24), trim=trim) == []


def random_ws(rng):
    parts = {}
    for i in range(rng.randrange(1, 4)):
        ev = []
        for _ in range(rng.randrange(1, 5)):
            t = rng.randrange(0, 24) * Q // 2
            ev += rng.choice([note(i, 60, t, rng.randrange(0, 9) * Q // 2), [(t, rng.choice(SETTINGS))],
                              [(t, rng.choice(OWN))], [(t, on(i, 60))],
                              [(t, m) for m in rng.choice(LABELS)]])
        parts[f"T{i}"] = ev
    ws = ws_of(**parts)
    ws.tracks = ws.tracks[rng.randrange(2):] or ws.tracks
    if rng.random() < .6:
        marks = {rng.randrange(12): rng.choice(["C", "Am", "X"]) for _ in range(4)}
        chords = chord_ws({**marks, 12: "F"}, end=14, bass=0, export=rng.choice(EXPORTS)).tracks[0]
        chords.clips[0].source_id = ws.sources[0].id
        ws.tracks.insert(0, chords)
    for t in ws.tracks:
        for c in t.clips:
            if rng.random() < .4:
                cuts = sorted(rng.sample(range(int(c.length * 2) + 1), 2)) if c.length >= 1 else (0, int(c.length * 2))
                c.trim_start, c.trim_end = max(F(cuts[0], 2), F(0)), min(F(cuts[1], 2), c.length)
            c.muted = rng.random() < .15
    ids = [t.id for t in ws.tracks]
    for _ in range(rng.randrange(1, 4)):
        a = rng.randrange(20)
        ws.ranges.append(Range(F(a, 2), F(a + rng.randrange(1, 10), 2), track_locked=True,
                               excluded={i for i in ids if rng.random() < .2}))
    return ws


def nothing_of_its_own(msgs):
    """A track with at most settings, an instrument name, a port and an X, and no notes: all that may be left out."""
    return all(m.type in ("track_name", "end_of_track") or m in [s.copy(time=m.time) for s in (*SETTINGS, INSTRUMENT, PORT)]
               or m.type == "marker" and m.text == "X" for m in msgs)


@pytest.mark.parametrize("block", range(8))
def test_no_written_track_is_empty_and_no_track_with_something_is_lost(block, monkeypatch):
    """Against the same export with the rule switched off, so that every chosen track is written."""
    judge, checked = export_smf._writes, 0
    for seed in range(block * 50, block * 50 + 50):
        ws = random_ws(random.Random(seed))
        for mode in ExportMode:
            for trim in (False, True):
                opts = ExportOptions(mode=mode, trim=trim)
                files = planned_files(ws, opts)
                got = build_exports(ws, opts)
                assert [[t.name for t in f.tracks] for f in files] == [names(r.midi) for r in got]
                assert [f.label for f in files] == [r.label for r in got]
                for r in got:
                    for t in r.midi.tracks[1:]:
                        assert any(m.type not in ("track_name", "end_of_track", "instrument_name", "midi_port")
                                   for m in t), (seed, mode, trim)
                monkeypatch.setattr(export_smf, "_writes", lambda *a: True)
                every = build_exports(ws, opts)
                monkeypatch.setattr(export_smf, "_writes", judge)
                kept = {r.label: names(r.midi) for r in got}
                for r in every:
                    left = list(kept.get(r.label, []))
                    for t in r.midi.tracks[1:]:
                        if t.name in left:
                            left.remove(t.name)
                        else:
                            checked += 1
                            assert nothing_of_its_own(t), (seed, mode, trim, t.name)
                    assert not left
    assert checked > 50


# -- the app: counts and names ---------------------------------------------------------------------
def tail(w, name="Tail", beat=12):
    """A third track, with one note at ``beat``."""
    w.ctl.import_payloads([Payload("t.mid", smf([conductor(Q), track([(0, SETTINGS[0]), *note(2, 80, beat * Q, Q)], name)]))])
    QApplication.processEvents()


def summary(w):
    return w.export_panel.summary.text()


def picked(w):
    """The selected range's own line, from "x of y tracks" on."""
    return w.export_panel.length_label.text().split(" · ")[1]


def test_the_panel_counts_the_tracks_and_files_that_will_be_written(win):
    tail(win)
    first = add(win, 0, 4)
    add(win, 20, 24)
    win.ctl.select_range(first.id)
    win.ctl.set_export_mode(ExportMode.SEPARATE)
    assert summary(win) == "2 of 3 tracks · 1 file(s), one per range" and picked(win) == "2 of 3 tracks"
    assert win.export_panel.drag_tile.subtitle == "2 tracks · 1 file(s), one per range"
    for mode, how in ((ExportMode.REBASE, "concatenated"), (ExportMode.PRESERVE, "kept in place")):
        win.ctl.set_export_mode(mode)
        win.ctl.set_trim(False)
        assert summary(win) == f"2 of 3 tracks · 2 range(s), {how}"
        win.ctl.set_trim(True)                                              # the silent one goes
        assert summary(win) == f"2 of 3 tracks · 1 range(s), {how}"
        assert win.ctl.default_export_name() == "Range 1"
        win.ctl.set_trim(False)
        assert win.ctl.default_export_name() == "Range 1 + Range 2"
    win.ctl.set_export_mode(ExportMode.WHOLE)
    assert summary(win) == "3 of 3 tracks · whole workspace" and picked(win) == "2 of 3 tracks"
    win.ctl.toggle_clip_mute(win.ctl.ws.tracks[2].clips[0].id)
    assert summary(win) == "2 of 3 tracks · whole workspace"


def test_the_counts_are_after_trim(win):
    load_track(win, [*note(0, 60, Q, Q)], "A")
    win.ctl.import_payloads([Payload("b.mid", smf([track([(3 * Q, MARKER)], "Mark")]))])
    win.ctl.select_range(add(win, 0, 4).id)
    assert picked(win) == "2 of 2 tracks" and summary(win).startswith("2 of 2")
    win.ctl.set_trim(True)
    assert picked(win) == "1 of 2 tracks" and summary(win).startswith("1 of 2")
    win.ctl.set_export_mode(ExportMode.PRESERVE)                            # there it's still written
    assert picked(win) == "2 of 2 tracks" and summary(win).startswith("2 of 2")


def test_moving_trimming_and_muting_clips_change_what_a_range_sends_and_undo_puts_it_back(win):
    ctl = win.ctl
    win.ctl.select_range(add(win, 0, 2).id)
    clip = ctl.ws.tracks[1].clips[0].id
    for edit in (lambda: ctl.move_clip_live(clip, F(8)), lambda: ctl.trim_clip_live(clip, "start", F(3), True),
                 lambda: ctl.toggle_clip_mute(clip)):
        ctl.checkpoint()
        edit()
        ctl.tracksChanged.emit()
        assert picked(win) == "1 of 2 tracks"
        while picked(win) != "2 of 2 tracks":
            assert ctl.can_undo()
            ctl.undo()


@pytest.mark.parametrize("form", EXPORTS)
def test_one_chord_track_is_one_track_and_gives_the_file_its_name(win, form):
    ctl = win.ctl
    ctl.new_document()
    marks = [(b * Q, mido.MetaMessage("marker", text=x)) for b, x in ((0, "C"), (4, "F"))]
    ctl.import_payloads([Payload("c.mid", smf([conductor(Q), track(marks, "Song Chords")]))])
    ctl.set_chord_track(ctl.ws.tracks[0].id, True)
    ctl.set_chord_export(ctl.ws.tracks[0].id, form)
    assert summary(win) == "1 of 1 tracks · whole workspace" and ctl.default_export_name() == "Song Chords"
    ctl.select_range(add(win, 0, 4).id)
    assert picked(win) == "1 of 1 tracks" and summary(win).startswith("1 of 1 tracks")


def test_a_whole_export_that_comes_down_to_one_track_is_named_after_it(win, saves):
    win.ctl.toggle_clip_mute(win.ctl.ws.tracks[0].clips[0].id)
    win.save_midi()
    assert saves.files == ["Keys.mid"] and names(mido.MidiFile(saves.folder / "Keys.mid")) == ["Keys"]


def test_one_separate_file_is_named_after_the_range_it_holds(win, saves, drags):
    win.ctl.set_export_mode(ExportMode.SEPARATE)
    add(win, 20, 24)
    add(win, 0, 4)
    win.ctl.set_export_mode(ExportMode.SEPARATE)
    win.save_midi()
    from midi_interchange.ui.export_panel import start_file_drag
    start_file_drag(win.export_panel.drag_tile, win.ctl, None, pytest.fail, lambda _p: None)
    assert saves.files == ["Range 2.mid"] and drags.names == ["Range 2.mid"]


def test_the_panel_agrees_with_the_files_for_random_workspaces(win):
    panel = win.export_panel
    for seed in range(120):
        win.ctl.ws.restore(random_ws(random.Random(seed)).snapshot())
        win.ctl.selected_range_id = win.ctl.ws.ranges[0].id
        for mode in ExportMode:
            for trim in (False, True):
                win.ctl.export_mode, win.ctl.trim = mode, trim
                panel.refresh()
                files = win.ctl.build_exports()
                written = {n.removesuffix(" (notes)") for r in files for n in names(r.midi)}
                assert summary(win).startswith(f"{len(written)} of "), (seed, mode, trim)
                if mode is ExportMode.SEPARATE:
                    assert f"· {len(files)} file(s)" in summary(win)
                alone = win.ctl.build_exports(range_ids=[win.ctl.ws.ranges[0].id]) if mode is not ExportMode.WHOLE else \
                    win.ctl.build_range_export(win.ctl.ws.ranges[0].id)[0]
                sent = {n.removesuffix(" (notes)") for r in alone for n in names(r.midi)}
                assert picked(win).startswith(f"{len(sent)} of "), (seed, mode, trim)


# -- the app: nothing to export, for each way out ------------------------------------------------------
def test_save_midi_and_the_tile_stay_live_and_say_why(win, saves, drags):
    from midi_interchange.ui.export_panel import start_file_drag
    said = []
    tile = win.export_panel.drag_tile

    def try_both(why):
        assert win.export_panel.save_btn.isEnabled()
        win.export_panel.save_btn.click()
        start_file_drag(tile, win.ctl, None, said.append, pytest.fail)
        assert status(win) == said.pop() == why

    r = add(win, 20, 24)
    for mode in RANGED:
        win.ctl.set_export_mode(mode)
        try_both("Nothing to export: the chosen tracks have nothing in the ranges")
    win.ctl.delete_range(r.id)
    for t in win.ctl.ws.tracks:
        win.ctl.toggle_clip_mute(t.clips[0].id)
    try_both("Nothing to export: the chosen tracks have nothing in them")
    assert saves.suggested == [] and drags.files == []
    for t in win.ctl.ws.tracks:
        win.ctl.set_mute(t.id, True)
    assert not win.export_panel.save_btn.isEnabled()                        # no tracks chosen, as before
    win.save_midi()
    assert status(win) == "No tracks to export (check the track and range toggles)"


def test_a_ranges_arrow_is_greyed_when_its_tracks_have_nothing_there(win, drags):
    tl = prepare(win, 30)
    r = add(win, 0, 4)
    assert win.ctl.range_has_export(r.id) and hover(win, tl.drag_rect(r).center())[1] == "Drag this range out as MIDI"
    win.ctl.update_range(r.id, start=F(10), end=F(16))
    assert not win.ctl.range_has_export(r.id)
    assert hover(win, tl.drag_rect(r).center())[1] == "Nothing to drag out: the tracks in this range have nothing in it"
    drag_arrow(win, r)
    assert drags.files == [] and status(win) == "Nothing to export: the chosen tracks have nothing in this range"
    win.ctl.set_range_tracks(r.id, False)
    assert "no tracks" in hover(win, tl.drag_rect(r).center())[1]


@pytest.mark.parametrize("beat", [0, 1])
@pytest.mark.parametrize("msgs", LABELS, ids=["instrument", "port", "both"])
def test_a_track_with_only_an_instrument_name_or_port_is_not_counted_and_greys_its_ways_out(win, saves, drags, msgs, beat):
    t = load_track(win, [(beat * Q, m) for m in msgs])
    tl, ctl = prepare(win), win.ctl
    r = add(win, 0, 4)
    ctl.select_range(r.id)
    assert ctl.track_export_problem(t.id) == EMPTY and ctl.track_ranges_problem(t.id) == NOT_IN_RANGES
    assert picked(win) == "0 of 1 tracks" and summary(win).startswith("0 of 1 tracks")
    assert not ctl.range_has_export(r.id)
    assert hover(win, tl.drag_rect(r).center())[1] == "Nothing to drag out: the tracks in this range have nothing in it"
    drag_arrow(win, r)
    drag(win, "Pad")
    assert status(win) == EMPTY
    win.save_track(t.id)
    win.save_track_ranges(t.id)
    win.save_midi()
    ctl.set_export_mode(ExportMode.WHOLE)
    assert summary(win).startswith("0 of 1 tracks")
    win.save_midi()
    assert status(win) == "Nothing to export: the chosen tracks have nothing in them"
    assert saves.suggested == [] and drags.files == []


def test_the_panel_counts_five_tracks_in_a_midi_file_from_reason(win):
    win.ctl.new_document()
    win.ctl.import_payloads([Payload(REASON_MIDI.name, REASON_MIDI.read_bytes())])
    r = add(win, 0, 16)
    win.ctl.select_range(r.id)
    assert picked(win) == "5 of 12 tracks" and summary(win).startswith("5 of 12 tracks")
    assert win.ctl.range_has_export(r.id)
    greyed = [t for t in win.ctl.ws.tracks if win.ctl.track_ranges_problem(t.id)]
    assert len(greyed) == 7


def test_every_way_out_copes_when_only_the_build_finds_nothing(win, saves, drags, monkeypatch):
    """No workspace is known to do this, so the build is stubbed: the quick test says yes, and no file comes."""
    from midi_interchange.ui import controller
    from midi_interchange.ui.export_panel import start_file_drag
    t = load_track(win, note(0, 60, 2 * Q, Q))
    tl, ctl = prepare(win), win.ctl
    r = add(win, 0, 4)
    monkeypatch.setattr(controller, "build_exports", lambda *a: [])
    assert ctl.range_has_export(r.id) and not ctl.track_export_problem(t.id) and ctl.build_exports() == []
    drag_arrow(win, r)
    assert status(win) == "Nothing to export: the chosen tracks have nothing in this range"
    drag(win, "Pad")
    assert status(win) == "Nothing to export: this track has nothing to write"
    said = []
    start_file_drag(win.export_panel.drag_tile, ctl, None, said.append, pytest.fail)
    assert said == ["Nothing to export: the chosen tracks have nothing in the ranges"]
    for save, why in ((win.save_midi, said[0]), (lambda: win.save_track(t.id), "Nothing to export: this track has nothing to write"),
                      (lambda: win.save_track_ranges(t.id), NOT_IN_RANGES)):
        win.statusBar().clearMessage()
        save()
        assert status(win) == why
    assert saves.suggested == [] and drags.files == []


def test_with_trim_a_lone_note_of_no_length_goes_out_every_way(win, saves, drags):
    """The arrow and the handle are lit for it, so each must give a file."""
    t = load_track(win, note(0, 60, 2 * Q, 0))
    prepare(win)
    r = add(win, 0, 4)
    win.ctl.set_trim(True)
    assert win.ctl.range_has_export(r.id) and not win.ctl.track_export_problem(t.id)
    drag_arrow(win, r)
    drag(win, "Pad")
    assert len(drags.files) == 2
    win.save_midi()
    win.save_track(t.id)
    win.save_track_ranges(t.id)
    assert len(saves.suggested) == 3 and "Pad - Range 1.mid" in saves.suggested


def test_an_unwritten_held_mark_greys_the_arrow_and_the_tracks_save_items(win):
    ws = held_words()
    ws.tracks.pop()                                                         # leaves Words
    win.ctl.ws.restore(ws.snapshot())
    win.ctl.tracksChanged.emit()
    t = win.ctl.ws.tracks[0]
    later, both = add(win, 1, 4), add(win, 0, 4)
    for on_ in (False, True):
        win.ctl.set_omnivocal_lyrics(on_)
        assert not win.ctl.range_has_export(later.id) and win.ctl.range_has_export(both.id)
    win.ctl.delete_range(both.id)
    assert win.ctl.track_ranges_problem(t.id) == NOT_IN_RANGES and not win.ctl.track_export_problem(t.id)
    t.clips[0].trim_start = F(1)
    assert win.ctl.track_export_problem(t.id) == EMPTY


@pytest.mark.parametrize("trim", [False, True])
def test_saving_a_tracks_ranges_names_only_what_is_written(win, saves, trim):
    t = load_track(win, [*note(0, 60, 0, Q), *note(0, 60, 6 * Q, 0), *note(0, 60, 12 * Q, 0)])
    for a in (0, 4, 8):
        add(win, a, a + 4)
    win.ctl.set_trim(trim)
    win.ctl.set_export_mode(ExportMode.SEPARATE)
    win.save_track_ranges(t.id)
    win.ctl.set_export_mode(ExportMode.REBASE)
    win.save_track_ranges(t.id)
    # the lone note of no length in the second range is written with Trim too; the third range has nothing
    assert saves.suggested == ["Pad.mid", "Pad - Range 1 + Range 2.mid"]


def test_the_same_while_mirroring(mirrored, saves):
    w = mirrored.win
    w.ctl.select_range(add(w, 20, 24).id)
    assert picked(w) == "0 of 2 tracks"
    w.save_midi()
    assert status(w).startswith("Nothing to export: the chosen tracks") and saves.suggested == []


def test_the_comparison_script_says_when_there_is_nothing_to_compare(tmp_path):
    from scripts.compare_project_exports import compare
    path = tmp_path / "empty.mid"
    path.write_bytes(smf([conductor(Q), track(note(0, 60, 0, Q), "A")]))
    report = compare(path, path, window=(8, 12))
    assert "nothing to export" in report["nothing_exported"] and "tracks" not in report
    assert compare(path, path, window=(0, 4))["tracks"]
