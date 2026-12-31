"""UI-facing owner of the Workspace: mutations, undo/redo, signals."""
from __future__ import annotations

from fractions import Fraction

from PySide6.QtCore import QObject, Signal

from ..core import controllers as ctlr
from ..core.chords import EXPORTS
from ..core.document import Track, Workspace
from ..core.events import is_held, split_lyric
from ..core.export_smf import (ExportMode, ExportOptions, ExportResult, PlannedFile, build_exports, clip_window,
                               export_name, export_tracks, has_own_events, has_project_lyrics, planned_files,
                               unwritten_lyrics)
from ..core.import_smf import ImportError_
from ..interchange.readers import read_payload
from ..core.mirror import FileState, carry_over, file_state_of
from ..core.names import quoted, range_label
from ..core.placement import Placement, place_imports
from ..core.ranges import Range
from ..core.timing import SnapSetting, ZERO
from ..interchange.payload import Payload

SNAP_CHOICES: list[tuple[str, SnapSetting]] = [
    ("Off", None), ("Bar", "bar"), ("Beat", "beat"),
    ("1/8", Fraction(1, 2)), ("1/16", Fraction(1, 4)), ("1/32", Fraction(1, 8)),
    ("1/8T", Fraction(1, 3)), ("1/16T", Fraction(1, 6)),
]

# Why one track, or its ranges, can't be exported (Controller.track_export_problem, track_ranges_problem)
TRACK_EMPTY = "Nothing to export: the clips on this track are muted or empty"
TRACK_NOT_IN_RANGES = "Nothing to export: this track has nothing in the ranges"
TRACK_WHOLE = "To save this track's ranges, set Export to one of the Ranges choices"
TRACK_GONE = "Nothing to export: the track has gone"
TRACK_NO_BLOCKS = "Nothing to export: this track has no block chords to write"
# Tracks were chosen, but there is nothing in them to write
NOTHING_IN_TRACKS = "Nothing to export: the chosen tracks have nothing in them"
NOTHING_IN_RANGES = "Nothing to export: the chosen tracks have nothing in the ranges"
NOTHING_IN_RANGE = "Nothing to export: the chosen tracks have nothing in this range"
NOTHING_IN_TRACK = "Nothing to export: this track has nothing to write"


