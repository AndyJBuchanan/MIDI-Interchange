"""Chord track, Part A, in the window (docs/plans/0.6.0/chord-track.md): the track menu, ordering,
the marker row, the header cues, lane drawing and mirror mode. Pure logic is in test_chord_track.py.

The shared window holds Bass and Keys (see test_ui_assembly); each test adds a chord track as a marker file."""
import mido
import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import QPoint, Qt  # noqa: E402
from PySide6.QtGui import QColor  # noqa: E402
from PySide6.QtWidgets import QApplication, QMenu, QToolButton  # noqa: E402

from helpers import conductor, note, smf, track  # noqa: E402
from test_chord_track import chord_events, chord_song, pitches_of  # noqa: E402,F401
from test_mirror_mode import mirrored, mid, action_texts  # noqa: E402,F401
from test_ui_assembly import app, win  # noqa: E402,F401

from midi_interchange.interchange.payload import Payload  # noqa: E402
from midi_interchange.ui import theme  # noqa: E402


def add_chords(w, *items, name='Changes', kind='marker'):
    w.ctl.import_payloads([Payload(f'{name}.mid', chord_song(*items, name=name, kind=kind, end=16))])
    QApplication.processEvents()
    return next(t for t in w.ctl.ws.tracks if t.name == name)


CHANGES = ((0, 'C'), (4, 'Am'), (8, 'F'), (12, 'G'))


def names(w):
    return [t.name for t in w.ctl.ws.tracks]


_MENUS = []          # a menu's actions die with it: keep each one alive for the test


def track_menu(w, tid):
    m = QMenu()
    _MENUS.append(m)
    assert w._add_track_actions(m, tid)
    return m


def action(menu, text):
    return next(a for a in menu.actions() if a.text() == text)


def test_tag_action_in_the_track_menu_tags_sorts_to_the_top_and_untags(win):
    t = add_chords(win, *CHANGES)
    assert names(win) == ['Bass', 'Keys', 'Changes']
    menu = track_menu(win, t.id)
    tag = action(menu, 'Chord Track')
    assert tag.isCheckable() and not tag.isChecked() and not action(menu, 'Export Chords As').isEnabled()
    tag.trigger()
    QApplication.processEvents()
    assert names(win) == ['Changes', 'Bass', 'Keys'] and t.is_chords
    assert [h for h in win.track_panel.headers] and win.ctl.can_undo()
    menu = track_menu(win, t.id)
    assert action(menu, 'Chord Track').isChecked() and action(menu, 'Export Chords As').isEnabled()
    action(menu, 'Chord Track').trigger()
    assert names(win) == ['Bass', 'Keys', 'Changes'] and not t.is_chords
    win.ctl.undo()
    assert names(win) == ['Changes', 'Bass', 'Keys']


def test_ineligible_track_has_the_tag_greyed_out_with_the_reason(win):
    t = add_chords(win, (0, 'Verse'), (4, 'Chorus'), (8, 'C'), name='Sections')
    tag = action(track_menu(win, t.id), 'Chord Track')
    assert not tag.isEnabled() and not tag.isChecked()
    assert tag.toolTip() == tag.statusTip() == 'Only 1 of 3 events are chord names'
    tag.trigger()                                             # a greyed-out item does nothing
    assert not t.is_chords and names(win)[-1] == 'Sections'


def test_a_track_with_notes_has_the_tag_greyed_out_with_the_reason(win):
    t = next(x for x in win.ctl.ws.tracks if x.name == 'Bass')
    tag = action(track_menu(win, t.id), 'Chord Track')
    assert not tag.isEnabled()
    assert tag.toolTip() == 'Only a track that holds just markers or text can be a chord track'


def test_an_eligible_or_tagged_track_has_the_tag_enabled_and_no_reason(win):
    t = add_chords(win, *CHANGES)
    tag = action(track_menu(win, t.id), 'Chord Track')
    assert tag.isEnabled() and not tag.toolTip().startswith('Only')
    tag.trigger()
    assert t.is_chords and action(track_menu(win, t.id), 'Chord Track').isEnabled()


def test_the_controller_still_refuses_and_says_how_many_events_parsed(win):
    t = add_chords(win, (0, 'Verse'), (4, 'Chorus'), (8, 'C'), name='Sections')
    assert win.ctl.set_chord_track(t.id, True) is False
    assert win.statusBar().currentMessage() == 'Only 1 of 3 events are chord names'
    assert not t.is_chords


