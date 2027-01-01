"""Fixed seeds must keep generating the same music.

A refactor should leave these alone. When a change is meant to alter the output,
run `make golden` and review the differences.
"""

import os
from pathlib import Path

import pytest

from counterpoint.cli import main

GOLDEN = Path(__file__).parent / "golden"
# Quick cases that reach every generator, in both voice counts.
CASES = {
    "two-1": "--species 1 --seed 1",
    "two-1-below": "--species 1 --below --seed 2",
    "two-2": "--species 2 --seed 1",
    "two-2-below": "--species 2 --below --seed 1",
    "two-3": "--species 3 --seed 1",
    "two-3-below": "--species 3 --below --seed 2",
    "two-4": "--species 4 --seed 2",
    "two-4-below": "--species 4 --below --seed 1",
    "two-5": "--species 5 --seed 1",
    "two-5-below": "--species 5 --below --seed 2",
    "three-1": "--voices 3 --species 1 --seed 1",
    "three-2": "--voices 3 --species 2 --seed 2 --cantus-at middle --moving bottom",
    "three-3": "--voices 3 --species 3 --seed 3 --cantus-at top",
    "three-4": "--voices 3 --species 4 --seed 3 --cantus-at top",
    "three-4-bass": (
        "--voices 3 --species 4 --seed 2 --cantus-at middle --moving bottom"
    ),
    "three-5": "--voices 3 --species 5 --seed 3 --cantus-at top",
}


@pytest.mark.parametrize("name", CASES)
def test_seed_still_gives_the_same_exercise(
    name: str, capsys: pytest.CaptureFixture
) -> None:
    """Compare with the saved output, or save it when asked to."""
    assert main(["generate", *CASES[name].split()]) == 0
    made, saved = capsys.readouterr().out, GOLDEN / f"{name}.txt"
    if os.environ.get("UPDATE_GOLDEN") == "1":
        saved.write_text(made)
    assert made == saved.read_text()
