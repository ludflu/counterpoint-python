"""Three voices with one moving: rules W2, W3, W4, W6 and W7."""

from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from functools import cached_property

from counterpoint.pitch import Pitch
from counterpoint.rules.base import line_rule, pair_rule, sonority_rule
from counterpoint.rules.cantus import repeated
from counterpoint.rules.first_species import dissonance, inner_unison
from counterpoint.rules.melody import Line
from counterpoint.rules.second_species import is_passing
from counterpoint.rules.third_species import follows_cambiata
from counterpoint.rules.three_voices import (
    Chords,
    bad_ending,
    bad_first_chord,
    bad_opening,
    bass_off_final,
    leap_into_perfect,
    lowest,
    no_cadence,
    off_final,
    parallel_perfects,
    upper_clash,
)


@dataclass(frozen=True)
class MoverNote:
    """One note of the moving voice."""

    at: int  # the moment it starts
    pitch: Pitch
    tick: int  # eighth of the measure
    length: int  # in eighths
    held: bool  # tied over from the note before


@dataclass(frozen=True)
class Moving(Chords):
    """Chords, with the notes of the moving voice. It may rest at first."""

    mover: int
    species: int
    notes: Sequence[MoverNote]

    @cached_property
    def pitches(self) -> Sequence[Pitch]:
        """The moving voice's line."""
        return tuple(note.pitch for note in self.notes)

    @cached_property
    def starting(self) -> Mapping[int, int]:
        """Which note starts at each moment that has one."""
        return {note.at: n for n, note in enumerate(self.notes)}


def _clashes(chord: Sequence[Pitch]) -> bool:
    """V1 or V2 broken."""
    return dissonance(chord) or upper_clash(chord)


def _suspended(moving: Moving, n: int) -> bool:
    """W4: a held note in the penultimate measure that will step down."""
    note, line = moving.notes[n], moving.pitches
    measure = len(moving.lines[moving.cantus_index]) - 2
    held = moving.species == 2 and note.held
    if not held or moving.moments[note.at].measure != measure:
        return False
    rest = [p for j, p in enumerate(moving.columns[note.at]) if j != moving.mover]
    after = line[n + 1 : n + 2]
    steps_down = not after or after[0].step == note.pitch.step - 1
    return steps_down and not _clashes(tuple(rest))


def _suspends_at(moving: Moving, i: int) -> bool:
    """Whether a W4 suspension starts at a moment."""
    return i in moving.starting and _suspended(moving, moving.starting[i])


def first_beat_clash(moving: Moving) -> Iterator[int]:
    """W2, excused by W4."""
    for i, moment in enumerate(moving.moments):
        if moment.downbeat and _clashes(moment.chord) and not _suspends_at(moving, i):
            yield i


def _excused(moving: Moving, n: int) -> bool:
    """W3: passing, a third species cambiata, or possibly still to become one."""
    line = moving.pitches
    if n == len(line) - 1 or is_passing(line, n):
        return True
    second_beat = moving.species == 3 and n > 0 and moving.notes[n - 1].tick == 0
    return second_beat and follows_cambiata(line, n)


def stray_dissonance(moving: Moving) -> Iterator[int]:
    """W3."""
    for n, note in enumerate(moving.notes):
        if note.tick and _clashes(moving.columns[note.at]) and not _excused(moving, n):
            yield note.at


def entry_off_final(moving: Moving) -> Iterator[int]:
    """V6: a voice that rests first and enters lowest enters on the final."""
    first = moving.notes[0]
    chord = moving.columns[first.at]
    if first.at and lowest(chord) == first.pitch and off_final(chord, moving.mode):
        yield first.at


def bad_entry(moving: Moving) -> Iterator[int]:
    """V7: the chord a resting voice enters is a proper first chord too."""
    i = moving.notes[0].at
    if i and bad_first_chord(moving.columns[i]):
        yield i


def repeated_note(line: Line) -> Iterator[int]:
    """W7: a tie is not a repetition."""
    notes = line.voice.notes
    if line.voice.species == 1:
        return
    yield from (i for i in repeated(line) if not notes[i - 1].tied)


MOVING_CHORD_RULES = (
    sonority_rule(("W2", "dissonance on a first beat"), first_beat_clash, False),
    sonority_rule(("W3", "dissonance is not a passing tone"), stray_dissonance),
    sonority_rule(("V6", "lowest voice is not on the final"), bass_off_final, False),
    sonority_rule(("V6", "lowest voice does not enter on the final"), entry_off_final),
    sonority_rule(("V7", "bad first chord"), bad_opening),
    sonority_rule(("V7", "bad chord where the resting voice enters"), bad_entry),
    sonority_rule(("V8", "bad last chord"), bad_ending, False),
    sonority_rule(("V9", "no voice makes the cadence"), no_cadence, False),
)
MOVING_DUO_RULES = (
    pair_rule(("V3", "parallel 5ths or octaves"), parallel_perfects),
    pair_rule(("V4", "leap into a perfect consonance"), leap_into_perfect),
    pair_rule(("W6", "unison on a first beat"), inner_unison),
)
MOVING_LINE_RULES = (line_rule(("W7", "repeated note"), repeated_note),)
