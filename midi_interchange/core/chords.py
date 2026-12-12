"""Chord tracks: chord-name parsing, the tagging rule and the fixed voicing.

Design: docs/plans/0.6.0/chord-track.md. A chord track is a track whose events
are all markers or text and (at least 75% of them) chord names. It exports as
those events, always written as markers (default), or as block chords made from
the names. It holds one chord at a time, so its clips can't overlap
(document.clip_overlap_problem).

Parsing accepts the notations people use in markers and text, not only one
DAW's spelling. Text that is not recognised returns None: it is skipped, never
guessed. Pure logic: no Qt.

Pitch convention: C3 is MIDI note 60 (the Cubase and Reason convention).
"""
from __future__ import annotations

import re
from functools import lru_cache
from dataclasses import dataclass
from fractions import Fraction
from typing import Iterable, Iterator

from .document import Clip, Track
from .events import Event, display_text

ROLE = "chords"
EXPORT_TEXT = "text"
EXPORT_BLOCKS = "blocks"
EXPORT_BOTH = "both"
EXPORT_MODES = (EXPORT_TEXT, EXPORT_BLOCKS, EXPORT_BOTH)
TAGGABLE_KINDS = frozenset({"marker", "cue_marker", "text"})
MIN_SHARE = 0.75               # of a track's events that must parse as chord names, to tag it
VELOCITY = 80
ROOT_C3 = 60                   # root notes sit in the octave of C3 (F#2 .. F3)

_LETTERS = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}


@dataclass(frozen=True)
class Chord:
    """A parsed chord name. ``root`` is None for no chord (X, N.C.): silence."""
    root: int | None = None
    intervals: tuple[int, ...] = ()       # semitones above the root, ascending, without the root
    bass: int | None = None               # pitch class of a slash bass note

    @property
    def is_none(self) -> bool:
        return self.root is None


NO_CHORD = Chord()


def _note(text: str) -> tuple[int, str] | None:
    """A note name at the start of ``text``: (pitch class, the rest)."""
    if not text or text[0].lower() not in _LETTERS:
        return None
    pc, rest = _LETTERS[text[0].lower()], text[1:]
    if rest[:1] == "#":
        pc, rest = pc + 1, rest[1:]
    elif rest[:1] == "b":
        pc, rest = pc - 1, rest[1:]
    return pc % 12, rest


def _normalise(text: str) -> str:
    s = text.strip()
    for old, new in (("♯", "#"), ("♭", "b"), ("△", "maj"), ("Δ", "maj"), ("∆", "maj"),
                     ("°", "dim"), ("º", "dim"), ("ø", "m7b5"), ("Ø", "m7b5"),
                     ("–", "-"), ("−", "-"), ("6/9", "69")):
        s = s.replace(old, new)
    return re.sub(r"[()\s,]", "", s)


_TOKEN = re.compile(r"add(?:2|4|6|9|11|13)|sus(?:2|4)?|(?:b|#)(?:5|9|11|13)")


@lru_cache(maxsize=8192)
def parse_chord(text: str) -> Chord | None:
    """The chord a name stands for, NO_CHORD for X / N.C., None when it isn't a chord name."""
    s = _normalise(text)
    if not s:
        return None
    if s.lower().replace(".", "") in ("x", "nc"):
        return NO_CHORD
    bass = None
    if "/" in s:
        s, _slash, tail = s.rpartition("/")
        got = _note(tail)
        if got is None or got[1]:
            return None
        bass = got[0]
    got = _note(s)
    if got is None:
        return None
    root, rest = got
    return _quality(root, rest, bass)


