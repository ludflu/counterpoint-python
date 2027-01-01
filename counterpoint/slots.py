"""Line up two voices: what sounds at each note of a counterpoint."""

from bisect import bisect_right
from dataclasses import dataclass, replace
from functools import cached_property, lru_cache

from counterpoint.model import Exercise, Voice
from counterpoint.rules.first_species import Pair


def pair_of(exercise: Exercise, other: int) -> tuple[Pair, tuple[int, int]]:
    """A counterpoint against the cantus firmus, with their indexes top first."""
    voice, cantus = exercise.voices[other], exercise.cantus.pitches
    measures = tuple(int(onset) for onset in voice.onsets)
    held = tuple(cantus[m] for m in measures)
    upper, lower = sorted((other, exercise.cantus_index))
    cantus_is_upper = upper == exercise.cantus_index
    lines = (held, voice.pitches) if cantus_is_upper else (voice.pitches, held)
    downbeats = tuple(onset.denominator == 1 for onset in voice.onsets)
    tied = (False, *(note.tied for note in voice.notes[:-1]))
    pair = Pair(*lines, cantus_is_upper, measures, downbeats, tied)
    return replace(pair, rhythm=_places(voice)), (upper, lower)


def _places(voice: Voice) -> tuple[tuple[int, int], ...]:
    """Where each note starts in its measure, and how long it is."""
    return tuple(
        (tick % PER_MEASURE, int(note.duration * PER_MEASURE))
        for tick, note in zip(voice.ticks, voice.notes)
    )


# Onsets are counted in eighths, the shortest note, so that they are integers.
PER_MEASURE = 8


@dataclass(frozen=True)
class Timeline:
    """Every moment at which some voice starts a note."""

    times: tuple[int, ...]
    notes: tuple[tuple[int | None, ...], ...]

    @cached_property
    def measures(self) -> tuple[int, ...]:
        """The measure of each moment, counted from 0."""
        return tuple(time // PER_MEASURE for time in self.times)

    @cached_property
    def downbeats(self) -> tuple[bool, ...]:
        """Whether each moment opens a measure."""
        return tuple(time % PER_MEASURE == 0 for time in self.times)


def _sounding(onsets: tuple[int, ...], time: int) -> int | None:
    """Which note of a voice is sounding, if it has entered."""
    return bisect_right(onsets, time) - 1 if time >= onsets[0] else None


@lru_cache(maxsize=1024)
def _lined_up(onsets: tuple[tuple[int, ...], ...]) -> Timeline:
    """The timeline for a set of rhythms, which searches revisit often."""
    times = tuple(sorted({time for each in onsets for time in each}))
    notes = tuple(tuple(_sounding(each, time) for each in onsets) for time in times)
    return Timeline(times, notes)


def timeline(exercise: Exercise) -> Timeline:
    """Line up all the voices."""
    return _lined_up(tuple(voice.ticks for voice in exercise.voices))


def duo(exercise: Exercise, top: int, bottom: int) -> Pair:
    """Any two voices, at each moment both are sounding."""
    line = timeline(exercise)
    rows = [(i, n) for i, n in enumerate(line.notes) if None not in (n[top], n[bottom])]
    pitches = exercise.voices[top].pitches, exercise.voices[bottom].pitches
    upper = tuple(pitches[0][n[top]] for _, n in rows)
    lower = tuple(pitches[1][n[bottom]] for _, n in rows)
    measures = tuple(line.measures[i] for i, _ in rows)
    downbeats = tuple(line.downbeats[i] for i, _ in rows)
    return Pair(upper, lower, top == exercise.cantus_index, measures, downbeats)
