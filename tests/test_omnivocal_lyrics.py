"""The sounds and held words of lyrics from Cubase projects: what exports keep of them, the Omnivocal lyrics
box, and how the lanes show them. Reading them is tested in test_import_cubase.py.

lyrics-test.cpr has one track with two clips, at beats 4 and 12. Each has words 0, 1, 2, 4 and 6 beats in:
"won", "der", "ful ", "café " (the second clip: "cafe ") and "silent ".
"""
from __future__ import annotations

import shutil
from fractions import Fraction as F
from pathlib import Path

import mido
import pytest

pytest.importorskip("PySide6")

from PySide6.QtGui import QColor  # noqa: E402
from PySide6.QtWidgets import QApplication, QCheckBox, QLabel, QTextEdit  # noqa: E402

from helpers import conductor, note, smf, track  # noqa: E402
from test_mirror_mode import FakeClock, Inline, Mirrored  # noqa: E402
from test_range_drag_out import Drags, drags  # noqa: E402,F401
from test_track_drag_out import Saves, saves  # noqa: E402,F401
from test_ui_assembly import app, win  # noqa: E402,F401

from midi_interchange.core.document import Workspace  # noqa: E402
from midi_interchange.core.events import Event, omnivocal_lyrics, share_sounds  # noqa: E402
from midi_interchange.core.export_smf import ExportMode, ExportOptions, build_exports  # noqa: E402
from midi_interchange.core.ranges import Range  # noqa: E402
from midi_interchange.interchange.payload import Payload  # noqa: E402
from midi_interchange.interchange.readers import payload_from_path, read_payload  # noqa: E402
from midi_interchange.ui import theme  # noqa: E402
from midi_interchange.ui.controller import Controller  # noqa: E402
from midi_interchange.ui.export_panel import start_file_drag  # noqa: E402
from midi_interchange.ui.session import apply_session, capture  # noqa: E402
from midi_interchange.ui.timeline import Timeline, note_rows  # noqa: E402

PHASES = Path(__file__).resolve().parents[1] / "samples/project-cubase-phases"
LYRICS, LYRICS2 = PHASES / "Tier 5/lyrics-test.cpr", PHASES / "Tier 5/lyrics-test-2.cpr"
VOCAL = PHASES / "Verify/vocalfun001(16).cpr"
OWN = ["cat[d ao g]", "[x] ", "plain "]          # lyrics of a MIDI file that has brackets itself


def midi_file(name="Own"):
    ev = [m for i, text in enumerate(OWN) for m in [(i * 480, mido.MetaMessage("lyrics", text=text)),
                                                    *note(0, 60 + i, i * 480, 480)]]
    return Payload("own.mid", smf([conductor(480), track(ev, name)]))


def lyrics(midi):
    """[(beat, text)] of every lyric, over all tracks."""
    out = []
    for t in midi.tracks:
        now = 0
        for m in t:
            now += m.time
            if m.type == "lyrics":
                out.append((F(now, midi.ticks_per_beat), m.text))
    return out


def texts(midi):
    return [text for _, text in lyrics(midi)]


def bare(text):
    """A lyric of the sample without its sounds (none of its words has a bracket of its own)."""
    return text[:text.index("[")] + text[text.index("]") + 1:] if "[" in text else text


def load(w, *payloads):
    w.ctl.new_document()
    w.ctl.import_payloads([payload_from_path(str(p)) if isinstance(p, Path) else p for p in payloads])
    QApplication.processEvents()
    return w.ctl.ws.tracks


# -- what is exported -------------------------------------------------------------------------------
def test_the_sounds_export_only_when_asked():
    ws = Workspace()
    result = read_payload(payload_from_path(str(VOCAL)))
    ws.add_import(result.source, result.tracks)
    off, on = (texts(build_exports(ws, ExportOptions(omnivocal_lyrics=x))[0].midi) for x in (False, True))
    assert not any("[" in x or "-" in x for x in off) and [bare(x) for x in on if bare(x) != " "] == off
    assert len(on) == len(off) + 21 and not any("-" in x for x in on)
    assert on[:3] == ["Living[l ih] ", "[v ih ng] ", "on[aa n] "]
    at = on.index("twin[t w ih ng]")
    assert on[at + 1] == "kle[k ah l] "
    assert ExportOptions().omnivocal_lyrics is False


def test_accents_and_words_without_sounds():
    ws = Workspace()
    for path in (LYRICS, LYRICS2):
        result = read_payload(payload_from_path(str(path)))
        ws.add_import(result.source, result.tracks)
    on = texts(build_exports(ws, ExportOptions(omnivocal_lyrics=True))[0].midi)
    assert "caf\xe9[k ae f] " in on and "cafe[k ah f ey] " in on and "don\x92t[d ow n t] " in on
    assert "歌 ".encode().decode("latin-1") in on


def test_an_empty_bracket_never_exports():
    """A word with brackets of its own and no sounds is held with an empty "[]" after it."""
    data = LYRICS2.read_bytes().replace("歌".encode(), b"[b]")
    result = read_payload(Payload("x.cpr", data))
    ws = Workspace()
    ws.add_import(result.source, result.tracks)
    assert "[b][] " in [e.msg.text for e in ws.tracks[0].clips[0].events if e.msg.type == "lyrics"]
    for on in (False, True):
        assert texts(build_exports(ws, ExportOptions(omnivocal_lyrics=on))[0].midi)[2] == "[b] "


