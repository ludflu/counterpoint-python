"""Rule-driven generation of cantus firmi and counterpoints."""

from dataclasses import dataclass
from fractions import Fraction
from random import Random

from counterpoint.model import Exercise, Mode, Note, Voice, whole_notes
from counterpoint.pitch import Pitch
from counterpoint.preferences import melody_score, score
from counterpoint.search import Line, Problem, solve
from counterpoint.validate import style_faults, validate, validate_cantus

PER_MEASURE = {1: 1, 2: 2, 3: 4}
CANDIDATES = 20
# Long lines are slow to find, so third species compares fewer of them.
THIRD_SPECIES_CANDIDATES = 6
ATTEMPTS = 120


class NoSolution(Exception):
    """The search found nothing that satisfies the rules."""


@dataclass(frozen=True)
class Request:
    """What to generate."""

    mode: Mode = Mode.DORIAN
    below: bool = False
    length: int | None = None
    species: int = 1


def _naturals(low: int, high: int, mode: Mode) -> tuple[Pitch, ...]:
    """The pitches usable between two diatonic steps."""
    plain = [Pitch(step) for step in range(low, high + 1)]
    if mode.allows_b_flat:
        plain += [Pitch(p.step, -1) for p in plain if p.letter == "B"]
    return tuple(plain)


def _home(mode: Mode) -> int:
    """The step of the final from which a cantus firmus is built."""
    return (3 if mode is Mode.AEOLIAN else 4) * 7 + mode.final


def _good_cantus(line: Line, mode: Mode, partial: bool) -> bool:
    """Whether a cantus firmus breaks no rule and no melodic preference."""
    voice = whole_notes(line)
    if validate_cantus(voice, mode, partial):
        return False
    return not style_faults(Exercise(mode, (voice,), 0), partial)


def _cantus_problem(mode: Mode, length: int) -> Problem:
    """The search for a cantus firmus."""
    home = _home(mode)
    middle = _naturals(home - 3, home + 7, mode)
    ends = (Pitch(home),)
    domains = (ends, *[middle] * (length - 3), (Pitch(home + 1),), ends)
    return Problem(
        domains,
        lambda line: _good_cantus(line, mode, partial=True),
        lambda line: _good_cantus(line, mode, partial=False),
    )


def generate_cantus(request: Request, rng: Random) -> Voice:
    """The best of several generated cantus firmi."""
    found = []
    for _ in range(ATTEMPTS):
        length = request.length or rng.randint(9, 12)
        line = solve(_cantus_problem(request.mode, length), rng)
        found += [whole_notes(line)] if line else []
        if len(found) == CANDIDATES:
            break
    if not found:
        raise NoSolution("no cantus firmus found")
    return max(found, key=melody_score)


def _part(line: Line, species: int, finished: bool = True) -> Voice:
    """Give the chosen pitches the rhythm of the species."""
    value = Fraction(1, PER_MEASURE[species])
    notes = [Note(pitch, value) for pitch in line]
    if finished:
        notes[-1] = Note(line[-1])
    rest = value if species == 2 else Fraction(0)
    return Voice(tuple(notes), rest, species)


def _assemble(cantus: Voice, part: Voice, request: Request) -> Exercise:
    """Put the counterpoint above or below the cantus firmus."""
    measures = int(part.onsets[-1]) + 1
    shortened = Voice(cantus.notes[:measures])
    voices = (shortened, part) if request.below else (part, shortened)
    return Exercise(request.mode, voices, 0 if request.below else 1)


def _size(cantus: Voice, species: int) -> int:
    """How many notes the counterpoint has; second species opens with a rest."""
    length = len(cantus.notes)
    if species == 1:
        return length
    rests = 1 if species == 2 else 0
    return PER_MEASURE[species] * (length - 1) + 1 - rests


def _sharpened(options: tuple[Pitch, ...], letter: str | None) -> tuple[Pitch, ...]:
    """The options plus the raised form of one letter."""
    return options + tuple(Pitch(p.step, 1) for p in options if p.letter == letter)


def _domains(cantus: Voice, request: Request) -> tuple[tuple[Pitch, ...], ...]:
    """Candidate pitches for each note of the counterpoint."""
    steps = [p.step for p in cantus.pitches]
    low, high = min(steps), max(steps) + 11
    if request.below:
        low, high = min(steps) - 11, max(steps)
    size = _size(cantus, request.species)
    domains = [_naturals(low, high, request.mode)] * size
    domains[-2] = _sharpened(domains[-2], request.mode.raised_cadence_letter)
    if request.mode is Mode.AEOLIAN and request.species > 1:
        domains[-3] = _sharpened(domains[-3], "F")
    return tuple(domains)


def _allowed(exercise: Exercise, partial: bool) -> bool:
    """Whether the counterpoint breaks no rule and no avoided preference."""
    mine = exercise.counterpoint_indexes[0]
    if any(mine in v.voices for v in validate(exercise, partial)):
        return False
    return not any(mine in v.voices for v in style_faults(exercise, partial))


def _counterpoint_problem(cantus: Voice, request: Request) -> Problem:
    """The search for a counterpoint to a given cantus firmus."""
    domains = _domains(cantus, request)

    def allowed(line: Line, partial: bool) -> bool:
        """Judge an opening or a finished line."""
        part = _part(line, request.species, len(line) == len(domains))
        return _allowed(_assemble(cantus, part, request), partial)

    return Problem(
        domains, lambda line: allowed(line, True), lambda line: allowed(line, False)
    )


def _candidates(cantus: Voice, request: Request, rng: Random) -> list[Exercise]:
    """Several counterpoints to a cantus firmus, fewer if they are hard to find."""
    problem = _counterpoint_problem(cantus, request)
    wanted = THIRD_SPECIES_CANDIDATES if request.species == 3 else CANDIDATES
    found = []
    for _ in range(ATTEMPTS):
        if line := solve(problem, rng):
            part = _part(line, request.species)
            found.append(_assemble(cantus, part, request))
        if len(found) == wanted:
            break
    return found


def generate_counterpoint(cantus: Voice, request: Request, rng: Random) -> Exercise:
    """The best of several counterpoints to a cantus firmus."""
    if found := _candidates(cantus, request, rng):
        return max(found, key=score)
    raise NoSolution("no counterpoint found for this cantus firmus")


def generate_exercise(request: Request, rng: Random) -> Exercise:
    """A new cantus firmus with a counterpoint, retrying barren cantus firmi."""
    for _ in range(10):
        cantus = generate_cantus(request, rng)
        try:
            return generate_counterpoint(cantus, request, rng)
        except NoSolution:
            continue
    raise NoSolution("no exercise found")
