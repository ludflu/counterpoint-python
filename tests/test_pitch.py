"""Pitches and intervals."""

import pytest

from counterpoint.pitch import interval, parse_pitch


def between(low: str, high: str):
    """The interval between two named pitches."""
    return interval(parse_pitch(low), parse_pitch(high))


@pytest.mark.parametrize("name", ["C4", "C#5", "Bb3"])
def test_pitch_text_round_trip(name: str) -> None:
    """Parsing and printing agree."""
    assert str(parse_pitch(name)) == name


@pytest.mark.parametrize(
    "low, high, consonant, perfect",
    [
        ("C4", "C4", True, True),
        ("C4", "G5", True, True),
        ("C4", "E4", True, False),
        ("C4", "A4", True, False),
        ("C4", "F4", False, False),
        ("B3", "F4", False, False),
        ("C4", "C#4", False, False),
        ("F4", "C#5", False, False),
    ],
)
def test_consonance(low: str, high: str, consonant: bool, perfect: bool) -> None:
    """Spelling decides consonance, and compounds behave like simple ones."""
    assert between(low, high).is_consonant is consonant
    assert between(low, high).is_perfect is perfect


def test_direction_and_size() -> None:
    """A falling interval keeps its size."""
    fall = between("G4", "C4")
    assert (fall.direction, fall.number, fall.simple_size) == (-1, 4, (4, 7))
