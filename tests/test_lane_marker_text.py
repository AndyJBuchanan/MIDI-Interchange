"""A marker clip ends on its last marker, so that marker's text runs past the clip's edge in the lane, up
to the next clip on the track (headless)."""
from fractions import Fraction as F
from pathlib import Path

import mido
import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication  # noqa: E402

from helpers import conductor, note, smf, track  # noqa: E402
from midi_interchange.interchange.payload import Payload  # noqa: E402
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


def two_clips(w, next_start):
    """Two marker clips on one track: the first ends at beat 8, the second starts at ``next_start``."""
    first, second = load(w, texts_file((0, "Intro"), (8, LONG), name="One"),
                         texts_file((0, "Next"), (4, "Later"), name="Two"))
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


def test_the_last_markers_text_stops_at_the_next_clip(win, drawn):
    t = two_clips(win, 11)                                              # 3 beats on: 72 pixels
    tl = view(win)
    ((x, text, width),) = last_of_the_first_clip(tl, drawn(t))
    assert text.endswith("…") and 40 < width and x + width <= tl.x_of(11.0)
    assert [text for _, text, _ in words(drawn(t))][-1] == "Later"      # and the next clip's last runs on


def test_nothing_runs_on_into_a_clip_that_starts_where_this_one_ends(win, drawn):
    t = two_clips(win, 8)
    tl = view(win)
    assert [text for _, text, _ in words(drawn(t))] == ["Intro", "Next", "Later"]
    assert last_of_the_first_clip(tl, drawn(t)) == []


def test_a_clip_lying_over_the_end_keeps_the_cut_at_the_edge(win, drawn):
    t = two_clips(win, 6)                                               # beats 6 to 10, over the end at 8
    view(win)
    assert [text for _, text, _ in words(drawn(t))] == ["Intro", "Next", "Later"]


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
