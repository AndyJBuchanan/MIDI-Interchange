"""Canonical event representation.

Each event wraps the original mido message (whose own ``time`` attribute is
ignored) with an exact absolute time and a stable sequence number. Keeping the
parsed message object preserves payloads verbatim: SysEx bytes, unknown meta
events (``UnknownMetaMessage``), sequencer-specific data and text events, which
mido decodes as latin-1 and therefore round-trips byte-exactly.

Events are treated as immutable once imported; clips share event lists freely.
"""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from fractions import Fraction

import mido

Msg = mido.Message | mido.MetaMessage

# Meta types that live in the workspace tempo map rather than in tracks.
TIMING_META = {"set_tempo", "time_signature"}
# Meta types shown as indicators on the timeline.
TEXT_META = {"lyrics", "text", "marker", "cue_marker", "copyright",
             "instrument_name", "program_name", "device_name"}
# Channel-mode CCs (All Sound Off, Reset All, All Notes Off, ...) are not
# carried as state into an exported range.
MODE_CCS = range(120, 128)


@dataclass(slots=True)
class Event:
    time: Fraction  # quarter notes, relative to the owning clip's start
    msg: Msg
    seq: int        # original order within the source file; ties broken by this

    @property
    def type(self) -> str:
        return self.msg.type

    @property
    def channel(self) -> int | None:
        return getattr(self.msg, "channel", None)


def is_note_on(msg: Msg) -> bool:
    return msg.type == "note_on" and msg.velocity > 0


def is_note_off(msg: Msg) -> bool:
    return msg.type == "note_off" or (msg.type == "note_on" and msg.velocity == 0)


def is_channel_msg(msg: Msg) -> bool:
    return not msg.is_meta and msg.type != "sysex"


def display_text(msg: Msg) -> str:
    """Best-effort human-readable text for a text meta event (see ``display_raw``)."""
    return display_raw(getattr(msg, "text", None) or getattr(msg, "name", None) or "")


