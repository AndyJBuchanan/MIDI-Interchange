"""Canonical model -> Standard MIDI File (format 1). Never mutates the workspace.

Range boundary policy (half-open ranges [s, e)):

* Notes are paired FIFO per (channel, pitch). A note is exported if it sounds
  within [s, e). Notes starting before s are clipped to start at s (unless
  ``partial_notes`` is False, in which case they are omitted). Notes running
  past e are released at e with a synthesized note-off. Every exported
  note-on therefore has a matching note-off: no stuck notes.
* Channel state is carried to s: the latest program change, controller values
  (except channel-mode CCs 120-127), pitch bend and channel pressure that
  occurred before s are emitted at s, in their original relative order (so
  bank select precedes program change and RPN/NRPN sequences stay intact).
  The latest key signature is carried too. Polyphonic aftertouch and SysEx
  are not carried (their state is note- or device-specific).
* Tempo and time signature in effect at s are written at the segment start;
  changes inside the range follow at their relative positions. A repeat of the
  time signature in effect is written only where it restarts a bar.
* Lyrics, text, markers and other meta/SysEx events are exported when their
  time is in [s, e).
* Preserve mode keeps absolute positions (overlapping/adjacent ranges are
  merged first). Rebase mode concatenates ranges in user order, end to end.
  Separate mode produces one rebased file per range.
* The output end-of-track is placed at the end of the range (or of the last
  concatenated range) so loop lengths survive, unless trimming is enabled.

What is left out, the same for every export (``planned_files``, ``_writes``):

* Muted clips are dropped before anything is worked out, so they don't count
  towards a length, the song title or the resolution.
* A track is left out of a file that would hold nothing of its own. Settings
  carried in from before don't count. In a range, nor do the same kinds of
  setting exactly at its start (after Trim), nor silence and an X on a chord
  track; a chord held from before does count. The two forms of a chord track
  set to Both are judged alone, but counted and named as one track.
* An instrument name or a MIDI port never counts, wherever it is
  (``NOT_CONTENT``): Reason puts both on every track of a MIDI file it exports.
  A track written for something else keeps them.
* Joined ranges write a track if any of its ranges has something. Separate
  files are judged one by one.
* A file with no tracks isn't made, so an export can give no files at all.
* The tracks written decide the song title and, in a whole export, the length:
  the last clip's end, or a later tempo change.

Clip trims (edge trims) use these same rules, from the same code
(``clip_window`` and ``_extract``): a clip's window is the segment's span cut
to the clip's visible edges, where a trim is set. A note that started before
the trimmed start follows ``partial_notes``, a note running past the trimmed
end is released there, the settings in force are written at the window's
start, and lyrics, text and markers outside the trims are dropped. A whole
export writes untrimmed clips exactly as imported and sends only trimmed
clips through this code (over an open-ended segment).

Track selection: a whole export takes the enabled tracks (the track toggles).
A range export takes every track and asks each range which tracks it
includes (``Range.excluded``); the track toggles are not consulted. A track
is silent in a range that excludes it (the range still takes its time in the
output) and is left out of the file when no exported range includes it.
``track_ids`` narrows the candidates in both cases. Tracks with nothing to
write are then left out, as above.

Trim: content is defined as notes and lyrics. "Trim" removes leading and
trailing time without content from the assembled output as a whole: all tracks
shift by the same amount, so relative alignment is never changed. Three details:

* A lyric exactly at the end that Trim chose is content, so it is kept, though
  ends are otherwise exclusive. One at the range's own end stays out.
* A range without notes or lyrics that holds anything else (controllers,
  markers, ...) is kept at its full length; one with nothing of its own goes.
* The same when the part Trim chose would write nothing: all it holds is a
  note of no length, or a held note's lyric with no note there. A whole export
  is then kept at its full length too. So Trim never loses a range or a file.

Preserve mode keeps its positions, so there Trim only moves the end of the
file: events outside the notes and lyrics are still written.

Omnivocal lyrics: a lyric read from a Cubase project keeps its sounds in
brackets after the word, and each later note the word is held over has a lyric
that marks it. An export leaves both out unless ``omnivocal_lyrics`` is on,
whatever track the clip is on now. When it is, a held word's sounds are shared
between its notes in the same exported part of the clip (events.omnivocal_lyrics);
a later note whose word isn't in that part gets no lyric. Lyrics from any other
file are written as they came, brackets and all.

Chord tracks (core/chords.py): before a file is built, ``_with_chord_forms`` swaps
each one for copies holding its names, its block chords, or one of each
(``Track.chord_export``). The notes are an ordinary clip, cut by the rules above.
The names are written straight from "what sounds when" (``_name_items``), so that
the last name always matches the notes sounding: the chord in force is written
again at a range start, and an X wherever the notes stop. The original clips
come along for their other text and key signatures.
"""
from __future__ import annotations

import math
import os
from bisect import bisect_left
from collections import Counter
from dataclasses import dataclass, field, fields, replace
from enum import Enum
from fractions import Fraction
from typing import Callable, Iterable

import mido

from . import chords
from .document import Clip, Track, Workspace
from .events import (MODE_CCS, Event, Msg, display_raw, is_note_off, is_note_on, meta_text, pair_notes,
                     is_added, is_held, omnivocal_lyrics, split_lyric)
from .names import range_label, safe_filename, saveable_filename
from .ranges import Range, merge_ranges
from .simplify import simplify_midi
from .timing import TempoMap, ZERO

MAX_PPQ = 32767
# Events that say nothing about whether a track has anything in it
NOT_CONTENT = {"instrument_name", "midi_port"}


