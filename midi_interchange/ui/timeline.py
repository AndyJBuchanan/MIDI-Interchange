"""Custom-painted multitrack timeline.

Everything is drawn in a single viewport paint pass: ruler, tempo row
(tempo/time signature), marker row (only while there are markers to show),
range strip, lanes, clips, notes, lyric
indicators and range overlays. Notes are drawn from a per-clip render cache
(float arrays sorted by start) with bisect-based culling, so cost scales with
what is visible, not with file size.

Interaction
  drag on empty space (ruler or lanes)     create a range
  drag a range edge (any row)              resize
  drag a range body in the range strip     move
  Alt/Option-drag a clip's left or right    trim that edge (never past the clip's original
  edge (cursor turns to ↔)                  start or end; snaps like a clip move, Shift
                                           bypasses; a clip too narrow for both edges
                                           can only be moved). Restore Full Clip is in
                                           the clip's right-click menu.
  Alt/Option-drag a clip                   move the clip, in time and across tracks
                                           (below the last track: onto a new track)
  Alt+Ctrl / Option-Cmd-drag a clip        copy the clip
  Cmd/Ctrl-click a clip                    split (Shift bypasses snap)
  Shift while dragging a clip              bypass snap on source track; keep original time
                                           on another/new track
  Shift while dragging a range             bypass snap
  (a plain drag on a range edge always moves the range edge; Option picks the clip edge)
  Cmd/Ctrl + wheel, pinch                  zoom around the cursor
  wheel / trackpad                         scroll (Shift+wheel = horizontal)
  M (pointer over a clip)                  mute / unmute that clip (also in its right-click menu)
  Delete / Backspace                       delete selected range
  double-click a range in the strip        edit its name/position
  drag a range's arrow (right of its       drag that range alone out as a MIDI file, from
  header)                                  bar 1; a plain click only selects the range
  click a range's track toggle             include/exclude that track in that range
                                           (the toggle sits at the range's inner left
                                           edge in each lane; right-click a range for
                                           the same choices when it is too narrow)
"""
from __future__ import annotations

import bisect
import math
import sys
from dataclasses import dataclass, replace
from fractions import Fraction

from PySide6.QtCore import QEvent, QPoint, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (QBrush, QColor, QCursor, QFont, QFontMetrics, QKeyEvent, QMouseEvent,
                           QNativeGestureEvent, QPainter, QPainterPath, QPen, QPixmap, QRegion, QWheelEvent)
from PySide6.QtWidgets import QApplication, QAbstractScrollArea, QMenu

from ..core import chords, controllers as ctlr
from ..core.document import Clip, Track
from ..core.events import HELD, TEXT_META, display_raw, display_text, is_held, pair_notes, split_lyric
from ..core.export_smf import clip_window, has_project_lyrics
from ..core.names import range_label
from ..core.timing import ZERO, quantize
from .controller import Controller
from . import theme

RULER_H = 22
INFO_H = 16
MARKER_H = 16         # the marker row, present only while markers are shown (see Timeline.header_h)
RANGE_H = 20
WORDS_MIN_LANE = 40   # lane heights from which words show, and words with their sounds below
SOUNDS_MIN_LANE = 68
LANE_PX_PER_NOTCH = 3    # Alt+wheel lane height change per wheel notch (was 6 per event)
EDGE_PX = 5
TOGGLE_PX = 13        # range track toggle: size, and gap from the range's left edge
TOGGLE_GAP = 6
DRAG_ARROW_CLEAR = 4  # least gap between a range's padlock and its drag-out arrow
CHORD_PITCHES = (35, 77)       # the lowest and highest rows of a block chord's lane: C1 to E4, and a row to spare
CHORD_NOTES_MIN = 16          # px under the names for the notes to show
MIN_PPB, MAX_PPB = 0.1, 1600.0   # 0.1: about 10,000 beats fit 1,000 px (long songs, end-to-end drops)


