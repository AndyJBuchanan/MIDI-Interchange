"""Chord names, and chord tracks: reading the spellings people use, writing a short
plain name for a stored chord, and what a chord track plays when.
What they do: docs/APP.md, "Chord tracks". Pure logic: no Qt.

``track_spans`` is the one place that works out what sounds when on a chord
track. The lane, the names, the block chords and every export use it, so trims,
splits, gaps, muted clips and range starts have no chord code of their own.
Whether a clip fits on a chord track is ``Workspace.fit_problem``.

``parse_chord`` returns None for text it doesn't know: it is never guessed.
``chord_name`` writes names that ``parse_chord`` reads back as the chord's notes
(with any of the basic chord's notes that weren't stored), so where the short
form would be misread it is spelled out: C with a sharp ninth is "Cadd#9", as
"C#9" is C sharp with a ninth.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from typing import TYPE_CHECKING, Iterable

from .events import Event, Msg, display_text, is_note_off, is_note_on, meta_text

if TYPE_CHECKING:                       # document.py uses this module
    from .document import Clip, Track


@dataclass(frozen=True)
class Chord:
    """A parsed chord name. ``root`` is None for no chord (X, N.C.): silence."""
    root: int | None = None               # pitch class 0-11
    intervals: frozenset[int] = frozenset()   # semitones above the root, 1-11
    bass: int | None = None               # pitch class of a slash bass note


NO_CHORD = Chord()


# -- names from a stored chord -------------------------------------------------------

# The basic chords, as semitones above the root.
QUALITIES: dict[str, frozenset[int]] = {name: frozenset(tones) for name, tones in {
    "maj": (4, 7), "min": (3, 7), "sus4": (5, 7), "sus2": (2, 7), "dim": (3, 6), "aug": (4, 8),
    "maj7": (4, 7, 11), "7": (4, 7, 10), "min7": (3, 7, 10), "min6": (3, 7, 9), "min7b5": (3, 6, 10),
    "minmaj7": (3, 7, 11), "7sus4": (5, 7, 10), "7sus2": (2, 7, 10), "dim7": (3, 6, 9), "maj7#5": (4, 8, 11),
}.items()}

_TRIADS = {"maj": "", "min": "m", "sus4": "sus4", "sus2": "sus2", "dim": "dim", "aug": "aug", "min6": "m6"}
# Seventh chords as (before the number, after it): a ninth, eleventh or thirteenth takes the 7's place.
_SEVENTHS = {"maj7": ("maj", ""), "7": ("", ""), "min7": ("m", ""), "min7b5": ("m", "b5"),
             "minmaj7": ("m(maj", ")"), "7sus4": ("", "sus4"), "7sus2": ("", "sus2"), "maj7#5": ("maj", "#5")}
# A tension's semitones above the root -> (its name, the natural tension it alters).
_TENSIONS = {1: ("b9", 2), 2: ("9", None), 3: ("#9", 2), 5: ("11", None), 6: ("#11", 5), 8: ("b13", 9),
             9: ("13", None)}

_SHARP_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
_FLAT_NAMES = ("C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B")


# How Cubase spells the root of a chord whose spelling nobody forced: by the root and the basic chord,
# whatever the scale (the owner's tests, c36-spelling*.cpr). The roots written with a flat for each:
_UNFORCED_FLATS = {quality: frozenset(roots) for qualities, roots in (
    (("maj", "maj7", "maj7#5", "aug", "sus2", "7sus2", "7sus4", "minmaj7"), (1, 3, 6, 8, 10)),
    (("7", "sus4"), (1, 3, 8, 10)),
    (("min", "min6", "min7"), (3, 10)),
    (("dim", "min7b5", "dim7"), ()),
) for quality in qualities}
_UNFORCED_DIM7 = {0: "B#", 5: "E#"}             # the two white keys not written plainly

_FLAT_SEVENTH = 10
# Semitones above the root -> letters above it, for the notes of the basic chords: a third is two letters up.
_LETTER_STEPS = {2: 1, 3: 2, 4: 2, 5: 3, 6: 4, 7: 4, 8: 4, 9: 5, 10: 6, 11: 6}


def note_name(pitch_class: int, flats: bool = False) -> str:
    return (_FLAT_NAMES if flats else _SHARP_NAMES)[pitch_class % 12]


def root_name(root: int, quality: str, flats: bool | None = None) -> str:
    """A chord's root as Cubase writes it. ``flats`` is a forced spelling (True
    flats, False sharps), or None where none was forced."""
    if flats is None:
        if quality == "dim7" and root % 12 in _UNFORCED_DIM7:
            return _UNFORCED_DIM7[root % 12]
        flats = root % 12 in _UNFORCED_FLATS[quality]
    return note_name(root, flats)


def bass_name(bass: int, root: int, quality: str, root_text: str, flats: bool | None = None) -> str:
    """A slash bass note as Cubase writes it. A forced spelling (``flats``, as for
    ``root_name``) decides it. Otherwise a note of the basic chord, or its flat
    seventh, takes the letter of its place in the chord: the third of G minor is
    Bb, never A#. Any other note (how Cubase writes those isn't known) is a flat
    beside a root written with one, and otherwise a sharp."""
    semitones = (bass - root) % 12
    if flats is None and (semitones in QUALITIES[quality] or semitones == _FLAT_SEVENTH):
        steps = 6 if quality == "dim7" and semitones == 9 else _LETTER_STEPS[semitones]
        letter = "CDEFGAB"[("CDEFGAB".index(root_text[0]) + steps) % 7]
        bend = (bass - _LETTERS[letter.lower()] + 6) % 12 - 6
        if abs(bend) <= 1:                      # never a double sharp or flat
            return letter + {-1: "b", 0: "", 1: "#"}[bend]
    return note_name(bass, flats is True or root_text.endswith("b"))


def chord_name(root: int, quality: str, intervals: frozenset[int], bass: int | None = None, *,
               flats: bool | None = None) -> str | None:
    """The name of a chord given as its root pitch class, its basic chord (a key of
    ``QUALITIES``), its semitones above the root and an optional bass pitch class.
    ``flats`` is as for ``root_name``.
    The basic chord names it even when some of its own notes are left out, as
    Cubase stores some chords without their fifth. None when another note isn't
    a ninth, eleventh or thirteenth."""
    base = QUALITIES[quality]
    extras = set(intervals) - base
    if not extras <= set(_TENSIONS):
        return None
    triad = quality in _TRIADS
    if triad:
        name = _TRIADS[quality]
        if quality in ("maj", "min") and 9 in extras:
            name, extras = name + "6", extras - {9}
        if name.endswith("6") and 2 in extras:
            name, extras = name + "/9", extras - {2}
    elif quality == "dim7":
        name = "dim7"
    else:
        head, tail = _SEVENTHS[quality]
        number = "7"
        for degree, needs in (("13", {2, 9}), ("11", {2, 5}), ("9", {2})):
            if needs <= extras:
                number, extras = degree, extras - needs
                break
        # "9sus4", but "m9b5" and "maj9#5"
        name = head + number + tail
    for semitones in sorted(extras, key=lambda s: (s not in (1, 2, 3), s)):     # ninths first
        label, natural = _TENSIONS[semitones]
        # A plain "b9" after a number replaces the natural ninth, and after a note letter it would read
        # as the note's own flat: "add" says it is one more note.
        add = triad or natural is None or natural in set(intervals) - base
        name += ("add" if add else "") + label
    # Over its flat seventh a major chord is spelled as a 7 chord: "F#/E", though it is "Gb" alone.
    seventh_below = quality == "maj" and bass is not None and (bass - root) % 12 == _FLAT_SEVENTH
    root_text = root_name(root, "7" if seventh_below else quality, flats)
    text = root_text + name
    return text + "/" + bass_name(bass, root, quality, root_text, flats) if bass is not None else text


# -- reading names -------------------------------------------------------------------

_LETTERS = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}
_DEGREES = {"5": 7, "9": 14, "11": 17, "13": 21}           # semitones of the natural degree
_ADDS = {"2": 14, "4": 17, "6": 9, "9": 14, "11": 17, "13": 21}

_QUALITY = re.compile(
    r"(?P<dim>(?i:dim)|o(?=7))|(?P<aug>(?i:aug)|\+(?!5))|(?P<minmaj>(?i:minj))|(?P<maj>(?i:major|maj)|[Mm]a(?=\d|$))"
    r"|(?P<min>(?i:minor|min)|[Mm]i(?=\d|$|maj|M)|m|-)|(?P<bigm>M)")
_MINOR_MAJOR = re.compile(r"(?i:major|maj|ma(?=\d))|M")
_TOKEN = re.compile(r"add(?P<add>(?:b|#)(?:9|11|13)|2|4|6|9|11|13)|sus(?P<sus>2|4)?|(?P<alt>(?:b|#)(?:5|9|11|13))"
                    r"|\+(?P<plus5>5)")
_TENSION = re.compile(r"(?:b|#)(?:5|9|11|13)|7|9|11|13|6")     # after a slash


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


def plain_letters(name: str) -> str:
    """A chord name with its symbols in plain letters, which every DAW reads:
    "A♭" as "Ab", "C△7" as "Cmaj7". The rest stays as typed."""
    for old, new in (("♯", "#"), ("♭", "b"), ("°", "dim"), ("º", "dim"), ("ø7", "m7b5"), ("Ø7", "m7b5"),
                     ("ø", "m7b5"), ("Ø", "m7b5")):
        name = name.replace(old, new)
    return re.sub(r"[△Δ∆](?=\d)", "maj", name)   # on its own the sign is read two ways, so it stays unknown


def _normalise(text: str) -> str:
    s = plain_letters(text.strip())
    for old, new in (("–", "-"), ("−", "-"), ("6/9", "69")):
        s = s.replace(old, new)
    s = re.sub(r"\^(?=\d)", "maj", s)
    return re.sub(r"[()\s,]", "", s)


@lru_cache(maxsize=8192)
def parse_chord(text: str) -> Chord | None:
    """The chord a name stands for, NO_CHORD for X / N.C., None when it isn't a chord name.

    After a slash a note letter is the bass, and a number (with or without a
    sharp or flat) is a tension, as Cubase writes them."""
    s = _normalise(text)
    if s.lower().replace(".", "") in ("x", "nc"):
        return NO_CHORD
    main, *after = s.split("/")
    bass = None
    tensions = []
    for i, part in enumerate(after):
        if _TENSION.fullmatch(part):
            tensions.append(part)
            continue
        got = _note(part)
        if got is None or got[1] or i != len(after) - 1:
            return None
        bass = got[0]
    got = _note(main)
    if got is None:
        return None
    root, rest = got
    tones = _tones(rest, tensions)
    if tones is None:
        return None
    return Chord(root, frozenset(t % 12 for t in tones) - {0}, bass)


def _tones(rest: str, slash_tensions: list[str]) -> set[int] | None:
    """The semitones above the root of a name's quality, e.g. "m7b5", or None."""
    third: int | None = 4
    fifth = 7
    seventh: int | None = None
    extra: list[int] = []
    major_seventh = diminished = minor = False

    m = _QUALITY.match(rest)
    if m:
        kind, rest = m.lastgroup, rest[m.end():]
        if kind == "dim":
            third, fifth, diminished = 3, 6, True
        elif kind == "aug":
            fifth = 8
        elif kind == "maj" or kind == "bigm":
            major_seventh = True
        else:
            third, minor = 3, True
            major_seventh = kind == "minmaj"
    if minor and not major_seventh:                    # minor-major seventh: Cm(maj7), CmM7
        second = _MINOR_MAJOR.match(rest)
        if second:
            major_seventh, rest = True, rest[second.end():]
            if not rest[:1].isdigit():
                return None

    number = re.match(r"69|13|11|9|7|6|5|2(?!\d)|", rest).group(0)
    rest = rest[len(number):]
    if number == "69":
        extra += [9, 14]
    elif number == "6":
        extra.append(9)
    elif number == "5":
        third = None                                   # power chord
    elif number == "2":
        extra.append(14)                               # C2: C with an added second
    elif number:
        seventh = 9 if diminished else 11 if major_seventh else 10
        if number != "7":
            extra.append(14)
        if number == "11":
            extra.append(17)
        if number == "13":
            extra.append(21)                           # a 13th chord leaves the 11th out
    elif major_seventh and minor:
        return None

    sus = None
    adds: list[int] = []
    alters: list[str] = []
    while rest:
        t = _TOKEN.match(rest)
        if t is None:
            return None
        rest = rest[t.end():]
        if t["add"]:
            bent = {"b": -1, "#": 1}.get(t["add"][0], 0)
            adds.append(_ADDS[t["add"].lstrip("b#")] + bent)
        elif t["alt"]:
            alters.append(t["alt"])
        elif t["plus5"]:
            alters.append("#5")
        else:
            sus = 2 if t["sus"] == "2" else 5
    for tension in slash_tensions:
        if tension[0] in "b#":
            alters.append(tension)
        elif tension == "7":
            if seventh is not None:
                return None
            seventh = 9 if diminished else 10
        else:
            adds.append(_ADDS[tension])

    tones = {fifth, *extra}
    if third is not None:
        tones.add(third)
    if seventh is not None:
        tones.add(seventh)
    if sus is not None:
        tones -= {third}
        tones.add(sus)
    for alter in alters:
        flat, degree = alter[0] == "b", alter[1:]
        plain = fifth if degree == "5" else _DEGREES[degree]
        tones.discard(plain)
        tones.add(_DEGREES[degree] + (-1 if flat else 1))
    return tones | set(adds)