class ExportMode(Enum):
    WHOLE = "whole"
    PRESERVE = "preserve"
    REBASE = "rebase"
    SEPARATE = "separate"


@dataclass
class ExportOptions:
    mode: ExportMode = ExportMode.WHOLE
    track_ids: list[str] | None = None      # None -> all tracks (whole: enabled tracks)
    ranges: list[Range] | None = None       # None -> workspace ranges
    trim: bool = False
    partial_notes: bool = True
    simplify_controllers: bool = False      # thin dense controller streams (core/simplify.py)
    omnivocal_lyrics: bool = False          # lyrics from Cubase projects: keep the sounds, shared between held notes


@dataclass
class ExportResult:
    label: str
    midi: mido.MidiFile
    not_chords: frozenset[tuple[str, int]] = frozenset()    # names the block chords leave out: (clip id, place in it)


@dataclass(order=True)
class _Item:
    time: Fraction
    key: tuple
    msg: Msg = field(compare=False)


@dataclass
class _Segment:
    start: Fraction        # source (workspace) time
    end: Fraction | None   # None = unbounded (whole export)
    dst: Fraction          # output time of `start`
    trimmed: bool = False  # Trim chose `end`: a lyric exactly there is kept, if it is before `full_end`
    full_end: Fraction | None = None     # trimmed: the end before Trim (None = unbounded)
    range_id: str = ""


@dataclass
class PlannedFile:
    """A file an export will write: what is in it, before its events are built."""
    label: str
    track_ids: list[str]                 # the workspace tracks in it; a chord track counts once
    range_ids: list[str]                 # the ranges in it; joined, a silent one too unless Trim removed it
    not_chords: frozenset[tuple[str, int]]
    tracks: list[Track]                  # as written: a chord track in its export forms, no muted clips
    segs: list[_Segment]
    end: Fraction | None = None          # None: a whole export, as long as its tracks
    own: dict[str, list[_Segment]] | None = None     # the segments each track takes part in (None: all)
    preserve: bool = False


# ---------------------------------------------------------------------------
# public API

def build_exports(ws: Workspace, opts: ExportOptions | None = None) -> list[ExportResult]:
    opts = opts or ExportOptions()
    results = _build_exports(ws, opts)
    if opts.simplify_controllers:
        results = [replace(r, midi=simplify_midi(r.midi)) for r in results]
    return results


def _build_exports(ws: Workspace, opts: ExportOptions) -> list[ExportResult]:
    results = []
    for f in planned_files(ws, opts):
        if f.end is None:
            midi = _whole(ws, f.tracks, opts.partial_notes)
        else:
            midi = _segmented(ws, f.tracks, f.segs, opts, preserve=f.preserve, end=f.end, own=f.own)
        results.append(ExportResult(f.label, midi, f.not_chords))
    return results


def planned_files(ws: Workspace, opts: ExportOptions | None = None) -> list[PlannedFile]:
    """The files an export writes, with only the tracks that have something in
    them (module docstring). For the export itself, and for counts and names."""
    opts = opts or ExportOptions()
    ranges = [r for r in (ws.ranges if opts.ranges is None else opts.ranges) if not r.is_empty]
    mode = opts.mode if ranges else ExportMode.WHOLE
    chosen = [_without_muted(t) for t in export_tracks(ws, opts.track_ids, None if mode is ExportMode.WHOLE else ranges)]
    tracks = _with_chord_forms(_with_export_lyrics(ws, chosen, opts.omnivocal_lyrics))
    files: list[PlannedFile] = []

    def writes(track: Track, seg: _Segment) -> bool:
        return _writes(track, seg, mode is not ExportMode.WHOLE, opts.partial_notes)

    def add(label: str, written: list[Track], used: list[str], parts: list[Range] | None, segs: list[_Segment],
            **rest) -> None:
        if written:
            ids = list(dict.fromkeys(t.id for t in written))
            names = _not_chords([t for t in chosen if t.id in ids], parts)
            files.append(PlannedFile(label, ids, used, names, written, segs, **rest))

    def add_joined(label: str, parts: list[Range], members: list[Track]) -> None:
        """One file of ``parts``, end to end."""
        segs, end, own = _concat_segments(parts, members, opts.trim, opts.partial_notes)
        filled = {id(t): [seg.range_id for seg in own[t.id] if writes(t, seg)] for t in members}
        used = [seg.range_id for seg in segs                   # one Trim cut to nothing isn't in the file
                if seg.end > seg.start or any(seg.range_id in ids for ids in filled.values())]
        add(label, [t for t in members if filled[id(t)]], used, parts, segs, end=end, own=own)

    if mode is ExportMode.WHOLE:
        bounds = _trim_bounds(tracks, ZERO, None, False, opts.partial_notes) if opts.trim else None
        seg = _Segment(ZERO, None, ZERO) if bounds is None else _Segment(*bounds, ZERO, trimmed=True)
        add("", [t for t in tracks if writes(t, seg)], [], None, [seg],
            end=None if bounds is None else bounds[1] - bounds[0])
    elif mode is ExportMode.PRESERVE:
        spans = merge_ranges(ranges)
        end = spans[-1][1]
        # each track keeps the union of the ranges that include it
        own = {t.id: [_Segment(s, e, s) for s, e in merge_ranges([r for r in ranges if r.includes(t.id)])]
               for t in tracks}
        if opts.trim:
            kept = [k for r in ranges if (k := _trimmed_span(tracks, r, opts.partial_notes)) is not None]
            if kept:
                end = max(k[1] for k in kept)
        # Judged range by range, not by the union: it is each range's own start that settings don't count at.
        filled = {id(t): [r.id for r in ranges if r.includes(t.id) and writes(t, _Segment(r.start, r.end, r.start))]
                  for t in tracks}
        used = [r.id for r in ranges if not opts.trim or any(r.id in ids for ids in filled.values())]
        add("", [t for t in tracks if filled[id(t)]], used, ranges, [_Segment(s, e, s) for s, e in spans],
            end=end, own=own, preserve=True)
    elif mode is ExportMode.REBASE:
        add_joined("", ranges, tracks)
    else:
        for i, r in enumerate(ranges):
            add_joined(range_label(r.name, i), [r], [t for t in tracks if r.includes(t.id)])
    return files


