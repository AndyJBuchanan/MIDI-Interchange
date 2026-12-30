"""Read the MIDI arrangement of a Cubase 15/16 project (.cpr), read-only.

Decoding: cpr_format. Format findings and evidence:
docs/investigation/formats/CUBASE_FILE_FORMAT.md. Returns the same (Source, tracks) result as the
other readers. Material the reader cannot represent is reported in the
source warnings; malformed or unsupported projects fail before the workspace
changes.
"""
from __future__ import annotations

import os
import struct
from bisect import bisect_left, bisect_right
from dataclasses import dataclass
from datetime import datetime
from fractions import Fraction as F

import mido

from . import cpr_format as cf
from .chords import chord_name, note_name
from .document import Clip, Source, Track, new_id, track_channels
from .events import HELD, Event, held_lyric, is_note_on, join_lyric, meta_text
from .import_smf import ImportError_
from .placement import source_length
from .timing import TempoChange, TempoMap, TimeSigChange

MAX_CPR_BYTES = 256 * 1024 * 1024
MAX_EVENTS = 1_000_000
SUPPORTED_MAJOR = (15, 16)
TICKS = 480                 # Cubase positions: ticks per quarter note
MAX_TIME = 1_000_000        # quarter notes; session/workspace bound
DEFAULT_RELEASE = 64
SCORE_SYMBOLS = 'Score Editor symbols and text in parts (including expression-map articulation texts) are not imported'
LYRICS_UNREAD = 'Some lyrics could not be read and are not imported'
SOUNDS_UNREAD = 'The pronunciation of some lyrics could not be read and is not imported'
NOTE_TEXTS = 'Text stored on notes, such as Cubase 15 Omnivocal beta lyrics, is not imported'


def _ticks(value: float) -> F:
    """Cubase stores f64 ticks, sometimes fractional (e.g. 102.953)."""
    if value != value or abs(value) > MAX_TIME * TICKS:
        raise ValueError('Position out of bounds')
    return F(value).limit_denominator(10**6) / TICKS


def _tempo_map(wk: cf.Walker, warn) -> TempoMap:
    """Tempo points, with ramps approximated by one step per beat at the
    tempo of each step's midpoint (as Cubase's own MIDI export does), and
    time-signature points. Ramps are linear in beats (tier 3 c20)."""
    tempos: list[TempoChange] = []
    ev = next((o for o in wk.objects.values() if o.cls.name == 'MTempoTrackEvent'), None)
    if ev is not None:
        points, _ = cf.tempo_points(wk, ev)
        prev = None
        for pt in points:
            if not 1 <= pt.bpm <= 1000 or pt.ticks < 0:
                raise ValueError('Invalid tempo point')
            beat = _ticks(pt.ticks)
            if pt.ramp and prev is not None and beat > prev[0]:
                warn('Tempo ramps are approximated with a tempo step every beat')
                b0, bpm0 = prev
                k = 0
                while b0 + k < beat:
                    a, b = b0 + k, min(b0 + k + 1, beat)
                    mid = (a + b) / 2
                    bpm = bpm0 + (pt.bpm - bpm0) * float((mid - b0) / (beat - b0))
                    tempos.append(TempoChange(a, round(60_000_000 / bpm)))
                    k += 1
            tempos.append(TempoChange(beat, round(60_000_000 / pt.bpm)))
            prev = (beat, pt.bpm)
    sigs: list[TimeSigChange] = []
    sig = next((o for o in wk.objects.values() if o.cls.name == 'MSignatureTrackEvent'), None)
    if sig is not None:
        for ticks, num, den in cf.signature_points(wk, sig):
            if not 1 <= num <= 255 or den not in (1, 2, 4, 8, 16, 32, 64, 128):
                raise ValueError('Invalid time signature')
            sigs.append(TimeSigChange(_ticks(ticks), num, den))
    return TempoMap(tempos, sigs)


