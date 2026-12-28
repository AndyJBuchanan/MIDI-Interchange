"""Chord tracks over mirrored saves, in the core and in the window, and a Cubase project's own chord track as
it arrives (docs/plans/0.6.0/chord-track.md, "Mirror mode")."""
from __future__ import annotations

import struct
from dataclasses import replace
from fractions import Fraction as F
from itertools import permutations

import mido
import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication  # noqa: E402

from helpers import cc, conductor, note, smf, track  # noqa: E402
from test_chord_export import marks  # noqa: E402
from test_import_cubase_chords import (EXPECTED, FIX, bars, listing, mirror, objects, patched_data,  # noqa: E402,F401
                                       read, walked)
from test_mirror_mode import state as plain_state  # noqa: E402
from test_ui_assembly import app, win  # noqa: E402,F401

from midi_interchange.core import chords  # noqa: E402
from midi_interchange.core.cpr_format import EVENT_MUTED  # noqa: E402
from midi_interchange.core.document import Track, Workspace  # noqa: E402
from midi_interchange.core.import_cubase import import_cubase  # noqa: E402
from midi_interchange.core.import_result import ImportResult  # noqa: E402
from midi_interchange.core.import_smf import import_smf_bytes  # noqa: E402
from midi_interchange.core.mirror import carry_over, file_state_of  # noqa: E402
from midi_interchange.core.placement import Placement, assign_tracks, place_imports, plan_drop, track_songs  # noqa: E402
from midi_interchange.core.ranges import Range  # noqa: E402

PPQ = 480
CT, SCALES = "Chord Track", "Chord Track (scales)"


def names_track(names, name="Chords", kind="marker", extra=()):
    return track([*marks(names, kind), *extra], name)


def tune(name, pitch=60, beats=16):
    return track(note(0, pitch, 0, beats * PPQ), name)


def midi(*tracks):
    return smf([conductor(PPQ), *tracks])


def result(data):
    return ImportResult(*import_smf_bytes(data, "song.mid"))


class Mirror:
    """The core of a mirror: a workspace and the file's last mute state."""

    def __init__(self, first):
        self.ws, self.file = Workspace(), file_state_of(first)
        place_imports(self.ws, [first], Placement())

    def save(self, new):
        snap, counts, self.file = carry_over(self.ws, new, self.file)
        self.ws.restore(snap)
        return counts

    def of(self, name, nth=0):
        return [t for t in self.ws.tracks if t.name == name][nth]


def cubase(name):
    return read(FIX / f"{name}.cpr")[2]


def spans(t):
    return [(s.start, s.end, s.label) for s in chords.track_spans(t)]


# -- arriving ----------------------------------------------------------------------

@pytest.mark.parametrize("name", ["c34", "c34m", "c35-chords", "c35-version"])
def test_a_projects_chord_track_arrives_tagged_unmuted_and_on_top(name):
    first = cubase(name)
    muted, place = [(t.muted, i) for i, t in enumerate(first.tracks) if t.name == CT][0]
    before = [t.name for t in first.tracks]
    m = Mirror(first)
    chord = m.ws.tracks[0]
    assert (chord.name, chord.is_chords, chord.muted, chord.chord_place) == (CT, True, False, place)
    assert [t.is_chords for t in m.ws.tracks[1:]] == [False] * (len(before) - 1)
    assert m.of(SCALES).muted == muted and m.file[chord.id] == (muted, False, True)
    m.ws.untag_chords(chord.id)
    assert [t.name for t in m.ws.tracks] == before


def test_ordinary_marker_tracks_of_chord_names_arrive_untagged():
    assert not any(t.is_chords for t in Mirror(cubase("c35-markers")).ws.tracks)


