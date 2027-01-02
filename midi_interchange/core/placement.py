"""Where imported MIDI lands in the workspace.

Rules (agreed 2026-11-09, modelled on Cubase/Reason):

* Everything is placed at the drop time (the insertion cursor). A dragged clip
  carries no position of its own: DAWs write it starting at time zero.
* Dropped on a track (its lane, or its header for time zero): names are
  compared case-insensitively against each track's current and original names.
  If no imported track matches the track under the cursor, everything becomes
  new tracks at the drop time. If one does, it joins that track, and the other
  imported tracks also join existing tracks with matching names (the rest
  become new tracks). So a multi-track file round-tripped from another app,
  dropped on one of its tracks, lands back on all of them. The user can move
  clips afterwards.
* Song titles (added 2026-11-10): when no name matches exactly, names are
  compared again with a known song title removed from the end (" - <song>"),
  on both sides. Staccato names tracks "Drums - <song>" and changes the song
  between generations, so "Drums - Staccato Generation" joins
  "Drums - Industrial EBM Anthem". A song is known only from the file itself
  (names.song_title), never guessed from one name, so "Lead - Verse"
  never joins "Lead - Chorus". Exact matches are paired first, then these.
* A clip landing on an existing track **replaces** any clip already there with
  exactly the same start and end (a like-for-like round trip). A trimmed clip
  counts by its visible edges (``Placement.compare_full_extent`` compares the
  full extents instead). Partial overlaps are kept and tinted. Clips added by the same drop are never replaced.
* Chord tracks (docs/APP.md, "Chord tracks"): a track that could be a chord
  track itself joins one of its name; any other track can only join an ordinary
  track. A Cubase project's own chord track never joins an ordinary one. A last
  chord without a length gets one first, so dropping a file again replaces its
  clip. With several chord tracks of the name, the one holding that clip is
  chosen, or else the first with room. Where the chords would overlap on them
  all, they go on a new chord track, exported in the same form. The file's
  other tracks join theirs as usual either way.
* Dropped anywhere else: every imported track becomes a new track (the way to
  avoid matching).
* Several *files* may be laid end to end (revised 2026-11-10): each file starts
  where the previous one ended, and the files' tracks line up by position, so
  single-track files (DAW parts) become **one** new track named after the first
  file's track; for multi-track files the first tracks share a track, the
  second tracks share another, and so on. Chord tracks line up only with chord
  tracks. Names are ignored and nothing is
  matched to existing tracks (re-dropping an end-to-end run isn't supported).

* Each file remembers where it landed, and the start of that bar, as its tempo
  map is tied to them (``TempoMap.landed``). In an empty workspace (no clips
  and no ranges) a drop keeps its bar and beat number, which the new map can
  put at another time; anywhere else it keeps its time. ``_land`` decides,
  once for all the files.

All of this is decided in one place, plan_drop(): the drop preview, the
several-files dialog and the drop itself all use it, so what the cursor
says is what happens. Name rules live in names.py.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from fractions import Fraction

from . import chords
from .document import Clip, Source, Track, Workspace
from .names import norm_name, quoted, without_song
from .timing import TempoMap, ZERO


@dataclass
class Placement:
    time: Fraction = ZERO
    target_track_id: str | None = None
    end_to_end: bool = False
    compare_full_extent: bool = False    # replace-on-drop compares full extents, not visible edges


def names_match(track: Track, name: str) -> bool:
    """First level: the same name (current or original), ignoring case and spacing."""
    n = norm_name(name)
    return bool(n) and n in {norm_name(track.name), norm_name(track.original_name)}


def song_match(track: Track, name: str, song: str, track_songs) -> bool:
    """Second level: `name` (from a file whose song is `song`) matches `track`
    once known song titles are removed from both."""
    if not song and not track_songs:
        return False
    mine = without_song(track.name, track_songs) | without_song(track.original_name, track_songs)
    return bool(mine & without_song(name, [song]))


def track_songs(ws: Workspace, track: Track) -> set[str]:
    """The song titles known for an existing track: those of its clips' sources."""
    sids = {c.source_id for c in track.clips} | {track.source_id}
    return {src.song for sid in sids if (src := ws.source(sid)) and src.song}


# A destination: an existing Track, an int (end-to-end: the run track at that
# position, made earlier in the same drop), or None (a new track).
Dest = Track | int | None


@dataclass
class Seat:
    """A file's track as it would sit on a chord track."""
    clips: list[Clip]               # copies, in place, with their last chord made longer
    replaced: set[str]              # the clips there that they replace