def _without_muted(track: Track) -> Track:
    kept = [c for c in track.clips if not c.muted]
    return track if len(kept) == len(track.clips) else replace(track, clips=kept)


def _writes(track: Track, seg: _Segment, in_range: bool, partial_notes: bool) -> bool:
    """Whether a track, as ``planned_files`` prepares it, has anything of its own written for the segment."""
    return (has_own_events(track, seg.start, seg.end, in_range=in_range, partial_notes=partial_notes)
            or any(_lyrics_at_end(clip, seg) for clip in track.clips))


def _not_chords(tracks: list[Track], ranges: list[Range] | None) -> frozenset[tuple[str, int]]:
    """The names in the exported parts (``ranges``, or None: all) that the block chords have nothing for."""
    out = set()
    for track in tracks:
        if not track.is_chords or track.chord_export == "markers":
            continue
        parts = [(ZERO, None)] if ranges is None else [(r.start, r.end) for r in ranges if r.includes(track.id)]
        for clip in track.clips:
            if clip.muted:
                continue
            windows = [clip_window(clip, *part) for part in parts]
            out |= {(clip.id, i) for i, ev in enumerate(clip.events)
                    if ev.msg.type in chords.NAME_TYPES and chords.chord_in(ev.msg) is None
                    and any(lo <= ev.time + clip.offset and (hi is None or ev.time + clip.offset < hi)
                            for lo, hi in windows)}
    return frozenset(out)


def has_project_lyrics(ws: Workspace, clip: Clip) -> bool:
    """Whether the clip's lyrics are in the form ``split_lyric`` takes apart:
    it came from a Cubase project. Goes by the clip's own file, not its track."""
    src = ws.source(clip.source_id)
    return src is not None and src.input_format == "cubase"


class _ProjectLyric(Event):
    """A lyric still in the project's own form: ``_omnivocal_msgs`` gives what to write for it, once the
    exported part of its clip is known."""
    __slots__ = ()


def _omnivocal_msgs(clip: Clip, lo: Fraction | None = None, hi: Fraction | None = None) -> dict[int, Msg]:
    """What to write for each ``_ProjectLyric`` of the clip in [lo, hi) (None = unbounded), by the event's
    id. One that isn't there is left out: a held note whose word isn't in that part, or a hyphen the
    project has where no note starts."""
    lyrics = [ev for ev in clip.events if isinstance(ev, _ProjectLyric) and (lo is None or ev.time + clip.offset >= lo)
              and (hi is None or ev.time + clip.offset < hi)]
    if not lyrics:
        return {}
    starts = {ev.time for ev in clip.events if is_note_on(ev.msg)}
    words: list[list[Event]] = []                       # each with the held notes after it
    for ev in lyrics:
        if not is_held(ev.msg.text):
            words.append([ev])
        elif words and ev.time > words[-1][-1].time and ev.time in starts:
            words[-1].append(ev)
    return {id(ev): ev.msg.copy(text=text) for word, *held in words
            for ev, text in zip([word, *held], omnivocal_lyrics(word.msg.text, [h.msg.text for h in held]))}


def _with_export_lyrics(ws: Workspace, tracks: list[Track], omnivocal: bool) -> list[Track]:
    """The tracks with their project lyrics as an export needs them: words only,
    or (``omnivocal``) ready for ``_omnivocal_msgs``. Tracks, clips and events that
    change are copies, as the originals are shared."""
    done: dict[int, list[Event]] = {}       # id of an event list -> the list to export, shared as the original is

    def for_export(ev: Event) -> Event | None:
        if ev.msg.type != "lyrics":
            return ev
        if omnivocal:
            return _ProjectLyric(ev.time, ev.msg, ev.seq)
        if is_added(ev.msg.text):
            return None
        word, _sounds, space = split_lyric(ev.msg.text)
        return ev if word + space == ev.msg.text else Event(ev.time, ev.msg.copy(text=word + space), ev.seq)

    def clip_for_export(clip: Clip) -> Clip:
        if not has_project_lyrics(ws, clip) or not any(ev.msg.type == "lyrics" for ev in clip.events):
            return clip
        if id(clip.events) not in done:
            done[id(clip.events)] = [out for ev in clip.events if (out := for_export(ev)) is not None]
        return replace(clip, events=done[id(clip.events)])

    out = []
    for track in tracks:
        clips = [clip_for_export(c) for c in track.clips]
        changed = any(a is not b for a, b in zip(clips, track.clips))
        out.append(replace(track, clips=clips) if changed else track)
    return out


@dataclass
class _ChordNames(Track):
    """A chord track as markers. ``_name_items`` writes the chord names from
    ``spans``; the clips hold the rest."""
    spans: list[chords.Span] = field(default_factory=list)


