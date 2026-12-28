"""Cubase's chord track and marker tracks (docs/plans/0.6.0/chord-track.md, part 1): the decode against
the c34 and c35 projects and Cubase's own names, the import, damaged data, and mirror mode. The c34 and c35
projects are in 'Tier 4/Cubase 16' (with a space)."""
import json
import re
import shutil
import struct
from fractions import Fraction as F
from pathlib import Path

import mido
import pytest

from test_mirror_mode import FakeClock, Inline, Mirrored
from test_ui_assembly import app, win  # noqa: F401
from midi_interchange.core import cpr_format as cf
from midi_interchange.core import import_cubase as ic
from midi_interchange.core.chords import Chord, note_name, parse_chord
from midi_interchange.core.document import Workspace
from midi_interchange.core.export_smf import build_exports
from midi_interchange.core.mirror import carry_over
from midi_interchange.core.placement import Placement, place_imports
from midi_interchange.core.session import Session, decode, encode
from midi_interchange.core.timing import TempoMap, TimeSigChange
from midi_interchange.interchange.readers import payload_from_path, read_payload
from PySide6.QtWidgets import QApplication

ROOT = Path(__file__).resolve().parents[1]
PHASES = ROOT / 'samples/project-cubase-phases'
FIX = PHASES / 'Tier 4/Cubase 16'
DTRACKS = PHASES / 'DTracks'
VERIFY = PHASES / 'Verify'
SETS = ROOT / 'samples/project-sets'
GA = SETS / 'GA & Padshop 2-(alt instr 2)-01.cpr'


def read(path):
    result = read_payload(payload_from_path(str(path)))
    return result.source, result.tracks, result


def track(tracks, name):
    (found,) = [t for t in tracks if t.name == name]
    return found


def listing(t):
    return [(float(e.time), e.msg.text) for c in t.clips for e in c.events]


