"""Files dropped where there are chord tracks: which track the chords join, when they get one of their own,
and end to end (docs/plans/0.6.0/chord-track.md, "Tracks and workspace")."""
from __future__ import annotations

import random
from fractions import Fraction as F
from itertools import permutations

import mido
import pytest

from helpers import cc, conductor, note, smf, track
from test_chord_export import marks
from test_import_cubase_chords import FIX, read

from midi_interchange.core import chords
from midi_interchange.core.document import Workspace
from midi_interchange.core.import_result import ImportResult
from midi_interchange.core.import_smf import import_smf_bytes
from midi_interchange.core.placement import Placement, place_imports, plan_drop

PPQ = 480
CT, SCALES = "Chord Track", "Chord Track (scales)"
TWO = {0: "C", 4: "F"}


def names_track(names, name="Chords", kind="marker", extra=()):
    return track([*marks(names, kind), *extra], name)


def tune(name="Bass", beats=16, pitch=40):
    return track(note(0, pitch, 0, beats * PPQ), name)


def file(*tracks, title=None):
    head = conductor(PPQ)
    if title:
        head.insert(0, mido.MetaMessage("track_name", name=title))
    return ImportResult(*import_smf_bytes(smf([head, *tracks]), "song.mid"))


def cubase(name):
    return read(FIX / f"{name}.cpr")[2]


def start(*files, tag=("Chords",)):
    ws = Workspace()
    for f in files or (file(names_track(TWO), tune()),):
        place_imports(ws, [f], Placement())
    for t in [t for t in ws.tracks if t.name in tag]:
        ws.tag_chords(t.id)
    return ws


def of(ws, name, nth=0):
    return [t for t in ws.tracks if t.name == name][nth]


def places(t):
    return sorted((c.start, c.end) for c in t.clips)


def drop(ws, files, on, at=0, **kw):
    """Drop, after checking that the plan changes nothing and says what the drop then does."""
    files = files if isinstance(files, list) else [files]
    placement = Placement(F(at), on.id, **kw)
    before = repr((ws.tracks, [f.tracks for f in files]))
    plan = plan_drop(ws, files, placement)
    assert repr((ws.tracks, [f.tracks for f in files])) == before
    old, onto = {t.id for t in ws.tracks}, [t.name for t in plan.onto()]
    _, stats = place_imports(ws, files, placement)
    assert stats["onto_names"] == onto and stats["overlap"] == plan.overlap
    assert sorted(t.name for t in ws.tracks if t.id not in old) == sorted(plan.new_names)
    sound(ws)
    return plan, stats


def sound(ws):
    """What must hold whatever was dropped."""
    assert [t.is_chords for t in ws.tracks] == sorted((t.is_chords for t in ws.tracks), reverse=True)
    for t in ws.tracks:
        if t.is_chords:
            assert not ws.clips_overlap(t) and chords.unwelcome(t.clips) is None
            assert all(c.end > c.start for c in t.clips)


# -- joining -----------------------------------------------------------------------

def test_a_files_chords_join_the_chord_track_with_their_last_chord_made_longer():
    ws = start()
    chord, bass = of(ws, "Chords"), of(ws, "Bass")
    _, stats = drop(ws, file(names_track({0: "Dm", 4: "G"}), tune()), chord, 16)
    assert places(chord) == [(0, 16), (16, 32)] and places(bass) == [(0, 16), (16, 32)]
    assert [(s.start, s.end, s.label) for s in chords.track_spans(chord)] == [
        (0, 4, "C"), (4, 16, "F"), (16, 20, "Dm"), (20, 32, "G")]
    assert (stats["onto_existing"], stats["new_tracks"], stats["replaced"]) == (2, 0, 0) and len(ws.tracks) == 2