def _with_chord_forms(tracks: list[Track]) -> list[Track]:
    return [form for t in tracks for form in (_chord_forms(t) if t.is_chords else [t])]


def _chord_forms(track: Track) -> list[Track]:
    """What to export for a chord track: its names, its block chords, or both in
    that order. Both keep its id, which is how ranges leave tracks out."""
    spans = chords.track_spans(track)
    plain = replace(track, is_chords=False)
    out: list[Track] = []
    if track.chord_export != "blocks":
        values = {f.name: getattr(plain, f.name) for f in fields(Track)}
        out.append(_ChordNames(**{**values, "clips": [_without_names(c, texts=True) for c in track.clips]}, spans=spans))
    if track.chord_export == "blocks":
        out.append(replace(plain, clips=[*(_without_names(c, texts=False) for c in track.clips),
                                         _block_clip(track, spans)]))
    elif track.chord_export == "both":
        out.append(replace(plain, name=f"{track.name} (notes)", original_name="", clips=[_block_clip(track, spans)]))
    return out


def _without_names(clip: Clip, texts: bool) -> Clip:
    """The clip without its chord names. Its other text becomes markers, which
    Cubase reads, or goes too (not ``texts``). Key signatures and the like stay."""
    kept = []
    for ev in clip.events:
        if ev.msg.type not in chords.NAME_TYPES:
            kept.append(ev)
        elif texts and chords.chord_in(ev.msg) is None:
            kept.append(ev if ev.msg.type == "marker" else Event(ev.time, _marker(ev.msg.text), ev.seq))
    return replace(clip, events=kept)


def _marker(text: str) -> mido.MetaMessage:
    return mido.MetaMessage("marker", text=text)


def _block_clip(track: Track, spans: list[chords.Span]) -> Clip:
    """A clip from the start of the workspace to the end of the last unmuted clip, with the spans' notes."""
    events: list[Event] = []
    for span in spans:
        start = max(span.start, ZERO)
        if span.end <= start:
            continue
        for kind, t, velocity in (("note_on", start, chords.VELOCITY), ("note_off", span.end, 0)):
            for note in chords.voicing(span.chords):
                events.append(Event(t, mido.Message(kind, note=note, velocity=velocity), len(events)))
    end = max((c.end for c in track.clips if not c.muted), default=ZERO)
    return Clip(id="", events=events, length=max(end, ZERO),
                source_id=track.clips[0].source_id if track.clips else track.source_id)


def _name_items(track: _ChordNames, segs: list[_Segment], end: Fraction | None) -> list[_Item]:
    """The chord names to write over the track's own segments, in an output that
    ends at ``end`` (None: not known, so a last chord counts as reaching it)."""
    items: list[_Item] = []

    def write(at: Fraction, si: int, msgs: Iterable[Msg]) -> None:
        items.extend(_Item(at, (si, 0, len(items) + i), msg) for i, msg in enumerate(msgs))

    no_chord = [_marker("X")]
    stop: Fraction | None = None            # where the last chord written stops sounding (None: silent already)
    for si, seg in enumerate(segs):
        silent = True                       # at the segment's start
        for span in track.spans:
            lo = max(span.start, seg.start)
            hi = span.end if seg.end is None else min(span.end, seg.end)
            if hi <= lo:
                continue
            at = seg.dst + (lo - seg.start)
            if silent and lo > seg.start:
                _silent_start(track, seg, si, stop, write, no_chord)
                stop = None
            silent = False
            if stop is not None and stop < at:
                write(stop, si, no_chord)
            write(at, si, [_marker(chords.name_for_export(ev.msg)) for ev in span.events])
            stop = seg.dst + (hi - seg.start) if span.chords else None
        if silent:
            _silent_start(track, seg, si, stop, write, no_chord)
            stop = None
    if stop is not None and end is not None and stop < end:
        write(stop, len(segs) - 1, no_chord)
    return items


def _silent_start(track: _ChordNames, seg: _Segment, si: int, stop: Fraction | None, write, no_chord) -> None:
    """A segment that starts in silence: an X where the chord before it in the
    output stops, and one at the start if any chord came earlier on the track."""
    if stop is not None:
        write(stop, si, no_chord)
    if stop != seg.dst and any(span.chords and span.start < seg.start for span in track.spans):
        write(seg.dst, si, no_chord)


def export_tracks(ws: Workspace, track_ids: list[str] | None = None,
                  ranges: list[Range] | None = None) -> list[Track]:
    """Tracks that go into an export. ``ranges`` None = whole export (track
    toggles); otherwise every track some range includes (range toggles)."""
    if ranges is None:
        pool = ws.global_tracks() if track_ids is None else ws.tracks
    else:
        pool = [t for t in ws.tracks if any(r.includes(t.id) for r in ranges if not r.is_empty)]
    if track_ids is None:
        return list(pool)
    wanted = set(track_ids)
    return [t for t in pool if t.id in wanted]


def export_name(tracks: list[Track], ranges: list[Range] | None, used: Iterable[str] | None = None) -> str:
    """Suggested name: range labels in export order, else a track or default.
    ``ranges`` None = whole export. ``used``: the ids of the ranges to name
    (None: all), each still numbered by its place in ``ranges``."""
    names: list[str] = []
    wanted = None if used is None else set(used)
    for i, r in enumerate(ranges or []):
        label = range_label(r.name, i)
        if not r.is_empty and label not in names and (wanted is None or r.id in wanted):
            names.append(label)
    if names:
        return " + ".join(names)
    return tracks[0].name if len(tracks) == 1 else "MIDI Interchange Export"


