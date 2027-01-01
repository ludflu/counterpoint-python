"""Three voices with one in fourth species or florid.

Set the three in whole notes, keep a setting that can carry the ending
suspension, then give one voice its rhythm and search for its pitches.
"""

from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, replace
from functools import partial
from itertools import combinations
from random import Random

from counterpoint.generate import MOST_BROKEN, Ties, suspended
from counterpoint.generate_common import NoSolution, naturals
from counterpoint.generate_florid import Rhythm, florid_voice, random_rhythm
from counterpoint.generate_moving import Part, letters_for
from counterpoint.generate_three import Setting, quick_trio
from counterpoint.model import Exercise, Voice
from counterpoint.pitch import Pitch
from counterpoint.preferences import score
from counterpoint.rules.held_trio import clashes, resolution_taken
from counterpoint.search import Line, Problem, solve
from counterpoint.validate import style_faults, validate

FRAMES = 12
CANDIDATES = 2
# Rhythms tried per florid frame.
RHYTHMS = 4
BUDGET = 2000
REACH = 4
# The moving voice may go this many steps above the cantus firmus's highest note.
CEILING = 10


@dataclass(frozen=True)
class Frame:
    """A setting in whole notes and the voice of it that will move."""

    whole: Exercise
    mover: int

    @property
    def measures(self) -> int:
        """The length of the cantus firmus."""
        return len(self.whole.cantus.notes)


@dataclass(frozen=True)
class Shape:
    """A rhythm for the moving voice: how to build it from its free pitches."""

    free: int
    build: object
    required: bool


def _chord(frame: Frame, measure: int, pitch: Pitch) -> Sequence[Pitch]:
    """One measure of the frame with the moving voice on a given pitch."""
    return tuple(
        pitch if j == frame.mover else voice.pitches[measure]
        for j, voice in enumerate(frame.whole.voices)
    )


def _register(frame: Frame) -> Sequence[Pitch]:
    """The natural pitches near the line the moving voice replaces."""
    steps = [p.step for p in frame.whole.voices[frame.mover].pitches]
    ceiling = max(p.step for p in frame.whole.cantus.pitches) + CEILING
    high = min(max(steps) + REACH, ceiling)
    return naturals(min(steps) - REACH, high, frame.whole.mode)


def _carries(frame: Frame, held: Pitch) -> bool:
    """Whether a pitch can be prepared, suspended and resolved cleanly."""
    n = frame.measures
    if clashes(_chord(frame, n - 3, held)) or not clashes(_chord(frame, n - 2, held)):
        return False
    for alter in (0, 1):
        below = _chord(frame, n - 2, Pitch(held.step - 1, alter))
        if not (clashes(below) or resolution_taken(below, frame.mover)):
            return True
    return False


def can_hold(frame: Frame) -> bool:
    """Q5: whether the other two voices allow an ending suspension."""
    return any(_carries(frame, pitch) for pitch in _register(frame))


def _domains(frame: Frame, size: int) -> Sequence[Sequence[Pitch]]:
    """Candidate pitches for the free notes, with sharps near the end."""
    plain = _register(frame)
    domains = [plain] * size
    for back, left in ((1, 0), (2, 1), (3, 1)):
        letters = letters_for(frame.whole.mode, left)
        letters = letters[:1] if back == 2 else letters[1:] if back == 3 else letters
        domains[-back] = plain + tuple(
            Pitch(p.step, 1) for p in plain if p.letter in letters
        )
    return tuple(domains)


def _assemble(frame: Frame, part: Voice) -> Exercise:
    """The frame with its moving voice, cut to the measures reached."""
    reached = int(part.onsets[-1]) + 1
    voices = [Voice(v.notes[:reached]) for v in frame.whole.voices]
    voices[frame.mover] = part
    return replace(frame.whole, voices=tuple(voices))