@pytest.mark.parametrize("trim", [False, True])
@pytest.mark.parametrize("mode", list(ExportMode))
def test_a_midi_files_own_brackets_export_unchanged_even_from_a_cubase_track(win, mode, trim):
    ctl = win.ctl
    vocal, own = load(win, LYRICS, midi_file())
    ctl.set_export_mode(mode)
    ctl.set_trim(trim)
    ctl.add_range(F(0), F(20))
    ctl.set_export_mode(mode)
    for moved in (False, True):
        if moved:
            ctl.move_clip_to_track(own.clips[0].id, vocal.id)
            assert len(ctl.ws.tracks) == 1
        for on in (False, True):
            ctl.set_omnivocal_lyrics(on)
            found = texts(ctl.build_exports()[0].midi)
            assert [x for x in found if x in OWN] == OWN
            assert ("won[w ah n]" in found) is on and ("won" in found) is not on


def test_the_setting_follows_the_clip_to_a_midi_files_track(win):
    vocal, own = load(win, LYRICS, midi_file())
    for c in list(vocal.clips):
        win.ctl.move_clip_to_track(c.id, own.id)
    (only,) = win.ctl.ws.tracks
    assert texts(win.ctl.build_exports()[0].midi)[3:5] == ["won", "der"]
    win.ctl.set_omnivocal_lyrics(True)
    assert texts(win.ctl.build_exports()[0].midi)[:5] == [*OWN, "won[w ah n]", "der[d er]"]
    assert only.id in win.ctl.tracks_with_sounds()


@pytest.mark.parametrize("trim", [False, True])
@pytest.mark.parametrize("on", [False, True])
def test_exporting_changes_nothing_in_the_workspace(on, trim):
    result = read_payload(payload_from_path(str(LYRICS)))
    ws = Workspace()
    ws.add_import(result.source, result.tracks)
    ws.duplicate_clip(ws.tracks[0].clips[0].id, F(24))
    ws.ranges = [Range(F(4), F(10)), Range(F(5), F(30))]
    clips = list(ws.tracks[0].clips)
    before = [(c, c.events, [(e, e.time, e.seq, e.msg, e.msg.text if e.msg.type == "lyrics" else None)
                             for e in c.events]) for c in clips]
    for mode in ExportMode:
        build_exports(ws, ExportOptions(mode=mode, trim=trim, omnivocal_lyrics=on))
    assert ws.tracks[0].clips == clips
    for clip, events, rows in before:
        assert clip.events is events and len(events) == len(rows)
        for now, (e, time, seq, msg, text) in zip(events, rows):
            assert now is e and (e.time, e.seq) == (time, seq) and e.msg is msg
            assert text is None or msg.text == text


def ways_out(w, folder, drags, saves):
    """The files of every way out that the mode now allows: {way: [(file name, its lyrics)]}."""
    ctl, (t,), panel = w.ctl, w.ctl.ws.tracks, w.export_panel

    def failed(message):
        pytest.fail(message)
    ways = {
        "save": w.save_midi, "save track": lambda: w.save_track(t.id),
        "tile": lambda: start_file_drag(panel.drag_tile, ctl, None, failed, lambda paths: None),
        "range arrow": lambda: panel.drag_range(panel, ctl.ws.ranges[0].id),
        "track handle": lambda: panel.drag_track(panel, t.id),
    }
    if ctl.export_mode is not ExportMode.WHOLE:
        ways["save track ranges"] = lambda: w.save_track_ranges(t.id)
    out = {}
    for way, run in ways.items():
        for p in folder.iterdir():
            p.unlink()
        drags.files.clear()
        run()
        files = drags.files or sorted(str(p) for p in folder.iterdir())
        assert files, way
        out[way] = [(Path(p).name, lyrics(mido.MidiFile(p))) for p in files]
    return out


@pytest.mark.parametrize("cut", [False, True], ids=["untrimmed", "trimmed"])
@pytest.mark.parametrize("trim", [False, True], ids=["", "trim silence"])
@pytest.mark.parametrize("mode", list(ExportMode))
def test_the_box_applies_to_every_way_out(win, drags, saves, mode, trim, cut):
    ctl = win.ctl
    (t,) = load(win, LYRICS)
    ctl.add_range(F(4), F(10))
    ctl.add_range(F(12), F(20))
    ctl.set_export_mode(mode)
    ctl.set_trim(trim)
    if cut:
        ctl.trim_clip_live(t.clips[0].id, "start", F(5))        # hides "won"
        assert t.clips[0].start == 5
    assert not ctl.omnivocal_lyrics
    off = ways_out(win, saves.folder, drags, saves)
    win.export_panel.omnivocal_cb.setChecked(True)
    on = ways_out(win, saves.folder, drags, saves)
    assert len(off) == (5 if mode is ExportMode.WHOLE else 6) and off.keys() == on.keys()
    for way in off:
        plain = [x for _, rows in off[way] for x in rows]
        said = [x for _, rows in on[way] for x in rows]
        assert plain and not any("[" in text for _, text in plain), way
        assert all("[" in text for _, text in said), way
        # the same files, words and places: the box makes no difference to where anything is cut
        assert [name for name, _ in off[way]] == [name for name, _ in on[way]], way
        assert [(at, bare(text)) for at, text in said] == plain, way
    first = off["save"][0][1][0][1]
    assert first == ("der" if cut else "won")


