"""The tempo map starts where its file was dropped (docs/APP.md, "Tracks and workspace")."""
from fractions import Fraction as F
from pathlib import Path

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QMenu  # noqa: E402

from helpers import abs_events, conductor, note, notes_of, smf, track  # noqa: E402
from test_ui_assembly import app, win  # noqa: E402,F401

from midi_interchange.core.document import Workspace  # noqa: E402
from midi_interchange.core.export_smf import ExportMode, ExportOptions, build_exports  # noqa: E402
from midi_interchange.core.import_reason import import_reason  # noqa: E402
from midi_interchange.core.import_smf import import_smf_bytes  # noqa: E402
from midi_interchange.core.placement import Placement, place_imports  # noqa: E402
from midi_interchange.core.ranges import Range  # noqa: E402
from midi_interchange.core.session import Session, decode, encode  # noqa: E402
from midi_interchange.interchange.payload import Payload  # noqa: E402

SAMPLES = Path(__file__).parents[1] / "samples"
CUBASE = SAMPLES / "project-cubase-phases/Tier 6/Cubase 16"


def made(tempos=((0, 120),), sigs=((0, 4, 4),), beats=32, name="Part") -> bytes:
    """A file with a note on every beat. Changes are given as (beat, ...)."""
    notes = [e for b in range(beats) for e in note(0, 60, b * 480, 480)]
    head = [conductor(480, [(b * 480, bpm) for b, bpm in tempos],
                      [(b * 480, n, d) for b, n, d in sigs])] if tempos or sigs else []
    return smf([*head, track(notes, name)])


TEMPO_CHANGE = made(((0, 90), (16, 140)))
SIG_CHANGE = made(sigs=((0, 4, 4), (8, 3, 4)))
WALTZ = made(((0, 135),), ((0, 3, 4),), 12, "Waltz")
NO_MAP = made((), (), 8, "Plain")


def clip_file(letter: str) -> bytes:
    """One of the owner's clips, dragged from Cubase."""
    path = CUBASE / f"{letter}.mid"
    if not path.exists():
        pytest.skip("the Cubase clips aren't here")
    return path.read_bytes()


def drop(ws, at, *files, end_to_end=False):
    parsed = [import_smf_bytes(data, f"{i}.mid") for i, data in enumerate(files)]
    return place_imports(ws, parsed, Placement(F(at), end_to_end=end_to_end))


def tempos(ws):
    return [(c.time, round(c.bpm)) for c in ws.tempo_map.effective_tempos()]


def sigs(ws):
    return [(c.time, c.numerator) for c in ws.tempo_map.effective_timesigs()]


def starts(ws):
    return [ws.tempo_map.format_bbt(c.start) for t in ws.tracks for c in t.clips]


def remove_all(ws):
    for t in list(ws.tracks):
        ws.remove_track(t.id)


# ------------------------------------------------------------------ the first file
@pytest.mark.parametrize("letter,sig", [("A", 4), ("B", 4), ("C", 4), ("D", 3)])
def test_a_cubase_clip_dropped_first_at_bar_5_is_at_bar_5(letter, sig):
    ws = Workspace()
    drop(ws, 16, clip_file(letter))
    own = ws.sources[0].tempo_map
    assert starts(ws) == ["5.1.000"] and sigs(ws) == [(0, sig)]
    assert tempos(ws) == [(0, round(own.effective_tempos()[0].bpm))]


def test_later_tempo_changes_stay_with_the_notes():
    ws = Workspace()
    drop(ws, 16, TEMPO_CHANGE)
    assert tempos(ws) == [(0, 90), (32, 140)] and starts(ws) == ["5.1.000"]
    clip, own = ws.tracks[0].clips[0], ws.sources[0].tempo_map
    length = ws.tempo_map.seconds_at(clip.end) - ws.tempo_map.seconds_at(clip.start)
    assert length == pytest.approx(own.seconds_at(F(32))) == pytest.approx(17.5, abs=0.05)