# -- chord tracks: the names on them -------------------------------------------------

NAME_TYPES = ("marker", "text", "cue_marker")   # the events that can hold a chord name
EXPORTS = ("markers", "blocks", "both")         # Track.chord_export
VELOCITY = 80                                   # of block chords
NAMES_NEEDED = Fraction(3, 4)                   # of a track's marker and text events, for it to be tagged


def chord_in(msg: Msg) -> Chord | None:
    """The chord a marker or text event names, NO_CHORD for X, else None."""
    return parse_chord(display_text(msg)) if msg.type in NAME_TYPES else None


def name_for_export(msg: Msg) -> str:
    """A chord name's text as mido should write it: the bytes it came with,
    unless it has symbols to put in plain letters."""
    shown = display_text(msg)
    plain = plain_letters(shown)
    return msg.text if plain == shown else meta_text(plain)


def unwelcome(clips: Iterable[Clip]) -> str | None:
    """What in these clips keeps them off a chord track ("notes"), or None.
    Everything in them counts, whether trimmed away or muted. Any text or
    information event is welcome but a lyric."""
    for clip in clips:
        for ev in clip.events:
            m = ev.msg
            what = ("notes" if is_note_on(m) or is_note_off(m) else "lyrics" if m.type == "lyrics"
                    else "SysEx" if m.type == "sysex" else None if m.is_meta else "controllers")
            if what:
                return what
    return None


