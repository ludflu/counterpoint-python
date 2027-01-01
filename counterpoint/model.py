"""Exercises, voices, modes and violations."""

from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum
from fractions import Fraction
from functools import cached_property
from itertools import accumulate

from counterpoint.pitch import LETTERS, Pitch

WHOLE = Fraction(1)


class Mode(Enum):
    """A church mode, named by the letter of its final."""

    DORIAN = "D"
    PHRYGIAN = "E"
    LYDIAN = "F"
    MIXOLYDIAN = "G"
    AEOLIAN = "A"
    IONIAN = "C"

    @property
    def final(self) -> int:
        """Letter index of the final."""
        return LETTERS.index(self.value)

    @property
    def allows_b_flat(self) -> bool:
        """Whether B flat may be used freely."""
        return self in (Mode.DORIAN, Mode.LYDIAN)

    @property
    def raised_third(self) -> str | None:
        """The letter raised to give a major 3rd over the final, if it must be."""
        return {Mode.DORIAN: "F", Mode.PHRYGIAN: "G", Mode.AEOLIAN: "C"}.get(self)

    @property
    def raised_cadence_letter(self) -> str | None:
        """The letter raised at a cadence, if this mode raises one."""
        return {Mode.DORIAN: "C", Mode.MIXOLYDIAN: "F", Mode.AEOLIAN: "G"}.get(self)


@dataclass(frozen=True)
class Note:
    """A pitch held for a duration in whole notes, optionally tied onward."""

    pitch: Pitch
    duration: Fraction = WHOLE
    tied: bool = False


@dataclass(frozen=True)
class Voice:
    """One line of an exercise, with any opening rest and its species."""

    notes: Sequence[Note]
    rest: Fraction = Fraction(0)
    species: int = 1

    @cached_property
    def onsets(self) -> Sequence[Fraction]:
        """When each note starts, in whole notes."""
        lengths = (note.duration for note in self.notes[:-1])
        return tuple(accumulate(lengths, initial=self.rest))

    @cached_property
    def ticks(self) -> Sequence[int]:
        """The onsets counted in eighth notes."""
        return tuple(int(onset * 8) for onset in self.onsets)

    @cached_property
    def pitches(self) -> Sequence[Pitch]:
        """The pitches in order."""
        return tuple(note.pitch for note in self.notes)


def sung(voice: Voice) -> Voice:
    """The voice as heard melodically: each tied pair is one note."""
    notes: list[Note] = []
    for note in voice.notes:
        last = notes[-1] if notes else None
        if last and last.tied and last.pitch == note.pitch:
            note = Note(note.pitch, last.duration + note.duration, note.tied)
            notes.pop()
        notes.append(note)
    return Voice(tuple(notes), voice.rest, voice.species)


def whole_notes(pitches: Sequence[Pitch]) -> Voice:
    """A voice moving in whole notes."""
    return Voice(tuple(Note(p) for p in pitches))


@dataclass(frozen=True)
class Exercise:
    """A cantus firmus and its counterpoints, ordered from top to bottom."""

    mode: Mode
    voices: Sequence[Voice]
    cantus_index: int

    @property
    def cantus(self) -> Voice:
        """The cantus firmus."""
        return self.voices[self.cantus_index]

    @property
    def counterpoint_indexes(self) -> Sequence[int]:
        """Positions of every voice other than the cantus firmus."""
        return tuple(i for i in range(len(self.voices)) if i != self.cantus_index)


@dataclass(frozen=True)
class Violation:
    """One broken rule at one place. Voices are indexes, counted from the top."""

    rule: str
    measure: int
    voices: Sequence[int]
    message: str