# -- held words ---------------------------------------------------------------------------------------
# As held: "kle" and "twin" by their stored lengths, and "on" by a hyphen typed in Cubase
HELD = ["twin[t w ih ng]", "[-]", "kle[k ah l] ", "[-] ", "on[aa n] ", "-[-] "]
HELD_OFF = ["twin", "kle ", "on ", "- "]
HELD_ON = ["twin[t w ih]", "[ih ng]", "kle[k ah] ", "[ah l] ", "on[aa] ", "[aa n] "]


@pytest.mark.parametrize("sounds, notes, shares", [
    ("l ih v ih ng", 1, ["l ih v ih ng"]),
    ("l ih v ih ng", 2, ["l ih", "v ih ng"]),
    ("l ih v ih ng", 3, ["l ih", "v ih", "ih ng"]),
    ("s t aa r", 2, ["s t aa", "aa r"]),
    ("s t aa r", 3, ["s t aa", "aa", "aa r"]),
    ("s t aa r", 4, ["s t aa", "aa", "aa", "aa r"]),
    ("w ah n d er f ah l", 2, ["w ah", "n d er f ah l"]),
    ("w ah n d er f ah l", 3, ["w ah", "n d er", "f ah l"]),
    ("w ah n d er f ah l", 4, ["w ah", "n d er", "f ah", "ah l"]),
    ("hh ay", 2, ["hh ay", "ay"]),
    ("ow", 3, ["ow", "ow", "ow"]),
    ("hh m", 2, None), ("", 2, None),
])
def test_a_words_sounds_are_shared_a_syllable_to_a_note(sounds, notes, shares):
    assert share_sounds(sounds, notes) == shares


def test_every_vowel_is_held():
    for vowel in "aa ae ah ao aw ay eh er ey ih iy ow oy uh uw".split():
        assert share_sounds(f"t {vowel} n", 2) == [f"t {vowel}", f"{vowel} n"]


@pytest.mark.parametrize("word, held, written", [
    ("star[s t aa r] ", ["[-] ", "-[-] "], ["star[s t aa] ", "[aa] ", "[aa r] "]),
    ("twin[t w ih n]", ["-[-] "], ["twin[t w ih]", "[ih n] "]),             # the word ends at the hyphen
    ("\xe6\xad\x8c ", ["[-] "], ["\xe6\xad\x8c ", "- "]),                    # no stored sounds
    ("hm[hh m] ", ["[-] ", "[-] "], ["hm ", "- ", "- "]),                   # no vowel
    ("hm[hh m] ", [], ["hm[hh m] "]),
    ("cat[d ao][d ao g] ", [], ["cat[d ao g] "]),                           # back from Cubase with its brackets
    ("cat[d ao g][d ao g] ", ["-[-] "], ["cat[d ao] ", "[ao g] "]),
    ("[ao g][ao g] ", [], ["[ao g] "]),
    ("cat[x][] ", [], ["cat[x] "]),                                         # nothing to put in their place
    ("[-][] ", [], ["[-] "]),
])
def test_what_is_written_for_a_word(word, held, written):
    assert omnivocal_lyrics(word, held) == written


def held_clip(ws, lyrics_=HELD):
    """lyrics-test's first clip, with a note on each of its first six beats (4 to 10) and ``lyrics_`` on them."""
    ws.tracks[0].clips[1:] = []
    (clip,) = ws.tracks[0].clips
    rows = []
    for i, text in enumerate(lyrics_):
        if text is not None:
            rows.append((F(i), 0, mido.MetaMessage("lyrics", text=text)))
        rows.append((F(i), 1, mido.Message("note_on", note=60 + i, velocity=90)))
        rows.append((F(2 * i + 1, 2), 0, mido.Message("note_off", note=60 + i)))
    rows.sort(key=lambda r: r[:2])
    clip.events = [Event(t, msg, i) for i, (t, _, msg) in enumerate(rows)]
    return clip


def held_workspace(lyrics_=HELD):
    ws = Workspace()
    result = read_payload(payload_from_path(str(LYRICS)))
    ws.add_import(result.source, result.tracks)
    return ws, held_clip(ws, lyrics_)


def exported(ws, on, **options):
    """The lyrics of each file, joined."""
    return [x for r in build_exports(ws, ExportOptions(omnivocal_lyrics=on, **options)) for x in texts(r.midi)]


@pytest.mark.parametrize("trim", [False, True])
@pytest.mark.parametrize("mode", list(ExportMode))
def test_held_words_are_shared_out_only_with_the_box_on(mode, trim):
    ws, _clip = held_workspace()
    ws.ranges = [Range(F(4), F(12))]
    assert exported(ws, False, mode=mode, trim=trim) == HELD_OFF
    assert exported(ws, True, mode=mode, trim=trim) == HELD_ON


AFTER = HELD_ON[2:]                                     # from the held note of "twin" on: it has no lyric


