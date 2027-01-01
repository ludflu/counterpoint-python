"""Line up two voices: what sounds at each note of a counterpoint."""

from bisect import bisect_right
from collections.abc import Sequence
from dataclasses import dataclass
from functools import cached_property, lru_cache

from counterpoint.model import Exercise, Voice
from counterpoint.pitch import Pitch
from counterpoint.rules.first_species import dissonance
from counterpoint.rules.voices import (
    CounterpointPair,
    LineNote,
    MovingLine,
    Position,
    VoicePair,
)


def _line(exercise: Exercise, other: int, against: Sequence[Pitch]) -> MovingLine:
    """A counterpoint's notes, judged against the cantus note under each."""
    voice = exercise.voices[other]
    tied = (False, *(note.tied for note in voice.notes[:-1]))
    rows = zip(voice.pitches, places(voice), tied, against)
    return MovingLine(
        tuple(
            LineNote(pitch, *place, held, dissonance((pitch, cantus)))
            for pitch, place, held, cantus in rows
        )
    )


def pair_of(exercise: Exercise, other: int) -> tuple[CounterpointPair, tuple[int, int]]:
    """A counterpoint against the cantus firmus, with their indexes top first."""
    voice = exercise.voices[other]
    measures = tuple(int(onset) for onset in voice.onsets)
    against = tuple(exercise.cantus.pitches[m] for m in measures)
    upper, lower = sorted((other, exercise.cantus_index))
    cantus_is_upper = upper == exercise.cantus_index
    lines = (against, voice.pitches) if cantus_is_upper else (voice.pitches, against)
    ticks = (tick % PER_MEASURE for tick in voice.ticks)
    positions = tuple(map(Position, *lines, measures, ticks))
    line = _line(exercise, other, against)
    return CounterpointPair(positions, cantus_is_upper, line), (upper, lower)


def places(voice: Voice) -> Sequence[tuple[int, int]]:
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

    times: Sequence[int]
    notes: Sequence[Sequence[int | None]]

    @cached_property
    def measures(self) -> Sequence[int]:
        """The measure of each moment, counted from 0."""
        return tuple(time // PER_MEASURE for time in self.times)

    @cached_property
    def downbeats(self) -> Sequence[bool]:
        """Whether each moment opens a measure."""
        return tuple(time % PER_MEASURE == 0 for time in self.times)


def _sounding(onsets: Sequence[int], time: int) -> int | None:
    """Which note of a voice is sounding, if it has entered."""
    return bisect_right(onsets, time) - 1 if time >= onsets[0] else None


@lru_cache(maxsize=1024)
def _lined_up(onsets: Sequence[Sequence[int]]) -> Timeline:
    """The timeline for a set of rhythms, which searches revisit often."""
    times = tuple(sorted({time for each in onsets for time in each}))
    notes = tuple(tuple(_sounding(each, time) for each in onsets) for time in times)
    return Timeline(times, notes)


def timeline(exercise: Exercise) -> Timeline:
    """Line up all the voices."""
    return _lined_up(tuple(voice.ticks for voice in exercise.voices))


def duo(exercise: Exercise, top: int, bottom: int) -> VoicePair:
    """Any two voices, at each moment both are sounding."""
    line = timeline(exercise)
    upper, lower = exercise.voices[top].pitches, exercise.voices[bottom].pitches
    positions = tuple(
        Position(upper[n[top]], lower[n[bottom]], *divmod(time, PER_MEASURE))
        for time, n in zip(line.times, line.notes)
        if None not in (n[top], n[bottom])
    )
    return VoicePair(positions, top == exercise.cantus_index)
