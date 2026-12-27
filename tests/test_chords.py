"""Chord names (core.chords): the spellings it reads, and the names it writes for a stored chord."""
from itertools import combinations

import pytest

from midi_interchange.core.chords import NO_CHORD, QUALITIES, Chord, chord_name, note_name, parse_chord, root_name


def chord(text):
    """(root name, semitones above it, bass name) of a name, or None."""
    c = parse_chord(text)
    if c is None or c.root is None:
        return c
    return note_name(c.root), sorted(c.intervals), None if c.bass is None else note_name(c.bass)


@pytest.mark.parametrize('names, intervals', [
    (('C', 'Cmaj', 'c'), [4, 7]),
    (('Cm', 'Cmin', 'C-', 'cm'), [3, 7]),
    (('Cmaj7', 'CM7', 'C△7', 'Cma7', 'C^7'), [4, 7, 11]),
    (('Cm7', 'C-7', 'Cmin7', 'Cmi7'), [3, 7, 10]),
    (('C7',), [4, 7, 10]),
    (('C9', 'C7/9'), [2, 4, 7, 10]),
    (('C13',), [2, 4, 7, 9, 10]),
    (('C7/13', 'C7add13'), [4, 7, 9, 10]),              # Cubase's "/13" adds no ninth
    (('C6',), [4, 7, 9]),
    (('C6/9', 'C69'), [2, 4, 7, 9]),
    (('Cadd9', 'C(add9)', 'C2', 'C/9'), [2, 4, 7]),
    (('Cdim', 'C°'), [3, 6]),
    (('Cdim7', 'C°7', 'Co7'), [3, 6, 9]),
    (('Cm7b5', 'Cm7(b5)', 'Cø', 'Cø7', 'Cmin7/b5'), [3, 6, 10]),
    (('Caug', 'C+', 'C+5'), [4, 8]),
    (('C7+5', 'C+7', 'C7#5'), [4, 8, 10]),
    (('Csus', 'Csus4'), [5, 7]),
    (('Csus2',), [2, 7]),
    (('C7sus4', 'Csus4/7'), [5, 7, 10]),
    (('C7sus2', 'Csus2/7'), [2, 7, 10]),
    (('Cm(maj7)', 'CmM7', 'Cmmaj7', 'Cminj7', 'Cm△7'), [3, 7, 11]),
    (('C7b9', 'C7/b9', 'C7/♭9'), [1, 4, 7, 10]),
    (('C7#11', 'C7/♯11'), [4, 6, 7, 10]),
    (('C7b9b13',), [1, 4, 7, 8, 10]),
    (('Cmaj7/#5/b9/#11/13',), [1, 4, 6, 8, 9, 11]),
    (('C5',), [7]),
])
def test_the_usual_spellings_are_read(names, intervals):
    for name in names:
        assert chord(name) == ('C', intervals, None), name


def test_roots_accidentals_slash_bass_and_no_chord():
    assert chord('B♭') == ('A#', [4, 7], None) and chord('F♯m') == ('F#', [3, 7], None)
    assert chord('Am7/G') == ('A', [3, 7, 10], 'G') and chord('C/E') == ('C', [4, 7], 'E')
    assert chord('C6/9/E') == ('C', [2, 4, 7, 9], 'E')
    # after a slash a note letter is the bass, and a number is a tension
    assert chord('C/b') == ('C', [4, 7], 'B') and chord('C/Bb') == ('C', [4, 7], 'A#')
    assert chord('C/b9') == ('C', [1, 4, 7], None)
    # a sharp or flat straight after the letter belongs to the note: C sharp with a ninth
    assert chord('C#9') == ('C#', [2, 4, 7, 10], None) and chord('Cb9') == ('B', [2, 4, 7, 10], None)
    for text in ('X', 'x', 'N.C.', 'NC'):
        assert parse_chord(text) is NO_CHORD, text


@pytest.mark.parametrize('text', ['', 'Verse', 'Chorus', 'Bridge', 'End', 'Intro', 'Cue Start', 'Count', 'Pre Roll',
                                  'Do', 'Coda', 'Bass', 'Am I', 'Fade', 'Drop', 'Break', 'Dim', 'Add', 'C△', 'C^',
                                  'C7alt', 'C/', 'C/E/G', 'C7/7', 'H', 'Cue 1', 'Cm9x'])
def test_text_it_does_not_know_is_not_guessed(text):
    assert parse_chord(text) is None


def test_every_basic_chord_with_any_tensions_is_named_and_reads_back_the_same():
    checked = 0
    for quality, base in QUALITIES.items():
        tensions = [t for t in (1, 2, 3, 5, 6, 8, 9) if t not in base]
        for count in range(len(tensions) + 1):
            for extra in combinations(tensions, count):
                intervals = frozenset(base | set(extra))
                for root, bass, flats in ((0, None, False), (1, 8, False), (3, 10, True), (11, 3, False)):
                    name = chord_name(root, quality, intervals, bass, flats=flats)
                    assert name and parse_chord(name) == Chord(root, intervals, bass), (quality, extra, name)
                    checked += 1
    assert checked > 4000