@pytest.mark.parametrize("names", [TWO, {0: "C"}, {0: "C", 4: "X"}, {2: "C", 4: ["D", "G"]}])
@pytest.mark.parametrize("on", ["Chords", "Bass"])
@pytest.mark.parametrize("beats", [16, 2])             # 2: nothing in the file is later, so one bar
def test_dropping_the_same_file_again_replaces_its_clip(names, on, beats):
    def again():
        return file(names_track(names), tune(beats=beats))
    ws = start(again())
    chord, was = of(ws, "Chords"), places(of(ws, "Chords"))
    for _ in range(2):
        old = chord.clips[0].id
        _, stats = drop(ws, again(), of(ws, on))
        assert stats["replaced"] == 2 and places(chord) == was and chord.clips[0].id != old
    assert len(ws.tracks) == 2


def test_a_last_chord_is_held_back_at_the_next_clip_and_dropping_again_still_replaces():
    ws = start()
    chord = of(ws, "Chords")
    ws.tracks[0].clips[0].set_start(F(26))
    drop(ws, file(names_track(TWO), tune()), chord, 16)
    assert places(chord) == [(16, 26), (26, 42)]
    held = min(chord.clips, key=lambda c: c.start)
    assert held.length == 16                                                # so it can be dragged out later
    _, stats = drop(ws, file(names_track(TWO), tune()), chord, 16)
    assert stats["replaced"] == 2 and places(chord) == [(16, 26), (26, 42)]


def test_comparing_the_full_extent_replaces_a_trimmed_clip():
    for full, tracks in ((True, 1), (False, 2)):
        ws = start()
        of(ws, "Chords").clips[0].trim_end = F(10)
        drop(ws, file(names_track(TWO)), of(ws, "Chords"), compare_full_extent=full)
        # Without the bass the file is 4 beats and a bar long, so it isn't the same clip.
        assert len([t for t in ws.tracks if t.is_chords]) == 2
        ws = start()
        of(ws, "Chords").clips[0].trim_end = F(10)
        drop(ws, file(names_track(TWO), tune()), of(ws, "Chords"), compare_full_extent=full)
        assert len([t for t in ws.tracks if t.is_chords]) == tracks


def test_the_exact_clip_is_looked_for_on_every_chord_track_of_the_name():
    ws = start()
    first = of(ws, "Chords")
    drop(ws, file(names_track({0: "Am", 4: "G", 8: "E"}), tune(beats=12)), first)       # overlaps: a second one
    second = of(ws, "Chords", 1)
    assert places(first) == [(0, 16)] and places(second) == [(0, 12)]
    ws.tracks[0].clips[0].set_start(F(40))                                              # now there's room on the first
    _, stats = drop(ws, file(names_track({0: "Am", 4: "G", 8: "E"}), tune(beats=12)), first)
    assert stats["replaced"] == 2 and places(first) == [(40, 56)] and places(second) == [(0, 12)]


def test_the_first_with_room_is_chosen_the_one_dropped_on_first():
    ws = start()
    first = of(ws, "Chords")
    drop(ws, file(names_track({0: "Am"}), tune(beats=12)), first)
    second = of(ws, "Chords", 1)
    drop(ws, file(names_track({0: "Dm"}), tune(beats=4)), first, 12)                    # only the second has room
    assert places(first) == [(0, 16)] and places(second) == [(0, 12), (12, 16)]
    drop(ws, file(names_track({0: "Dm"}), tune(beats=4)), second, 20)
    drop(ws, file(names_track({0: "Dm"}), tune(beats=4)), of(ws, "Bass"), 24)
    assert (20, 24) in places(second) and (24, 28) in places(first)
    assert len([t for t in ws.tracks if t.is_chords]) == 2


def test_a_song_title_in_the_names_is_ignored():
    ws = start(file(names_track(TWO, "Chords - One"), title="One"), tag=("Chords - One",))
    plan, _ = drop(ws, file(names_track(TWO, "Chords - Two"), title="Two"), ws.tracks[0], 16)
    assert plan.by_song == [[True]] and places(ws.tracks[0]) == [(0, 8), (16, 24)]