def export_paths(results: list[ExportResult], path: str, label_only: bool = False) -> list[str]:
    """The files that saving ``results`` as ``path`` writes, in order. Multiple
    results get the range label appended ("out - Verse.mid"), or with
    label_only are named by it alone ("Verse.mid", for drag-out). Clashing
    names get a number; names that differ only in capitals clash, as they are
    one file on macOS and Windows."""
    paths: list[str] = []
    taken: set[str] = set()
    stem, ext = os.path.splitext(path)
    ext = ext or ".mid"
    for res in results:
        if len(results) == 1:
            base = stem
        elif label_only:
            base = os.path.join(os.path.dirname(stem), safe_filename(res.label))
        else:
            base = f"{stem} - {saveable_filename(res.label, 'range')}"
        p, n = f"{base}{ext}", 2
        while p.casefold() in taken:
            p, n = f"{base} ({n}){ext}", n + 1
        taken.add(p.casefold())
        paths.append(p)
    return paths


def save_exports(results: list[ExportResult], path: str, label_only: bool = False) -> list[str]:
    """Write results to their ``export_paths``, replacing what is there."""
    paths = export_paths(results, path, label_only)
    for res, p in zip(results, paths):
        res.midi.save(p)
    return paths


def clip_window(clip: Clip, s: Fraction, e: Fraction | None) -> tuple[Fraction, Fraction | None]:
    """The part of segment [s, e) (e None = unbounded) that a clip can show:
    the segment cut to the clip's trims. A side that isn't trimmed doesn't
    cut, so untrimmed clips keep the segment's own edges."""
    lo = max(s, clip.start) if clip.trim_start > ZERO else s
    hi = e
    if clip.trim_end < clip.length:
        hi = clip.end if e is None else min(e, clip.end)
    return lo, hi


def _sounding(clip: Clip, lo: Fraction, hi: Fraction | None, notes=None):
    """(note, start, end) in workspace time, for notes sounding in [lo, hi).
    There are none when the window is empty: the clip is trimmed to end before the
    segment, or to start after it, so a note reaching across is hidden there."""
    if hi is not None and hi <= lo:
        return
    for n in (pair_notes(clip.events, clip.length)[0] if notes is None else notes):
        ns, ne = n.start + clip.offset, n.end + clip.offset
        if hi is not None and ns >= hi:
            continue
        if ne <= lo and not (ns == ne == lo):
            continue
        yield n, ns, ne


def _reaches(clip: Clip, lo: Fraction, hi: Fraction | None) -> bool:
    """Whether any of the clip's events, or a note held to its end, can be in [lo, hi). Quick, as the
    export panel measures every range on each step of a drag."""
    if not clip.events:
        return False
    last = max(clip.events[-1].time, clip.length) + clip.offset
    return last >= lo and (hi is None or clip.events[0].time + clip.offset < hi)


def content_bounds(tracks: Iterable[Track], s: Fraction, e: Fraction | None) -> tuple[Fraction, Fraction] | None:
    """First/last instant of notes or lyrics within [s, e) across tracks,
    inside each clip's trims."""
    lo: Fraction | None = None
    hi: Fraction | None = None
    for track in tracks:
        for clip in track.clips:
            if clip.muted:
                continue
            w0, w1 = clip_window(clip, s, e)
            if not _reaches(clip, w0, w1):
                continue
            for _n, ns, ne in _sounding(clip, w0, w1):
                a = max(ns, w0)
                b = ne if w1 is None else min(ne, w1)
                lo = a if lo is None else min(lo, a)
                hi = b if hi is None else max(hi, b)
            for ev in clip.events:
                if ev.msg.type == "lyrics":
                    t = ev.time + clip.offset
                    if t >= w0 and (w1 is None or t < w1):
                        lo = t if lo is None else min(lo, t)
                        hi = t if hi is None else max(hi, t)
    if lo is None or hi is None:
        return None
    return lo, hi


def _held_mark(_clip: Clip, ev: Event) -> bool:
    """A later note's mark, in a clip ``_with_export_lyrics`` prepared for Omnivocal. It is written only
    with its word, which counts by itself."""
    return isinstance(ev, _ProjectLyric) and is_held(ev.msg.text)


def unwritten_lyrics(ws: Workspace, omnivocal: bool) -> Callable[[Clip, Event], bool]:
    """For ``has_own_events`` on the workspace's own tracks: whether an event is a lyric
    that an export with this Omnivocal setting doesn't write by itself."""
    mark = is_held if omnivocal else is_added
    return lambda clip, ev: ev.msg.type == "lyrics" and mark(ev.msg.text) and has_project_lyrics(ws, clip)


def has_own_events(track: Track, s: Fraction = ZERO, e: Fraction | None = None, *, in_range: bool | None = None,
                   partial_notes: bool = True, unwritten: Callable[[Clip, Event], bool] = _held_mark) -> bool:
    """Whether the track exports anything of its own in [s, e) (e None = the
    whole workspace): any event but the settings carried in from before, the
    kinds in ``NOT_CONTENT``, and the lyrics that aren't written
    (``unwritten``). ``in_range`` (default: when
    there is an e): settings exactly at s don't count either, and on a chord
    track a chord carried in counts, but silence and an X don't.
    Stops at the first one found, as headers and range arrows ask on every
    refresh. It takes no account of Trim: ``_writes`` does."""
    if in_range is None:
        in_range = e is not None
    if track.is_chords:
        return any(has_own_events(form, s, e, in_range=in_range, partial_notes=partial_notes, unwritten=unwritten)
                   for form in _chord_forms(track))
    if isinstance(track, _ChordNames):
        if e is None and _name_items(track, [_Segment(s, e, s)], None):
            return True
        if any(max(span.start, s) < (span.end if e is None else min(span.end, e))
               and (span.chords or not in_range and span.start >= s) for span in track.spans):
            return True
    return any(_clip_has_own(c, s, e, in_range, partial_notes, unwritten) for c in track.clips if not c.muted)


