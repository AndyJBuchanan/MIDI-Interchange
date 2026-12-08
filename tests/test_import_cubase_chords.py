"""Cubase chord track reader (docs/plans/0.6.0/chord-track.md, Part B): the decode against the c34 fixtures
and their screenshots, Cubase's own block-chord exports, the import, the real projects, Part A's behaviour on
an imported track and mirror mode. Fixtures are in 'Tier 4/Cubase 16' (with a space)."""
from pathlib import Path

import mido
import pytest

from helpers import notes_of, track_by_name
from test_ui_assembly import app, win  # noqa: F401
from midi_interchange.core import chords, cpr_format as cf, import_cubase
from midi_interchange.core.chords import chord_name, parse_chord
from midi_interchange.core.document import Workspace
from midi_interchange.core.export_smf import ExportOptions, build_exports
from midi_interchange.core.mirror import carry_over
from midi_interchange.core.placement import Placement, place_imports
from midi_interchange.interchange.readers import payload_from_path, read_payload

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / 'samples/project-cubase-phases/Tier 4/Cubase 16'
DTRACKS = ROOT / 'samples/project-cubase-phases/DTracks'
VERIFY = ROOT / 'samples/project-cubase-phases/Verify'
SETS = ROOT / 'samples/project-sets'
BAR = 1920


def decoded(name):
    c = cf.read_container(str(FIX / f'{name}.cpr'))
    wk, _ = cf.walk_archive(c, 'Arrangement1', skip=cf.READER_SKIP)
    (ct,) = cf.chord_track_events(wk)
    return wk, ct


def chord_list(name):
    wk, ct = decoded(name)
    return [(round(e.position / BAR), chord_name(e.root, e.intervals, e.bass, none=e.none, flats=e.flats))
            for e in cf.chord_events(wk, ct)]


def scale_list(name):
    wk, ct = decoded(name)
    return [(s.position, chords._SHARP_NAMES[s.root] + ' ' + s.name) for s in cf.scale_events(wk, ct)]


def read(path):
    result = read_payload(payload_from_path(str(path)))
    return result.source, result.tracks, result


def chord_track(tracks):
    return next(t for t in tracks if t.role == 'chords')


def listing(track):
    return [(e.time, e.msg.text) for c in track.clips for e in c.events]


# ---------------------------------------------------------------- step 1: the decode (the gate)

EXPECTED = {
    'c34': list(enumerate(['C', 'Cm', 'C7', 'Cmaj7', 'Cm7', 'Cm7b5', 'Cdim', 'Caug', 'Csus4', 'C/E', 'C#m', 'C#m', 'X'])),
    'c34r': list(enumerate(['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B',
                            'Cmaj7', 'Dmaj7', 'Gmaj7', 'Cmaj7', 'X'])),
    'c34b': list(enumerate(['C/E', 'C/G', 'C/A#', 'C/D', 'C/F#', 'D/F#', 'D/A', 'G/B', 'C', 'X'])),
    'c34t': [(0, 'C6'), (1, 'Cm6'), (2, 'Cadd9'), (4, 'Cmadd9'), (7, 'Csus2'), (8, 'C7sus2'), (9, 'C7b9'),
             (10, 'C7#11'), (11, 'Cm(maj7)'), (12, 'X')],
    'c34f': [(0, 'Eb'), (1, 'Ab'), (3, 'D#'), (4, 'G#'), (5, 'X')],
    'c34c': list(enumerate(['C', 'C#', 'D', 'D#', 'E', 'F', 'X'])),
}


@pytest.mark.parametrize('name', sorted(EXPECTED))
def test_every_fixture_chord_decodes_to_its_expected_name_and_bar(name):
    assert chord_list(name) == EXPECTED[name]


@pytest.mark.parametrize('name', ['c34s', 'c34m'])
def test_the_scale_and_mute_fixtures_hold_the_same_chords_as_c34(name):
    assert chord_list(name) == EXPECTED['c34']


@pytest.mark.parametrize('name, scales', [
    ('c34', [(0, 'E Hungarian'), (13440, 'F Harmonic Minor')]),                     # c34.png
    ('c34s', [(0, 'C Major'), (11520, 'A Aeolian (nat. minor)')]),                  # c34s.png
    ('c34f', [(0, 'C Major'), (4800, 'B Major')]),                                  # c34f.png
    ('c34c', [(0, 'C Major'), (1920, 'C Aeolian (nat. minor)'), (3840, 'C Harmonic Minor'),
              (5760, 'C Dorian'), (7680, 'E Hungarian'), (9600, 'C Pentatonic')]),
    ('c34r', [(0, 'C No Scale')]), ('c34b', [(0, 'C No Scale')]), ('c34t', [(0, 'C No Scale')])])