@pytest.mark.parametrize('quality, extra, name', [
    ('maj', (), 'C'), ('min7b5', (), 'Cm7b5'), ('maj', (2,), 'Cadd9'), ('maj', (3,), 'Cadd#9'),
    ('maj', (1,), 'Caddb9'), ('maj', (6,), 'Cadd#11'), ('maj', (8,), 'Caddb13'), ('min', (2,), 'Cmadd9'),
    ('maj', (9,), 'C6'), ('maj', (9, 2), 'C6/9'), ('7', (2,), 'C9'), ('7', (2, 9), 'C13'), ('7', (9,), 'C7add13'),
    ('7', (2, 6), 'C9#11'), ('7sus4', (2,), 'C9sus4'), ('dim7', (1,), 'B#dim7b9'), ('minmaj7', (), 'Cm(maj7)'),
])
def test_names_are_short_and_spelled_out_where_they_would_be_misread(quality, extra, name):
    assert chord_name(0, quality, QUALITIES[quality] | set(extra)) == name


# The black keys C#, D#, F#, G#, A# as Cubase writes them for a chord nobody forced, by basic chord.
SPELLINGS = [
    (('maj', 'maj7', 'maj7#5', 'aug', 'sus2', '7sus2', '7sus4', 'minmaj7'), 'Db Eb Gb Ab Bb'),
    (('7', 'sus4'), 'Db Eb F# Ab Bb'),
    (('min', 'min6', 'min7'), 'C# Eb F# G# Bb'),
    (('dim', 'min7b5', 'dim7'), 'C# D# F# G# A#'),
]


def test_an_unforced_root_is_spelled_by_its_chord():
    assert sorted(q for qualities, _ in SPELLINGS for q in qualities) == sorted(QUALITIES)
    for qualities, black in SPELLINGS:
        for quality in qualities:
            assert [root_name(pc, quality) for pc in (1, 3, 6, 8, 10)] == black.split(), quality
            white = [root_name(pc, quality) for pc in (0, 2, 4, 5, 7, 9, 11)]
            assert white == (['B#', 'D', 'E', 'E#', 'G', 'A', 'B'] if quality == 'dim7' else list('CDEFGAB'))


def test_a_forced_spelling_wins_and_writes_the_white_keys_plainly():
    for quality in QUALITIES:
        assert [root_name(pc, quality, True) for pc in (0, 1, 5, 6)] == ['C', 'Db', 'F', 'Gb']
        assert [root_name(pc, quality, False) for pc in (0, 1, 5, 6)] == ['C', 'C#', 'F', 'F#']


@pytest.mark.parametrize('root, quality, bass, name', [
    (3, 'maj', 10, 'Eb/Bb'), (1, 'min', 8, 'C#m/G#'), (0, 'maj', 10, 'C/Bb'), (7, 'min', 10, 'Gm/Bb'),
    (1, 'maj', 11, 'Db/Cb'), (6, 'maj', 4, 'F#/E'), (6, 'maj', 1, 'Gb/Db'), (0, 'dim7', 3, 'B#dim7/D#'),
    (0, 'dim7', 9, 'B#dim7/A'), (5, 'sus4', 10, 'Fsus4/Bb'), (9, 'min7b5', 3, 'Am7b5/Eb'),
])
def test_an_unforced_bass_is_spelled_by_its_place_in_the_chord(root, quality, bass, name):
    assert chord_name(root, quality, QUALITIES[quality], bass) == name


@pytest.mark.parametrize('root, quality, bass, flats, name', [
    (0, 'maj', 10, False, 'C/A#'), (0, 'maj', 10, True, 'C/Bb'),                # the first as in c34b.png
    (3, 'maj', 10, False, 'D#/A#'), (3, 'maj', 10, True, 'Eb/Bb'), (6, 'maj', 4, True, 'Gb/E'),
])
def test_a_forced_spelling_decides_the_bass(root, quality, bass, flats, name):
    assert chord_name(root, quality, QUALITIES[quality], bass, flats=flats) == name


def test_a_bass_outside_the_chord_is_a_flat_only_beside_a_flat_root():
    assert chord_name(0, 'maj', QUALITIES['maj'], 6) == 'C/F#'
    assert chord_name(3, 'maj', QUALITIES['maj'], 8) == 'Eb/Ab'


def test_every_spelling_of_every_root_reads_back_as_the_same_notes():
    for quality, intervals in QUALITIES.items():
        for root in range(12):
            for bass in (None, *range(12)):
                for flats in (None, True, False):
                    name = chord_name(root, quality, intervals, bass, flats=flats)
                    assert parse_chord(name) == Chord(root, intervals, bass), name


@pytest.mark.parametrize('quality, intervals, name', [
    ('maj7', {4, 11}, 'Cmaj7'), ('min7', {3, 10}, 'Cm7'),       # without the fifth, as Cubase stores some
    ('maj7', {7, 11}, 'Cmaj7'), ('maj', set(), 'C'),
    ('7', {4, 10, 2}, 'C9'), ('min', {2}, 'Cmadd9'), ('7sus2', {10, 1}, 'C7sus2b9'),
])
def test_the_basic_chord_names_it_even_with_notes_of_its_own_left_out(quality, intervals, name):
    assert chord_name(0, quality, frozenset(intervals)) == name
    assert parse_chord(name).intervals >= QUALITIES[quality] | intervals


@pytest.mark.parametrize('quality, intervals', [
    ('maj', {4, 7, 10}),                # a seventh isn't a tension
    ('min', {3, 4, 7}),
])
def test_a_note_that_is_not_a_tension_has_no_name(quality, intervals):
    assert chord_name(0, quality, frozenset(intervals)) is None