def _clip_has_own(clip: Clip, s: Fraction, e: Fraction | None, in_range: bool, partial_notes: bool,
                  unwritten: Callable[[Clip, Event], bool]) -> bool:
    if e is None and not clip.is_trimmed:
        return any(ev.msg.type not in NOT_CONTENT and not unwritten(clip, ev) for ev in clip.events)
    lo, hi = clip_window(clip, s, e)
    if hi is not None and lo >= hi:
        return False
    events, at = clip.events, lo - clip.offset          # ``at``: the window's start in clip time
    first = bisect_left(events, at, key=lambda ev: ev.time)
    releases = []                                       # note-offs that may only end a note held from before
    for ev in events[first:]:
        if hi is not None and ev.time + clip.offset >= hi:
            break
        if is_note_off(ev.msg):
            if ev.time > at and partial_notes:
                return True
            releases.append(ev)
        elif in_range and lo == s and ev.time == at and _state_key(ev.msg) is not None:
            continue                                    # a setting at the range's start
        elif ev.msg.type in NOT_CONTENT:
            continue
        elif not unwritten(clip, ev):
            return True
    if not releases and lo >= clip.full_end:
        return False                                    # past the end of the clip: no note is held this far
    held: Counter = Counter()                           # notes still sounding at the window's start
    for ev in events[:first] + releases:
        m = ev.msg
        if is_note_on(m):
            held[m.channel, m.note] += 1
        elif is_note_off(m):
            if held[m.channel, m.note]:
                held[m.channel, m.note] -= 1
            elif ev.time >= at:
                return True                             # a stray release is exported as it is
    return partial_notes and lo < clip.full_end and any(held.values())


def visible_msgs(clip: Clip) -> list[Msg]:
    """The messages a clip contributes to an export of the whole timeline: all
    of an untrimmed clip's, or what its trims leave (the same cutting as an
    export). For counts and channel badges."""
    if not clip.is_trimmed:
        return [ev.msg for ev in clip.events]
    items = _extract_clips([clip], _Segment(ZERO, None, ZERO), 0, True)
    return [it.msg for it in items]


def audible_events(clip: Clip) -> list[Event]:
    """Audible events at workspace positions, with notes cut to clip edges."""
    items = _extract_clips([clip], _Segment(ZERO, None, ZERO), 0, True)
    return [Event(item.time, item.msg, i) for i, item in enumerate(items)]


def choose_ppq(source_ppqs: Iterable[int], times: Iterable[Fraction]) -> int:
    """Smallest PPQ that represents every source resolution and every output
    time exactly; falls back to the largest source PPQ (min 480) if that
    would exceed the 15-bit SMF limit."""
    ppqs = list(source_ppqs) or [480]
    exact = 1
    for p in ppqs:
        exact = math.lcm(exact, p)
    for t in times:
        exact = math.lcm(exact, t.denominator)
        if exact > MAX_PPQ:
            break
    if exact <= MAX_PPQ:
        return exact
    return max(max(ppqs), 480)


# ---------------------------------------------------------------------------
# internals

def _trim_bounds(tracks: list[Track], s: Fraction, e: Fraction | None, in_range: bool,
                 partial_notes: bool) -> tuple[Fraction, Fraction] | None:
    """The part of [s, e) Trim keeps for its notes and lyrics, or None when there
    are none, or when that part would write nothing (module docstring)."""
    bounds = content_bounds(tracks, s, e)
    if bounds is None:
        return None
    seg = _Segment(*bounds, ZERO, trimmed=True, full_end=e)
    return bounds if any(_writes(t, seg, in_range, partial_notes) for t in tracks) else None


def _trimmed_span(members: list[Track], r: Range, partial_notes: bool) -> tuple[Fraction, Fraction] | None:
    """What Trim leaves of a range: the notes and lyrics of the tracks it
    includes, all of it when only other events would be written, None when nothing."""
    members = [t for t in members if r.includes(t.id)]
    bounds = _trim_bounds(members, r.start, r.end, True, partial_notes)
    if bounds is None and any(has_own_events(t, r.start, r.end, partial_notes=partial_notes) for t in members):
        return r.start, r.end
    return bounds


def _concat_segments(ranges: list[Range], tracks: list[Track],
                     trim: bool, partial_notes: bool) -> tuple[list[_Segment], Fraction, dict[str, list[_Segment]]]:
    """Ranges end to end. Returns the segments, the output end, and per track
    the segments of the ranges that include it."""
    segs: list[_Segment] = []
    own: dict[str, list[_Segment]] = {t.id: [] for t in tracks}
    cursor = ZERO
    for r in ranges:
        members = [t for t in tracks if r.includes(t.id)]
        s, e = r.start, r.end
        if trim:
            span = _trimmed_span(members, r, partial_notes)
            if span is None:
                continue
            s, e = span
        seg = _Segment(s, e, cursor, trimmed=trim, full_end=r.end, range_id=r.id)
        segs.append(seg)
        for track_id in {t.id for t in members}:         # a chord track's two forms share theirs
            own[track_id].append(seg)
        cursor += e - s
    return segs, cursor, own


