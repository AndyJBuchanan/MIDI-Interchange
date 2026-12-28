"""A marker clip ends on its last marker, so that marker's text runs past the clip's edge in the lane, over
the next clip if there is one, up to the first text of any other clip on the track (headless)."""
from fractions import Fraction as F
from pathlib import Path

import mido
import pytest

pytest.importorskip("PySide6")

from PySide6.QtGui import QColor  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from helpers import conductor, note, smf, track  # noqa: E402
from midi_interchange.interchange.payload import Payload  # noqa: E402
from midi_interchange.ui import theme  # noqa: E402
from test_omnivocal_lyrics import drawn, load  # noqa: E402,F401
from test_ui_assembly import app, win  # noqa: E402,F401

PROJECT = (Path(__file__).resolve().parent.parent
           / "samples/project-cubase-phases/Tier 4/Cubase 16/c35-markers.cpr")
LONG = "a-section-name-much-too-long-for-the-two-hundred-pixels-a-text-is-given"


def texts_file(*texts, meta="marker", name="Marks"):
    """A track of (beat, text) events and nothing else."""
    ev = [(beat * 480, mido.MetaMessage(meta, text=text)) for beat, text in texts]
    return Payload(f"{name}.mid", smf([conductor(480), track(ev, name)]))


def view(w, ppb=24.0, scroll=0):
    tl = w.timeline
    tl.set_lane_height(68)
    tl.set_zoom(ppb, 0)
    tl.horizontalScrollBar().setValue(int(scroll))
    QApplication.processEvents()
    assert tl.horizontalScrollBar().value() == int(scroll)
    return tl


def words(rows):
    """[(x, text, width)] of what was drawn in a lane."""
    return [(x, text, width) for x, _, _, text, width, _ in rows]


def test_the_last_marker_of_each_marker_track_in_a_project_is_drawn(win, drawn):
    load(win, PROJECT)
    tl = view(win, ppb=12.0)
    shown = []
    for t in [t for t in win.ctl.ws.tracks if t.auxiliary]:
        clip, rows = t.clips[0], words(drawn(t))
        x, text, width = rows[-1]
        assert x == tl.x_of(float(clip.end)) + 3 and x + width > tl.x_of(float(clip.end))   # past its edge
        shown.append((t.name, text))
        for (x0, _, w0), (x1, _, _) in zip(rows, rows[1:]):
            assert x0 + w0 <= x1 - 3                                # the others are still cut at the next
    assert shown == [("Chords", "G7"), ("Sections", "Chorus"), ("Sections", "Chorus")]


@pytest.mark.parametrize("meta, shown", [("marker", True), ("cue_marker", True), ("lyrics", False),
                                         ("text", False)])
def test_only_a_markers_text_runs_past_the_end_of_its_clip(win, drawn, meta, shown):
    (t,) = load(win, texts_file((0, "Intro"), (8, "Outro"), meta=meta))
    assert t.clips[0].end == 8
    view(win)
    assert [text for _, text, _ in words(drawn(t))] == (["Intro", "Outro"] if shown else ["Intro"])


def test_a_lyric_on_the_last_note_is_still_cut_at_its_clips_edge(win, drawn):
    ev = [(0, mido.MetaMessage("lyrics", text=LONG)), *note(0, 60, 0, 1920)]
    (t,) = load(win, Payload("long.mid", smf([conductor(480), track(ev, "Long")])))
    tl = view(win)
    ((x, text, width),) = words(drawn(t))
    assert text.endswith("…") and x + width <= tl.x_of(float(t.clips[0].end))


def test_the_last_markers_text_keeps_the_usual_limit(win, drawn):
    (t,) = load(win, texts_file((0, "Intro"), (8, LONG)))
    view(win)
    _x, text, width = words(drawn(t))[-1]
    assert text.endswith("…") and 150 < width <= 200


def two_clips(w, next_start, first_text=0, meta="marker"):
    """Two clips on one track: the first ends on a marker at beat 8, the second starts at ``next_start``
    and has its first text ``first_text`` beats in."""
    first, second = load(w, texts_file((0, "Intro"), (8, LONG), name="One"),
                         texts_file((first_text, "Next"), (4, "Later"), meta=meta, name="Two"))
    w.ctl.checkpoint()
    moved = second.clips[0]
    w.ctl.move_clip_to_track(moved.id, first.id)
    w.ctl.move_clip_live(moved.id, F(next_start))
    QApplication.processEvents()
    (t,) = w.ctl.ws.tracks
    assert sorted((c.start, c.end) for c in t.clips) == [(0, 8), (next_start, next_start + 4)]
    return t