def test_scale_events_decode_to_what_the_screenshots_show(name, scales):
    assert scale_list(name) == scales


def test_the_bass_is_the_root_minus_the_stored_distance_and_spelling_is_the_negative_byte():
    wk, ct = decoded('c34b')
    assert [e.bass for e in cf.chord_events(wk, ct)] == [4, 7, 10, 2, 6, 6, 9, 11, None, None]
    wk, ct = decoded('c34f')
    assert [e.flats for e in cf.chord_events(wk, ct)] == [True, True, False, False, False]


@pytest.mark.parametrize('name', ['c34r', 'c34b', 'c34t'])
def test_our_chords_hold_every_pitch_class_of_cubases_own_block_chords(name):
    """Cubase's notes (any octave, doubled) are all in ours; ours may add only the fifth of C7b9 and C7#11,
    which Cubase's Open Jazz voicing leaves out."""
    mf = mido.MidiFile(str(DTRACKS / f'{name}.midi'))
    notes = []
    for tr in mf.tracks:
        t, on = 0, {}
        for m in tr:
            t += m.time
            if m.type == 'note_on' and m.velocity:
                on.setdefault(m.note, []).append(t * 480 / mf.ticks_per_beat)
            elif m.type in ('note_on', 'note_off') and on.get(m.note):
                notes.append((on[m.note].pop(0), m.note))
    wk, ct = decoded(name)
    evs = cf.chord_events(wk, ct)
    for i, e in enumerate(evs):
        end = evs[i + 1].position if i + 1 < len(evs) else float('inf')
        theirs = {n % 12 for s, n in notes if e.position <= s < end}
        if e.none:
            assert not theirs
            continue
        label = chord_name(e.root, e.intervals, e.bass)
        ours = {(e.root + k) % 12 for k in e.intervals | {0}} | ({e.bass} if e.bass is not None else set())
        assert theirs <= ours, label
        missing = ours - theirs
        assert not missing or (label.endswith(('7b9', '7#11')) and missing == {(e.root + 7) % 12}), label


@pytest.mark.parametrize('shape, suffix', list(chords.SHAPE_SUFFIX.items()))
def test_the_name_for_a_shape_parses_to_its_own_intervals(shape, suffix):
    parsed = parse_chord('C' + suffix)
    assert parsed is not None and parsed.root == 0 and {i % 12 for i in parsed.intervals} == set(shape)


def test_an_unknown_shape_is_not_named_and_none_gives_x_and_flats_are_written():
    assert chord_name(0, {4, 7, 9, 11}) is None
    assert chord_name(0, set(), none=True) == 'X'
    assert chord_name(3, {4, 7}, 10, flats=True) == 'Eb/Bb' and chord_name(3, {4, 7}) == 'D#'


# ---------------------------------------------------------------- step 2: the reader

def test_a_chord_project_imports_one_tagged_text_chord_track_and_a_scale_track():
    source, tracks, _ = read(FIX / 'c34c.cpr')
    t = chord_track(tracks)
    assert [x.name for x in tracks] == ['Chord Track', 'Chord Track (scales)']
    assert t.role == 'chords' and t.chord_export == 'text' and t.auxiliary and t.original_name == 'Chord Track'
    assert len(t.clips) == 1 and not t.muted and t.chord_origin == 0
    assert listing(t) == [(b * 4, n) for b, n in EXPECTED['c34c']]
    assert all(e.msg.type == import_cubase.CHORD_EVENT_TYPE for c in t.clips for e in c.events)
    scales = tracks[1]
    assert scales.role is None and scales.auxiliary and scales.chord_export == 'text'
    assert listing(scales) == [(0, 'C Major'), (4, 'C Aeolian (nat. minor)'), (8, 'C Harmonic Minor'),
                               (12, 'C Dorian'), (16, 'E Hungarian'), (20, 'C Pentatonic')]
    assert {e.msg.type for e in scales.clips[0].events} == {'text'}
    assert not any('Chord track events are not imported' in w for w in source.warnings)