def _quality(root: int, rest: str, bass: int | None) -> Chord | None:
    third: int | None = 4
    fifth = 7
    seventh: int | None = None
    extra: list[int] = []
    major_seventh = False
    diminished = False
    minor = False

    low = rest.lower()
    if low.startswith("dim"):
        third, fifth, diminished, minor, rest = 3, 6, True, True, rest[3:]
    elif low.startswith("aug"):
        fifth, rest = 8, rest[3:]
    elif rest.startswith("+"):
        fifth, rest = 8, rest[1:]
    elif low.startswith("maj"):
        major_seventh, rest = True, rest[5:] if low.startswith("major") else rest[3:]
    elif low.startswith("min"):
        third, minor, rest = 3, True, rest[5:] if low.startswith("minor") else rest[3:]
    elif rest.startswith("m"):
        third, minor, rest = 3, True, rest[1:]
    elif rest.startswith("-"):
        third, minor, rest = 3, True, rest[1:]
    elif rest.startswith("M"):                 # capital M: major (CM7)
        major_seventh, rest = True, rest[1:]
    if minor and not diminished:               # minor-major seventh: Cm(maj7), CmM7, Cmmaj7
        if rest.lower().startswith("maj"):
            major_seventh, rest = True, rest[3:]
        elif rest.startswith("M"):
            major_seventh, rest = True, rest[1:]
        if major_seventh and not rest[:1].isdigit():
            return None

    number = re.match(r"69|13|11|9|7|6|5|", rest).group(0)
    rest = rest[len(number):]
    if number:
        n = int(number)
        if n == 69:
            extra += [9, 14]
        elif n == 6:
            extra.append(9)
        elif n == 5:
            third = None                       # power chord
        else:
            seventh = 9 if diminished else 11 if major_seventh else 10
            if n >= 9:
                extra.append(14)
            if n == 11:
                extra.append(17)
            if n == 13:
                extra.append(21)               # a 13th chord leaves the 11th out
    elif major_seventh and minor:
        return None

    sus = None
    adds: list[int] = []
    alters: list[tuple[str, int]] = []
    while rest:
        m = _TOKEN.match(rest)
        if m is None:
            return None
        tok, rest = m.group(0), rest[m.end():]
        if tok.startswith("sus"):
            sus = {"sus2": 2, "sus4": 5, "sus": 5}[tok]
        elif tok.startswith("add"):
            adds.append({"2": 14, "4": 17, "6": 9, "9": 14, "11": 17, "13": 21}[tok[3:]])
        else:
            alters.append((tok[0], int(tok[1:])))

    tones = {fifth, *extra, *adds}
    if third is not None:
        tones.add(third)
    if seventh is not None:
        tones.add(seventh)
    if sus is not None:
        tones -= {3, 4}
        tones.add(sus)
    for accidental, degree in alters:
        flat = accidental == "b"
        if degree == 5:
            tones.discard(fifth)
            tones.add(6 if flat else 8)
        else:
            plain = {9: 14, 11: 17, 13: 21}[degree]
            tones.discard(plain)
            tones.add(plain - 1 if flat else plain + 1)
    return Chord(root, tuple(sorted(tones)), bass)


# -- names from a stored shape (the Cubase reader) -----------------------------------

_SHARP_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
_FLAT_NAMES = ("C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B")

# The interval set above the root (root excluded) -> the short ASCII name suffix that parse_chord reads.
SHAPE_SUFFIX: dict[frozenset[int], str] = {
    frozenset({4, 7}): "", frozenset({3, 7}): "m", frozenset({4, 7, 10}): "7",
    frozenset({4, 7, 11}): "maj7", frozenset({3, 7, 10}): "m7", frozenset({3, 6, 10}): "m7b5",
    frozenset({3, 6}): "dim", frozenset({4, 8}): "aug", frozenset({5, 7}): "sus4",
    frozenset({2, 7}): "sus2", frozenset({2, 7, 10}): "7sus2", frozenset({4, 7, 9}): "6",
    frozenset({3, 7, 9}): "m6", frozenset({2, 4, 7}): "add9", frozenset({2, 3, 7}): "madd9",
    frozenset({1, 4, 7, 10}): "7b9", frozenset({4, 6, 7, 10}): "7#11", frozenset({3, 7, 11}): "m(maj7)",
}


def chord_name(root: int, intervals: Iterable[int], bass: int | None = None, *, none: bool = False,
               flats: bool = False) -> str | None:
    """The short ASCII name for a chord given as root pitch class, interval set and optional slash
    bass, or None when the shape is not in SHAPE_SUFFIX (never guessed). ``none``: no chord, "X".
    ``flats`` writes the root and bass with flats instead of sharps."""
    if none:
        return "X"
    suffix = SHAPE_SUFFIX.get(frozenset(intervals))
    if suffix is None:
        return None
    names = _FLAT_NAMES if flats else _SHARP_NAMES
    name = names[root % 12] + suffix
    return name + "/" + names[bass % 12] if bass is not None else name


def voicing(chord: Chord) -> tuple[int, ...]:
    """The fixed voicing, as MIDI notes in ascending order. Close position from the
    root (in the octave of C3, F#2 to F3) with tensions stacked above it, and always
    one bass note in the octave below the root: the root itself, or the slash bass
    note for a slash chord (so slash chords and plain chords move alike). No chord:
    no notes."""
    if chord.root is None:
        return ()
    root = ROOT_C3 + chord.root if chord.root <= 5 else ROOT_C3 - 12 + chord.root
    pitches = {root, *(root + i for i in chord.intervals)}
    pitches.add(root - 12 + ((chord.bass - chord.root) % 12 if chord.bass is not None else 0))
    return tuple(sorted(pitches))