@pytest.mark.parametrize("trim", [False, True])
@pytest.mark.parametrize("mode", [m for m in ExportMode if m is not ExportMode.WHOLE])
def test_a_held_words_sounds_are_shared_within_the_range(mode, trim):
    ws, _clip = held_workspace()
    ws.ranges = [Range(F(5), F(12))]
    assert exported(ws, True, mode=mode, trim=trim) == AFTER
    ws.ranges = [Range(F(5), F(6))]                     # only the held note: no lyric at all
    assert exported(ws, True, mode=mode, trim=trim) == []
    ws.ranges = [Range(F(4), F(6)), Range(F(7), F(8))]  # the second starts on the held note of "kle"
    assert exported(ws, True, mode=mode, trim=trim) == ["twin[t w ih]", "[ih ng]"]
    ws.ranges = [Range(F(4), F(5))]                     # only its first note: all of its sounds
    assert exported(ws, True, mode=mode, trim=trim) == ["twin[t w ih ng]"]
    ws.ranges = [Range(F(4), F(7))]                     # ends inside "kle"
    assert exported(ws, True, mode=mode, trim=trim) == ["twin[t w ih]", "[ih ng]", "kle[k ah l] "]


def test_ranges_that_meet_on_a_held_note():
    """Kept in place they're one part. Put end to end or in files of their own they're two."""
    ws, _clip = held_workspace()
    ws.ranges = [Range(F(4), F(5)), Range(F(5), F(6))]
    assert exported(ws, True, mode=ExportMode.PRESERVE) == ["twin[t w ih]", "[ih ng]"]
    for mode in (ExportMode.REBASE, ExportMode.SEPARATE):
        assert exported(ws, True, mode=mode) == ["twin[t w ih ng]"]


@pytest.mark.parametrize("trim", [False, True])
@pytest.mark.parametrize("mode", list(ExportMode))
def test_a_trim_or_split_on_a_held_note_leaves_its_lyric_out(mode, trim):
    ws, clip = held_workspace()
    ws.ranges = [Range(F(4), F(12))]
    right = ws.split_clip(clip.id, F(5))
    assert right is not None
    assert exported(ws, True, mode=mode, trim=trim) == ["twin[t w ih ng]", *AFTER]
    assert exported(ws, False, mode=mode, trim=trim) == HELD_OFF
    ws.delete_clip(clip.id)                             # as a trim would leave it
    assert exported(ws, True, mode=mode, trim=trim) == AFTER


@pytest.mark.parametrize("trim", [False, True])
@pytest.mark.parametrize("mode", list(ExportMode))
def test_a_trim_inside_a_long_word_shares_its_sounds_between_the_notes_left(mode, trim):
    ws, clip = held_workspace(["star[s t aa r] ", "[-] ", "[-] ", "oh[ow] "])
    ws.ranges = [Range(F(4), F(12))]
    assert exported(ws, True, mode=mode, trim=trim) == ["star[s t aa] ", "[aa] ", "[aa r] ", "oh[ow] "]
    right = ws.split_clip(clip.id, F(6))
    ws.delete_clip(right.id)
    assert exported(ws, True, mode=mode, trim=trim) == ["star[s t aa] ", "[aa r] "]


@pytest.mark.parametrize("trim", [False, True])
def test_a_typed_hyphen_with_no_note_or_no_word(trim):
    """It is written with the box off, as Cubase does, but on a muted note, or with no word before it, it is
    not a held note. Where the export is cut is the same."""
    ws, clip = held_workspace(["-[-] ", "star[s t aa r] ", "-[-] ", "-[-] "])
    clip.events = [e for e in clip.events if e.msg.type == "lyrics" or e.msg.note not in (62, 63)]
    assert exported(ws, False, trim=trim) == ["- ", "star ", "- ", "- "]
    assert exported(ws, True, trim=trim) == ["star[s t aa r] "]
    ws.ranges = [Range(F(4), F(12))]
    off, on = (build_exports(ws, ExportOptions(omnivocal_lyrics=x, trim=trim))[0].midi.length for x in (False, True))
    assert off == on


def test_a_word_before_the_clip_does_not_hold_its_first_note():
    """Another clip's word on the same track isn't this clip's."""
    ws, clip = held_workspace()
    right = ws.split_clip(clip.id, F(5))
    ws.duplicate_clip(clip.id, F(20))
    assert exported(ws, True, track_ids=[ws.tracks[0].id])[:3] == ["twin[t w ih ng]", "kle[k ah] ", "[ah l] "]
    assert right.trim_start > 0


HELD_SOUNDS = {     # held-sounds.cpr, a project the owner corrected: what each track is sent as
    "A split sounds": ["cat[d ao] ", "[ao g] ", "yes[n ow] "],
    "B no space": ["cat[d ao] ", "[ao g] ", "yes[n ow] "],
    "C hyphen in brackets": ["cat[d ao g] ", "[-] ", "yes[n ow] "],
    "D hyphen twice": ["cat[d ao g] ", "-[-] ", "yes[n ow] "],
    "E words only": ["twin[t w ih]", "[ih n] ", "kle[k l iy] "],
    "Omnivocal 01": ["twin[t w ih]", "[ih ng]", "kle[k ah l] "],
}


def test_typed_hyphens_and_brackets_that_came_back_from_cubase():
    ws = Workspace()
    result = read_payload(payload_from_path(str(PHASES / "Tier 5/held-sounds.cpr")))
    ws.add_import(result.source, result.tracks)
    for on in (True, False):
        midi = build_exports(ws, ExportOptions(omnivocal_lyrics=on))[0].midi
        got = {t.name: [m.text for m in t if m.type == "lyrics"] for t in midi.tracks[1:]}
        if on:
            assert got == HELD_SOUNDS
        else:
            cubase = mido.MidiFile(PHASES / "Tier 5/held-sounds.midi")
            assert got == {t.name: [m.text for m in t if m.type == "lyrics"] for t in cubase.tracks[1:]}


