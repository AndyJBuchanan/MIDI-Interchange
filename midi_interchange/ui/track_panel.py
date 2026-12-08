"""Left track panel: one header per timeline lane, vertically locked to the timeline."""
from __future__ import annotations

import bisect
import sys

from PySide6.QtCore import QPoint, QRect, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QGuiApplication, QMouseEvent, QPainter, QPen, QWheelEvent
from PySide6.QtWidgets import (QColorDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMenu, QWidgetAction,
                               QSizePolicy, QToolButton, QVBoxLayout, QWidget)

from ..core import controllers as ctlr
from ..core.document import TRACK_COLORS, Track
from . import theme
from .controller import Controller
from .timeline import Timeline


CONTROL_SIZE = 22
CONTROL_GAP = 4
BOX_W, BOX_H = 34, 16           # the track's controller box, under the delete button
BOX_MIN_LANE = 45               # the box is hidden in lanes shorter than this


def channel_text_color(color: QColor) -> str:
    """Choose whichever of black/white has the higher WCAG contrast ratio."""
    def linear(v):
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    luminance = sum(w * linear(v) for w, v in zip(
        (0.2126, 0.7152, 0.0722), (color.redF(), color.greenF(), color.blueF())))
    return "#000000" if luminance > 0.179 else "#ffffff"


class _Grip(QLabel):
    pressed = Signal(QPoint)
    moved = Signal(QPoint)
    released = Signal(QPoint)

    def __init__(self, parent=None) -> None:
        super().__init__("⋮⋮", parent)
        self.setCursor(Qt.OpenHandCursor)
        self.setToolTip("Drag to reorder")
        self.setStyleSheet(f"color: {theme.TEXT_FAINT.name()};")
        self.setFixedWidth(12)

    def mousePressEvent(self, e: QMouseEvent) -> None:
        if e.button() == Qt.LeftButton:
            self.setCursor(Qt.ClosedHandCursor)
            self.pressed.emit(e.globalPosition().toPoint())

    def mouseMoveEvent(self, e: QMouseEvent) -> None:
        if e.buttons() & Qt.LeftButton:
            self.moved.emit(e.globalPosition().toPoint())

    def mouseReleaseEvent(self, e: QMouseEvent) -> None:
        self.setCursor(Qt.OpenHandCursor)
        self.released.emit(e.globalPosition().toPoint())


class _ColourBox(QToolButton):
    """The colour box: three small dots along its foot show that it opens the track's menu."""
    dots = QColor("#000000")

    def paintEvent(self, e) -> None:
        super().paintEvent(e)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(self.dots)
        cx, y = self.width() / 2, self.height() - 4.5
        for dx in (-4, 0, 4):
            p.drawEllipse(QPoint(round(cx + dx), round(y)), 1, 1)