def test_export_mode_choice_is_in_the_menu(win):
    t = add_chords(win, *CHANGES)
    win.ctl.set_chord_track(t.id, True)
    sub = action(track_menu(win, t.id), 'Export Chords As').menu()
    assert [(a.text(), a.isChecked()) for a in sub.actions()] == [
        ('Text events (as imported)', True), ('Block chords (notes)', False),
        ('Both: events and block chords', False)]
    sub.actions()[1].trigger()
    assert win.ctl.ws.track(t.id).chord_export == 'blocks'
    sub = action(track_menu(win, t.id), 'Export Chords As').menu()
    assert [a.isChecked() for a in sub.actions()] == [False, True, False]
    sub.actions()[2].trigger()
    assert win.ctl.ws.track(t.id).chord_export == 'both'
    sub = action(track_menu(win, t.id), 'Export Chords As').menu()
    assert [a.isChecked() for a in sub.actions()] == [False, False, True]
    win.ctl.undo()
    assert win.ctl.ws.track(t.id).chord_export == 'blocks'
    win.ctl.undo()
    assert win.ctl.ws.track(t.id).chord_export == 'text'


def test_move_items_never_offer_a_place_above_a_chord_track(win):
    t = add_chords(win, *CHANGES)
    win.ctl.set_chord_track(t.id, True)
    bass = next(x for x in win.ctl.ws.tracks if x.name == 'Bass')
    menu = track_menu(win, bass.id)
    assert not action(menu, 'Move Up').isEnabled() and action(menu, 'Move Down').isEnabled()
    menu = track_menu(win, t.id)
    assert not action(menu, 'Move Up').isEnabled() and not action(menu, 'Move Down').isEnabled()
    win.ctl.move_track(bass.id, 0)                                    # even asked directly
    assert names(win) == ['Changes', 'Bass', 'Keys']


def test_dragging_a_header_grip_cannot_place_a_track_above_a_chord_track(win):
    t = add_chords(win, *CHANGES)
    win.ctl.set_chord_track(t.id, True)
    panel = win.track_panel
    keys = next(x for x in win.ctl.ws.tracks if x.name == 'Keys')
    panel._grip_press(keys.id, QPoint(5, 5))
    panel._drop_index = 0
    panel._grip_release(QPoint(5, 5))
    assert names(win) == ['Changes', 'Keys', 'Bass']                  # to the top of the others, not above Changes


def test_chord_events_leave_the_marker_row_and_come_back(win):
    t = add_chords(win, *CHANGES)
    tl = win.timeline
    tl.set_show_markers(True)
    assert [m[1] for m in tl.header_markers()] == ['C', 'Am', 'F', 'G'] and tl.marker_row_shown()
    win.ctl.set_chord_track(t.id, True)
    assert tl.header_markers() == [] and not tl.marker_row_shown()
    win.ctl.set_chord_track(t.id, False)
    assert [m[1] for m in tl.header_markers()] == ['C', 'Am', 'F', 'G'] and tl.marker_row_shown()


def test_header_shows_the_chords_tag_and_a_fixed_violet_and_no_colour_choices(win):
    t = add_chords(win, *CHANGES)
    h = win.track_panel.header(t.id)
    assert not h.role_tag.isVisibleTo(h)
    own = t.color
    win.ctl.set_chord_track(t.id, True)
    QApplication.processEvents()
    h = win.track_panel.header(t.id)
    assert h.role_tag.isVisibleTo(h) and h.role_tag.text() == 'CHORDS'
    assert theme.CHORD.name() in h.color_btn.styleSheet() and own not in h.color_btn.styleSheet()
    menu = h._build_color_menu()
    assert [a.text() for a in menu.actions() if a.text() and a.text() != 'Export MIDI channel'] == []
    assert not any(hasattr(a, 'defaultWidget') and a.defaultWidget() is not None for a in menu.actions())   # no swatches
    assert menu.actions()[-1].menu().title() == 'Export MIDI channel'     # the export channel stays: block chords use it
    win.ctl.set_chord_track(t.id, False)
    assert win.ctl.ws.track(t.id).color == own                           # the track's own colour is untouched
    assert 'More colours…' in [a.text() for a in win.track_panel.header(t.id)._build_color_menu().actions()]


def test_chord_violet_reads_on_the_dark_theme_and_is_not_the_mirror_colour():
    for bg in (theme.LANE_A, theme.LANE_B, theme.INFO_BG, theme.PANEL_BG, theme.BG):
        assert theme._contrast(theme.CHORD, bg) >= 4.5, bg.name()
    assert theme.CHORD != theme.MIRROR and theme.CHORD != theme.ACCENT and theme.CHORD != theme.SOLO