@dataclass
class DropPlan:
    """What a drop will do, decided before anything changes."""
    target: Track | None
    matching: bool                                  # names are matched against existing tracks
    dests: list[list[Dest]] = field(default_factory=list)       # per file, per imported track
    by_song: list[list[bool]] = field(default_factory=list)     # joined only with song titles removed
    new_names: list[str] = field(default_factory=list)          # tracks the drop makes, in order
    songs_ignored: list[str] = field(default_factory=list)
    no_match: str = ""                              # dropped on a track that nothing matched: why
    seats: dict[str, Seat] = field(default_factory=dict)        # by imported track id: those that join a chord track
    crowded: dict[str, Track] = field(default_factory=dict)     # by imported track id: the chord track it doesn't fit on

    @property
    def overlap(self) -> str:
        """Why the drop makes a new chord track although one of the name is there ("": it doesn't)."""
        names = dict.fromkeys(t.name for t in self.crowded.values())
        return f"the chords would overlap those on {quoted(names)}" if names else ""

    def onto(self) -> list[Track]:
        """The existing tracks that receive clips, in order, each once."""
        out: list[Track] = []
        for d in (d for ds in self.dests for d in ds):
            if isinstance(d, Track) and d not in out:
                out.append(d)
        return out


def _assign(candidates: list[Track], target: Track, names: list[str], song: str,
            song_of) -> list[Track | None]:
    """For one imported file's track names, the existing track each joins (None = new track).

    Exact name matches are paired first; the remaining tracks then try again
    with song titles removed. Each existing track takes at most one imported
    track per file, so a file that repeats a name (Staccato does) pairs its
    copies in order with the existing same-named tracks: the first copy joins
    the first such track in display order, the second the next, and any extra
    copies become new tracks. A name the file uses only once prefers the
    target if it matches, else the first same-named track.
    """
    counts: dict[str, int] = {}
    for n in names:
        counts[norm_name(n)] = counts.get(norm_name(n), 0) + 1
    used: set[str] = set()
    out: list[Track | None] = [None] * len(names)
    levels = (lambda t, n: names_match(t, n),
              lambda t, n: song_match(t, n, song, song_of(t)))
    for matches in levels:
        for i, n in enumerate(names):
            if out[i] is not None:
                continue
            free = [t for t in candidates if t.id not in used and matches(t, n)]
            dest = target if counts[norm_name(n)] == 1 and target in free else (free[0] if free else None)
            if dest is not None:
                used.add(dest.id)
                out[i] = dest
    return out


assign_tracks = _assign      # public name, for core.mirror


def _edges(clip: Clip, placement: Placement) -> tuple[Fraction, Fraction]:
    """What a clip must share with one already there to replace it."""
    return (clip.full_start, clip.full_end) if placement.compare_full_extent else (clip.start, clip.end)


class _ChordRoom:
    """The chord tracks as one drop fills them, file by file. Changes nothing in the workspace."""

    def __init__(self, ws: Workspace, placement: Placement) -> None:
        self.ws, self.placement = ws, placement
        self.tracks = [t for t in ws.tracks if t.is_chords]
        self.clips = {t.id: list(t.clips) for t in self.tracks}
        self.old = {c.id for t in self.tracks for c in t.clips}     # only these can be replaced

    def seat(self, source: Source, track: Track, dest: Track) -> Seat | None:
        """The track's clips on ``dest``, or None when they don't fit there."""
        arriving = [replace(c) for c in track.clips]
        for c in arriving:
            c.set_start(c.start + max(self.placement.time, ZERO))
        here, replaced = list(self.clips[dest.id]), set()

        def fitted(clip: Clip, without: str | None) -> Clip | None:
            trial = replace(clip)
            others = [o for o in [*here, *arriving] if o.id not in (clip.id, without)]
            on = replace(dest, clips=[trial, *others])
            self.ws.extend_last_chord(on, trial, source)
            return trial if trial.end > trial.start and self.ws.fit_problem(trial, on) is None else None

        for i, clip in enumerate(arriving):
            same = next((o.id for o in here if o.id in self.old and (c := fitted(clip, o.id)) is not None
                         and _edges(c, self.placement) == _edges(o, self.placement)), None)
            placed = fitted(clip, same)
            if placed is None:
                return None
            arriving[i] = placed
            if same is not None:
                replaced.add(same)
                here = [o for o in here if o.id != same]
        return Seat(arriving, replaced)

    def take(self, dest: Track, seat: Seat) -> None:
        self.clips[dest.id] = [c for c in self.clips[dest.id] if c.id not in seat.replaced] + seat.clips
        self.old -= seat.replaced


