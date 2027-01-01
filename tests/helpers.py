"""Shorthand for building exercises in tests."""

from counterpoint.model import Exercise
from counterpoint.textfile import parse_exercise

CANTUS = "D4 F4 E4 D4 G4 F4 A4 G4 F4 E4 D4"
ABOVE = "A4 A4 G4 A4 B4 C5 C5 B4 D5 C#5 D5"


def _line(pitches: str) -> str:
    """Give every pitch a whole note."""
    return " ".join(f"{p}:w" for p in pitches.split())


def exercise(counterpoint: str = ABOVE, cantus: str = CANTUS) -> Exercise:
    """A Dorian exercise with the counterpoint on top."""
    return parse_exercise(
        f"mode: dorian\ncounterpoint: {_line(counterpoint)}\ncantus: {_line(cantus)}"
    )