@pytest.mark.parametrize("tag_it", [False, True])
def test_a_dropped_chord_track_joins_nothing(tag_it):
    """Not an ordinary track of its name, nor a chord track, while the file's other tracks join theirs."""
    ws = Workspace()
    place_imports(ws, [result(midi(tune("MIDI 01"), names_track({0: "C", 4: "F"}, CT)))], Placement())
    here = next(t for t in ws.tracks if t.name == CT)
    if tag_it:
        ws.tag_chords(here.id)
    plan = plan_drop(ws, [cubase("c34")], Placement(F(0), here.id))
    assert plan.onto() == [] and plan.new_names == [CT, SCALES] and f"“{CT}”" in plan.no_match
    assert ("is a chord track" in plan.no_match) == tag_it
    target = next(t for t in ws.tracks if t.name == "MIDI 01")
    for _ in range(2):
        place_imports(ws, [cubase("c35-chords")], Placement(F(16), target.id))
    assert len(here.clips) == 1 and len([t for t in ws.tracks if t.name == "MIDI 01"]) == 1
    made = [t for t in ws.tracks if t.name == CT and t is not here]
    assert [(t.is_chords, t.muted, len(t.clips)) for t in made] == [(True, False, 1)] * 2
    assert [t.is_chords for t in ws.tracks] == sorted((t.is_chords for t in ws.tracks), reverse=True)


def test_end_to_end_a_projects_chord_track_never_shares_a_track():
    """c34 is a chord track and its scales; the notes in the next files must not land on the chords."""
    for files in permutations(("c34", "c35-chords", "notes")):
        ws = Workspace()
        place_imports(ws, [cubase(f) if f != "notes" else result(midi(tune("Lead"), tune("Pad"))) for f in files],
                      Placement(end_to_end=True))
        tagged = [t for t in ws.tracks if t.is_chords]
        assert len(tagged) == 2 and all(len(t.clips) == 1 and not chords.unwelcome(t.clips) for t in tagged)
        assert ws.tracks[:2] == tagged


# -- over several saves ------------------------------------------------------------

def test_everything_set_on_a_projects_chord_track_survives_the_saves():
    m = Mirror(cubase("c35-chords"))
    chord, scales = m.of(CT), m.of(SCALES)
    chord.color, chord.export_channel, chord.chord_export, chord.soloed = "#123456", 5, "both", True
    m.ws.ranges += [Range(F(0), F(8), name="Out", track_locked=True, excluded={chord.id}),
                    Range(F(8), F(16), name="In", track_locked=True, excluded={scales.id})]
    kept = {t.name: t.id for t in m.ws.tracks}
    for name in ("c35-version", "c35-chords", "c34m", "c34t", "c35-version"):      # chords changed, removed and added
        m.save(cubase(name))
        t = m.ws.tracks[0]
        assert (t.id, t.is_chords, t.chord_export, t.color, t.export_channel, t.muted, t.soloed) == (
            chord.id, True, "both", "#123456", 5, False, True), name
        assert bars(t) == EXPECTED[name] and spans(t)[-1][1] == t.clips[0].end
        assert [chord.id in r.excluded for r in m.ws.ranges] == [True, False]
        assert m.of(CT).id == kept[CT]
    m.ws.untag_chords(chord.id)
    assert [t.name for t in m.ws.tracks] == ["MIDI 01", CT, SCALES]


def test_a_save_never_mutes_the_chord_track_and_the_scales_follow_the_file():
    m = Mirror(cubase("c34"))
    for name, muted in (("c34m", True), ("c34m", True), ("c34s", False), ("c34m", True)):
        m.save(cubase(name))
        assert (m.of(CT).muted, m.of(SCALES).muted) == (False, muted)
        assert m.file[m.of(CT).id] == (muted, False, True)


def test_a_mute_or_solo_made_here_is_kept():
    m = Mirror(cubase("c34"))
    m.of(CT).muted = True
    for name in ("c34s", "c34", "c34s"):
        m.save(cubase(name))
        assert m.of(CT).muted and m.of(CT).is_chords