def display_raw(raw: str) -> str:
    """Readable text for a string as mido holds it.

    mido decodes meta text as latin-1 (lossless). Most modern tools write UTF-8,
    and Cubase writes Windows-1252, sometimes with zero bytes after a word, so
    try those for display; what is stored is never altered. Text that isn't
    latin-1 is already readable: a name read from a project.
    """
    try:
        data = raw.encode("latin-1").rstrip(b"\0")
    except UnicodeEncodeError:
        return raw.rstrip("\0")
    for encoding in ("utf-8", "cp1252"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            pass
    return data.decode("latin-1")


def meta_text(text: str) -> str:
    """The string mido should hold for text read from a project: its
    Windows-1252 bytes, as Cubase exports them, or its UTF-8 bytes when it
    doesn't fit, so nothing is lost. An accent stored as a separate character is
    joined to its letter first, so that it fits."""
    text = unicodedata.normalize("NFC", text)
    try:
        data = text.encode("cp1252")
    except UnicodeEncodeError:
        data = text.encode("utf-8")
    return data.decode("latin-1")


# Lyrics read from a Cubase project hold the word and its sounds together:
# "word[sounds]", then a space unless the word goes on in the next lyric. A
# later note that the word is held over has a lyric too, with "-" as its sound:
# "[-]", or "-[-]" where the project itself has a hyphen. These functions are the
# only place that knows the form. They work on mido's strings; a lyric from a
# MIDI file never goes through them.

HELD = "-"
VOWELS = frozenset("aa ae ah ao aw ay eh er ey ih iy ow oy uh uw".split())     # of the mnemonic sounds


def join_lyric(word: str, sounds: str, space: bool) -> str:
    """One lyric from a project. A word without sounds gets none, except that
    one with a bracket of its own gets an empty "[]", so that taking the last
    brackets off never takes part of the word."""
    if sounds or "[" in word or "]" in word:
        word = f"{word}[{sounds}]"
    return word + (" " if space else "")


def split_lyric(raw: str) -> tuple[str, str, str]:
    """(word, sounds, space after it) of a lyric made by ``join_lyric``."""
    body, space = (raw[:-1], " ") if raw.endswith(" ") else (raw, "")
    at = body.rfind("[") if body.endswith("]") else -1
    return (body, "", space) if at < 0 else (body[:at], body[at + 1:-1], space)


def held_lyric(space: bool, typed: bool = False) -> str:
    """The lyric of a later note a word is held over, with the word's own space
    after it. ``typed``: the project has a hyphen there, which is kept."""
    return join_lyric(HELD if typed else "", HELD, space)


def is_held(raw: str) -> bool:
    """Whether a lyric of a project's was made by ``held_lyric``."""
    word, sounds, _space = split_lyric(raw)
    return sounds == HELD and word in ("", HELD)


def is_added(raw: str) -> bool:
    """Whether it is a held note's that the project has no lyric for."""
    return is_held(raw) and split_lyric(raw)[0] == ""


def share_sounds(sounds: str, notes: int) -> list[str] | None:
    """A word's sounds shared between its notes, a syllable each: "l ih v ih ng"
    over two is "l ih" and "v ih ng". Consonants go with the vowel after them, and
    any at the end stay on the last note. With notes to spare the last vowel is
    held, "aa" and "aa r"; with vowels to spare the last note has the rest. None
    when there is no vowel to hold."""
    each = sounds.split()
    ends = [i + 1 for i, sound in enumerate(each) if sound in VOWELS]
    if not ends:
        return None
    if notes > len(ends):
        last = ends[-1]
        each[last:last] = [each[last - 1]] * (notes - len(ends))
        ends += range(last + 1, last + 1 + notes - len(ends))
    cuts = [0, *ends[:notes - 1], len(each)]
    return [" ".join(each[a:b]) for a, b in zip(cuts, cuts[1:])]


def omnivocal_lyrics(word: str, held: list[str]) -> list[str]:
    """What to write for a word of a project and the ``held`` lyrics of its later
    notes, so that an Omnivocal track in Cubase 16 sings it as the project does.
    Cubase sings a hyphen after a word with brackets as a sound of its own, so each
    note gets its share of the sounds instead. A hyphen does hold a word without
    brackets, for one with no sounds or no known vowel. Brackets that the word
    already ends in, as after a trip to Cubase with them, are not doubled."""
    text, sounds, space = split_lyric(word)
    spaces = [space, *(split_lyric(raw)[2] for raw in held)]
    if sounds and text.endswith("]") and "[" in text:
        text = text[:text.rindex("[")]
    shares = [sounds] if not held else share_sounds(sounds, len(spaces))
    if shares is None:
        return [text + space, *(HELD + after for after in spaces[1:])]
    said = [f"[{share}]" if share else "" for share in shares]
    return [first + share + after for first, share, after in zip([text] + [""] * len(held), said, spaces)]


@dataclass(slots=True)
class Note:
    start: Fraction
    end: Fraction
    channel: int
    pitch: int
    velocity: int
    on: Event
    off: Event | None  # None when the note was never released in the source


def pair_notes(events: list[Event], end_time: Fraction) -> tuple[list[Note], list[Event]]:
    """Pair note-on/off events FIFO per (channel, pitch).

    FIFO matches how most synths and DAWs resolve overlapping notes of the same
    pitch. Unreleased notes are closed at ``end_time``. Returns (notes sorted by
    start, orphan note-off events).
    """
    open_notes: dict[tuple[int, int], list[Event]] = {}
    notes: list[Note] = []
    orphans: list[Event] = []
    for ev in events:
        m = ev.msg
        if is_note_on(m):
            open_notes.setdefault((m.channel, m.note), []).append(ev)
        elif is_note_off(m):
            stack = open_notes.get((m.channel, m.note))
            if stack:
                on = stack.pop(0)
                notes.append(Note(on.time, ev.time, m.channel, m.note, on.msg.velocity, on, ev))
            else:
                orphans.append(ev)
    for (ch, pitch), stack in open_notes.items():
        for on in stack:
            notes.append(Note(on.time, max(end_time, on.time), ch, pitch, on.msg.velocity, on, None))
    notes.sort(key=lambda n: (n.start, n.on.seq))
    return notes, orphans
