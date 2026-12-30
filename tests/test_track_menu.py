"""The track menu: the pop-up on a track's colour box, also opened by right-clicking its header."""
import mido
import pytest
import shiboken6
from PySide6.QtCore import QCoreApplication, QEvent, QPoint, Qt
from PySide6.QtGui import QColor, QGuiApplication
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QFileDialog, QMenu, QWidgetAction

from helpers import conductor, note, smf, track
from test_ui_assembly import app, win  # noqa: F401
from test_mirror_mode import by_name, mid, mirrored, song  # noqa: F401
from midi_interchange.interchange.payload import Payload
from midi_interchange.ui import main_window
from midi_interchange.ui.source_info import SourceInfoDialog
from midi_interchange.ui.track_panel import BOX_MIN_LANE, CONTROL_GAP, BOX_W, channel_text_color

ITEMS = ['', 'More colours…', 'Export MIDI channel', 'Rename', 'Merge Into', 'Chord Track', "Use This Track's Tempo Map",
         'Save This Track…', 'Save Track Ranges (concatenated)…', 'Source Info…', 'Remove Track']
MIRROR_ITEMS = ["Follow File's Mute/Solo", 'Chord Track', 'Save This Track…', 'Save Track Ranges (concatenated)…', 'Source Info…']


def texts(menu):
    return [a.text() for a in menu.actions() if not a.isSeparator()]


def action(menu, text):
    return next(a for a in menu.actions() if a.text() == text)


def activate(w):
    """A closed pop-up leaves the offscreen window inactive; a real desktop doesn't."""
    w.activateWindow()
    QApplication.processEvents()


def header(w, name):
    return w.track_panel.header(by_name(w.ctl.ws, name).id)


def click(w, widget, point=None):
    """A real left click, so that focus moves as it would by hand."""
    point = widget.rect().center() if point is None else point
    QTest.mouseClick(w.windowHandle(), Qt.LeftButton, Qt.NoModifier, widget.mapTo(w, point))
    QApplication.processEvents()


def right_click(w, widget, point=None):
    """A real right click. Returns (the pop-up, its item texts), with the pop-up closed, or (None, None).
    ``pop-up.had_focus`` is the widget that had the keyboard while it was open."""
    point = widget.rect().center() if point is None else point
    pos = widget.mapTo(w, point)
    QTest.qWait(QApplication.doubleClickInterval() + 20)      # never read as a double click
    QTest.mousePress(w.windowHandle(), Qt.RightButton, Qt.NoModifier, pos)
    menu = QApplication.activePopupWidget()                   # macOS asks as the button goes down
    if menu is None:
        QTest.mouseRelease(w.windowHandle(), Qt.RightButton, Qt.NoModifier, pos)
        menu = QApplication.activePopupWidget()               # Windows as it comes up
        released = True
    else:
        released = False
    found = None if menu is None else texts(menu)
    if menu is not None:
        QApplication.processEvents()
        menu.had_focus = w.focusWidget()
        menu.close()
    if not released:
        QTest.mouseRelease(w.windowHandle(), Qt.RightButton, Qt.NoModifier, pos)
    QApplication.processEvents()
    return menu, found


@pytest.fixture(params=[Qt.ContextMenuTrigger.Press, Qt.ContextMenuTrigger.Release], ids=['macOS', 'Windows'])
def trigger(app, request):
    hints = QGuiApplication.styleHints()
    before = hints.contextMenuTrigger()
    hints.setContextMenuTrigger(request.param)
    yield request.param
    hints.setContextMenuTrigger(before)


def open_menu(w, name):
    h = header(w, name)
    h.color_btn.click()
    menu = h._color_menu
    assert menu.isVisible()
    return menu


# ---------------------------------------------------------------- the pop-up and its actions

def test_the_pop_up_holds_colours_channel_and_the_track_actions_in_order(win):
    menu = open_menu(win, 'Bass')
    assert texts(menu) == ITEMS
    assert isinstance(menu.actions()[0], QWidgetAction)
    assert not {'Mute', 'Unmute', 'Move Up', 'Move Down'} & set(texts(menu))
    assert texts(action(menu, 'Merge Into').menu()) == ['Keys']
    assert menu.parentWidget() is win
    menu.close()
    assert header(win, 'Bass').color_btn.toolTip() == \
        'Track menu: colour, export MIDI channel and track actions\nOriginal channels'