def test_a_chord_changed_muted_added_and_removed_between_saves():
    """In a real project, by its bytes: c35-chords with its C9 muted, then moved. In a MIDI file: chords added, changed and removed."""
    _, wk = walked(FIX / "c35-chords.cpr")
    events = objects(wk, "MChordEvent")
    c9 = next(o for o in events if struct.unpack(">d", wk.d[o.body_at:o.body_at + 8])[0] == 8 * PPQ)
    muted = patched_data(FIX / "c35-chords.cpr", [(c9, 11, EVENT_MUTED.to_bytes(4, "big"))])
    moved = patched_data(FIX / "c35-chords.cpr", [(c9, 0, struct.pack(">d", 10.0 * PPQ))])
    m = Mirror(cubase("c35-chords"))
    tid = m.of(CT).id
    for data, there in ((muted, (8, "X")), (moved, (10, "C9"))):
        m.save(ImportResult(*import_cubase(None, "c35.cpr", data), preserve_track_state=True))
        assert m.ws.tracks[0].id == tid and there in listing(m.ws.tracks[0]) and m.ws.tracks[0].is_chords
    m = Mirror(result(midi(tune("Bass"), names_track({0: "C", 4: "F"}))))
    m.ws.tag_chords(m.of("Chords").id)
    for names in ({0: "C", 4: "F", 8: "G"}, {0: "Am", 4: "F", 8: "G"}, {4: "F"}):
        m.save(result(midi(tune("Bass"), names_track(names))))
        got = spans(m.ws.tracks[0])
        assert [(a, name) for a, _, name in got] == list(names.items()) and got[-1][1] == 16


def test_a_projects_chord_track_goes_and_comes_back():
    m = Mirror(cubase("c35-chords"))
    m.ws.ranges.append(Range(F(0), F(8), track_locked=True, excluded={m.of(CT).id}))
    counts = m.save(cubase("c35-markers"))
    assert counts["gone"] == 3 and not any(t.is_chords for t in m.ws.tracks) and not m.ws.ranges[0].excluded
    m.save(cubase("c34m"))
    assert [(t.name, t.is_chords, t.muted) for t in m.ws.tracks] == [(CT, True, False), (SCALES, False, True)]
    m.save(cubase("c34m"))
    assert not m.of(CT).muted


def test_an_untag_lasts_over_the_saves_until_it_is_tagged_again():
    m = Mirror(cubase("c35-chords"))
    tid = m.of(CT).id
    m.of(CT).chord_export, m.of(CT).color = "blocks", "#123456"
    m.ws.untag_chords(tid)
    for name in ("c35-chords", "c35-version", "c34m", "c34m", "c35-chords"):        # chords and mute changed too
        counts = m.save(cubase(name))
        t = m.ws.track(tid)
        assert (t.is_chords, t.chord_place, t.color) == (False, None, "#123456"), name
        assert bars(t) == EXPECTED[name] and "untagged" not in counts
        assert [x.name for x in m.ws.tracks] == [x.name for x in cubase(name).tracks]
        assert not any(x.is_chords for x in m.ws.tracks) and m.file[tid].is_chords
    m.ws.tag_chords(tid)
    for name in ("c34m", "c35-chords"):
        m.save(cubase(name))
        t = m.ws.tracks[0]
        assert (t.id, t.is_chords, t.muted, t.chord_export) == (tid, True, False, "blocks")
    m.ws.untag_chords(tid)                                                          # and a second time
    for _ in range(2):
        m.save(cubase("c35-chords"))
        assert not m.ws.track(tid).is_chords


def test_an_untagged_chord_track_keeps_a_mute_made_here():
    m = Mirror(cubase("c34"))
    tid = m.of(CT).id
    m.ws.untag_chords(tid)
    m.ws.track(tid).muted = True
    for name in ("c34", "c34s", "c34"):
        m.save(cubase(name))
        assert m.ws.track(tid).muted and not m.ws.track(tid).is_chords


def test_mirroring_again_tags_a_chord_track_untagged_before():
    m = Mirror(cubase("c34"))
    m.ws.untag_chords(m.of(CT).id)
    m.save(cubase("c34"))
    assert not m.of(CT).is_chords
    assert Mirror(cubase("c34")).of(CT).is_chords