def _tempo_points(wk: cf.Walker) -> list[cf.TempoPoint]:
    ev = next((o for o in wk.objects.values() if o.cls.name == 'MTempoTrackEvent'), None)
    return cf.tempo_points(wk, ev)[0] if ev is not None else []


def _seconds_to_ticks(points: list[cf.TempoPoint], seconds: float) -> int:
    """A linear-time-base position (seconds) as whole ticks through the
    tempo points, as Cubase's MIDI export writes it."""
    if seconds != seconds or abs(seconds) > MAX_TIME * 60:
        raise ValueError('Position out of bounds')
    return round(cf.seconds_to_ticks(points, seconds))


def _message(e: cf.CprEvent, warn):
    """A non-note event as a mido message, or None if not representable."""
    ch = e.channel
    a, b = e.data[0], e.data[1]
    if e.status == 0xB0:
        if 'cuOb' in e.props:
            warn('Controller curve shapes are not rendered; only the stored points are imported')
        return mido.Message('control_change', channel=ch, control=a, value=b)
    if e.status == 0xE0:
        if 'cuOb' in e.props:
            warn('Controller curve shapes are not rendered; only the stored points are imported')
        return mido.Message('pitchwheel', channel=ch, pitch=(b << 7 | a) - 8192)
    if e.status == 0xC0:
        return mido.Message('program_change', channel=ch, program=a)
    if e.status == 0xA0:
        return mido.Message('polytouch', channel=ch, note=a, value=b)
    if e.status == 0xD0:
        return mido.Message('aftertouch', channel=ch, value=a)
    return None


@dataclass
class _Lyric:
    at: F
    end: F              # where its stored length runs out; ``at`` when it has none
    ends_word: bool
    typed: bool         # only a hyphen: not a word, but a note the one before is held over
    msg: mido.MetaMessage


def _lyrics(wk: cf.Walker, score_events: list[cf.Obj], conv, warn) -> list[_Lyric]:
    """The lyrics among a part's score events, at their positions, as Cubase's
    MIDI export writes them, with the sounds kept in brackets after the word
    (events.join_lyric). Each is read on its own: one that can't be read is
    reported, and the rest of the part still comes in."""
    out = []
    for o in score_events:
        try:
            lyric = cf.score_lyric(wk, o)
            if lyric is None:
                warn(SCORE_SYMBOLS)
                continue
            at = _ticks(conv(lyric.position))
            if at < 0:
                raise ValueError('Lyric before its part')
            end = at + _ticks(min(lyric.duration, MAX_TIME * TICKS))
        except (ValueError, KeyError, IndexError, struct.error, OverflowError):
            warn(LYRICS_UNREAD)
            continue
        if lyric.sounds is None:
            warn(SOUNDS_UNREAD)
        typed = lyric.text == HELD
        text = (held_lyric(lyric.ends_word, typed=True) if typed
                else join_lyric(meta_text(lyric.text), meta_text(lyric.sounds or ''), lyric.ends_word))
        out.append(_Lyric(at, end, lyric.ends_word, typed, mido.MetaMessage('lyrics', text=text)))
    return out


def _held_notes(lyrics: list[_Lyric], starts: set[F]) -> list[tuple[F, mido.MetaMessage]]:
    """A lyric (events.held_lyric) for each later note a word is held over: those that start (``starts``)
    after it and before its stored length runs out, or the next word. Cubase stores no length for an
    unfinished syllable: it is held until the next lyric, whatever that is. Notes that start together
    share one. A note with a hyphen of the project's own has its lyric already; that hyphen can be held
    over more notes itself."""
    held = sorted((x for x in lyrics if x.end > x.at or not x.ends_word), key=lambda x: x.at)
    if not held:
        return []
    notes = sorted(starts - {x.at for x in lyrics if x.typed})
    every, words = sorted({x.at for x in lyrics}), sorted({x.at for x in lyrics if not x.typed})

    def until(places: list[F], at: F) -> int:
        """How many of the notes start before the first of ``places`` after ``at``."""
        k = bisect_right(places, at)
        return bisect_left(notes, places[k]) if k < len(places) else len(notes)

    out: dict[F, mido.MetaMessage] = {}
    for x in held:
        stop = min(bisect_left(notes, x.end), until(words, x.at))
        if not x.ends_word:
            stop = max(stop, until(every, x.at))
        for t in notes[bisect_right(notes, x.at):stop]:
            out[t] = mido.MetaMessage('lyrics', text=held_lyric(x.ends_word))
    return list(out.items())