def _join_chords(ws: Workspace, room: _ChordRoom, target: Track, source: Source, tracks: list[Track], song_of,
                 plan: DropPlan) -> list[Track | None]:
    """The chord track each of one file's tracks joins (None: none). The
    ones that find no room are noted in ``plan.crowded``."""
    out: list[Track | None] = [None] * len(tracks)
    if not room.tracks:
        return out
    names = [norm_name(t.name) for t in tracks]
    ordinary = [t for t in ws.tracks if not t.is_chords]
    used: set[str] = set()
    for exact in (True, False):
        for i, t in enumerate(tracks):
            if out[i] is not None or t.id in plan.crowded:
                continue
            if not t.is_chords and any(names_match(o, t.name) for o in ordinary
                                       if not exact or (o is target and names.count(names[i]) == 1)):
                continue                        # dropped right on an ordinary track of its name, or the better match is one
            found = [c for c in room.tracks if c.id not in used and (
                names_match(c, t.name) if exact else song_match(c, t.name, source.song, song_of(c)))]
            if not found or not (t.is_chords or ws.tag_problem(t) is None):
                continue
            if names.count(names[i]) == 1:
                found.sort(key=lambda c: c is not target)
            fits = [(c, s) for c in found if (s := room.seat(source, t, c)) is not None]
            if not fits:
                plan.crowded[t.id] = found[0]
                continue
            dest, seat = next((f for f in fits if f[1].replaced), fits[0])
            out[i], plan.seats[t.id] = dest, seat
            used.add(dest.id)
            room.take(dest, seat)
    return out


def _cannot_join(track: Track) -> str:
    """Why a file's track can't join a chord track, for "the file's “Chords” …"."""
    if what := chords.unwelcome(track.clips):
        return f"has {what}"
    return "has overlapping clips" if Workspace.clips_overlap(track) else "has too few chord names"


def plan_drop(ws: Workspace, files: list[tuple[Source, list[Track]]], placement: Placement) -> DropPlan:
    """Decide where each imported track goes. Changes nothing."""
    target = ws.track(placement.target_track_id) if placement.target_track_id else None
    # Tracks made by this drop are never match candidates. Chord tracks have rules of their own (_join_chords).
    existing = [t for t in ws.tracks if not t.is_chords]

    def song_of(track: Track) -> set[str]:
        return track_songs(ws, track)

    matching = (not placement.end_to_end and target is not None and any(
        names_match(target, t.name) or song_match(target, t.name, src.song, song_of(target))
        for src, tracks in files for t in tracks))
    plan = DropPlan(target, matching)
    room = _ChordRoom(ws, placement)
    runs: dict[bool, list[int]] = {False: [], True: []}     # end to end: the places of the new ordinary and chord tracks
    made = 0
    for src, tracks in files:
        names = [t.name for t in tracks]
        dests: list[Dest] = [None] * len(tracks)
        if matching:
            dests = list(_join_chords(ws, room, target, src, tracks, song_of, plan))
            free = [i for i, t in enumerate(tracks)
                    if dests[i] is None and not t.is_chords and t.id not in plan.crowded]
            for i, dest in zip(free, _assign(existing, target, [names[i] for i in free], src.song, song_of)):
                dests[i] = dest
        elif placement.end_to_end:
            seen = {False: 0, True: 0}
            for i, t in enumerate(tracks):
                run, place = runs[t.is_chords], seen[t.is_chords]
                seen[t.is_chords] += 1
                if place < len(run):
                    dests[i] = run[place]
                else:
                    run.append(made)
                    made += 1
        by_song = [isinstance(d, Track) and not names_match(d, n) for d, n in zip(dests, names)]
        for d, song_only in zip(dests, by_song):
            if song_only:
                for song in [src.song, *sorted(song_of(d))]:
                    if song and song not in plan.songs_ignored:
                        plan.songs_ignored.append(song)
        plan.new_names += [n for d, n in zip(dests, names) if d is None]
        plan.dests.append(dests)
        plan.by_song.append(by_song)
    if target is not None and not placement.end_to_end and not matching:
        file_songs = sorted({src.song for src, _ in files if src.song})
        detail = [f"the file's tracks are {quoted(t.name for _, ts in files for t in ts)}"]
        detail.append(f"its song title is {quoted(file_songs)}" if file_songs else "it has no song title")
        tsongs = sorted(song_of(target))
        detail.append(f"the track's song title is {quoted(tsongs)}" if tsongs else "the track has no song title")
        plan.no_match = f"nothing matches “{target.name}” ({'; '.join(detail)})"
    elif matching and not plan.onto():
        same = next((t for src, tracks in files for t in tracks if names_match(target, t.name)
                     or song_match(target, t.name, src.song, song_of(target))))
        plan.no_match = plan.overlap or (
            f"“{target.name}” is a chord track, and the file's “{same.name}” {_cannot_join(same)}" if target.is_chords
            else f"a project's chord track can't join “{target.name}”")
    return plan