def test_an_untagged_chord_track_is_not_taken_for_a_marker_track_of_its_name():
    """A project with a marker track of chord names called Chord Track too, which then goes."""
    def project(with_markers):
        new = cubase("c34")
        if with_markers:
            new.tracks.insert(0, result(midi(names_track({0: "C", 4: "F"}, CT))).tracks[0])
        return new
    m = Mirror(project(True))
    markers, chord = m.of(CT, 1).id, m.of(CT).id
    assert m.ws.track(chord).is_chords and not m.ws.track(markers).is_chords
    m.ws.untag_chords(chord)
    m.save(project(True))
    assert [t.id for t in m.ws.tracks][:2] == [markers, chord]
    for _ in range(2):
        m.save(project(False))
        assert m.of(CT).id == chord and not m.of(CT).is_chords


def test_a_chord_track_in_place_of_a_muted_part_of_its_name_arrives_unmuted():
    first = result(midi(tune(CT)))
    first.preserve_track_state = first.tracks[0].muted = True
    m = Mirror(first)
    assert m.ws.tracks[0].muted
    m.save(cubase("c34m"))
    assert m.of(CT).is_chords and not m.of(CT).muted


def test_a_marker_track_you_tag_stays_tagged_and_in_order():
    m = Mirror(cubase("c35-markers"))
    names = [t.name for t in m.ws.tracks]
    tid = m.of("Chords").id
    m.ws.tag_chords(tid)
    length = m.of("Chords").clips[0].length
    for _ in range(3):
        m.save(cubase("c35-markers"))
        t = m.ws.tracks[0]
        assert (t.id, t.is_chords, t.clips[0].length) == (tid, True, length)
        assert [t.name for t in m.ws.tracks[1:]] == ["Bass", "Bass", "Sections", "Sections"]
    assert length == 64                                                      # the song's end, not the last marker's
    m.ws.untag_chords(tid)
    assert [t.name for t in m.ws.tracks] == names
    m.save(cubase("c35-markers"))
    assert not m.of("Chords").is_chords and m.of("Chords").clips[0].length == 60       # its own length again


def test_chord_tracks_keep_their_order_and_a_new_one_goes_after_them():
    one, two = names_track({0: "C", 4: "F"}, "One"), names_track({0: "Am", 4: "G"}, "Two")
    m = Mirror(result(midi(one, tune("Bass"), two)))
    for name in ("Two", "One"):
        m.ws.tag_chords(m.of(name).id)
    for tracks, order in (((one, tune("Bass"), two), ["Two", "One", "Bass"]),
                          ((tune("New"), one, tune("Bass"), two), ["Two", "One", "New", "Bass"])):
        m.save(result(midi(*tracks)))
        assert [t.name for t in m.ws.tracks] == order
    m.ws.untag_chords(m.of("Two").id)
    m.ws.untag_chords(m.of("One").id)
    assert [t.name for t in m.ws.tracks] == ["New", "One", "Bass", "Two"]           # where the file has them now


# -- which track is which ----------------------------------------------------------

CHORDS_A, CHORDS_B = names_track({0: "C", 4: "F"}), names_track({0: "Am", 4: "G"})
WORDS, NOTES = names_track({0: "Verse", 4: "Chorus"}), tune("Chords")


def pairing(first, second, tag):
    """Tag the ``tag``-th track of ``first`` (all called "Chords"), save ``second``, and give, for each of its
    tracks, which of the first's it became."""
    m = Mirror(result(midi(*first)))
    ids = [t.id for t in m.ws.tracks]
    m.ws.tag_chords(ids[tag])
    chord = ids[tag]
    counts = m.save(result(midi(*second)))
    place = [ids.index(t.id) if t.id in ids else None for t in m.ws.tracks_in_place()]
    return place, m.ws.track(chord) is not None and m.ws.track(chord).is_chords, "untagged" in counts