def _clip_events(wk: cf.Walker, part: cf.Obj, label: str, warn, counter, transpose: int = 0,
                 linear_zero: float | None = None, points=()) -> list[Event]:
    """Events in content time (quarter notes from the part's content zero).
    transpose: the track's MIDI Modifiers transpose, added to note numbers as
    Cubase's MIDI export does (GA's Prologue: +24).
    linear_zero: for a linear-time-base part, the content zero in seconds;
    positions and lengths are seconds and become whole ticks through the
    tempo points, relative to the content zero's ticks."""
    if linear_zero is not None:
        zero_ticks = _seconds_to_ticks(points, linear_zero)

        def conv(sec: float) -> float:
            return _seconds_to_ticks(points, linear_zero + sec) - zero_ticks
    else:
        def conv(sec: float) -> float:
            return sec

    def length_of(pos: float, length: float) -> F:
        # A linear note's length is its converted end minus its converted start.
        return _ticks(conv(pos + length) - conv(pos)) if linear_zero is not None else _ticks(length)
    raw, problems, info = cf.decode_part_events(wk, part)
    for problem in problems:
        warn(f'{label}: {problem}; later events in this part are not imported')
    for cls in info.get('skipped', {}):
        if cls != 'MScoreEvent':
            warn(f'Part objects of type {cls} are not imported')
    lyrics = _lyrics(wk, info.get('score_events', []), conv, warn)
    out: list[tuple[F, mido.Message]] = []
    for e in raw:
        if cf.note_text(wk, e):
            warn(NOTE_TEXTS)            # before muted notes are left out: theirs counts too
        if e.muted:
            # Muted in Cubase's editors: silent, and left out of its MIDI export
            # (GA's kit: all 2,399 flagged notes absent from the export).
            warn('Muted notes are not imported')
            continue
        if e.channel > 15 or any(x > 127 for x in e.data[:1 if e.status in (0xC0, 0xD0) else 2]):
            # Cubase can store out-of-range values (orchestral verify file:
            # one aftertouch value of 201). Skip the event, keep the import.
            warn('Events with out-of-range MIDI values were skipped')
            continue
        at = _ticks(conv(e.position))
        if transpose and e.status in (0x90, 0xA0):
            note = e.data[0] + transpose
            if not 0 <= note <= 127:
                warn('Notes transposed outside 0-127 by a track transpose were skipped')
                continue
            e = cf.CprEvent(e.status, e.position, e.channel, bytes([note]) + e.data[1:], e.props,
                            e.length, e.tail, e.framed, e.flags)
        if e.status == 0x90:
            if e.length is None or e.length < 0:
                raise ValueError(f'{label}: invalid note length')
            off = e.props.get('OffV')
            release = round(1 + 126 * off) if isinstance(off, float) and 0 <= off <= 1 else DEFAULT_RELEASE
            if off == 0 and e.tail[-1:] == b'\x00':
                release = 0          # (v - 1) / 126 can't hold a release of 0: Cubase stores OffV 0.0 and a 0 tail byte
            out.append((at, mido.Message('note_on', channel=e.channel, note=e.data[0], velocity=max(1, e.data[1]))))
            out.append((at + length_of(e.position, e.length), mido.Message('note_off', channel=e.channel, note=e.data[0],
                                                            velocity=max(0, min(127, release)))))
        else:
            msg = _message(e, warn)
            if msg is None:
                warn(f'MIDI events of type 0x{e.status:02X} are not imported')
                continue
            out.append((at, msg))
    # Lyrics go first: the sort below keeps this order at equal times, so each
    # one comes just before the note it is sung on, as in Cubase's MIDI export.
    out[:0] = ([(x.at, x.msg) for x in lyrics]
               + _held_notes(lyrics, {t for t, m in out if is_note_on(m)}))
    counter[0] += len(out)
    if counter[0] > MAX_EVENTS:
        raise ValueError('Project exceeds the MIDI event limit')
    ordered = sorted(enumerate(out), key=lambda x: (x[1][0], x[0]))
    return [Event(t, m, i) for i, (t, m) in ordered]