def content_problem(clips: Iterable[Clip]) -> str | None:
    """``unwelcome``, as a message."""
    what = unwelcome(clips)
    return f"This track has {what}. A chord track holds only markers or text" if what else None


def names_problem(clips: Iterable[Clip]) -> str | None:
    """Why too few of the clips' marker and text events are chord names (X is
    one) for a chord track, or None. The halves of a split clip share their
    events, which count once."""
    lists = {id(c.events): c.events for c in clips}.values()
    names = [chord_in(ev.msg) is not None for events in lists for ev in events if ev.msg.type in NAME_TYPES]
    if not any(names):
        return "This track has no chord names"
    if sum(names) < NAMES_NEEDED * len(names):
        return f"Only {sum(names)} of {len(names)} markers are chord names. A chord track needs at least 75%"
    return None


def last_name_time(clip: Clip) -> Fraction | None:
    """Where the clip's last chord name (or X) is, in clip time."""
    return next((ev.time for ev in reversed(clip.events) if chord_in(ev.msg) is not None), None)


# -- chord tracks: what sounds when --------------------------------------------------

@dataclass(frozen=True)
class Span:
    """A stretch of a chord track, in workspace time, with one thing in force: a
    chord, several named at the same position, or an X. Silence without an X has
    no span."""
    start: Fraction
    end: Fraction
    events: tuple[Event, ...]           # the names in force: written at the start, and wherever it is repeated
    chords: tuple[Chord, ...]           # one for each name; empty for X

    @property
    def label(self) -> str:
        """The names as the lane shows them: "D + G", or "D ×2" for the same one twice."""
        counts: dict[str, int] = {}
        for ev in self.events:
            name = display_text(ev.msg).strip()
            counts[name] = counts.get(name, 0) + 1
        return " + ".join(name if n == 1 else f"{name} ×{n}" for name, n in counts.items())


