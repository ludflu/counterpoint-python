"""Three voices with one moving: set them in whole notes, then set one in motion."""

from dataclasses import dataclass, replace
from fractions import Fraction
from functools import partial
from random import Random

from counterpoint.generate import PER_MEASURE, NoSolution, naturals
from counterpoint.generate_three import Setting, generate_trio
from counterpoint.model import Exercise, Mode, Note, Voice
from counterpoint.pitch import Pitch
from counterpoint.preferences import score
from counterpoint.rules.first_species import dissonance
from counterpoint.rules.three_voices import upper_clash
from counterpoint.search import Problem, solve
from counterpoint.validate import style_faults, validate

CANDIDATES = 4
ATTEMPTS = 8
FRAMES = 12
BUDGET = 3000
REACH = 3


@dataclass(frozen=True)
class Motion:
    """A setting in whole notes, and which of its voices is to move."""

    frame: Exercise
    mover: int
    species: int
    suspend: bool = False

    @property
    def measures(self) -> int:
        """The length of the cantus firmus."""
        return len(self.frame.cantus.notes)

    @property
    def size(self) -> int:
        """How many notes the moving voice has."""
        rests = 1 if self.species == 2 else 0
        return PER_MEASURE[self.species] * (self.measures - 1) + 1 - rests

    @property
    def held(self) -> int:
        """The note that W4 may tie over, counted from 0."""
        return self.size - 4


def _voice(motion: Motion, line: tuple[Pitch, ...]) -> Voice:
    """The moving voice, as far as it has been chosen."""
    value = Fraction(1, PER_MEASURE[motion.species])
    notes = [Note(pitch, value) for pitch in line]
    if len(line) == motion.size:
        notes[-1] = Note(line[-1])
    at = motion.held
    if motion.species == 2 and len(line) > at + 1 and line[at] == line[at + 1]:
        notes[at] = Note(line[at], value, tied=True)
    rest = value if motion.species == 2 else Fraction(0)
    return Voice(tuple(notes), rest, motion.species)


def _assemble(motion: Motion, line: tuple[Pitch, ...]) -> Exercise:
    """The frame with its moving voice, cut to the measures reached."""
    part = _voice(motion, line)
    reached = int(part.onsets[-1]) + 1
    voices = [Voice(v.notes[:reached]) for v in motion.frame.voices]
    voices[motion.mover] = part
    return Exercise(motion.frame.mode, tuple(voices), motion.frame.cantus_index)


def _measure(motion: Motion, i: int) -> int:
    """The measure of the moving voice's note."""
    skipped = 1 if motion.species == 2 else 0
    return (i + skipped) // PER_MEASURE[motion.species]


def _letters(mode: Mode, left: int) -> tuple[str | None, ...]:
    """The letters that may be sharpened with this many measures to go."""
    if left == 0:
        return (mode.raised_third,)
    sixth = "F" if mode is Mode.AEOLIAN else None
    return (mode.raised_cadence_letter, sixth) if left == 1 else ()


def _usable(motion: Motion, i: int, pitch: Pitch) -> bool:
    """On a first beat, whether the note can stand with the other two."""
    per = PER_MEASURE[motion.species]
    if (i + (motion.species == 2)) % per:
        return True
    m = _measure(motion, i)
    chord = tuple(
        pitch if j == motion.mover else voice.pitches[m]
        for j, voice in enumerate(motion.frame.voices)
    )
    suspended = motion.suspend and i == motion.held + 1
    return suspended or not (dissonance(chord) or upper_clash(chord))


def _domain(motion: Motion, i: int) -> tuple[Pitch, ...]:
    """Candidate pitches for one note of the moving voice."""
    # Stay near the register of the whole-note line being replaced.
    steps = [p.step for p in motion.frame.voices[motion.mover].pitches]
    options = naturals(min(steps) - REACH, max(steps) + REACH, motion.frame.mode)
    left = motion.measures - 1 - _measure(motion, i)
    letters = _letters(motion.frame.mode, left)
    options += tuple(Pitch(p.step, 1) for p in options if p.letter in letters)
    return tuple(p for p in options if _usable(motion, i, p))


def _chord(motion: Motion, pitch: Pitch) -> tuple[Pitch, ...]:
    """The next-to-last measure, with the moving voice on the given pitch."""
    m = motion.measures - 2
    return tuple(
        pitch if j == motion.mover else voice.pitches[m]
        for j, voice in enumerate(motion.frame.voices)
    )


def resolution_taken(chord: tuple[Pitch, ...], mover: int) -> bool:
    """Whether another voice already has the note a suspension resolves to.

    The lowest voice an octave or more below is allowed, as in a 9-8.
    """
    goal = chord[mover]
    lowest = min(chord, key=lambda p: p.midi)
    return any(
        (other.letter, other.alter) == (goal.letter, goal.alter)
        and not (other == lowest and goal.step - other.step >= 7)
        for j, other in enumerate(chord)
        if j != mover
    )


def _suspension_due(motion: Motion, line: tuple[Pitch, ...]) -> bool:
    """When asked for a suspension, whether it is made and resolves cleanly."""
    at = motion.held
    if not motion.suspend or len(line) not in (at + 2, at + 3):
        return True
    chord = _chord(motion, line[-1])
    if len(line) == at + 3:
        return not resolution_taken(chord, motion.mover)
    return line[at] == line[at + 1] and dissonance(chord)


def _allowed(motion: Motion, line: tuple[Pitch, ...]) -> bool:
    """No broken rule or avoided preference involving the moving voice."""
    unfinished = len(line) < motion.size
    if not _suspension_due(motion, line):
        return False
    exercise = _assemble(motion, line)
    for judge in (validate, style_faults):
        if any(motion.mover in v.voices for v in judge(exercise, unfinished)):
            return False
    return True


def _candidates(motion: Motion, rng: Random) -> list[Exercise]:
    """Moving lines that fit one frame."""
    domains = tuple(_domain(motion, i) for i in range(motion.size))
    judge = partial(_allowed, motion)
    problem = Problem(domains, judge, judge)
    found = []
    for _ in range(ATTEMPTS):
        if line := solve(problem, rng, BUDGET):
            found.append(_assemble(motion, line))
        if len(found) == CANDIDATES:
            break
    return found


def _set_in_motion(plain: Motion, rng: Random) -> list[Exercise]:
    """Lines for one frame, with a suspension where second species can."""
    if plain.species == 2 and (found := _candidates(replace(plain, suspend=True), rng)):
        return found
    return _candidates(plain, rng)


@dataclass(frozen=True)
class Part:
    """Which voice moves, and in what species."""

    mover: int
    species: int


def generate_moving(setting: Setting, part: Part, rng: Random) -> Exercise:
    """A three-voice exercise with one moving voice."""
    for _ in range(FRAMES):
        frame = generate_trio(setting, rng)
        if found := _set_in_motion(Motion(frame, part.mover, part.species), rng):
            return max(found, key=score)
    raise NoSolution("no moving line found for this cantus firmus")
