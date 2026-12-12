"""Chord track, Part A (docs/plans/0.6.0/chord-track.md): the name parser and voicing, the 75% tagging
rule, ordering, block-chord export (whole, ranges, per-range drag-out), the session schema and mirror
carry-over. The window tests are in test_chord_track_ui.py."""
import json
from fractions import Fraction as F

import mido
import pytest

from helpers import conductor, load, notes_of, smf, track, track_by_name
from midi_interchange.core import chords
from midi_interchange.core.chords import NO_CHORD, parse_chord, voicing
from midi_interchange.core.document import Workspace
from midi_interchange.core.export_smf import ExportMode, ExportOptions, build_exports, export_tracks
from midi_interchange.core.import_result import ImportResult
from midi_interchange.core.import_smf import import_smf_bytes
from midi_interchange.core.mirror import carry_over
from midi_interchange.core.ranges import Range
from midi_interchange.core.session import SCHEMA_VERSION, Session, decode, encode

BEAT = 480


def mk(kind, text):
    return mido.MetaMessage(kind, text=text)


def chord_events(*items, kind='marker'):
    """items: (beat, text)."""
    return [(int(beat * BEAT), mk(kind, text)) for beat, text in items]


def chord_song(*items, name='Chords', kind='marker', end=None):
    trk = track(chord_events(*items, kind=kind), name)
    if end is not None:
        trk[-1] = mido.MetaMessage('end_of_track', time=int(end * BEAT) - sum(m.time for m in trk[:-1]))
    return smf([conductor(BEAT), trk])


def workspace(*items, kind='marker', end=None):
    ws = load(chord_song(*items, kind=kind, end=end))
    return ws, ws.tracks[0]


def tag(ws, t, mode='text'):
    assert chords.tag_problem(t) is None
    ws.set_chord_role(t.id, True)
    t.chord_export = mode


def pitches_of(mf, name='Chords'):
    return [(s, e, p) for s, e, _c, p in notes_of(track_by_name(mf, name), mf.ticks_per_beat)]


def track_names(mf):
    return [next(m.name for m in tr if m.type == 'track_name') for tr in mf.tracks[1:]]


# ---------------------------------------------------------------- parser and voicing

@pytest.mark.parametrize('text, root, tones', [
    ('C', 0, (4, 7)), ('Cm', 0, (3, 7)), ('C7', 0, (4, 7, 10)), ('Cmaj7', 0, (4, 7, 11)),
    ('Cm7', 0, (3, 7, 10)), ('Cm7b5', 0, (3, 6, 10)), ('Cdim', 0, (3, 6)), ('Caug', 0, (4, 8)),
    ('Csus4', 0, (5, 7)), ('C#m', 1, (3, 7)), ('Dbm', 1, (3, 7)),
    # notations beyond Cubase's
    ('CM7', 0, (4, 7, 11)), ('C△7', 0, (4, 7, 11)), ('Cmaj', 0, (4, 7)), ('CM', 0, (4, 7)),
    ('C-', 0, (3, 7)), ('Cmin', 0, (3, 7)), ('Cmin7', 0, (3, 7, 10)), ('C-7', 0, (3, 7, 10)),
    ('C+', 0, (4, 8)), ('C°', 0, (3, 6)), ('Cdim7', 0, (3, 6, 9)), ('C°7', 0, (3, 6, 9)),
    ('Cø', 0, (3, 6, 10)), ('Csus', 0, (5, 7)), ('Csus2', 0, (2, 7)), ('C7sus4', 0, (5, 7, 10)),
    ('C7b9', 0, (4, 7, 10, 13)), ('C7#9', 0, (4, 7, 10, 15)), ('C7#11', 0, (4, 7, 10, 18)),
    ('C7(b9)', 0, (4, 7, 10, 13)), ('Cadd9', 0, (4, 7, 14)), ('C6', 0, (4, 7, 9)),
    ('C69', 0, (4, 7, 9, 14)), ('C6/9', 0, (4, 7, 9, 14)), ('C9', 0, (4, 7, 10, 14)),
    ('C13', 0, (4, 7, 10, 14, 21)), ('Cmaj9', 0, (4, 7, 11, 14)), ('Cm11', 0, (3, 7, 10, 14, 17)),
    ('CmM7', 0, (3, 7, 11)), ('Cm(maj7)', 0, (3, 7, 11)), ('C5', 0, (7,)),
    ('C7b5', 0, (4, 6, 10)), ('C7#5', 0, (4, 8, 10)),
    ('C♯m', 1, (3, 7)), ('E♭', 3, (4, 7)), ('e♭m7', 3, (3, 7, 10)), ('bb', 10, (4, 7)), ('ab7', 8, (4, 7, 10)),
    ('  Am  ', 9, (3, 7)),
])
def test_parser_reads_common_notations(text, root, tones):
    c = parse_chord(text)
    assert c is not None and (c.root, c.intervals, c.bass) == (root, tones, None)