def test_a_hyphen_in_the_lyrics_of_a_midi_file_is_left_alone():
    ws = Workspace()
    ev = [m for i, text in enumerate(["[-]", "[-] ", "-"]) for m in [(i * 480, mido.MetaMessage("lyrics", text=text)),
                                                                     *note(0, 60 + i, i * 480, 480)]]
    result = read_payload(Payload("own.mid", smf([conductor(480), track(ev, "Own")])))
    ws.add_import(result.source, result.tracks)
    ws.ranges = [Range(F(1), F(3))]
    for on in (False, True):
        assert exported(ws, on) == ["[-]", "[-] ", "-"]
        assert exported(ws, on, mode=ExportMode.REBASE) == ["[-] ", "-"]


@pytest.mark.parametrize("on", [False, True])
def test_exporting_held_words_changes_nothing_in_the_workspace(on):
    ws, clip = held_workspace()
    ws.ranges = [Range(F(5), F(9))]
    before, rows = clip.events, [(e, e.msg, e.msg.copy()) for e in clip.events]
    for mode in ExportMode:
        for trim in (False, True):
            exported(ws, on, mode=mode, trim=trim)
    assert clip.events is before and [(e, e.msg, e.msg.copy()) for e in clip.events] == rows
    assert all(now is e and now.msg is msg for now, (e, msg, _) in zip(before, rows))


def load_held(w, lyrics_=HELD):
    """``held_clip`` in the window: (track, clip)."""
    (t,) = load(w, LYRICS)
    clip = held_clip(w.ctl.ws, lyrics_)
    w.timeline._cache.clear()                                   # its events were replaced behind the app's back
    w.ctl.tracksChanged.emit()
    QApplication.processEvents()
    return t, clip


def test_held_words_alone_leave_the_box_available(win):
    ctl, box = win.ctl, win.export_panel.omnivocal_cb
    _, clip = load_held(win, ["oh ", "[-] ", "no ", None])      # no sounds stored
    assert ctl.tracks_with_sounds() == frozenset() and box.isEnabled()
    ctl.set_omnivocal_lyrics(True)
    assert texts(ctl.build_exports()[0].midi) == ["oh ", "- ", "no "]     # with no sounds, a hyphen holds it
    # with only the held note left of "oh", the box would change nothing
    ctl.snap = None
    ctl.trim_clip_live(clip.id, "start", F(5))
    assert not box.isEnabled() and texts(ctl.build_exports()[0].midi) == ["no "]


def test_source_info_counts_the_projects_events_not_the_marks(win):
    from midi_interchange.ui.source_info import SourceInfoDialog
    t, _clip = load_held(win)
    dialog = SourceInfoDialog(win.ctl.ws, t)
    assert str(6 * 2 + 4) in [x.toPlainText() for x in dialog.findChildren(QTextEdit)]
    dialog.deleteLater()


# -- the box ----------------------------------------------------------------------------------------
def test_the_box_is_off_kept_by_new_and_greyed_without_sounds(win):
    ctl, box = win.ctl, win.export_panel.omnivocal_cb
    assert not Controller().omnivocal_lyrics
    assert not box.isChecked() and not box.isEnabled()          # Bass and Keys: no lyrics at all
    assert "No clip has pronunciation or held words" in box.toolTip()
    load(win, LYRICS)
    assert box.text() == "Omnivocal lyrics" and box.isEnabled()
    for said in ("Cubase 16", "brackets", "shared between the notes", "not identical", "Other apps"):
        assert said in box.toolTip()
    box.setChecked(True)
    assert ctl.omnivocal_lyrics and ctl.export_options().omnivocal_lyrics
    ctl.new_document()
    assert ctl.omnivocal_lyrics and box.isChecked() and not box.isEnabled()
    load(win, midi_file())                                      # brackets, but not from a Cubase project
    assert box.isChecked() and not box.isEnabled()
    load(win, LYRICS)
    assert box.isChecked() and box.isEnabled()
    ctl.set_omnivocal_lyrics(False)
    assert not box.isChecked()


def test_the_box_is_greyed_when_every_word_with_sounds_is_hidden_and_undo_brings_it_back(win):
    ctl, box = win.ctl, win.export_panel.omnivocal_cb
    (t,) = load(win, LYRICS)
    ctl.delete_clip(t.clips[1].id)
    ctl.checkpoint()
    ctl.snap = None
    ctl.trim_clip_live(ctl.ws.tracks[0].clips[0].id, "start", F(21, 2))    # after "silent"
    assert not box.isEnabled() and ctl.tracks_with_sounds() == frozenset()
    ctl.undo()
    assert box.isEnabled() and len(ctl.tracks_with_sounds()) == 1


def test_painting_does_not_look_for_sounds_again(win, monkeypatch):
    load(win, LYRICS)
    monkeypatch.setattr(win.ctl, "_omnivocal_parts", lambda clip: pytest.fail("looked again"))
    win.timeline.viewport().grab()
    win.export_panel.refresh()


def test_the_box_is_not_in_the_saved_session(win):
    load(win, LYRICS)
    win.ctl.set_omnivocal_lyrics(True)
    session = capture(win)
    assert not any("omnivocal" in key for key in session.settings)
    win.ctl.set_omnivocal_lyrics(False)                    # as after a restart
    apply_session(win, session)
    assert not win.export_panel.omnivocal_cb.isChecked() and win.export_panel.omnivocal_cb.isEnabled()