def _markers(ms: list[cf.Marker]) -> list[tuple[F, str]]:
    """One marker track's markers: plain markers at their positions; cycle
    markers as a marker at the start and a closing 'name |' marker at the end,
    unless another marker or range of the track starts there."""
    starts = {_ticks(m.start) for m in ms}
    out: list[tuple[F, str]] = []
    for m in ms:
        if m.start < 0 or m.length < 0:
            raise ValueError('Invalid marker')
        start = _ticks(m.start)
        out.append((start, m.name))
        if m.is_range and m.length:
            end = _ticks(m.start + m.length)
            if end not in starts:
                out.append((end, f'{m.name} |'))
    out.sort(key=lambda x: x[0])
    return out


@dataclass
class _ChordTrack:
    tag_at: int                     # place among the project's tracks
    name: str
    muted: bool
    chords: list[tuple[F, str]]     # position, name
    scales: list[tuple[F, str]]


def _position(ticks: float) -> F:
    at = _ticks(ticks)
    if at < 0:
        raise ValueError('Position before the project start')
    return at


def _chord_tracks(wk: cf.Walker, versions: list[cf.Obj], warn) -> list[_ChordTrack]:
    """Each chord track's chords and scales, of its active track version only
    (``versions``: the other versions' objects). A chord muted in Cubase is an
    X. Each is read on its own: one that can't be read is left out and counted.
    A chord with a note that no name can show keeps its basic name, and is counted."""
    def active(events: list[cf.Obj]) -> list[cf.Obj]:
        return [o for o in events if not any(v.body_at <= o.tag_at < v.end for v in versions)]

    unreadable = (ValueError, KeyError, IndexError, struct.error, OverflowError)
    out: list[_ChordTrack] = []
    muted = damaged = simplified = 0
    for track in cf.chord_track_events(wk):
        chords: list[tuple[F, str]] = []
        for o in active(cf.chord_events(wk, track)):
            try:
                c = cf.decode_chord(wk, o)
                at = _position(c.position)
                plain = False
                if c.muted or c.quality is None:
                    name = 'X'
                else:
                    name = chord_name(c.root, c.quality, c.intervals, c.bass, flats=c.flats)
                    if name is None:
                        name = chord_name(c.root, c.quality, frozenset(), c.bass, flats=c.flats)
                        plain = True
            except unreadable:
                damaged += 1
                continue
            muted += c.muted
            simplified += plain
            chords.append((at, name))
        scales: list[tuple[F, str]] = []
        for o in active(cf.scale_events(wk, track)):
            try:
                position, root, scale = cf.decode_scale(wk, o)
                scales.append((_position(position), f'{note_name(root)} {scale}'))
            except unreadable:
                warn('Some scales in the chord track could not be read and are not imported')
        chords.sort(key=lambda x: x[0])
        scales.sort(key=lambda x: x[0])
        if chords or scales:
            out.append(_ChordTrack(track.tag_at, cf.node_name(wk, track) or 'Chord Track',
                                   cf.chord_track_muted(wk, track), chords, scales))
    if muted:
        warn(f'{muted} muted chord{" is" if muted == 1 else "s are"} imported as X (no chord)')
    if simplified:
        warn(f'{simplified} chord{" is" if simplified == 1 else "s are"} imported simplified, without '
             f'{"a note its name" if simplified == 1 else "notes their names"} can\'t show')
    if damaged:
        warn(f'{damaged} chord{"" if damaged == 1 else "s"} in the chord track could not be read and '
             f'{"is" if damaged == 1 else "are"} not imported')
    return out