def _suspends(frame: Frame, made: Exercise) -> bool:
    """Whether the next-to-last measure, once reached, opens on a suspension."""
    part, measure = made.voices[frame.mover], frame.measures - 2
    for i, onset in enumerate(part.onsets):
        if onset == measure:
            held = i > 0 and part.notes[i - 1].tied
            return held and clashes(_chord(frame, measure, part.pitches[i]))
    return True


def _judge(frame: Frame, shape: Shape) -> Callable[[Line, bool], bool]:
    """The test of a line in one shape, as an opening or finished."""

    def fits(line: Line, partial: bool) -> bool:
        """Judge an opening or a finished line."""
        made = _assemble(frame, shape.build(line))
        if shape.required and not _suspends(frame, made):
            return False
        faults = validate(made, partial) or style_faults(made, partial)
        return not any(frame.mover in v.voices for v in faults)

    return fits


def _search(frame: Frame, shape: Shape, rng: Random) -> Exercise | None:
    """One finished exercise in a shape, if the search finds it."""
    fits = _judge(frame, shape)
    domains = _domains(frame, shape.free)
    problem = Problem(domains, lambda x: fits(x, True), lambda x: fits(x, False))
    line = solve(problem, rng, BUDGET)
    return _assemble(frame, shape.build(line)) if line else None


def _tied_shapes(frame: Frame, broken: int, required: bool) -> Iterator[Shape]:
    """Fourth species rhythms with a given number of broken ties."""
    for which in combinations(range(1, frame.measures - 1), broken):
        ties = Ties(frame.measures, frozenset(which))
        build = partial(suspended, ties=ties)
        yield Shape(frame.measures + broken, build, required)


def _florid_shape(rhythm: Rhythm, required: bool) -> Shape:
    """One florid rhythm."""
    free = sum(not (i and rhythm[i - 1].tied) for i in range(len(rhythm)))
    return Shape(free, lambda line: florid_voice(line, rhythm), required)


def _best(frame: Frame, shapes: Iterator[Shape], rng: Random) -> Exercise | None:
    """The best of the first few exercises found among some shapes."""
    found = []
    for shape in shapes:
        if made := _search(frame, shape, rng):
            found.append(made)
        if len(found) == CANDIDATES:
            break
    return max(found, key=score, default=None)


def _rounds(frames: list[Frame], species: int, rng: Random) -> Iterator[tuple]:
    """Each (frame, shapes) to try, keeping ties and the suspension first."""
    for required in (True, False):
        suited = [f for f in frames if not required or can_hold(f)]
        for broken in range(MOST_BROKEN + 1 if species == 4 else 1):
            for frame in suited:
                if species == 4:
                    yield frame, _tied_shapes(frame, broken, required)
                    continue
                rhythms = (random_rhythm(frame.measures, rng) for _ in range(RHYTHMS))
                yield frame, (_florid_shape(r, required) for r in rhythms)


def _frames(setting: Setting, mover: int, rng: Random) -> list[Frame]:
    """Several settings in whole notes, those that lie lowest first."""
    found = (quick_trio(setting, rng) for _ in range(FRAMES))
    frames = [Frame(whole, mover) for whole in found if whole]
    return sorted(frames, key=_height)


def _height(frame: Frame) -> int:
    """The highest note of a setting."""
    return max(p.midi for voice in frame.whole.voices for p in voice.pitches)


def generate_held(setting: Setting, part: Part, rng: Random) -> Exercise:
    """A three-voice exercise with one voice in fourth species or florid."""
    frames = _frames(setting, part.mover, rng)
    frames = [_marked(frame, part.species) for frame in frames]
    for frame, shapes in _rounds(frames, part.species, rng):
        if made := _best(frame, shapes, rng):
            return made
    raise NoSolution("no moving line found for this cantus firmus")


def _marked(frame: Frame, species: int) -> Frame:
    """The frame with its moving voice declared in its species."""
    voices = list(frame.whole.voices)
    voices[frame.mover] = replace(voices[frame.mover], species=species)
    return replace(frame, whole=replace(frame.whole, voices=tuple(voices)))