class Controller(QObject):
    tracksChanged = Signal()
    rangesChanged = Signal()
    selectionChanged = Signal()
    tempoChanged = Signal()
    undoStateChanged = Signal()
    exportSettingsChanged = Signal()
    controllerViewChanged = Signal()   # the picker, mode or style (view state: no undo step)
    mirrorChanged = Signal()           # mirror mode entered or left
    trackMoved = Signal(str)           # reordered, or a chord track went to the top or back to its place: show it
    message = Signal(str)

    UNDO_LIMIT = 200

    def __init__(self) -> None:
        super().__init__()
        self.ws = Workspace()
        self.selected_range_id: str | None = None
        self.snap: SnapSetting = "beat"
        self.export_mode = ExportMode.REBASE   # default (2026-11-10); with no ranges, export is whole
        self.trim = False
        self.simplify_controllers = False
        self.omnivocal_lyrics = False
        # Controller display (view state, like zoom and Show Markers: never undoable).
        self.controller_show: str | None = None      # the picker; None is Off
        self.controller_overlay = False              # Lane (False) or Overlay
        self.controller_joined = False               # Steps (False) or Joined lines
        self._clip_controllers: dict[str, tuple] = {}
        self.mirroring = False         # mirror mode: every edit is refused (docs/APP.md, "Mirror mode")
        self._left_out = 0                    # names the last export left out of its block chords
        self._file_state: FileState = {}      # mirroring: each track's mute, solo and chord tag as the file last saved them
        self.file_drag_active = False  # transient native drag-out; never checkpoint mid-drag
        self.clip_drag_active = False  # a clip or its edge is being dragged: undo and redo wait
        self._before_drag: tuple | None = None      # begin_clip_gesture
        self._undo: list[tuple[dict, str | None]] = []
        self._redo: list[tuple[dict, str | None]] = []
        self._clip_lyrics: dict[str, tuple] = {}
        self._lyric_tracks: tuple[frozenset[str], bool] | None = None   # None: work it out when next asked
        self.tracksChanged.connect(self._forget_lyrics)                 # first: later slots ask again

    # -- undo --------------------------------------------------------------
    def _blocked(self, what: str = "edit") -> bool:
        """The mirror-mode backstop: while mirroring, editing methods return without changing anything."""
        if not self.mirroring:
            return False
        self.message.emit("Mirroring: unmirror to import" if what == "import"
                          else "Mirroring: read-only (unmirror to edit)")
        return True

    def checkpoint(self) -> None:
        if self.mirroring:
            return                       # mirror mode makes no undo steps
        self._undo.append((self.ws.snapshot(), self.selected_range_id))
        del self._undo[:-self.UNDO_LIMIT]
        self._redo.clear()
        self.undoStateChanged.emit()

    def can_undo(self) -> bool:
        return bool(self._undo)

    def can_redo(self) -> bool:
        return bool(self._redo)

    def undo(self) -> None:
        if self._undo and not self.mirroring and not self.clip_drag_active:
            self._redo.append((self.ws.snapshot(), self.selected_range_id))
            snap, sel = self._undo.pop()
            self._apply(snap, sel)

    def redo(self) -> None:
        if self._redo and not self.mirroring and not self.clip_drag_active:
            self._undo.append((self.ws.snapshot(), self.selected_range_id))
            snap, sel = self._redo.pop()
            self._apply(snap, sel)

    def _apply(self, snap: dict, sel: str | None) -> None:
        self.ws.restore(snap)
        self.selected_range_id = sel if self.ws.range(sel or "") else None
        self.tracksChanged.emit()
        self.tempoChanged.emit()
        self.rangesChanged.emit()
        self.selectionChanged.emit()
        self.undoStateChanged.emit()

    # -- mirror mode ----------------------------------------------------------
    def enter_mirror(self, result) -> None:
        """Mirroring owns the workspace: clear it and import the file at bar 1 as new tracks.
        No undo step (unmirroring starts a clean history)."""
        self.mirroring = True
        self._undo.clear()
        self._redo.clear()
        self.ws.clear()
        self.selected_range_id = None
        self._file_state = file_state_of(result)        # before a chord track is unmuted
        notes, _stats = place_imports(self.ws, [result], Placement())
        self._clip_controllers.clear()
        self.tracksChanged.emit()
        self.tempoChanged.emit()
        self.rangesChanged.emit()
        self.selectionChanged.emit()
        self.undoStateChanged.emit()
        self.mirrorChanged.emit()
        for n in [*notes, *(f"{result.source.name}: {w}" for w in result.source.warnings)]:
            self.message.emit(n)

    def apply_mirror(self, result) -> dict:
        """A re-import of the mirrored file (no undo step). Returns carry_over's counts."""
        snap, counts, self._file_state = carry_over(self.ws, result, self._file_state)
        self.ws.restore(snap)
        if not self.ws.range(self.selected_range_id or ""):
            self.selected_range_id = None
        self.tracksChanged.emit()
        self.tempoChanged.emit()
        self.rangesChanged.emit()
        self.selectionChanged.emit()
        return counts

    def leave_mirror(self) -> None:
        """Unmirror: the workspace stays as it is; undo and redo start clean."""
        self.mirroring = False
        self._file_state = {}
        self._undo.clear()
        self._redo.clear()
        self.undoStateChanged.emit()
        self.mirrorChanged.emit()

    def ms_differs(self, track_id: str | None = None) -> bool:
        """While mirroring: does this track (or any track) differ in mute or solo from what the file last saved?"""
        if not self.mirroring:
            return False
        tracks = self.ws.tracks if track_id is None else [t for t in self.ws.tracks if t.id == track_id]
        return any((t.muted, t.soloed) != self._file_state.get(t.id, (t.muted, t.soloed))[:2] for t in tracks)

    def ms_note(self, track_id: str) -> str:
        """For the marker's tooltip: how this track differs from what the file last saved."""
        def words(muted: bool, soloed: bool) -> str:
            return "soloed" if soloed else "muted" if muted else "not muted or soloed"
        t = self.ws.track(track_id)
        if t is None or track_id not in self._file_state:
            return ""
        return (f"Differs from the file: here it is {words(t.muted, t.soloed)}, the file saved it "
                f"{words(*self._file_state[track_id][:2])}.\nOpen the track's menu (its colour box) and choose Follow File's Mute/Solo to match.")

    def sync_mutes(self, track_id: str | None = None) -> None:
        """Mirroring: put this track (or every track) back to the file's mute and solo. No undo step."""
        if not self.ms_differs(track_id):
            return
        for t in self.ws.tracks:
            if track_id in (None, t.id) and t.id in self._file_state:
                t.muted, t.soloed = self._file_state[t.id][:2]
        self._ms_changed()

    def restore_session(self, snap: dict, selection: str | None) -> None:
        """Apply validated persistent state using the same refresh path as undo."""
        self._undo.clear()
        self._redo.clear()
        self._apply(snap, selection)

    # -- import ---------------------------------------------------------------
    def parse_payloads(self, payloads: list[Payload]) -> tuple[list, list[str]]:
        parsed, errors = [], []
        for p in payloads:
            try:
                parsed.append(read_payload(p))
            except ImportError_ as exc:
                errors.append(f"{p.name}: {exc}")
        return parsed, errors

    def import_payloads(self, payloads: list[Payload], placement: Placement | None = None) -> list[str]:
        """Import payloads accumulatively. Returns error strings for failures."""
        if self._blocked("import"):
            return []
        parsed, errors = self.parse_payloads(payloads)
        if parsed:
            self.checkpoint()
            had_tempo = self.ws.tempo_source_id
            notes, stats = place_imports(self.ws, parsed, placement or Placement())
            for source, _tracks in parsed:
                notes += [f"{source.name}: {w}" for w in source.warnings]
            self.tracksChanged.emit()
            if had_tempo != self.ws.tempo_source_id:
                self.tempoChanged.emit()
            summary = f"Imported {len(parsed)} file(s)"
            parts = []
            if stats["new_tracks"]:
                parts.append(f"{stats['new_tracks']} new track(s)")
            if stats["onto_existing"]:
                parts.append(f"{stats['onto_existing']} onto existing {quoted(stats['onto_names'], None)}")
            if stats["by_song"]:
                songs = quoted(stats["songs_ignored"], None)
                word = "title" if len(stats["songs_ignored"]) == 1 else "titles"
                parts.append(f"{stats['by_song']} matched ignoring song {word} {songs}")
            if stats["no_match"]:
                parts.append(f"new because {stats['no_match']}")
            elif stats["overlap"]:
                parts.append(f"a new chord track because {stats['overlap']}")
            if stats["replaced"]:
                parts.append(f"replacing {stats['replaced']} identical clip(s)")
            if placement and placement.time:
                parts.append(f"at {self.ws.tempo_map.format_bbt(placement.time)}")
            if parts:
                summary += ": " + ", ".join(parts)
            self.message.emit("  ·  ".join([summary, *notes]))
        return errors

    def new_document(self) -> None:
        """Clear the workspace (one undoable step). Export settings are kept."""
        if self._blocked() or not (self.ws.tracks or self.ws.ranges or self.ws.sources):
            return
        self.checkpoint()
        self.ws.clear()
        self.selected_range_id = None
        self.tracksChanged.emit()
        self.tempoChanged.emit()
        self.rangesChanged.emit()
        self.selectionChanged.emit()
        self.message.emit("New workspace (Undo brings the previous one back)")

    # -- clips -------------------------------------------------------------
    def move_clip_live(self, clip_id: str, offset: Fraction, track_id: str | None = None) -> None:
        """Live clip move during a drag (caller checkpoints once at drag start)."""
        if self._blocked():
            return
        found = self.ws.find_clip(clip_id)
        if found is None:
            return
        src, clip = found
        offset = max(offset, ZERO)
        dest = track_id or src.id
        to = self.ws.track(dest)
        if to is None or self.ws.kind_problem(src, to):
            return                       # a drag asks first; whether it overlaps is asked when it ends
        if offset != clip.start or dest != src.id:
            self.ws.move_clip_to_track(clip_id, dest, offset)
            self.tracksChanged.emit()

    def trim_clip_live(self, clip_id: str, edge: str, time: Fraction, bypass_snap: bool = False) -> None:
        """Live edge trim during a drag (caller checkpoints once at drag start).
        The edge snaps like a clip move; Shift bypasses. It stays within the
        clip's full extent and keeps a minimum length of one snap step (one
        tick when the snap is bypassed or off)."""
        if self._blocked():
            return
        found = self.ws.find_clip(clip_id)
        if found is None:
            return
        _track, clip = found
        time = self.snap_time(time, bypass_snap)
        if self.ws.trim_clip(clip_id, edge, time, self._min_trim(clip, bypass_snap)):
            self.tracksChanged.emit()

    def trim_can_move(self, clip_id: str, edge: str, direction: int, bypass_snap: bool = False) -> bool:
        """Whether a trim drag's edge can still move that way (the workspace owns the limits)."""
        found = self.ws.find_clip(clip_id)
        if found is None:
            return False
        return self.ws.can_trim_move(clip_id, edge, direction, self._min_trim(found[1], bypass_snap))

    def _min_trim(self, clip, bypass_snap: bool) -> Fraction | None:
        """Smallest clip length a trim may leave (None: one tick)."""
        setting = None if bypass_snap else self.snap
        if setting is None:
            return None
        tm = self.ws.tempo_map
        ts = tm.timesig_at(clip.start)
        return ts.bar_length if setting == "bar" else ts.beat_length if setting == "beat" else Fraction(setting)

    def split_position(self, clip_id: str, time: Fraction,
                       bypass_snap: bool = False) -> Fraction | None:
        """Shared snapped/validated position for preview and execution."""
        found = self.ws.find_clip(clip_id)
        if found is None:
            return None
        time = self.snap_time(time, bypass_snap)
        return time if self.ws.can_split_clip(clip_id, time, self._min_trim(found[1], bypass_snap)) else None

    def split_clip(self, clip_id: str, time: Fraction, bypass_snap: bool = False) -> str | None:
        if self._blocked():
            return
        time = self.split_position(clip_id, time, bypass_snap)
        if time is None:
            return None
        clip = self.ws.find_clip(clip_id)[1]
        self.checkpoint()
        right = self.ws.split_clip(clip_id, time, self._min_trim(clip, bypass_snap))
        self.tracksChanged.emit()
        return right.id

    def toggle_clip_mute(self, clip_id: str) -> None:
        if self._blocked():
            return
        found = self.ws.find_clip(clip_id)
        if found is None:
            return
        self.checkpoint()
        found[1].muted = not found[1].muted
        self.tracksChanged.emit()

    def restore_clip(self, clip_id: str) -> None:
        """Menu command: put a trimmed clip's edges back to its full extent."""
        if self._blocked():
            return
        found = self.ws.find_clip(clip_id)
        if found is None or not found[1].is_trimmed:
            return
        track, clip = found
        if self._refused(self.ws.fit_problem(clip, track, clip.full_start, clip.full_end)):
            return
        self.checkpoint()
        self.ws.restore_clip(clip_id)
        self.tracksChanged.emit()

    def _refused(self, problem: str | None) -> bool:
        """Say why an edit isn't allowed, if it isn't."""
        if problem:
            self.message.emit(problem)
        return bool(problem)

    def begin_clip_gesture(self) -> None:
        """The undo step for a clip drag, taken as the clip first moves."""
        if self.mirroring:
            return
        before = list(self._undo), list(self._redo)
        self.checkpoint()
        self._before_drag = (*before, self._undo[-1])

    def end_clip_gesture(self, clip_id: str | None = None) -> None:
        """The clip was let go. If it doesn't fit there, everything goes back to
        how it was, undo and redo included."""
        before, self._before_drag = self._before_drag, None
        found = self.ws.find_clip(clip_id or "")
        if before is not None and found is not None and self._refused(self.ws.fit_problem(found[1], found[0])):
            self._undo, self._redo, (snap, selection) = before
            self._apply(snap, selection)
            return
        order = [t.id for t in self.ws.tracks]
        gone = self.ws.remove_empty_tracks()
        now = [t.id for t in self.ws.tracks]
        if now != order:
            self.tracksChanged.emit()
        if found is not None and now != [tid for tid in order if tid not in gone]:
            self.trackMoved.emit(found[0].id)       # a new chord track went up to the others

    def move_clip_to_track(self, clip_id: str, track_id: str | None) -> None:
        """Menu command: move to another track, or to a new track when track_id is None."""
        if self._blocked():
            return
        found = self.ws.find_clip(clip_id)
        dest = self.ws.track(track_id) if track_id else None
        if found is None or (track_id and dest is None):
            return
        if self._refused(self.ws.fit_problem(found[1], dest) if dest else self.ws.new_track_problem(found[0])):
            return
        self.checkpoint()
        if track_id is None:
            idx = self.ws.tracks.index(found[0]) + 1
            self.ws.new_track_for_clip(clip_id, idx)
        else:
            self.ws.move_clip_to_track(clip_id, track_id)
        self.ws.remove_empty_tracks()
        self.tracksChanged.emit()

    def delete_clip(self, clip_id: str) -> None:
        if self._blocked():
            return
        if self.ws.find_clip(clip_id):
            self.checkpoint()
            self.ws.delete_clip(clip_id)
            self.tracksChanged.emit()

    def duplicate_clip(self, clip_id: str, offset: Fraction | None = None,
                       track_id: str | None = None, checkpoint: bool = True) -> str | None:
        if self._blocked():
            return
        found = self.ws.find_clip(clip_id)
        if not found:
            return None
        if checkpoint:                   # else a drag, which asks when it ends
            track, clip = found
            dest = self.ws.track(track_id) if track_id else track
            if dest is None or self._refused(self.ws.fit_problem(
                    clip, dest, clip.end if offset is None else max(offset, ZERO))):
                return None
            self.checkpoint()
        dup = self.ws.duplicate_clip(clip_id, offset, track_id)
        self.tracksChanged.emit()
        return dup.id if dup else None

    def snap_clip_to_previous(self, clip_id: str) -> None:
        if self._blocked():
            return
        found = self.ws.find_clip(clip_id)
        if found is None:
            return
        snap = self.ws.snapshot()
        if self.ws.snap_clip_to_previous(clip_id):
            self._undo.append((snap, self.selected_range_id))
            del self._undo[:-self.UNDO_LIMIT]
            self._redo.clear()
            self.undoStateChanged.emit()
            self.tracksChanged.emit()
        else:
            self.message.emit("No earlier clip on this track to butt against")

    def merge_tracks(self, from_id: str, into_id: str) -> None:
        if self._blocked():
            return
        source, dest = self.ws.track(from_id), self.ws.track(into_id)
        if source and dest and from_id != into_id and not self._refused(self.ws.merge_problem(source, dest)):
            self.checkpoint()
            self.ws.merge_tracks(from_id, into_id)
            self.tracksChanged.emit()

    # -- tracks --------------------------------------------------------------
    def _ms_changed(self) -> None:
        self.ws.sync_ranges()
        self.tracksChanged.emit()
        self.rangesChanged.emit()

    def set_mute(self, track_id: str, muted: bool, all_tracks: bool = False) -> None:
        track = self.ws.track(track_id)
        if track is None:
            return
        targets = self.ws.tracks if all_tracks else [track]
        if not any(t.muted != muted or (muted and t.soloed) for t in targets):
            return
        self.checkpoint()
        for t in targets:
            t.muted = muted
            if muted:
                t.soloed = False
        self._ms_changed()

    def toggle_solo(self, track_id: str, exclusive: bool = False) -> None:
        track = self.ws.track(track_id)
        if track is None:
            return
        sole = track.soloed and sum(t.soloed for t in self.ws.tracks) == 1
        on = not sole if exclusive else not track.soloed
        self.checkpoint()
        if exclusive:
            for t in self.ws.tracks:
                t.soloed = False
        track.soloed = on
        self._ms_changed()

    def solo_source_tracks(self, source_id: str) -> None:
        """Exclusively solo the tracks holding clips from a source (one undo step; none if already so)."""
        targets = {t.id for t in self.ws.tracks if any(c.source_id == source_id for c in t.clips)}
        if not targets or targets == {t.id for t in self.ws.tracks if t.soloed}:
            return
        self.checkpoint()
        for t in self.ws.tracks:
            t.soloed = t.id in targets
        self._ms_changed()

    def clear_mutes(self) -> None:
        if any(t.muted for t in self.ws.tracks):
            self.checkpoint()
            for t in self.ws.tracks:
                t.muted = False
            self._ms_changed()

    def clear_solos(self) -> None:
        if any(t.soloed for t in self.ws.tracks):
            self.checkpoint()
            for t in self.ws.tracks:
                t.soloed = False
            self._ms_changed()

    def rename_track(self, track_id: str, name: str) -> None:
        if self._blocked():
            return
        t = self.ws.track(track_id)
        name = name.strip()
        if t and name and t.name != name:
            self.checkpoint()
            t.name = name
            self.tracksChanged.emit()

    def set_export_channel(self, track_id: str, channel: int | None) -> None:
        if self._blocked():
            return
        if channel is not None and (type(channel) is not int or not 1 <= channel <= 16):
            raise ValueError("Export channel must be Original channels or 1–16")
        track = self.ws.track(track_id)
        if track is not None and track.export_channel != channel:
            self.checkpoint()
            track.export_channel = channel
            self.tracksChanged.emit()

    # -- chord tracks ----------------------------------------------------------
    def set_chord_track(self, track_id: str, on: bool) -> None:
        """Tag a track as a chord track, or make it ordinary again. Allowed while
        mirroring, without undo; carry_over keeps the tag over each save."""
        track = self.ws.track(track_id)
        if track is None or track.is_chords == on:
            return
        if on and self._refused(self.ws.tag_problem(track)):
            return
        self.checkpoint()
        if on:
            self.ws.tag_chords(track_id)
        else:
            self.ws.untag_chords(track_id)
        self.tracksChanged.emit()
        if on:
            self.rangesChanged.emit()               # unlocked ranges follow the unmute
        self.trackMoved.emit(track_id)

    def set_chord_export(self, track_id: str, choice: str) -> None:
        """How a chord track is exported: one of ``chords.EXPORTS``. Allowed while mirroring, as the tag is."""
        if choice not in EXPORTS:
            raise ValueError(f"A chord track is exported as one of {EXPORTS}")
        track = self.ws.track(track_id)
        if track is None or not track.is_chords or track.chord_export == choice:
            return
        self.checkpoint()
        track.chord_export = choice
        self.tracksChanged.emit()

    # -- controller display ----------------------------------------------------
    def set_track_controller(self, track_id: str, value: str | None) -> None:
        """A track's own controller: None follows the view, "none" shows nothing, else a key.

        A display choice, so it's allowed while mirroring (carry_over keeps it across re-imports)."""
        if value is not None and value != "none" and not ctlr.is_valid_key(value):
            raise ValueError("Track controller must be None, 'none' or a controller key")
        track = self.ws.track(track_id)
        if track is not None and track.controller != value:
            self.checkpoint()
            track.controller = value
            self.tracksChanged.emit()

    def set_controller_show(self, key: str | None) -> None:
        if key is not None and not ctlr.is_valid_key(key):
            raise ValueError("Not a controller key")
        if key != self.controller_show:
            self.controller_show = key
            self.controllerViewChanged.emit()

    def set_controller_overlay(self, on: bool) -> None:
        if on != self.controller_overlay:
            self.controller_overlay = on
            self.controllerViewChanged.emit()

    def set_controller_joined(self, on: bool) -> None:
        if on != self.controller_joined:
            self.controller_joined = on
            self.controllerViewChanged.emit()

    def shown_controller(self, track: Track) -> str | None:
        """The key a track displays: its own choice, or the view's."""
        if track.controller is None:
            return self.controller_show
        return None if track.controller == "none" else track.controller

    def controller_active(self) -> bool:
        """Whether anything is shown: the picker is not Off, or a track overrides it with a controller."""
        return self.controller_show is not None or any(
            t.controller not in (None, "none") for t in self.ws.tracks)

    def clip_controller_keys(self, clip) -> frozenset[str]:
        """The keys a clip shows (cached per clip; events are shared and never mutated)."""
        stamp = (clip.trim_start, clip.trim_end, clip.length)
        entry = self._clip_controllers.get(clip.id)
        if entry is None or entry[0] is not clip.events or entry[1] != stamp:
            entry = self._clip_controllers[clip.id] = (clip.events, stamp, frozenset(ctlr.clip_controllers(clip)))
        return entry[2]

    def track_controllers(self, track: Track) -> list[str]:
        """The controllers a track has, in picker order."""
        found = set()
        for clip in track.clips:
            found |= self.clip_controller_keys(clip)
        return sorted(found, key=ctlr.sort_key)

    def workspace_controllers(self) -> list[str]:
        """The union over every track and clip (muted ones too), in picker order."""
        live = {c.id for t in self.ws.tracks for c in t.clips}
        for cid in list(self._clip_controllers):
            if cid not in live:
                del self._clip_controllers[cid]
        found = set()
        for t in self.ws.tracks:
            found.update(self.track_controllers(t))
        return sorted(found, key=ctlr.sort_key)

    def set_track_color(self, track_id: str, color: str) -> None:
        if self._blocked():
            return
        t = self.ws.track(track_id)
        if t and t.color != color and not t.is_chords:      # a chord track's colour is fixed
            self.checkpoint()
            t.color = color
            self.tracksChanged.emit()

    def move_track(self, track_id: str, new_index: int) -> None:
        if self._blocked():
            return
        t = self.ws.track(track_id)
        if t is None:
            return
        if self.ws.tracks.index(t) == self.ws.track_index(t, new_index):
            return
        self.checkpoint()
        self.ws.move_track(track_id, new_index)
        self.tracksChanged.emit()
        self.trackMoved.emit(track_id)

    def remove_track(self, track_id: str) -> None:
        if self._blocked():
            return
        if self.ws.track(track_id):
            self.checkpoint()
            self.ws.remove_track(track_id)
            self.tracksChanged.emit()

    def move_clip(self, track_id: str, clip_id: str, offset: Fraction) -> None:
        """Live clip move within its track (caller checkpoints once at drag start)."""
        self.move_clip_live(clip_id, offset)

    def adopt_tempo(self, source_id: str) -> None:
        if self._blocked():
            return
        if source_id != self.ws.tempo_source_id:
            self.checkpoint()
            self.ws.adopt_tempo_map(source_id)
            self.tempoChanged.emit()
            self.tracksChanged.emit()

    # -- ranges -----------------------------------------------------------------
    def add_range(self, start: Fraction, end: Fraction) -> Range:
        r = Range(start, end, excluded={t.id for t in self.ws.tracks if t not in self.ws.global_tracks()})
        self.ws.ranges.append(r)
        if self.export_mode is ExportMode.WHOLE:
            self.export_mode = ExportMode.REBASE
            self.exportSettingsChanged.emit()
        self.selected_range_id = r.id
        self.rangesChanged.emit()
        self.selectionChanged.emit()
        return r

    def update_range(self, range_id: str, start: Fraction | None = None, end: Fraction | None = None,
                     name: str | None = None) -> None:
        r = self.ws.range(range_id)
        if r is None:
            return
        if start is not None:
            r.start = max(start, ZERO)
        if end is not None:
            r.end = max(end, ZERO)
        if r.end < r.start:
            r.start, r.end = r.end, r.start
        if name is not None:
            r.name = name
        self.rangesChanged.emit()

    def delete_range(self, range_id: str | None = None, checkpoint: bool = True) -> None:
        range_id = range_id or self.selected_range_id
        if not range_id or not self.ws.range(range_id):
            return
        if checkpoint:
            self.checkpoint()
        self.ws.ranges = [r for r in self.ws.ranges if r.id != range_id]
        if self.selected_range_id == range_id:
            self.selected_range_id = None
            self.selectionChanged.emit()
        self.rangesChanged.emit()

    def set_range_track_included(self, range_id: str, track_id: str, included: bool) -> None:
        """Include/exclude one track in one range (the range's toggle wins over the track's)."""
        r = self.ws.range(range_id)
        if r is None or not r.track_locked or self.ws.track(track_id) is None or r.includes(track_id) == included:
            return
        self.checkpoint()
        r.set_included(track_id, included)
        self.rangesChanged.emit()

    def set_range_locked(self, range_id: str, locked: bool) -> None:
        r = self.ws.range(range_id)
        if r is None or r.track_locked == locked:
            return
        self.checkpoint()
        r.track_locked = locked
        self.ws.sync_ranges()
        self.rangesChanged.emit()

    def set_range_tracks(self, range_id: str, included: bool | None) -> None:
        r = self.ws.range(range_id)
        if r is None:
            return
        if included is None:
            self.set_range_locked(range_id, False)
            return
        if r.track_locked and all(r.includes(t.id) == included for t in self.ws.tracks):
            return
        self.checkpoint()
        r.track_locked = True
        for t in self.ws.tracks:
            r.set_included(t.id, included)
        self.rangesChanged.emit()

    def clear_ranges(self) -> None:
        if self.ws.ranges:
            self.checkpoint()
            self.ws.ranges = []
            self.selected_range_id = None
            self.rangesChanged.emit()
            self.selectionChanged.emit()

    def select_range(self, range_id: str | None) -> None:
        if range_id != self.selected_range_id:
            self.selected_range_id = range_id
            self.selectionChanged.emit()

    @property
    def selected_range(self) -> Range | None:
        return self.ws.range(self.selected_range_id) if self.selected_range_id else None

    # -- timing helpers ------------------------------------------------------------
    def snap_time(self, t: Fraction, bypass: bool = False) -> Fraction:
        return self.ws.tempo_map.snap(t, None if bypass else self.snap)

    # -- lyrics from Cubase projects ----------------------------------------------
    def _forget_lyrics(self) -> None:
        self._lyric_tracks = None

    def _omnivocal_parts(self, clip) -> tuple[bool, bool]:
        """Whether a clip shows a lyric with sounds, and a word held over a later note (cached per clip, as
        ``clip_controller_keys`` is)."""
        stamp = (clip.trim_start, clip.trim_end, clip.length)
        entry = self._clip_lyrics.get(clip.id)
        if entry is None or entry[0] is not clip.events or entry[1] != stamp:
            lo, hi = clip_window(clip, clip.full_start, None)
            word = sounds = held = False
            for ev in clip.events if has_project_lyrics(self.ws, clip) else ():
                t = ev.time + clip.offset
                if ev.msg.type != "lyrics" or t < lo or (hi is not None and t >= hi):
                    continue
                if is_held(ev.msg.text):
                    held = held or word             # one whose word is hidden isn't exported
                else:
                    word = True
                    sounds = sounds or bool(split_lyric(ev.msg.text)[1])
            entry = self._clip_lyrics[clip.id] = (clip.events, stamp, (sounds, held))
        return entry[2]

    def _find_lyrics(self) -> tuple[frozenset[str], bool]:
        """(``tracks_with_sounds``, ``has_omnivocal_lyrics``), worked out once per change to the tracks."""
        if self._lyric_tracks is None:
            live = {c.id for t in self.ws.tracks for c in t.clips}
            for cid in [c for c in self._clip_lyrics if c not in live]:
                del self._clip_lyrics[cid]
            parts = {t.id: [self._omnivocal_parts(c) for c in t.clips] for t in self.ws.tracks}
            self._lyric_tracks = (frozenset(tid for tid, clips in parts.items() if any(s for s, _ in clips)),
                                  any(s or h for clips in parts.values() for s, h in clips))
        return self._lyric_tracks

    def tracks_with_sounds(self) -> frozenset[str]:
        """The ids of the tracks showing lyrics with sounds."""
        return self._find_lyrics()[0]

    def has_omnivocal_lyrics(self) -> bool:
        """Whether any clip has sounds or held words, so ``omnivocal_lyrics`` makes a difference."""
        return self._find_lyrics()[1]

    # -- export ------------------------------------------------------------------
    def set_export_mode(self, mode: ExportMode) -> None:
        if mode is not self.export_mode:
            self.export_mode = mode
            self.exportSettingsChanged.emit()

    def set_trim(self, trim: bool) -> None:
        if trim != self.trim:
            self.trim = trim
            self.exportSettingsChanged.emit()

    def set_simplify_controllers(self, on: bool) -> None:
        if on != self.simplify_controllers:
            self.simplify_controllers = on
            self.exportSettingsChanged.emit()

    def set_omnivocal_lyrics(self, on: bool) -> None:
        if on != self.omnivocal_lyrics:
            self.omnivocal_lyrics = on
            self.exportSettingsChanged.emit()

    def _shared_options(self) -> dict:
        """The export settings every way out uses, whatever it exports."""
        return dict(trim=self.trim, simplify_controllers=self.simplify_controllers,
                    omnivocal_lyrics=self.omnivocal_lyrics)

    def export_options(self, track_ids: list[str] | None = None,
                       range_ids: list[str] | None = None) -> ExportOptions:
        ranges = None if range_ids is None else [r for r in self.ws.ranges if r.id in set(range_ids)]
        return ExportOptions(mode=self.export_mode, track_ids=track_ids, ranges=ranges, **self._shared_options())

    def _build(self, opts: ExportOptions) -> list[ExportResult]:
        """Every way out builds its files here."""
        results = build_exports(self.ws, opts)
        self._left_out = len(frozenset().union(*(r.not_chords for r in results)))
        return results

    def left_out_note(self) -> str:
        """For the message after an export: how many names the last one built left out of its block chords,
        or "" for none."""
        n = self._left_out
        return "" if not n else ("  ·  1 name isn't a chord, so the block chords leave it out" if n == 1 else
                                 f"  ·  {n} names aren't chords, so the block chords leave them out")

    def build_exports(self, track_ids: list[str] | None = None,
                      range_ids: list[str] | None = None) -> list[ExportResult]:
        return self._build(self.export_options(track_ids, range_ids))

    def planned_files(self, track_ids: list[str] | None = None) -> list[PlannedFile]:
        """What ``build_exports`` would write, for counts and names."""
        return planned_files(self.ws, self.export_options(track_ids))

    def nothing_to_export(self) -> str:
        """Why the current settings give no file, although tracks are chosen."""
        return NOTHING_IN_TRACKS if self._export_ranges() is None else NOTHING_IN_RANGES

    def _has_own(self, track: Track, start: Fraction = ZERO, end: Fraction | None = None) -> bool:
        """``has_own_events`` with the current lyrics setting. Quick, and it leaves Trim out: with Trim on, a
        note of no length can be all there is, and then nothing is written. So every way out also checks for
        no files after building."""
        return has_own_events(track, start, end, unwritten=unwritten_lyrics(self.ws, self.omnivocal_lyrics))

    def range_export_tracks(self, range_id: str) -> list[Track]:
        """The tracks chosen in one range, whether or not they have anything there (none for an empty or
        unknown range)."""
        r = self.ws.range(range_id)
        return [] if r is None else export_tracks(self.ws, None, [r])

    def range_has_export(self, range_id: str) -> bool:
        """Whether one range's own drag-out has something to write. Quick: its arrow asks on every repaint."""
        r = self.ws.range(range_id)
        return r is not None and any(self._has_own(t, r.start, r.end) for t in self.range_export_tracks(range_id))

    def range_tracks_written(self, range_id: str) -> int:
        """How many tracks the current settings write for one range."""
        r = self.ws.range(range_id)
        if r is None or r.is_empty:             # given no range, the exporter would count the workspace
            return 0
        mode = ExportMode.REBASE if self.export_mode is ExportMode.WHOLE else self.export_mode
        opts = ExportOptions(mode=mode, ranges=[r], **self._shared_options())
        return sum(len(f.track_ids) for f in planned_files(self.ws, opts))

    def build_range_export(self, range_id: str) -> tuple[list[ExportResult], str]:
        """One range on its own, always from bar 1 whatever the export mode, and its file name (the
        range's label, numbered by its place among all ranges). Only for a range that has something to
        export (``range_has_export``)."""
        r = self.ws.range(range_id)
        opts = ExportOptions(mode=ExportMode.REBASE, ranges=[r], **self._shared_options())
        return self._build(opts), range_label(r.name, self.ws.ranges.index(r))

    # One track on its own: its header's drag handle and the two save items in its menu. It was picked on
    # purpose, so its mute and any solo don't matter (docs/APP.md, "Save This Track").
    def track_export_problem(self, track_id: str) -> str:
        """Why the whole track can't be exported, or "" when it can. Quick: headers ask on every refresh."""
        t = self.ws.track(track_id)
        if t is None:
            return TRACK_GONE
        if self._has_own(t):
            return ""
        return TRACK_NO_BLOCKS if t.is_chords and t.chord_export == "blocks" else TRACK_EMPTY

    def build_track_export(self, track_id: str) -> tuple[list[ExportResult], str]:
        """The whole track from bar 1, whatever the export mode and ranges, and its file name. Only for a
        track without a ``track_export_problem``."""
        opts = ExportOptions(mode=ExportMode.WHOLE, track_ids=[track_id], **self._shared_options())
        return self._build(opts), self.ws.track(track_id).name

    def _track_ranges(self, track_id: str) -> tuple[list[Range], list[Range]]:
        """(every range, those the track has something in), as copies: the track is in all the unlocked
        ones, and a locked one's own choice stands. Each copy is named by its label first, so the third
        range is "Range 3" even when the exporter is given only that one."""
        copies = []
        for i, r in enumerate(self.ws.ranges):
            c = r.copy()
            c.name = range_label(r.name, i)
            if not c.track_locked:
                c.set_included(track_id, True)
            copies.append(c)
        t = self.ws.track(track_id)
        return copies, [c for c in copies if not c.is_empty and c.includes(track_id)
                        and self._has_own(t, c.start, c.end)]

    def track_ranges_problem(self, track_id: str) -> str:
        """Why the track's ranges can't be exported in the current mode, or "" when they can."""
        if self.ws.track(track_id) is None:
            return TRACK_GONE
        if self.export_mode is ExportMode.WHOLE:
            return TRACK_WHOLE
        return "" if self._track_ranges(track_id)[1] else TRACK_NOT_IN_RANGES

    def build_track_ranges_export(self, track_id: str) -> tuple[list[ExportResult], str]:
        """The track's parts of the ranges in the current mode, and the suggested file name. Only for a
        track without a ``track_ranges_problem``: given no ranges, the exporter would write it all."""
        every, used = self._track_ranges(track_id)
        separate = self.export_mode is ExportMode.SEPARATE
        opts = ExportOptions(mode=self.export_mode, track_ids=[track_id], ranges=used if separate else every,
                             **self._shared_options())
        track = self.ws.track(track_id)
        files = planned_files(self.ws, opts)
        written = {rid for f in files for rid in f.range_ids}
        ranges = export_name([track], [r for r in used if r.id in written])
        # several files: saving adds each range's name to the track's
        return self._build(opts), track.name if separate and len(files) > 1 else f"{track.name} - {ranges}"

    def export_tracks(self, track_ids: list[str] | None = None) -> list[Track]:
        """The tracks chosen for an export: track toggles for a whole
        export, range toggles when exporting ranges. Those with nothing
        to write are among them (``planned_files`` leaves them out)."""
        return export_tracks(self.ws, track_ids, self._export_ranges())

    def _export_ranges(self) -> list[Range] | None:
        """The ranges an export is made of, or None for a whole export."""
        return self.ws.ranges if self.ws.ranges and self.export_mode is not ExportMode.WHOLE else None

    def default_export_name(self, track_ids: list[str] | None = None) -> str:
        """Named after what the files hold: the ranges in them, or the one track of a whole export."""
        files = self.planned_files(track_ids)
        tracks = [t for t in self.ws.tracks if any(t.id in f.track_ids for f in files)]
        return export_name(tracks, self._export_ranges(), {rid for f in files for rid in f.range_ids})
