"""Generated exercises must satisfy the validator."""

from fractions import Fraction
from random import Random

import pytest

from counterpoint.generate import _fourth_plans, generate_exercise
from counterpoint.generate_common import Request, allowed
from counterpoint.generate_florid import (
    cadence_suspended,
    can_suspend,
    florid_voice,
    random_rhythm,
)
from counterpoint.model import Mode
from counterpoint.pitch import parse_pitch
from counterpoint.rules.first_species import dissonance
from counterpoint.rules.florid_rhythm import bad_bars, bad_ties
from counterpoint.slots import pair_of
from counterpoint.textfile import format_exercise, parse_exercise, parse_voice
from counterpoint.validate import style_faults, validate


@pytest.mark.parametrize("below", [False, True])
@pytest.mark.parametrize("mode", Mode)
def test_generated_exercise_is_valid(mode: Mode, below: bool) -> None:
    """Every mode works in both placements."""
    made = generate_exercise(Request(mode, below), Random(1))
    assert validate(made) == ()
    assert made.cantus_index == (0 if below else 1)


def test_seed_reproduces_result() -> None:
    """The same seed gives the same exercise."""
    assert generate_exercise(Request(), Random(7)) == generate_exercise(
        Request(), Random(7)
    )


@pytest.mark.parametrize("below", [False, True])
@pytest.mark.parametrize("mode", Mode)
def test_second_species_is_valid_and_smooth(mode: Mode, below: bool) -> None:
    """Every mode works, with no rule broken and no avoided preference."""
    made = generate_exercise(Request(mode, below, species=2), Random(2))
    assert validate(made) == ()
    assert style_faults(made) == ()
    assert made.voices[made.counterpoint_indexes[0]].species == 2


@pytest.mark.parametrize("below", [False, True])
@pytest.mark.parametrize("mode", Mode)
def test_third_species_is_valid_and_smooth(mode: Mode, below: bool) -> None:
    """Every mode works, with no rule broken and no avoided preference."""
    made = generate_exercise(Request(mode, below, species=3), Random(2))
    assert validate(made) == ()
    assert style_faults(made) == ()
    assert made.voices[made.counterpoint_indexes[0]].species == 3


@pytest.mark.parametrize("below", [False, True])
@pytest.mark.parametrize("mode", Mode)
def test_fourth_species_is_valid_and_suspended(mode: Mode, below: bool) -> None:
    """Every mode works, mostly tied, with at least one suspension."""
    made = generate_exercise(Request(mode, below, species=4), Random(2))
    assert validate(made) == ()
    assert {v.rule for v in style_faults(made)} <= {"C8"}
    notes = made.voices[made.counterpoint_indexes[0]].notes
    ties = sum(note.tied for note in notes)
    assert ties >= len(made.cantus.notes) - 4
    assert parse_exercise(format_exercise(made)) == made
    pair, _ = pair_of(made, made.counterpoint_indexes[0])
    clashes = zip(pair.upper, pair.lower, pair.line.held)
    assert any(held and dissonance((up, low)) for up, low, held in clashes)


@pytest.mark.parametrize(
    "counterpoint, cantus, weak",
    [
        ("R:h E4:h~ E4:h D4:h", "E4:w D4:w", True),
        ("R:h G4:h~ G4:h F4:h", "E4:w D4:w", False),
    ],
)
def test_weak_suspensions_are_avoided(
    counterpoint: str, cantus: str, weak: bool
) -> None:
    """P14: a 2nd into a unison is flagged, a 4th into a 3rd is not."""
    text = f"mode: dorian\nspecies: 4\ncounterpoint: {counterpoint}\ncantus: {cantus}"
    found = {v.rule for v in style_faults(parse_exercise(text), prefix_only=True)}
    assert ("P14" in found) is weak


def test_fourth_species_crosses_before_breaking_a_tie() -> None:
    """Each number of broken ties is tried uncrossed, then crossed."""
    plans = [(len(p.broken), p.crossing) for p in _fourth_plans(4, Random(0))]
    order = list(dict.fromkeys(plans))
    assert order == [(c, x) for c in (0, 1, 2) for x in (False, True)]


def test_only_the_excused_preference_is_let_through() -> None:
    """A crossed line passes only when crossing is excused."""
    text = "mode: dorian\ncounterpoint: D4:w C4:w D4:w\ncantus: D4:w E4:w D4:w"
    crossed = parse_exercise(text)
    assert not allowed(crossed, True)
    assert allowed(crossed, True, "C8")


@pytest.mark.parametrize("below", [False, True])
@pytest.mark.parametrize("mode", Mode)
def test_florid_is_valid_and_ends_suspended(mode: Mode, below: bool) -> None:
    """Every mode works, mixes note values and ends with P16's suspension."""
    made = generate_exercise(Request(mode, below, species=5), Random(2))
    assert validate(made) == ()
    assert style_faults(made) == ()
    assert cadence_suspended(made, len(made.cantus.notes))
    notes = made.voices[made.counterpoint_indexes[0]].notes
    assert {Fraction(1, 2), Fraction(1, 4)} <= {note.duration for note in notes}
    assert parse_exercise(format_exercise(made)) == made


@pytest.mark.parametrize("cantus, possible", [("F4 E4 D4", True), ("A3 E4 D4", False)])
def test_can_suspend(cantus: str, possible: bool) -> None:
    """The held D must first be consonant: it is over F, not over A."""
    assert can_suspend(parse_voice(_wholes(cantus)), Request(species=5)) is possible


def _wholes(names: str) -> str:
    """Whole notes in the text format."""
    return " ".join(f"{name}:w" for name in names.split())


@pytest.mark.parametrize("seed", range(20))
def test_random_rhythms_are_legal(seed: int) -> None:
    """A planned rhythm satisfies L1 to L3, P17 and P18."""
    rhythm = random_rhythm(10, Random(seed))
    voice = florid_voice(tuple(parse_pitch("A4") for _ in rhythm), rhythm)
    assert not list(bad_bars(voice, 10))
    assert not list(bad_ties(voice, 10))
    assert sum(slot.length == 1 for slot in rhythm) <= 4