def test_the_panel_names_and_the_summary_shortens(win):
    panel = win.export_panel
    load(win, LYRICS, midi_file("Second"), midi_file("Third"))
    for a in (0, 4, 8):
        win.ctl.add_range(F(a), F(a + 4))
    assert panel.simplify_cb.text() == "Simplify CC data"
    full = panel.summary.text()
    assert full == "3 of 3 tracks · 3 range(s), concatenated" and panel.summary.toolTip() == full
    # what the row needed before: the summary in full, the old name, and no Omnivocal box
    plain = QLabel(full, panel)
    plain.setStyleSheet(panel.summary.styleSheet())
    before = (plain.minimumSizeHint().width() - panel.summary.minimumSizeHint().width()
              + QCheckBox("Simplify controller data", panel).minimumSizeHint().width()
              - panel.simplify_cb.minimumSizeHint().width() - panel.omnivocal_cb.minimumSizeHint().width() - 10)
    assert before >= 0
    win.resize(win.minimumSizeHint().width(), 700)
    QApplication.processEvents()
    assert panel.summary.width() < plain.sizeHint().width() and panel.summary.text() == full
    panel.grab()


# -- mirroring --------------------------------------------------------------------------------------
def test_a_mirrored_save_brings_new_words_and_sounds_and_the_box_works(win, tmp_path, monkeypatch):
    path = tmp_path / "Song.cpr"
    shutil.copy(LYRICS, path)
    monkeypatch.setattr(win, "_confirm_mirror_replace", lambda: True)
    clock, palette = FakeClock(), QApplication.palette()
    assert win.start_mirror(str(path), clock=clock, executor=Inline())
    win._mirror_watcher._timer.stop()
    try:
        m, box = Mirrored(win, path, clock), win.export_panel.omnivocal_cb
        assert box.isEnabled()
        box.setChecked(True)
        assert texts(win.ctl.build_exports()[0].midi)[0] == "won[w ah n]"
        tl = win.timeline
        assert tl.render_for(win.ctl.ws.tracks[0].clips[0]).texts[0][2] == "won"
        # the first word respelled, and its vowel corrected, as a save in Cubase writes them
        data = LYRICS.read_bytes().replace(b"won\0", b"win\0", 1).replace(b"\x06ah\0", b"\x06ih\0", 1)
        m.saved(data)
        assert texts(win.ctl.build_exports()[0].midi)[0] == "win[w ih n]"
        assert box.isChecked() and box.isEnabled()
        render = tl.render_for(win.ctl.ws.tracks[0].clips[0])
        assert (render.texts[0][2], render.sounds[0]) == ("win", "w ih n")
        box.setChecked(False)
        assert texts(win.ctl.build_exports()[0].midi)[0] == "win"
    finally:
        win.unmirror()
        QApplication.setPalette(palette)


# -- clips ------------------------------------------------------------------------------------------
def test_split_and_range_exports_keep_the_right_words_and_sounds(win):
    ctl = win.ctl
    (t,) = load(win, LYRICS)
    ctl.set_omnivocal_lyrics(True)
    right = ctl.split_clip(t.clips[0].id, F(6))
    ctl.move_clip_to_track(right, None)
    halves = [[text for _, _, text in win.timeline.render_for(c).texts] for tr in ctl.ws.tracks for c in tr.clips
              if c.start < 12]
    assert halves == [["won", "der"], ["ful ".strip(), "caf\xe9", "silent"]]
    assert len(ctl.tracks_with_sounds()) == 2
    ctl.add_range(F(5), F(7))
    assert texts(ctl.build_exports()[0].midi) == ["der[d er]", "ful[f ah l] "]


# -- the lanes --------------------------------------------------------------------------------------
class Pen:
    """Stands in for the painter while the words are drawn: records them, by colour."""

    def __init__(self, painter, out):
        self.painter, self.out, self.color = painter, out, None

    def setPen(self, pen):
        self.color = QColor(pen if isinstance(pen, QColor) else pen.color()).name()
        self.painter.setPen(pen)

    def drawText(self, pos, text):
        self.out.append((pos.x(), pos.y(), self.color, text, self.painter.fontMetrics().horizontalAdvance(text)))
        self.painter.drawText(pos, text)

    def __getattr__(self, name):
        return getattr(self.painter, name)


@pytest.fixture
def drawn(win, monkeypatch):
    """drawn(track) paints the window and gives [(x, baseline from the lane's top, colour, text, width,
    the clip's right edge)] for the words in that track's lane."""
    rows = []
    paint = Timeline._paint_texts

    def record(self, p, track_, render, off, top, lane_h, t0, t1, x_end, text_end, enabled, **part):
        out = []
        paint(self, Pen(p, out), track_, render, off, top, lane_h, t0, t1, x_end, text_end, enabled, **part)
        rows.extend((track_.id, (x, y - top, color, text, width, x_end)) for x, y, color, text, width in out)
    monkeypatch.setattr(Timeline, "_paint_texts", record)

    def get(track_):
        rows.clear()
        win.timeline.viewport().grab()
        return [row for tid, row in rows if tid == track_.id]
    return get