def test_a_muted_clip_takes_up_its_space_and_a_muted_track_stays_muted():
    ws = start()
    chord = of(ws, "Chords")
    chord.clips[0].muted = chord.muted = True
    drop(ws, file(names_track({0: "Am"}), tune(beats=8)), chord, 4)
    assert places(chord) == [(0, 16)] and chord.muted and not of(ws, "Chords", 1).muted


# -- no room -----------------------------------------------------------------------

@pytest.mark.parametrize("export", chords.EXPORTS)
def test_chords_that_would_overlap_go_on_a_new_chord_track(export):
    ws = start()
    chord, bass = of(ws, "Chords"), of(ws, "Bass")
    chord.chord_export = export
    plan, stats = drop(ws, file(names_track({0: "Dm", 4: "G"}), tune(), tune("Lead")), chord, 8)
    new = of(ws, "Chords", 1)
    assert places(chord) == [(0, 16)] and places(bass) == [(0, 16), (8, 24)]
    assert (new.is_chords, new.chord_export, places(new)) == (True, export, [(8, 24)])
    assert [t.name for t in ws.tracks] == ["Chords", "Chords", "Bass", "Lead"]
    assert "overlap" in plan.overlap and "“Chords”" in plan.overlap and not plan.no_match
    ws.untag_chords(new.id)
    assert [t.name for t in ws.tracks] == ["Chords", "Bass", "Chords", "Lead"]           # beside the track it came with


def test_a_lone_chord_where_a_clip_starts_does_not_disappear():
    """It would have no length there at all."""
    ws = start()
    drop(ws, file(names_track({0: "Am"}), tune(beats=4)), of(ws, "Chords"))
    assert places(of(ws, "Chords")) == [(0, 16)] and places(of(ws, "Chords", 1)) == [(0, 4)]


def test_two_files_at_once_do_not_overlap_each_other():
    ws = start()
    chord = of(ws, "Chords")
    drop(ws, [file(names_track(TWO), tune()), file(names_track({0: "Am"}), tune())], chord, 16)
    assert places(chord) == [(0, 16), (16, 32)] and places(of(ws, "Chords", 1)) == [(16, 32)]


# -- what can't join ---------------------------------------------------------------

@pytest.mark.parametrize("other, why", [
    (tune("Chords"), "has notes"),
    (names_track(TWO, extra=[(960, cc(0, 1, 5))]), "has controllers"),
    (names_track(TWO, extra=[(960, mido.MetaMessage("lyrics", text="la"))]), "has lyrics"),
    (names_track({0: "Verse", 4: "C"}), "too few chord names")])
@pytest.mark.parametrize("ordinary", [False, True])
def test_a_track_that_could_not_be_tagged_stays_off_and_the_others_still_join(other, why, ordinary):
    ws = start()
    chord, bass = of(ws, "Chords"), of(ws, "Bass")
    plan = plan_drop(ws, [file(other)], Placement(F(16), chord.id))
    assert not plan.onto() and "“Chords” is a chord track" in plan.no_match and why in plan.no_match
    if ordinary:
        place_imports(ws, [file(tune("Chords"))], Placement())
    drop(ws, file(other, tune()), chord, 16)
    assert places(chord) == [(0, 16)] and places(bass) == [(0, 16), (16, 32)]
    mine = of(ws, "Chords", 1)
    assert not mine.is_chords and len(mine.clips) == (2 if ordinary else 1) and len(ws.tracks) == 3


def test_a_notes_track_and_a_chord_track_of_one_name_each_join_their_own():
    for order in permutations((names_track(TWO), tune("Chords"))):
        ws = start(file(names_track(TWO), tune()), file(tune("Chords")), tag=())
        ws.tag_chords(of(ws, "Chords").id)
        for on in ("Bass", "Chords"):
            drop(ws, file(*order, tune()), of(ws, on), 16)
        assert places(of(ws, "Chords")) == places(of(ws, "Chords", 1))[:2] == [(0, 16), (16, 32)] and len(ws.tracks) == 3


