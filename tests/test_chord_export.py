"""Chord tracks: what sounds when, the voicing, and every way out as markers, block chords or both.

Times are in quarter notes. ``chord_ws`` makes a workspace with a chord track first, then
"Bass", one long note.
"""
from __future__ import annotations

import json
import random
from fractions import Fraction as F
from pathlib import Path

import mido
import pytest

from helpers import conductor, load, note, notes_of, on, off, reparse, smf, to_bytes, track

from midi_interchange.core import chords
from midi_interchange.core.chords import (chord_in, clip_spans, content_problem, names_problem, parse_chord,
                                          plain_letters, track_spans, voicing)
from midi_interchange.core.document import Clip, new_id
from midi_interchange.core.events import display_text, meta_text
from midi_interchange.core.export_smf import ExportMode, ExportOptions, build_exports, has_own_events
from midi_interchange.core.placement import Placement, place_imports
from midi_interchange.core.ranges import Range
from midi_interchange.core.session import SCHEMA_VERSION, decode, encode, Session

FIXTURES = Path(__file__).parent / "fixtures"
PPQ = 480
C, F_, G, AM = (parse_chord(n) for n in ("C", "F", "G", "Am"))


def marks(names, kind="marker"):
    """names: {beat: text or [texts]}"""
    return [(int(F(t) * PPQ), mido.MetaMessage(kind, text=meta_text(n)))
            for t, ns in names.items() for n in ([ns] if isinstance(ns, str) else ns)]


def chord_ws(names, end=16, bass=32, export="both", kind="marker", extra=(), name="Chords"):
    """A tagged chord track whose clip is ``end`` long, and a bass note ``bass`` long (0: no bass)."""
    trk = track([*marks(names, kind), *extra], name)
    trk[-1].time = max(int(F(end) * PPQ) - sum(m.time for m in trk), 0)
    tracks = [conductor(PPQ), trk]
    if bass:
        tracks.append(track(note(0, 40, 0, bass * PPQ), "Bass"))
    ws = load(smf(tracks))
    chord = next(t for t in ws.tracks if t.name == name)
    assert ws.tag_problem(chord) is None
    ws.tag_chords(chord.id)
    chord.chord_export = export
    return ws


def exported(ws, mode=ExportMode.WHOLE, **kw):
    return [reparse(r.midi) for r in build_exports(ws, ExportOptions(mode=mode, **kw))]


def by_label(ws, mode):
    return {r.label: reparse(r.midi) for r in build_exports(ws, ExportOptions(mode=mode))}


def named(mf, name="Chords", left_out=False):
    """[(beat, text)] of a track's markers. ``left_out``: the file may leave the track out, which says nothing."""
    trk = next((t for t in mf.tracks if t.name == name), [] if left_out else None)
    assert trk is not None, f"no track {name!r}"
    out, tick = [], 0
    for m in trk:
        tick += m.time
        if m.type == "marker":
            out.append((F(tick, mf.ticks_per_beat), display_text(m)))
    return out


def blocks(mf, name="Chords (notes)", left_out=False):
    """{(start, end): (notes, lowest first)} of a track. ``left_out`` as for ``named``: silence."""
    trk = next((t for t in mf.tracks if t.name == name), [] if left_out else None)
    assert trk is not None, f"no track {name!r}"
    out = {}
    for s, e, _ch, p in notes_of(trk, mf.ticks_per_beat):
        out.setdefault((s, e), []).append(p)
    return {k: tuple(sorted(v)) for k, v in sorted(out.items())}


def length(mf):
    return max(F(sum(m.time for m in t), mf.ticks_per_beat) for t in mf.tracks)


def assert_agree(mf, name="Chords"):
    """At every moment the last name written matches the notes sounding. A track with nothing of its
    own is left out of a file, which is no names, or silence."""
    names = [(t, chord_in(mido.MetaMessage("marker", text=meta_text(n)))) for t, n in named(mf, name, left_out=True)]
    names = [(t, c) for t, c in names if c is not None]
    notes = blocks(mf, f"{name} (notes)", left_out=True)
    times = sorted({F(0), *(t for t, _ in names), *(t for span in notes for t in span)})
    for t in times:
        if t >= length(mf):
            continue
        last = max((n for n, _ in names if n <= t), default=None)
        said = voicing(c for n, c in names if n == last)
        heard = tuple(sorted({p for (s, e), ps in notes.items() if s <= t < e for p in ps}))
        assert said == heard, f"at {t}: {names} but {notes}"