@pytest.mark.parametrize('text', ['X', 'x', 'N.C.', 'NC', 'N.C', ' n.c. '])
def test_no_chord_spellings(text):
    assert parse_chord(text) == NO_CHORD and NO_CHORD.is_none and voicing(NO_CHORD) == ()


@pytest.mark.parametrize('text', ['', 'Verse', 'Chorus', 'Intro', 'Bridge', 'End', 'Fade out', 'H', 'C/', 'C/H',
                                  'Csus9', 'Cmaj7x', 'C7b', 'Cm(maj)', 'Z7', '1', 'C#H', 'Cdim8'])
def test_unknown_text_is_skipped_not_guessed(text):
    assert parse_chord(text) is None


def test_slash_chord_keeps_its_bass_note():
    c = parse_chord('C/E')
    assert (c.root, c.intervals, c.bass) == (0, (4, 7), 4)
    assert parse_chord('Dm7/G').bass == 7
    assert parse_chord('C6/9').bass is None            # 6/9 is a chord, not a slash chord


@pytest.mark.parametrize('text, notes', [
    # every chord has one bass note an octave below its root; a slash chord's bass note replaces it
    ('C', (48, 60, 64, 67)), ('Cm7', (48, 60, 63, 67, 70)), ('Cadd9', (48, 60, 64, 67, 74)),
    ('C13', (48, 60, 64, 67, 70, 74, 81)),
    ('F', (53, 65, 69, 72)),                           # roots sit in F#2..F3
    ('F#', (42, 54, 58, 61)), ('B', (47, 59, 63, 66)), ('Bb', (46, 58, 62, 65)),
    ('C/E', (52, 60, 64, 67)),                         # slash bass in the octave below the root
    ('C/C', (48, 60, 64, 67)), ('Dm7/G', (55, 62, 65, 69, 72)),
])
def test_fixed_voicing(text, notes):
    assert voicing(parse_chord(text)) == notes


def test_voicing_is_always_inside_midi_range():
    for root in 'CDEFGAB':
        for q in ('', 'm', '7', '13', 'maj9', 'm11', '7#11', 'dim7', 'aug', '/E'):
            for n in voicing(parse_chord(root + q)):
                assert 0 <= n <= 127


# ---------------------------------------------------------------- the tagging rule

def test_75_percent_rule_counts_x_and_refuses_with_the_numbers():
    # 3 of 4 = exactly 75%: allowed (X counts)
    _ws, t = workspace((0, 'C'), (1, 'X'), (2, 'G'), (3, 'Verse'))
    assert chords.count_chord_names(chords.track_events(t)) == (3, 4)
    assert chords.tag_problem(t) is None
    _ws, t = workspace((0, 'C'), (1, 'Verse'), (2, 'Chorus'), (3, 'G'))
    assert chords.tag_problem(t) == 'Only 2 of 4 events are chord names'


def test_tag_needs_only_markers_or_text_events():
    _ws, t = workspace((0, 'C'), (1, 'G'), kind='text')
    assert chords.tag_problem(t) is None                          # text events qualify too
    _ws, t = workspace((0, 'C'), (1, 'G'), kind='lyrics')
    assert 'markers or text' in chords.tag_problem(t)
    ev = chord_events((0, 'C'), (1, 'G')) + [(0, mido.Message('note_on', note=60, velocity=90)),
                                             (240, mido.Message('note_off', note=60))]
    ws = load(smf([conductor(BEAT), track(ev, 'Mixed')]))
    assert 'markers or text' in chords.tag_problem(ws.tracks[0])


