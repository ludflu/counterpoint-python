"""Generated exercises must satisfy the validator."""

from random import Random

import pytest

from counterpoint.generate import Request, generate_exercise
from counterpoint.model import Mode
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
