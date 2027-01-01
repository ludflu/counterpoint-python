"""Generate two voices together against a cantus firmus, a chord at a time."""

from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise, product
from random import Random

from counterpoint.generate import generate_cantus
from counterpoint.generate_common import NoSolution, Request, naturals
from counterpoint.model import Exercise, Mode, Voice, whole_notes
from counterpoint.pitch import Pitch
from counterpoint.preferences import score
from counterpoint.rules.first_species import dissonance
from counterpoint.rules.three_voices import (
    Chord,
    bad_first_chord,
    bad_last_chord,
    off_final,
    upper_clash,
)
from counterpoint.search import Problem, solve
from counterpoint.validate import style_faults, validate

CANDIDATES = 8
ATTEMPTS = 40
BUDGET = 6000


@dataclass(frozen=True)
class Setting:
    """A cantus firmus and where it sits: 0 top, 1 middle, 2 bottom."""

    cantus: Voice
    mode: Mode
    position: int


def _ranges(setting: Setting) -> list[tuple[int, int]]:
    """The diatonic range of each new voice, top first."""
    steps = [p.step for p in setting.cantus.pitches]
    low, high = min(steps), max(steps)
    above = [(low + 2, high + 11), (low, high + 9)]
    below = [(low - 9, high), (low - 13, high - 4)]
    return {0: below, 1: [above[0], below[1]], 2: above}[setting.position]


def _raised(options: Sequence[Pitch], setting: Setting, i: int) -> tuple:
    """Add the leading tone before the end and the major 3rd at the end."""
    size, mode = len(setting.cantus.notes), setting.mode
    letters = {size - 2: mode.raised_cadence_letter, size - 1: mode.raised_third}
    letter = letters.get(i)
    return options + tuple(Pitch(p.step, 1) for p in options if p.letter == letter)


def _ordered_voices(chord: Chord) -> bool:
    """No crossing, and no unison or wide gap between neighbours."""
    pairs = pairwise(chord)
    return all(a.midi >= b.midi and a.step - b.step <= 11 for a, b in pairs)


def _chord_fits(chord: Chord, setting: Setting, i: int) -> bool:
    """Whether a chord can stand at a position, before looking at movement."""
    size = len(setting.cantus.notes)
    if dissonance(chord) or upper_clash(chord) or not _ordered_voices(chord):
        return False
    if i in (0, size - 1):
        bad = bad_first_chord if i == 0 else bad_last_chord
        return not (bad(chord) or off_final(chord, setting.mode))
    return len({p.midi for p in chord}) == len(chord)


def _chords_at(setting: Setting, i: int) -> Sequence[Chord]:
    """Every usable choice of the two new notes under or over a cantus note."""
    first, second = (
        _raised(naturals(low, high, setting.mode), setting, i)
        for low, high in _ranges(setting)
    )
    note, at = setting.cantus.pitches[i], setting.position
    chords = (pair[:at] + (note,) + pair[at:] for pair in product(first, second))
    return tuple(c for c in chords if _chord_fits(c, setting, i))


def _assemble(setting: Setting, chords: Sequence[Chord]) -> Exercise:
    """An exercise from the chords chosen so far."""
    lines = list(zip(*chords))
    voices = [whole_notes(line) for line in lines]
    voices[setting.position] = Voice(setting.cantus.notes[: len(chords)])
    return Exercise(setting.mode, tuple(voices), setting.position)


def _allowed(exercise: Exercise, partial: bool) -> bool:
    """No broken rule or avoided preference that involves a new voice."""
    mine = set(exercise.counterpoint_indexes)
    if any(mine & set(v.voices) for v in validate(exercise, partial)):
        return False
    return not any(mine & set(v.voices) for v in style_faults(exercise, partial))


def _distance(before: Chord, after: Chord) -> int:
    """How far the voices travel between two chords."""
    return sum(abs(a.step - b.step) for a, b in zip(before, after)) // 2


def trio_problem(setting: Setting) -> Problem:
    """The search for the two new voices."""
    size = len(setting.cantus.notes)
    return Problem(
        tuple(_chords_at(setting, i) for i in range(size)),
        lambda chords: _allowed(_assemble(setting, chords), True),
        lambda chords: _allowed(_assemble(setting, chords), False),
        _distance,
    )


def quick_trio(setting: Setting, rng: Random) -> Exercise | None:
    """One pair of voices, not compared with others, if the search finds it."""
    chords = solve(trio_problem(setting), rng, BUDGET)
    return _assemble(setting, chords) if chords else None


def generate_trio(setting: Setting, rng: Random) -> Exercise:
    """The best of several pairs of voices for a cantus firmus."""
    problem = trio_problem(setting)
    found = []
    for _ in range(ATTEMPTS):
        if chords := solve(problem, rng, BUDGET):
            found.append(_assemble(setting, chords))
        if len(found) == CANDIDATES:
            break
    if found:
        return max(found, key=score)
    raise NoSolution("no three-voice setting found for this cantus firmus")


def _lifted(cantus: Voice) -> Voice:
    """Up an octave, so that two voices below it do not growl."""
    return whole_notes(tuple(Pitch(p.step + 7, p.alter) for p in cantus.pitches))


def new_cantus(request: Request, position: int, rng: Random) -> Voice:
    """A cantus firmus placed to suit its position."""
    cantus = generate_cantus(request, rng)
    return _lifted(cantus) if position == 0 else cantus


def generate_exercise(request: Request, position: int, rng: Random) -> Exercise:
    """A new cantus firmus with two voices, retrying barren cantus firmi."""
    for _ in range(10):
        cantus = new_cantus(request, position, rng)
        try:
            return generate_trio(Setting(cantus, request.mode, position), rng)
        except NoSolution:
            continue
    raise NoSolution("no exercise found")