def test_controller_refusal_is_said_in_the_status_message_and_changes_nothing():
    from midi_interchange.ui.controller import Controller
    ctl = Controller()
    ctl.ws = load(chord_song((0, 'Verse'), (1, 'Chorus'), (2, 'C')))
    said = []
    ctl.message.connect(said.append)
    t = ctl.ws.tracks[0]
    assert ctl.set_chord_track(t.id, True) is False
    assert said == ['Only 1 of 3 events are chord names'] and not t.is_chords and not ctl.can_undo()


# ---------------------------------------------------------------- ordering

def three():
    ws = Workspace()
    for name in 'ABC':
        ws.add_import(*import_smf_bytes(chord_song((0, 'C'), (1, 'G'), name=name), f'{name}.mid'))
    return ws, ws.tracks[:]


def names(ws):
    return [t.name for t in ws.tracks]


def test_tagged_track_goes_to_the_top_and_untagging_puts_it_back():
    ws, (a, b, c) = three()
    ws.set_chord_role(c.id, True)
    assert names(ws) == ['C', 'A', 'B']
    ws.set_chord_role(c.id, False)
    assert names(ws) == ['A', 'B', 'C'] and c.chord_origin is None and c.role is None
    ws.set_chord_role(b.id, True)
    ws.set_chord_role(a.id, True)
    assert names(ws) == ['B', 'A', 'C']                           # several chord tracks keep their order
    ws.set_chord_role(b.id, False)
    assert names(ws) == ['A', 'B', 'C']


def test_nothing_can_be_placed_above_a_chord_track_and_chord_tracks_reorder_among_themselves():
    ws, (a, b, c) = three()
    ws.set_chord_role(b.id, True)
    ws.set_chord_role(c.id, True)                                 # B, C, A
    ws.move_track(a.id, 0)
    assert names(ws) == ['B', 'C', 'A']
    ws.move_track(c.id, 0)
    assert names(ws) == ['C', 'B', 'A']
    ws.move_track(c.id, 9)                                        # can't go below the others
    assert names(ws) == ['B', 'C', 'A']


def test_controller_move_respects_the_chord_rule_and_makes_no_step_for_a_blocked_move():
    from midi_interchange.ui.controller import Controller
    ctl = Controller()
    ctl.ws, (a, b, c) = three()
    assert ctl.set_chord_track(b.id, True)
    ctl.undo()
    assert not ctl.ws.track(b.id).is_chords and names(ctl.ws) == ['A', 'B', 'C']
    ctl.redo()
    assert names(ctl.ws) == ['B', 'A', 'C']
    ctl.move_track(c.id, 0)
    assert names(ctl.ws) == ['B', 'C', 'A']
    steps = len(ctl._undo)
    ctl.move_track(c.id, 0)                                       # already as far up as it may go
    assert len(ctl._undo) == steps


def test_added_and_restored_tracks_keep_chord_tracks_on_top():
    ws, (a, b, c) = three()
    ws.set_chord_role(c.id, True)
    snap = ws.snapshot()
    ws.add_import(*import_smf_bytes(chord_song((0, 'C'), name='D'), 'D.mid'))
    assert names(ws) == ['C', 'A', 'B', 'D']
    ws.restore(snap)
    assert names(ws) == ['C', 'A', 'B']
    ws.restore({**snap, 'tracks': [t.copy() for t in reversed(snap['tracks'])]})
    assert names(ws)[0] == 'C'


def test_exports_put_chord_tracks_first_whatever_the_selection():
    ws, (a, b, c) = three()
    ws.set_chord_role(c.id, True)
    ws.tracks = [a, b, c]                                         # even a list that was left unsorted
    assert [t.name for t in export_tracks(ws)] == ['C', 'A', 'B']
    assert [t.name for t in export_tracks(ws, [a.id, c.id])] == ['C', 'A']
    mf = build_exports(ws, ExportOptions())[0].midi
    assert track_names(mf) == ['C', 'A', 'B']


# ---------------------------------------------------------------- export