class TrackHeader(QFrame):

    def __init__(self, ctl: Controller, track_id: str, parent=None) -> None:
        super().__init__(parent)
        self.ctl = ctl
        self.track_id = track_id
        self.setAutoFillBackground(False)

        self.grip = _Grip(self)
        self.color_btn = _ColourBox(self)
        self.color_btn.setFixedSize(CONTROL_SIZE, CONTROL_SIZE)
        self.color_btn.setToolTip("Track menu")
        self.fill_actions = None        # set by the window: fills a menu with the track's actions
        self.color_btn.clicked.connect(self._show_color_menu)
        self.mute_btn = QToolButton(self)
        self.solo_btn = QToolButton(self)
        for button, label, tip in ((self.mute_btn, "M", "Mute; Alt/Option-click: set all mutes"),
                                   (self.solo_btn, "S", "Solo; Alt/Option-click: exclusive solo")):
            button.setText(label)
            button.setCheckable(True)
            button.setFixedSize(CONTROL_SIZE, CONTROL_SIZE)
            button.setToolTip(tip)
        self.mute_btn.clicked.connect(self._mute_clicked)
        self.solo_btn.clicked.connect(lambda: ctl.toggle_solo(track_id,
            bool(QGuiApplication.keyboardModifiers() & Qt.AltModifier)))
        self.name_edit = QLineEdit(self)
        self.name_edit.setFrame(False)
        self.name_edit.setAcceptDrops(False)
        self.name_edit.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.name_edit.setStyleSheet("QLineEdit { background: transparent; font-weight: 600; }"
                                     "QLineEdit:focus { background: #1b1c1f; }")
        self.name_edit.editingFinished.connect(self._commit_name)
        self.remove_btn = QToolButton(self)
        self.remove_btn.setText("✕")
        self.remove_btn.setAutoRaise(True)
        self.remove_btn.setToolTip("Remove track from workspace")
        self.remove_btn.clicked.connect(lambda: ctl.remove_track(track_id))
        self.info = QLabel(self)
        self.info.setStyleSheet(f"color: {theme.TEXT_DIM.name()};")
        f = self.info.font()
        f.setPointSizeF(max(f.pointSizeF() - 2, 8))
        self.info.setFont(f)

        self.ctl_box = QToolButton(self)
        self.ctl_box.setFixedSize(BOX_W, BOX_H)
        self.ctl_box.clicked.connect(self._show_controller_menu)
        self.info_row = QHBoxLayout()
        self.info_row.setContentsMargins(0, 0, 0, 0)
        self.info_row.setSpacing(CONTROL_GAP)
        self.role_tag = QLabel("CHORDS", self)           # chord tracks: a cue that doesn't rely on colour
        self.role_tag.setStyleSheet(f"QLabel {{ color: #1b1c1f; background: {theme.CHORD.name()}; border-radius: 3px;"
                                    f" padding: 0 3px; font-size: 9px; font-weight: 700; }}")
        self.role_tag.setToolTip("Chord track: exports as its text events or as block chords (set in the track menu: click the colour box)")
        self.role_tag.hide()
        self.info_row.addWidget(self.role_tag, 0, Qt.AlignLeft | Qt.AlignTop)
        self.info_row.addWidget(self.info, 1)
        self.info_row.addWidget(self.ctl_box, 0, Qt.AlignRight | Qt.AlignTop)

        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(CONTROL_GAP)
        row.addWidget(self.grip)
        row.addWidget(self.color_btn)
        ms = QHBoxLayout()
        ms.setContentsMargins(0, 0, 0, 0)
        ms.setSpacing(0)
        ms.addWidget(self.mute_btn)
        ms.addWidget(self.solo_btn)
        row.addLayout(ms)
        row.addWidget(self.name_edit, 1)
        row.addWidget(self.remove_btn)
        col = QVBoxLayout(self)
        col.setContentsMargins(6, 4, 4, 4)
        col.setSpacing(1)
        col.addLayout(row)
        col.addLayout(self.info_row)
        col.addStretch(1)

    def refresh(self, track: Track, source_desc: str, source_label: str) -> None:
        if not self.name_edit.hasFocus() and self.name_edit.text() != track.name:
            self.name_edit.setText(track.name)
            self.name_edit.setCursorPosition(0)
        self.mute_btn.setChecked(track.muted)
        self.solo_btn.setChecked(track.soloed)
        # Mirroring: an outline on the M/S block marks a setting that differs from what the file last saved.
        differs = self.ctl.ms_differs(track.id)
        outline = f"QToolButton {{ border: 2px solid {theme.MIRROR.name()}; border-radius: 3px; }}" if differs else ""
        self.mute_btn.setStyleSheet(
            outline + f"QToolButton:checked {{ background: {(theme.DISABLED if track.soloed else theme.ACCENT).name()}; }}")
        self.solo_btn.setStyleSheet(outline + f"QToolButton:checked {{ background: {theme.SOLO.name()}; }}")
        note = self.ctl.ms_note(track.id) if differs else ""
        self.mute_btn.setToolTip(("Mute; Alt/Option-click: set all mutes" + ("\n" + note if note else "")))
        self.solo_btn.setToolTip(("Solo; Alt/Option-click: exclusive solo" + ("\n" + note if note else "")))
        self.color_btn.setText("" if track.export_channel is None else str(track.export_channel))
        channel_label = "Original channels" if track.export_channel is None else f"Export MIDI channel {track.export_channel}"
        self.color_btn.setToolTip(f"Track menu: colour, export MIDI channel and track actions\n{channel_label}")
        color = theme.track_color(track)            # a chord track is always the chord violet
        foreground = channel_text_color(QColor(color))
        self.color_btn.dots = QColor(foreground)
        self.color_btn.setStyleSheet(f"QToolButton {{ color: {foreground}; background: {color}; border: 1px solid #111;"
                                     f" border-radius: 3px; }}")
        self.role_tag.setVisible(track.is_chords)
        if track.is_chords:
            self.color_btn.setToolTip(f"Track menu (a chord track's colour is fixed)\nExport MIDI channel (block chords): {channel_label}")
        chans = ",".join(str(c + 1) for c in track.channels)
        kind = "meta" if track.auxiliary else (f"ch {chans}" if chans else "")
        text = " · ".join(x for x in (source_label, kind) if x)
        self._refresh_controller_box(track)
        room = BOX_W + CONTROL_GAP if self.ctl_box.isVisibleTo(self) else 0
        self.info.setText(self.info.fontMetrics().elidedText(text, Qt.ElideMiddle, max(self.width() - 20 - room, 40)))
        self.info.setToolTip(source_desc + (f"\nOriginal track name: {track.original_name}" if track.original_name else ""))
        self.name_edit.setEnabled(True)
        self._apply_mirror_state()
        self.name_edit.setStyleSheet(
            "QLineEdit { background: transparent; font-weight: 600; color: %s; }"
            "QLineEdit:focus { background: #1b1c1f; }" % (theme.TEXT.name() if track in self.ctl.ws.global_tracks() else theme.TEXT_DIM.name()))

    def _apply_mirror_state(self) -> None:
        """While mirroring the header is read-only: no rename, remove, reorder or colour/channel choice.
        Mute and solo stay, and so does the controller box: it is a display choice that changes no source
        state, and carry_over keeps it across re-imports. The colour box stays too: its menu then holds
        only the actions that stay allowed."""
        editable = not self.ctl.mirroring
        self.name_edit.setReadOnly(not editable)
        for w in (self.remove_btn, self.grip):
            w.setEnabled(editable)
        self.color_btn.setEnabled(True)
        self.ctl_box.setEnabled(True)

    def resizeEvent(self, e) -> None:
        super().resizeEvent(e)
        self.ctl_box.setVisible(self.height() >= BOX_MIN_LANE)     # where the info line is already clipped

    # -- controller box ------------------------------------------------------------
    def _refresh_controller_box(self, track: Track) -> None:
        """The box shows the controller this track displays. Red only when the track overrides the view."""
        shown = self.ctl.shown_controller(track)
        overridden = track.controller is not None
        view = self.ctl.controller_show
        self.ctl_box.setText("–" if track.controller == "none" else "" if shown is None else ctlr.short_label(shown))
        if overridden:
            self.ctl_box.setStyleSheet(
                f"QToolButton {{ background: {theme.SOLO.name()}; color: #1b1c1f; border: 1px solid {theme.SOLO.name()};"
                f" border-radius: 3px; padding: 0; font-size: 10px; font-weight: 600; }}")
        else:
            has = shown is not None and shown in self.ctl.track_controllers(track)
            color = theme.TEXT_DIM if (has or shown is None) else theme.TEXT_FAINT    # dimmed: follows, but has none
            self.ctl_box.setStyleSheet(
                f"QToolButton {{ color: {color.name()}; border: 1px solid {theme.TEXT_FAINT.name()};"
                f" border-radius: 3px; padding: 0; font-size: 10px; }}")
        if track.controller is None:
            state = f"follows view ({ctlr.label(view) if view else 'Off'})"
        elif track.controller == "none":
            state = "none (this track; click to change)"
        else:
            state = f"{ctlr.label(track.controller)} (this track; click to change)"
        self.ctl_box.setToolTip(f"Controller: {state}")

    def _build_controller_menu(self) -> QMenu:
        menu = QMenu(self)
        track = self.ctl.ws.track(self.track_id)
        if track is None:
            return menu
        view = self.ctl.controller_show
        choices = [(f"Follow view ({ctlr.label(view) if view else 'Off'})", None), ("None", "none")]
        for i, (text, value) in enumerate(choices):
            action = menu.addAction(text)
            action.setCheckable(True)
            action.setChecked(track.controller == value)
            action.triggered.connect(lambda _checked=False, v=value: self.ctl.set_track_controller(self.track_id, v))
        menu.addSeparator()
        for key in self.ctl.track_controllers(track):
            action = menu.addAction(ctlr.label(key))
            action.setCheckable(True)
            action.setChecked(track.controller == key)
            action.triggered.connect(lambda _checked=False, v=key: self.ctl.set_track_controller(self.track_id, v))
        return menu

    def _show_controller_menu(self) -> None:
        previous = getattr(self, "_controller_menu", None)
        if previous is not None:
            previous.deleteLater()
        self._controller_menu = self._build_controller_menu()
        self._controller_menu.popup(self.ctl_box.mapToGlobal(QPoint(0, self.ctl_box.height())))

    def _mute_clicked(self) -> None:
        track = self.ctl.ws.track(self.track_id)
        if track:
            self.ctl.set_mute(track.id, True if track.soloed else not track.muted,
                             bool(QGuiApplication.keyboardModifiers() & Qt.AltModifier))

    def _commit_name(self) -> None:
        self.ctl.rename_track(self.track_id, self.name_edit.text())
        t = self.ctl.ws.track(self.track_id)
        if t:
            self.name_edit.setText(t.name)
        self.name_edit.clearFocus()

    def _build_color_menu(self) -> QMenu:
        menu = QMenu(self)
        track = self.ctl.ws.track(self.track_id)
        if track is None:
            return menu
        if self.ctl.mirroring:                       # colour and channel are fixed: only the allowed actions
            if self.fill_actions is not None:
                self.fill_actions(menu, self.track_id)
            return menu
        if not track.is_chords:                      # a chord track's colour is fixed; its channel is not
            palette = QWidget(menu)
            grid = QGridLayout(palette)
            grid.setContentsMargins(6, 6, 6, 6)
            grid.setSpacing(CONTROL_GAP)
            for i, color in enumerate([*TRACK_COLORS, "#ffffff", "#000000"]):
                button = QToolButton(palette)
                button.setFixedSize(CONTROL_SIZE, CONTROL_SIZE)
                button.setToolTip(color)
                button.setStyleSheet(f"background: {color}; border: 1px solid {theme.TEXT_DIM.name()};")
                button.clicked.connect(lambda _checked=False, value=color: self._choose_color(menu, value))
                grid.addWidget(button, i // 6, i % 6)
            action = QWidgetAction(menu)
            action.setDefaultWidget(palette)
            menu.addAction(action)
            menu.addAction("More colours…", self._pick_color)
            menu.addSeparator()
        channels = menu.addMenu("Export MIDI channel")
        for channel in [None, *range(1, 17)]:
            action = channels.addAction("Original channels" if channel is None else str(channel))
            action.setCheckable(True)
            action.setChecked(track.export_channel == channel)
            action.triggered.connect(lambda _checked=False, value=channel:
                                     self.ctl.set_export_channel(self.track_id, value))
        if self.fill_actions is not None:
            menu.addSeparator()
            self.fill_actions(menu, self.track_id)
        return menu

    def _choose_color(self, menu: QMenu, color: str) -> None:
        menu.close()
        self.ctl.set_track_color(self.track_id, color)

    def _show_color_menu(self, at: QPoint | None = None) -> None:
        previous = getattr(self, "_color_menu", None)
        if previous is not None:
            previous.deleteLater()
        self._color_menu = self._build_color_menu()
        self._color_menu.popup(at if isinstance(at, QPoint) else
                               self.color_btn.mapToGlobal(QPoint(0, self.color_btn.height())))

    def _pick_color(self) -> None:
        t = self.ctl.ws.track(self.track_id)
        if not t:
            return
        c = QColorDialog.getColor(QColor(t.color), self, "Track colour")
        if c.isValid():
            self.ctl.set_track_color(self.track_id, c.name())

    def contextMenuEvent(self, e) -> None:
        """Right-click on the header opens the same menu as the colour box."""
        self._show_color_menu(e.globalPos())

    def focus_name(self) -> None:
        self.name_edit.setFocus()
        self.name_edit.selectAll()


class InfoButton(QToolButton):
    """A clickable bright white "i" in a circle (opens the session Sources dialog)."""
    SIZE = 14

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setFixedSize(self.SIZE, self.SIZE)
        self.setCursor(Qt.PointingHandCursor)
        self.setAutoRaise(True)
        self.setToolTip("Sources in this session")
        self.setAccessibleName("Sources in this session")

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        color = QColor(theme.WHITE)
        if not self.underMouse():
            color.setAlpha(225)
        p.setPen(QPen(color, 1.2))
        p.setBrush(QColor(255, 255, 255, 40) if self.underMouse() else Qt.NoBrush)
        r = self.rect().adjusted(1, 1, -1, -1)
        p.drawEllipse(r)
        f = QFont(self.font())
        f.setBold(True)
        f.setPixelSize(self.SIZE - 4)
        p.setFont(f)
        p.drawText(self.rect(), Qt.AlignCenter, "i")


class TrackPanel(QWidget):
    sourcesRequested = Signal()

    def __init__(self, ctl: Controller, timeline: Timeline, parent=None) -> None:
        super().__init__(parent)
        self.ctl = ctl
        self.timeline = timeline
        self.headers: dict[str, TrackHeader] = {}
        self.fill_track_actions = None      # set by the window: fills a menu with a track's actions
        self._voffset = 0
        self._drag_tid: str | None = None
        self._drop_index: int | None = None
        self.setAcceptDrops(False)

        # headers live in a container below the title band, which clips them
        self.lanes = QWidget(self)

        self.title = QLabel("TRACKS", self)
        self.title.setStyleSheet(f"color: {theme.TEXT_DIM.name()}; font-weight: 600; letter-spacing: 1px;")

        # Measured rather than a fixed guess: text metrics (bold weight, widest
        # count "120/120") vary enough between platform font renderers that a
        # single hardcoded width fit on one OS clipped the title on another.
        title_font = QFont(self.title.font())
        title_font.setBold(True)
        widest_title = QFontMetrics(title_font).horizontalAdvance("TRACKS  120/120")
        self.setMinimumWidth(10 + widest_title + 6 + CONTROL_GAP + InfoButton.SIZE + 2
                              + 2 * CONTROL_SIZE + CONTROL_GAP + 10)

        self.info_btn = InfoButton(self)
        self.info_btn.clicked.connect(self.sourcesRequested)
        self.clear_m = QToolButton(self)
        self.clear_s = QToolButton(self)
        for button, label, slot, tip in ((self.clear_m, "M", ctl.clear_mutes, "Clear all mutes"),
                                         (self.clear_s, "S", ctl.clear_solos, "Clear all solos")):
            button.setText(label)
            button.setCheckable(True)
            button.setToolTip(tip)
            color = theme.SOLO if label == "S" else theme.ACCENT
            button.setStyleSheet(f"QToolButton:checked {{ background: {color.name()}; }}")
            button.clicked.connect(slot)
            button.clicked.connect(self.rebuild)
        ctl.tracksChanged.connect(self.rebuild)
        ctl.tempoChanged.connect(self.rebuild)
        ctl.controllerViewChanged.connect(self.rebuild)
        ctl.mirrorChanged.connect(self.rebuild)
        timeline.verticalOffsetChanged.connect(self._set_offset)
        timeline.rowsChanged.connect(self._layout)
        timeline.headerHeightChanged.connect(lambda _h: self._layout())

    def _set_offset(self, v: int) -> None:
        self._voffset = v
        self._layout()

    def rebuild(self) -> None:
        ws = self.ctl.ws
        live = {t.id for t in ws.tracks}
        for tid in list(self.headers):
            if tid not in live:
                self.headers.pop(tid).deleteLater()
        for t in ws.tracks:
            h = self.headers.get(t.id)
            if h is None:
                h = self.headers[t.id] = TrackHeader(self.ctl, t.id, self.lanes)
                h.fill_actions = lambda m, tid: self.fill_track_actions and self.fill_track_actions(m, tid)
                h.grip.pressed.connect(lambda gp, tid=t.id: self._grip_press(tid, gp))
                h.grip.moved.connect(self._grip_move)
                h.grip.released.connect(self._grip_release)
                h.show()
            srcs = [x for x in (ws.source(sid) for sid in t.source_ids()) if x]
            src = srcs[0] if srcs else None
            label = (src.name if len(srcs) == 1 else f"{len(t.clips)} clips · {len(srcs)} sources") if src else ""
            desc = "\n\n".join(x.describe() for x in srcs)
            if any(x.id == ws.tempo_source_id for x in srcs):
                desc += "\n(Workspace tempo map is taken from this source)"
            h.refresh(t, desc, label)
        self.title.setText(f"TRACKS  {len(ws.global_tracks())}/{len(ws.tracks)}" if ws.tracks else "TRACKS")
        self.clear_m.setChecked(any(t.muted and not t.soloed for t in ws.tracks))
        self.clear_s.setChecked(any(t.soloed for t in ws.tracks))
        self._layout()

    def _layout(self) -> None:
        w = self.width()
        tl = self.timeline
        self.lanes.setGeometry(0, self.timeline.header_h(), w, max(self.height() - self.timeline.header_h(), 0))
        for i, t in enumerate(self.ctl.ws.tracks):
            h = self.headers.get(t.id)
            if h is None:
                continue
            y, rh = tl.row_y(i) - self._voffset, tl.row_h(i)
            h.setGeometry(0, y, w, rh)
            h.setVisible(y + rh > 0 and y < self.lanes.height())
        self.title.setGeometry(10, 0, w - 70, self.timeline.header_h())
        self.clear_m.setGeometry(w - 2 * CONTROL_SIZE - CONTROL_GAP, 16, CONTROL_SIZE, CONTROL_SIZE)
        self.clear_s.setGeometry(w - CONTROL_SIZE - CONTROL_GAP, 16, CONTROL_SIZE, CONTROL_SIZE)
        m_x = w - 2 * CONTROL_SIZE - CONTROL_GAP
        info_x = min(10 + self.title.sizeHint().width() + 6, m_x - CONTROL_GAP - InfoButton.SIZE - 2)
        self.info_btn.setGeometry(info_x, (self.timeline.header_h() - InfoButton.SIZE) // 2,
                                  InfoButton.SIZE, InfoButton.SIZE)
        self.title.raise_()
        self.info_btn.raise_()
        self.update()

    def resizeEvent(self, e) -> None:
        super().resizeEvent(e)
        self._layout()
        self.rebuild()

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        w, h = self.width(), self.height()
        mirror = self.ctl.mirroring
        p.fillRect(0, 0, w, h, theme.PANEL_BG_MIRROR if mirror else theme.PANEL_BG)
        tl = self.timeline
        for i in tl._visible_rows(tl.header_h(), h):
            p.fillRect(0, tl.lane_top(i) + tl.row_h(i) - 1, w, 1, theme.LANE_SEP)
        p.fillRect(0, 0, w, self.timeline.header_h(), theme.RULER_BG_MIRROR if mirror else theme.RULER_BG)
        p.fillRect(0, self.timeline.header_h() - 1, w, 1, theme.LANE_SEP)
        p.fillRect(w - 1, 0, 1, h, theme.LANE_SEP)
        if self._drop_index is not None:
            y = self.timeline.lane_top(self._drop_index)
            p.setPen(QPen(theme.ACCENT, 2))
            p.drawLine(0, y, w, y)
        p.end()

    def paint_over_headers(self) -> None:
        self.update()

    def wheelEvent(self, e: QWheelEvent) -> None:
        self.timeline.wheelEvent(e)

    def header(self, track_id: str) -> TrackHeader | None:
        return self.headers.get(track_id)

    # -- drag to reorder --------------------------------------------------------
    def _index_at_global(self, gp: QPoint) -> int:
        y = self.mapFromGlobal(gp).y() + self._voffset - self.timeline.header_h()
        offs = self.timeline._ensure_rows()
        i = bisect.bisect_right(offs, y) - 1          # the row under the point; the nearer boundary wins
        if i < 0:
            return 0
        if i >= len(offs) - 1:
            return len(offs) - 1
        return i + 1 if y - offs[i] >= offs[i + 1] - y else i

    def _grip_press(self, tid: str, gp: QPoint) -> None:
        self._drag_tid = tid
        self._drop_index = None

    def _grip_move(self, gp: QPoint) -> None:
        if self._drag_tid is None:
            return
        self._drop_index = self._index_at_global(gp)
        self.update()
        # Draw indicator above child headers.
        self._indicator().setGeometry(QRect(0, self.timeline.row_y(self._drop_index)
                                            - self._voffset - 1, self.width(), 2))
        self._indicator().show()
        self._indicator().raise_()

    def _grip_release(self, gp: QPoint) -> None:
        tid, idx = self._drag_tid, self._drop_index
        self._drag_tid = self._drop_index = None
        self._indicator().hide()
        if tid is None or idx is None:
            return
        cur = next((i for i, t in enumerate(self.ctl.ws.tracks) if t.id == tid), None)
        if cur is None:
            return
        target = idx - 1 if idx > cur else idx
        self.ctl.move_track(tid, target)

    def _indicator(self) -> QFrame:
        ind = getattr(self, "_ind", None)
        if ind is None:
            ind = self._ind = QFrame(self.lanes)
            ind.setStyleSheet(f"background: {theme.ACCENT.name()};")
            ind.hide()
        return ind