def test_a_later_time_signature_moves_with_the_file():
    ws = Workspace()
    drop(ws, 16, SIG_CHANGE)
    assert starts(ws) == ["5.1.000"] and sigs(ws) == [(0, 4), (24, 3)]
    assert ws.tempo_map.format_bbt(F(24)) == "7.1.000"


def test_dropped_partway_through_a_bar():
    ws = Workspace()
    drop(ws, 18, TEMPO_CHANGE)
    assert starts(ws) == ["5.3.000"] and sigs(ws) == [(0, 4)]
    assert tempos(ws) == [(0, 90), (34, 140)]               # with the same note as in the file
    ws = Workspace()
    drop(ws, 18, SIG_CHANGE)
    assert sigs(ws) == [(0, 4), (26, 3)]
    assert [b[1:3] for b in ws.tempo_map.bars(F(20), F(32))] == [(20, 24), (24, 26), (26, 29), (29, 32)]


@pytest.mark.parametrize("at,shown", [(16, "5.1.000"), (18, "5.3.000"), (19, "6.1.000"), (F(33, 2), "5.1.240")])
def test_the_bar_and_beat_are_kept_in_an_empty_workspace(at, shown):
    ws = Workspace()
    drop(ws, at, WALTZ)
    assert starts(ws) == [shown] and sigs(ws) == [(0, 3)]   # 3/4 has no beat 4: it runs into the next bar


def test_the_beat_number_is_kept_when_the_beats_differ_in_length():
    ws = Workspace()
    drop(ws, 18, made(sigs=((0, 6, 8),)))
    assert starts(ws) == ["5.3.000"]


@pytest.mark.parametrize("data", [TEMPO_CHANGE, SIG_CHANGE, WALTZ, NO_MAP])
def test_at_bar_1_the_map_is_the_files_own(data):
    ws = Workspace()
    drop(ws, 0, data)
    assert ws.tempo_map == ws.sources[0].tempo_map
    assert starts(ws) == ["1.1.000"]


@pytest.mark.parametrize("name", ["r17.reason", "r19.reason"])       # the second also changes time signature
def test_a_reason_song_with_tempo_changes(name):
    song = import_reason(str(SAMPLES / "reason-probe" / name), name)
    source, tracks = song
    own = source.tempo_map
    assert len(own.tempos) > 1
    before = [c.start for t in tracks for c in t.clips]
    ws = Workspace()
    place_imports(ws, [song], Placement(F(16)))
    at = 4 * own.effective_timesigs()[0].bar_length
    assert ws.sources[0].tempo_map == own and ws.sources[0].landed_at == at
    assert ws.tempo_map.effective_tempos()[0] == own.effective_tempos()[0]
    assert ([(c.time, c.us_per_beat) for c in ws.tempo_map.effective_tempos()[1:]]
            == [(c.time + at, c.us_per_beat) for c in own.effective_tempos()[1:]])
    assert ([(c.time, c.numerator) for c in ws.tempo_map.timesigs[1:]]
            == [(c.time + at, c.numerator) for c in own.timesigs[1:]])
    assert [c.start for t in ws.tracks for c in t.clips] == [s + at for s in before]


# ------------------------------------------------------------------ choosing a map
def test_choosing_a_map_ties_it_to_its_files_bar_and_back():
    ws = Workspace()
    drop(ws, 0, made())
    drop(ws, 16, WALTZ)
    first, undo = ws.tempo_map, ws.snapshot()
    ws.adopt_tempo_map(ws.sources[1].id)
    assert sigs(ws) == [(0, 3), (16, 3)] and tempos(ws) == [(0, 135)]
    assert starts(ws) == ["1.1.000", "7.1.000"]             # a bar starts where the file does, after a short one
    assert [b[1:3] for b in ws.tempo_map.bars(F(12), F(19))] == [(12, 15), (15, 16), (16, 19)]
    chosen = ws.snapshot()
    ws.adopt_tempo_map(ws.sources[0].id)
    assert ws.tempo_map == first
    ws.restore(chosen)
    assert starts(ws)[1] == "7.1.000"
    ws.restore(undo)
    assert ws.tempo_map == first