def bars(t):
    """(bar counted from the project's start, name), in 4/4."""
    return [(int(at // 4), text) for at, text in listing(t)]


def walked(path):
    c = cf.read_container(str(path))
    wk, _ = cf.walk_archive(c, 'Arrangement1', skip=cf.READER_SKIP)
    return c, wk


def chord_warnings(source):
    return [w for w in source.warnings if 'chord' in w.lower() or 'scale' in w.lower()]


# ---------------------------------------------------------------- names, against the fixtures and Cubase

C34 = ['C', 'Cm', 'C7', 'Cmaj7', 'Cm7', 'Cm7b5', 'Cdim', 'Caug', 'Csus4', 'C/E', 'C#m', 'C#m', 'X']

EXPECTED = {                                                    # the c34 names and bars are those of their screenshots
    'c34': list(enumerate(C34)),
    'c34r': list(enumerate(['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B',
                            'Cmaj7', 'Dmaj7', 'Gmaj7', 'Cmaj7', 'X'])),
    'c34b': list(enumerate(['C/E', 'C/G', 'C/A#', 'C/D', 'C/F#', 'D/F#', 'D/A', 'G/B', 'C', 'X'])),
    'c34t': [(0, 'C6'), (1, 'Cm6'), (2, 'Cadd9'), (4, 'Cmadd9'), (7, 'Csus2'), (8, 'C7sus2'), (9, 'C7b9'),
             (10, 'C7#11'), (11, 'Cm(maj7)'), (12, 'X')],
    'c34f': [(0, 'Eb'), (1, 'Ab'), (3, 'D#'), (4, 'G#'), (5, 'X')],         # flats forced, then sharps forced
    'c34c': list(enumerate(['C', 'C#', 'D', 'D#', 'E', 'F', 'X'])),
    'c34s': list(enumerate(C34)),
    'c34m': list(enumerate(C34)),
    # the F muted in Cubase is an X; the first dim7 on C is Cubase's "B#dim7", the last one was forced to C
    'c35-chords': list(enumerate(['B#dim7', 'C9', 'C7#9', 'C7add13', 'Eb/Bb', 'X', 'C', 'Cdim7'], 1)),
    # the active version only: Am and Dm, not the hidden version's Cdim7 and C9
    'c35-version': list(enumerate(['Am', 'Dm', 'C7#9', 'C7add13', 'Eb/Bb', 'X', 'C', 'Cdim7'], 1)),
}


@pytest.mark.parametrize('name', sorted(EXPECTED))
def test_every_fixture_chord_arrives_with_its_name_at_its_bar(name):
    _, tracks, _ = read(FIX / f'{name}.cpr')
    assert bars(track(tracks, 'Chord Track')) == EXPECTED[name]


TYPES = {
    'c35-types': ['C', 'C7', 'Cmaj7', 'Caddb9', 'Cadd9', 'Cadd#9', 'Cadd#11', 'Caddb13', 'C6', 'C7b9', 'C9', 'C7#9',
                  'C7#11', 'C7add13', 'Cmaj7b9', 'Cmaj9', 'Cmaj7#9', 'Cmaj7#11', 'Cmaj7b13', 'Cmaj7add13',
                  'Caddb9add#11', 'Caddb9addb13', 'C6addb9', 'Cadd9add#11', 'Cadd9addb13', 'C6/9', 'Cadd#9add#11',
                  'Cadd#9addb13', 'C6add#9', 'Cadd#11', 'C6add#11', 'Caddb13'],
    'c35-types2': ['Eb/Bb', 'Cm', 'Cm7', 'Cmaddb9', 'Cm6', 'Cdim', 'Cdim7', 'Cdim7b9', 'Cm7b5b9', 'Csus4', 'C7sus4',
                   'C9sus4', 'Csus2', 'C7sus2', 'Caug', 'Cmaj7#5', 'Caugaddb9', 'Caugadd9', 'Caugadd#9',
                   'Caugadd#11', 'Caugadd13', 'Cmaj7#5b9#11add13', 'Caugadd#9add#11'],
}
# Cubase names an added ninth, eleventh or thirteenth as if the chord had a seventh, or as the root's sharp or flat.
MISREAD = re.compile(r'C([b#]?(9|11|13)|aug(9|13))')


def dragged_names(path):
    """{beat: the name Cubase gave the MIDI part made by dragging the chord there to a MIDI track}."""
    _, wk = walked(path)
    hidden = [o for o in wk.objects.values() if o.cls.name == 'MTrackVariation']
    out = {}
    for o in wk.objects.values():
        if o.cls.name == 'MMidiPartEvent' and not any(v.body_at <= o.tag_at < v.end for v in hidden):
            pe = cf.part_event_info(wk, o)
            out[pe.start / 480] = cf._pstring(wk.d, pe.part.body_at)[0]
    return out


@pytest.mark.parametrize('name', sorted(TYPES))
def test_all_55_chord_types_are_named_and_read_back_as_the_same_notes(name):
    path = FIX / f'{name}.cpr'
    source, tracks, _ = read(path)
    events = listing(track(tracks, 'Chord Track'))
    assert [text for _, text in events] == TYPES[name] and not chord_warnings(source)
    _, wk = walked(path)
    (ct,) = cf.chord_track_events(wk)
    hidden = [o for o in wk.objects.values() if o.cls.name == 'MTrackVariation']
    stored = [cf.decode_chord(wk, o) for o in cf.chord_events(wk, ct)
              if not any(v.body_at <= o.tag_at < v.end for v in hidden)]
    assert [parse_chord(text) for _, text in events] == [Chord(c.root, c.intervals, c.bass) for c in stored]
    cubase = dragged_names(path)
    for at, ours in events:
        theirs = cubase[at]
        assert (parse_chord(theirs) == parse_chord(ours)) != bool(MISREAD.match(theirs)), (theirs, ours)


# ---------------------------------------------------------------- spelling, against the names of Cubase's parts

def cubase_chords(path):
    """{beat: the chord name of the MIDI part Cubase wrote there}, leaving out parts that aren't named as one."""
    _, wk = walked(path)
    hidden = [o for o in wk.objects.values() if o.cls.name == 'MTrackVariation']
    out = {}
    for o in wk.objects.values():
        if o.cls.name == 'MMidiPartEvent' and not any(v.body_at <= o.tag_at < v.end for v in hidden):
            pe = cf.part_event_info(wk, o)
            name = cf._pstring(wk.d, pe.part.body_at)[0]
            if parse_chord(name) is not None:
                out[round(pe.start / 480, 4)] = name
    return out


def root_of(name):
    return re.match(r'[A-G][#b]?', name).group()


@pytest.mark.parametrize('name, count, dim', [('c36-spelling', 252, 0), ('c36-spelling-types', 376, 23)])
def test_every_unforced_root_is_spelled_as_cubase_spells_it(name, count, dim):
    path = FIX / f'{name}.cpr'
    source, tracks, _ = read(path)
    events = listing(track(tracks, 'Chord Track'))
    cubase = cubase_chords(path)
    assert len(events) == count and not chord_warnings(source)
    labelled_dim = 0
    for at, ours in events:
        theirs = cubase[round(at, 4)]
        assert root_of(ours) == root_of(theirs), (at, ours, theirs)
        # Cubase labels some of its dim7 chords "dim", but plays all four notes
        if ours.endswith('dim7') and theirs.endswith('dim'):
            labelled_dim += 1
        else:
            assert parse_chord(ours) == parse_chord(theirs), (at, ours, theirs)
    assert labelled_dim == dim


def test_every_unforced_slash_chord_is_spelled_as_cubase_spells_it():
    path = FIX / 'c36-spelling-bass.cpr'
    source, tracks, _ = read(path)
    events = listing(track(tracks, 'Chord Track'))
    cubase = cubase_chords(path)
    assert len(events) == 80 and not chord_warnings(source)
    assert [name for _, name in events] == [cubase[round(at, 4)].replace('min', 'm') for at, _ in events]


def test_a_real_projects_flats_are_spelled_as_cubase_spells_them():
    path = VERIFY / 'vocalfun001(16).cpr'
    if not path.exists():
        pytest.skip(f'{path.name} is not in the repository (local verify file)')
    _, tracks, _ = read(path)
    ours = {round(at, 4): name for at, name in listing(track(tracks, 'Chord Track'))}
    cubase = cubase_chords(path)
    assert len(ours) == 10 and {at: cubase[at] for at in ours} == ours
    assert {'Eb', 'Ab', 'Bb'} <= set(ours.values())
    # scale names keep sharps, as Cubase shows them
    assert [text for _, text in listing(track(tracks, 'Chord Track (scales)'))] == [
        'A# Blues 1', 'D# Blues 1', 'F Major', 'A# Major', 'D# Major']


@pytest.mark.parametrize('name, forced', [('c34c', {True: 0, False: 5}), ('c34f', {True: 2, False: 2}),
                                          ('c34r', {True: 0, False: 10}), ('c35-types2', {True: 3, False: 0})])
def test_a_forced_spelling_is_read_from_the_file(name, forced):
    _, wk = walked(FIX / f'{name}.cpr')
    (ct,) = cf.chord_track_events(wk)
    hidden = [o for o in wk.objects.values() if o.cls.name == 'MTrackVariation']
    flats = [cf.decode_chord(wk, o).flats for o in cf.chord_events(wk, ct)
             if not any(v.body_at <= o.tag_at < v.end for v in hidden)]
    assert {True: flats.count(True), False: flats.count(False)} == forced


def test_dim7_is_read_as_cubase_plays_it_not_as_it_stores_it():
    _, wk = walked(FIX / 'c35-chords.cpr')
    (ct,) = cf.chord_track_events(wk)
    first = cf.decode_chord(wk, cf.chord_events(wk, ct)[0])
    assert first.quality == 'dim7' and first.intervals == {3, 6, 9}


@pytest.mark.parametrize('path, count, last', [
    (GA, 19, 'G7/A'), (SETS / 'Ditty-04-Macbook.cpr', 42, 'D'), (VERIFY / 'Beat003vs.cpr', 45, 'G'),
    (VERIFY / 'vocalfun001(16).cpr', 10, 'Bb'), (VERIFY / 'BBCSO_Woodwinds101-App01-MacBook.cpr', 4, 'E')])
def test_real_projects_bring_their_chords_in(path, count, last):
    if not path.exists():
        pytest.skip(f'{path.name} is not in the repository (local verify file)')
    source, tracks, _ = read(path)
    t = track(tracks, 'Chord Track')
    names = [text for _, text in listing(t)]
    assert len(names) == count and names[-1] == last
    assert all(parse_chord(n) is not None for n in names)
    assert not chord_warnings(source)
    assert t.clips[0].end > listing(t)[-1][0]               # the last chord has a length


def test_two_chords_at_one_position_both_arrive():
    _, tracks, _ = read(GA)
    assert [n for at, n in listing(track(tracks, 'Chord Track')) if at == 40] == ['D', 'D']


# ---------------------------------------------------------------- the tracks

def test_chords_arrive_as_a_marker_track_and_scales_as_a_text_track():
    source, tracks, _ = read(FIX / 'c34c.cpr')
    assert [t.name for t in tracks] == ['Chord Track', 'Chord Track (scales)']
    chords, scales = tracks
    assert all(t.auxiliary and t.original_name == t.name and not t.muted and not t.channels for t in tracks)
    assert {e.msg.type for e in chords.clips[0].events} == {'marker'}
    assert {e.msg.type for e in scales.clips[0].events} == {'text'}
    assert listing(scales) == [(0, 'C Major'), (4, 'C Aeolian (nat. minor)'), (8, 'C Harmonic Minor'),
                               (12, 'C Dorian'), (16, 'E Hungarian'), (20, 'C Pentatonic')]
    assert not any('Chord track events are not imported' in w for w in source.warnings)


@pytest.mark.parametrize('name, muted', [('c34', False), ('c34m', True)])
def test_the_reader_gives_both_tracks_the_chord_tracks_mute_and_only_the_scales_keep_it(name, muted):
    _, tracks, result = read(FIX / f'{name}.cpr')
    assert [t.muted for t in tracks] == [muted, muted]
    ws = Workspace()
    place_imports(ws, [result], Placement())
    assert [(t.name, t.is_chords, t.muted) for t in ws.tracks] == [
        ('Chord Track', True, False), ('Chord Track (scales)', False, muted)]


def test_muted_chords_are_x_and_are_counted():
    source, tracks, _ = read(FIX / 'c35-chords.cpr')
    assert chord_warnings(source) == ['1 muted chord is imported as X (no chord)']
    assert listing(track(tracks, 'Chord Track'))[5] == (24, 'X')


def test_marker_tracks_and_chord_tracks_come_in_the_projects_order():
    _, tracks, _ = read(VERIFY / 'Beat003vs.cpr')
    assert [t.name for t in tracks if t.auxiliary] == ['Chord Track', 'Chord Track (scales)', 'Structure']


def test_the_chord_track_exports_as_markers_and_the_scales_as_text():
    _, tracks, result = read(FIX / 'c34.cpr')
    ws = Workspace()
    place_imports(ws, [result], Placement())
    midi = build_exports(ws)[0].midi
    by_name = {t.name: t for t in midi.tracks[1:]}
    assert [m.text for m in by_name['Chord Track'] if m.type == 'marker'] == C34
    assert [m.text for m in by_name['Chord Track (scales)'] if m.type == 'text'] == ['E Hungarian', 'F Harmonic Minor']


def test_a_session_keeps_the_chord_and_scale_tracks():
    source, tracks, result = read(FIX / 'c34m.cpr')
    ws, restored = Workspace(), Workspace()
    place_imports(ws, [result], Placement())
    restored.restore(decode(json.loads(json.dumps(encode(Session(ws.snapshot(), {}))))).workspace)
    assert [(t.name, t.muted, listing(t), t.clips[0].end) for t in restored.tracks] == [
        (t.name, t.muted, listing(t), t.clips[0].end) for t in ws.tracks]


# ---------------------------------------------------------------- the last chord

def patched_data(path, changes):
    """The project with bytes of its arrangement replaced: (object, offset in its body, new bytes)."""
    c = cf.read_container(str(path))
    data = bytearray(path.read_bytes())
    base = c.archive('Arrangement1').offset
    for o, at, new in changes:
        start = base + o.body_at + at
        data[start:start + len(new)] = new
    return bytes(data)


def patched(path, changes):
    return ic.import_cubase(None, path.name, patched_data(path, changes))


def objects(wk, cls):
    return sorted((o for o in wk.objects.values() if o.cls.name == cls), key=lambda o: o.tag_at)


def ending_on_a_chord():
    """c34, whose last chord is X, with that X made a C major."""
    _, wk = walked(FIX / 'c34.cpr')
    return patched(FIX / 'c34.cpr', [(objects(wk, 'ChordData')[-1], 0, bytes([0, 0x48, 0, 0xFF]))])


def test_a_last_chord_with_nothing_later_lasts_one_bar():
    _, tracks = ending_on_a_chord()
    chords, scales = tracks
    assert listing(chords)[-1] == (48, 'C')
    assert chords.clips[0].end == 52 and scales.clips[0].end == 52


def test_the_bar_is_the_one_in_force_there():
    tempo_map = TempoMap([], [TimeSigChange(F(0), 4, 4), TimeSigChange(F(16), 3, 4), TimeSigChange(F(40), 6, 8)])
    assert [ic._bar_length(tempo_map, F(at)) for at in (0, 16, 39, 48)] == [4, 3, 3, 3]
    assert ic._bar_length(TempoMap(), F(0)) == 4


@pytest.mark.parametrize('name', ['c35-chords', 'c35-types2'])
def test_a_last_chord_lasts_to_the_end_of_the_song(name):
    _, tracks, _ = read(FIX / f'{name}.cpr')
    chords = track(tracks, 'Chord Track')
    music_end = max(c.end for t in tracks if not t.auxiliary for c in t.clips)
    assert listing(chords)[-1][1] != 'X' and listing(chords)[-1][0] < music_end
    assert chords.clips[0].end == music_end
    assert track(tracks, 'Chord Track (scales)').clips[0].end == music_end


def test_a_later_marker_is_part_of_the_song(monkeypatch):
    real = cf.markers
    monkeypatch.setattr(cf, 'markers', lambda wk, t=None: real(wk, t) + [cf.Marker('Late', 1, 100 * 480, 0, False)])
    _, tracks, _ = read(FIX / 'c34.cpr')
    assert track(tracks, 'Chord Track').clips[0].end == 100


# ---------------------------------------------------------------- projects with nothing but these

def test_a_project_with_only_a_chord_track_imports():
    _, tracks, _ = read(FIX / 'c34.cpr')
    assert tracks and all(t.auxiliary for t in tracks)


def test_a_project_with_only_chords_imports():
    data = (FIX / 'c34.cpr').read_bytes().replace(b'MScaleEvent\0', b'XScaleEvent\0')
    _, tracks = ic.import_cubase(None, 'chords.cpr', data)
    assert [t.name for t in tracks] == ['Chord Track'] and bars(tracks[0]) == EXPECTED['c34']


def test_a_project_with_only_scales_imports():
    data = (FIX / 'c34.cpr').read_bytes().replace(b'MChordEvent\0', b'XChordEvent\0')
    _, tracks = ic.import_cubase(None, 'scales.cpr', data)
    assert [t.name for t in tracks] == ['Chord Track (scales)']
    assert [text for _, text in listing(tracks[0])] == ['E Hungarian', 'F Harmonic Minor']
    assert tracks[0].clips[0].end == 28 + 4                             # one bar after the last scale


def test_a_project_with_every_midi_track_disabled_still_brings_its_chords(monkeypatch):
    monkeypatch.setattr(cf, 'track_disabled_hidden', lambda wk, te: (True, False))
    source, tracks, _ = read(FIX / 'c35-chords.cpr')
    assert [t.name for t in tracks] == ['Chord Track', 'Chord Track (scales)']
    assert any('is disabled in Cubase; not imported' in w for w in source.warnings)
    assert tracks[0].clips[0].end == 32 + 4                             # the MIDI left out is no part of the song


# ---------------------------------------------------------------- damaged data

def one_damaged(where, offset, new):
    """c35-chords with the second chord (its event or its ChordData), or first scale, damaged."""
    _, wk = walked(FIX / 'c35-chords.cpr')
    return patched(FIX / 'c35-chords.cpr', [(objects(wk, where)[1 if where != 'MScaleEvent' else 0], offset, new)])


@pytest.mark.parametrize('where, offset, new', [
    ('ChordData', 2, b'\x10'),                                  # a chord type above the 16 seen
    ('ChordData', 0, b'\x08'),                                  # an unknown flag
    ('MChordEvent', 0, struct.pack('>d', float('nan'))),        # no position
    ('MChordEvent', 0, struct.pack('>d', -480.0)),
], ids=['type', 'flag', 'nan', 'negative'])
def test_a_damaged_chord_is_left_out_and_counted(where, offset, new):
    source, tracks = one_damaged(where, offset, new)
    assert chord_warnings(source) == ['1 muted chord is imported as X (no chord)',
                                      '1 chord in the chord track could not be read and is not imported']
    names = [text for _, text in listing(track(tracks, 'Chord Track'))]
    assert names == [n for _, n in EXPECTED['c35-chords'] if n != 'C9']


def second_chord(wk):
    """The second chord event of c35-chords (its C9) and its ChordData."""
    event = objects(wk, 'MChordEvent')[1]
    (data,) = cf._descendants(event, 'ChordData')
    return event, data


def test_a_chord_without_chord_data_cannot_be_read():
    _, wk = walked(FIX / 'c35-chords.cpr')
    event, _ = second_chord(wk)
    event.children.clear()
    with pytest.raises(ValueError):
        cf.decode_chord(wk, event)


@pytest.mark.parametrize('text', [b'', b'min\0', b'a much longer text\0'])
def test_whatever_follows_byte_7_of_the_chord_data_does_not_matter(text):
    """ChordData with an optional text of any length (no project we have shows more than "min")."""
    _, wk = walked(FIX / 'c35-chords.cpr')
    event, data = second_chord(wk)
    stored = wk.d[data.body_at:data.end]
    expected = cf.decode_chord(wk, event)
    made = stored[:8] + struct.pack('>I', len(text)) + text + stored[12:]
    data.body_at, data.length, wk.d = len(wk.d), len(made), wk.d + made
    assert cf.decode_chord(wk, event) == expected
    data.length = 8
    assert cf.decode_chord(wk, event) == expected
    data.length = 7
    with pytest.raises(ValueError):
        cf.decode_chord(wk, event)


# ---------------------------------------------------------------- chords stored without some of their notes

def with_chord_data(*stored):
    """c35-chords with its first chords' flags, note mask and type replaced (all on C)."""
    _, wk = walked(FIX / 'c35-chords.cpr')
    return patched(FIX / 'c35-chords.cpr',
                   [(o, 0, bytes(new)) for o, new in zip(objects(wk, 'ChordData'), stored)])


def test_chords_stored_without_a_note_of_their_type_are_named_by_the_type():
    source, tracks = with_chord_data((4, 0x08, 0x06),        # maj7 without its fifth
                                     (2, 0x04, 0x08),        # min7 without its fifth
                                     (4, 0x40, 0x06))        # maj7 without its third
    names = [text for _, text in listing(track(tracks, 'Chord Track'))]
    assert names[:3] == ['Cmaj7', 'Cm7', 'Cmaj7']
    assert names[3:] == [n for _, n in EXPECTED['c35-chords']][3:]
    assert chord_warnings(source) == ['1 muted chord is imported as X (no chord)']


def test_a_note_that_cannot_be_named_leaves_the_basic_name_and_is_counted():
    one = (0, 0x4C, 0x01)                                   # minor with a major third too
    other = (6, 0x4A, 0x07)                                 # a seventh with a 9th and a major 7th too
    for stored, names, warning in (
            ([one], ['Cm'], '1 chord is imported simplified, without a note its name can\'t show'),
            ([one, other], ['Cm', 'C7'], '2 chords are imported simplified, without notes their names can\'t show')):
        source, tracks = with_chord_data(*stored)
        assert [text for _, text in listing(track(tracks, 'Chord Track'))][:len(names)] == names
        assert len(listing(track(tracks, 'Chord Track'))) == 8
        assert chord_warnings(source) == ['1 muted chord is imported as X (no chord)', warning]


def test_a_damaged_scale_is_left_out_and_reported():
    source, tracks = one_damaged('MScaleEvent', 0, struct.pack('>d', float('nan')))
    assert 'Some scales in the chord track could not be read and are not imported' in source.warnings
    assert len(listing(track(tracks, 'Chord Track (scales)'))) == 5
    assert len(listing(track(tracks, 'Chord Track'))) == 8


# ---------------------------------------------------------------- marker tracks

def test_each_marker_track_stays_separate_with_its_own_name():
    _, tracks, _ = read(FIX / 'c35-markers.cpr')
    found = [(t.name, listing(t)) for t in tracks if t.auxiliary]
    assert [name for name, _ in found] == ['Chords', 'Sections', 'Sections']
    assert found[0][1] == [(16, 'C'), (20, 'F#m'), (24, 'Ab'), (28, 'G7'), (48, 'C'), (52, 'F#m'), (56, 'Ab'),
                           (60, 'G7')]
    assert found[1][1] == [(48, 'Verse'), (56, 'Chorus')] and found[2][1] == [(16, 'Verse'), (24, 'Chorus')]
    assert [t.clips[0].end for t in tracks if t.auxiliary] == [60, 56, 24]        # each ends on its last marker


def test_an_unnamed_marker_track_is_called_markers(monkeypatch):
    monkeypatch.setattr(cf, 'node_name', lambda wk, t: '')
    _, tracks, _ = read(FIX / 'c35-markers.cpr')
    assert [t.name for t in tracks if t.auxiliary] == ['Markers'] * 3


def test_a_cycle_markers_closing_marker_is_worked_out_within_its_own_track(monkeypatch):
    """Another marker track's marker where a cycle marker ends doesn't take its closing marker away."""
    _, wk = walked(FIX / 'c35-markers.cpr')
    first, second, _third = [t.tag_at for t in cf.marker_track_events(wk)]
    made = {first: [cf.Marker('A', 1, 0, 8 * 480, True), cf.Marker('B', 2, 16 * 480, 8 * 480, True),
                    cf.Marker('C', 3, 24 * 480, 0, False)],
            second: [cf.Marker('D', 4, 8 * 480, 0, False)]}
    monkeypatch.setattr(cf, 'markers', lambda wk, t=None: made.get(t.tag_at, []))
    _, tracks, _ = read(FIX / 'c35-markers.cpr')
    assert [listing(t) for t in tracks if t.auxiliary] == [
        [(0, 'A'), (8, 'A |'), (16, 'B'), (24, 'C')], [(8, 'D')]]


# ---------------------------------------------------------------- mirror mode

def test_each_save_of_a_mirrored_chord_project_reads_the_same_way():
    ws = Workspace()
    place_imports(ws, [read(FIX / 'c35-chords.cpr')[2]], Placement())
    ids = {t.name: t.id for t in ws.tracks}
    track(ws.tracks, 'Chord Track').color = '#123456'
    for name in ('c35-version', 'c35-chords', 'c35-version'):
        snap, counts, _ = carry_over(ws, read(FIX / f'{name}.cpr')[2])
        ws.restore(snap)
        assert counts['new'] == 0 and counts['gone'] == 0
        assert {t.name: t.id for t in ws.tracks} == ids
        chords = track(ws.tracks, 'Chord Track')
        assert bars(chords) == EXPECTED[name] and chords.color == '#123456' and chords.clips[0].end == 36


def test_marker_tracks_of_the_same_name_keep_their_places_over_saves():
    ws = Workspace()
    place_imports(ws, [read(FIX / 'c35-markers.cpr')[2]], Placement())
    def kept(tracks):
        return [(t.id, t.name, [(e.time, str(e.msg)) for c in t.clips for e in c.events]) for t in tracks]

    before = kept(ws.tracks)
    snap, counts, _ = carry_over(ws, read(FIX / 'c35-markers.cpr')[2])
    assert counts['new'] == 0 and counts['gone'] == 0
    assert kept(snap['tracks']) == before


@pytest.fixture
def mirror(win, tmp_path, monkeypatch):
    """Start mirroring a file in the shared window; returns a function that does it."""
    monkeypatch.setattr(win, '_confirm_mirror_replace', lambda: True)
    palette = QApplication.palette()

    def start(data, name='Song.cpr'):
        path = tmp_path / name
        path.write_bytes(data)
        clock = FakeClock()
        assert win.start_mirror(str(path), clock=clock, executor=Inline())
        win._mirror_watcher._timer.stop()
        QApplication.processEvents()
        return Mirrored(win, path, clock)
    yield start
    win.unmirror()
    QApplication.setPalette(palette)


def test_the_window_mirrors_a_project_of_chords_alone_over_several_saves(mirror, win):
    """Its tracks are all marker and text tracks: it must not be called empty, at any of the three places."""
    m = mirror((FIX / 'c34.cpr').read_bytes())

    def shows(muted, scales):
        chords, scale_track = win.ctl.ws.tracks
        assert bars(chords) == EXPECTED['c34'] and chords.clips[0].end == 52
        assert chords.is_chords and not chords.muted and scale_track.muted == muted
        assert [text for _, text in listing(scale_track)] == scales
        assert 'No importable tracks' not in win.mirror_label.text()
        assert 'no importable tracks' not in m.status() and '2 tracks' in m.status()
        return [chords.id, scale_track.id]

    ids = shows(False, ['E Hungarian', 'F Harmonic Minor'])
    for name, muted, scales in (('c34m', True, ['C Major', 'A Aeolian (nat. minor)']),
                                ('c34s', False, ['C Major', 'A Aeolian (nat. minor)']),
                                ('c34', False, ['E Hungarian', 'F Harmonic Minor'])):
        m.saved((FIX / f'{name}.cpr').read_bytes())
        assert shows(muted, scales) == ids, name


def test_the_window_says_no_importable_tracks_only_when_there_are_none(mirror, win):
    m = mirror((DTRACKS / 'd0.cpr').read_bytes())
    m.saved((DTRACKS / 'd6.cpr').read_bytes())                          # its only track is disabled
    assert win.ctl.ws.tracks == [] and 'No importable tracks' in win.mirror_label.text()
    m.saved((FIX / 'c35-markers.cpr').read_bytes())
    assert win.ctl.ws.tracks and 'No importable tracks' not in win.mirror_label.text()


def test_a_midi_file_of_markers_alone_is_not_called_empty_in_mirror_mode(mirror, win):
    midi = mido.MidiFile()
    midi.tracks.append(mido.MidiTrack([mido.MetaMessage('track_name', name='Sections'),
                                       mido.MetaMessage('marker', text='Verse', time=0),
                                       mido.MetaMessage('marker', text='Chorus', time=1920)]))
    import io
    buf = io.BytesIO()
    midi.save(file=buf)
    m = mirror(buf.getvalue(), 'markers.mid')
    assert [t.auxiliary for t in win.ctl.ws.tracks] == [True]
    assert 'No importable tracks' not in win.mirror_label.text() and 'no importable tracks' not in m.status()