def test_fixture_chord_positions_and_names_come_through_the_import():
    for name in ('c34', 'c34r', 'c34b', 'c34t', 'c34f'):
        _, tracks, _ = read(FIX / f'{name}.cpr')
        assert listing(chord_track(tracks)) == [(b * 4, n) for b, n in EXPECTED[name]], name


def test_the_chord_event_type_is_one_constant():
    assert import_cubase.CHORD_EVENT_TYPE == 'marker'


def test_a_muted_chord_track_imports_muted_and_an_unmuted_one_does_not():
    assert chord_track(read(FIX / 'c34m.cpr')[1]).muted
    assert not chord_track(read(FIX / 'c34.cpr')[1]).muted


@pytest.mark.parametrize('name', ['c34c', 'c34s'])
def test_the_scale_track_is_present(name):
    _, tracks, _ = read(FIX / f'{name}.cpr')
    assert tracks[-1].name == 'Chord Track (scales)' and tracks[-1].role is None


def test_the_chord_track_is_placed_among_the_tracks_where_cubase_has_it():
    _, tracks, _ = read(SETS / 'GA & Padshop 2-(alt instr 2)-01.cpr')
    t = chord_track(tracks)
    assert tracks.index(t) == t.chord_origin


def test_other_projects_without_chords_are_unchanged():
    _, tracks, _ = read(ROOT / 'samples/project-cubase-phases/Tier 1/Cubase16/c07.cpr')
    assert not any(t.role for t in tracks) and [t.name for t in tracks] == ['Padshop 01']


# ---------------------------------------------------------------- the real projects

@pytest.mark.parametrize('path, count', [
    (SETS / 'GA & Padshop 2-(alt instr 2)-01.cpr', 19), (SETS / 'Ditty-04-Macbook.cpr', 42),
    (VERIFY / 'Beat003vs.cpr', 45), (VERIFY / 'vocalfun001(16).cpr', 10),
    (VERIFY / 'BBCSO_Woodwinds101-App01-MacBook.cpr', 4)])
def test_real_projects_import_a_chord_track_and_every_name_parses(path, count):
    source, tracks, _ = read(path)
    t = chord_track(tracks)
    events = listing(t)
    assert len(events) == count          # the 2026-11-16 note had BBCSO at 1; the file holds 4
    assert all(parse_chord(text) is not None for _, text in events)
    assert chords.tag_problem(t) is None
    assert not any('not imported' in w and 'hord' in w for w in source.warnings)


def test_a_chord_track_with_nothing_in_it_is_left_out():
    _, tracks, _ = read(VERIFY / 'orchestral-import-test-01.cpr')
    assert not any(t.role for t in tracks)


# ---------------------------------------------------------------- Part A on an imported track

def test_an_imported_chord_track_is_tagged_sorted_to_the_top_and_exports_all_three_ways(win):
    win.ctl.import_payloads([payload_from_path(str(FIX / 'c34.cpr'))])
    ws = win.ctl.ws
    t = chord_track([x for x in ws.tracks if x.name == 'Chord Track'])
    assert ws.tracks[0] is t and t.is_chords and t.chord_export == 'text'
    mf = build_exports(ws, ExportOptions())[0].midi
    texts = [m.text for m in track_by_name(mf, 'Chord Track') if m.type == 'marker']
    assert texts == [n for _, n in EXPECTED['c34']]
    ws.track(t.id).chord_export = 'blocks'
    mf = build_exports(ws, ExportOptions())[0].midi
    got = notes_of(track_by_name(mf, 'Chord Track'), mf.ticks_per_beat)
    assert {p for s, e, _c, p in got if s == 0} == {48, 60, 64, 67}               # C
    assert not [1 for s, e, _c, p in got if s >= 48]                              # X: silence
    assert not [m for m in track_by_name(mf, 'Chord Track') if m.type == 'marker']
    ws.track(t.id).chord_export = 'both'
    mf = build_exports(ws, ExportOptions())[0].midi
    names = [next(m.name for m in tr if m.type == 'track_name') for tr in mf.tracks[1:]]
    assert names[:2] == ['Chord Track', 'Chord Track (notes)']
    assert [m.text for m in track_by_name(mf, 'Chord Track') if m.type == 'marker'] == [n for _, n in EXPECTED['c34']]
    assert notes_of(track_by_name(mf, 'Chord Track (notes)'), mf.ticks_per_beat)