def _whole(ws: Workspace, tracks: list[Track], partial_notes: bool = True) -> mido.MidiFile:
    """Lossless export: every event of an untrimmed clip at its workspace
    position, unmodified. Trimmed clips go through the edge rules."""
    out_tracks = []
    whole = _Segment(ZERO, None, ZERO)
    end = max((t.end for t in tracks), default=ZERO)
    conductor = _tempo_items(ws.tempo_map, [whole], preserve=True)
    file_end = max([end, *(item.time for item in conductor)])       # tempo changes can come after the last clip
    for track in tracks:
        items = _name_items(track, [whole], file_end) if isinstance(track, _ChordNames) else []
        for ci, clip in enumerate(track.clips):
            if clip.is_trimmed or clip.muted:
                continue
            written = _omnivocal_msgs(clip)
            for ev in clip.events:
                msg = written.get(id(ev)) if isinstance(ev, _ProjectLyric) else ev.msg
                if msg is not None:
                    items.append(_Item(clip.offset + ev.time, (0, ci, ev.seq), msg))
        items.extend(_extract_clips([c for c in track.clips if c.is_trimmed], whole, 0, partial_notes))
        out_tracks.append((track, items, track.end))
    return _serialize(ws, tracks, conductor, out_tracks, end)


def _segmented(ws: Workspace, tracks: list[Track], segs: list[_Segment], opts: ExportOptions,
               preserve: bool, end: Fraction, own: dict[str, list[_Segment]] | None = None) -> mido.MidiFile:
    """``segs`` drive the conductor; ``own`` (default: all of segs) gives each
    track the segments it takes part in."""
    out_tracks = []
    for track in tracks:
        mine = segs if own is None else own[track.id]
        items = _name_items(track, mine, end) if isinstance(track, _ChordNames) else []
        for si, seg in enumerate(mine):
            items.extend(_extract(track, seg, si, opts.partial_notes))
        out_tracks.append((track, items, end))
    conductor = _tempo_items(ws.tempo_map, segs, preserve=preserve, until=end if preserve else None)
    return _serialize(ws, tracks, conductor, out_tracks, end)


def _state_key(msg: Msg) -> tuple | None:
    t = msg.type
    if t == "control_change":
        return None if msg.control in MODE_CCS else (msg.channel, "cc", msg.control)
    if t == "program_change":
        return (msg.channel, "pc")
    if t == "pitchwheel":
        return (msg.channel, "pw")
    if t == "aftertouch":
        return (msg.channel, "at")
    if t == "key_signature":
        return ("ks",)
    return None


def _extract(track: Track, seg: _Segment, si: int, partial_notes: bool) -> list[_Item]:
    return _extract_clips(track.clips, seg, si, partial_notes)


def _lyrics_at_end(clip: Clip, seg: _Segment) -> list[Event]:
    """The clip's lyrics exactly at the end Trim chose. Trim's end is a lyric's own time when the
    content ends with one (then the segment can even be of no length), so they are kept."""
    if not seg.trimmed or clip.muted:
        return []
    lo, hi = clip_window(clip, seg.start, seg.full_end)
    if lo > seg.end or (hi is not None and seg.end >= hi):
        return []
    return [ev for ev in clip.events
            if ev.msg.type == "lyrics" and ev.time + clip.offset == seg.end and not _held_mark(clip, ev)]


def _extract_clips(clips: list[Clip], seg: _Segment, si: int, partial_notes: bool) -> list[_Item]:
    """The edge rules (module docstring). Each clip is cut to its own window
    (the segment within the clip's trims); settings are carried to the start
    of that window, merged across clips that share it."""
    s, dst = seg.start, seg.dst

    def out_time(t: Fraction) -> Fraction:
        return dst + (t - s)

    items: list[_Item] = []
    state: dict[tuple, tuple[Fraction, int, Event]] = {}     # (window start, key) -> latest event before it
    for clip in clips:
        if clip.muted:
            continue
        off = clip.offset
        lo, hi = clip_window(clip, s, seg.end)
        for ev in _lyrics_at_end(clip, seg):
            msg = ev.msg
            if isinstance(ev, _ProjectLyric):               # its held notes come later, so aren't here
                text, = omnivocal_lyrics(msg.text, [])
                msg = msg.copy(text=text)
            items.append(_Item(out_time(seg.end), (si, 1, ev.seq), msg))
        if seg.end is not None and lo >= seg.end:
            continue
        cut_end = clip.end if clip.trim_end < clip.length else None   # settings after a trimmed end are gone
        notes, orphans = pair_notes(clip.events, clip.length)
        orphan_ids = {id(o) for o in orphans}
        for n, ns, ne in _sounding(clip, lo, hi, notes):
            if ns < lo and not partial_notes:
                continue
            items.append(_Item(out_time(max(ns, lo)), (si, 1, n.on.seq), n.on.msg))
            if n.off is not None and (hi is None or ne <= hi):
                items.append(_Item(out_time(ne), (si, 1, n.off.seq), n.off.msg))
            else:
                end_t = ne if hi is None else min(ne, hi)
                # A cut release must precede a neighbouring clip's retrigger at
                # the same time, even when both share the original on-event.
                items.append(_Item(out_time(end_t), (si, -1, n.on.seq),
                                   mido.Message("note_off", channel=n.channel, note=n.pitch, velocity=0)))
        written = _omnivocal_msgs(clip, lo, hi)
        for ev in clip.events:
            m = ev.msg
            if (is_note_on(m) or is_note_off(m)) and id(ev) not in orphan_ids:
                continue
            t = ev.time + off
            if t >= lo and (hi is None or t < hi):
                if isinstance(ev, _ProjectLyric):
                    m = written.get(id(ev))
                    if m is None:
                        continue
                items.append(_Item(out_time(t), (si, 1, ev.seq), m))
            elif t < lo and (cut_end is None or t < cut_end):
                k = _state_key(m)
                if k is not None:
                    key = (lo, k)
                    cur = state.get(key)
                    if cur is None or (t, ev.seq) >= (cur[0], cur[1]):
                        state[key] = (t, ev.seq, ev)
    for (lo, _k), (_t, seq, ev) in sorted(state.items(), key=lambda kv: (kv[0][0], kv[1][0], kv[1][1])):
        items.append(_Item(out_time(lo), (si, 0, seq), ev.msg))
    return items