def test_text_mode_is_the_default_and_round_trips_unchanged():
    items = ((0, 'C'), (4, 'Am7'), (8, 'Verse'), (9, 'X'))
    ws, t = workspace(*items)
    plain = build_exports(ws, ExportOptions())[0].midi
    tag(ws, t)
    assert t.chord_export == 'text'
    tagged = build_exports(ws, ExportOptions())[0].midi
    assert [m.dict() for m in tagged.tracks[1]] == [m.dict() for m in plain.tracks[1]]
    kinds = [(m.type, m.text) for m in tagged.tracks[1] if m.type == 'marker']
    assert kinds == [('marker', text) for _b, text in items]


def test_text_events_are_written_as_markers():
    ws, t = workspace((0, 'C'), (4, 'G'), kind='text')
    tag(ws, t)
    mf = build_exports(ws, ExportOptions())[0].midi
    assert [(m.type, m.text) for m in mf.tracks[1] if m.type in ('text', 'marker')] == [
        ('marker', 'C'), ('marker', 'G')]


def test_block_chords_each_held_to_the_next_with_x_and_the_end_silent():
    ws, t = workspace((0, 'C'), (4, 'Am'), (8, 'X'), (10, 'G'), end=12)
    tag(ws, t, 'blocks')
    mf = build_exports(ws, ExportOptions())[0].midi
    got = pitches_of(mf)
    assert [(s, e) for s, e, p in got if p == 60 and s == 0] == [(0, 4)]
    assert {p for s, e, p in got if s == 0} == {48, 60, 64, 67}      # root bass note below the chord
    assert {p for s, e, p in got if s == 4} == {45, 57, 60, 64} and {e for s, e, p in got if s == 4} == {8}
    assert not [1 for s, e, p in got if 8 <= s < 10]               # X: silence
    assert {(s, e) for s, e, p in got if s == 10} == {(10, 12)}      # the last runs to the clip's end
    assert {p for s, e, p in got if s == 10} == {43, 55, 59, 62}
    msgs = [m for m in track_by_name(mf, 'Chords') if m.type == 'note_on']
    assert {m.velocity for m in msgs} == {80} and {m.channel for m in msgs} == {0}
    assert not [m for m in track_by_name(mf, 'Chords') if m.type == 'marker']     # the text is not written


def test_block_chords_use_the_tracks_export_channel_and_skip_unparsed_names():
    ws, t = workspace((0, 'C'), (1, 'Verse'), (2, 'G'), (3, 'Am'), (4, 'F'), end=6)
    tag(ws, t, 'blocks')
    t.export_channel = 5
    mf = build_exports(ws, ExportOptions())[0].midi
    ons = [m for m in track_by_name(mf, 'Chords') if m.type == 'note_on']
    assert {m.channel for m in ons} == {4}
    got = pitches_of(mf)
    assert {(s, e) for s, e, p in got if s == 0} == {(0, 2)}       # "Verse" is ignored: C holds to G
    assert chords.unparsed_count([t]) == 1
    t.chord_export = 'text'
    assert chords.unparsed_count([t]) == 0


def test_block_chords_honour_mute_and_solo():
    ws, t = workspace((0, 'C'), (2, 'G'), end=4)
    ws.add_import(*import_smf_bytes(chord_song((0, 'F'), name='Other'), 'o.mid'))
    other = ws.tracks[1]
    tag(ws, t, 'blocks')
    t.muted = True
    assert track_names(build_exports(ws, ExportOptions())[0].midi) == ['Other']
    t.muted = False
    other.soloed = True
    assert [x.name for x in ws.global_tracks()] == ['Other']
    assert track_names(build_exports(ws, ExportOptions())[0].midi) == ['Other']


def ranged(ws, *spans, mode):
    ws.ranges = [Range(F(s), F(e)) for s, e in spans]
    return build_exports(ws, ExportOptions(mode=mode))