def _bar_length(tempo_map: TempoMap, at: F) -> F:
    """Quarter notes in a bar at ``at``."""
    num, den = 4, 4
    for sig in tempo_map.timesigs:
        if sig.time <= at:
            num, den = sig.numerator, sig.denominator
    return F(4 * num, den)


def _text_track(name: str, kind: str, rows: list[tuple[F, str]], end: F, sid: str, muted: bool = False) -> Track:
    events = [Event(t, mido.MetaMessage(kind, text=meta_text(text)), i) for i, (t, text) in enumerate(rows)]
    return Track(new_id(), name, sid, [Clip(new_id(), events, end, source_id=sid)], original_name=name,
                 muted=muted, auxiliary=True)


def _meta_tracks(wk: cf.Walker, versions: list[cf.Obj], tempo_map: TempoMap, music_end: F, sid: str,
                 warn) -> list[Track]:
    """The marker tracks, each with its own name, and each chord track as a
    chord track of marker names with a text track of its scales beside it, in
    the project's track order.

    A marker clip ends on its last marker. A chord lasts until the next, and
    Cubase's chord track has no end, so its clip runs to the end of the song
    (``music_end``, or a later marker or scale), or for one bar after the last
    chord when nothing is later. The scales' clip ends with it."""
    found: list[tuple[int, list[Track]]] = []
    song_end = music_end
    for track in cf.marker_track_events(wk):
        rows = _markers(cf.markers(wk, track))
        if rows:
            end = rows[-1][0]
            song_end = max(song_end, end)
            found.append((track.tag_at, [_text_track(cf.node_name(wk, track) or 'Markers', 'marker', rows, end, sid)]))
    chord_tracks = _chord_tracks(wk, versions, warn)
    song_end = max([song_end, *(t for ct in chord_tracks for t, _ in ct.scales)])
    for ct in chord_tracks:
        last = max(t for t, _ in (ct.chords or ct.scales))
        end = song_end if song_end > last else last + _bar_length(tempo_map, last)
        made = []
        if ct.chords:
            made.append(_text_track(ct.name, 'marker', ct.chords, end, sid, ct.muted))
            made[0].is_chords = True            # it arrives as a chord track, unmuted (Workspace.tag_arrivals)
        if ct.scales:
            made.append(_text_track(f'{ct.name} (scales)', 'text', ct.scales, end, sid, ct.muted))
        found.append((ct.tag_at, made))
    return [t for _, made in sorted(found, key=lambda x: x[0]) for t in made]


class NoEnabledTracks(ImportError_):
    """Every track that could be imported is disabled in Cubase. Importing it is refused (there is nothing
    to bring in), but the project really does hold no importable tracks, so a mirror applies .source
    with no tracks instead of keeping the previous version."""

    def __init__(self, message: str, source: Source):
        super().__init__(message)
        self.source = source


def _all_disabled_message(count: int, notes: list[str]) -> str:
    """The failure for a project whose only importable tracks are disabled.
    The notes collected on the way go into the message so they are not lost."""
    one = count == 1
    text = (f'{count} track{"" if one else "s"} in the project {"is" if one else "are"} disabled in Cubase, '
            f'and no other track could be imported, so nothing was imported')
    return text + ''.join(f'; {n}' for n in notes if 'is disabled in Cubase' not in n)


