"""Chord track Part C (docs/plans/0.6.0/chord-track.md): the track menu lives on the colour box's pop-up,
a right-click on a track header opens the same pop-up, and the old track right-click menus are gone."""
import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import QPoint, Qt  # noqa: E402
from PySide6.QtGui import QContextMenuEvent, QImage  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication, QMenu  # noqa: E402

from test_chord_track import chord_events, chord_song  # noqa: E402,F401
from test_chord_track_ui import CHANGES, add_chords, names  # noqa: E402,F401
from test_mirror_mode import action_texts  # noqa: E402,F401
from test_ui_assembly import app, win  # noqa: E402,F401

from midi_interchange.ui import main_window  # noqa: E402

ACTIONS = ['Rename', 'Merge Into', 'Chord Track', 'Export Chords As', 'Save This Track…',
           'Source Info…', 'Remove Track']
GONE = ['Mute', 'Unmute', 'Move Up', 'Move Down']


def header(w, name):
    t = next(x for x in w.ctl.ws.tracks if x.name == name)
    return t, w.track_panel.header(t.id)


def test_the_colour_pop_up_holds_the_track_actions_after_the_colour_and_channel_choices(win):
    t, h = header(win, 'Bass')
    menu = h._build_color_menu()
    texts = action_texts(menu)
    assert 'More colours…' in texts
    assert 'Export MIDI channel' in texts
    for a in ACTIONS:
        assert a in texts
    assert texts.index('Export MIDI channel') < texts.index('Rename') < texts.index('Remove Track')
    for gone in GONE:
        assert gone not in texts
    assert action_menu(menu, 'Merge Into').menu() is not None and action_menu(menu, 'Export Chords As').menu() is not None


def action_menu(menu, text):
    return next(a for a in menu.actions() if a.text() == text)


def test_a_pop_up_action_works(win):
    t, h = header(win, 'Bass')
    action_menu(h._build_color_menu(), 'Remove Track').trigger()
    assert 'Bass' not in names(win)


def test_a_chord_track_pop_up_has_actions_but_no_swatches_or_more_colours(win):
    t = add_chords(win, *CHANGES)
    win.ctl.set_chord_track(t.id, True)
    QApplication.processEvents()
    h = win.track_panel.header(t.id)
    menu = h._build_color_menu()
    texts = action_texts(menu)
    assert 'More colours…' not in texts and 'Chord Track' in texts and 'Export Chords As' in texts
    assert not any(a.defaultWidget() is not None for a in menu.actions() if hasattr(a, 'defaultWidget'))
    assert action_menu(menu, 'Chord Track').isChecked()
    action_menu(menu, 'Chord Track').trigger()          # untag from the pop-up
    assert not win.ctl.ws.track(t.id).is_chords


def test_right_click_on_a_header_opens_the_same_pop_up_where_the_pointer_is(win):
    t, h = header(win, 'Bass')
    h.show()
    h.contextMenuEvent(QContextMenuEvent(QContextMenuEvent.Mouse, QPoint(5, 5), QPoint(40, 50)))
    menu = h._color_menu
    assert action_texts(menu) == action_texts(h._build_color_menu())
    assert menu.isVisible() and menu.pos() == QPoint(40, 50)
    menu.close()


def test_clicking_the_colour_box_opens_the_pop_up_below_it(win):
    t, h = header(win, 'Bass')
    QTest.mouseClick(h.color_btn, Qt.LeftButton)
    assert 'Rename' in action_texts(h._color_menu)
    h._color_menu.close()


def test_a_lane_has_no_track_menu_and_the_clip_menu_has_clip_actions_only(win, monkeypatch):
    assert not hasattr(win, 'track_menu') and not hasattr(win.timeline, 'trackContextMenuRequested')
    shown = []

    class Recording(QMenu):
        def exec(self, *a):
            shown.append(self)
    monkeypatch.setattr(main_window, 'QMenu', Recording)
    t = win.ctl.ws.tracks[0]
    win.clip_menu(t.id, t.clips[0].id, QPoint(5, 5))
    [menu] = shown
    texts = action_texts(menu)
    assert not any(x.startswith('Track:') for x in texts)
    assert texts[0].startswith('Clip:') and 'Delete Clip' in texts and 'Rename' not in texts


def test_the_colour_box_shows_three_dots(win):
    t, h = header(win, 'Bass')
    h.show()
    img = h.color_btn.grab().toImage()
    w, ht = img.width(), img.height()
    bg = img.pixelColor(w // 2, 3)
    dots = [img.pixelColor(w // 2 + dx, ht - 5) for dx in (-4, 0, 4)]
    assert all(d != bg for d in dots)
    assert img.pixelColor(w // 2 + 2, ht - 5) == bg           # and gaps between them