def show(w, height, ppb=60.0):
    tl = w.timeline
    tl.set_lane_height(height)
    tl.set_zoom(ppb, 0)
    tl.horizontalScrollBar().setValue(int(3 * ppb))
    QApplication.processEvents()
    return tl


WORDS, SOUNDS = theme.LYRIC.name(), theme.LYRIC_SOUNDS.name()


@pytest.mark.parametrize("height, lines", [(220, 2), (68, 2), (67, 1), (40, 1), (39, 0), (28, 0)])
def test_lane_heights(win, drawn, height, lines):
    (t,) = load(win, LYRICS)
    show(win, height)
    rows = drawn(t)
    assert not any("[" in text or "]" in text for _, _, _, text, _, _ in rows)
    words = [(y, text) for _, y, color, text, _, _ in rows if color == WORDS]
    sounds = [(y, text) for _, y, color, text, _, _ in rows if color == SOUNDS]
    assert [text for _, text in words[:4]] == (["won", "der", "ful", "caf\xe9"] if lines else [])
    assert [text for _, text in sounds[:4]] == (["w ah n", "d er", "f ah l", "k ae f"] if lines == 2 else [])
    bottom = height - 5
    assert {y for y, _ in sounds} == ({bottom} if lines == 2 else set())
    assert all((y < bottom - 8) if lines == 2 else y == bottom for y, _ in words)


def layout(tl, t):
    lay = tl.track_layout(t)
    return lay.note_top, lay.note_h


def test_the_notes_end_above_the_words_only_where_sounds_show(win, drawn):
    from PySide6.QtGui import QFontMetrics
    vocal, own = load(win, LYRICS, midi_file())
    tl = win.timeline
    ascent = QFontMetrics(tl.font_small).ascent()
    for height in (68, 110, 220):
        show(win, height)
        top, h = layout(tl, vocal)
        y_base, row, draw_h = note_rows(top, h, 40, 80)
        words = min(y for _, y, color, _, _, _ in drawn(vocal) if color == WORDS)
        assert h > 10 and top + h <= words - ascent
        assert y_base + 40 * row + draw_h <= words - ascent + 1     # a wide range of notes is drawn 1.2 px thick
        assert layout(tl, own) == (16, height - 24)             # as before this feature
    show(win, 67)
    assert layout(tl, vocal) == layout(tl, own) == (16, 43)


def test_words_on_a_track_stay_level(win, drawn):
    """歌 has no sounds and a MIDI file's words have none, but every word is on the one line."""
    vocal, _linear, own = load(win, LYRICS2, midi_file())
    win.ctl.move_clip_live(own.clips[0].id, F(13), vocal.id)
    show(win, 68, 110)
    win.timeline.horizontalScrollBar().setValue(int(7 * 110))
    rows = drawn(vocal)
    words = [(y, text) for _, y, color, text, _, _ in rows if color == WORDS]
    assert len({y for y, _ in words}) == 1
    assert {"don’t", "歌", "cat[d ao g]"} <= {text for _, text in words}     # a MIDI file's: as it is
    assert [text for _, _, color, text, _, _ in rows if color == SOUNDS] == ["d ow n t", "k er", "p l ey n"]


def words_and_hyphens(rows):
    words = [(x, y, text, width) for x, y, color, text, width, _ in rows if color == WORDS and text != "-"]
    return words, [(x, y) for x, y, color, text, _, _ in rows if color == WORDS and text == "-"]


def test_a_typed_hyphen_is_drawn_like_any_held_note(win, drawn):
    rows = []
    for mark in ("[-] ", "-[-] "):
        t, _clip = load_held(win, ["star[s t aa r] ", mark, mark, "oh[ow] "])
        show(win, 68, 110)
        rows.append(drawn(t))
    assert rows[0] == [(x, y, c, text, w, edge) for x, y, c, text, w, edge in rows[1]]
    assert len(words_and_hyphens(rows[0])[1]) == 2


@pytest.mark.parametrize("height, shown", [(110, True), (68, True), (67, True), (40, True), (39, False)])
def test_held_notes_show_a_hyphen_on_the_words_line(win, drawn, height, shown):
    t, _clip = load_held(win, HELD[:5])
    tl = show(win, height, 110)
    for on in (False, True):                                    # whatever the box says
        win.ctl.set_omnivocal_lyrics(on)
        words, hyphens = words_and_hyphens(drawn(t))
        assert [text for _, _, text, _ in words] == (["twin", "kle", "on"] if shown else [])
        assert [x for x, _ in hyphens] == ([tl.x_of(5.0) + 3, tl.x_of(7.0) + 3] if shown else [])
        assert len({y for _, y in hyphens} | {y for _, y, _, _ in words}) == shown


def test_held_words_alone_do_not_make_room_for_sounds(win, drawn):
    t, _clip = load_held(win, ["oh ", "[-] ", "no "])
    show(win, 68, 110)
    assert layout(win.timeline, t) == (16, 44)
    words, hyphens = words_and_hyphens(drawn(t))
    assert {y for _, y, _, _ in words} == {y for _, y in hyphens} == {63} and len(hyphens) == 1