def test_a_file_dropped_among_clips_without_a_map_keeps_its_beat():
    ws = Workspace()
    drop(ws, 0, NO_MAP)
    drop(ws, 16, WALTZ)
    assert ws.tracks[1].clips[0].start == 16 and sigs(ws) == [(0, 3), (16, 3)]


def test_moving_the_clip_later_does_not_move_the_map():
    ws = Workspace()
    drop(ws, 16, TEMPO_CHANGE)
    ws.tracks[0].clips[0].set_start(F(4))
    ws.adopt_tempo_map(ws.sources[0].id)
    assert tempos(ws) == [(0, 90), (32, 140)]


def test_the_differs_note_compares_the_files_own_maps():
    ws = Workspace()
    drop(ws, 16, TEMPO_CHANGE)
    assert drop(ws, 64, TEMPO_CHANGE)[0] == []
    assert "tempo map differs" in drop(ws, 64, WALTZ)[0][0]


# ------------------------------------------------------------------ several files
def test_several_files_at_the_cursor_use_the_first_map_for_the_bar():
    for files in ((NO_MAP, WALTZ), (WALTZ, NO_MAP)):
        ws = Workspace()
        drop(ws, 16, *files)
        assert starts(ws) == ["5.1.000", "5.1.000"] and sigs(ws) == [(0, 3)]


def test_end_to_end_counts_bars_in_the_new_map_when_the_first_file_has_none():
    ws = Workspace()
    _notes, stats = drop(ws, 16, NO_MAP, WALTZ, end_to_end=True)
    assert stats["time"] == 12 and [c.start for c in ws.tracks[0].clips] == [12, 20]
    assert sigs(ws) == [(0, 3)]                             # no bar restarted: the file is partway through one
    assert starts(ws) == ["5.1.000", "7.3.000"]


def test_end_to_end_ties_each_file_to_where_it_lands():
    ws = Workspace()
    drop(ws, 16, made(), WALTZ, TEMPO_CHANGE, end_to_end=True)
    assert [s.landed_at for s in ws.sources] == [16, 48, 60]
    ws.adopt_tempo_map(ws.sources[2].id)
    assert tempos(ws) == [(0, 90), (76, 140)]
    ws.adopt_tempo_map(ws.sources[1].id)
    assert sigs(ws) == [(0, 3)]                             # beat 48 is a bar line in 3/4 already


def test_a_file_with_only_a_tempo_map_sets_it_for_the_files_dropped_with_it():
    only_map = smf([conductor(480, ((0, 90),))])
    ws = Workspace()
    drop(ws, 0, only_map, WALTZ)
    assert tempos(ws) == [(0, 90)] and sigs(ws) == [(0, 4)]


# ------------------------------------------------------------------ an emptied workspace
def test_the_next_import_sets_the_map_once_the_clips_have_gone():
    ws = Workspace()
    drop(ws, 16, TEMPO_CHANGE)
    remove_all(ws)
    assert tempos(ws) == [(0, 90), (32, 140)]               # it stays on the ruler until then
    before = ws.snapshot()
    drop(ws, 32, TEMPO_CHANGE)
    assert tempos(ws) == [(0, 90), (48, 140)] and starts(ws) == ["9.1.000"]
    assert len(ws.sources) == 1
    ws.restore(before)
    assert tempos(ws) == [(0, 90), (32, 140)] and len(ws.sources) == 1


def test_the_bar_is_read_from_the_old_ruler():
    ws = Workspace()
    drop(ws, 0, WALTZ)
    remove_all(ws)
    drop(ws, 12, made())                                    # bar 5 in 3/4
    assert starts(ws) == ["5.1.000"] and ws.tracks[0].clips[0].start == 16


def test_a_file_without_a_map_returns_an_emptied_workspace_to_the_default():
    ws = Workspace()
    drop(ws, 0, WALTZ)
    remove_all(ws)
    drop(ws, 12, NO_MAP)
    assert ws.tempo_source_id is None and tempos(ws) == [(0, 120)] and sigs(ws) == [(0, 4)]
    assert starts(ws) == ["5.1.000"] and len(ws.sources) == 1