def test_merge_into_is_greyed_with_one_track(win):
    win.ctl.remove_track(by_name(win.ctl.ws, 'Keys').id)
    menu = open_menu(win, 'Bass')
    assert not action(menu, 'Merge Into').isEnabled()
    menu.close()


def test_one_pop_up_is_kept_and_replaced_by_the_next(win):
    first = open_menu(win, 'Bass')
    first.close()
    second = open_menu(win, 'Keys')
    second.close()
    QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    assert not shiboken6.isValid(first) and shiboken6.isValid(second)


def test_rename_from_the_pop_up_selects_the_name_and_is_one_undo_step(win):
    c = win.ctl
    h = header(win, 'Bass')
    menu = open_menu(win, 'Bass')
    menu.close()
    activate(win)
    before = len(c._undo)
    action(menu, 'Rename').trigger()
    assert h.name_edit.hasFocus() and h.name_edit.selectedText() == 'Bass'
    QTest.keyClicks(h.name_edit, 'Low')
    QTest.keyClick(h.name_edit, Qt.Key_Return)
    assert c.ws.tracks[0].name == 'Low' and len(c._undo) == before + 1
    c.undo()
    assert c.ws.tracks[0].name == 'Bass'


def test_merge_into_and_remove_track_are_one_undo_step_each(win):
    c = win.ctl
    for item in ('Merge Into', 'Remove Track'):
        before = len(c._undo)
        menu = open_menu(win, 'Bass')
        menu.close()
        a = action(menu, item)
        if item == 'Merge Into':
            a = action(a.menu(), 'Keys')
        a.trigger()
        assert [t.name for t in c.ws.tracks] == ['Keys'] and len(c._undo) == before + 1
        c.undo()
        assert [t.name for t in c.ws.tracks] == ['Bass', 'Keys']


def test_save_this_track_from_the_pop_up(win, tmp_path, monkeypatch):
    monkeypatch.setattr(QFileDialog, 'getSaveFileName', lambda *a, **k: (str(tmp_path / 'one.mid'), ''))
    menu = open_menu(win, 'Bass')
    menu.close()
    action(menu, 'Save This Track…').trigger()
    names = [m.name for tr in mido.MidiFile(str(tmp_path / 'one.mid')).tracks for m in tr if m.type == 'track_name']
    assert 'Bass' in names and 'Keys' not in names


def test_source_info_from_the_pop_up(win, monkeypatch):
    seen = []
    monkeypatch.setattr(SourceInfoDialog, 'exec', lambda self: seen.append(self.parentWidget()))
    menu = open_menu(win, 'Bass')
    menu.close()
    action(menu, 'Source Info…').trigger()
    assert seen == [win]


# ---------------------------------------------------------------- opening it

def test_the_box_opens_it_below_and_right_click_on_the_header_opens_it_at_the_pointer(win, trigger):
    activate(win)
    h = header(win, 'Bass')
    box = open_menu(win, 'Bass')
    assert box.pos() == h.color_btn.mapToGlobal(QPoint(0, h.color_btn.height()))
    box.close()
    parts = [(h, QPoint(3, h.height() - 3)), (h.grip, None), (h.color_btn, None), (h.mute_btn, None),
             (h.info, None), (h.ctl_box, None)]
    for widget, point in parts:
        activate(win)
        point = widget.rect().center() if point is None else point
        menu, found = right_click(win, widget, point)
        assert found == ITEMS, widget
        assert menu.pos() == widget.mapToGlobal(point), widget
    assert not h.mute_btn.isChecked()


def test_right_click_on_a_name_opens_the_track_menu_and_the_timeline_gets_the_keyboard(win, trigger):
    c = win.ctl
    h = header(win, 'Bass')
    c.rename_track(h.track_id, 'A very long track name that does not fit in the header at all')
    c.add_range(0, 4)
    activate(win)
    win.timeline.setFocus()
    h.name_edit.setCursorPosition(0)
    before = len(c._undo)
    _menu, found = right_click(win, h.name_edit, QPoint(10, 5))
    assert found == ITEMS
    assert not h.name_edit.hasFocus() and h.name_edit.cursorPosition() == 0 and len(c._undo) == before
    activate(win)
    assert win.timeline.hasFocus()
    QTest.keyClick(QApplication.focusWidget(), Qt.Key_Delete)
    assert not c.ws.ranges


