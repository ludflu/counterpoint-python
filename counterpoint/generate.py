"""Rule-driven generation of cantus firmi and counterpoints."""

from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations
from random import Random

from counterpoint.model import Exercise, Mode, Note, Voice, whole_notes
from counterpoint.pitch import Pitch
from counterpoint.preferences import melody_score, score
from counterpoint.search import Line, Problem, solve
from counterpoint.validate import style_faults, validate, validate_cantus

PER_MEASURE = {1: 1, 2: 2, 3: 4, 4: 2}
CANDIDATES = 20
# Long lines are slow to find, so third species compares fewer of them.
THIRD_SPECIES_CANDIDATES = 6
ATTEMPTS = 120
# Fourth species: searches with every tie kept, then per choice of broken ties.
TIED_ATTEMPTS = 30
# A search this often empty-handed has almost certainly nothing to find.
GIVE_UP = 4
BROKEN_ATTEMPTS = 2
MOST_BROKEN = 2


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
    middle = naturals(home - 3, home + 7, mode)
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


def assemble(cantus: Voice, part: Voice, request: Request) -> Exercise:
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


def _counterpoint_problem(cantus: Voice, request: Request) -> Problem:
    """The search for a counterpoint to a given cantus firmus."""
    domains = domains_for(cantus, request, _size(cantus, request.species))

    def judge(line: Line, partial: bool) -> bool:
        """Judge an opening or a finished line."""
        part = _part(line, request.species, len(line) == len(domains))
        return allowed(assemble(cantus, part, request), partial)

    return Problem(
        domains, lambda line: judge(line, True), lambda line: judge(line, False)
    )


def _candidates(cantus: Voice, request: Request, rng: Random) -> list[Exercise]:
    """Several counterpoints to a cantus firmus, fewer if they are hard to find."""
    problem = _counterpoint_problem(cantus, request)
    wanted = THIRD_SPECIES_CANDIDATES if request.species == 3 else CANDIDATES
    found = []
    for _ in range(ATTEMPTS):
        if line := solve(problem, rng):
            part = _part(line, request.species)
            found.append(assemble(cantus, part, request))
        if len(found) == wanted:
            break
    return found


@dataclass(frozen=True)
class Ties:
    """What a fourth species search may do: which ties to break, whether to cross."""

    measures: int
    broken: frozenset[int] = frozenset()
    crossing: bool = False

    @property
    def slots(self) -> int:
        """How many half and final notes the counterpoint has."""
        return 2 * self.measures - 2

    def held(self, slot: int) -> bool:
        """Whether the note in a slot, counted from 0, repeats the one before."""
        downbeat = slot % 2 == 1 and slot < self.slots - 1
        return downbeat and (slot + 1) // 2 not in self.broken


def _tied_pitches(line: Line, ties: Ties) -> list[Pitch]:
    """Spread the freely chosen pitches over the slots, as far as they reach."""
    free, out = iter(line), []
    for slot in range(ties.slots):
        pitch = out[-1] if ties.held(slot) else next(free, None)
        if pitch is None:
            break
        out.append(pitch)
    return out


def suspended(line: Line, ties: Ties) -> Voice:
    """The fourth species voice for the chosen pitches."""
    half = Fraction(1, 2)
    pitches = _tied_pitches(line, ties)
    notes = [Note(p, half, ties.held(i + 1)) for i, p in enumerate(pitches)]
    if len(notes) == ties.slots:
        notes[-1] = Note(pitches[-1])
    return Voice(tuple(notes), half, 4)


def _tied_allowed(
    cantus: Voice, request: Request, ties: Ties
) -> Callable[[Line, bool], bool]:
    """The judge of a fourth species line, as openings or finished."""
    excused = "C8" if ties.crossing else ""

    def judge(line: Line, partial: bool) -> bool:
        """Judge an opening or a finished line."""
        made = assemble(cantus, suspended(line, ties), request)
        return allowed(made, partial, excused)

    return judge


def _tied_problem(cantus: Voice, request: Request, ties: Ties) -> Problem:
    """The search for a fourth species line with the given ties."""
    judge = _tied_allowed(cantus, request, ties)
    domains = domains_for(cantus, request, ties.measures + len(ties.broken))
    return Problem(
        domains, lambda line: judge(line, True), lambda line: judge(line, False)
    )


def _tied_solutions(
    cantus: Voice, request: Request, search: tuple[Ties, int, Random]
) -> list[Exercise]:
    """Up to CANDIDATES lines with one pattern of ties."""
    ties, attempts, rng = search
    problem, found = _tied_problem(cantus, request, ties), []
    for tried in range(attempts):
        if line := solve(problem, rng):
            found.append(assemble(cantus, suspended(line, ties), request))
        if len(found) == CANDIDATES or (tried == GIVE_UP and not found):
            break
    return found


def _fourth_plans(measures: int, rng: Random) -> Iterator[Ties]:
    """Searches to try in turn: voices cross before one more tie is broken."""
    for count in range(MOST_BROKEN + 1):
        choices = list(combinations(range(1, measures - 1), count))
        rng.shuffle(choices)
        for crossing in (False, True):
            for broken in choices:
                yield Ties(measures, frozenset(broken), crossing)


def _fourth_candidates(cantus: Voice, request: Request, rng: Random) -> list[Exercise]:
    """Lines with as few broken ties as the cantus firmus allows."""
    for ties in _fourth_plans(len(cantus.notes), rng):
        attempts = BROKEN_ATTEMPTS if ties.broken else TIED_ATTEMPTS
        if found := _tied_solutions(cantus, request, (ties, attempts, rng)):
            return found
    return []


def _maker(species: int) -> Callable[..., list[Exercise]]:
    """The search that writes a species."""
    if species == 5:
        # Imported here because that module builds on this one.
        from counterpoint.generate_florid import florid_candidates

        return florid_candidates
    return _fourth_candidates if species == 4 else _candidates


def generate_counterpoint(cantus: Voice, request: Request, rng: Random) -> Exercise:
    """The best of several counterpoints to a cantus firmus."""
    if found := _maker(request.species)(cantus, request, rng):
        return max(found, key=score)
    raise NoSolution("no counterpoint found for this cantus firmus")


def _suits(cantus: Voice, request: Request) -> bool:
    """Whether a new cantus firmus allows what the species should end with."""
    if request.species != 5:
        return True
    from counterpoint.generate_florid import can_suspend

    return can_suspend(cantus, request)


def generate_exercise(request: Request, rng: Random) -> Exercise:
    """A new cantus firmus with a counterpoint, retrying barren cantus firmi."""
    for _ in range(20):
        cantus = generate_cantus(request, rng)
        if not _suits(cantus, request):
            continue
        try:
            return generate_counterpoint(cantus, request, rng)
        except NoSolution:
            continue
    raise NoSolution("no exercise found")