def test_block_chords_in_range_exports_follow_the_note_edge_rules():
    ws, t = workspace((0, 'C'), (4, 'Am'), (8, 'G'), end=12)
    tag(ws, t, 'blocks')
    [res] = ranged(ws, (2, 6), mode=ExportMode.PRESERVE)
    got = pitches_of(res.midi)
    assert {(s, e) for s, e, p in got if p == 60 and s == 2} == {(2, 4)}        # C cut to the range start
    assert {(s, e) for s, e, p in got if p == 57} == {(4, 6)}                     # Am cut at the range end
    assert all(e <= 6 for _s, e, _p in got)
    [res] = ranged(ws, (2, 6), mode=ExportMode.REBASE)
    assert {(s, e) for s, e, p in pitches_of(res.midi) if p == 60 and s == 0} == {(0, 2)}      # rebased to bar 1
    no_partial = build_exports(ws, ExportOptions(mode=ExportMode.REBASE, partial_notes=False))[0].midi
    assert 60 not in {p for s, _e, p in pitches_of(no_partial) if s == 0}          # the chord started before it
    two = ranged(ws, (0, 4), (8, 12), mode=ExportMode.SEPARATE)
    assert len(two) == 2
    assert {p for s, e, p in pitches_of(two[1].midi) if s == 0} == {43, 55, 59, 62}


def test_chord_track_in_two_ranges_rebased_end_to_end():
    ws, t = workspace((0, 'C'), (4, 'Am'), (8, 'G'), end=12)
    tag(ws, t, 'blocks')
    [res] = ranged(ws, (0, 4), (8, 12), mode=ExportMode.REBASE)
    got = pitches_of(res.midi)
    assert {(s, e) for s, e, p in got if p == 60} == {(0, 4)}
    assert {(s, e) for s, e, p in got if p == 55} == {(4, 8)}


def test_block_chords_in_the_per_range_drag_out_and_the_status_count():
    from midi_interchange.ui.controller import Controller
    ctl = Controller()
    ctl.ws = load(chord_song((0, 'C'), (1, 'Verse'), (4, 'Am'), (5, 'G'), end=8))
    t = ctl.ws.tracks[0]
    assert ctl.set_chord_track(t.id, True)
    ctl.set_chord_export(t.id, 'blocks')
    r = ctl.add_range(F(0), F(4))
    said = []
    ctl.message.connect(said.append)
    results, _label = ctl.build_range_export(r.id)
    assert {(s, e) for s, e, p in pitches_of(results[0].midi) if p == 60 and s == 0} == {(0, 4)}
    assert said and '1 event' in said[0]
    said.clear()
    ctl.build_exports()
    assert said and '1 event' in said[0]
    ctl.set_chord_export(t.id, 'text')
    said.clear()
    ctl.build_exports()
    assert not said


def test_trim_counts_block_chords_as_content():
    ws, t = workspace((2, 'C'), (4, 'G'), end=6)
    tag(ws, t, 'blocks')
    mf = build_exports(ws, ExportOptions(trim=True))[0].midi
    assert {(s, e) for s, e, p in pitches_of(mf) if p == 60} == {(0, 2)}


def test_clip_trims_and_muted_clips_limit_block_chords():
    ws, t = workspace((0, 'C'), (4, 'G'), end=8)
    tag(ws, t, 'blocks')
    clip = t.clips[0]
    ws.trim_clip(clip.id, 'end', F(6))
    got = pitches_of(build_exports(ws, ExportOptions())[0].midi)
    assert {(s, e) for s, e, p in got if p == 55} == {(4, 6)}
    clip.muted = True
    assert not [m for m in build_exports(ws, ExportOptions())[0].midi.tracks[1] if m.type == 'note_on']


# ---------------------------------------------------------------- export both

def test_both_writes_the_events_and_the_block_chords_on_a_second_track():
    items = ((0, 'C'), (4, 'Am7'), (8, 'Verse'), (9, 'X'), (10, 'G'))
    ws, t = workspace(*items, end=12)
    tag(ws, t, 'both')
    mf = build_exports(ws, ExportOptions())[0].midi
    assert track_names(mf) == ['Chords', 'Chords (notes)']                    # the events first, the notes right after
    events = [(m.type, m.text) for m in track_by_name(mf, 'Chords') if m.type == 'marker']
    assert events == [('marker', text) for _b, text in items]                  # as they came, Verse and X included
    assert not [m for m in track_by_name(mf, 'Chords') if m.type == 'note_on']
    assert not [m for m in track_by_name(mf, 'Chords (notes)') if m.type == 'marker']
    got = pitches_of(mf, 'Chords (notes)')
    blocks = build_exports(_blocks_copy(items), ExportOptions())[0].midi
    assert got == pitches_of(blocks)                                           # the same notes as block chords alone
    assert {p for s, e, p in got if s == 0} == {48, 60, 64, 67}
    assert (4, 10) not in {(s, e) for s, e, p in got}                          # Am7 holds through the skipped Verse
    assert {(s, e) for s, e, p in got if p == 57} == {(4, 9)}                  # ... to the X
    assert {(s, e) for s, e, p in got if s == 10} == {(10, 12)}                # the last runs to the clip's end


