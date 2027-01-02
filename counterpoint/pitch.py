"""Spelled pitches and the intervals between them."""

import re
from dataclasses import dataclass
from functools import cache, cached_property

LETTERS = "CDEFGAB"
SEMITONES = (0, 2, 4, 5, 7, 9, 11)
ACCIDENTALS = {"": 0, "#": 1, "b": -1}
SPELLING = re.compile(r"([A-G])([#b]?)(-?[0-9]+)")


@dataclass(frozen=True)
class Pitch:
    """A spelled pitch: diatonic step (C0 is 0) and chromatic alteration."""

    step: int
    alter: int = 0

    def __hash__(self) -> int:
        """Cheaper than the generated hash, and searches hash pitches often."""
        return self.step * 4 + self.alter

    @cached_property
    def midi(self) -> int:
        """MIDI note number."""
        octave, letter = divmod(self.step, 7)
        return 12 * (octave + 1) + SEMITONES[letter] + self.alter

    @property
    def letter(self) -> str:
        """Letter name without accidental or octave."""
        return LETTERS[self.step % 7]

    def __str__(self) -> str:
        """Scientific pitch notation, such as C#4."""
        accidental = {0: "", 1: "#", -1: "b"}[self.alter]
        return f"{self.letter}{accidental}{self.step // 7}"


def parse_pitch(text: str) -> Pitch:
    """Read scientific pitch notation such as Bb3."""
    found = SPELLING.fullmatch(text)
    if not found:
        raise ValueError(f"not a pitch: {text!r}")
    letter, accidental, octave = found.groups()
    return Pitch(int(octave) * 7 + LETTERS.index(letter), ACCIDENTALS[accidental])


@dataclass(frozen=True)
class Interval:
    """A signed interval, measured in diatonic steps and semitones."""

    steps: int
    semitones: int

    @property
    def number(self) -> int:
        """Size in diatonic steps, ignoring direction."""
        return abs(self.steps)

    @property
    def direction(self) -> int:
        """1 for up, -1 for down, 0 for no change of letter."""
        return (self.steps > 0) - (self.steps < 0)

    @cached_property
    def simple(self) -> tuple[int, int]:
        """(steps, semitones) with whole octaves removed."""
        sign = -1 if self.steps < 0 else 1
        octaves, steps = divmod(abs(self.steps), 7)
        return steps, sign * self.semitones - 12 * octaves

    @property
    def simple_size(self) -> tuple[int, int]:
        """Like simple, but the same whether the interval rises or falls."""
        return Interval(self.number, abs(self.semitones)).simple

    @cached_property
    def is_perfect(self) -> bool:
        """Whether this is a unison, fifth or octave, simple or compound."""
        return self.simple in {(0, 0), (4, 7)}

    @cached_property
    def is_consonant(self) -> bool:
        """Whether this is consonant above the lowest voice."""
        return self.is_perfect or self.simple in {(2, 3), (2, 4), (5, 8), (5, 9)}


@cache
def interval(start: Pitch, end: Pitch) -> Interval:
    """The interval leading from one pitch to another."""
    return Interval(end.step - start.step, end.midi - start.midi)
