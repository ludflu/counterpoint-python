"""Fifth species: choose a rhythm, then search for pitches that fit it."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from fractions import Fraction
from random import Random

from counterpoint.generate_common import (
    Request,
    allowed,
    assemble,
    domains_for,
    naturals,
)
from counterpoint.model import Exercise, Note, Voice
from counterpoint.pitch import Pitch, interval
from counterpoint.rules.florid_rhythm import CELLS, HALF, QUARTER, SPLITTABLE
from counterpoint.search import Line, Problem, solve
from counterpoint.slots import pair_of

CANDIDATES = 10
ATTEMPTS = 80
BUDGET = 4000
# How often each measure rhythm, tie and split is chosen, roughly as Fux does.
WEIGHTS = {"hh": 20, "qqh": 40, "hqq": 10, "qqqq": 16}
TIE_CHANCE = {"hh": 0.5, "qqh": 0.9}
OPENING_TIE_CHANCE = 0.85
SPLIT_CHANCE = 0.1
MOST_SPLITS = 2


@dataclass(frozen=True)
class Slot:
    """One note of a rhythm: its length in eighths and whether it is held on."""

    length: int
    tied: bool = False


Rhythm = Sequence[Slot]


def _names(count: int, rng: Random) -> list[str]:
    """P17: measure rhythms, never the same one three times running."""
    names: list[str] = []
    while len(names) < count:
        (name,) = rng.choices(list(WEIGHTS), list(WEIGHTS.values()))
        if names[-2:] != [name, name]:
            names.append(name)
    return names


def _split(cell: list[int], spare: int, rng: Random) -> list[int]:
    """L2: perhaps turn weak quarters into eighths, as many as are spare."""
    out, at = [], 0
    for length in cell:
        weak = length == QUARTER and at in SPLITTABLE
        halve = weak and spare > 0 and rng.random() < SPLIT_CHANCE
        spare -= halve
        out += [1, 1] if halve else [length]
        at += length
    return out


def _bar(name: str, spare: int, rng: Random) -> Rhythm:
    """One inner measure, perhaps tied onward."""
    cell = _split(list(CELLS[name]), spare, rng)
    tie = rng.random() < TIE_CHANCE.get(name, 0)
    return tuple(Slot(n, tie and i == len(cell) - 1) for i, n in enumerate(cell))


def _inner_names(measures: int, rng: Random) -> list[str]:
    """Rhythms up to the cadence, the last ending on a half that can suspend."""
    names = _names(measures - 3, rng)
    names[-1] = rng.choice(["hh", "qqh"])
    return names


def random_rhythm(measures: int, rng: Random) -> Rhythm:
    """A florid rhythm that ends with P16's suspension."""
    slots = [Slot(HALF, rng.random() < OPENING_TIE_CHANCE)]
    for name in _inner_names(measures, rng):
        spare = MOST_SPLITS - sum(s.length == 1 for s in slots) // 2
        slots += _bar(name, spare, rng)
    slots[-1] = Slot(HALF, True)
    return (*slots, Slot(HALF), Slot(HALF), Slot(8))


def _held(rhythm: Rhythm, i: int) -> bool:
    """Whether a note repeats the one tied to it."""
    return i > 0 and rhythm[i - 1].tied


def florid_voice(line: Line, rhythm: Rhythm) -> Voice:
    """Put freely chosen pitches into a rhythm, as far as they reach."""
    free, pitches = iter(line), []
    for i in range(len(rhythm)):
        pitch = pitches[-1] if _held(rhythm, i) else next(free, None)
        if pitch is None:
            break
        pitches.append(pitch)
    notes = [
        Note(p, Fraction(slot.length, 8), slot.tied) for p, slot in zip(pitches, rhythm)
    ]
    return Voice(tuple(notes), Fraction(1, 2), 5)


def cadence_suspended(exercise: Exercise, measures: int) -> bool:
    """P16: a 7-6 above or a 2-3 below opens the next-to-last measure, once there."""
    pair, _ = pair_of(exercise, exercise.counterpoint_indexes[0])
    penultimate = measures - 2
    for i, measure in enumerate(pair.measures):
        if measure == penultimate:
            gap = interval(pair.lower[i], pair.upper[i]).steps
            wanted = 1 if pair.cantus_is_upper else 6
            return pair.line.held[i] and gap > 0 and gap % 7 == wanted
    return True


def can_suspend(cantus: Voice, request: Request) -> bool:
    """Whether P16 has a consonant preparation over this cantus firmus.

    The held note is a 7th above, or a 2nd below, the next-to-last cantus note,
    and it must first be consonant with the note before that.
    """
    earlier, under = cantus.pitches[-3:-1]
    held = under.step + (-1 if request.below else 6)
    above = (held - earlier.step) % 7
    size = -((earlier.step - held) % 7) if request.below else above
    for prepared in naturals(earlier.step + size, earlier.step + size, request.mode):
        low, high = sorted((earlier, prepared), key=lambda p: p.midi)
        if interval(low, high).is_consonant:
            return True
    return False


def _judge(
    cantus: Voice, request: Request, rhythm: Rhythm
) -> Callable[[Line, bool], bool]:
    """The test of a line in one rhythm, as an opening or finished."""
    measures, required = len(cantus.notes), can_suspend(cantus, request)

    def fits(line: Line, partial: bool) -> bool:
        """Judge an opening or a finished line."""
        made = assemble(cantus, florid_voice(line, rhythm), request)
        ends_well = not required or cadence_suspended(made, measures)
        return ends_well and allowed(made, partial)

    return fits


def _problem(cantus: Voice, request: Request, rhythm: Rhythm) -> Problem:
    """The search for pitches in one rhythm."""
    fits = _judge(cantus, request, rhythm)
    size = sum(not _held(rhythm, i) for i in range(len(rhythm)))
    domains: Sequence[Sequence[Pitch]] = domains_for(cantus, request, size)
    return Problem(domains, lambda x: fits(x, True), lambda x: fits(x, False))


def florid_candidates(cantus: Voice, request: Request, rng: Random) -> list[Exercise]:
    """Several florid lines, each in its own rhythm."""
    found = []
    for _ in range(ATTEMPTS):
        rhythm = random_rhythm(len(cantus.notes), rng)
        if line := solve(_problem(cantus, request, rhythm), rng, BUDGET):
            found.append(assemble(cantus, florid_voice(line, rhythm), request))
        if len(found) == CANDIDATES:
            break
    return found