@pytest.mark.parametrize("first, tag, second, want, still, told", [
    ((NOTES, CHORDS_A), 1, (NOTES, CHORDS_A), [0, 1], True, False),
    ((CHORDS_A, NOTES), 0, (CHORDS_A, NOTES), [0, 1], True, False),
    ((NOTES, CHORDS_A), 1, (CHORDS_A, NOTES), [1, 0], True, False),             # changed places in the file
    ((NOTES, CHORDS_A), 1, (CHORDS_B,), [1], True, False),                      # the notes have gone
    ((CHORDS_A, NOTES), 0, (NOTES,), [1], False, False),                        # the chords have gone
    ((CHORDS_A, CHORDS_B), 1, (CHORDS_A, CHORDS_B), [0, 1], True, False),       # two that could be; one tagged
    ((WORDS, CHORDS_A), 1, (WORDS, CHORDS_A), [0, 1], True, False),
    ((CHORDS_A, CHORDS_B), 1, (CHORDS_A,), [1], True, False),                   # the tagged one goes first
    ((NOTES, CHORDS_A), 1, (NOTES, NOTES), [0, 1], False, True),                # and came back with notes
    ((WORDS, CHORDS_A), 1, (WORDS, WORDS), [0, 1], True, False),                # and fell below 75% names
])
def test_same_named_tracks_do_not_swap(first, tag, second, want, still, told):
    assert pairing(first, second, tag) == (want, still, told)


def test_nothing_changes_without_a_chord_track():
    """The same pairing as the rule it had before, for every order of four same-named tracks."""
    four = (NOTES, CHORDS_A, WORDS, tune("Bass"))
    for second in permutations(four, 3):
        m = Mirror(result(midi(*four)))
        old = list(m.ws.tracks)
        new = result(midi(*second))
        was = assign_tracks(old, Track("", "", "", []), [t.name for t in new.tracks], "", lambda t: track_songs(m.ws, t))
        m.save(new)
        assert [t.id for t in m.ws.tracks][:3] == [o.id for o in was]


def test_a_chord_track_elsewhere_does_not_change_how_ordinary_tracks_pair():
    other = names_track({0: "Dm"}, "Other")
    m = Mirror(result(midi(NOTES, CHORDS_A, other)))
    ids = [t.id for t in m.ws.tracks]
    m.ws.tag_chords(ids[2])
    m.save(result(midi(CHORDS_A, NOTES, other)))                # both ordinary: in order, as ever
    assert [t.id for t in m.ws.tracks_in_place()] == ids


# -- coming back as something else -------------------------------------------------

LYRIC = (960, mido.MetaMessage("lyrics", text="la"))
SYSEX = (960, mido.Message("sysex", data=(1, 2)))


@pytest.mark.parametrize("extra, what", [(note(0, 60, 0, PPQ), "notes"), ([(960, cc(0, 1, 5))], "controllers"),
                                         ([SYSEX], "SysEx"), ([LYRIC], "lyrics")])
def test_back_with_something_a_chord_track_cannot_hold(extra, what):
    names = {0: "C", 4: "F"}
    m = Mirror(result(midi(tune("Bass"), names_track(names))))
    tid = m.of("Chords").id
    m.ws.track(tid).color = "#123456"
    m.ws.tag_chords(tid)
    counts = m.save(result(midi(tune("Bass"), names_track(names, extra=extra))))
    t = m.ws.track(tid)
    assert counts["untagged"] == [("Chords", what)] and not t.is_chords and t.chord_place is None
    assert t.color == "#123456" and [t.name for t in m.ws.tracks] == ["Bass", "Chords"]
    assert "untagged" not in m.save(result(midi(tune("Bass"), names_track(names))))       # said once
    assert not m.ws.track(tid).is_chords                                                  # and yours to tag again


def test_back_with_clips_that_overlap():
    m = Mirror(result(midi(tune("Bass"), names_track({0: "C", 4: "F"}))))
    m.ws.tag_chords(m.of("Chords").id)
    new = result(midi(tune("Bass"), names_track({0: "C", 4: "F"})))
    (one,) = new.tracks[1].clips
    new.tracks[1].clips.append(replace(one, id="again", offset=F(2)))
    assert m.save(new)["untagged"] == [("Chords", "overlapping clips")] and not m.of("Chords").is_chords