@pytest.mark.parametrize("emptied", [False, True])
def test_with_ranges_drawn_the_file_keeps_its_beat(emptied):
    ws = Workspace()
    if emptied:
        drop(ws, 0, TEMPO_CHANGE)
        remove_all(ws)
    ws.ranges = [Range(F(16), F(20), "Verse")]
    drop(ws, 16, WALTZ)
    assert ws.tracks[0].clips[0].start == ws.ranges[0].start == 16
    assert sigs(ws) == [(0, 3), (16, 3)] and tempos(ws) == [(0, 135)]


TEMPO_ONLY = smf([conductor(480, [(0, 90), (16 * 480, 140)], [(0, 3, 4)])])


def test_a_file_with_only_a_tempo_map_keeps_it_for_the_next_file():
    ws = Workspace()
    drop(ws, 0, TEMPO_ONLY)
    assert not ws.tracks and tempos(ws) == [(0, 90), (16, 140)]
    for at in (12, 24):                                     # bars 5 and 9 in 3/4
        notes, _stats = drop(ws, at, made())                # 120 BPM and 4/4
        assert ws.tracks[0].clips[0].start == at and len(notes) == 1
        assert tempos(ws) == [(0, 90), (16, 140)] and sigs(ws) == [(0, 3)]
        remove_all(ws)                                      # it stays when those clips have gone, too


def test_a_file_with_only_a_tempo_map_keeps_it_after_reopening():
    ws = Workspace()
    drop(ws, 0, TEMPO_ONLY)
    restored = Workspace()
    restored.restore(decode(encode(Session(ws.snapshot(), {}))).workspace)
    drop(restored, 12, made())
    assert tempos(restored) == [(0, 90), (16, 140)]


def test_another_map_chosen_over_a_tempo_only_one_goes_with_its_clips():
    ws = Workspace()
    drop(ws, 0, TEMPO_ONLY)
    drop(ws, 0, made())
    ws.adopt_tempo_map(ws.sources[1].id)
    remove_all(ws)
    drop(ws, 0, WALTZ)
    assert tempos(ws) == [(0, 135)]


def test_replacing_the_only_clip_keeps_the_map():
    ws = Workspace()
    drop(ws, 0, TEMPO_CHANGE)
    parsed = import_smf_bytes(made(((0, 70),)), "again.mid")
    _notes, stats = place_imports(ws, [parsed], Placement(target_track_id=ws.tracks[0].id))
    assert stats["replaced"] == 1 and tempos(ws) == [(0, 90), (16, 140)]


# ------------------------------------------------------------------ exports
def exported(ws, mode, *ranges):
    ws.ranges = [Range(F(a), F(b)) for a, b in ranges]
    (result,) = build_exports(ws, ExportOptions(mode=mode))
    return result.midi


def head(mf):
    events = abs_events(mf.tracks[0], mf.ticks_per_beat)
    return ([(t, round(60e6 / m.tempo)) for t, m in events if m.type == "set_tempo"],
            [(t, m.numerator) for t, m in events if m.type == "time_signature"])


def test_exports_of_a_file_dropped_at_bar_5():
    ws = Workspace()
    drop(ws, 16, TEMPO_CHANGE)
    whole = exported(ws, ExportMode.WHOLE)
    assert head(whole) == ([(0, 90), (32, 140)], [(0, 4)])
    assert notes_of(whole.tracks[1], whole.ticks_per_beat)[0][0] == 16
    assert head(exported(ws, ExportMode.PRESERVE, (16, 48))) == ([(0, 90), (32, 140)], [(0, 4)])
    assert head(exported(ws, ExportMode.REBASE, (16, 48))) == ([(0, 90), (16, 140)], [(0, 4)])


def with_restarted_bar():
    ws = Workspace()
    drop(ws, 0, made())
    drop(ws, 16, WALTZ)
    ws.adopt_tempo_map(ws.sources[1].id)
    return ws