def clip_spans(clip: Clip) -> list[Span]:
    """What a clip plays inside its trims, whether or not it is muted. A chord
    lasts until the next name or the end of the clip, through any other text. A
    clip trimmed or split partway through a chord starts with it. A name with no
    length, on the clip's very end, isn't there."""
    named: list[tuple[Fraction, list[tuple[Event, Chord]]]] = []
    for ev in clip.events:
        chord = chord_in(ev.msg)
        if chord is None:
            continue
        if not named or named[-1][0] != ev.time:
            named.append((ev.time, []))
        named[-1][1].append((ev, chord))
    out = []
    for i, (at, group) in enumerate(named):
        until = named[i + 1][0] if i + 1 < len(named) else clip.length
        lo, hi = max(at, clip.trim_start), min(until, clip.trim_end)
        if hi <= lo:
            continue
        sounding = [(ev, c) for ev, c in group if c.root is not None]       # an X beside a chord is ignored
        out.append(Span(clip.offset + lo, clip.offset + hi, tuple(ev for ev, _ in sounding or group[:1]),
                        tuple(c for _, c in sounding)))
    return out


def track_spans(track: Track) -> list[Span]:
    """What sounds when on a chord track, in order and never overlapping.
    Muted clips are silent, and so is any time without a span."""
    out: list[Span] = []
    for span in sorted((s for c in track.clips if not c.muted for s in clip_spans(c)), key=lambda s: s.start):
        if out and out[-1].end > span.start:    # clips only overlap while one is dragged
            last = out.pop()
            if last.start < span.start:
                out.append(Span(last.start, span.start, last.events, last.chords))
        out.append(span)
    return out


def voicing(chords: Iterable[Chord]) -> tuple[int, ...]:
    """The notes of block chords that sound together, lowest first (C3 is 60).
    Each chord has all its notes once, close together, with its root between F♯2
    and F3, so the top is E4 at most. Below that is one bass note between C1 and
    B1: the slash bass, or the root. Chords that share a note play it once."""
    notes: set[int] = set()
    for chord in chords:
        if chord.root is None:
            continue
        root = 54 + (chord.root - 54) % 12
        notes |= {root, *(root + step for step in chord.intervals)}
        notes.add(36 + (chord.root if chord.bass is None else chord.bass) % 12)
    return tuple(sorted(notes))
