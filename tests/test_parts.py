"""Melody helpers, preferences, search and playback."""

from collections.abc import Sequence
from random import Random

import pytest
from helpers import exercise

from counterpoint import play as player
from counterpoint.generate import generate_counterpoint
from counterpoint.generate_common import NoSolution, Request
from counterpoint.model import Mode, whole_notes
from counterpoint.pitch import Pitch, parse_pitch
from counterpoint.preferences import line_score, melody_score, score
from counterpoint.rules.melody import moves, turning_points
from counterpoint.search import Problem, solve


def pitches(text: str) -> Sequence[Pitch]:
    """Parse a space-separated line."""
    return tuple(map(parse_pitch, text.split()))


def test_turning_points_ignore_repeats() -> None:
    """Ends and changes of direction only."""
    assert turning_points(pitches("C4 D4 D4 E4 D4")) == (0, 3, 4)
    assert len(moves(pitches("C4 D4 E4"))) == 2


def test_preferences_favour_steps_and_contrary_motion() -> None:
    """Smoother lines score higher."""
    stepwise = whole_notes(pitches("C4 D4 E4"))
    leaping = whole_notes(pitches("C4 G4 C4"))
    assert line_score(stepwise) > line_score(leaping)
    assert score(exercise()) > score(exercise("A4 " * 11))


def test_search_respects_both_tests() -> None:
    """Openings are pruned and only complete lines are returned."""
    domain = pitches("C4 D4")
    problem = Problem(
        (domain, domain),
        lambda line: len(set(line)) == len(line),
        lambda line: line[0] == domain[1],
    )
    assert solve(problem, Random(0)) == (domain[1], domain[0])


def test_search_gives_up() -> None:
    """An impossible problem returns None."""
    problem = Problem((pitches("C4"),), lambda line: False, lambda line: True)
    assert solve(problem, Random(0)) is None


def test_impossible_cantus_is_reported() -> None:
    """A cantus firmus with no counterpoint raises."""
    wild = whole_notes(pitches("D4 D6 D2 D6 D2 D6 D2 D4"))
    with pytest.raises(NoSolution):
        generate_counterpoint(wild, Request(Mode.DORIAN), Random(0))


def test_play_calls_timidity(monkeypatch: pytest.MonkeyPatch) -> None:
    """Playback hands a MIDI file to timidity without making sound here."""
    calls = []
    monkeypatch.setattr(player.shutil, "which", lambda name: name)
    monkeypatch.setattr(player.subprocess, "run", lambda a, **k: calls.append(a))
    player.play(exercise())
    assert calls[0][:2] == ["timidity", "-Od"] and calls[0][-1].endswith(".mid")


def test_play_without_timidity(monkeypatch: pytest.MonkeyPatch) -> None:
    """A missing player is an explained error."""
    monkeypatch.setattr(player.shutil, "which", lambda name: None)
    with pytest.raises(RuntimeError):
        player.play(exercise())


def test_circling_line_scores_lower() -> None:
    """A varied line beats one that rocks between two notes."""
    varied = whole_notes(pitches("D4 F4 E4 D4 G4 F4 E4 D4"))
    circling = whole_notes(pitches("D4 E4 D4 E4 D4 E4 D4 D4"))
    assert melody_score(varied) > melody_score(circling)