def test_right_click_on_a_name_being_edited_keeps_the_text_menu(win, trigger):
    activate(win)
    h = header(win, 'Bass')
    click(win, h.name_edit, QPoint(10, 5))
    assert h.name_edit.hasFocus()
    menu, found = right_click(win, h.name_edit, QPoint(10, 5))
    assert 'Rename' not in found and any(t.startswith('&Paste') for t in found)
    assert menu.had_focus is h.name_edit          # still editing: closing it is a manual check


@pytest.mark.parametrize('opener', ['own box', 'other box', 'other header', 'other name'])
def test_a_half_typed_name_is_saved_before_the_menu_is_built(win, opener):
    c = win.ctl
    activate(win)
    bass, keys = header(win, 'Bass'), header(win, 'Keys')
    click(win, bass.name_edit)
    bass.name_edit.selectAll()
    QTest.keyClicks(bass.name_edit, 'Low')
    before = len(c._undo)
    if opener == 'own box':
        click(win, bass.color_btn)
        menu = bass._color_menu
        menu.close()
        assert texts(menu) == ITEMS
    else:
        if opener == 'other box':
            click(win, keys.color_btn)
            menu = keys._color_menu
            menu.close()
        else:
            widget = keys.name_edit if opener == 'other name' else keys
            menu, _found = right_click(win, widget, QPoint(10, 5) if opener == 'other name'
                                       else QPoint(3, keys.height() - 3))
        assert texts(action(menu, 'Merge Into').menu()) == ['Low']
    assert [t.name for t in c.ws.tracks] == ['Low', 'Keys'] and len(c._undo) == before + 1
    c.undo()
    assert c.ws.tracks[0].name == 'Bass'


def test_a_lane_has_no_menu_and_the_clip_menu_has_no_track_submenu(win, trigger, monkeypatch):
    tl = win.timeline
    activate(win)
    empty = QPoint(int(tl.x_of(20)), tl.header_h() + tl.lane_h // 2)
    assert right_click(win, tl.viewport(), empty) == (None, None)

    shown = []

    class Recording(QMenu):
        def exec(self, *a):
            shown.append(self)
    monkeypatch.setattr(main_window, 'QMenu', Recording)
    bass = win.ctl.ws.tracks[0]
    win.clip_menu(bass.id, bass.clips[0].id, QPoint(5, 5))
    [menu] = shown
    assert 'Delete Clip' in texts(menu) and not any(t.startswith('Track:') for t in texts(menu))


# ---------------------------------------------------------------- the header

@pytest.mark.parametrize('color', ['#ffffff', '#000000', '#e06c75', '#98c379'])
def test_the_dots_show_on_light_and_dark_colours(win, color):
    h = header(win, 'Bass')
    win.ctl.set_track_color(h.track_id, color)
    QApplication.processEvents()
    pm = h.color_btn.grab()
    image, ratio = pm.toImage(), pm.devicePixelRatio()
    size = h.color_btn.width()

    def level(x, y):
        return image.pixelColor(int(x * ratio), int(y * ratio)).lightness()
    dot = QColor(channel_text_color(QColor(color))).lightness()
    ground = QColor(color).lightness()
    y = size - 4
    for dx in (-4, 0, 4):
        assert abs(level(size / 2 + dx, y) - dot) < abs(level(size / 2 + dx, y) - ground), dx
    assert abs(level(size / 2 + 2, y) - ground) < abs(level(size / 2 + 2, y) - dot)     # a gap between dots
    assert size == h.mute_btn.width()


def fitted(h, box_showing):
    room = BOX_W + CONTROL_GAP if box_showing else 0
    return h.info.fontMetrics().horizontalAdvance(h.info.text()) <= h.width() - 20 - room


def test_the_info_line_hides_in_a_short_row_and_is_shortened_again_when_it_comes_back(win):
    c = win.ctl
    c.new_document()
    long_name = 'a very long file name indeed, far too long for a track header to show whole.mid'
    events = [(0, mido.Message('control_change', control=7, value=90)), *note(0, 60, 0, 480)]
    c.import_payloads([Payload(long_name, smf([conductor(480), track(events, name='Pad')]))])
    h = header(win, 'Pad')
    tl = win.timeline
    for height, shows in ((28, False), (BOX_MIN_LANE - 1, False), (BOX_MIN_LANE, True), (68, True)):
        tl.set_lane_height(height)
        QApplication.processEvents()
        assert tl.row_h(0) == height
        assert h.info.isVisibleTo(h) is shows and h.ctl_box.isVisibleTo(h) is shows, height

    tl.set_lane_height(30)
    QApplication.processEvents()
    win.track_panel.rebuild()                       # refreshed while the line and box are hidden
    tl.set_lane_height(68)
    QApplication.processEvents()
    assert '…' in h.info.text() and fitted(h, box_showing=True)

    c.set_track_controller(h.track_id, 'cc7')       # a strip makes a short lane's row tall enough
    tl.set_lane_height(40)
    QApplication.processEvents()
    assert tl.row_h(0) >= BOX_MIN_LANE and h.info.isVisibleTo(h) and fitted(h, box_showing=True)


# ---------------------------------------------------------------- mirror mode

def deliver_deletes():
    QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)