def test_rebased_and_joined_exports_write_a_restarted_bar():
    ws = with_restarted_bar()
    assert head(exported(ws, ExportMode.REBASE, (12, 28)))[1] == [(0, 3), (4, 3)]
    assert head(exported(ws, ExportMode.SEPARATE, (12, 28)))[1] == [(0, 3), (4, 3)]
    assert head(exported(ws, ExportMode.REBASE, (0, 3), (12, 28)))[1] == [(0, 3), (3, 3), (7, 3)]
    assert head(exported(ws, ExportMode.WHOLE))[1] == [(0, 3), (16, 3)]
    assert head(exported(ws, ExportMode.REBASE, (16, 28)))[1] == [(0, 3)]


def test_a_repeated_time_signature_on_a_bar_line_is_still_left_out():
    ws = Workspace()
    drop(ws, 0, made(sigs=((0, 3, 4), (12, 3, 4), (18, 4, 4), (26, 4, 4))))
    assert head(exported(ws, ExportMode.REBASE, (1, 32)))[1] == [(0, 3), (17, 4)]


# ------------------------------------------------------------------ the app
def say(win):
    said = []
    win.ctl.message.connect(said.append)
    return said


def import_at(win, at, data, name="d.mid"):
    win.ctl.import_payloads([Payload(name, data)], Placement(F(at)))


def menu_texts(win):
    menu = QMenu()
    win._fill_tempo_menu(menu)
    return [a.text() for a in menu.actions()]


def test_the_message_gives_the_bar_it_landed_at_and_undo_clears_it(win):
    win.ctl.new_document()
    said = say(win)
    import_at(win, 16, WALTZ)
    assert "at 5.1.000" in said[-1]
    win.ctl.undo()
    assert win.ctl.ws.tempo_map.is_empty and not win.ctl.ws.tracks
    win.ctl.redo()
    assert sigs(win.ctl.ws) == [(0, 3)] and starts(win.ctl.ws) == ["5.1.000"]


def test_the_menu_gives_the_bar_when_it_is_not_bar_1(win):
    win.ctl.new_document()
    import_at(win, 0, made(), "a.mid")
    import_at(win, 16, TEMPO_CHANGE, "b.mid")
    import_at(win, 32, TEMPO_CHANGE, "b.mid")
    import_at(win, 2, WALTZ, "in bar 1.mid")
    texts = menu_texts(win)
    assert [t.partition("4/4")[2] for t in texts[:3]] == ["", " (+1 changes), at bar 5", " (+1 changes), at bar 9"]
    assert texts[3].endswith("3/4")
    win.ctl.adopt_tempo(win.ctl.ws.sources[3].id)           # bars are now counted in 3/4, from beat 2 of bar 1
    bar = win.ctl.ws.tempo_map.to_bbt(F(16))[0]
    assert menu_texts(win)[1].endswith(f"at bar {bar}") and bar == 6
    win.ctl.undo()
    assert menu_texts(win) == texts


def test_choosing_a_map_and_emptying_undo_step_by_step(win):
    ctl, ws = win.ctl, win.ctl.ws
    ctl.new_document()
    import_at(win, 0, made(), "a.mid")
    import_at(win, 16, WALTZ)
    maps = [ws.tempo_map]
    ctl.adopt_tempo(ws.sources[1].id)
    maps.append(ws.tempo_map)
    ctl.adopt_tempo(ws.sources[0].id)
    assert ws.tempo_map == maps[0]
    ctl.undo()
    assert ws.tempo_map == maps[1]
    ctl.undo()
    assert ws.tempo_map == maps[0]
    for t in list(ws.tracks):
        ctl.remove_track(t.id)
    changed = []
    ctl.tempoChanged.connect(lambda: changed.append(1))
    import_at(win, 16, NO_MAP)
    assert changed and ws.tempo_map.is_empty
    ctl.undo()
    assert ws.tempo_map == maps[0] and not ws.tracks