def _blocks_copy(items, end=12):
    ws, t = workspace(*items, end=end)
    tag(ws, t, 'blocks')
    return ws


def test_both_writes_markers_and_puts_the_export_channel_on_the_notes_only():
    ws, t = workspace((0, 'C'), (4, 'G'), kind='text', end=8)
    tag(ws, t, 'both')
    t.export_channel = 5
    mf = build_exports(ws, ExportOptions())[0].midi
    assert [(m.type, m.text) for m in track_by_name(mf, 'Chords') if m.type in ('text', 'marker')] == [
        ('marker', 'C'), ('marker', 'G')]
    assert {m.channel for m in track_by_name(mf, 'Chords (notes)') if m.type == 'note_on'} == {4}


def marker_beats(mf, name='Chords'):
    """(beat, text) of a track's marker and text events."""
    out, t = [], 0
    for m in track_by_name(mf, name):
        t += m.time
        if m.type in ('marker', 'text'):
            out.append((F(t, mf.ticks_per_beat), m.text))
    return out


def test_text_events_in_a_range_carry_the_chord_in_force_at_the_range_start():
    ws, t = workspace((0, 'C'), (4, 'Am'), (8, 'G'), end=12)          # text is the default export
    tag(ws, t)
    for mode, lo in ((ExportMode.PRESERVE, 2), (ExportMode.REBASE, 0)):
        [res] = ranged(ws, (2, 6), mode=mode)
        assert marker_beats(res.midi) == [(lo, 'C'), (lo + 2, 'Am')]
    [res] = ranged(ws, (5, 9), mode=ExportMode.PRESERVE)
    assert marker_beats(res.midi) == [(5, 'Am'), (8, 'G')]            # the latest one before the start


def test_the_carried_chord_matches_the_block_chords_of_the_same_range():
    ws, t = workspace((0, 'C'), (4, 'Am'), (8, 'G'), end=12)
    tag(ws, t)
    [text] = ranged(ws, (2, 6), mode=ExportMode.PRESERVE)
    tag(ws, t, 'blocks')
    [blocks] = ranged(ws, (2, 6), mode=ExportMode.PRESERVE)
    first = min(s for s, _e, _p in pitches_of(blocks.midi, 'Chords'))
    assert marker_beats(text.midi)[0][0] == first == 2


def test_a_chord_that_starts_exactly_at_the_range_start_is_not_doubled():
    ws, t = workspace((0, 'C'), (4, 'Am'), (8, 'G'), end=12)
    tag(ws, t)
    [res] = ranged(ws, (4, 8), mode=ExportMode.PRESERVE)
    assert marker_beats(res.midi) == [(4, 'Am')]


def test_a_no_chord_in_force_at_the_range_start_is_carried_and_non_chord_text_is_not():
    ws, t = workspace((0, 'C'), (2, 'X'), (6, 'Dm'), end=12)
    tag(ws, t)
    [res] = ranged(ws, (3, 8), mode=ExportMode.PRESERVE)
    assert marker_beats(res.midi) == [(3, 'X'), (6, 'Dm')]
    ws, t = workspace((0, 'C'), (1, 'Verse'), (5, 'F'), (6, 'Dm'), end=12)
    tag(ws, t)
    [res] = ranged(ws, (3, 8), mode=ExportMode.PRESERVE)
    assert marker_beats(res.midi) == [(3, 'C'), (5, 'F'), (6, 'Dm')]            # Verse is not a chord: C is still in force


def test_a_range_before_the_first_chord_carries_nothing():
    ws, t = workspace((4, 'Am'), (8, 'G'), end=12)
    tag(ws, t)
    [res] = ranged(ws, (0, 6), mode=ExportMode.PRESERVE)
    assert marker_beats(res.midi) == [(4, 'Am')]