def test_falling_below_the_names_needed_keeps_the_tag():
    m = Mirror(result(midi(tune("Bass"), names_track({0: "C", 4: "F"}))))
    m.ws.tag_chords(m.of("Chords").id)
    for names in ({0: "Verse", 4: "F", 8: "Bridge"}, {0: "Verse"}, {0: "C"}):
        assert "untagged" not in m.save(result(midi(tune("Bass"), names_track(names))))
        assert m.ws.tracks[0].name == "Chords" and m.ws.tracks[0].is_chords
    assert spans(m.ws.tracks[0]) == [(0, 16, "C")]


# -- the window --------------------------------------------------------------------

def by(w, name):
    return next(t for t in w.ctl.ws.tracks if t.name == name)


def menu(w, name):
    return w.track_panel.header(by(w, name).id)._build_color_menu()


def item(m, text):
    return next(a for a in m.actions() if a.text() == text)


def file_of(name):
    return (FIX / f"{name}.cpr").read_bytes()


def exported(w):
    return [t.name for r in w.ctl.build_exports() for t in r.midi.tracks[1:]]


def test_the_window_mirrors_a_muted_chord_track(mirror, win):
    m = mirror(file_of("c34m"))
    for name in (None, "c34", "c34m", "c34s", "c34m"):
        if name:
            m.saved(file_of(name))
        chord, scales = win.ctl.ws.tracks
        head = win.track_panel.header(chord.id)
        muted = name in (None, "c34m")
        assert chord.is_chords and not chord.muted and head.chords_tag.isVisibleTo(head) and scales.muted == muted
        assert CT in exported(win) and (SCALES in exported(win)) != muted
        assert win.a_sync_mutes.isEnabled() == win.ctl.ms_differs(chord.id) == muted
    assert not win.ctl.can_undo()


@pytest.mark.parametrize("how", ["track", "all"])
def test_following_the_file_puts_cubases_mute_back(mirror, win, how):
    m = mirror(file_of("c34m"))
    if how == "track":
        item(menu(win, CT), "Follow File's Mute/Solo").trigger()
    else:
        win.a_sync_mutes.trigger()
    assert by(win, CT).muted and by(win, CT).is_chords and not win.a_sync_mutes.isEnabled()
    m.saved(file_of("c34"))
    m.saved(file_of("c34m"))
    assert not by(win, CT).muted                    # unmuted by the save between, and a save never mutes it
    win.a_sync_mutes.trigger()
    win.ctl.apply_mirror(cubase("c34m"))             # chosen here, so the same file again leaves it
    assert by(win, CT).muted


def test_the_menu_while_mirroring(mirror, win):
    m = mirror(file_of("c35-markers"))
    was = [t.name for t in win.ctl.ws.tracks]
    grey = item(menu(win, "Bass"), "Chord Track")
    assert not grey.isEnabled() and "notes" in grey.toolTip()
    assert not item(menu(win, "Sections"), "Chord Track").isEnabled()
    tick = item(menu(win, "Chords"), "Chord Track")
    assert tick.isEnabled() and not tick.isChecked()
    tick.trigger()
    assert win.ctl.ws.tracks[0].name == "Chords" and win.ctl.ws.tracks[0].is_chords
    item(item(menu(win, "Chords"), "Export Chords As").menu(), "Both").trigger()
    assert not win.ctl.can_undo() and not win.ctl.can_redo() and not win.ctl._undo
    for name in ("c35-chords", "c35-markers"):                  # its track goes, and with it what was set on it
        m.saved(file_of(name))
    assert not by(win, "Chords").is_chords
    win.ctl.set_chord_track(by(win, "Chords").id, True)
    win.ctl.set_chord_export(by(win, "Chords").id, "both")
    for _ in range(3):
        win.ctl.apply_mirror(cubase("c35-markers"))
        QApplication.processEvents()
        t = win.ctl.ws.tracks[0]
        assert (t.name, t.is_chords, t.chord_export) == ("Chords", True, "both")
        texts = [a.text() for a in menu(win, "Chords").actions() if a.text()]
        assert texts == ["Follow File's Mute/Solo", "Chord Track", "Export Chords As", "Save This Track…",
                         "Save Track Ranges (concatenated)…", "Source Info…"]
        assert exported(win)[:2] == ["Chords", "Chords (notes)"]
    item(menu(win, "Chords"), "Chord Track").trigger()
    assert [t.name for t in win.ctl.ws.tracks] == was and not win.ctl._undo


