"""What every generator shares: the request, the pitches and the final judge."""

from collections.abc import Sequence
from dataclasses import dataclass

from counterpoint.model import Exercise, Mode, Voice
from counterpoint.pitch import Pitch
from counterpoint.validate import style_faults, validate


class NoSolution(Exception):
    """The search found nothing that satisfies the rules."""


@dataclass(frozen=True)
class Request:
    """What to generate."""

    mode: Mode = Mode.DORIAN
    below: bool = False
    length: int | None = None
    species: int = 1


def naturals(low: int, high: int, mode: Mode) -> Sequence[Pitch]:
    """The pitches usable between two diatonic steps."""
    plain = [Pitch(step) for step in range(low, high + 1)]
    if mode.allows_b_flat:
        plain += [Pitch(p.step, -1) for p in plain if p.letter == "B"]
    return tuple(plain)


def assemble(cantus: Voice, part: Voice, request: Request) -> Exercise:
    """Put the counterpoint above or below the cantus firmus."""
    measures = int(part.onsets[-1]) + 1
    shortened = Voice(cantus.notes[:measures])
    voices = (shortened, part) if request.below else (part, shortened)
    return Exercise(request.mode, voices, 0 if request.below else 1)


def _sharpened(options: Sequence[Pitch], letter: str | None) -> Sequence[Pitch]:
    """The options plus the raised form of one letter."""
    return options + tuple(Pitch(p.step, 1) for p in options if p.letter == letter)


def domains_for(
    cantus: Voice, request: Request, size: int
) -> Sequence[Sequence[Pitch]]:
    """Candidate pitches for each note of the counterpoint."""
    steps = [p.step for p in cantus.pitches]
    low, high = min(steps), max(steps) + 11
    if request.below:
        low, high = min(steps) - 11, max(steps)
    domains = [naturals(low, high, request.mode)] * size
    domains[-2] = _sharpened(domains[-2], request.mode.raised_cadence_letter)
    if request.mode is Mode.AEOLIAN and request.species > 1:
        domains[-3] = _sharpened(domains[-3], "F")
    return tuple(domains)


def allowed(exercise: Exercise, partial: bool, excused: str = "") -> bool:
    """Whether the counterpoint breaks no rule and no avoided preference."""
    mine = exercise.counterpoint_indexes[0]
    if any(mine in v.voices for v in validate(exercise, partial)):
        return False
    faults = style_faults(exercise, partial)
    return not any(mine in v.voices and v.rule != excused for v in faults)