def source_length(tracks: list[Track]) -> Fraction:
    return max((c.end for t in tracks for c in t.clips), default=ZERO)


def _land(ws: Workspace, parsed: list[tuple[Source, list[Track]]], time: Fraction) -> tuple[Fraction, TempoMap]:
    """Where a drop at ``time`` lands, and the ruler whose bars it lands in until one of its files
    sets the tempo map. In an empty workspace the bar and beat are read from the ruler showing now,
    and counted again in the time signature the first file with a map starts in (none: 4/4).
    A tempo map that stays (``keeps_tempo_map``) has the same bars before and after."""
    time = max(time, ZERO)
    if ws.keeps_tempo_map or ws.ranges:
        return time, ws.tempo_map
    first = next((source.tempo_map for source, _ in parsed if not source.tempo_map.is_empty), TempoMap())
    ruler = TempoMap([], [first.timesig_at(ZERO)])
    return ruler.from_bbt(*ws.tempo_map.to_bbt(time)), ruler


def place_imports(ws: Workspace, parsed: list[tuple[Source, list[Track]]],
                  placement: Placement) -> tuple[list[str], dict]:
    """Add parsed imports to the workspace: carry out plan_drop().

    Returns (notes, stats). stats: {"new_tracks": n, "onto_existing": n,
    "onto_names": [names of the existing tracks that received clips],
    "replaced": n clips replaced by an exact (same start and end) overlap,
    "by_song": n of the onto_existing matched only with song titles removed,
    "songs_ignored": [those song titles], "no_match": plan.no_match,
    "overlap": plan.overlap, "time": where the first file starts}.
    """
    time, ruler = _land(ws, parsed, placement.time)
    placement = replace(placement, time=time)
    ws.drop_unused_tempo_map()
    plan = plan_drop(ws, parsed, placement)
    notes: list[str] = []
    stats = {"new_tracks": 0, "onto_existing": 0, "onto_names": [t.name for t in plan.onto()],
             "replaced": 0, "by_song": sum(map(sum, plan.by_song)),
             "songs_ignored": list(plan.songs_ignored), "no_match": plan.no_match, "overlap": plan.overlap,
             "time": time}
    old_clips = {c.id for t in ws.tracks for c in t.clips}   # only these can be replaced
    cursor = time
    run: list[Track] = []               # the new tracks, in order: end to end, later files join them

    for result, dests in zip(parsed, plan.dests):
        source, tracks = result
        length = source_length(tracks)
        for t in tracks:
            for c in t.clips:
                c.set_start(c.start + cursor)
        fresh: list[Track] = []
        for t, dest in zip(tracks, dests):
            if seat := plan.seats.get(t.id):
                dest.clips = [o for o in dest.clips if o.id not in seat.replaced]
                t.clips = seat.clips
                stats["replaced"] += len(seat.replaced)
                stats["onto_existing"] += 1
            elif isinstance(dest, Track):
                for c in t.clips:
                    same = [o for o in dest.clips if o.id in old_clips
                            and _edges(o, placement) == _edges(c, placement)]
                    for o in same:
                        dest.clips.remove(o)
                        old_clips.discard(o.id)
                    stats["replaced"] += len(same)
                stats["onto_existing"] += 1
            elif isinstance(dest, int):
                dest = run[dest]
                if dest.is_chords:
                    for c in t.clips:
                        ws.extend_last_chord(dest, c, source)
            else:
                if like := plan.crowded.get(t.id):
                    t.is_chords, t.chord_export = True, like.chord_export       # add_import then tags it
                fresh.append(t)
                run.append(t)
                continue
            dest.clips.extend(t.clips)
            dest.refresh_channels()
            dest.sort_clips()
        bars = ws.tempo_map if ws.tempo_source_id is not None else ruler
        notes += ws.add_import(source, fresh, preserve_track_state=getattr(result, 'preserve_track_state', False),
                               landed_at=cursor, landed_bar=bars.bar_containing(cursor)[1],
                               tempo_only=not any(t.clips for t in tracks))
        stats["new_tracks"] += len(fresh)
        if placement.end_to_end:
            cursor += length
    if stats["replaced"]:
        ws.prune_sources()               # a replaced clip may have been its source's last
    return notes, stats