def test_an_untag_in_the_window_lasts_over_the_saves(mirror, win):
    m = mirror(file_of("c34m"))
    tid = by(win, CT).id
    item(menu(win, CT), "Chord Track").trigger()
    for name in ("c34", "c34m", "c34t", "c34m"):
        m.saved(file_of(name))
        t = by(win, CT)
        head = win.track_panel.header(tid)
        tick = item(menu(win, CT), "Chord Track")
        assert t.id == tid and not t.is_chords and not head.chords_tag.isVisibleTo(head)
        assert tick.isEnabled() and not tick.isChecked() and "ordinary track" not in m.status()
    tick.trigger()
    for name in ("c34", "c34m"):
        m.saved(file_of(name))
        t = win.ctl.ws.tracks[0]
        assert (t.id, t.is_chords, t.muted) == (tid, True, False)
    item(menu(win, CT), "Chord Track").trigger()
    m.saved(file_of("c34"))
    assert not by(win, CT).is_chords
    win.unmirror()
    mirror(file_of("c34"))                          # mirrored afresh, so it arrives tagged
    assert by(win, CT).is_chords


def test_edits_to_a_chord_track_stay_blocked(mirror, win):
    mirror(file_of("c35-chords"))
    ctl, chord = win.ctl, win.ctl.ws.tracks[0]
    clip, before = chord.clips[0], plain_state(win.ctl.ws)
    for edit in (lambda: ctl.move_clip_live(clip.id, F(3)), lambda: ctl.trim_clip_live(clip.id, "end", F(8)),
                 lambda: ctl.split_clip(clip.id, F(8)), lambda: ctl.toggle_clip_mute(clip.id),
                 lambda: ctl.delete_clip(clip.id), lambda: ctl.duplicate_clip(clip.id),
                 lambda: ctl.move_clip_to_track(clip.id, None), lambda: ctl.rename_track(chord.id, "X"),
                 lambda: ctl.set_export_channel(chord.id, 3), lambda: ctl.move_track(chord.id, 2),
                 lambda: ctl.remove_track(chord.id)):
        edit()
        assert plain_state(ctl.ws) == before


def test_the_status_bar_says_a_track_came_back_with_notes(mirror, win):
    names = {0: "C", 4: "F"}
    m = mirror(midi(tune("Bass"), names_track(names)), "song.mid")
    win.ctl.set_chord_track(by(win, "Chords").id, True)
    m.saved(midi(tune("Bass"), names_track(names, extra=note(0, 60, 0, PPQ))))
    assert "“Chords” is an ordinary track again: it came back with notes" in m.status()
    assert not by(win, "Chords").is_chords
    head = win.track_panel.header(by(win, "Chords").id)
    assert not head.chords_tag.isVisibleTo(head)
    m.saved(midi(tune("Bass", 61), names_track(names, extra=note(0, 60, 0, PPQ))))
    assert "ordinary track" not in m.status()


def test_a_choice_made_in_a_menu_a_save_landed_under(mirror, win):
    names = {0: "C", 4: "F"}
    m = mirror(midi(tune("Bass"), names_track(names)), "song.mid")
    tick = item(menu(win, "Chords"), "Chord Track")
    m.saved(midi(tune("Bass"), names_track(names, extra=note(0, 60, 0, PPQ))))
    tick.trigger()
    assert not by(win, "Chords").is_chords and "notes" in m.status()


def test_after_unmirroring_the_chord_track_can_be_edited_with_undo(mirror, win):
    m = mirror(file_of("c35-chords"))
    m.saved(file_of("c35-version"))
    win.unmirror()
    ctl, tid = win.ctl, win.ctl.ws.tracks[0].id
    ctl.set_chord_track(tid, False)
    assert [t.name for t in ctl.ws.tracks] == ["MIDI 01", CT, SCALES]
    ctl.undo()
    assert ctl.ws.tracks[0].id == tid and ctl.ws.tracks[0].is_chords
    QApplication.processEvents()