def painted_colours(w):
    image = w.timeline.viewport().grab().toImage()
    return {image.pixelColor(x, y).name() for x in range(0, image.width(), 3) for y in range(0, image.height(), 3)}


def test_lane_draws_chord_boxes_then_the_block_chord_preview(win):
    t = add_chords(win, *CHANGES, (14, 'Verse'))
    win.ctl.set_chord_track(t.id, True)
    tl = win.timeline
    tl.set_zoom(30.0, 0)
    QApplication.processEvents()
    win.show()
    violet = theme.CHORD
    text_look = painted_colours(win)
    assert any(abs(QColor(c).hue() - violet.hue()) < 6 and QColor(c).saturation() > 60 for c in text_look)
    win.ctl.set_chord_export(t.id, 'blocks')
    QApplication.processEvents()
    block_look = painted_colours(win)
    assert block_look != text_look                                   # the lane shows the notes now
    win.ctl.ws.track(t.id).muted = True                              # muted and greyed lanes paint too
    win.ctl.tracksChanged.emit()
    tl.viewport().grab()
    tl.set_lane_height(30)
    tl.viewport().grab()
    tl.set_zoom(1.0, 0)
    tl.viewport().grab()


def test_lane_height_and_zoom_extremes_paint_without_error(win):
    t = add_chords(win, *CHANGES)
    win.ctl.set_chord_track(t.id, True)
    for mode in ('text', 'blocks'):
        win.ctl.set_chord_export(t.id, mode)
        for lane_h in (24, 60, 120):
            win.timeline.set_lane_height(lane_h)
            for ppb in (0.5, 8.0, 80.0):
                win.timeline.set_zoom(ppb, 0)
                win.timeline.viewport().grab()


# ---------------------------------------------------------------- mirror mode

def song_with_changes(*items):
    return smf([conductor(480), track(note(0, 40, 0, 4 * 480), 'Bass'), track(note(0, 60, 0, 4 * 480), 'Keys'),
                track(chord_events(*items), 'Changes')])


def test_tagging_untagging_and_export_mode_work_while_mirroring_and_survive_a_reimport(mirrored):
    w, c = mirrored.win, mirrored.ctl
    mirrored.saved(song_with_changes(*CHANGES))
    t = next(x for x in c.ws.tracks if x.name == 'Changes')
    assert c.mirroring and not c.can_undo()
    menu = track_menu(w, t.id)
    assert action_texts(menu)[-4:-2] == ['Chord Track', 'Export Chords As']
    action(menu, 'Chord Track').trigger()
    assert t.is_chords and names(w)[0] == 'Changes'
    sub = action(track_menu(w, t.id), 'Export Chords As').menu()
    sub.actions()[1].trigger()
    assert t.chord_export == 'blocks' and not c.can_undo()           # mirror makes no undo steps
    mirrored.saved(song_with_changes(*CHANGES, (16, 'Dm')))
    again = next(x for x in c.ws.tracks if x.name == 'Changes')
    assert again.id == t.id and again.is_chords and again.chord_export == 'blocks'
    assert names(w)[0] == 'Changes' and len(again.clips[0].events) == 5
    action(track_menu(w, again.id), 'Chord Track').trigger()
    assert not c.ws.track(again.id).is_chords and names(w)[-1] == 'Changes'
    mirrored.saved(song_with_changes(*CHANGES, (16, 'Dm'), (20, 'C')))
    assert not next(x for x in c.ws.tracks if x.name == 'Changes').is_chords


def test_mirroring_still_refuses_moving_tracks_and_greys_out_an_ineligible_tag(mirrored):
    w, c = mirrored.win, mirrored.ctl
    mirrored.saved(smf([conductor(480), track(note(0, 40, 0, 4 * 480), 'Bass'),
                        track(chord_events((0, 'Verse'), (4, 'C')), 'Sections')]))
    t = next(x for x in c.ws.tracks if x.name == 'Sections')
    tag = action(track_menu(w, t.id), 'Chord Track')
    assert not tag.isEnabled() and tag.toolTip() == 'Only 1 of 2 events are chord names'
    assert c.set_chord_track(t.id, True) is False and not t.is_chords
    assert w.statusBar().currentMessage() == 'Only 1 of 2 events are chord names'
    assert 'Move Up' not in action_texts(track_menu(w, t.id))
