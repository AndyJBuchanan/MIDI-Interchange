"""Single-window workspace: toolbar, track panel + timeline, export panel."""
from __future__ import annotations

import html
import os
from datetime import datetime
from fractions import Fraction

from PySide6.QtCore import QPoint, QPointF, QRectF, QSettings, QStandardPaths, Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices, QAction, QActionGroup, QColor, QKeySequence, QPainter, QPen, QStandardItemModel
from PySide6.QtWidgets import (QApplication, QComboBox, QFileDialog, QHBoxLayout, QLabel, QMainWindow, QMenu,
                               QMessageBox, QPushButton, QSizePolicy, QSplitter, QToolBar, QToolButton,
                               QVBoxLayout, QWidget)

from ..core import controllers as ctlr

from ..core.export_smf import ExportMode, export_paths, save_exports
from ..core.import_smf import ImportError_
from ..core.names import quoted, saveable_filename
from ..core.placement import Placement, plan_drop
from ..core.timing import ZERO
from ..interchange.drag_import import extract_payloads
from ..interchange.payload import Payload
from ..interchange.readers import FILE_FILTER, payload_from_path
from . import theme
from .about_dialog import AboutDialog
from .controller import NOTHING_IN_TRACK, SNAP_CHOICES, TRACK_NOT_IN_RANGES, Controller
from .export_panel import ExportPanel, start_file_drag
from .mirror import MirrorWatcher, _wall, read_snapshot
from .timeline import Timeline
from .track_panel import TrackPanel

APP_NAME = "MIDI Interchange"
SAVE_TRACK_RANGES = {ExportMode.WHOLE: "Save Track Ranges…",
                     ExportMode.PRESERVE: "Save Track Ranges (positional)…",
                     ExportMode.REBASE: "Save Track Ranges (concatenated)…",
                     ExportMode.SEPARATE: "Save Track Ranges (separate files)…"}
REPLACE_SHOWN = 12              # files named in the "Replace files" question, so that it fits the screen


class DropOverlay(QWidget):
    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.hide()

    def paintEvent(self, _e) -> None:
        # Border only: the lanes stay visible so the insertion cursor can be seen.
        p = QPainter(self)
        p.setPen(theme.ACCENT)
        p.drawRect(self.rect().adjusted(1, 1, -2, -2))
        p.end()


class MirrorFrame(QWidget):
    """A frame in the mirror colour round the central area; the mouse passes through it."""
    WIDTH = 4

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.hide()

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        w = self.WIDTH
        r = self.rect()
        for edge in (QRectF(0, 0, r.width(), w), QRectF(0, r.height() - w, r.width(), w),
                     QRectF(0, 0, w, r.height()), QRectF(r.width() - w, 0, w, r.height())):
            p.fillRect(edge, theme.MIRROR)
        p.end()


class _Central(QWidget):
    """The central area: keeps the mirror frame the size of the area."""

    def __init__(self) -> None:
        super().__init__()
        self.frame: MirrorFrame | None = None

    def resizeEvent(self, e) -> None:
        super().resizeEvent(e)
        if self.frame is not None:
            self.frame.setGeometry(self.rect())


class ControllerIconButton(QToolButton):
    """A checkable button that paints a small icon for its current setting.
    kind "mode": Lane (unchecked) or Overlay (checked); kind "style": Steps or Joined lines."""
    W, H = 26, 22

    def __init__(self, kind: str, parent=None) -> None:
        super().__init__(parent)
        self.kind = kind
        self.setCheckable(True)
        self.setFixedSize(self.W, self.H)
        self.setAutoRaise(True)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        on = self.isEnabled()
        if self.underMouse() and on:
            p.fillRect(self.rect(), QColor(255, 255, 255, 25))
        color = QColor(theme.TEXT if on else theme.TEXT_FAINT)
        dim = QColor(color)
        dim.setAlpha(110)
        x0, y0, w, h = 5.0, 4.0, self.W - 10.0, self.H - 8.0
        pen = QPen(color, 1.4, Qt.SolidLine, Qt.FlatCap, Qt.MiterJoin)
        if self.kind == "mode":
            notes = ((0.00, 0.30, 0.35), (0.40, 0.05, 0.30), (0.75, 0.20, 0.25))     # x, y, width (fractions)
            overlay = self.isChecked()
            area_h = h if overlay else h * 0.55
            for nx, ny, nw in notes:
                p.fillRect(QRectF(x0 + nx * w, y0 + ny * area_h, nw * w, 2.6), dim)
            p.setPen(pen)
            if overlay:
                pts = [(0.0, 0.8), (0.3, 0.5), (0.55, 0.65), (0.8, 0.2), (1.0, 0.35)]
                top, hh = y0, h
            else:
                p.fillRect(QRectF(x0, y0 + h * 0.68, w, h * 0.32), QColor(255, 255, 255, 28))
                pts = [(0.0, 0.9), (0.3, 0.3), (0.6, 0.7), (1.0, 0.2)]
                top, hh = y0 + h * 0.68, h * 0.32
            for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                p.drawLine(QPointF(x0 + ax * w, top + ay * hh), QPointF(x0 + bx * w, top + by * hh))
        else:
            p.setPen(pen)
            pts = [(0.0, 0.85), (0.3, 0.55), (0.6, 0.3), (0.9, 0.05)]
            if self.isChecked():
                for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                    p.drawLine(QPointF(x0 + ax * w, y0 + ay * h), QPointF(x0 + bx * w, y0 + by * h))
                p.setBrush(color)
                for ax, ay in pts:
                    p.drawEllipse(QPointF(x0 + ax * w, y0 + ay * h), 1.5, 1.5)
            else:
                prev = pts[0]
                for ax, ay in pts[1:]:
                    p.drawLine(QPointF(x0 + prev[0] * w, y0 + prev[1] * h), QPointF(x0 + ax * w, y0 + prev[1] * h))
                    p.drawLine(QPointF(x0 + ax * w, y0 + prev[1] * h), QPointF(x0 + ax * w, y0 + ay * h))
                    prev = (ax, ay)
                p.drawLine(QPointF(x0 + prev[0] * w, y0 + prev[1] * h), QPointF(x0 + w, y0 + prev[1] * h))
        p.end()


def _offer(menu: QMenu, text: str, action, problem: str | None) -> None:
    """Add a menu item, greyed with the reason as its tooltip when it can't be used."""
    a = menu.addAction(text, action)
    if problem:
        a.setEnabled(False)
        a.setToolTip(problem)
        menu.setToolTipsVisible(True)           # shows only tooltips that have been set