# -- events ------------------------------------------------------------------------

def event_text(event: Event) -> str | None:
    """The text of a marker/text event, None for any other event."""
    if event.msg.type not in TAGGABLE_KINDS:
        return None
    return display_text(event.msg)


def track_events(track: Track) -> list[Event]:
    return [e for c in track.clips for e in c.events]


def count_chord_names(events: Iterable[Event]) -> tuple[int, int]:
    """(events that parse as chord names, all events)."""
    parsed = total = 0
    for e in events:
        total += 1
        text = event_text(e)
        if text is not None and parse_chord(text) is not None:
            parsed += 1
    return parsed, total


def tag_problem(track: Track) -> str | None:
    """Why a track can't be tagged as a chord track, or None when it can (checked once, at tagging)."""
    events = track_events(track)
    if not events:
        return "This track has no events to read as chords"
    if any(e.msg.type not in TAGGABLE_KINDS for e in events):
        return "Only a track that holds just markers or text can be a chord track"
    parsed, total = count_chord_names(events)
    if parsed < MIN_SHARE * total:
        return f"Only {parsed} of {total} events are chord names"
    return None


def is_block_track(track: Track) -> bool:
    """A chord track whose events are replaced by block chords on export (its events are not written)."""
    return track.role == ROLE and track.chord_export == EXPORT_BLOCKS


def writes_blocks(track: Track) -> bool:
    """A chord track that exports block chords: on their own, or beside its events."""
    return track.role == ROLE and track.chord_export in (EXPORT_BLOCKS, EXPORT_BOTH)


def writes_both(track: Track) -> bool:
    """A chord track that exports its events and, on a second track, the block chords."""
    return track.role == ROLE and track.chord_export == EXPORT_BOTH


def unparsed_count(tracks: Iterable[Track]) -> int:
    """Events skipped because they aren't chord names, in tracks that export block chords
    (muted clips excluded)."""
    skipped = 0
    for t in tracks:
        if writes_blocks(t):
            for c in t.clips:
                if not c.muted:
                    skipped += sum(1 for e in c.events
                                   if (x := event_text(e)) is not None and parse_chord(x) is None)
    return skipped


def clip_chords(clip: Clip) -> list[tuple[Fraction, Fraction, Chord, Event]]:
    """A clip's chords as (start, end, chord, event) in workspace time, inside its trims.
    Each chord is held to the next chord name (X included: it ends the one before and sounds
    nothing), the last to the clip's visible end. A clip trimmed at the left starts with the
    chord in force at its new edge: that entry starts at the edge, its event (which is before
    it) unchanged. Names that don't parse are skipped.
    No-chord entries are returned so callers can tell silence from a gap; they have no notes."""
    lo, hi = clip.start, clip.end
    parsed: list[tuple[Fraction, Chord, Event]] = []
    held: tuple[Chord, Event] | None = None          # in force at the trimmed edge
    for e in clip.events:
        text = event_text(e)
        if text is None:
            continue
        t = e.time + clip.offset
        if t >= hi:
            continue
        chord = parse_chord(text)
        if chord is None:
            continue
        if t < lo:
            held = (chord, e)
        else:
            parsed.append((t, chord, e))
    if held is not None and (not parsed or parsed[0][0] > lo):
        parsed.insert(0, (lo, *held))
    out = []
    for i, (t, chord, e) in enumerate(parsed):
        end = parsed[i + 1][0] if i + 1 < len(parsed) else hi
        out.append((t, end, chord, e))
    return out


def sounding_chords(clip: Clip, lo: Fraction, hi: Fraction | None
                    ) -> Iterator[tuple[Fraction, Fraction, Chord, Event, Fraction]]:
    """Chords with notes that sound in [lo, hi) (hi None: unbounded), cut to it:
    (start, end, chord, event, uncut start). The uncut start is the event's own time, so a chord
    cut by a left trim counts as cut, as a note does."""
    for a, b, chord, e in clip_chords(clip):
        if chord.is_none:
            continue
        a2, b2 = max(a, lo), (b if hi is None else min(b, hi))
        if b2 > a2:
            yield a2, b2, chord, e, min(a, e.time + clip.offset)
