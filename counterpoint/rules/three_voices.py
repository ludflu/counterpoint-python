"""Three-voice first species rules V1 to V9."""

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from functools import cached_property

from counterpoint.model import Mode
from counterpoint.pitch import Pitch, interval
from counterpoint.rules.base import pair_rule, sonority_rule
from counterpoint.rules.first_species import (
    PARALLELS_RULE,
    crossed,
    dissonance,
    is_cadence,
    too_far_apart,
    vertical,
)
from counterpoint.rules.melody import moves
from counterpoint.rules.voices import VoicePair

Chord = Sequence[Pitch]


@dataclass(frozen=True)
class Moment:
    """What sounds from one instant until some voice moves."""

    chord: Chord
    measure: int
    tick: int  # eighth of the measure

    @property
    def downbeat(self) -> bool:
        """Whether this moment opens a measure."""
        return self.tick == 0


@dataclass(frozen=True)
class Chords:
    """The voices in written order, and the chord sounding at each moment."""

    lines: Sequence[Sequence[Pitch]]
    cantus_index: int
    mode: Mode
    moments: Sequence[Moment]

    @cached_property
    def columns(self) -> Sequence[Chord]:
        """The chord of each moment."""
        return tuple(moment.chord for moment in self.moments)


def lowest(chord: Chord) -> Pitch:
    """The note that sounds lowest."""
    return min(chord, key=lambda p: p.midi)


def upper_clash(chord: Chord) -> bool:
    """V2: whether two upper notes form a 2nd, a 7th or an altered unison."""
    if len(chord) < 3:
        return False
    upper = list(chord)
    upper.remove(lowest(chord))
    gap = interval(*upper)
    altered = gap.number % 7 == 0 and gap.semitones % 12 != 0
    return gap.number % 7 in (1, 6) or altered


def _above_bass(chord: Chord) -> set[tuple[int, int]]:
    """The simple intervals of every note over the lowest."""
    return {interval(lowest(chord), p).simple for p in chord}


def bad_first_chord(chord: Chord) -> bool:
    """V7: only the final, its 3rd and its perfect 5th."""
    return not _above_bass(chord) <= {(0, 0), (2, 3), (2, 4), (4, 7)}


def bad_last_chord(chord: Chord) -> bool:
    """V8: only the final, its major 3rd and its perfect 5th."""
    return not _above_bass(chord) <= {(0, 0), (2, 4), (4, 7)}


def off_final(chord: Chord, mode: Mode) -> bool:
    """V6: whether the lowest note is something other than the final."""
    bass = lowest(chord)
    return bass.step % 7 != mode.final or bass.alter != 0


def dissonant(chords: Chords) -> Iterator[int]:
    """V1."""
    for i, chord in enumerate(chords.columns):
        if dissonance(chord):
            yield i


def clashing_upper(chords: Chords) -> Iterator[int]:
    """V2."""
    for i, chord in enumerate(chords.columns):
        if upper_clash(chord):
            yield i


def bass_off_final(chords: Chords) -> Iterator[int]:
    """V6."""
    for i in (0, len(chords.columns) - 1):
        if off_final(chords.columns[i], chords.mode):
            yield i


def bad_opening(chords: Chords) -> Iterator[int]:
    """V7."""
    if bad_first_chord(chords.columns[0]):
        yield 0


def bad_ending(chords: Chords) -> Iterator[int]:
    """V8."""
    if bad_last_chord(chords.columns[-1]):
        yield len(chords.columns) - 1


def _cadences(chords: Chords, other: int) -> bool:
    """Whether a voice makes the two-voice cadence with the cantus firmus."""
    top, bottom = sorted((other, chords.cantus_index))
    ends = chords.lines[top][-2:], chords.lines[bottom][-2:]
    return is_cadence(*ends)


def no_cadence(chords: Chords) -> Iterator[int]:
    """V9."""
    others = [i for i in range(len(chords.lines)) if i != chords.cantus_index]
    if not any(_cadences(chords, i) for i in others):
        yield len(chords.columns) - 1


def parallel_perfects(pair: VoicePair) -> Iterator[int]:
    """V3."""
    gaps = vertical(pair)
    for i, (up, low) in enumerate(zip(moves(pair.upper), moves(pair.lower))):
        similar = up.direction == low.direction != 0
        if similar and gaps[i + 1].is_perfect and gaps[i].simple == gaps[i + 1].simple:
            yield i + 1


def leap_into_perfect(pair: VoicePair) -> Iterator[int]:
    """V4: similar motion into a perfect consonance with the higher voice leaping."""
    gaps = vertical(pair)
    for i, both in enumerate(zip(moves(pair.upper), moves(pair.lower))):
        similar = both[0].direction == both[1].direction != 0
        top = both[0] if gaps[i + 1].steps >= 0 else both[1]
        fresh = gaps[i].simple != gaps[i + 1].simple
        if similar and fresh and gaps[i + 1].is_perfect and top.number != 1:
            yield i + 1


def shared_unison(pair: VoicePair) -> Iterator[int]:
    """V5."""
    for i in range(1, len(pair.upper) - 1):
        if pair.upper[i].midi == pair.lower[i].midi:
            yield i


CHORD_RULES = (
    sonority_rule(("V1", "dissonance with the lowest voice"), dissonant),
    sonority_rule(("V2", "2nd or 7th between upper voices"), clashing_upper),
    sonority_rule(("V6", "lowest voice is not on the final"), bass_off_final, False),
    sonority_rule(("V7", "bad first chord"), bad_opening),
    sonority_rule(("V8", "bad last chord"), bad_ending, False),
    sonority_rule(("V9", "no voice makes the cadence"), no_cadence, False),
)
DUO_RULES = (
    pair_rule(("V3", "parallel 5ths or octaves"), parallel_perfects),
    pair_rule(("V4", "leap into a perfect consonance"), leap_into_perfect),
    pair_rule(("V5", "unison away from the ends"), shared_unison),
)
# Preferences the generator avoids. Spacing applies to neighbouring voices only.
DUO_STYLE = (pair_rule(("C8", "voices cross"), crossed), PARALLELS_RULE)
NEIGHBOUR_STYLE = (
    pair_rule(("C7", "neighbours more than a twelfth apart"), too_far_apart),
)