def test_an_untagged_track_in_a_range_carries_no_markers():
    ws, t = workspace((0, 'C'), (4, 'Am'), (8, 'G'), end=12)
    [res] = ranged(ws, (2, 6), mode=ExportMode.PRESERVE)
    assert marker_beats(res.midi, t.name) == [(4, 'Am')]


def test_both_in_range_exports_cuts_the_notes_and_the_events_as_each_is_cut_alone():
    ws, t = workspace((0, 'C'), (4, 'Am'), (8, 'G'), end=12)
    tag(ws, t, 'both')
    for mode in (ExportMode.PRESERVE, ExportMode.REBASE):
        [res] = ranged(ws, (2, 6), mode=mode)
        assert track_names(res.midi) == ['Chords', 'Chords (notes)']
        got = pitches_of(res.midi, 'Chords (notes)')
        lo = 2 if mode is ExportMode.PRESERVE else 0
        assert {(s, e) for s, e, p in got if p == 48} == {(lo, lo + 2)}         # C (its bass) cut to the range start
        assert {(s, e) for s, e, p in got if p == 45} == {(lo + 2, lo + 4)}     # Am (its bass) cut at the range end
        assert marker_beats(res.midi, 'Chords') == [(lo, 'C'), (lo + 2, 'Am')]   # C is carried to the range start
    two = ranged(ws, (0, 4), (8, 12), mode=ExportMode.SEPARATE)
    assert len(two) == 2 and all(track_names(r.midi) == ['Chords', 'Chords (notes)'] for r in two)


def test_both_honours_mute_and_a_range_that_excludes_the_track():
    ws, t = workspace((0, 'C'), (2, 'G'), end=4)
    ws.add_import(*import_smf_bytes(chord_song((0, 'F'), name='Other'), 'o.mid'))
    tag(ws, t, 'both')
    t.muted = True
    assert track_names(build_exports(ws, ExportOptions())[0].midi) == ['Other']
    t.muted = False
    ws.ranges = [Range(F(0), F(2))]
    ws.ranges[0].excluded = {t.id}
    ws.ranges[0].track_locked = True
    [res] = build_exports(ws, ExportOptions(mode=ExportMode.REBASE))
    assert 'Chords (notes)' not in track_names(res.midi)


def test_both_counts_skipped_names_and_takes_part_in_trim():
    ws, t = workspace((4, 'C'), (8, 'Verse'), (9, 'G'), (10, 'Am'), (11, 'F'), end=12)
    tag(ws, t, 'both')
    assert chords.unparsed_count([t]) == 1
    ws.ranges = [Range(F(0), F(12))]
    [res] = build_exports(ws, ExportOptions(mode=ExportMode.REBASE, trim=True))
    got = pitches_of(res.midi, 'Chords (notes)')
    assert min(s for s, e, p in got) == 0                                      # the lead-in before the first chord is trimmed


def test_untagged_marker_track_exports_as_before():
    ws, t = workspace((0, 'C'), (4, 'G'), end=8)
    t.chord_export = 'blocks'                                    # only means something while tagged
    mf = build_exports(ws, ExportOptions())[0].midi
    assert [m.text for m in mf.tracks[1] if m.type == 'marker'] == ['C', 'G']


# ---------------------------------------------------------------- session

def test_schema_7_roundtrips_role_mode_and_position():
    ws, (a, b, c) = three()
    ws.set_chord_role(c.id, True)
    c.chord_export = 'blocks'
    saved = decode(json.loads(json.dumps(encode(Session(ws.snapshot(), {}))))).workspace
    assert SCHEMA_VERSION == 7
    assert [(t.name, t.role, t.chord_export, t.chord_origin) for t in saved['tracks']] == [
        ('C', 'chords', 'blocks', 2), ('A', None, 'text', None), ('B', None, 'text', None)]
    c.chord_export = 'both'
    again = decode(json.loads(json.dumps(encode(Session(ws.snapshot(), {}))))).workspace
    assert again['tracks'][0].chord_export == 'both'