def last_of_the_first_clip(tl, rows):
    return [(x, text, width) for x, text, width in words(rows) if x == tl.x_of(8.0) + 3
            and text not in ("Next", "Later")]


def others(rows):
    return sorted(text for _, text, _ in words(rows) if text in ("Intro", "Next", "Later"))


@pytest.mark.parametrize("meta", ["marker", "text", "lyrics"])
@pytest.mark.parametrize("next_start, first_text, stop", [
    (11, 0, 11),        # a gap, and a text on the next clip's edge
    (8, 2, 10),         # touching, with its first text partway in
    (10, 1, 11),        # a gap, and partway in
    (6, 1, 10),         # lying over the end, with one text before it and one after
])
def test_the_last_markers_text_stops_at_the_next_text_of_another_clip(win, drawn, meta, next_start, first_text, stop):
    t = two_clips(win, next_start, first_text, meta)
    tl = view(win)
    ((x, text, width),) = last_of_the_first_clip(tl, drawn(t))
    assert text.endswith("…") and tl.x_of(float(stop)) - 24 < x + width <= tl.x_of(float(stop))
    # and the next clip's last text runs on in its turn, if it is a marker
    assert others(drawn(t)) == (["Intro", "Later", "Next"] if meta == "marker" else ["Intro", "Next"])


@pytest.mark.parametrize("trimmed", [False, True])
def test_only_the_next_clips_text_shows_when_both_are_at_one_position(win, drawn, trimmed):
    t = two_clips(win, F(8))
    tl = view(win)
    if trimmed:                                                         # hidden by a trim: no longer in the way
        win.ctl.trim_clip_live(sorted(t.clips, key=lambda c: c.start)[1].id, "start", F(9), bypass_snap=True)
        assert others(drawn(t)) == ["Intro", "Later"] and len(last_of_the_first_clip(tl, drawn(t))) == 1
    else:
        assert others(drawn(t)) == ["Intro", "Later", "Next"] and last_of_the_first_clip(tl, drawn(t)) == []


def test_touching_copies_of_one_clip_both_show_their_last_marker(win, drawn):
    (t,) = load(win, texts_file((2, "Edit"), (8, "Edit point")))
    win.ctl.duplicate_clip(t.clips[0].id)
    assert sorted((c.start, c.end) for c in t.clips) == [(0, 8), (8, 16)]
    tl = view(win, ppb=40.0)
    places = [(x, text) for x, text, _ in sorted(words(drawn(t)))]
    assert places == [(tl.x_of(b) + 3, text) for b, text in ((2, "Edit"), (8, "Edit point"), (10, "Edit"), (16, "Edit point"))]


def test_two_copies_in_one_place_show_the_text_once(win, drawn):
    (t,) = load(win, texts_file((0, "Intro"), (8, "Outro")))
    win.ctl.duplicate_clip(t.clips[0].id, F(0))
    for c in t.clips:
        c.offset = F(1, 3)
    view(win)
    assert [text for _, text, _ in words(drawn(t))].count("Outro") == 1


@pytest.mark.parametrize("muted", [False, True])
def test_the_text_is_drawn_on_top_of_the_next_clip(win, drawn, muted):
    t = two_clips(win, 8, 3)
    following = sorted(t.clips, key=lambda c: c.start)[1]
    if muted:
        win.ctl.toggle_clip_mute(following.id)
    tl = view(win)
    ((_x, text, _width),) = last_of_the_first_clip(tl, drawn(t))
    assert text.endswith("…")
    image = tl.viewport().grab().toImage()
    scale = image.devicePixelRatio()
    tick = QColor(image.pixel(int((tl.x_of(8.0) + 0.5) * scale), int((tl.lane_top(0) + tl.lane_h - 7) * scale)))
    assert tick.name() == theme.LYRIC.name()                            # its full colour, with no fill over it


def test_the_text_still_shows_once_its_clips_edge_has_scrolled_off(win, drawn):
    (t, _lead) = load(win, texts_file((0, "Intro"), (8, LONG)),
                      Payload("notes.mid", smf([conductor(480), track(note(0, 60, 0, 480 * 200), "Lead")])))
    edge = 8 * 24
    for past in (10, 20, 60, 150):                       # the clip's edge is this far left of the view
        tl = view(win, scroll=edge + past)
        ((x, text, width),) = words(drawn(t))
        assert x == tl.x_of(8.0) + 3 and x < 0 < x + width and text.endswith("…"), past
    view(win, scroll=edge + 210)                         # all of it has gone past
    assert drawn(t) == []