def test_mirroring_the_pop_up_has_only_the_allowed_items(mirrored):
    w = mirrored.win
    h = header(w, 'Bass')
    assert h.color_btn.isEnabled()
    assert h.color_btn.toolTip() == 'Track menu: mute/solo, chord track, save and source info\nOriginal channels'
    menu = open_menu(w, 'Bass')
    assert texts(menu) == MIRROR_ITEMS
    assert not action(menu, "Follow File's Mute/Solo").isEnabled()
    menu.close()


def test_mirroring_right_click_on_a_name_opens_the_pop_up_and_copy_still_works(mirrored, trigger):
    w = mirrored.win
    activate(w)
    h = header(w, 'Bass')
    click(w, h.name_edit)
    h.name_edit.selectAll()
    QApplication.clipboard().clear()
    QTest.keyClick(h.name_edit, Qt.Key_C, Qt.ControlModifier)
    assert QApplication.clipboard().text() == 'Bass'
    _menu, found = right_click(w, h.name_edit, QPoint(10, 5))
    assert found == MIRROR_ITEMS and not h.name_edit.hasFocus()
    assert w.focusWidget() is w.timeline


def test_mirroring_a_save_that_keeps_the_track_is_applied_under_the_open_pop_up(mirrored):
    w, ctl = mirrored.win, mirrored.ctl
    menu = open_menu(w, 'Bass')
    mirrored.saved(song(Bass=43, Keys=60))
    deliver_deletes()
    assert [e.msg.note for e in ctl.ws.tracks[0].clips[0].events if e.msg.type == 'note_on'] == [43]
    assert shiboken6.isValid(menu) and menu.isVisible()
    menu.close()


def test_mirroring_a_save_that_removes_the_track_leaves_the_pop_up_doing_nothing(mirrored, monkeypatch):
    w, ctl = mirrored.win, mirrored.ctl
    asked = []
    monkeypatch.setattr(QFileDialog, 'getSaveFileName', lambda *a, **k: asked.append('save') or ('', ''))
    monkeypatch.setattr(SourceInfoDialog, 'exec', lambda self: asked.append('info'))
    ctl.set_mute(by_name(ctl.ws, 'Bass').id, True)
    menu = open_menu(w, 'Bass')
    mirrored.saved(song(Keys=60))
    deliver_deletes()
    assert [t.name for t in ctl.ws.tracks] == ['Keys']
    assert shiboken6.isValid(menu) and menu.isVisible()
    menu.close()
    action(menu, "Follow File's Mute/Solo").trigger()
    action(menu, 'Source Info…').trigger()
    action(menu, 'Save This Track…').trigger()
    assert asked == [] and not ctl.ws.tracks[0].muted
    assert mirrored.status() == 'Nothing to export: the track has gone'


def test_mirroring_a_save_can_remove_the_track_while_its_source_info_is_open(mirrored, monkeypatch):
    w, ctl = mirrored.win, mirrored.ctl
    menu = open_menu(w, 'Bass')
    menu.close()
    seen = []

    def shown(dialog):
        dialog.show()
        mirrored.saved(song(Keys=60))
        deliver_deletes()
        seen.append((dialog.isVisible(), shiboken6.isValid(menu), [t.name for t in ctl.ws.tracks]))
        dialog.close()
        return QDialog.Rejected
    monkeypatch.setattr(SourceInfoDialog, 'exec', shown)
    action(menu, 'Source Info…').trigger()
    assert seen == [(True, True, ['Keys'])]