@pytest.mark.parametrize("ppb", [10.0, 16.0, 24.0, 32.0, 45.0, 60.0, 110.0])
@pytest.mark.parametrize("height", [50, 68])
def test_a_hyphen_gives_way_to_the_word_and_its_sounds(win, drawn, height, ppb):
    lyrics_ = ["a-long-word[a l ao ng w er d] ", "[-] ", "[-] ", "oh[ow] ", "[-] ", "no[n ow] "]
    t, clip = load_held(win, lyrics_)
    tl = show(win, height, ppb)
    tl.horizontalScrollBar().setValue(0)
    rows = drawn(t)
    words, hyphens = words_and_hyphens(rows)
    starts = [tl.x_of(float(clip.offset + at)) for at in (0, 3, 5)]
    for x, _ in hyphens:
        word = max(s for s in starts if s < x)                  # the one it holds: where it starts
        lines = [(tx + width) for tx, _, _, text, width, _ in rows if tx == word + 3 and text != "-"]
        assert len(lines) == (2 if height == 68 else 1) and max(lines) < x
        assert all(not (s - 4 < x < s) for s in starts)         # nor does it run into the next word
    assert len(hyphens) == {10.0: 0, 110.0: 3}.get(ppb, len(hyphens))
    # the words are drawn just as if there were no held notes
    t, _clip = load_held(win, [None if x == "[-] " else x for x in lyrics_])
    show(win, height, ppb)                                      # loading zooms to fit
    tl.horizontalScrollBar().setValue(0)
    assert words_and_hyphens(drawn(t)) == (words, [])


def test_a_hyphen_stays_away_while_its_word_is_scrolled_out_of_view(win, drawn):
    """The word isn't drawn once it starts well left of the view, but it still has that place."""
    t, _clip = load_held(win, ["a-long-word-over-two-notes ", "[-] ", "[-] ", "[-] ", "[-] ", "[-] "])
    tl = show(win, 68, 60)
    seen = {}
    for scroll in (200, 290, 300, 310):                         # beat 4 is at 240, beat 5 at 300
        tl.horizontalScrollBar().setValue(scroll)
        assert tl.horizontalScrollBar().value() == scroll
        for x, _ in words_and_hyphens(drawn(t))[1]:
            seen.setdefault(scroll, []).append(round(x + scroll))
    assert seen[200] == seen[290] == seen[300] and 303 not in seen[200]


def test_a_split_shows_the_hyphen_of_the_note_after_it(win, drawn):
    t, clip = load_held(win, HELD[:5])
    win.ctl.split_clip(clip.id, F(5))
    tl = show(win, 68, 110)
    assert [x for x, _ in words_and_hyphens(drawn(t))[1]] == [tl.x_of(5.0) + 3, tl.x_of(7.0) + 3]


def test_a_track_without_sounds_is_drawn_as_before(win, drawn):
    (own,) = load(win, midi_file())
    show(win, 68, 110)
    win.timeline.horizontalScrollBar().setValue(0)
    assert [(y, color, text) for _, y, color, text, _, _ in drawn(own)] == [
        (63, WORDS, "cat[d ao g]"), (63, WORDS, "[x]"), (63, WORDS, "plain")]


@pytest.mark.parametrize("ppb", [24.0, 60.0, 110.0])
def test_nothing_is_drawn_past_the_clips_edge(win, drawn, ppb):
    long = "a-word-much-too-long-for-the-clip-it-is-in"
    ev = [(0, mido.MetaMessage("lyrics", text=long)), *note(0, 60, 0, 960)]
    vocal, other = load(win, LYRICS, Payload("long.mid", smf([conductor(480), track(ev, "Long")])))
    win.ctl.checkpoint()
    win.ctl.trim_clip_live(vocal.clips[0].id, "end", F(11))     # "silent" at beat 10 is the last word
    win.ctl.move_clip_live(other.clips[0].id, F(6))
    show(win, 68, ppb)
    for t in win.ctl.ws.tracks:
        rows = drawn(t)
        assert rows
        assert all(x + width <= edge for x, _, _, _, width, edge in rows)
    assert drawn(other)[0][3].endswith("…")


def test_greyed_tracks_keep_the_sounds_fainter_than_the_words(win, drawn):
    (t,) = load(win, LYRICS)
    win.ctl.set_mute(t.id, True)
    show(win, 68)
    colors = {text: color for _, _, color, text, _, _ in drawn(t)}
    assert colors["won"] == theme.TEXT_DIM.name() and colors["w ah n"] == theme.TEXT_FAINT.name()


def test_special_characters_show_in_the_lane(win):
    tracks = load(win, LYRICS2)
    for t in tracks:
        render = win.timeline.render_for(t.clips[0])
        assert [text.strip() for _, _, text in render.texts] == ["don’t", "cœur", "歌", "plain"]
        assert render.sounds == ["d ow n t", "k er", "", "p l ey n"]


def test_source_info_and_the_header_show_a_names_original_text(win):
    from midi_interchange.ui.source_info import SourceInfoDialog
    data = smf([conductor(480), track(note(0, 60, 0, 480), "don\x92t\0")])
    (t,) = load(win, Payload("n.mid", data))
    assert t.name == "don’t" and t.original_name == "don\x92t\0"
    dialog = SourceInfoDialog(win.ctl.ws, t)
    assert "Original name:" not in [x.text() for x in dialog.findChildren(QLabel)]
    dialog.deleteLater()
    win.ctl.rename_track(t.id, "Other")
    dialog = SourceInfoDialog(win.ctl.ws, t)
    assert "don’t" in [x.toPlainText() for x in dialog.findChildren(QTextEdit)]
    dialog.deleteLater()
