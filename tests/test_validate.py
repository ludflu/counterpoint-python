"""Every rule must fire on a case that breaks it."""

from pathlib import Path

import pytest
from helpers import ABOVE, CANTUS, exercise

from counterpoint.textfile import parse_exercise
from counterpoint.validate import breaks, style_faults, validate


def rules(counterpoint: str = ABOVE, cantus: str = CANTUS) -> set[str]:
    """The ids of the rules broken."""
    return {v.rule for v in validate(exercise(counterpoint, cantus))}


def test_good_exercise_is_valid() -> None:
    """A hand-checked exercise has no violations."""
    assert validate(exercise()) == ()


@pytest.mark.parametrize(
    "rule, counterpoint",
    [
        ("M1", "A4 A4 G4 A4 B4 C#5 C5 B4 D5 C#5 D5"),
        ("M2", "A4 A4 G4 A4 B4 F5 C5 B4 D5 C#5 D5"),
        ("M3", "A4 A4 G4 A4 B4 Bb4 C5 B4 D5 C#5 D5"),
        ("M7", "A3 A4 G4 A4 B4 C5 C5 B4 D5 C#5 D5"),
        ("C2", "A4 B4 G4 A4 B4 C5 C5 B4 D5 C#5 D5"),
        ("C3", "F4 A4 G4 A4 B4 C5 C5 B4 D5 C#5 D5"),
        ("C4", "A4 A4 G4 A4 B4 C5 C5 B4 D5 C5 D5"),
        ("C5", "A4 C5 B4 A4 B4 C5 C5 B4 D5 C#5 D5"),
        ("C6", "A4 A4 G4 D4 B4 C5 C5 B4 D5 C#5 D5"),
    ],
)
def test_counterpoint_rule_fires(rule: str, counterpoint: str) -> None:
    """A broken line or pair rule is reported."""
    assert rule in rules(counterpoint)


def test_four_parallel_thirds() -> None:
    """C9."""
    assert "C9" in rules("A4 A4 G4 F4 B4 A4 C5 B4 D5 C#5 D5")


@pytest.mark.parametrize(
    "rule, cantus",
    [
        ("CF1", "D4 F4 E4 D4"),
        ("CF2", "E4 F4 E4 D4 G4 F4 A4 G4 F4 E4 D4"),
        ("CF3", "D4 F4 E4 D4 G4 F4 A4 G4 F4 C4 D4"),
        ("CF4", "D4 F4 F4 D4 G4 F4 A4 G4 F4 E4 D4"),
        ("CF5", "D4 F4 A4 D4 G4 F4 A4 G4 F4 E4 D4"),
    ],
)
def test_cantus_rule_fires(rule: str, cantus: str) -> None:
    """A broken cantus firmus rule is reported."""
    assert rule in rules(cantus=cantus)


def test_wrong_note_count_is_reported_without_crashing() -> None:
    """C1."""
    assert "C1" in rules("A4 D5")


@pytest.mark.parametrize("partial", (False, True))
@pytest.mark.parametrize(
    "path", sorted(Path(__file__).parent.glob("*/*.txt")), ids=lambda p: p.stem
)
def test_breaks_agrees_with_the_full_report(path: Path, partial: bool) -> None:
    """Stopping at the first finding gives the same answer as finding them all."""
    made = parse_exercise(path.read_text())
    found = validate(made, partial) + style_faults(made, partial)
    for voice in range(len(made.voices)):
        expected = any(voice in v.voices for v in found)
        assert breaks(made, {voice}, partial) == expected