# -- voicing and names -------------------------------------------------------------

def test_the_voicing_is_close_with_one_bass_note_below():
    assert voicing([C]) == (36, 48 + 12, 64, 67) == (36, 60, 64, 67)            # C3 E3 G3 over C1
    assert voicing([parse_chord("C9")]) == (36, 60, 62, 64, 67, 70)             # C3 D3 E3 G3 B♭3
    assert voicing([parse_chord("C/E")]) == (40, 60, 64, 67)
    assert voicing([parse_chord("F#")])[1] == 54 and voicing([F_])[1] == 65     # roots F♯2 to F3
    assert voicing([parse_chord("X")]) == ()


def test_every_chord_type_stays_in_its_place():
    roots = ("C", "Db", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B")
    for root in roots:
        for kind in ("", "m", "7", "maj7", "m7", "dim", "dim7", "m7b5", "aug", "sus4", "sus2", "6", "m6", "9", "maj9",
                     "11", "13", "maj13", "7b9", "7#11", "add9"):
            chord = parse_chord(root + kind)
            low, *rest = voicing([chord])
            assert 36 <= low <= 47 and low % 12 == chord.root
            assert 54 <= rest[0] <= 65 and rest[0] % 12 == chord.root and rest[-1] <= 76
            assert [p % 12 for p in sorted(rest)] == [p % 12 for p in rest] and len(set(rest)) == len(rest)
            assert {p % 12 for p in rest} == {(chord.root + i) % 12 for i in chord.intervals} | {chord.root}


def test_doubled_chords_share_notes_and_keep_a_bass_each():
    both = voicing([C, AM])
    assert both == tuple(sorted({*voicing([C]), *voicing([AM])}))
    assert {36, 45} <= set(both)


@pytest.mark.parametrize("typed, plain", [("A♭", "Ab"), ("F♯m7", "F#m7"), ("C△7", "Cmaj7"), ("B°", "Bdim"), ("Bø", "Bm7b5"),
                                          ("Bø7", "Bm7b5"), ("Cmaj7", "Cmaj7"), ("C (add9)", "C (add9)"), ("C^7", "C^7")])
def test_symbols_go_out_in_plain_letters(typed, plain):
    assert plain_letters(typed) == plain
    assert parse_chord(typed) == parse_chord(plain) is not None
    ws = chord_ws({0: typed}, export="markers")
    mf, = exported(ws)
    assert named(mf)[0] == (0, plain)
    assert clip_spans(ws.tracks[0].clips[0])[0].label == typed          # the app keeps showing the original


def test_text_that_is_not_a_chord_keeps_its_symbols():
    mf, = exported(chord_ws({0: "C", 1: "F", 2: "G", 3: "In A♭"}, bass=0))
    assert named(mf)[-1] == (3, "In A♭")


# -- what sounds when --------------------------------------------------------------

def spans(ws):
    return [(s.start, s.end, s.label) for s in track_spans(ws.tracks[0])]


def test_a_chord_lasts_to_the_next_name_or_the_end_of_its_clip():
    ws = chord_ws({2: "C", 4: "Verse", 6: "F", 8: "X", 10: "G"}, end=16)
    assert spans(ws) == [(2, 6, "C"), (6, 8, "F"), (8, 10, "X"), (10, 16, "G")]


def test_trims_splits_gaps_and_mutes():
    ws = chord_ws({0: "C", 4: "F", 8: "G"}, end=12)
    trk = ws.tracks[0]
    ws.trim_clip(trk.clips[0].id, "start", F(1))
    ws.trim_clip(trk.clips[0].id, "end", F(11))
    assert spans(ws) == [(1, 4, "C"), (4, 8, "F"), (8, 11, "G")]
    right = ws.split_clip(trk.clips[0].id, F(6))
    assert spans(ws) == [(1, 4, "C"), (4, 6, "F"), (6, 8, "F"), (8, 11, "G")]
    ws.move_clip_to_track(right.id, trk.id, F(9))
    assert spans(ws) == [(1, 4, "C"), (4, 6, "F"), (9, 11, "F"), (11, 14, "G")]
    right.muted = True
    assert spans(ws) == [(1, 4, "C"), (4, 6, "F")]


def test_doubled_names_share_a_box_and_an_x_beside_a_chord_is_ignored():
    ws = chord_ws({0: ["D", "G"], 2: ["D", "D"], 4: ["X", "C"], 6: ["X", "X"]}, end=8)
    assert [s[2] for s in spans(ws)] == ["D + G", "D ×2", "C", "X"]
    mf, = exported(ws)
    assert_agree(mf)
    assert [n for t, n in named(mf) if t < 6] == ["D", "G", "D", "D", "C"]


def test_a_name_without_room_is_in_neither_the_names_nor_the_notes():
    ws = chord_ws({0: "C", 4: "F"}, end=4, bass=0)
    clip = ws.tracks[0].clips[0]
    clip.length = clip.trim_end = F(4)                 # as when the next clip touches it
    mf, = exported(ws)
    assert named(mf) == [(0, "C")] and list(blocks(mf)) == [(0, 4)]


# -- the tag's rules ---------------------------------------------------------------

def clip_with(*msgs, **kw):
    ws = load(smf([conductor(PPQ), track([(i * PPQ, m) for i, m in enumerate(msgs)], "T")]))
    clip = ws.tracks[0].clips[0]
    for k, v in kw.items():
        setattr(clip, k, v)
    return clip


def mark(text, kind="marker"):
    return mido.MetaMessage(kind, text=text)


def test_three_quarters_of_the_names_must_be_chords():
    three = [mark("C"), mark("X"), mark("G", "cue_marker")]
    assert names_problem([clip_with(*three, mark("Verse", "text"))]) is None
    problem = names_problem([clip_with(*three, mark("Verse"), mark("Chorus"))])
    assert problem.startswith("Only 3 of 5")
    assert names_problem([clip_with(mark("Verse"))]) == names_problem([]) == "This track has no chord names"


def test_key_signature_and_copyright_count_neither_way():
    clip = clip_with(mark("C"), mido.MetaMessage("key_signature", key="G"), mido.MetaMessage("copyright", text="Me"),
                     mido.MetaMessage("instrument_name", name="Piano"))
    assert content_problem([clip]) is names_problem([clip]) is None


@pytest.mark.parametrize("msg, word", [
    (on(0, 60), "notes"), (off(0, 60), "notes"), (mido.Message("control_change", control=7), "controllers"),
    (mido.Message("pitchwheel", pitch=5), "controllers"), (mido.Message("sysex", data=(1, 2)), "SysEx"),
    (mark("la", "lyrics"), "lyrics")])
def test_notes_controllers_sysex_and_lyrics_are_refused_even_when_hidden(msg, word):
    good = clip_with(mark("C"), mark("F"))
    for kw in ({}, {"muted": True}, {"trim_end": F(1, 2)}):
        assert word in content_problem([good, clip_with(mark("C"), mark("G"), msg, **kw)])


def test_the_halves_of_a_split_clip_count_their_names_once():
    ws = load(smf([conductor(PPQ), track(marks({0: "C", 1: "F", 2: "Verse", 3: "G"}), "T")]))
    ws.split_clip(ws.tracks[0].clips[0].id, F(1))
    assert ws.tag_problem(ws.tracks[0]) is None
    ws2 = load(smf([conductor(PPQ), track(marks({0: "C", 1: "F", 2: "Verse"}), "T")]))
    ws2.split_clip(ws2.tracks[0].clips[0].id, F(1))
    assert ws2.tag_problem(ws2.tracks[0]).startswith("Only 2 of 3")


# -- the three forms ---------------------------------------------------------------

def test_markers_blocks_and_both():
    names = {0: "C", 4: "F"}
    mf, = exported(chord_ws(names, end=8, bass=8, export="markers"))
    assert [t.name for t in mf.tracks][1:] == ["Chords", "Bass"] and named(mf) == [(0, "C"), (4, "F")]
    mf, = exported(chord_ws(names, end=8, bass=8, export="blocks"))
    assert [t.name for t in mf.tracks][1:] == ["Chords", "Bass"] and named(mf) == []
    assert blocks(mf, "Chords") == {(0, 4): voicing([C]), (4, 8): voicing([F_])}
    mf, = exported(chord_ws(names, end=8, bass=8, export="both"))
    assert [t.name for t in mf.tracks][1:] == ["Chords", "Chords (notes)", "Bass"]
    assert named(mf) == [(0, "C"), (4, "F")] and blocks(mf) == {(0, 4): voicing([C]), (4, 8): voicing([F_])}


@pytest.mark.parametrize("kind", ["text", "cue_marker"])
def test_names_are_always_written_as_markers(kind):
    mf, = exported(chord_ws({0: "C", 1: "F", 2: "G", 3: "Verse"}, kind=kind, export="markers"))
    assert named(mf)[:4] == [(0, "C"), (1, "F"), (2, "G"), (3, "Verse")]
    assert not any(m.type in ("text", "cue_marker") for t in mf.tracks for m in t)


def test_velocity_and_channel():
    ws = chord_ws({0: "C"})
    for channel, written in ((None, 0), (7, 6)):
        ws.tracks[0].export_channel = channel
        mf, = exported(ws)
        ons = [m for m in next(t for t in mf.tracks if t.name == "Chords (notes)") if m.type == "note_on" and m.velocity]
        assert {(m.velocity, m.channel) for m in ons} == {(80, written)}


def test_a_key_signature_goes_with_the_markers_or_with_the_notes_alone():
    extra = [(0, mido.MetaMessage("key_signature", key="G")), (0, mido.MetaMessage("copyright", text="Me"))]
    for export, holder in (("markers", "Chords"), ("both", "Chords"), ("blocks", "Chords")):
        mf, = exported(chord_ws({0: "C"}, export=export, extra=extra))
        holders = [t.name for t in mf.tracks if any(m.type in ("key_signature", "copyright") for m in t)]
        assert holders == [holder]


# -- X and silence -----------------------------------------------------------------

def test_an_x_where_the_chords_stop_before_the_song_does_and_none_at_the_very_end():
    mf, = exported(chord_ws({0: "C"}, end=8, bass=16))
    assert named(mf) == [(0, "C"), (8, "X")]
    mf, = exported(chord_ws({0: "C"}, end=16, bass=16))
    assert named(mf) == [(0, "C")]


def test_an_x_when_only_tempo_changes_follow_the_chords():
    ws = load(smf([conductor(PPQ, tempos=((0, 120), (20 * PPQ, 90))), track(marks({0: "C", 4: "F"}), "Chords")]))
    ws.tag_chords(ws.tracks[0].id)
    ws.tracks[0].chord_export = "both"
    ws.trim_clip(ws.tracks[0].clips[0].id, "end", F(8))
    mf, = exported(ws)
    assert length(mf) == 20 and named(mf) == [(0, "C"), (4, "F"), (8, "X")]
    assert_agree(mf)


def test_no_x_at_the_start_of_a_file_that_begins_in_silence():
    mf, = exported(chord_ws({4: "C"}, end=16, bass=16))
    assert named(mf) == [(4, "C")]


def test_an_x_at_a_gap_and_a_muted_clip():
    ws = chord_ws({0: "C", 8: "F"}, end=16, bass=16)
    trk = ws.tracks[0]
    right = ws.split_clip(trk.clips[0].id, F(4))
    assert named(exported(ws)[0]) == [(0, "C"), (4, "C"), (8, "F")]         # no X at the cut
    ws.trim_clip(right.id, "start", F(6))
    assert named(exported(ws)[0]) == [(0, "C"), (4, "X"), (6, "C"), (8, "F")]
    right.muted = True
    assert named(exported(ws)[0]) == [(0, "C"), (4, "X")]


def test_the_chord_in_force_is_written_at_a_range_start_x_included_and_text_not():
    ws = chord_ws({0: "C", 1: "Verse", 4: ["F", "G"], 8: "X", 12: "C"}, end=16)
    ws.ranges = [Range(F(2), F(3), "a"), Range(F(5), F(6), "b"), Range(F(9), F(13), "c")]
    a, b, c = exported(ws, ExportMode.SEPARATE)
    assert named(a) == [(0, "C")] and named(b) == [(0, "F"), (0, "G")] and named(c) == [(0, "X"), (3, "C")]
    for mf in (a, b, c):
        assert_agree(mf)


def test_joined_ranges_and_silence():
    ws = chord_ws({4: "C"}, end=8)
    silent, held = Range(F(10), F(12), "s"), Range(F(5), F(7), "c")
    ws.ranges = [held, silent]
    assert named(exported(ws, ExportMode.REBASE)[0]) == [(0, "C"), (2, "X")]
    ws.ranges = [Range(F(0), F(2), "before any chord"), held]
    assert named(exported(ws, ExportMode.REBASE)[0]) == [(2, "C")]


def test_a_range_that_starts_in_silence_after_a_chord_starts_with_an_x():
    ws = chord_ws({4: "C"}, end=8)
    ws.ranges = [Range(F(10), F(12), "after"), Range(F(5), F(7), "c")]
    assert named(exported(ws, ExportMode.REBASE)[0]) == [(0, "X"), (2, "C")]
    assert named(exported(ws, ExportMode.PRESERVE)[0]) == [(5, "C"), (7, "X"), (10, "X")]


def test_a_range_that_leaves_the_chord_track_out_is_silence():
    ws = chord_ws({0: "C"}, end=32)
    out = Range(F(4), F(8), "b", excluded={ws.tracks[0].id}, track_locked=True)
    ws.ranges = [Range(F(0), F(4), "a"), out, Range(F(8), F(12), "c")]
    mf, = exported(ws, ExportMode.REBASE)
    assert named(mf) == [(0, "C"), (4, "X"), (8, "C")] and list(blocks(mf)) == [(0, 4), (8, 12)]
    mf, = exported(ws, ExportMode.PRESERVE)
    assert named(mf) == [(0, "C"), (4, "X"), (8, "C")]
    names = [[t.name for t in mf.tracks] for mf in exported(ws, ExportMode.SEPARATE)]
    assert all("Chords (notes)" in n for n in (names[0], names[2]))
    assert not any("Chords" in n for n in names[1])                          # neither of Both's tracks


def test_keep_positions_puts_an_x_where_a_range_ends():
    ws = chord_ws({0: "C"}, end=32)
    ws.ranges = [Range(F(2), F(4), "a"), Range(F(8), F(12), "b")]
    mf, = exported(ws, ExportMode.PRESERVE)
    assert named(mf) == [(2, "C"), (4, "X"), (8, "C")]


def test_chords_moved_before_bar_1_do_not_pile_up_on_it():
    ws = chord_ws({0: "C", 4: "F", 8: "G"}, end=12)
    ws.tracks[0].clips[0].offset = F(-6)
    mf, = exported(ws)
    assert named(mf) == [(0, "F"), (2, "G"), (6, "X")]
    assert blocks(mf) == {(0, 2): voicing([F_]), (2, 6): voicing([G])}


def test_what_counts_as_something_to_export():
    ws = chord_ws({0: "C", 8: "X", 12: "Verse", 14: "F", 15: "G"}, end=20)
    trk = ws.tracks[0]
    for form in chords.EXPORTS:
        trk.chord_export = form
        assert has_own_events(trk)
        assert has_own_events(trk, F(4), F(6))                               # under a held chord
        assert not has_own_events(trk, F(9), F(11))                          # only an X
        assert not has_own_events(trk, F(24), F(28))                         # silence
        assert has_own_events(trk, F(11), F(13)) == (form != "blocks")       # other text


def test_block_chords_without_notes_are_nothing_to_export():
    ws = chord_ws({0: "X"}, export="blocks", bass=0)
    assert not has_own_events(ws.tracks[0])
    ws.tracks[0].chord_export = "markers"
    assert has_own_events(ws.tracks[0])
    ws = chord_ws({0: "X"}, export="blocks", bass=0, extra=[(0, mido.MetaMessage("key_signature", key="G"))])
    assert has_own_events(ws.tracks[0])


def test_trim_silence():
    held = Range(F(4), F(8), "held")
    ws = chord_ws({2: "C"}, end=32, bass=0, export="markers")
    ws.ranges = [held]
    mf, = exported(ws, ExportMode.REBASE, trim=True)
    assert named(mf) == [(0, "C")] and length(mf) == 4                       # names alone: its full length
    ws.ranges = [Range(F(0), F(4), "start")]
    assert length(exported(ws, ExportMode.REBASE, trim=True)[0]) == 4
    ws.tracks[0].chord_export = "blocks"
    mf, = exported(ws, ExportMode.REBASE, trim=True)
    assert length(mf) == 2 and list(blocks(mf, "Chords")) == [(0, 2)]        # block chords are content
    ws = chord_ws({0: "C", 4: "X"}, end=32, bass=0, export="markers")
    ws.ranges = [Range(F(8), F(12), "silent"), Range(F(0), F(2), "c")]
    assert length(exported(ws, ExportMode.REBASE, trim=True)[0]) == 2        # only an X: the range goes


# -- names and notes agree ---------------------------------------------------------

def random_ws(rng):
    ws = chord_ws({0: "C"}, end=4, bass=rng.choice([0, 20, 60]))
    source = ws.sources[0]
    trk = ws.tracks[0]
    trk.clips.clear()
    at = F(rng.randrange(4))
    for _ in range(rng.randrange(1, 6)):
        span = rng.randrange(2, 14)
        names = {}
        for _ in range(rng.randrange(1, 6)):
            names.setdefault(F(rng.randrange(span * 2), 2), []).append(rng.choice(["C", "Am", "F/A", "G7", "X", "X", "Verse", "D♭"]))
        clip = load(smf([conductor(PPQ), track(marks(names), "x")])).tracks[0].clips[0]
        clip = Clip(new_id(), events=clip.events, length=F(span), source_id=source.id)
        if rng.random() < .5:
            clip.trim_start = F(rng.randrange(span), 1)
            clip.trim_end = clip.trim_start + F(rng.randrange(1, 2 * int(span - clip.trim_start) + 1), 2)
        clip.offset = at - clip.trim_start
        clip.muted = rng.random() < .2
        trk.clips.append(clip)
        at = clip.end + rng.choice([0, 0, 1, 3])
    for _ in range(rng.randrange(1, 5)):
        a = F(rng.randrange(60), 2)
        ws.ranges.append(Range(a, a + F(rng.randrange(1, 24), 2), excluded={trk.id} if rng.random() < .25 else set(),
                               track_locked=True))
    return ws


@pytest.mark.parametrize("seed", range(150))
def test_names_and_notes_agree(seed):
    ws = random_ws(random.Random(seed))
    trk = ws.tracks[0]
    for mode in ExportMode:
        for trim in (False, True):
            trk.chord_export = "both"
            both = exported(ws, mode, trim=trim)
            for mf in both:
                assert_agree(mf)
            if trim:
                continue                        # names alone keep a range's full length
            trk.chord_export = "markers"
            alone = by_label(ws, mode)
            trk.chord_export = "blocks"
            notes = by_label(ws, mode)
            trk.chord_export = "both"
            pairs = by_label(ws, mode)
            assert set(pairs) == set(alone) | set(notes)        # a file is there if either half has something
            nothing = mido.MidiFile()
            for label, b in pairs.items():
                m, n = alone.get(label, nothing), notes.get(label, nothing)
                assert named(b, left_out=True) == named(m, left_out=True)
                assert blocks(b, left_out=True) == blocks(n, "Chords", left_out=True)


# -- sessions ----------------------------------------------------------------------

def test_a_version_6_session_opens_and_exports_as_it_did():
    data = json.loads((FIXTURES / "session-v6.json").read_text())
    assert data["schema_version"] == 6
    ws = load(smf([conductor(PPQ)]))
    ws.restore(decode(data).workspace)
    assert not any(t.is_chords or t.chord_place is not None for t in ws.tracks)
    assert {t.chord_export for t in ws.tracks} == {"markers"} and {s.song_length for s in ws.sources} == {None}
    # The two range files were captured again when exports began to leave out empty tracks; nothing else changed.
    before = json.loads((FIXTURES / "session-v6-exports.json").read_text())
    for mode in ExportMode:
        assert [[r.label, to_bytes(r.midi).hex()] for r in build_exports(ws, ExportOptions(mode=mode))] == before[mode.value]


def test_a_session_keeps_the_chord_fields_and_version_7_is_refused():
    ws = chord_ws({0: "C", 4: "F"}, end=4)
    trk = ws.tracks[0]
    ws.tracks.reverse()                                 # as if saved partway through a drag
    data = json.loads(json.dumps(encode(Session(ws.snapshot(), {}))))
    assert data["schema_version"] == SCHEMA_VERSION
    back = decode(data).workspace
    assert back["tracks"][0].name == "Chords"
    assert (back["tracks"][0].is_chords, back["tracks"][0].chord_export, back["tracks"][0].chord_place) == (True, "both", 0)
    assert back["sources"][0].song_length == ws.sources[0].song_length == 32
    assert back["tracks"][0].clips[0].length == trk.clips[0].length == 32
    with pytest.raises(ValueError):
        decode({**data, "schema_version": 7})
    record = next(t for t in data["workspace"]["tracks"] if t["data"]["is_chords"])["data"]
    for key, bad in (("chord_export", "chords"), ("is_chords", 1), ("chord_place", -1)):
        good, record[key] = record[key], bad
        with pytest.raises(ValueError):
            decode(data)
        record[key] = good