def import_cubase(path: str | None, name: str, data: bytes = b'', *, byte_size=None, include_disabled: bool = False):
    """Return the same (Source, tracks) result as the SMF reader.

    include_disabled: tracks disabled in Cubase (Disable Track) are left out
    with a note; when true they are imported muted instead."""
    try:
        if not data:
            size = os.path.getsize(path)
            if size > MAX_CPR_BYTES:
                raise ValueError('Project exceeds the 256 MB limit')
            with open(path, 'rb') as fh:
                data = fh.read(MAX_CPR_BYTES + 1)
        if not cf.is_cubase_project(data[:16]):
            raise ValueError('Not a Cubase project file')
        container = cf.read_container(path, data)
        app, version = cf.app_version(container)
        try:
            major = int(version.split('.')[0])
        except ValueError:
            major = None
        if app != 'Cubase' or major not in SUPPORTED_MAJOR:
            raise ValueError(f'{app or "Unknown application"} {version or "(unknown version)"} projects are '
                             f'not supported; supported: Cubase {", ".join(map(str, SUPPORTED_MAJOR))}')
        wk, _ = cf.walk_archive(container, 'Arrangement1', skip=cf.READER_SKIP)
        warnings: list[str] = []

        def warn(text):
            if text not in warnings:
                warnings.append(text)

        tempo_map = _tempo_map(wk, warn)
        points = _tempo_points(wk)
        sid = new_id()
        counter = [0]
        shared: dict[int, list[Event]] = {}
        track_events = sorted((o for o in wk.objects.values() if o.cls.name in cf.TRACK_EVENTS),
                              key=lambda o: o.tag_at)
        folders = [o for o in wk.objects.values() if o.cls.name == 'MFolderTrack']
        # Parts inside an MTrackVariation belong to a track version that is not the active one
        # (the active version's parts sit on the track itself). Cubase plays and exports only the
        # active version, so they are left out.
        variations = [o for o in wk.objects.values() if o.cls.name == 'MTrackVariation']
        part_events = [o for o in wk.objects.values() if o.cls.name == 'MMidiPartEvent'
                       and not any(v.body_at <= o.tag_at < v.end for v in variations)]
        tracks: list[Track] = []
        names: list[str] = []
        skipped_disabled = 0
        for index, te in enumerate(track_events):
            name_ = cf.track_name(wk, te)
            names.append(name_)
            disabled, hidden = cf.track_disabled_hidden(wk, te)
            if disabled and not include_disabled:
                warn(f'Track "{name_}" is disabled in Cubase; not imported')
                skipped_disabled += 1
                continue
            flags = cf.track_state_flags(wk, te)
            if flags is None:
                raise ValueError(f'Track "{name_}": mute/solo state not found')
            muted, soloed = bool(flags & cf.TRACK_MUTE), bool(flags & cf.TRACK_SOLO)
            if disabled:
                muted = True            # include_disabled: silent, but there to inspect
            modifiers = cf.track_midi_modifiers(wk, te)
            transpose = sum(m.get('Transpose', 0) for m in modifiers)
            if not -127 <= transpose <= 127:
                raise ValueError(f'Track "{name_}": invalid transpose {transpose}')
            if any(m.get('Velocity Shift') or m.get('Delay') for m in modifiers):
                warn('MIDI Modifiers velocity shift and delay are not applied')
            for f in folders:
                if f.body_at <= te.tag_at < f.end:
                    warn('Folder tracks are flattened; folder mute/solo is applied to their tracks')
                    ff = cf.folder_state_flags(wk, f)
                    muted, soloed = muted or bool(ff & cf.TRACK_MUTE), soloed or bool(ff & cf.TRACK_SOLO)
            clips = []
            linear_track = cf.track_time_base_linear(wk, te)
            for o in sorted((o for o in part_events if te.body_at <= o.tag_at < te.end), key=lambda o: o.tag_at):
                pe = cf.part_event_info(wk, o)
                if pe.part is None:
                    raise ValueError(f'Track "{name_}": part contents not found')
                if pe.length < 0 or pe.start < 0:
                    raise ValueError(f'Track "{name_}": invalid part extent')
                lin = cf.part_is_linear(wk, pe.part)
                if lin:
                    # Seconds: converted through the tempo map as saved, as Cubase's export does.
                    start_t = _seconds_to_ticks(points, pe.start)
                    zero_t = _seconds_to_ticks(points, pe.start - pe.offset)
                    length_t = _seconds_to_ticks(points, pe.start + pe.length) - start_t
                    zero_sec = pe.start - pe.offset
                else:
                    start_t, zero_t, length_t, zero_sec = pe.start, pe.start - pe.offset, pe.length, None
                # Linear events depend on where the part sits, so a shared one is converted per placement.
                key = (pe.part.tag_at, transpose, zero_sec)
                if key not in shared:
                    part_name = cf._pstring(wk.d, pe.part.body_at)[0]
                    shared[key] = _clip_events(wk, pe.part, f'Part "{part_name}" on "{name_}"', warn, counter, transpose,
                                               zero_sec, points)
                events = shared[key]
                # Clip zero is the content zero, or the visible start when the
                # part was extended before its content (negative offset; GA).
                content_zero, start = _ticks(zero_t), _ticks(start_t)
                offset = min(content_zero, start)
                if content_zero > offset:
                    shift = content_zero - offset
                    events = [Event(e.time + shift, e.msg, e.seq) for e in events]
                trim_start, trim_end = start - offset, start + _ticks(length_t) - offset
                length = max(trim_end, max((e.time for e in events), default=F(0)))
                if offset + length > MAX_TIME:
                    raise ValueError('Part time exceeds workspace bounds')
                clips.append(Clip(new_id(), events, length, offset=offset, source_track_index=index,
                                  name=cf._pstring(wk.d, pe.part.body_at)[0], source_id=sid,
                                  trim_start=trim_start, trim_end=trim_end, muted=pe.muted))
            if not clips:
                continue
            if disabled:
                warn(f'Track "{name_}" is disabled in Cubase; imported muted')
            if linear_track:
                warn(f'Track "{name_}" was on Cubase\'s linear time base; its positions are converted at the project\'s tempo')
            if hidden:
                warn(f'Track "{name_}" is hidden in Cubase; imported')
            tracks.append(Track(new_id(), name_, sid, clips, original_name=name_, muted=muted, soloed=soloed,
                                channels=track_channels([e for c in clips for e in c.events]),
                                source_transpose=transpose))
        music_end = max((c.end for t in tracks for c in t.clips), default=F(0))
        tracks += _meta_tracks(wk, variations, tempo_map, music_end, sid, warn)
        present = {o.cls.name for o in wk.objects.values()}
        if present & {'MAudioTrackEvent', 'MAudioEvent'}:
            warn('Audio tracks and media are not imported')
        if 'MPatternEvent' in present:
            warn('Pattern Editor parts are not imported')
        # Audio tracks are never imported, but a disabled one still counts towards "everything is disabled".
        skipped_disabled += sum(1 for o in wk.objects.values()
                                if o.cls.name == 'MAudioTrackEvent' and cf.track_disabled_hidden(wk, o)[0])
        all_disabled = bool(skipped_disabled) and not tracks
        all_disabled_text = _all_disabled_message(skipped_disabled, warnings) if all_disabled else ''
        if any(t.source_transpose for t in tracks):
            warn('Track transpose (MIDI Modifiers) is applied to the notes, as Cubase\'s MIDI export does')
        warn('Instruments, MIDI inserts and other MIDI modifiers are not applied; the stored MIDI is imported')
        if not tracks and not all_disabled:
            raise ValueError('The project contains no supported MIDI parts or markers')
        source = Source(sid, name, TICKS, 1, datetime.now(), tempo_map=tempo_map, path=path,
                        app=f'Cubase {version}', track_names=tuple(names), warnings=tuple(warnings),
                        byte_size=byte_size if byte_size is not None else len(data),
                        input_format='cubase', format_version=version,
                        display_bar_offset=cf.display_bar_offset(wk),
                        song_length=source_length(tracks))
        if all_disabled:
            raise NoEnabledTracks(all_disabled_text, source)
        return source, tracks
    except (ValueError, TypeError, KeyError, IndexError, OSError, UnicodeError, struct.error,
            RecursionError, ZeroDivisionError, OverflowError) as exc:
        raise ImportError_(f'Could not read Cubase project: {exc}') from exc
