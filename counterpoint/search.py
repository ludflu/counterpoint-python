"""Seeded backtracking over one choice of pitch per position."""

from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from random import Random

from counterpoint.pitch import Pitch

Line = Sequence[Pitch]


@dataclass(frozen=True)
class Problem:
    """Candidate pitches per position, with tests for openings and whole lines."""

    domains: Sequence[Sequence[Pitch]]
    viable: Callable[[Line], bool]
    complete: Callable[[Line], bool]
    distance: Callable[[object, object], int] | None = None


@dataclass
class _Budget:
    """How many more openings may be tried before giving up."""

    left: int


def _steps(before: Pitch, after: Pitch) -> int:
    """How far apart two pitches are."""
    return abs(after.step - before.step)


def _ordered(problem: Problem, line: Line, rng: Random) -> list:
    """Shuffle the options, tending to try those near the last one first."""
    measure = problem.distance or _steps

    def key(option: object) -> float:
        """Distance from the last choice, blurred by chance."""
        return rng.random() * 4 + (measure(line[-1], option) if line else 0)

    return sorted(problem.domains[len(line)], key=key)


def _extend(problem: Problem, line: Line, state: tuple) -> Iterator[Line]:
    """Depth-first completions of an opening."""
    rng, budget = state
    if len(line) == len(problem.domains):
        if problem.complete(line):
            yield line
        return
    for pitch in _ordered(problem, line, rng):
        longer = (*line, pitch)
        budget.left -= 1
        if budget.left > 0 and problem.viable(longer):
            yield from _extend(problem, longer, state)


def solve(problem: Problem, rng: Random, budget: int = 4000) -> Line | None:
    """One solution, or None if the budget runs out first."""
    return next(_extend(problem, (), (rng, _Budget(budget))), None)