def _tempo_items(tmap: TempoMap, segs: list[_Segment], preserve: bool,
                 until: Fraction | None = None) -> list[_Item]:
    items: list[_Item] = []
    if preserve:
        for i, c in enumerate(tmap.effective_tempos()):
            if until is None or c.time < until or c.time == 0:
                items.append(_Item(c.time, (0, 1, i), mido.MetaMessage("set_tempo", tempo=c.us_per_beat)))
        for i, c in enumerate(tmap.effective_timesigs()):
            if until is None or c.time < until or c.time == 0:
                items.append(_Item(c.time, (0, 0, i), _ts_msg(c)))
        return items
    last_tempo = last_ts = None
    for si, seg in enumerate(segs):
        assert seg.end is not None
        tempos = [tmap.tempo_at(seg.start)] + [c for c in tmap.tempos if seg.start < c.time < seg.end]
        sigs = [tmap.timesig_at(seg.start)] + [c for c in tmap.timesigs if seg.start < c.time < seg.end]
        for i, c in enumerate(tempos):
            if c.us_per_beat != last_tempo:
                t = seg.dst + max(c.time - seg.start, ZERO)
                items.append(_Item(t, (si, 1, i), mido.MetaMessage("set_tempo", tempo=c.us_per_beat)))
                last_tempo = c.us_per_beat
        for i, c in enumerate(sigs):
            sig = (c.numerator, c.denominator)
            if sig != last_ts or (i == 0 and si > 0) or (i > 0 and tmap.restarts_bar(c)):
                t = seg.dst + max(c.time - seg.start, ZERO)
                items.append(_Item(t, (si, 0, i), _ts_msg(c)))
                last_ts = sig
    return items


def _ts_msg(c) -> mido.MetaMessage:
    return mido.MetaMessage("time_signature", numerator=c.numerator, denominator=c.denominator,
                            clocks_per_click=c.clocks_per_click,
                            notated_32nd_notes_per_beat=c.notated_32nd)


def encode_meta_text(display: str, original_raw: str) -> str:
    """Return the latin-1 'raw' string mido should write for a display name.

    Unchanged names are written with their original bytes; a project's name has
    none, so one mido can't hold is written like its other text (``meta_text``).
    Edited names are written as UTF-8 (the de-facto standard in current DAWs).
    """
    if original_raw and display in (original_raw, display_raw(original_raw)):
        return original_raw if all(c <= "\xff" for c in original_raw) else meta_text(original_raw)
    return display.encode("utf-8").decode("latin-1")


def _serialize(ws: Workspace, tracks: list[Track], conductor: list[_Item],
               out_tracks: list[tuple[Track, list[_Item], Fraction]], end: Fraction) -> mido.MidiFile:
    src_ppqs = {ws.source(sid).ppq for t in tracks for sid in t.source_ids() if ws.source(sid)}
    all_times = [i.time for i in conductor] + [end]
    for _t, items, tend in out_tracks:
        all_times.extend(i.time for i in items)
        all_times.append(tend)
    ppq = choose_ppq(src_ppqs, all_times)

    mf = mido.MidiFile(type=1, ticks_per_beat=ppq)
    song = export_song(ws, tracks)
    mf.tracks.append(_to_mido_track(conductor, end, ppq, name=encode_meta_text(song, "") if song else None))
    for track, items, tend in out_tracks:
        name = encode_meta_text(track.name, track.original_name)
        channel = None if track.export_channel is None else track.export_channel - 1
        mf.tracks.append(_to_mido_track(items, tend, ppq, name=name, channel=channel))
    return mf


def export_song(ws: Workspace, tracks: list[Track]) -> str:
    """The song title to write as the conductor track's name: the one song
    every exported clip's source shares, else none. Keeps the title through a
    round trip so name matching can remove it again (placement.py)."""
    songs = set()
    for t in tracks:
        for c in t.clips:
            src = ws.source(c.source_id)
            songs.add(src.song if src else "")
    return songs.pop() if len(songs) == 1 else ""


def _tick(t: Fraction, ppq: int) -> int:
    return math.floor(t * ppq + Fraction(1, 2))


def _to_mido_track(items: list[_Item], end: Fraction, ppq: int, name: str | None,
                   channel: int | None = None) -> mido.MidiTrack:
    trk = mido.MidiTrack()
    prev = 0
    if name is not None:
        trk.append(mido.MetaMessage("track_name", name=name, time=0))
    for it in sorted(items):
        tick = max(_tick(it.time, ppq), prev)
        changes = {"time": tick - prev}
        if channel is not None and hasattr(it.msg, "channel"):
            changes["channel"] = channel
        trk.append(it.msg.copy(**changes))
        prev = tick
    trk.append(mido.MetaMessage("end_of_track", time=max(_tick(end, ppq), prev) - prev))
    return trk