# ---------------------------------------------------------------- how long the last chord sounds
# Codex's review of 1735388: the clip ended at the last event, so a final sounding chord made no notes.
# Owner's decision, 2026-12-08: it runs to the song end (the other imported tracks' latest end), or one
# bar after the last entry when that is not later.

REAL_LAST = [(SETS / 'GA & Padshop 2-(alt instr 2)-01.cpr', 'G7/A'), (SETS / 'Ditty-04-Macbook.cpr', 'D'),
             (VERIFY / 'BBCSO_Woodwinds101-App01-MacBook.cpr', 'E')]


@pytest.mark.parametrize('path,last', REAL_LAST)
def test_the_last_sounding_chord_of_a_real_project_is_rendered_as_notes(path, last):
    _, tracks, _ = read(path)
    t = chord_track(tracks)
    names = [text for _, text in listing(t)]
    assert names[-1] == last                                     # the project really ends on a sounding chord
    rendered = chords.clip_chords(t.clips[0])
    assert rendered[-1][2] == parse_chord(last)
    start, end = rendered[-1][0], rendered[-1][1]
    assert end > start and start == max(e.time for e in t.clips[0].events)


def test_ga_block_export_has_notes_at_its_last_chord():
    _, tracks, result = read(SETS / 'GA & Padshop 2-(alt instr 2)-01.cpr')
    ws = Workspace()
    place_imports(ws, [result], Placement())
    t = chord_track(ws.tracks)
    t.chord_export = 'blocks'
    mf = build_exports(ws, ExportOptions())[0].midi
    last = max(e.time for e in t.clips[0].events)
    got = notes_of(track_by_name(mf, t.name), mf.ticks_per_beat)
    assert [1 for s, e, _c, p in got if s == last], 'no notes at the last chord'


@pytest.mark.parametrize('path,last', REAL_LAST)
def test_the_chord_clip_ends_at_the_song_end_when_the_other_tracks_run_later(path, last):
    _, tracks, _ = read(path)
    t = chord_track(tracks)
    others = [x for x in tracks if x.role is None and not x.name.endswith('(scales)') and x.name != 'Markers']
    song_end = max(c.end for x in others for c in x.clips)
    last_time = max(e.time for e in t.clips[0].events)
    if song_end > last_time:
        assert t.clips[0].end == song_end
    else:
        assert t.clips[0].end > last_time


def test_with_no_other_tracks_the_last_chord_is_held_one_bar():
    _, tracks, _ = read(FIX / 'c34r.cpr')
    t = chord_track(tracks)
    assert t.clips[0].end == 16 * 4 + 4                           # X at bar 16, one 4/4 bar later


def test_the_scale_clip_ends_where_the_chord_clip_does():
    for name in ('c34', 'c34c'):
        _, tracks, _ = read(FIX / f'{name}.cpr')
        assert tracks[-1].clips[0].end == chord_track(tracks).clips[0].end


def test_the_scale_track_follows_the_chord_track_mute():
    _, tracks, _ = read(FIX / 'c34m.cpr')
    assert chord_track(tracks).muted and tracks[-1].name.endswith('(scales)') and tracks[-1].muted
    _, tracks, _ = read(FIX / 'c34.cpr')
    assert not tracks[-1].muted


# ---------------------------------------------------------------- mirror mode

def test_reimporting_a_cubase_chord_project_in_mirror_mode_keeps_the_tag_and_export_mode():
    first = read(FIX / 'c34.cpr')[2]
    ws = Workspace()
    place_imports(ws, [first], Placement())
    t = chord_track(ws.tracks)
    t.chord_export, t.color = 'blocks', '#123456'
    old_id = t.id
    snap, counts, _ = carry_over(ws, read(FIX / 'c34s.cpr')[2])
    (kept,) = [x for x in snap['tracks'] if x.name == 'Chord Track']
    assert kept.id == old_id and kept.role == 'chords' and kept.chord_export == 'blocks'
    assert counts == {'tracks': 2, 'new': 0, 'gone': 0}          # the chord track and its scale track both match
    assert snap['tracks'][0] is kept
    ws.restore(snap)
    snap, counts, _ = carry_over(ws, read(FIX / 'c34m.cpr')[2])
    (again,) = [x for x in snap['tracks'] if x.name == 'Chord Track']
    assert again.id == old_id and again.role == 'chords' and again.chord_export == 'blocks' and again.muted
    assert counts == {'tracks': 2, 'new': 0, 'gone': 0}