@pytest.mark.parametrize('edit', [
    lambda r: r.__setitem__('role', 'drums'),
    lambda r: r.__setitem__('role', 5),
    lambda r: r.__setitem__('chord_export', 'notes'),
    lambda r: r.__setitem__('chord_origin', 3),              # a position without the role
    lambda r: r.__setitem__('chord_origin', -1),
    lambda r: r.pop('chord_export'),
])
def test_session_rejects_bad_chord_fields(edit):
    ws, (a, b, c) = three()
    data = json.loads(json.dumps(encode(Session(ws.snapshot(), {}))))
    edit(data['workspace']['tracks'][0]['data'])
    with pytest.raises(ValueError):
        decode(data)


def test_a_chord_position_must_be_sane():
    ws, (a, b, c) = three()
    ws.set_chord_role(c.id, True)
    data = json.loads(json.dumps(encode(Session(ws.snapshot(), {}))))
    data['workspace']['tracks'][0]['data']['chord_origin'] = 10**9
    with pytest.raises(ValueError):
        decode(data)


def test_schema_6_tracks_read_as_not_chord_tracks():
    ws, _t = three()
    data = json.loads(json.dumps(encode(Session(ws.snapshot(), {}))))
    data['schema_version'] = 6
    for rec in data['workspace']['tracks']:
        for name in ('role', 'chord_export', 'chord_origin'):
            del rec['data'][name]
    restored = decode(data).workspace['tracks']
    assert [(t.role, t.chord_export, t.chord_origin) for t in restored] == [(None, 'text', None)] * 3
    data['workspace']['tracks'][0]['data']['role'] = None      # a schema-6 track must not carry the new fields
    with pytest.raises(ValueError):
        decode(data)


# ---------------------------------------------------------------- mirror

def reimport(ws, data):
    src, tracks = import_smf_bytes(data, 'song.mid')
    snap, counts, _state = carry_over(ws, ImportResult(src, tracks), {})
    fresh = Workspace()
    fresh.restore(snap)
    return fresh, counts


def short(pitch):
    return [(0, mido.Message('note_on', note=pitch, velocity=90)), (480, mido.Message('note_off', note=pitch))]


def test_role_mode_and_position_survive_a_mirror_reimport_on_the_matched_track():
    ws = Workspace()
    for name in ('Bass', 'Chords', 'Lead'):
        ev = chord_events((0, 'C'), (4, 'G')) if name == 'Chords' else short(40)
        ws.add_import(*import_smf_bytes(smf([conductor(BEAT), track(ev, name)]), f'{name}.mid'))
    chords_track = next(t for t in ws.tracks if t.name == 'Chords')
    ws.set_chord_role(chords_track.id, True)
    chords_track.chord_export = 'blocks'
    old_id = chords_track.id
    data = smf([conductor(BEAT), track(short(40), 'Bass'),
                track(chord_events((0, 'C'), (4, 'G'), (8, 'F')), 'Chords'), track(short(44), 'Lead')])
    fresh, counts = reimport(ws, data)
    assert counts['new'] == 0
    assert [t.name for t in fresh.tracks] == ['Chords', 'Bass', 'Lead']          # sorted to the top
    c = fresh.tracks[0]
    assert (c.id, c.role, c.chord_export, c.chord_origin) == (old_id, 'chords', 'blocks', 1)
    assert len(c.clips[0].events) == 3
    fresh.set_chord_role(c.id, False)
    assert [t.name for t in fresh.tracks] == ['Bass', 'Chords', 'Lead']              # and untagging snaps it back


def test_untagged_track_stays_untagged_across_a_reimport():
    ws, _t = workspace((0, 'C'), (4, 'G'))
    fresh, _ = reimport(ws, chord_song((0, 'C'), (4, 'G'), (8, 'F')))
    assert fresh.tracks[0].role is None and fresh.tracks[0].chord_origin is None


def test_a_track_the_reader_tags_stays_tagged_and_takes_the_owners_export_mode():
    ws, t = workspace((0, 'C'), (4, 'G'))
    tag(ws, t, 'blocks')
    src, tracks = import_smf_bytes(chord_song((0, 'C'), (4, 'G')), 'song.mid')
    tracks[0].role = 'chords'
    snap, _c, _s = carry_over(ws, ImportResult(src, tracks), {})
    fresh = Workspace()
    fresh.restore(snap)
    assert fresh.tracks[0].role == 'chords' and fresh.tracks[0].chord_export == 'blocks'
