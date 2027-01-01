"""Line up two voices: what sounds at each note of a counterpoint."""

from counterpoint.model import Exercise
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
    return Pair(*lines, cantus_is_upper, measures, downbeats), (upper, lower)