def clip_cursor(copy: bool = False) -> QCursor:
    """Outlined vector cursors, independent of platform font glyph coverage."""
    pix = QPixmap(32, 32)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    for color, width in ((Qt.white, 4), (Qt.black, 2)):
        p.setPen(QPen(color, width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        if copy:
            for x1, y1, x2, y2 in ((3, 13, 23, 13), (13, 3, 13, 23),
                                   (3, 13, 7, 9), (3, 13, 7, 17),
                                   (23, 13, 19, 9), (23, 13, 19, 17),
                                   (13, 3, 9, 7), (13, 3, 17, 7),
                                   (13, 23, 9, 19), (13, 23, 17, 19),
                                   (23, 27, 31, 27), (27, 23, 27, 31)):
                p.drawLine(x1, y1, x2, y2)
        else:
            p.drawEllipse(QRectF(2, 18, 8, 8))
            p.drawEllipse(QRectF(18, 18, 8, 8))
            p.drawLine(8, 20, 23, 3)
            p.drawLine(20, 20, 5, 3)
    p.end()
    return QCursor(pix, 13, 13)


@dataclass
class ClipRender:
    starts: list[float]
    notes: list[tuple[float, float, int, int]]  # start, end, pitch, velocity
    max_len: float
    pmin: int
    pmax: int
    texts: list[tuple[float, str, str]]          # time, meta type, text
    sounds: list[str]                            # the pronunciation of each text ("" for none)
    held: list[tuple[float, int]]                # later notes a word is held over: time, index of the text before
    trims: tuple = ()                            # the trims this was built for


def build_render(clip: Clip, project_lyrics: bool = False) -> ClipRender:
    """``project_lyrics``: the clip's lyrics hold their sounds in brackets (export_smf.has_project_lyrics)."""
    notes, _ = pair_notes(clip.events, clip.length)
    rows = [(float(n.start), float(n.end), n.pitch, n.velocity) for n in notes]
    lo, hi = clip_window(clip, clip.full_start, None)       # text outside the trims is not shown
    texts, sounds, held = [], [], []
    for e in clip.events:
        if e.msg.type in TEXT_META and e.time + clip.offset >= lo and (hi is None or e.time + clip.offset < hi):
            text, said = display_text(e.msg), ""
            if project_lyrics and e.msg.type == "lyrics":
                if is_held(e.msg.text):
                    held.append((float(e.time), len(texts) - 1))
                    continue
                text, said, _space = split_lyric(e.msg.text)
                text, said = display_raw(text), display_raw(said)
            texts.append((float(e.time), e.msg.type, text))
            sounds.append(said)
    pitches = [r[2] for r in rows]
    return ClipRender(
        starts=[r[0] for r in rows], notes=rows,
        max_len=max((r[1] - r[0] for r in rows), default=0.0),
        pmin=min(pitches, default=60), pmax=max(pitches, default=60), texts=texts, sounds=sounds, held=held,
        trims=(clip.trim_start, clip.trim_end))


def note_rows(area_top: float, area_h: float, pmin: int, pmax: int) -> tuple[float, float, float]:
    """Vertical layout of a lane's notes: (y of row pmax, row pitch, drawn note height).

    Note y = y_base + (pmax - pitch) * row. Rows always fit inside the area (a wide
    pitch range compresses rather than overflowing the lane); each note is still
    drawn at least 1.2 px tall so it stays visible.
    """
    span = pmax - pmin + 1
    row = min(area_h / span, 7.0)
    y_base = area_top + (area_h - row * span) / 2
    return y_base, row, max(row - (1 if row >= 4 else 0), 1.2)


# Controller strip: an extra strip under the normal lane
STRIP_SHARE = 0.30        # of the lane height
STRIP_MIN = 10            # px
STRIP_PAD_TOP = 1         # the divider between the notes and the strip
STRIP_PAD_BOTTOM = 3      # the clip box's bottom inset


@dataclass
class TrackLayout:
    """Vertical layout of one lane (positions relative to the lane's top when ``top`` is 0)."""
    note_top: float
    note_h: float
    key: str | None = None          # the controller this track shows (None: nothing)
    has_data: bool = False          # the track has that controller
    strip_top: float = 0.0          # the strip under the normal lane, when the row has one
    strip_h: float = 0.0            # its full height (the row is this much taller than the lane)
    overlay: bool = False           # the line is drawn over the notes

    @property
    def strip(self) -> bool:
        return self.strip_h > 0


def controller_polyline(times, values, shift: float, ppb: float, a: float, b: float, joined: bool,
                        x_end: float, width: float, y_of) -> list[tuple[float, float]]:
    """Screen points of one controller line over the visible span [a, b] (clip time).

    ``x = t * ppb + shift``. Only the points that matter are used (found with bisect), starting from the
    one before the span. Past one point per pixel, each pixel column is drawn as its min-max span, so
    the cost follows the view width, not the number of events. The line holds flat to ``x_end``.
    """
    n = len(times)
    if not n:
        return []
    i0 = max(bisect.bisect_right(times, a) - 1, 0)
    i1 = min(bisect.bisect_right(times, b) + (1 if joined else 0), n)
    if i1 <= i0:
        return []
    last_y = y_of(values[i1 - 1])
    if i1 - i0 > max(width, 1):
        pts: list[tuple[float, float]] = []
        col = None
        lo = hi = 0.0
        prev = None

        def flush():
            nonlocal prev
            first, second = (lo, hi) if prev is None or abs(prev - lo) <= abs(prev - hi) else (hi, lo)
            pts.append((col, first))
            pts.append((col + 0.5, second))
            prev = second
        for i in range(i0, i1):
            x = math.floor(times[i] * ppb + shift)
            y = y_of(values[i])
            if x != col:
                if col is not None:
                    flush()
                col, lo, hi = x, y, y
            else:
                lo, hi = min(lo, y), max(hi, y)
        flush()
        pts.append((max(x_end, pts[-1][0]), last_y))
        return pts
    pts = []
    prev_y = None
    for i in range(i0, i1):
        x = times[i] * ppb + shift
        y = y_of(values[i])
        if not joined and prev_y is not None:
            pts.append((x, prev_y))
        pts.append((x, y))
        prev_y = y
    pts.append((max(x_end, pts[-1][0]), last_y))
    return pts


class Timeline(QAbstractScrollArea):
    verticalOffsetChanged = Signal(int)
    laneHeightChanged = Signal(int)
    zoomChanged = Signal()
    hoverTextChanged = Signal(str)
    clipContextMenuRequested = Signal(str, str, QPoint)   # track id, clip id
    rangeEditRequested = Signal(str)
    rangeDragRequested = Signal(str)           # the arrow in a range's header was dragged (range id)
    externalDragMoved = Signal(QPointF, bool)  # viewport position, bypass snap
    headerHeightChanged = Signal(int)          # the marker row appeared or went
    headerMenuRequested = Signal(QPoint)       # right-click on the ruler or the tempo/marker rows
    rowsChanged = Signal()                     # the row offsets changed (the track panel lays out from this)

    def __init__(self, ctl: Controller, parent=None) -> None:
        super().__init__(parent)
        self.ctl = ctl
        self.ppb = 28.0          # pixels per quarter note
        self.lane_h = 68
        self._cache: dict[str, ClipRender] = {}
        self._chord_cache: dict[str, tuple] = {}   # clip id -> (events, stamp, spans, other text): chords_for
        self._line_cache: dict[str, tuple] = {}    # clip id -> (events, trims, {(key, merged): lines})
        self._drag: dict | None = None
        self._external_drag = False
        self._drag_reach: float | None = None
        self._drag_scroll_start: int | None = None
        self._hover_x: float | None = None
        self._pointer: QPointF | None = None
        self._pointer_mods = Qt.NoModifier
        self._split_preview: tuple[str, Fraction] | None = None
        self._scissors_cursor = clip_cursor()
        self._copy_cursor = clip_cursor(copy=True)
        self._press_pos: QPointF | None = None
        self._arrow_press: str | None = None     # range id: a drag-out arrow is held, not yet dragged
        self._drop_ind: tuple[int | None, Fraction, str] | None = None   # lane (None = new track), time, label
        self._show_markers = True      # Show Markers (the setting; the row also needs markers to show)
        self._marker_row = False       # whether the marker row is in the header right now
        self._row_offsets: list[int] = [0]       # prefix sums of the row heights (cached)
        self._rows_valid = False
        self._row_ids: list[str] = []
        self._frozen: dict[str, int] | None = None   # row heights by track id, held during a gesture

        self.setFocusPolicy(Qt.StrongFocus)
        self.viewport().setMouseTracking(True)
        self.viewport().setAttribute(Qt.WA_OpaquePaintEvent)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.horizontalScrollBar().valueChanged.connect(self._refresh_pointer)
        self.verticalScrollBar().valueChanged.connect(self._on_vscroll)

        self._autoscroll = QTimer(self)
        self._autoscroll.setInterval(30)
        self._autoscroll.timeout.connect(self._autoscroll_tick)

        self.font_small = QFont(self.font())
        self.font_small.setPointSizeF(max(self.font().pointSizeF() - 2.5, 8.0))
        self.font_ruler = QFont(self.font())
        self.font_ruler.setPointSizeF(max(self.font().pointSizeF() - 1.5, 9.0))

        ctl.tracksChanged.connect(self._rows_input_changed)      # first: later slots see fresh rows
        ctl.controllerViewChanged.connect(self._rows_input_changed)
        ctl.tracksChanged.connect(self._content_changed)
        ctl.rangesChanged.connect(self._content_changed)
        ctl.selectionChanged.connect(self.viewport().update)
        ctl.mirrorChanged.connect(self.viewport().update)
        ctl.trackMoved.connect(self.show_track)
        ctl.tempoChanged.connect(self._content_changed)

    # ------------------------------------------------------------------ header rows
    def header_markers(self) -> list[tuple[float, str, QColor]]:
        """Markers the header shows: those of the tracks the global mute/solo would export
        (`Workspace.global_tracks`), each in its track's colour, readable on the row. A chord
        track's names are in its own lane instead."""
        out = []
        for track in self.ctl.ws.global_tracks():
            if track.is_chords:
                continue
            color = theme.readable_on_info(QColor(track.color))
            for clip in track.clips:
                for t, kind, text in self.render_for(clip).texts:
                    if kind in ("marker", "cue_marker"):
                        out.append((t + float(clip.offset), text, color))
        return out

    def _marker_row_wanted(self) -> bool:
        return self._show_markers and bool(self.header_markers())

    def marker_row_shown(self) -> bool:
        return self._marker_row

    def marker_top(self) -> int:
        return RULER_H + INFO_H

    def range_top(self) -> int:
        return RULER_H + INFO_H + (MARKER_H if self._marker_row else 0)

    def header_h(self) -> int:
        return self.range_top() + RANGE_H

    def set_show_markers(self, on: bool) -> None:
        if on != self._show_markers:
            self._show_markers = on
            self._refresh_header()

    def _refresh_header(self) -> None:
        """Add or remove the marker row. It never changes during a drag; end_drag applies it."""
        if self._drag is not None or self._external_drag:
            return
        want = self._marker_row_wanted()
        if want != self._marker_row:
            self._marker_row = want
            self._update_scrollbars()
            self.viewport().update()
            self.headerHeightChanged.emit(self.header_h())

    # ------------------------------------------------------------------ geometry
    def x_of(self, t: float) -> float:
        return t * self.ppb - self.horizontalScrollBar().value()

    def t_of(self, x: float) -> float:
        return (x + self.horizontalScrollBar().value()) / self.ppb

    def time_at(self, x: float, bypass_snap: bool = False) -> Fraction:
        return self.ctl.snap_time(quantize(max(self.t_of(x), 0.0)), bypass_snap)

    # -- rows: one source of geometry. A row is the lane plus, in Lane mode, the controller strip.
    def strip_px(self) -> int:
        return max(STRIP_MIN, round(STRIP_SHARE * self.lane_h))

    def _live_has_strip(self, track: Track) -> bool:
        ctl = self.ctl
        key = ctl.shown_controller(track)
        return (key is not None and not ctl.controller_overlay
                and any(key in ctl.clip_controller_keys(c) for c in track.clips))

    def _live_heights(self) -> dict[str, int]:
        strip = self.strip_px()
        return {t.id: self.lane_h + (strip if self._live_has_strip(t) else 0) for t in self.ctl.ws.tracks}

    def _ensure_rows(self) -> list[int]:
        if not self._rows_valid or len(self._row_offsets) != len(self.ctl.ws.tracks) + 1:
            offs = [0]
            frozen = self._frozen
            if frozen is None:
                heights = self._live_heights()
                for t in self.ctl.ws.tracks:
                    offs.append(offs[-1] + heights[t.id])
            else:
                for t in self.ctl.ws.tracks:
                    offs.append(offs[-1] + frozen.get(t.id, self.lane_h))
            self._row_offsets = offs
            self._rows_valid = True
        return self._row_offsets

    def row_h(self, i: int) -> int:
        offs = self._ensure_rows()
        return offs[i + 1] - offs[i] if 0 <= i < len(offs) - 1 else self.lane_h

    def row_y(self, i: int) -> int:
        """Content y of a row's top, before scrolling. The row after the last is the total."""
        offs = self._ensure_rows()
        n = len(offs) - 1
        return offs[i] if i <= n else offs[n] + (i - n) * self.lane_h

    def content_rows_h(self) -> int:
        return self._ensure_rows()[-1]

    def has_strip(self, track: Track) -> bool:
        """Whether this track's row has a strip right now (frozen heights count during a gesture)."""
        if self._frozen is not None:
            return self._frozen.get(track.id, self.lane_h) > self.lane_h
        return self._live_has_strip(track)

    def _visible_rows(self, y0: float, y1: float) -> range:
        offs = self._ensure_rows()
        n = len(offs) - 1
        base = self.verticalScrollBar().value() - self.header_h()
        i0 = max(bisect.bisect_right(offs, y0 + base) - 1, 0)
        i1 = min(bisect.bisect_right(offs, y1 + base), n)
        return range(i0, i1)

    def _rows_input_changed(self) -> None:
        self._recalc_rows(anchor=True)
        self.viewport().update()

    def _recalc_rows(self, anchor: bool) -> None:
        """Rebuild the row offsets. When they changed, keep the track at the top of the view at the
        top (same pixel offset into it, clamped to its new height) unless `anchor` is False."""
        old_offs, old_ids = self._row_offsets, self._row_ids
        top_id = top_off = None
        vbar = self.verticalScrollBar()
        if anchor and self._rows_valid and old_ids:
            v = vbar.value()
            i = bisect.bisect_right(old_offs, v) - 1
            if 0 <= i < len(old_ids):
                top_id, top_off = old_ids[i], v - old_offs[i]
        self._rows_valid = False
        new_offs = self._ensure_rows()
        self._row_ids = [t.id for t in self.ctl.ws.tracks]
        if new_offs == old_offs and self._row_ids == old_ids:
            return
        self._update_scrollbars()
        if top_id is not None:
            j = next((k for k, tid in enumerate(self._row_ids) if tid == top_id), None)
            if j is not None:
                vbar.setValue(new_offs[j] + min(top_off, new_offs[j + 1] - new_offs[j] - 1))
        self.rowsChanged.emit()
        self.viewport().update()

    def show_track(self, track_id: str) -> None:
        """Scroll as little as needed to have the track's row in view."""
        i = next((i for i, t in enumerate(self.ctl.ws.tracks) if t.id == track_id), None)
        if i is None:
            return
        vbar, top = self.verticalScrollBar(), self.row_y(i)
        room = self.viewport().height() - self.header_h()
        if top < vbar.value() or self.row_h(i) > room:
            vbar.setValue(top)
        elif top + self.row_h(i) > vbar.value() + room:
            vbar.setValue(top + self.row_h(i) - room)

    def lane_top(self, i: int) -> int:
        return self.header_h() + self.row_y(i) - self.verticalScrollBar().value()

    def lane_at(self, y: float) -> int:
        if y < self.header_h():
            return -1
        offs = self._ensure_rows()
        i = bisect.bisect_right(offs, y - self.header_h() + self.verticalScrollBar().value()) - 1
        return i if 0 <= i < len(offs) - 1 else -1

    def total_beats(self) -> float:
        ws = self.ctl.ws
        end = float(ws.end)
        for r in ws.ranges:
            end = max(end, float(r.end))
        if self._drag_reach is not None:
            end = max(end, self._drag_reach)
        return max(end + 32.0, 128.0)

    def begin_drag(self, *, external: bool = False) -> None:
        self._set_split_preview(None)
        self._external_drag = external
        self._drag_reach = None
        self._drag_scroll_start = self.horizontalScrollBar().value()
        if self._frozen is None:
            self._frozen = self._live_heights()     # rows hold still under the pointer until the gesture ends

    def end_drag(self, *, cancel: bool = False) -> int | None:
        """Finish a drag; returns the scroll value from when it began (restored here if `cancel`)."""
        self._autoscroll.stop()
        scroll_start = self._drag_scroll_start
        self._external_drag = False
        self._drag_reach = None
        self._drag_scroll_start = None
        if self._frozen is not None:
            self._frozen = None
            self._recalc_rows(anchor=True)
        self._update_scrollbars()
        self._refresh_header()
        if cancel and scroll_start is not None:
            self.horizontalScrollBar().setValue(scroll_start)
        self.viewport().update()
        return scroll_start

    def update_external_drag(self, pos: QPointF, bypass: bool) -> None:
        if self._external_drag and self.viewport().rect().contains(pos.toPoint()):
            self._check_autoscroll(pos.x(), bypass)
        else:
            self._autoscroll.stop()

    def _update_scrollbars(self) -> None:
        vw, vh = self.viewport().width(), self.viewport().height()
        hbar, vbar = self.horizontalScrollBar(), self.verticalScrollBar()
        content_w = int(self.total_beats() * self.ppb)
        hbar.setRange(0, max(0, content_w - vw))
        hbar.setPageStep(vw)
        hbar.setSingleStep(max(int(self.ppb), 8))
        content_h = self.header_h() + self.content_rows_h() + 24
        vbar.setRange(0, max(0, content_h - vh))
        vbar.setPageStep(max(vh - self.header_h(), 1))
        vbar.setSingleStep(self.lane_h // 3)

    def resizeEvent(self, e) -> None:
        super().resizeEvent(e)
        self._update_scrollbars()

    def _on_vscroll(self, v: int) -> None:
        self.verticalOffsetChanged.emit(v)
        self._refresh_pointer()
        self.viewport().update()

    def _content_changed(self) -> None:
        live = {c.id for t in self.ctl.ws.tracks for c in t.clips}
        for cid in list(self._cache):
            if cid not in live:
                del self._cache[cid]
        for cid in [c for c in self._chord_cache if c not in live]:
            del self._chord_cache[cid]
        for cid in list(self._line_cache):
            if cid not in live:
                del self._line_cache[cid]
        self._refresh_header()
        self._update_scrollbars()
        self._refresh_pointer()
        self.viewport().update()

    def render_for(self, clip: Clip) -> ClipRender:
        r = self._cache.get(clip.id)
        if r is None or r.trims != (clip.trim_start, clip.trim_end):
            r = self._cache[clip.id] = build_render(clip, has_project_lyrics(self.ctl.ws, clip))
        return r

    def chords_for(self, clip: Clip) -> tuple[list[chords.Span], ClipRender]:
        """What a clip of a chord track plays, and its text that isn't a chord. Cached per clip."""
        stamp = (clip.trim_start, clip.trim_end, clip.length, clip.offset)
        entry = self._chord_cache.get(clip.id)
        if entry is None or entry[0] is not clip.events or entry[1] != stamp:
            other = replace(clip, events=[ev for ev in clip.events if chords.chord_in(ev.msg) is None])
            entry = self._chord_cache[clip.id] = (clip.events, stamp, chords.clip_spans(clip), build_render(other))
        return entry[2], entry[3]

    def controller_lines_for(self, track: Track, clip: Clip, key: str) -> list[ctlr.ControllerLine]:
        """The lines to draw for a clip: one per channel, or one merged line when the track
        has an export channel set (what the receiving DAW gets). Cached per clip."""
        merged = track.export_channel is not None
        stamp = (clip.trim_start, clip.trim_end, clip.length, clip.offset)
        entry = self._line_cache.get(clip.id)
        if entry is None or entry[0] is not clip.events or entry[1] != stamp:
            entry = self._line_cache[clip.id] = (clip.events, stamp, {})
        lines = entry[2].get((key, merged))
        if lines is None:
            lines = entry[2][(key, merged)] = ctlr.controller_lines(clip, key, merged)
        return lines

    def sounds_shown(self, track: Track) -> bool:
        """Whether this track's lane has a line of sounds, and so its words one line up."""
        return self.lane_h >= SOUNDS_MIN_LANE and track.id in self.ctl.tracks_with_sounds()

    def _words_y(self, lane_h: int) -> int:
        """The bottom of the words' line (from the lane's top) above a line of sounds."""
        return lane_h - 4 - QFontMetrics(self.font_small).height()

    def track_layout(self, track: Track, top: float = 0) -> TrackLayout:
        """The note area (always laid out from the normal lane height, so it is the same in Lane and
        Overlay) and, when the track's row has one, the strip under the lane."""
        lane_h = self.lane_h
        name_h = 13 if lane_h >= 44 else 0
        area_top = top + 3 + name_h
        area_h = lane_h - 7 - name_h - (8 if track.auxiliary or lane_h < 44 else 4)
        key = self.ctl.shown_controller(track)
        if self.sounds_shown(track):            # the notes end above the words and the sounds
            fm = QFontMetrics(self.font_small)
            area_h = min(area_h, top + self._words_y(lane_h) - 1 - fm.ascent() - area_top)
        lay = TrackLayout(area_top, area_h, key)
        if self.has_strip(track):
            lay.strip_h = self.strip_px()
            lay.strip_top = top + lane_h
        if key is None:
            return lay
        lay.has_data = key in self.ctl.track_controllers(track)
        lay.overlay = self.ctl.controller_overlay
        return lay

    # ------------------------------------------------------------------ zoom
    def set_zoom(self, ppb: float, anchor_x: float | None = None) -> None:
        ppb = min(max(ppb, MIN_PPB), MAX_PPB)
        if anchor_x is None:
            anchor_x = self.viewport().width() / 2
        t_anchor = self.t_of(anchor_x)
        self.ppb = ppb
        self._update_scrollbars()
        self.horizontalScrollBar().setValue(int(round(t_anchor * ppb - anchor_x)))
        self.viewport().update()
        self._refresh_pointer()
        self.zoomChanged.emit()

    def zoom_by(self, factor: float, anchor_x: float | None = None) -> None:
        self.set_zoom(self.ppb * factor, anchor_x)

    def zoom_to_fit(self) -> None:
        ws = self.ctl.ws
        end = max(float(ws.end), *(float(r.end) for r in ws.ranges), 16.0) if ws.ranges else max(float(ws.end), 16.0)
        avail = max(self.viewport().width() - 40, 100)
        self.set_zoom(avail / end, anchor_x=0)
        self.horizontalScrollBar().setValue(0)

    @property
    def gesture_active(self) -> bool:
        return self._drag is not None or self._external_drag

    def set_lane_height(self, h: int) -> None:
        h = min(max(h, 28), 220)
        if h != self.lane_h:
            self.lane_h = h
            self._recalc_rows(anchor=False)       # a lane height change keeps the scroll value
            self._update_scrollbars()
            self._refresh_pointer()
            self.laneHeightChanged.emit(h)
            self.viewport().update()

    def scroll_to_time(self, t: float) -> None:
        x = self.x_of(t)
        if x < 40 or x > self.viewport().width() - 40:
            self.horizontalScrollBar().setValue(int(t * self.ppb - self.viewport().width() / 3))

    # ------------------------------------------------------------------ painting
    def paintEvent(self, _e) -> None:
        p = QPainter(self.viewport())
        w, h = self.viewport().width(), self.viewport().height()
        p.fillRect(0, 0, w, h, theme.BG)
        ws = self.ctl.ws
        t0, t1 = max(self.t_of(0), 0.0), self.t_of(w)

        p.setClipRect(0, self.header_h(), w, h - self.header_h())
        self._paint_lanes_bg(p, w)
        self._paint_grid(p, t0, t1, self.header_h(), h)
        for i in self._visible_rows(self.header_h(), h):
            self._paint_track_regions(p, ws.tracks[i], self.lane_top(i), self.row_h(i), t0, t1, w)
        self._paint_range_overlays(p, self.header_h(), h)
        if self._split_preview is not None:
            cid, time = self._split_preview
            found = ws.find_clip(cid)
            if found is not None:
                i = ws.tracks.index(found[0])
                top = self.lane_top(i)
                x = self.x_of(float(time))
                p.setPen(QPen(theme.ACCENT, 1, Qt.DashLine))
                p.drawLine(QPointF(x, top + 2), QPointF(x, top + self.row_h(i) - 3))
        if self._drop_ind is not None:
            self._paint_drop_indicator(p, w, h)
        p.setClipping(False)

        self._paint_header(p, w, t0, t1)
        if self._drop_ind is not None:
            self._paint_drop_ruler(p)
        if not ws.tracks:
            p.setPen(theme.TEXT_DIM)
            f = QFont(self.font())
            f.setPointSizeF(self.font().pointSizeF() + 3)
            p.setFont(f)
            p.drawText(QRectF(0, self.header_h(), w, h - self.header_h()), Qt.AlignCenter,
                       "Drop MIDI files or clips here\nor use File ▸ Open ("
                       + ("⌘O" if sys.platform == "darwin" else "Ctrl+O") + ")")
        p.end()

    def _paint_lanes_bg(self, p: QPainter, w: int) -> None:
        for i in self._visible_rows(self.header_h(), self.viewport().height()):
            top, rh = self.lane_top(i), self.row_h(i)
            p.fillRect(0, top, w, rh, theme.LANE_A if i % 2 == 0 else theme.LANE_B)
            p.fillRect(0, top + rh - 1, w, 1, theme.LANE_SEP)

    def _grid_levels(self) -> tuple[int, Fraction | None]:
        """(bar label stride, subdivision step in quarters or None)."""
        bar_px = 4 * self.ppb
        stride = 1
        while bar_px * stride < 44:
            stride *= 2
        sub = None
        for step in (Fraction(1, 8), Fraction(1, 4), Fraction(1, 2)):
            if self.ppb * step >= 14:
                sub = step
                break
        return stride, sub

    def _paint_grid(self, p: QPainter, t0: float, t1: float, y0: int, y1: int) -> None:
        tm = self.ctl.ws.tempo_map
        stride, sub = self._grid_levels()
        start = Fraction(math.floor(t0)) - 8
        for idx, bs, be, ts in tm.bars(max(start, ZERO), Fraction(math.ceil(t1)) + 1):
            x = round(self.x_of(float(bs))) + 0.5
            strong = idx % stride == 0
            if strong or self.ppb * float(ts.bar_length) >= 6:
                p.setPen(QPen(theme.GRID_BAR if strong else theme.GRID_BEAT, 1))
                p.drawLine(QPointF(x, y0), QPointF(x, y1))
            beat_px = self.ppb * float(ts.beat_length)
            if beat_px >= 7:
                p.setPen(QPen(theme.GRID_BEAT, 1))
                b = bs + ts.beat_length
                while b < be:
                    xb = round(self.x_of(float(b))) + 0.5
                    p.drawLine(QPointF(xb, y0), QPointF(xb, y1))
                    b += ts.beat_length
            if sub is not None and sub < ts.beat_length:
                p.setPen(QPen(theme.GRID_SUB, 1))
                s = bs + sub
                while s < be:
                    if (s - bs) % ts.beat_length != 0:
                        xs = round(self.x_of(float(s))) + 0.5
                        p.drawLine(QPointF(xs, y0), QPointF(xs, y1))
                    s += sub

    def _paint_track_regions(self, p: QPainter, track: Track, top: int, rh: int, t0: float, t1: float,
                             w: int) -> None:
        """An off track is greyed except inside the ranges that include it: a
        range shows what it exports."""
        on = QRegion(0, top, w, rh) if track in self.ctl.ws.global_tracks() else QRegion()
        covered, included = QRegion(), QRegion()
        for r in self.ctl.ws.ranges:
            if not r.is_empty:
                x0, x1 = round(self.x_of(float(r.start))), round(self.x_of(float(r.end)))
                region = QRegion(x0, top, max(x1 - x0, 0), rh)
                covered += region
                if r.includes(track.id):
                    included += region
        on = (on - covered) + included
        off = QRegion(0, top, w, rh) - on
        for region, enabled in ((off, False), (on, True)):
            if region.isEmpty():
                continue
            p.save()
            p.setClipRegion(region, Qt.IntersectClip)
            self._paint_track(p, track, top, rh, t0, t1, w, enabled)
            p.restore()

    def _paint_track(self, p: QPainter, track: Track, top: int, rh: int, t0: float, t1: float, w: int,
                     enabled: bool) -> None:
        base = theme.track_color(track)
        if not enabled:
            base = QColor(theme.DISABLED)
        lane_h = self.lane_h
        name_h = 13 if lane_h >= 44 else 0
        pmin = min((self.render_for(c).pmin for c in track.clips), default=60)
        pmax = max((self.render_for(c).pmax for c in track.clips), default=60)
        pmin, pmax = pmin - 1, pmax + 1
        lay = self.track_layout(track, top)
        y_base, note_h, draw_h = note_rows(lay.note_top, lay.note_h, pmin, pmax)

        run_on = []                        # clips whose last text can run on over the next clip: drawn after them all
        for clip in track.clips:
            x0, x1 = self.x_of(float(clip.start)), self.x_of(float(clip.end))
            if x0 > w + 2:
                continue
            runs_on = not track.is_chords and self._runs_on(self.render_for(clip))
            if runs_on:
                run_on.append((clip, x1))
            if x1 < -2:                    # only a last text that runs on can still be in view
                continue
            cr = QRectF(x0, top + 2, max(x1 - x0, 3), rh - 5)       # the box runs down through the strip
            fill = QColor(theme.DISABLED if clip.muted else base)
            fill.setAlpha(46 if enabled else 28)
            border = QColor(base)
            border.setAlpha(150 if enabled else 70)
            p.setPen(QPen(border, 1))
            p.setBrush(fill)
            p.drawRoundedRect(cr, 3, 3)
            if name_h and cr.width() > 30:
                p.setFont(self.font_small)
                p.setPen(theme.TEXT if enabled else theme.TEXT_DIM)
                lx = max(cr.left(), 0) + 5
                fm = QFontMetrics(self.font_small)
                label = fm.elidedText(((clip.name or track.name) + (" [muted]" if clip.muted else "")), Qt.ElideRight, int(cr.right() - lx - 4))
                p.drawText(QPointF(lx, top + 2 + fm.ascent() + 1), label)

            render = self.render_for(clip)
            if track.is_chords:
                spans, render = self.chords_for(clip)
            off = float(clip.offset)
            p.save()
            p.setClipRect(cr.adjusted(1, 1, -1, -1), Qt.IntersectClip)          # notes never paint outside their clip
            if lay.strip:
                p.fillRect(QRectF(cr.left(), lay.strip_top, cr.width(), lay.strip_h), theme.CONTROLLER_STRIP)
                p.fillRect(QRectF(cr.left(), lay.strip_top, cr.width(), STRIP_PAD_TOP), theme.CONTROLLER_CENTRE)
            note_col = base.lighter(135) if enabled else base
            p.setPen(Qt.NoPen)
            a, b = t0 - off, t1 - off
            i = bisect.bisect_left(render.starts, a - render.max_len)
            notes = render.notes
            n = len(notes)
            ppb = self.ppb
            scroll = self.horizontalScrollBar().value()
            while i < n:
                s, e, pitch, vel = notes[i]
                if s > b:
                    break
                i += 1
                if e < a:
                    continue
                nx = (s + off) * ppb - scroll
                nw = max((e - s) * ppb - (1 if ppb > 30 else 0), 1.5)
                ny = y_base + (pmax - pitch) * note_h
                c = QColor(note_col)
                c.setAlpha(int(140 + vel * 115 / 127) if enabled else 110)
                p.fillRect(QRectF(nx, ny, nw, draw_h), c)
            if track.is_chords:
                self._paint_chords(p, track, spans, lay, QColor(theme.DISABLED if clip.muted else base), enabled, w)
            if lay.key is not None and (lay.strip or (lay.overlay and lay.has_data)):
                self._paint_controller(p, track, clip, lay, cr, base, enabled, t0, t1)
            p.restore()

            if render.texts or render.held:
                self._paint_texts(p, track, render, off, top, lane_h, t0, t1, x1, x1, enabled,
                                  part="but last" if runs_on else "all")
            if clip.muted:
                self._paint_mute_cross(p, cr, enabled)

        for clip, x1 in run_on:
            self._paint_texts(p, track, self.render_for(clip), float(clip.offset), top, lane_h, t0, t1, x1,
                              self._text_end(track, clip), enabled, part="last")

        if len(track.clips) > 1:
            for lo, hi in track.overlaps():
                x0, x1 = self.x_of(float(lo)), self.x_of(float(hi))
                if x1 < 0 or x0 > w:
                    continue
                p.fillRect(QRectF(x0, top + 2, max(x1 - x0, 2), rh - 5), theme.OVERLAP_FILL)
                p.fillRect(QRectF(x0, top + 2, max(x1 - x0, 2), 2), theme.OVERLAP_EDGE)

    def _paint_chords(self, p: QPainter, track: Track, spans: list[chords.Span], lay: TrackLayout, base: QColor,
                      enabled: bool, w: int) -> None:
        """A box for each chord, with its name. When block chords are exported the box is fainter, with
        the name in a band at its top and the notes under it. An X is dimmed, as it plays nothing. In a
        lane too low for both, the names win."""
        p.setFont(self.font_small)
        fm = QFontMetrics(self.font_small)
        name_h = fm.height()
        as_notes = track.chord_export != "markers" and lay.note_h >= name_h + CHORD_NOTES_MIN
        if as_notes:
            y_base, row, draw_h = note_rows(lay.note_top + name_h, lay.note_h - name_h, *CHORD_PITCHES)
        for span in spans:
            x0, x1 = self.x_of(float(span.start)), self.x_of(float(span.end))
            if x1 < 0:
                continue
            if x0 > w:
                break
            box = QRectF(x0 + 1, lay.note_top, max(x1 - x0 - 2, 1), lay.note_h)
            sounds = bool(span.chords)
            fill = QColor(base if sounds else theme.DISABLED)
            fill.setAlpha((120 if sounds else 50) if enabled else 40)
            p.setPen(Qt.NoPen)
            if as_notes:
                faint = QColor(fill)
                faint.setAlpha(fill.alpha() // 2)
                p.setBrush(faint)
                p.drawRoundedRect(box, 2, 2)
                p.setBrush(fill)
                p.drawRoundedRect(QRectF(box.left(), box.top(), box.width(), name_h), 2, 2)
                note = base.lighter(135) if enabled else QColor(base)
                note.setAlpha(230 if enabled else 110)
                inset = 1 if box.width() > 4 else 0
                for pitch in chords.voicing(span.chords):
                    p.fillRect(QRectF(box.left() + inset, y_base + (CHORD_PITCHES[1] - pitch) * row,
                                      box.width() - 2 * inset, draw_h), note)
            else:
                p.setBrush(fill)
                p.drawRoundedRect(box, 2, 2)
            left = max(box.left(), 0) + 4                               # a long chord's name stays in view
            name = fm.elidedText(span.label, Qt.ElideRight, int(box.right() - left - 1))
            if name and name != "…":
                p.setPen(theme.TEXT if enabled and sounds else theme.TEXT_DIM)
                y = lay.note_top + fm.ascent() + (0 if as_notes else (lay.note_h - name_h) / 2)
                p.drawText(QPointF(left, y), name)
        p.setPen(Qt.NoPen)

    def _paint_controller(self, p: QPainter, track: Track, clip: Clip, lay: TrackLayout, cr: QRectF,
                          base: QColor, enabled: bool, t0: float, t1: float) -> None:
        """One clip's controller line(s): a lane strip or an overlay, steps or joined. Drawn only:
        nothing here reads or changes interaction. The caller has clipped painting to the clip."""
        lines = self.controller_lines_for(track, clip, lay.key)
        if not lines:
            return
        strip = lay.strip
        if strip:
            top = lay.strip_top + STRIP_PAD_TOP
            height = lay.strip_h - STRIP_PAD_TOP - STRIP_PAD_BOTTOM
        else:
            top, height = lay.note_top, lay.note_h
        bottom = top + height
        y_of = lambda v: bottom - v * height
        if lay.key == ctlr.PITCH_BEND:
            p.fillRect(QRectF(cr.left(), round(top + height / 2), cr.width(), 1), theme.CONTROLLER_CENTRE)
        off = float(clip.offset)
        shift = off * self.ppb - self.horizontalScrollBar().value()
        x_end = self.x_of(float(clip.end))
        line_col = QColor(base.lighter(150) if enabled else base)
        joined = self.ctl.controller_joined
        width = self.viewport().width()
        for line in lines:
            times, values = line.series
            pts = controller_polyline(times, values, shift, self.ppb, t0 - off, t1 - off, joined,
                                      x_end, width, y_of)
            if len(pts) < 2:
                continue
            path = QPainterPath(QPointF(*pts[0]))
            for pt in pts[1:]:
                path.lineTo(QPointF(*pt))
            if strip:
                fill = QPainterPath(path)
                fill.lineTo(pts[-1][0], bottom)
                fill.lineTo(pts[0][0], bottom)
                fill.closeSubpath()
                shade = QColor(line_col)
                shade.setAlpha(46 if enabled else 28)
                p.fillPath(fill, shade)
            else:
                p.setPen(QPen(theme.CONTROLLER_EDGE, 3, Qt.SolidLine, Qt.FlatCap, Qt.RoundJoin))
                p.setBrush(Qt.NoBrush)
                p.drawPath(path)
            p.setPen(QPen(line_col, 1.2, Qt.SolidLine, Qt.FlatCap, Qt.RoundJoin))
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)

    def _paint_drop_ruler(self, p: QPainter) -> None:
        """Keep the drop time visible even when the destination lane is off screen."""
        x = round(self.x_of(float(self._drop_ind[1]))) + 0.5
        p.setPen(QPen(theme.ACCENT, 2))
        p.drawLine(QPointF(x, 0), QPointF(x, RULER_H))
        marker = QPainterPath(QPointF(x - 5, 1))
        marker.lineTo(x + 5, 1)
        marker.lineTo(x, 7)
        marker.closeSubpath()
        p.fillPath(marker, theme.ACCENT)

    def _paint_drop_indicator(self, p: QPainter, w: int, h: int) -> None:
        lane, t, label = self._drop_ind
        x = round(self.x_of(float(t))) + 0.5
        n = len(self.ctl.ws.tracks)
        if lane is None:
            top = self.lane_top(n)                       # a new track is the normal height
            box = QRectF(max(x, 0), top + 2, max(w - x, 0), self.lane_h - 5)
            p.setPen(QPen(theme.ACCENT, 1, Qt.DashLine))
            p.setBrush(theme.DROP_NEW_FILL)
            p.drawRect(box)
            y0, y1 = top, top + self.lane_h
        else:
            top = self.lane_top(lane)
            rh = self.row_h(lane)
            p.fillRect(QRectF(0, top, w, rh), theme.DROP_LANE_FILL)
            y0, y1 = top, top + rh
        p.setPen(QPen(theme.ACCENT, 2))
        p.drawLine(QPointF(x, y0), QPointF(x, y1))
        p.setFont(self.font_small)
        fm = QFontMetrics(self.font_small)
        tw = fm.horizontalAdvance(label) + 10
        lx = min(max(x + 4, 2), w - tw - 2)
        ly = max(y0 + 2, self.header_h() + 2)
        p.fillRect(QRectF(lx, ly, tw, fm.height() + 4), theme.DROP_LABEL_BG)
        p.setPen(theme.ACCENT)
        p.drawText(QPointF(lx + 5, ly + 2 + fm.ascent()), label)

    # ------------------------------------------------------------------ drop targeting
    def drop_target(self, pos: QPointF, bypass_snap: bool = False) -> tuple[int | None, Fraction]:
        """(lane index or None for 'new tracks', snapped time) for a point in the viewport."""
        t = self.time_at(pos.x(), bypass_snap)
        return (self.lane_at(pos.y()) if pos.y() >= self.header_h() else -1), t

    def set_drop_indicator(self, ind: tuple[int | None, Fraction, str] | None) -> None:
        if ind != self._drop_ind:
            self._drop_ind = ind
            self.viewport().update()

    @staticmethod
    def _runs_on(render: ClipRender) -> bool:
        """Whether a clip's last text may run on past its edge, over what follows. A marker's may, as a
        marker clip ends on its last marker."""
        return bool(render.texts) and render.texts[-1][1] in ("marker", "cue_marker")

    def _text_end(self, track: Track, clip: Clip) -> float:
        """Where the last text of a clip that ``_runs_on`` has to stop: at the first text of any other clip
        on the track. Of two last markers at one position, only the later clip's has room."""
        at = self.render_for(clip).texts[-1][0] + float(clip.offset)
        near = 1e-6                                     # beats: the same position, whatever the rounding
        end, after = math.inf, False
        for other in track.clips:
            if other is clip:
                after = True
                continue
            render, off = self.render_for(other), float(other.offset)
            for i in range(bisect.bisect_left(render.texts, at - off - near, key=lambda text: text[0]), len(render.texts)):
                t = render.texts[i][0] + off
                if t > at + near or after or i + 1 < len(render.texts) or not self._runs_on(render):
                    end = min(end, t)
                    break
        return self.x_of(end)

    def _paint_texts(self, p, track: Track, render: ClipRender, off: float, top: int, lane_h: int,
                     t0: float, t1: float, x_end: float, text_end: float, enabled: bool, part: str = "all") -> None:
        """Words along the bottom of the lane, with their sounds on a line below where the track shows
        any. Each is cut short at the next one, or at the clip's edge (``x_end``), but for the last,
        which stops at ``text_end``. A hyphen marks each later note a word is held over, where the
        word and its sounds leave it clear. ``part``: "all", or the "last" text and all "but last" on
        their own, for a clip that ``_runs_on``."""
        fm = QFontMetrics(self.font_small)
        p.setFont(self.font_small)
        sounds_y = top + lane_h - 4
        y = top + self._words_y(lane_h) if self.sounds_shown(track) else sounds_y
        texts = render.texts
        tick_col = QColor(theme.LYRIC if enabled else theme.TEXT_DIM)
        sounds_col = QColor(theme.LYRIC_SOUNDS if enabled else theme.TEXT_FAINT)

        def place(k: int) -> tuple[float, float, str, str]:
            """Where text ``k`` starts and ends, and its words and sounds as drawn ("" for neither)."""
            x = self.x_of(texts[k][0] + off)
            if k + 1 < len(texts):
                nxt = self.x_of(texts[k + 1][0] + off)
                room = min(nxt, x_end) - x - 4
            else:
                nxt = text_end
                room = nxt - x - 4
            if room <= 14 or lane_h < WORDS_MIN_LANE:
                return x, nxt, "", ""               # nothing fits before the next one, a hyphen included
            width = int(min(room, 200))
            word = fm.elidedText(texts[k][2].strip(), Qt.ElideRight, width)
            said = fm.elidedText(render.sounds[k], Qt.ElideRight, width) if y != sounds_y else ""
            return x, x + 3 + max(fm.horizontalAdvance(word), fm.horizontalAdvance(said)), word, said

        for k, (t, _kind, _text) in enumerate(texts):
            if part != "all" and (part == "last") != (k + 1 == len(texts)):
                continue
            ta = t + off
            if ta > t1:
                continue
            if ta < t0 - 50 / self.ppb:             # off to the left, unless it runs past its clip into view
                if part != "last" or place(k)[1] <= 0:
                    continue
            x, _end, word, said = place(k)
            p.setPen(QPen(tick_col, 1))
            p.drawLine(QPointF(x + 0.5, y - 5), QPointF(x + 0.5, y))
            if word:
                p.drawText(QPointF(x + 3, y - 1), word)
            if said:
                p.setPen(sounds_col)
                p.drawText(QPointF(x + 3, sounds_y - 1), said)

        if lane_h < WORDS_MIN_LANE or part == "last":
            return
        p.setPen(QPen(tick_col, 1))
        hyphen, clear, after = fm.horizontalAdvance(HELD), float("-inf"), None
        for t, k in render.held:
            ta = t + off
            if ta > t1:
                break
            if ta < t0 - 50 / self.ppb:
                continue
            if k != after:                          # ``clear``: where the word before it, or the last hyphen, ends
                after, clear = k, place(k)[1] if k >= 0 else float("-inf")
            x = self.x_of(ta) + 3
            stop = min(self.x_of(texts[k + 1][0] + off) if k + 1 < len(texts) else x_end, x_end)
            if x >= clear + 2 and x + hyphen <= stop - 1:
                p.drawText(QPointF(x, y - 1), HELD)
                clear = x + hyphen

    def _paint_range_overlays(self, p: QPainter, y0: int, y1: int) -> None:
        sel = self.ctl.selected_range_id
        for r in self.ctl.ws.ranges:
            x0, x1 = self.x_of(float(r.start)), self.x_of(float(r.end))
            if x1 < 0 or x0 > self.viewport().width():
                continue
            selected = r.id == sel
            p.fillRect(QRectF(x0, y0, x1 - x0, y1 - y0), theme.RANGE_FILL_SEL if selected else theme.RANGE_FILL)
            p.setPen(QPen(theme.ACCENT if selected else theme.RANGE_EDGE, 1))
            p.drawLine(QPointF(round(x0) + 0.5, y0), QPointF(round(x0) + 0.5, y1))
            p.drawLine(QPointF(round(x1) - 0.5, y0), QPointF(round(x1) - 0.5, y1))
        # per-range track toggles; the selected range is drawn last (on top)
        for r in sorted(self.ctl.ws.ranges, key=lambda r: r.id == sel):
            self._paint_range_toggles(p, r, r.id == sel, y0, y1)

    @staticmethod
    def _paint_mute_cross(p: QPainter, cr: QRectF, enabled: bool) -> None:
        """Thin diagonal crosses over a muted clip: one X per clip-height of
        width, so a long clip reads as muted wherever it is scrolled to."""
        h = cr.height()
        col = QColor(theme.TEXT_DIM)
        col.setAlpha(150 if enabled else 80)
        p.save()
        p.setClipRect(cr.adjusted(1, 1, -1, -1), Qt.IntersectClip)
        p.setPen(QPen(col, 1))
        n = max(1, int(cr.width() // max(h * 1.5, 24)))
        cell = cr.width() / n
        for i in range(n):
            x = cr.left() + i * cell
            w = min(cell, h * 1.5)
            x += (cell - w) / 2
            p.drawLine(QPointF(x, cr.top()), QPointF(x + w, cr.bottom()))
            p.drawLine(QPointF(x, cr.bottom()), QPointF(x + w, cr.top()))
        p.restore()

    def _paint_range_toggles(self, p: QPainter, r, selected: bool, y0: int, y1: int) -> None:
        x0, x1 = self.x_of(float(r.start)), self.x_of(float(r.end))
        if x1 < 0 or x0 > self.viewport().width():
            return
        hatch = QBrush(theme.EXCLUDED_HATCH, Qt.BDiagPattern)
        accent = QColor((theme.ACCENT if selected else theme.RANGE_TOGGLE) if r.track_locked else theme.DISABLED)
        for i in self._visible_rows(y0, y1):
            track = self.ctl.ws.tracks[i]
            top = self.lane_top(i)
            on = r.includes(track.id)
            if not on:
                lane = QRectF(round(x0) + 1, top, max(round(x1) - round(x0) - 2, 0), self.row_h(i) - 1)
                p.fillRect(lane, theme.EXCLUDED_FILL)
                p.fillRect(lane, hatch)
            tr = self.toggle_rect(r, i)
            if tr is None:
                continue
            p.setRenderHint(QPainter.Antialiasing, True)
            p.setPen(QPen(accent, 1.5))
            p.setBrush(accent if on else theme.BG)
            p.drawRoundedRect(tr.adjusted(0.5, 0.5, -0.5, -0.5), 3, 3)
            if on:
                tick = QPainterPath(QPointF(tr.left() + 3, tr.center().y() + 0.5))
                tick.lineTo(tr.left() + 5.5, tr.bottom() - 3.5)
                tick.lineTo(tr.right() - 3, tr.top() + 3.5)
                p.setPen(QPen(theme.BG, 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                p.setBrush(Qt.NoBrush)
                p.drawPath(tick)
            p.setRenderHint(QPainter.Antialiasing, False)

    def _paint_header(self, p: QPainter, w: int, t0: float, t1: float) -> None:
        ws = self.ctl.ws
        tm = ws.tempo_map
        mirror = self.ctl.mirroring
        p.fillRect(0, 0, w, RULER_H, theme.RULER_BG_MIRROR if mirror else theme.RULER_BG)
        p.fillRect(0, RULER_H, w, self.range_top() - RULER_H, theme.INFO_BG_MIRROR if mirror else theme.INFO_BG)
        p.fillRect(0, self.range_top(), w, RANGE_H, theme.RANGE_STRIP_BG)
        p.fillRect(0, self.header_h() - 1, w, 1, theme.LANE_SEP)

        # bar numbers and beat ticks
        stride, _ = self._grid_levels()
        p.setFont(self.font_ruler)
        fm = QFontMetrics(self.font_ruler)
        start = Fraction(math.floor(t0)) - 8
        for idx, bs, be, ts in tm.bars(max(start, ZERO), Fraction(math.ceil(t1)) + 1):
            x = round(self.x_of(float(bs))) + 0.5
            if idx % stride == 0:
                p.setPen(QPen(theme.TEXT_DIM, 1))
                p.drawLine(QPointF(x, RULER_H - 9), QPointF(x, RULER_H))
                p.setPen(theme.TEXT)
                p.drawText(QPointF(x + 3, fm.ascent() + 2), str(idx + 1))
            beat_px = self.ppb * float(ts.beat_length)
            if beat_px >= 9 and stride == 1:
                b = bs + ts.beat_length
                k = 2
                while b < be:
                    xb = round(self.x_of(float(b))) + 0.5
                    p.setPen(QPen(theme.TEXT_FAINT, 1))
                    p.drawLine(QPointF(xb, RULER_H - 4), QPointF(xb, RULER_H))
                    if beat_px >= 46:
                        p.setPen(theme.TEXT_DIM)
                        p.drawText(QPointF(xb + 3, fm.ascent() + 2), f"{idx + 1}.{k}")
                    b += ts.beat_length
                    k += 1

        # tempo row: time signature, and the tempo just after it
        p.setFont(self.font_small)
        fs = QFontMetrics(self.font_small)
        iy = RULER_H + fs.ascent() + 2
        for c in tm.effective_timesigs():
            x = self.x_of(float(c.time))
            if -60 < x < w:
                p.setPen(theme.TS_COL)
                p.drawText(QPointF(x + 3, iy), f"{c.numerator}/{c.denominator}")
        for c in tm.effective_tempos():
            x = self.x_of(float(c.time))
            if -60 < x < w:
                p.setPen(theme.TEMPO_COL)
                p.drawText(QPointF(x + 30, iy), f"♩{c.bpm:.4g}")

        # marker row
        if self._marker_row:
            mt = self.marker_top()
            my = mt + fs.ascent() + 2
            for t, text, color in self.header_markers():
                x = self.x_of(t)
                if -100 < x < w:
                    p.setPen(QPen(color, 1))
                    p.drawLine(QPointF(x + 0.5, mt), QPointF(x + 0.5, mt + MARKER_H))
                    p.drawText(QPointF(x + 4, my), fs.elidedText(text, Qt.ElideRight, 120))

        # range strip
        sel = self.ctl.selected_range_id
        for i, r in enumerate(ws.ranges):
            x0, x1 = self.x_of(float(r.start)), self.x_of(float(r.end))
            if x1 < 0 or x0 > w:
                continue
            selected = r.id == sel
            rect = QRectF(x0, self.range_top() + 2, max(x1 - x0, 2), RANGE_H - 4)
            p.setPen(QPen(theme.ACCENT if selected else theme.RANGE_EDGE, 1))
            p.setBrush(theme.RANGE_BODY_SEL if selected else theme.RANGE_BODY)
            p.drawRoundedRect(rect, 3, 3)
            label = range_label(r.name, i)
            label += f"   {tm.format_bbt(r.start)} – {tm.format_bbt(r.end)}"
            p.setPen(theme.TEXT if selected else theme.TEXT_DIM)
            lock = self.lock_rect(r)
            if lock is not None:
                p.setPen(QPen(theme.ACCENT if r.track_locked else theme.TEXT_DIM, 1.5))
                p.setBrush(Qt.NoBrush)
                p.drawRoundedRect(lock.adjusted(2, 6, -2, 0), 1, 1)
                shackle = lock.adjusted(4, 0, -4, -6)
                if not r.track_locked:
                    shackle.translate(3, 0)
                p.drawArc(shackle, 0, 180 * 16)
            arrow = self.drag_rect(r)
            if arrow is not None:
                col = (theme.DISABLED if not self.ctl.range_has_export(r.id)
                       else theme.TEXT if selected else theme.TEXT_DIM)
                self._paint_drag_arrow(p, arrow, col)
            vis_left = max(rect.left(), 0) + 24
            avail = int((rect.right() - 5 if arrow is None else arrow.left() - 3) - vis_left)
            if avail > 12:
                p.drawText(QPointF(vis_left, self.range_top() + 2 + (RANGE_H - 4 + fs.ascent() - fs.descent()) / 2),
                           fs.elidedText(label, Qt.ElideRight, avail))
            # edge handles
            p.setPen(Qt.NoPen)
            p.setBrush(theme.ACCENT if selected else theme.RANGE_EDGE)
            p.drawRect(QRectF(x0, self.range_top() + 2, 3, RANGE_H - 4))
            p.drawRect(QRectF(x1 - 3, self.range_top() + 2, 3, RANGE_H - 4))

        if self._hover_x is not None and self._drag is None:
            p.setPen(QPen(theme.HOVER_LINE, 1))
            p.drawLine(QPointF(self._hover_x + 0.5, 0), QPointF(self._hover_x + 0.5, self.header_h()))

    @staticmethod
    def _paint_drag_arrow(p: QPainter, rect: QRectF, color: QColor) -> None:
        """The drag-out arrow, the shape on the Drag MIDI out tile: an arrow into a top-left corner.
        Drawn as lines, so it does not depend on the platform's glyphs."""
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(color, 1.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)
        x, y = rect.left(), rect.top()
        for x1, y1, x2, y2 in ((2, 2, 11, 2), (2, 2, 2, 11),                   # the corner
                               (11, 11, 5, 5), (5, 5, 10, 5), (5, 5, 5, 10)):  # the arrow
            p.drawLine(QPointF(x + x1, y + y1), QPointF(x + x2, y + y2))
        p.restore()

    def drag_rect(self, r) -> QRectF | None:
        """Where a range's drag-out arrow sits: at the right of the visible part of its header, inside
        the edge handle and clear of the edge's grab zone. None when the visible part is too narrow to
        hold both the padlock and the arrow."""
        x0, x1 = self.x_of(float(r.start)), self.x_of(float(r.end))
        left, right = max(x0, 0.0), min(x1, float(self.viewport().width()))
        if right - left < 2 * (TOGGLE_GAP + TOGGLE_PX) + DRAG_ARROW_CLEAR:
            return None
        return QRectF(round(right) - TOGGLE_GAP - TOGGLE_PX, self.range_top() + 3, TOGGLE_PX, TOGGLE_PX)

    def lock_rect(self, r) -> QRectF | None:
        x0, x1 = self.x_of(float(r.start)), self.x_of(float(r.end))
        if x1 - x0 < TOGGLE_GAP + TOGGLE_PX + 4:
            return None
        return QRectF(round(x0) + TOGGLE_GAP, self.range_top() + 3, TOGGLE_PX, TOGGLE_PX)

    def toggle_rect(self, r, lane: int) -> QRectF | None:
        """Where a range's include toggle sits in a lane, or None when the range
        (or lane) is too small to hold it."""
        x0, x1 = self.x_of(float(r.start)), self.x_of(float(r.end))
        if x1 - x0 < TOGGLE_GAP + TOGGLE_PX + 4 or self.lane_h < TOGGLE_PX + 6:
            return None
        return QRectF(round(x0) + TOGGLE_GAP, self.lane_top(lane) + 4, TOGGLE_PX, TOGGLE_PX)

    # ------------------------------------------------------------------ hit testing
    def _clip_edge_hit(self, pos: QPointF) -> tuple | None:
        """("clip_edge", track id, clip id, "start"|"end") when `pos` is within the grab
        zone of a clip's edge. A clip narrower than two grab zones has none (it can only be moved)."""
        i = self.lane_at(pos.y())
        if i < 0:
            return None
        track = self.ctl.ws.tracks[i]
        best = None
        for clip in track.clips:
            x0, x1 = self.x_of(float(clip.start)), self.x_of(float(clip.end))
            if x1 - x0 <= 2 * EDGE_PX:
                continue
            for edge, x in (("start", x0), ("end", x1)):
                d = abs(x - pos.x())
                if d <= EDGE_PX and (best is None or d < best[0]):
                    best = (d, track.id, clip.id, edge)
        return None if best is None else ("clip_edge", *best[1:])

    def _lane_hit(self, pos: QPointF) -> tuple:
        i = self.lane_at(pos.y())
        if i < 0:
            return ("empty",)
        track = self.ctl.ws.tracks[i]
        time = self.t_of(pos.x())
        for clip in track.clips:
            if float(clip.start) <= time < float(clip.end):
                return ("clip", track.id, clip.id)
        return ("lane", track.id)

    def _hit(self, pos: QPointF, mods=Qt.NoModifier) -> tuple:
        """What is under `pos`. Option/Alt held prefers a clip's edge (trim) over a range edge."""
        x, y = pos.x(), pos.y()
        action = self._clip_action(mods)
        if y >= self.header_h() and action is not None:
            ce = self._clip_edge_hit(pos) if action in ("move", "copy") else None
            if ce is not None:
                return ("clip", ce[1], ce[2]) if action == "copy" else ce
            hit = self._lane_hit(pos)
            if hit[0] == "clip":
                return hit
        ranges = sorted(self.ctl.ws.ranges, key=lambda r: r.id != self.ctl.selected_range_id)
        for r in ranges:
            lock = self.lock_rect(r)
            if lock is not None and lock.contains(pos):
                return ("lock", r.id)
            arrow = self.drag_rect(r)
            if arrow is not None and arrow.contains(pos):
                return ("dragout", r.id)
        if y >= self.header_h():
            i = self.lane_at(y)
            if i >= 0:
                for r in ranges:
                    tr = self.toggle_rect(r, i)
                    if tr is not None and tr.adjusted(-2, -2, 2, 2).contains(pos):
                        return ("toggle", r.id, self.ctl.ws.tracks[i].id)
        best = None
        for r in ranges:
            for edge, t in (("start", r.start), ("end", r.end)):
                d = abs(self.x_of(float(t)) - x)
                if d <= EDGE_PX and (best is None or d < best[0]):
                    best = (d, r.id, edge)
        if best is not None and y >= RULER_H:
            return ("edge", best[1], best[2])
        if self.range_top() <= y < self.header_h():
            for r in ranges:
                if self.x_of(float(r.start)) <= x <= self.x_of(float(r.end)):
                    return ("body", r.id)
            return ("strip",)
        if y >= self.header_h():
            return self._lane_hit(pos)
        return ("empty",)

    def _range_at_x(self, x: float) -> str | None:
        t = self.t_of(x)
        for r in reversed(self.ctl.ws.ranges):
            if float(r.start) <= t < float(r.end):
                return r.id
        return None

    # ------------------------------------------------------------------ mouse
    def mousePressEvent(self, e: QMouseEvent) -> None:
        self.setFocus()
        pos = e.position()
        hit = self._hit(pos, e.modifiers())
        if e.button() == Qt.RightButton:
            self._context_menu(hit, e)
            return
        if e.button() != Qt.LeftButton:
            return
        bypass = bool(e.modifiers() & Qt.ShiftModifier)
        self._pointer = pos
        self._pointer_mods = e.modifiers()
        self._set_split_preview(None)
        self._arrow_press = None
        if hit[0] == "clip" and self._clip_action(e.modifiers()) == "split":
            self.ctl.split_clip(hit[2], quantize(self.t_of(pos.x())), bypass)
            return
        self._press_pos = pos
        if hit[0] == "lock":
            r = self.ctl.ws.range(hit[1])
            self.ctl.set_range_locked(r.id, not r.track_locked)
        elif hit[0] == "toggle":
            self._flip_toggle(hit)
        elif hit[0] == "dragout":                # no gesture: nothing moves, and there is no undo step
            self.ctl.select_range(hit[1])
            self._arrow_press = hit[1]
            return
        elif hit[0] == "edge":
            self.ctl.checkpoint()
            self.ctl.select_range(hit[1])
            self._drag = {"kind": "resize", "rid": hit[1], "edge": hit[2]}
        elif hit[0] == "body":
            r = self.ctl.ws.range(hit[1])
            self.ctl.select_range(hit[1])
            self._drag = {"kind": "move", "rid": hit[1], "grab": self.time_at(pos.x(), True) - r.start,
                          "checkpointed": False}
            self.viewport().setCursor(Qt.ClosedHandCursor)
        elif hit[0] == "clip_edge":
            self.ctl.checkpoint()
            self._drag = {"kind": "trim", "cid": hit[2], "edge": hit[3]}
        elif hit[0] == "clip" and self._clip_action(e.modifiers()) in ("move", "copy"):
            track = self.ctl.ws.track(hit[1])
            clip = next(c for c in track.clips if c.id == hit[2])
            self._drag = {"kind": "clip", "cid": hit[2], "orig_off": clip.start, "origin": track.copy(),
                          "copy": self._clip_action(e.modifiers()) == "copy",
                          "grab": quantize(self.t_of(pos.x())) - clip.start, "checkpointed": False}
            self.viewport().setCursor(self._copy_cursor if self._drag["copy"] else Qt.SizeAllCursor)
        else:
            self._drag = {"kind": "create", "anchor": self.time_at(pos.x(), bypass), "rid": None}
        if self._drag is not None:
            self.ctl.clip_drag_active = self._clip_dragged()
            self.begin_drag()

    def _clip_dragged(self) -> bool:
        """Whether a clip or its edge is held. M, Delete, Undo and Redo wait until it is let go."""
        return self._drag is not None and self._drag["kind"] in ("clip", "trim")

    def mouseMoveEvent(self, e: QMouseEvent) -> None:
        pos = e.position()
        bypass = bool(e.modifiers() & Qt.ShiftModifier)
        self._pointer = pos
        self._pointer_mods = e.modifiers()
        self._hover_x = pos.x()
        t_hover = self.time_at(pos.x(), True)
        tm = self.ctl.ws.tempo_map
        self.hoverTextChanged.emit(f"{tm.format_bbt(t_hover)}   ({tm.seconds_at(t_hover):.2f} s)")
        if self._arrow_press is not None:
            if e.buttons() & Qt.LeftButton:
                if (pos - self._press_pos).manhattanLength() >= QApplication.startDragDistance():
                    self._drag_range_out()
                return
            self._arrow_press = None             # the release never arrived
        d = self._drag
        if d is None:
            self._update_cursor(pos, e.modifiers())
            self.viewport().update(0, 0, self.viewport().width(), self.header_h())
            return
        self._check_autoscroll(pos.x(), bypass)
        self._drag_to(pos.x(), bypass, pos.y())

    def _drag_range_out(self) -> None:
        """Hand the held arrow's range to the native drag. The press state is cleared first: the drag
        takes over the mouse, and the release may never reach the timeline."""
        rid = self._arrow_press
        self._arrow_press = self._press_pos = None
        self._pointer = self._hover_x = None
        self.viewport().update()
        self.rangeDragRequested.emit(rid)

    def _drag_to(self, x: float, bypass: bool, y: float | None = None) -> None:
        d = self._drag
        if d is None:
            return
        if d["kind"] == "clip":
            self._drag_clip(x, y, bypass)
            return
        if d["kind"] == "trim":
            self.ctl.trim_clip_live(d["cid"], d["edge"], quantize(max(self.t_of(x), 0.0)), bypass)
            return
        t = self.time_at(x, bypass)
        if d["kind"] == "create":
            if d["rid"] is None:
                if self._press_pos is None or abs(x - self._press_pos.x()) < 4:
                    return
                self.ctl.checkpoint()
                d["rid"] = self.ctl.add_range(d["anchor"], d["anchor"]).id
            a = d["anchor"]
            self.ctl.update_range(d["rid"], start=min(a, t), end=max(a, t))
        elif d["kind"] == "resize":
            r = self.ctl.ws.range(d["rid"])
            if r is None:
                return
            if d["edge"] == "start":
                if t > r.end:
                    d["edge"] = "end"
                    self.ctl.update_range(r.id, start=r.end, end=t)
                else:
                    self.ctl.update_range(r.id, start=t)
            else:
                if t < r.start:
                    d["edge"] = "start"
                    self.ctl.update_range(r.id, start=t, end=r.start)
                else:
                    self.ctl.update_range(r.id, end=t)
        elif d["kind"] == "move":
            r = self.ctl.ws.range(d["rid"])
            if r is None:
                return
            raw = self.time_at(x, True) - d["grab"]
            new_start = max(self.ctl.snap_time(max(raw, ZERO), bypass), ZERO)
            if new_start != r.start:
                if not d["checkpointed"]:
                    self.ctl.checkpoint()
                    d["checkpointed"] = True
                self.ctl.update_range(r.id, start=new_start, end=new_start + r.length)

    def _drag_clip(self, x: float, y: float | None, shift: bool) -> None:
        """Shift bypasses snap on the source track and locks time on other tracks. Over a lane that can't
        hold the clip, it stays on its source track. Whether it overlaps is asked on release."""
        d = self._drag
        ws = self.ctl.ws
        found = ws.find_clip(d["cid"])
        if found is None:
            return
        cur_track, clip = found
        dest_id: str | None = cur_track.id
        to_new = False
        if y is not None and y >= self.header_h():
            lane = self.lane_at(y)
            if lane >= 0:
                dest_id = ws.tracks[lane].id
            elif y >= self.lane_top(len(ws.tracks)):
                # below the last lane: a new track, unless the clip already sits alone on the
                # last one (a new track there would look identical once the old one is removed)
                last = ws.tracks[-1] if ws.tracks else None
                pending_copy = d["copy"] and not d["checkpointed"]   # the copy isn't made yet
                to_new = not (last is cur_track and len(cur_track.clips) == 1 and not pending_copy)
                dest_id = None if to_new else cur_track.id
        if dest_id is not None and (dest := ws.track(dest_id)) is not None:
            problem = ws.kind_problem(cur_track, dest)
            if problem:
                dest_id = d["origin"].id
            if problem and d.get("told") != dest.id:
                self.ctl.message.emit(problem)
            d["told"] = dest.id if problem else None
        if shift and (to_new or dest_id != d["origin"].id):
            new_off = d["orig_off"]
        else:
            raw = quantize(max(self.t_of(x), 0.0)) - d["grab"]
            new_off = max(self.ctl.snap_time(max(raw, ZERO), shift), ZERO)
        if new_off == clip.start and dest_id == cur_track.id and not to_new:
            return
        if not d["checkpointed"]:
            self.ctl.begin_clip_gesture()
            d["checkpointed"] = True
            if d["copy"]:
                dup = self.ctl.duplicate_clip(d["cid"], offset=clip.start, checkpoint=False)
                if dup is None:
                    return
                d["cid"] = dup
        if to_new:
            ws.new_track_for_clip(d["cid"], like=d["origin"])
            self.ctl.move_clip_live(d["cid"], new_off)
            self.ctl.tracksChanged.emit()
        else:
            self.ctl.move_clip_live(d["cid"], new_off, dest_id)

    def mouseReleaseEvent(self, e: QMouseEvent) -> None:
        rid, self._arrow_press = self._arrow_press, None
        if rid is not None:                      # a click on the arrow, never dragged
            r = self.ctl.ws.range(rid)
            if r is not None:
                label = range_label(r.name, self.ctl.ws.ranges.index(r))
                self.ctl.message.emit(f"Drag the arrow to drag {label} out as MIDI")
        d = self._drag
        self._drag = None
        self.ctl.clip_drag_active = False
        self.end_drag()
        if d is None:
            return
        if d["kind"] == "clip" and d["checkpointed"]:
            self.ctl.end_clip_gesture(d["cid"])
        if d["kind"] == "create":
            if d["rid"] is None:
                rid = self._range_at_x(e.position().x()) if e.position().y() >= RULER_H else None
                self.ctl.select_range(rid)
            else:
                r = self.ctl.ws.range(d["rid"])
                if r is not None and r.is_empty:
                    self.ctl.delete_range(r.id, checkpoint=False)
        self._update_cursor(e.position(), e.modifiers())
        self.viewport().update()

    def _flip_toggle(self, hit: tuple) -> None:
        _kind, rid, tid = hit
        r = self.ctl.ws.range(rid)
        if r is not None and r.track_locked:
            self.ctl.select_range(rid)
            self.ctl.set_range_track_included(rid, tid, not r.includes(tid))
        self.viewport().update()

    def mouseDoubleClickEvent(self, e: QMouseEvent) -> None:
        if self._clip_action(e.modifiers()) is not None:
            self.mousePressEvent(e)
            return
        hit = self._hit(e.position())
        if hit[0] == "lock":
            r = self.ctl.ws.range(hit[1])
            self.ctl.set_range_locked(r.id, not r.track_locked)
        elif hit[0] == "toggle":          # a quick second click is another click, not "edit range"
            self._flip_toggle(hit)
        elif hit[0] == "dragout":         # likewise: a second press, which may go on to drag
            self.mousePressEvent(e)
        elif hit[0] in ("body", "edge"):
            self.ctl.select_range(hit[1])
            self.rangeEditRequested.emit(hit[1])
        elif hit[0] in ("lane", "clip") and e.position().y() >= self.header_h():
            rid = self._range_at_x(e.position().x())
            if rid:
                self.ctl.select_range(rid)
                self.rangeEditRequested.emit(rid)

    def leaveEvent(self, _e) -> None:
        self._pointer = None
        self._set_split_preview(None)
        self._hover_x = None
        self.viewport().update(0, 0, self.viewport().width(), self.header_h())

    def _clip_action(self, mods) -> str | None:
        """The clip gesture a modifier selects. None while mirroring: clips are read-only."""
        if self.ctl.mirroring:
            return None
        if mods & Qt.AltModifier:
            return "copy" if mods & Qt.ControlModifier else "move"
        return "split" if mods & Qt.ControlModifier else None

    def _set_split_preview(self, preview) -> None:
        if preview != self._split_preview:
            self._split_preview = preview
            self.viewport().update()

    def _refresh_pointer(self, *_args) -> None:
        if self._pointer is not None and self._drag is None and not self._external_drag:
            self._update_cursor(self._pointer, self._pointer_mods)
        self.viewport().update()

    def showEvent(self, e) -> None:
        # The application-wide filter (live modifier keys, window deactivation) runs only while the
        # timeline is shown. A closed window must not leave one behind: every event passes through
        # every installed filter, so they pile up (a test suite that opens many windows crawled).
        QApplication.instance().installEventFilter(self)
        super().showEvent(e)

    def hideEvent(self, e) -> None:
        QApplication.instance().removeEventFilter(self)
        super().hideEvent(e)

    def eventFilter(self, obj, e) -> bool:
        if e.type() in (QEvent.KeyPress, QEvent.KeyRelease) and self._pointer is not None:
            mods = e.modifiers()
            # Modifier-key events can report the pre-transition state. Qt normalizes
            # both Key_Control and ControlModifier to Command on macOS.
            modifier = {Qt.Key_Control: Qt.ControlModifier, Qt.Key_Alt: Qt.AltModifier,
                        Qt.Key_Shift: Qt.ShiftModifier, Qt.Key_Meta: Qt.MetaModifier}.get(e.key())
            if modifier is not None:
                mods = mods | modifier if e.type() == QEvent.KeyPress else mods & ~modifier
            self._pointer_mods = mods
            self._refresh_pointer()
        elif e.type() == QEvent.WindowDeactivate and obj is self.window():
            self._pointer = None
            self._set_split_preview(None)
            self.viewport().unsetCursor()
        return super().eventFilter(obj, e)

    def _update_cursor(self, pos: QPointF, mods) -> None:
        hit = self._hit(pos, mods)
        vp = self.viewport()
        tip = ""
        preview = None
        action = self._clip_action(mods)
        if hit[0] == "clip" and action == "split":
            vp.setCursor(self._scissors_cursor)
            time = self.ctl.split_position(hit[2], quantize(self.t_of(pos.x())),
                                           bool(mods & Qt.ShiftModifier))
            if time is not None:
                preview = (hit[2], time)
        elif hit[0] == "clip" and action == "copy":
            vp.setCursor(self._copy_cursor)
        elif hit[0] == "lock":
            vp.setCursor(Qt.PointingHandCursor)
            r = self.ctl.ws.range(hit[1])
            tip = "Unlock: follow global mute/solo" if r.track_locked else "Lock: edit range tracks independently"
        elif hit[0] == "dragout":
            vp.setCursor(Qt.OpenHandCursor)
            tip = ("Drag this range out as MIDI" if self.ctl.range_has_export(hit[1])
                   else "Nothing to drag out: this range includes no tracks"
                   if not self.ctl.range_export_tracks(hit[1])
                   else "Nothing to drag out: the tracks in this range have nothing in it")
        elif hit[0] == "toggle":
            r, t = self.ctl.ws.range(hit[1]), self.ctl.ws.track(hit[2])
            vp.setCursor(Qt.PointingHandCursor if r and r.track_locked else Qt.ArrowCursor)
            if r is not None and t is not None:
                label = range_label(r.name, self.ctl.ws.ranges.index(r))
                tip = (f"“{t.name}” is {'included in' if r.includes(t.id) else 'excluded from'} {label}"
                       + (f" — click to {'exclude' if r.includes(t.id) else 'include'}"
                          if r.track_locked else " — lock the range to edit tracks"))
        elif hit[0] in ("edge", "clip_edge"):
            vp.setCursor(Qt.SizeHorCursor)
        elif hit[0] == "body":
            vp.setCursor(Qt.OpenHandCursor)
        elif hit[0] == "clip" and action == "move":
            vp.setCursor(Qt.SizeAllCursor)
        else:
            vp.setCursor(Qt.IBeamCursor)
        self._set_split_preview(preview)
        if vp.toolTip() != tip:
            vp.setToolTip(tip)

    def _may_scroll(self, x: float, bypass: bool) -> bool:
        """Auto-scroll direction check: a trim drag scrolls only while its edge can still
        move that way. Other drags always may."""
        d = self._drag
        if d is None or d["kind"] != "trim":
            return True
        w = self.viewport().width()
        direction = -1 if x < 20 else 1 if x > w - 20 else 0
        return direction != 0 and self.ctl.trim_can_move(d["cid"], d["edge"], direction, bypass)

    def _check_autoscroll(self, x: float, bypass: bool = False) -> None:
        w = self.viewport().width()
        if (x < 20 or x > w - 20) and self._may_scroll(x, bypass):
            if not self._autoscroll.isActive():
                self._autoscroll.start()
        else:
            self._autoscroll.stop()

    def _autoscroll_tick(self) -> None:
        from PySide6.QtWidgets import QApplication
        pt = self.viewport().mapFromGlobal(QCursor.pos())
        self._autoscroll_step(pt.x(), pt.y(), bool(QApplication.keyboardModifiers() & Qt.ShiftModifier))

    def _autoscroll_step(self, x: float, y: float, bypass: bool) -> None:
        if self._drag is None and not self._external_drag:
            self._autoscroll.stop()
            return
        w = self.viewport().width()
        if self._external_drag and not self.viewport().rect().contains(QPoint(int(x), int(y))):
            self._autoscroll.stop()
            return
        hbar = self.horizontalScrollBar()
        if not (x < 20 or x > w - 20) or not self._may_scroll(x, bypass):
            self._autoscroll.stop()
            return
        if x < 20:
            hbar.setValue(hbar.value() - max(4, int(20 - x)))
        else:
            step = max(4, int(x - (w - 20)))
            # Make room before scrolling, including when the view already fills
            # the normal timeline (e.g. an empty workspace zoomed right out).
            reach = (hbar.value() + w + step) / self.ppb
            self._drag_reach = max(self._drag_reach or 0.0, reach)
            self._update_scrollbars()
            hbar.setValue(hbar.value() + step)
        x = min(max(x, 0), w)
        if self._external_drag:
            self.externalDragMoved.emit(QPointF(x, y), bypass)
        else:
            self._drag_to(x, bypass, y)

    def _context_menu(self, hit: tuple, e: QMouseEvent) -> None:
        gp = e.globalPosition().toPoint()
        if e.position().y() < self.range_top():
            self.headerMenuRequested.emit(gp)
        elif hit[0] in ("body", "edge", "toggle", "lock", "dragout"):
            self.ctl.select_range(hit[1])
            self.range_menu(hit[1]).exec(gp)
        elif hit[0] == "clip":
            self.clipContextMenuRequested.emit(hit[1], hit[2], gp)

    def range_menu(self, rid: str) -> QMenu:
        """Range context menu: edit/delete, and which tracks this range exports."""
        ctl = self.ctl
        r = ctl.ws.range(rid)
        m = QMenu(self)
        m.addAction("Edit Range…", lambda: self.rangeEditRequested.emit(rid))
        m.addAction("Delete Range", lambda: ctl.delete_range(rid))
        if r is None or not ctl.ws.tracks:
            return m
        m.addSeparator()
        m.addAction("Include All Tracks", lambda: ctl.set_range_tracks(rid, True))
        m.addAction("Exclude All Tracks", lambda: ctl.set_range_tracks(rid, False))
        m.addAction("Unlock", lambda: ctl.set_range_tracks(rid, None))
        return m

    # ------------------------------------------------------------------ wheel / keys / gestures
    def wheelEvent(self, e: QWheelEvent) -> None:
        mods = e.modifiers()
        pd, ad = e.pixelDelta(), e.angleDelta()
        if mods & Qt.ControlModifier:  # Cmd on macOS
            dy = ad.y() if ad.y() else pd.y() * 2
            self.zoom_by(1.0015 ** dy, e.position().x())
            e.accept()
            return
        if mods & Qt.AltModifier:
            # 3 px per mouse-wheel notch (120 units); trackpad deltas accumulate
            # the same way, so a flick no longer jumps many steps.
            self._lane_acc = getattr(self, "_lane_acc", 0.0) + (ad.y() or ad.x()) * LANE_PX_PER_NOTCH / 120
            step = int(self._lane_acc)
            if step:
                self._lane_acc -= step
                self.set_lane_height(self.lane_h + step)
            e.accept()
            return
        if not pd.isNull():
            dx, dy = pd.x(), pd.y()
        else:
            dx, dy = ad.x() / 2, ad.y() / 2
        if mods & Qt.ShiftModifier and dx == 0:
            dx, dy = dy, 0
        hbar, vbar = self.horizontalScrollBar(), self.verticalScrollBar()
        hbar.setValue(int(hbar.value() - dx))
        vbar.setValue(int(vbar.value() - dy))
        e.accept()

    def viewportEvent(self, e: QEvent) -> bool:
        if e.type() == QEvent.NativeGesture:
            ge: QNativeGestureEvent = e  # type: ignore[assignment]
            if ge.gestureType() == Qt.ZoomNativeGesture:
                self.zoom_by(1.0 + ge.value(), ge.position().x())
                return True
            if ge.gestureType() == Qt.SmartZoomNativeGesture:
                self.zoom_to_fit()
                return True
        return super().viewportEvent(e)

    def keyPressEvent(self, e: QKeyEvent) -> None:
        if self._clip_dragged() and e.key() in (Qt.Key_M, Qt.Key_Delete, Qt.Key_Backspace):
            return
        if e.key() == Qt.Key_M and not e.modifiers() & ~Qt.KeypadModifier:
            if self.ctl.mirroring:
                return                  # M mutes a clip: read-only while mirroring
            hit = self._lane_hit(self._pointer) if self._pointer is not None else ("empty",)
            if hit[0] == "clip":
                self.ctl.toggle_clip_mute(hit[2])
        elif e.key() in (Qt.Key_Delete, Qt.Key_Backspace):
            self.ctl.delete_range()
        elif e.key() == Qt.Key_Escape:
            self.ctl.select_range(None)
        elif e.key() == Qt.Key_Tab and self.ctl.ws.ranges:
            ids = [r.id for r in self.ctl.ws.ranges]
            cur = ids.index(self.ctl.selected_range_id) if self.ctl.selected_range_id in ids else -1
            nxt = ids[(cur + 1) % len(ids)]
            self.ctl.select_range(nxt)
            self.scroll_to_time(float(self.ctl.ws.range(nxt).start))
        else:
            super().keyPressEvent(e)

    def focusNextPrevChild(self, _next: bool) -> bool:
        return False  # keep Tab for range cycling