class MainWindow(QMainWindow):
    def __init__(self, settings: QSettings | None = None) -> None:
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.resize(1360, 820)
        self.setAcceptDrops(True)
        self.settings = settings or QSettings("MIDI Interchange", "MIDI Interchange")

        self.ctl = Controller()
        self.timeline = Timeline(self.ctl)
        self.track_panel = TrackPanel(self.ctl, self.timeline)
        self.export_panel = ExportPanel(self.ctl)

        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(self.track_panel)
        splitter.addWidget(self.timeline)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([240, 1100])
        splitter.setHandleWidth(1)
        splitter.setChildrenCollapsible(False)

        central = _Central()
        lay = QVBoxLayout(central)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self.mirror_banner = self._build_mirror_banner()
        lay.addWidget(self.mirror_banner)
        lay.addWidget(splitter, 1)
        lay.addWidget(self.export_panel)
        self.setCentralWidget(central)
        self.overlay = DropOverlay(central)
        self.mirror_frame = central.frame = MirrorFrame(central)

        self.hover_label = QLabel()
        self.tempo_label = QLabel()
        self.statusBar().addPermanentWidget(self.tempo_label)
        self.statusBar().addPermanentWidget(self.hover_label)
        self.statusBar().setSizeGripEnabled(False)

        self._build_actions()
        self._build_toolbar()
        self._build_menus()

        self.ctl.message.connect(lambda m: self.statusBar().showMessage(m, 10000))
        self.export_panel.message.connect(lambda m: self.statusBar().showMessage(m, 8000))
        self.export_panel.saveRequested.connect(self.save_midi)
        self.ctl.undoStateChanged.connect(self._update_undo_actions)
        self.ctl.mirrorChanged.connect(self._update_mirror_ui)
        self.ctl.tracksChanged.connect(self._update_sync_mutes)
        self.ctl.tempoChanged.connect(self._update_tempo_label)
        self.ctl.tracksChanged.connect(self._first_import_fit)
        self.timeline.hoverTextChanged.connect(self.hover_label.setText)
        self.timeline.headerMenuRequested.connect(lambda gp: self.header_menu().exec(gp))
        self.timeline.clipContextMenuRequested.connect(self.clip_menu)
        self.timeline.rangeEditRequested.connect(lambda _rid: self.export_panel.focus_range_name())
        self.timeline.externalDragMoved.connect(self._external_drag_moved)
        self.timeline.rangeDragRequested.connect(
            lambda rid: self.export_panel.drag_range(self.timeline.viewport(), rid))
        self.track_panel.trackDragRequested.connect(lambda tid: self.export_panel.drag_track(self.track_panel, tid))
        self.track_panel.menuAboutToOpen.connect(self.export_panel.commit_fields)
        self.track_panel.fill_track_actions = self._add_track_actions     # the colour box / header right-click menu
        self.track_panel.sourcesRequested.connect(self.show_sources)
        self._update_undo_actions()
        self._update_tempo_label()
        self._had_tracks = False
        self._drag_payloads: list[Payload] = []
        self._drag_diagnostics: list[str] = []
        self._drag_parsed: list | None = None   # the dragged files, parsed (None = not readable yet)
        self._mirror_watcher: MirrorWatcher | None = None
        self._mirror_path = ""
        self._mirror_pending = None            # a finished read waiting for a gesture to end
        self._mirror_log = None                # the open diagnostic log file, while mirroring
        self._mirror_log_path: str | None = None
        self._mirror_defer_logged = False
        self._mirror_updated = ""              # "14:02:31"
        self._mirror_failed = False
        self._mirror_failed_reason = ''
        self._mirror_tinted = False
        self._update_mirror_ui()

    # ------------------------------------------------------------------ actions
    def _act(self, text: str, slot, shortcut=None, tip: str | None = None) -> QAction:
        a = QAction(text, self)
        a.triggered.connect(slot)
        if shortcut is not None:
            a.setShortcut(QKeySequence(shortcut))
        if tip:
            a.setToolTip(tip)
        self.addAction(a)
        return a

    def _build_actions(self) -> None:
        self.a_new = self._act("New", self.ctl.new_document, QKeySequence.New,
                               "Clear the workspace and start again (undoable)")
        self.a_open = self._act("Open…", self.open_files, QKeySequence.Open, "Import MIDI or DAWproject files (accumulative)")
        self.a_mirror = self._act("Open && Mirror MIDI/Project File…", self.open_and_mirror,
                                  tip="Watch one MIDI or project file and re-import it every time it is saved "
                                      "(read-only until you unmirror)")
        self.a_mirror.setIconText("Mirror…")            # the toolbar button; the menu says the full name
        self.a_unmirror = self._act("Unmirror", self.unmirror,
                                    tip="Stop watching the file; the workspace stays and editing returns")
        self.a_mirror_log = self._act("Show Mirror Log", self.show_mirror_log,
                                      tip="Open the log of what the mirror watcher saw and did (kept until mirroring starts again)")
        self.a_sync_mutes = self._act("Sync Mutes to File", lambda: self.ctl.sync_mutes(),
                                      tip="Put every track's mute and solo back to what the file last saved")
        self.a_save = self._act("Save MIDI…", self.save_midi, QKeySequence.Save, "Export with current settings")
        self.a_undo = self._act("Undo", self.ctl.undo, QKeySequence.Undo)
        self.a_redo = self._act("Redo", self.ctl.redo, QKeySequence.Redo)
        self.a_zoom_in = self._act("Zoom In", lambda: self.timeline.zoom_by(1.4), QKeySequence.ZoomIn)
        self.a_zoom_out = self._act("Zoom Out", lambda: self.timeline.zoom_by(1 / 1.4), QKeySequence.ZoomOut)
        self.a_zoom_fit = self._act("Zoom to Fit", self.timeline.zoom_to_fit, "Ctrl+0")
        # Z too (a single key: text fields still take it while typing)
        self.a_zoom_fit.setShortcuts([QKeySequence("Ctrl+0"), QKeySequence("Z")])
        self.a_taller = self._act("Taller Lanes", lambda: self.timeline.set_lane_height(self.timeline.lane_h + 12),
                                  "Ctrl+Shift+=")
        self.a_shorter = self._act("Shorter Lanes", lambda: self.timeline.set_lane_height(self.timeline.lane_h - 12),
                                   "Ctrl+Shift+-")
        self.a_del_range = self._act("Delete Range", lambda: self.ctl.delete_range())
        self.a_clear_ranges = self._act("Clear All Ranges", self.ctl.clear_ranges)
        self.a_clear_mutes = self._act("Clear All Mutes", self.ctl.clear_mutes)
        self.a_about = self._act("About", self.show_about, tip="About MIDI Interchange")
        self.a_clear_solos = self._act("Clear All Solos", self.ctl.clear_solos)
        self.a_markers = self._act("Show Markers", self._markers_toggled,
                                   tip="Show markers on their own row above the ranges (they still export either way)")
        self.a_markers.setIconText("Markers")           # the toolbar button; menus say Show Markers
        self.a_markers.setCheckable(True)
        self.a_markers.setChecked(self.settings.value("show_markers", True, type=bool))
        self.timeline.set_show_markers(self.a_markers.isChecked())
        self.a_ctl_overlay = self._act("Overlay on Notes", lambda on: self.ctl.set_controller_overlay(bool(on)),
                                       tip="Draw the controller over the notes instead of in a lane under them")
        self.a_ctl_overlay.setCheckable(True)
        self.a_ctl_joined = self._act("Joined Lines", lambda on: self.ctl.set_controller_joined(bool(on)),
                                      tip="Join the controller's points with lines instead of drawing steps")
        self.a_ctl_joined.setCheckable(True)

    def _markers_toggled(self, on: bool) -> None:
        self.settings.setValue("show_markers", on)
        self.timeline.set_show_markers(on)

    def show_sources(self) -> None:
        from .source_info import SourcesDialog
        SourcesDialog(self.ctl.ws, self.ctl, self).exec()

    def show_about(self) -> None:
        AboutDialog(self).exec()

    def _build_toolbar(self) -> None:
        tb = self.main_toolbar = QToolBar("Main")
        tb.setMovable(False)
        tb.setToolButtonStyle(Qt.ToolButtonTextOnly)
        self.addToolBar(tb)
        tb.addAction(self.a_new)
        tb.addAction(self.a_open)
        tb.addAction(self.a_mirror)
        tb.addAction(self.a_save)
        tb.addSeparator()
        tb.addAction(self.a_undo)
        tb.addAction(self.a_redo)
        tb.addSeparator()
        tb.addAction(self.a_zoom_out)
        tb.addAction(self.a_zoom_in)
        tb.addAction(self.a_zoom_fit)
        tb.addSeparator()
        tb.addWidget(QLabel(" Snap "))
        self.snap_combo = QComboBox()
        for label, val in SNAP_CHOICES:
            self.snap_combo.addItem(label, val)
        self.snap_combo.setCurrentIndex(2)
        self.snap_combo.currentIndexChanged.connect(self._snap_changed)
        tb.addWidget(self.snap_combo)
        tb.addAction(self.a_markers)
        tb.addWidget(QLabel(" Controller "))
        self.controller_combo = QComboBox()
        self.controller_combo.setModel(QStandardItemModel(self.controller_combo))
        self.controller_combo.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        self.controller_combo.setMinimumContentsLength(14)
        self.controller_combo.setToolTip("Show one controller (a CC, pitch bend or aftertouch) as a line on the tracks. "
                                         "A track can choose its own from the box in its header. Display only.")
        self.controller_combo.currentIndexChanged.connect(self._controller_picked)
        tb.addWidget(self.controller_combo)
        self.controller_mode_btn = ControllerIconButton("mode")
        self.controller_style_btn = ControllerIconButton("style")
        self.controller_mode_btn.clicked.connect(lambda on: self.ctl.set_controller_overlay(bool(on)))
        self.controller_style_btn.clicked.connect(lambda on: self.ctl.set_controller_joined(bool(on)))
        tb.addWidget(self.controller_mode_btn)
        tb.addWidget(self.controller_style_btn)
        tb.addSeparator()
        tb.addAction(self.a_clear_ranges)
        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        tb.addWidget(spacer)
        tb.addAction(self.a_about)

    def _build_menus(self) -> None:
        mb = self.menuBar()
        m = mb.addMenu("&File")
        m.addAction(self.a_new)
        m.addAction(self.a_open)
        m.addAction(self.a_mirror)
        m.addAction(self.a_unmirror)
        m.addAction(self.a_sync_mutes)
        m.addAction(self.a_mirror_log)
        m.addAction(self.a_save)
        m.addSeparator()
        m.addAction(self._act("Quit", self.close, QKeySequence.Quit))
        m = mb.addMenu("&Edit")
        m.addAction(self.a_undo)
        m.addAction(self.a_redo)
        m.addSeparator()
        m.addAction(self.a_del_range)
        m.addAction(self.a_clear_ranges)
        m.addSeparator()
        m.addAction(self.a_clear_mutes)
        m.addAction(self.a_clear_solos)
        m = mb.addMenu("&View")
        for a in (self.a_zoom_in, self.a_zoom_out, self.a_zoom_fit, self.a_taller, self.a_shorter):
            m.addAction(a)
        m.addSeparator()
        self.controller_menu = m.addMenu("Controller")
        m.addAction(self.a_ctl_overlay)
        m.addAction(self.a_ctl_joined)
        self._controller_entries: list | None = None
        self.ctl.tracksChanged.connect(self._refresh_controller_ui)
        self.ctl.controllerViewChanged.connect(self._refresh_controller_ui)
        self.timeline.laneHeightChanged.connect(lambda _h: self._refresh_controller_ui())
        self._refresh_controller_ui()
        m = mb.addMenu("&Timing")
        self.snap_menu = m.addMenu("Snap")
        grp = QActionGroup(self)
        for i, (label, _val) in enumerate(SNAP_CHOICES):
            a = self.snap_menu.addAction(label)
            a.setCheckable(True)
            a.setChecked(i == 2)
            a.setActionGroup(grp)
            a.triggered.connect(lambda _c=False, i=i: self.snap_combo.setCurrentIndex(i))
        self._snap_actions = grp.actions()
        self.tempo_menu = m.addMenu("Tempo Map")
        self.tempo_menu.aboutToShow.connect(lambda: self._fill_tempo_menu(self.tempo_menu))
        m.addAction(self.a_markers)

    # -- controller display ------------------------------------------------------
    def _controller_entries_now(self) -> list[tuple[str, str | None, bool]]:
        """(text, key, enabled): Off, then the controllers in the workspace. A choice with no data
        left stays, greyed and marked."""
        keys = self.ctl.workspace_controllers()
        current = self.ctl.controller_show
        stale = current is not None and current not in keys
        if stale:
            keys = sorted([*keys, current], key=ctlr.sort_key)
        entries: list[tuple[str, str | None, bool]] = [("Off", None, True)]
        for k in keys:
            gone = stale and k == current
            entries.append((ctlr.label(k) + (" (none in workspace)" if gone else ""), k, not gone))
        return entries

    def _refresh_controller_ui(self) -> None:
        ctl = self.ctl
        entries = self._controller_entries_now()
        current = ctl.controller_show
        index = next(i for i, e in enumerate(entries) if e[1] == current)
        if entries != self._controller_entries:
            self._controller_entries = entries
            combo = self.controller_combo
            combo.blockSignals(True)
            combo.clear()
            for text, key, enabled in entries:
                combo.addItem(text, key)
                if not enabled:
                    combo.model().item(combo.count() - 1).setEnabled(False)
            combo.blockSignals(False)
            self.controller_menu.clear()
            group = QActionGroup(self.controller_menu)
            for text, key, enabled in entries:
                a = self.controller_menu.addAction(text)
                a.setCheckable(True)
                a.setEnabled(enabled)
                a.setData(key)
                a.setActionGroup(group)
                a.triggered.connect(lambda _c=False, k=key: ctl.set_controller_show(k))
        self.controller_combo.blockSignals(True)
        self.controller_combo.setCurrentIndex(index)
        self.controller_combo.blockSignals(False)
        for a in self.controller_menu.actions():
            a.setChecked(a.data() == current)
        self.controller_mode_btn.setChecked(ctl.controller_overlay)
        self.controller_style_btn.setChecked(ctl.controller_joined)
        self.a_ctl_overlay.setChecked(ctl.controller_overlay)
        self.a_ctl_joined.setChecked(ctl.controller_joined)
        active = ctl.controller_active()
        for b in (self.controller_mode_btn, self.controller_style_btn):
            b.setEnabled(active)
            b.update()
        self._update_controller_tips(active)

    def _update_controller_tips(self, active: bool) -> None:
        ctl = self.ctl
        if ctl.controller_overlay:
            mode = "Controller drawn over the notes. Click to draw it in a lane under the notes."
        else:
            mode = "Controller in a lane under the notes. Click to draw it over the notes."
        if ctl.controller_joined:
            style = "Controller joined with lines. Click to draw it as steps."
        else:
            style = "Controller drawn as steps. Click to join the points with lines."
        note = "" if active else "\n(Nothing shown: pick a controller first.)"
        self.controller_mode_btn.setToolTip(mode + note)
        self.controller_style_btn.setToolTip(style + note)

    def _controller_picked(self, i: int) -> None:
        self.ctl.set_controller_show(self.controller_combo.itemData(i))

    def _snap_changed(self, i: int) -> None:
        self.ctl.snap = self.snap_combo.itemData(i)
        self._snap_actions[i].setChecked(True)

    def _fill_tempo_menu(self, m: QMenu) -> None:
        """The one place the Tempo Map choices are built (Timing menu, timeline right-click)."""
        m.clear()
        ws = self.ctl.ws
        if self.ctl.mirroring:
            m.addAction("Tempo map follows the mirrored file").setEnabled(False)
            return
        sources = [s for s in ws.sources if not s.tempo_map.is_empty]
        if not sources:
            a = m.addAction("No imported tempo maps (using 120 BPM, 4/4)")
            a.setEnabled(False)
            return
        for s in sources:
            t = s.tempo_map.effective_tempos()[0]
            ts = s.tempo_map.effective_timesigs()[0]
            extra = len(s.tempo_map.tempos) - 1
            label = f"{s.name}  —  {t.bpm:.4g} BPM, {ts.numerator}/{ts.denominator}"
            if extra > 0:
                label += f" (+{extra} changes)"
            bar = ws.tempo_map.to_bbt(s.landed_at)[0]       # the same file can be here twice
            if bar > 1:
                label += f", at bar {bar}"
            a = m.addAction(label)
            a.setCheckable(True)
            a.setChecked(s.id == ws.tempo_source_id)
            a.triggered.connect(lambda _c=False, sid=s.id: self.ctl.adopt_tempo(sid))

    def _update_undo_actions(self) -> None:
        mirroring = self.ctl.mirroring
        self.a_undo.setEnabled(self.ctl.can_undo() and not mirroring)
        self.a_redo.setEnabled(self.ctl.can_redo() and not mirroring)

    def _update_tempo_label(self) -> None:
        tm = self.ctl.ws.tempo_map
        t = tm.effective_tempos()[0]
        ts = tm.effective_timesigs()[0]
        src = self.ctl.ws.source(self.ctl.ws.tempo_source_id or "")
        more = " (map)" if len(tm.tempos) > 1 or len(tm.timesigs) > 1 else ""
        self.tempo_label.setText(f"♩ {t.bpm:.4g} BPM  {ts.numerator}/{ts.denominator}{more}"
                                 f"  ·  {src.name if src else 'default'}   ")

    def _first_import_fit(self) -> None:
        has = bool(self.ctl.ws.tracks)
        if has and not self._had_tracks:
            QTimer.singleShot(0, self.timeline.zoom_to_fit)
        self._had_tracks = has

    # ------------------------------------------------------------------ import
    def open_files(self) -> None:
        start = self.settings.value("last_open_dir", os.path.expanduser("~"))
        paths, _ = QFileDialog.getOpenFileNames(self, "Import MIDI or project", start, FILE_FILTER)
        if paths:
            self.settings.setValue("last_open_dir", os.path.dirname(paths[0]))
            self.import_paths(paths)

    def import_paths(self, paths: list[str]) -> None:
        if self.ctl.mirroring:
            self.statusBar().showMessage("Mirroring: unmirror to import", 10000)
            return
        payloads = []
        errors = []
        for p in paths:
            try:
                payloads.append(payload_from_path(p))
            except (OSError, ImportError_) as exc:
                errors.append(f"{os.path.basename(p)}: {exc}")
        errors += self.ctl.import_payloads(payloads)
        self._report_errors(errors)

    def _report_errors(self, errors: list[str]) -> None:
        if errors:
            QMessageBox.warning(self, "Some MIDI could not be imported", "\n".join(errors))

    # ------------------------------------------------------------------ drop placement
    def dragEnterEvent(self, e) -> None:
        if self.ctl.mirroring:
            e.ignore()
            self.statusBar().showMessage("Mirroring: unmirror to import", 10000)
            return
        mime = e.mimeData()
        if not (mime.hasUrls() or mime.formats()):
            return
        e.acceptProposedAction()
        self._drag_payloads, self._drag_diagnostics, self._drag_parsed = [], [], None
        if e.source() is None:
            self.timeline.begin_drag(external=True)
            # Read the payload now so the cursor can say which track names match.
            # Some apps only hand data over on drop; then names stay unknown.
            try:
                self._drag_payloads, self._drag_diagnostics = extract_payloads(mime)
                self._drag_parsed = self.ctl.parse_payloads(self._drag_payloads)[0] if self._drag_payloads else None
            except Exception:  # noqa: BLE001 - previewing must never break the drag
                self._drag_payloads, self._drag_parsed = [], None
        self.overlay.setGeometry(self.centralWidget().rect())
        self.overlay.show()
        self.overlay.raise_()
        self._update_drop_indicator(e)

    def dragMoveEvent(self, e) -> None:
        if self.ctl.mirroring:
            e.ignore()
            return
        e.acceptProposedAction()
        self._update_drop_indicator(e)

    def dragLeaveEvent(self, _e) -> None:
        self.overlay.hide()
        self.timeline.set_drop_indicator(None)
        self.timeline.end_drag(cancel=True)
        self._drag_payloads, self._drag_diagnostics, self._drag_parsed = [], [], None

    def drop_placement(self, pos: QPointF, bypass_snap: bool = False) -> tuple[Placement, int | None]:
        """Placement for a drop at a window position, plus the timeline lane it points at."""
        pt = pos.toPoint()
        vp = self.timeline.viewport()
        p_tl = vp.mapFrom(self, pt)
        if vp.rect().contains(p_tl):
            lane, t = self.timeline.drop_target(QPointF(p_tl), bypass_snap)
            if lane is not None and lane >= 0:
                return Placement(t, self.ctl.ws.tracks[lane].id), lane
            return Placement(t), None
        tp = self.track_panel
        p_tp = tp.mapFrom(self, pt)
        if tp.rect().contains(p_tp) and p_tp.y() >= self.timeline.header_h():
            lane = self.timeline.lane_at(p_tp.y())
            if lane >= 0:
                return Placement(ZERO, self.ctl.ws.tracks[lane].id), lane
        return Placement(ZERO), None

    def _update_drop_indicator(self, e) -> None:
        if e.source() is not None:  # our own drag-out tile
            self.timeline.set_drop_indicator(None)
            return
        bypass = bool(e.modifiers() & Qt.ShiftModifier)
        pos = e.position()
        pt = self.timeline.viewport().mapFrom(self, pos.toPoint())
        self.timeline.update_external_drag(QPointF(pt), bypass)
        self._preview_drop(pos, bypass)

    def _external_drag_moved(self, pos: QPointF, bypass: bool) -> None:
        pt = self.timeline.viewport().mapTo(self, pos.toPoint())
        self._preview_drop(QPointF(pt), bypass)

    def _preview_drop(self, pos: QPointF, bypass: bool) -> None:
        pl, lane = self.drop_placement(pos, bypass)
        bbt = self.ctl.ws.tempo_map.format_bbt(pl.time)
        n_files = len(self._drag_payloads)
        many = f"{n_files} files" if n_files > 1 else ""
        if pl.target_track_id and self._drag_parsed is None:
            tgt = self.ctl.ws.track(pl.target_track_id)
            fit = " and the chords fit" if tgt.is_chords else ""
            label = f"Onto “{tgt.name}” (and other tracks) at {bbt} if the names match{fit}, else new track(s)"
        else:
            plan = plan_drop(self.ctl.ws, self._drag_parsed or [], pl)
            onto = plan.onto()
            if onto:
                if plan.target not in onto:         # its own track of the file can't join it, but others join theirs
                    lane = self.ctl.ws.tracks.index(onto[0])
                label = f"Onto {quoted(t.name for t in onto)} at {bbt}"
                if plan.new_names:
                    label += f", {len(plan.new_names)} new track(s)" + (f": {plan.overlap}" if plan.overlap else "")
            else:
                label = f"New track(s) at {bbt}" + (f": {plan.no_match}" if plan.no_match else "")
                lane = None
        if many:
            label += f"  ·  {many}"
        self.timeline.set_drop_indicator((lane, pl.time, label))

    def dropEvent(self, e) -> None:
        if self.ctl.mirroring:
            e.ignore()
            self.overlay.hide()
            self.timeline.set_drop_indicator(None)
            self.statusBar().showMessage("Mirroring: unmirror to import", 10000)
            return
        self.overlay.hide()
        self.timeline.set_drop_indicator(None)
        if e.source() is not None:  # our own drag-out tile
            self.timeline.end_drag()
            return
        placement, _lane = self.drop_placement(e.position(), bool(e.modifiers() & Qt.ShiftModifier))
        scroll = self.timeline.horizontalScrollBar().value()
        pre_drag_scroll = self.timeline.end_drag()
        payloads, diagnostics = self._drag_payloads, self._drag_diagnostics
        if not payloads:
            payloads, diagnostics = extract_payloads(e.mimeData())
        self._drag_payloads, self._drag_diagnostics, self._drag_parsed = [], [], None
        e.acceptProposedAction()
        if len(payloads) > 1:
            # Ask after the drop completes, so the source app isn't left waiting on a modal dialog.
            QTimer.singleShot(0, lambda: self._finish_drop(payloads, diagnostics, placement, ask=True,
                                                        scroll=scroll, cancel_scroll=pre_drag_scroll))
        else:
            self._finish_drop(payloads, diagnostics, placement, ask=False, scroll=scroll)

    def _finish_drop(self, payloads: list[Payload], diagnostics: list[str], placement: Placement,
                     ask: bool, scroll: int | None = None, cancel_scroll: int | None = None) -> None:
        if ask:
            box = QMessageBox(self)
            box.setWindowTitle("Place dropped files")
            box.setText(f"{len(payloads)} files were dropped.")
            run = plan_drop(self.ctl.ws, self.ctl.parse_payloads(payloads)[0], Placement(end_to_end=True)).new_names
            if len(run) == 1:
                e2e = f"End to End joins them on one new track, “{run[0]}”, in the order dropped."
            else:
                shown = quoted(run, 4)
                e2e = (f"End to End lays them in the order dropped on {len(run)} new tracks ({shown}), "
                       "lining up each file's tracks by position.")
            box.setInformativeText(e2e + "\n\nAll at Cursor places each file at the cursor "
                                   "on its own track(s), matching track names as usual.")
            seq = box.addButton("End to End", QMessageBox.AcceptRole)
            same = box.addButton("All at Cursor", QMessageBox.AcceptRole)
            box.addButton(QMessageBox.Cancel)
            box.setDefaultButton(same)
            box.exec()
            if box.clickedButton() not in (seq, same):
                if cancel_scroll is not None:  # cancelled: back to the view from before the drag
                    self.timeline.horizontalScrollBar().setValue(cancel_scroll)
                return
            placement.end_to_end = box.clickedButton() is seq
        errors = self.ctl.import_payloads(payloads, placement) if payloads else []
        if scroll is not None:
            # Clearing the reach can clamp the view before the new content is
            # imported. Keep the drop in view once the content length is known.
            self.timeline.horizontalScrollBar().setValue(scroll)
        if not payloads:
            errors += diagnostics
        elif diagnostics:
            self.statusBar().showMessage("  ·  ".join(diagnostics), 10000)
        self._report_errors(errors)

    # ------------------------------------------------------------------ mirror mode
    def _build_mirror_banner(self) -> QWidget:
        banner = QWidget()
        banner.setObjectName("mirrorBanner")
        banner.setAttribute(Qt.WA_StyledBackground, True)
        banner.setStyleSheet(f"#mirrorBanner {{ background: {theme.MIRROR.name()}; }}"
                             f"#mirrorBanner QLabel {{ color: {theme.MIRROR_TEXT.name()}; }}")
        row = QHBoxLayout(banner)
        row.setContentsMargins(12, 4, 8, 4)
        self.mirror_label = QLabel()
        self.mirror_label.setTextFormat(Qt.RichText)
        self.mirror_label.setWordWrap(True)         # a failure reason can be long
        self.unmirror_btn = QPushButton("Unmirror")
        self.unmirror_btn.setToolTip("Stop watching the file; the workspace stays and editing returns")
        self.unmirror_btn.setStyleSheet(f"QPushButton {{ background: {theme.MIRROR_TEXT.name()}; color: {theme.MIRROR.name()};"
                                        f" border: none; border-radius: 3px; padding: 3px 12px; font-weight: 600; }}")
        self.unmirror_btn.clicked.connect(self.unmirror)
        row.addWidget(self.mirror_label, 1)
        row.addWidget(self.unmirror_btn)
        banner.hide()
        return banner

    def _mirror_name(self) -> str:
        return os.path.basename(self._mirror_path)

    def _mirror_failed_headline(self) -> str:
        """The first sentence of why the last save couldn't be read, for the banner (the status bar has all of it)."""
        text = self._mirror_failed_reason.removeprefix("Could not read Cubase project: ")
        return text.split("; ")[0]

    def _update_mirror_banner(self) -> None:
        if not self.ctl.mirroring:
            return
        parts = [f"<b>MIRRORING</b> {self._mirror_name()}", "read-only", "updates when the file is saved"]
        if self._mirror_updated:
            parts.append(f"Last updated {self._mirror_updated}")
        if not self.ctl.ws.tracks:
            parts.append("<b>No importable tracks</b> in the current save")
        if self._mirror_failed:
            parts.append("Last read failed" + (f": {html.escape(self._mirror_failed_headline())}" if self._mirror_failed_reason else ""))
        if self._mirror_watcher is not None and self._mirror_watcher.missing:
            parts.append(f"{self._mirror_name()} not found; waiting for it")
        self.mirror_label.setText(" · ".join(parts))
        self.mirror_banner.setToolTip(self._mirror_path)

    def _update_sync_mutes(self) -> None:
        self.a_sync_mutes.setEnabled(self.ctl.ms_differs())

    def _update_mirror_ui(self) -> None:
        on = self.ctl.mirroring
        self.mirror_banner.setVisible(on)
        self.mirror_frame.setVisible(on)
        if on:
            self.mirror_frame.setGeometry(self.centralWidget().rect())
            self.mirror_frame.raise_()
        for a in (self.a_new, self.a_open, self.a_mirror):
            a.setEnabled(not on)
        self.a_unmirror.setEnabled(on)
        self._update_sync_mutes()
        self.a_mirror_log.setEnabled(bool(self._mirror_log_path and os.path.exists(self._mirror_log_path)))
        self.tempo_menu.setEnabled(not on)
        self.setWindowTitle(f"{APP_NAME} — Mirroring {self._mirror_name()}" if on else APP_NAME)
        button = self.main_toolbar.widgetForAction(self.a_mirror)
        if button is not None:
            button.setStyleSheet(f"QToolButton {{ background: {theme.MIRROR.name()}; color: {theme.MIRROR_TEXT.name()}; }}"
                                 if on else "")
        app = QApplication.instance()
        if app is not None and on != self._mirror_tinted:
            self._mirror_tinted = on
            theme.apply(app, mirror=on)             # the chrome takes a cool tint; the lanes keep their colours
        self._update_undo_actions()
        self._update_mirror_banner()
        self.track_panel.update()

    @staticmethod
    def default_mirror_log_path() -> str:
        folder = QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation)
        return os.path.join(folder, "mirror-log.txt")

    def _mirror_log_write(self, line: str) -> None:
        """The diagnostic log: one line at a time, flushed, so a crash keeps it."""
        if self._mirror_log is None:
            return
        try:
            self._mirror_log.write(line + "\n")
            self._mirror_log.flush()
        except (OSError, ValueError):
            self._mirror_log = None

    def _mirror_diag(self, line: str, notable: bool) -> None:
        self._mirror_log_write(line)
        if notable:
            self.statusBar().showMessage("Mirror: " + line.split(" ", 1)[-1], 8000)

    def show_mirror_log(self) -> None:
        if self._mirror_log_path and os.path.exists(self._mirror_log_path):
            QDesktopServices.openUrl(QUrl.fromLocalFile(self._mirror_log_path))

    def open_and_mirror(self) -> None:
        start = self.settings.value("last_open_dir", os.path.expanduser("~"))
        path, _ = QFileDialog.getOpenFileName(self, "Open & Mirror MIDI/Project File", start, FILE_FILTER)
        if path:
            self.settings.setValue("last_open_dir", os.path.dirname(path))
            self.start_mirror(path, log_path=self.default_mirror_log_path())

    def _confirm_mirror_replace(self) -> bool:
        box = QMessageBox(self)
        box.setWindowTitle("Mirror a file")
        box.setIcon(QMessageBox.Question)
        box.setText("Mirroring replaces the workspace.")
        box.setInformativeText("What is in the workspace now will be cleared, and this can't be undone. "
                               "Mirroring keeps the workspace as the file's tracks, read-only, until you unmirror.")
        go = box.addButton("Replace Workspace", QMessageBox.AcceptRole)
        box.addButton(QMessageBox.Cancel)
        box.setDefaultButton(QMessageBox.Cancel)
        box.exec()
        return box.clickedButton() is go

    def start_mirror(self, path: str, clock=None, executor=None, log_path: str | None = None,
                     include_disabled: bool = False) -> bool:
        """Read the file, ask first when the workspace isn't empty, then mirror it. Returns whether it started."""
        if self.ctl.mirroring:
            return False
        try:
            snap = read_snapshot(path, include_disabled)
        except Exception as exc:  # noqa: BLE001 - any reader failure is reported, nothing changes
            QMessageBox.warning(self, "Couldn't mirror the file", f"{os.path.basename(path)}: {exc}")
            return False
        ws = self.ctl.ws
        if (ws.tracks or ws.ranges or ws.sources) and not self._confirm_mirror_replace():
            return False
        self._mirror_path = os.path.abspath(path)
        self._mirror_pending = None
        self._mirror_failed = False
        self._mirror_failed_reason = ''
        self._mirror_updated = datetime.now().strftime("%H:%M:%S")
        self._had_tracks = False                    # the first import zooms to fit; later ones keep the view
        kwargs = {}
        if clock is not None:
            kwargs["clock"] = clock
        self._mirror_defer_logged = False
        self._open_mirror_log(log_path)
        w = self._mirror_watcher = MirrorWatcher(self._mirror_path, executor=executor, parent=self,
                                                   include_disabled=include_disabled, **kwargs)
        w.diag.connect(self._mirror_diag)
        w.set_baseline(snap)
        w.imported.connect(self._mirror_imported)
        w.unchanged.connect(self._mirror_unchanged)
        w.failed.connect(self._mirror_read_failed)
        w.missingChanged.connect(self._mirror_missing_changed)
        self.ctl.enter_mirror(snap.result)
        n = len(self.ctl.ws.tracks)
        shown = "no importable tracks" if not self.ctl.ws.tracks else \
            f"{n} track{'s' if n != 1 else ''} at bar 1"
        self.statusBar().showMessage(f"Mirroring {self._mirror_name()}: {shown}", 10000)
        w.start()
        return True

    def _open_mirror_log(self, log_path: str | None) -> None:
        self._close_mirror_log()
        self._mirror_log_path = log_path
        if not log_path:
            return
        try:
            os.makedirs(os.path.dirname(log_path), exist_ok=True)
            self._mirror_log = open(log_path, "w", encoding="utf-8")
        except OSError:
            self._mirror_log = None
            return
        self._mirror_log_write(f"{_wall()} mirror log for {self._mirror_path} (a new log each time mirroring starts)")

    def _close_mirror_log(self) -> None:
        log, self._mirror_log = self._mirror_log, None
        if log is not None:
            try:
                log.close()
            except OSError:
                pass

    def unmirror(self) -> None:
        if not self.ctl.mirroring:
            return
        self._mirror_log_write(f"{_wall()} unmirrored")
        self._stop_mirror_watcher()
        self._mirror_pending = None
        name = self._mirror_name()
        self.ctl.leave_mirror()
        self.statusBar().showMessage(f"Unmirrored {name}: the workspace stays, editing is back, undo history is empty", 10000)

    def _stop_mirror_watcher(self) -> None:
        w, self._mirror_watcher = self._mirror_watcher, None
        if w is not None:
            w.stop()
            w.deleteLater()

    def _mirror_imported(self, result) -> None:
        self._mirror_pending = result
        self._apply_mirror_pending()

    def _apply_mirror_pending(self) -> None:
        """Apply a finished read; deferred while a range drag, external drag or drag-out is in progress."""
        if self._mirror_pending is None or not self.ctl.mirroring:
            return
        if self.timeline.gesture_active or self.ctl.file_drag_active:
            if not self._mirror_defer_logged:
                self._mirror_defer_logged = True
                self._mirror_diag(f"{_wall()} import waiting: a gesture is in progress "
                                  f"(timeline gesture {self.timeline.gesture_active}, drag-out {self.ctl.file_drag_active})", True)
            QTimer.singleShot(250, self._apply_mirror_pending)
            return
        self._mirror_defer_logged = False
        result, self._mirror_pending = self._mirror_pending, None
        counts = self.ctl.apply_mirror(result)
        self._mirror_log_write(f"{_wall()} applied to the timeline: {counts['tracks']} tracks, "
                               f"{counts['new']} new, {counts['gone']} gone")
        self._mirror_updated = stamp = datetime.now().strftime("%H:%M:%S")
        self._mirror_failed = False
        self._mirror_failed_reason = ''
        detail = ", ".join(x for x in (f"{counts['new']} new" if counts["new"] else "",
                                       f"{counts['gone']} gone" if counts["gone"] else "") if x)
        n = counts["tracks"]
        shown = "no importable tracks" if not self.ctl.ws.tracks else \
            f"{n} track{'s' if n != 1 else ''}"
        ordinary = "".join(f". “{name}” is an ordinary track again: it came back with {what}"
                           for name, what in counts.get("untagged", ()))
        if ordinary:
            self._mirror_log_write(f"{_wall()} {ordinary.removeprefix(". ")}")
        self.statusBar().showMessage(f"Mirror: {self._mirror_name()} re-imported at {stamp}: "
                                     f"{shown}" + (f" ({detail})" if detail else "") + ordinary, 10000)
        self._update_mirror_banner()

    def _mirror_unchanged(self) -> None:
        self._mirror_failed = False
        self._mirror_failed_reason = ''
        w = self._mirror_watcher
        if w is not None and not w.missing:
            self.statusBar().showMessage(f"Mirror: {self._mirror_name()} saved with the same content; nothing to update", 10000)
        self._update_mirror_banner()

    def _mirror_read_failed(self, reason: str) -> None:
        self._mirror_failed = True
        self._mirror_failed_reason = reason
        w = self._mirror_watcher
        stamp = datetime.now().strftime("%H:%M:%S")
        last = f" from {self._mirror_updated}" if self._mirror_updated else ""
        tail = "retrying." if w is not None and w.retrying else "waiting for the next save."
        self.statusBar().showMessage(f"Mirror: {self._mirror_name()} couldn't be read at {stamp} ({reason}). "
                                     f"Keeping the version{last}; {tail}", 0)
        self._update_mirror_banner()

    def _mirror_missing_changed(self, missing: bool) -> None:
        if missing:
            self.statusBar().showMessage(f"Mirror: {self._mirror_name()} not found; waiting for it", 0)
        self._update_mirror_banner()

    def closeEvent(self, e) -> None:
        self._stop_mirror_watcher()
        self._close_mirror_log()
        super().closeEvent(e)

    # ------------------------------------------------------------------ export
    def save_midi(self) -> None:
        """Save the workspace with the current export settings."""
        if not self.ctl.export_tracks():
            self.statusBar().showMessage("No tracks to export (check the track and range toggles)", 6000)
            return

        def build():
            results = self.ctl.build_exports()
            return results, "Export" if len(results) > 1 else self.ctl.default_export_name()
        self._save_files(build, self.ctl.nothing_to_export())

    def save_track(self, track_id: str) -> None:
        """Save the whole track, whatever the Export setting: the file its drag handle gives."""
        self._save_track_files(track_id, self.ctl.track_export_problem, self.ctl.build_track_export,
                               NOTHING_IN_TRACK)

    def save_track_ranges(self, track_id: str) -> None:
        """Save the track's parts of the ranges, as the Export setting says."""
        self._save_track_files(track_id, self.ctl.track_ranges_problem, self.ctl.build_track_ranges_export,
                               TRACK_NOT_IN_RANGES)

    def _save_track_files(self, track_id: str, problem_of, build, nothing: str) -> None:
        # Checked again here: a mirrored save can land while the track's menu is open.
        if problem := problem_of(track_id):
            self.statusBar().showMessage(problem, 6000)
            return
        self._save_files(lambda: build(track_id), nothing)

    def _save_files(self, build, nothing: str) -> None:
        """Build the files (``build`` gives them and the suggested name), ask where, and write them.
        ``nothing``: what to say when there are none."""
        try:
            results, name = build()
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "Export failed", str(exc))
            return
        if not results:
            self.statusBar().showMessage(nothing, 6000)
            return
        start_dir = self.settings.value("last_save_dir", os.path.expanduser("~"))
        default = os.path.join(start_dir, saveable_filename(name) + ".mid")
        title = "Save MIDI" if len(results) == 1 else f"Save {len(results)} MIDI files (range name is appended)"
        # For several files the dialog would ask about the typed name, which isn't written; the real names
        # are asked about below. (Qt says the macOS dialog ignores this and still asks.)
        quiet = {"options": QFileDialog.Option.DontConfirmOverwrite} if len(results) > 1 else {}
        path, _ = QFileDialog.getSaveFileName(self, title, default, "MIDI files (*.mid)", **quiet)
        if not path:
            return
        self.settings.setValue("last_save_dir", os.path.dirname(path))
        if len(results) > 1:
            existing = [p for p in export_paths(results, path) if os.path.exists(p)]
            if existing and not self._confirm_replace(existing):
                return
        try:
            written = save_exports(results, path)
        except OSError as exc:
            QMessageBox.critical(self, "Export failed", str(exc))
            return
        self.statusBar().showMessage(f"Saved {len(written)} file(s): " + ", ".join(os.path.basename(p) for p in written)
                                     + self.ctl.left_out_note(), 10000)

    def _confirm_replace(self, paths: list[str]) -> bool:
        names = [os.path.basename(p) for p in paths]
        more = len(names) - REPLACE_SHOWN
        listed = "\n".join(names[:REPLACE_SHOWN]) + (f"\nand {more} more" if more > 0 else "")
        box = QMessageBox(self)
        box.setWindowTitle("Replace files")
        box.setIcon(QMessageBox.Question)
        box.setText("Replace this file?" if len(names) == 1 else f"Replace these {len(names)} files?")
        box.setInformativeText(f"Already in “{os.path.basename(os.path.dirname(paths[0]))}”:\n{listed}")
        go = box.addButton("Replace", QMessageBox.AcceptRole)
        box.addButton(QMessageBox.Cancel)
        box.setDefaultButton(QMessageBox.Cancel)
        box.exec()
        return box.clickedButton() is go

    # ------------------------------------------------------------------ track menu
    def header_menu(self) -> QMenu:
        """Right-click on the ruler or the tempo/marker rows."""
        m = QMenu(self)
        if not self.ctl.mirroring:
            self._fill_tempo_menu(m.addMenu("Tempo Map"))
        return m

    def clip_menu(self, track_id: str, clip_id: str, global_pos: QPoint) -> None:
        ws = self.ctl.ws
        found = ws.find_clip(clip_id)
        if found is None or self.ctl.mirroring:     # clips are read-only; the track's actions are on its colour box
            return
        track, clip = found
        m = QMenu(self)
        title = m.addAction(f"Clip: {clip.name or track.name}")
        title.setEnabled(False)
        m.addAction("Unmute Clip\tM" if clip.muted else "Mute Clip\tM", lambda: self.ctl.toggle_clip_mute(clip_id))
        _offer(m, "Duplicate Clip (after it)", lambda: self.ctl.duplicate_clip(clip_id),
               ws.fit_problem(clip, track, clip.end))
        a = m.addAction("Butt Against Previous Clip", lambda: self.ctl.snap_clip_to_previous(clip_id))
        a.setEnabled(any(c is not clip and c.start < clip.start for c in track.clips))
        if clip.is_trimmed:
            _offer(m, "Restore Full Clip", lambda: self.ctl.restore_clip(clip_id),
                   ws.fit_problem(clip, track, clip.full_start, clip.full_end))
        mv = m.addMenu("Move Clip to Track")
        for t in ws.tracks:
            if t.id != track.id:
                _offer(mv, t.name, lambda tid=t.id: self.ctl.move_clip_to_track(clip_id, tid), ws.fit_problem(clip, t))
        if len(ws.tracks) > 1:
            mv.addSeparator()
        _offer(mv, "New Track", lambda: self.ctl.move_clip_to_track(clip_id, None), ws.new_track_problem(track))
        m.addAction("Delete Clip", lambda: self.ctl.delete_clip(clip_id))
        m.exec(global_pos)

    def _add_track_actions(self, m: QMenu, track_id: str) -> bool:
        ws = self.ctl.ws
        t = ws.track(track_id)
        if t is None:
            return False
        if self.ctl.mirroring:          # only what stays allowed
            follow = m.addAction("Follow File's Mute/Solo", lambda: self.ctl.sync_mutes(track_id))
            follow.setEnabled(self.ctl.ms_differs(track_id))
            m.addSeparator()
            self._add_chord_actions(m, t)
            m.addSeparator()
            self._add_track_saves(m, track_id)
            m.addAction("Source Info…", lambda: self._source_info(track_id))
            return True
        m.addAction("Rename", lambda: self.track_panel.header(track_id) and self.track_panel.header(track_id).focus_name())
        mg = m.addMenu("Merge Into")
        for o in ws.tracks:
            if o.id != track_id:
                _offer(mg, o.name, lambda oid=o.id: self.ctl.merge_tracks(track_id, oid), ws.merge_problem(t, o))
        mg.setEnabled(len(ws.tracks) > 1)
        m.addSeparator()
        self._add_chord_actions(m, t)
        m.addSeparator()
        ws_src = self._track_tempo_source(t)
        if ws_src is not None:
            a = m.addAction("Use This Track's Tempo Map", lambda: self.ctl.adopt_tempo(ws_src))
            a.setCheckable(True)
            a.setChecked(ws_src == ws.tempo_source_id)
        self._add_track_saves(m, track_id)
        m.addAction("Source Info…", lambda: self._source_info(track_id))
        m.addSeparator()
        m.addAction("Remove Track", lambda: self.ctl.remove_track(track_id))
        return True

    def _add_chord_actions(self, m: QMenu, t) -> None:
        a = m.addAction("Chord Track", lambda: self.ctl.set_chord_track(t.id, not t.is_chords))
        a.setCheckable(True)
        a.setChecked(t.is_chords)
        problem = None if t.is_chords else self.ctl.ws.tag_problem(t)
        a.setEnabled(problem is None)
        a.setToolTip(problem or "Show this track's markers or text as chords, and choose how they are exported")
        m.setToolTipsVisible(True)              # shows only tooltips that have been set
        if t.is_chords:
            forms = m.addMenu("Export Chords As")
            for text, choice in (("Marker events", "markers"), ("Block chords", "blocks"), ("Both", "both")):
                a = forms.addAction(text, lambda c=choice: self.ctl.set_chord_export(t.id, c))
                a.setCheckable(True)
                a.setChecked(t.chord_export == choice)

    def _add_track_saves(self, m: QMenu, track_id: str) -> None:
        _offer(m, "Save This Track…", lambda: self.save_track(track_id), self.ctl.track_export_problem(track_id))
        _offer(m, SAVE_TRACK_RANGES[self.ctl.export_mode], lambda: self.save_track_ranges(track_id),
               self.ctl.track_ranges_problem(track_id))

    def _track_tempo_source(self, track) -> str | None:
        """The source id whose tempo map this track's file offers, or None when no file of the
        track has one. When the workspace map already comes from one of its files, that one."""
        ws = self.ctl.ws
        ids = [sid for sid in track.source_ids() if (s := ws.source(sid)) and not s.tempo_map.is_empty]
        if not ids:
            return None
        return ws.tempo_source_id if ws.tempo_source_id in ids else ids[0]

    def _source_info(self, track_id: str) -> None:
        t = self.ctl.ws.track(track_id)
        if t is None:
            return
        from .source_info import SourceInfoDialog
        SourceInfoDialog(self.ctl.ws, t, self).exec()