def test_dropped_right_on_an_ordinary_track_of_its_name_it_joins_that():
    ws = start(file(names_track(TWO), tune()), file(names_track(TWO)), tag=())
    ws.tag_chords(of(ws, "Chords").id)
    ordinary = of(ws, "Chords", 1)
    drop(ws, file(names_track({0: "Am"}), tune()), ordinary, 16)
    assert places(of(ws, "Chords")) == [(0, 16)] and len(ordinary.clips) == 2
    drop(ws, file(names_track({0: "Am"}), tune()), of(ws, "Bass"), 32)
    assert places(of(ws, "Chords")) == [(0, 16), (32, 48)] and len(ordinary.clips) == 2


def test_a_projects_chord_track_joins_chord_tracks_only():
    ws = start(file(tune("MIDI 01"), names_track(TWO, CT)), tag=())
    here = of(ws, CT)
    plan = plan_drop(ws, [cubase("c34")], Placement(F(0), here.id))
    assert plan.onto() == [] and "a project's chord track can't join" in plan.no_match
    for _ in range(2):
        drop(ws, cubase("c35-chords"), of(ws, "MIDI 01"), 32)
    assert len(here.clips) == 1 and not here.is_chords
    chord = next(t for t in ws.tracks if t.is_chords)
    assert (chord.name, chord.muted, len(chord.clips)) == (CT, False, 1)                # and the second replaced the first
    ws.tag_chords(here.id)
    drop(ws, cubase("c34"), here, 80)
    assert len(here.clips) == 2 and len(chord.clips) == 1


# -- end to end --------------------------------------------------------------------

def test_end_to_end_chord_tracks_line_up_only_with_chord_tracks():
    for order in permutations(("c34", "c35-chords", "notes")):
        ws = Workspace()
        files = [cubase(f) if f != "notes" else file(tune("Lead"), tune("Pad")) for f in order]
        lengths = [max(c.end for t in f.tracks for c in t.clips) for f in files]
        starts = {f: sum(lengths[:i]) for i, f in enumerate(order)}
        place_imports(ws, files, Placement(end_to_end=True))
        sound(ws)
        (chord,) = [t for t in ws.tracks if t.is_chords]
        assert ws.tracks[0] is chord
        assert [c.start for c in chord.clips] == sorted(starts[f] for f in ("c34", "c35-chords"))
        lead = next(t for t in ws.tracks if any(ev.msg.type == "note_on" for c in t.clips for ev in c.events))
        assert not lead.is_chords


def test_end_to_end_ordinary_tracks_line_up_as_ever():
    ws = Workspace()
    place_imports(ws, [file(tune("A"), tune("B")), file(tune("C")), file(tune("D"), tune("E"), tune("F"))],
                  Placement(end_to_end=True))
    assert [(t.name, len(t.clips)) for t in ws.tracks] == [("A", 3), ("B", 2), ("F", 1)]


# -- many drops --------------------------------------------------------------------

@pytest.mark.parametrize("seed", range(6))
def test_nothing_overlaps_after_many_drops(seed):
    rng = random.Random(seed)
    ws = start(file(names_track(TWO), tune()), file(tune("Chords")), cubase("c35-chords"), tag=())
    ws.tag_chords(of(ws, "Chords").id)

    def one():
        if rng.random() < .2:
            return cubase(rng.choice(["c34", "c35-chords"]))
        names = {b: rng.choice(["C", "Am", "X", "G7"]) for b in rng.sample(range(16), rng.randint(1, 4))}
        tracks = [names_track(dict(sorted(names.items()))), tune(beats=rng.choice([2, 8, 20])), tune("Chords")]
        rng.shuffle(tracks)
        return file(*tracks[:rng.randint(1, 3)])

    joined = made = 0
    for _ in range(40):
        plan, _ = drop(ws, [one() for _ in range(rng.choice([1, 1, 2]))], rng.choice(ws.tracks), rng.randrange(0, 120, 2),
                       compare_full_extent=rng.random() < .3)
        joined += len(plan.seats)
        made += len(plan.crowded)
    assert joined > 5 and made > 2
