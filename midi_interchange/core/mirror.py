"""Mirror mode, pure logic: what carries across when a watched file is re-imported.

The new import replaces the sources, tracks and tempo map. Tracks are matched
to the old ones by the rule placement uses for drops (placement.assign_tracks),
chord tracks first (_pair), so a matched track keeps its id: range selections and locks (``Range.excluded``
holds track ids) keep applying. Ranges are kept by time. See also
docs/APP.md, "Mirror mode".
"""
from __future__ import annotations

from typing import NamedTuple

from . import chords
from .document import Track, Workspace
from .import_result import ImportResult
from .placement import assign_tracks, track_songs
from .timing import TempoMap


class Saved(NamedTuple):
    """What the file last saved for a track. A setting in the app that differs is the user's own."""
    muted: bool
    soloed: bool
    is_chords: bool = False         # a project's own chord track


FileState = dict[str, Saved]        # by track id


def file_state_of(result: ImportResult) -> FileState:
    """What the file saved for each track, before the import changes anything."""
    keeps = result.preserve_track_state
    return {t.id: Saved(t.muted and keeps, t.soloed and keeps, t.is_chords) for t in result.tracks}


def _pair(ws: Workspace, tracks: list[Track], song: str, own: set[str]) -> list[Track | None]:
    """The old track each of the file's tracks was (None: a new one). Same-named
    tracks pair in the file's order, so chord tracks count from their old places.

    Chord tracks go first, with the file's tracks that could be chord tracks.
    The rest then pair as in a drop, where an ordinary track goes before a chord
    track that found nothing. A project's own chord track (``own``: their ids)
    counts as one here even after the user untags it."""
    out: list[Track | None] = [None] * len(tracks)
    old = ws.tracks_in_place()
    nobody = Track(id="", name="", source_id="", clips=[])      # no preferred target

    def assign(candidates: list[Track], names: list[str]) -> list[Track | None]:
        return assign_tracks(candidates, nobody, names, song, lambda t: track_songs(ws, t))

    def is_one(t: Track) -> bool:
        return t.is_chords or t.id in own

    def pair(candidates: list[Track], places: list[int], first: bool) -> dict[int, Track]:
        """{place in the file: old track}. An old track with ``is_one(o) == first`` that is
        left over takes the place of one without, if their names allow it."""
        found = {i: o for i, o in zip(places, assign(candidates, [tracks[i].name for i in places])) if o is not None}
        for o in candidates:
            if is_one(o) == first and not any(o is x for x in found.values()):
                i = next((i for i, x in found.items()
                          if is_one(x) != first and assign([o], [tracks[i].name])[0] is not None), None)
                if i is not None:
                    found[i] = o
        return found

    def could_be(t: Track) -> bool:
        return is_one(t) or ws.tag_problem(t) is None

    if any(is_one(t) for t in [*old, *tracks]):
        able = [i for i, t in enumerate(tracks) if could_be(t)]
        for i, o in pair([o for o in old if could_be(o)], able, True).items():
            if is_one(o) or is_one(tracks[i]):                  # two ordinary tracks wait for the rest
                out[i] = o
    used = {o.id for o in out if o is not None}
    rest = pair([o for o in old if o.id not in used], [i for i, o in enumerate(out) if o is None], False)
    for i, o in rest.items():
        out[i] = o
    return out


def carry_over(ws: Workspace, result: ImportResult,
               file_state: FileState | None = None) -> tuple[dict, dict, FileState]:
    """The workspace snapshot for a fresh import, counts for the status message, and what the file saved.

    Changes nothing in ``ws`` except taking colours from its colour cycle for
    new tracks. Returns (snapshot, {"tracks": n, "new": n, "gone": n}, file_state).
    Mute and solo: ``file_state`` is what the previous import's file said for each
    track id (none: unmuted, unsoloed, not a chord track). A matched track whose setting in the app
    differs from that is the owner's and keeps it; any other track takes what the
    new file saved (when its reader keeps that). The returned state is the new
    file's, by track id.

    Chord tracks stay chord tracks, and a file's own is tagged when it arrives.
    One the user has untagged stays untagged until they tag it again. They
    keep their order at the top, and their place below is the one they have in
    the new file. A save never mutes one that isn't muted here. One that comes
    back with something a chord track can't hold is ordinary again: the counts
    then have "untagged", a list of (name, what it came back with).
    """
    previous = file_state or {}
    source, tracks = result.source, list(result.tracks)
    own = {o.id for o in ws.tracks if o.id in previous and previous[o.id].is_chords}
    matches = _pair(ws, tracks, source.song, own)
    nw = Workspace(sources=[source], ranges=[r.copy() for r in ws.ranges])
    nw._color_cycle = ws._color_cycle
    keep_file_state = result.preserve_track_state
    matched: set[str] = set()
    new_state: FileState = {}
    tagged: dict[str, Track] = {}           # old id -> its chord track now
    arrived: list[Track] = []               # chord tracks that weren't here before
    untagged: list[tuple[str, str]] = []
    for t, o in zip(tracks, matches):
        by_file, t.is_chords = t.is_chords, False           # tagged below, once every track is in
        if o is None:
            muted, soloed = t.muted, t.soloed
            nw._add_track(t)                    # next colour, joins ranges, joins a solo group
            if keep_file_state:
                t.muted, t.soloed = muted, soloed
            new_state[t.id] = Saved(t.muted, t.soloed, by_file)
            if by_file:
                arrived.append(t)
            continue
        matched.add(o.id)
        file_muted, file_soloed = (t.muted, t.soloed) if keep_file_state else (False, False)
        t.id = o.id
        t.color, t.export_channel, t.controller = o.color, o.export_channel, o.controller
        t.chord_export = o.chord_export
        new_state[t.id] = Saved(file_muted, file_soloed, by_file)
        if (o.muted, o.soloed) != previous.get(o.id, (False, False))[:2]:
            t.muted, t.soloed = o.muted, o.soloed          # the owner's setting
        else:
            t.muted, t.soloed = file_muted, file_soloed
        nw.tracks.append(t)
        what = chords.unwelcome(t.clips) or ("overlapping clips" if nw.clips_overlap(t) else None)
        arrives = by_file and o.id not in own               # in ``own`` but not tagged: the user untagged it
        if arrives or (o.is_chords and what is None):
            tagged[t.id] = t
            if not o.muted or chords.unwelcome(o.clips):    # the second: it wasn't chords before, so it has just arrived
                t.muted = False
        elif o.is_chords:
            untagged.append((t.name, what))
    for t in [tagged[o.id] for o in ws.tracks if o.id in tagged]:
        muted = t.muted
        nw.tag_chords(t.id)                             # this unmutes it, as tagging does
        t.muted = muted
    for t in arrived:
        nw.tag_chords(t.id)
    live = {t.id for t in nw.tracks}
    for r in nw.ranges:
        r.excluded &= live
    if not source.tempo_map.is_empty:
        nw.tempo_map, nw.tempo_source_id = source.tempo_map, source.id
    else:
        nw.tempo_map, nw.tempo_source_id = TempoMap(), None
    nw.sync_ranges()
    counts = {"tracks": len(tracks), "new": len(tracks) - len(matched), "gone": len(ws.tracks) - len(matched)}
    if untagged:
        counts["untagged"] = untagged
    return nw.snapshot(), counts, new_state
