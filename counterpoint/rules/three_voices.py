"""Three-voice first species rules V1 to V9."""

from collections.abc import Iterator
from dataclasses import dataclass

from counterpoint.model import Mode
from counterpoint.pitch import Pitch, interval
from counterpoint.rules.base import Rule, Scope
from counterpoint.rules.first_species import (
    PARALLELS_RULE,
    Pair,
    bad_cadence,
    crossed,
    dissonance,
    too_far_apart,
    vertical,
)
from counterpoint.rules.melody import moves

Chord = tuple[Pitch, ...]


@dataclass(frozen=True)
class Chords:
    """What sounds at each measure, with voices in written order, top first."""

    lines: tuple[tuple[Pitch, ...], ...]
    cantus_index: int
    mode: Mode

    @property
    def columns(self) -> tuple[Chord, ...]:
        """The chord of each measure."""
        return tuple(zip(*self.lines))


def lowest(chord: Chord) -> Pitch:
    """The note that sounds lowest."""
    return min(chord, key=lambda p: p.midi)


def upper_clash(chord: Chord) -> bool:
    """V2: whether two upper notes form a 2nd, a 7th or an altered unison."""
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
    cantus_is_upper = top == chords.cantus_index
    pair = Pair(chords.lines[top], chords.lines[bottom], cantus_is_upper, (), ())
    return not list(bad_cadence(pair))


def no_cadence(chords: Chords) -> Iterator[int]:
    """V9."""
    others = [i for i in range(len(chords.lines)) if i != chords.cantus_index]
    if not any(_cadences(chords, i) for i in others):
        yield len(chords.columns) - 1


def parallel_perfects(pair: Pair) -> Iterator[int]:
    """V3."""
    gaps = vertical(pair)
    for i, (up, low) in enumerate(zip(moves(pair.upper), moves(pair.lower))):
        similar = up.direction == low.direction != 0
        if similar and gaps[i + 1].is_perfect and gaps[i].simple == gaps[i + 1].simple:
            yield i + 1


def leap_into_perfect(pair: Pair) -> Iterator[int]:
    """V4: similar motion into a perfect consonance with the higher voice leaping."""
    gaps = vertical(pair)
    for i, both in enumerate(zip(moves(pair.upper), moves(pair.lower))):
        similar = both[0].direction == both[1].direction != 0
        top = both[0] if gaps[i + 1].steps >= 0 else both[1]
        fresh = gaps[i].simple != gaps[i + 1].simple
        if similar and fresh and gaps[i + 1].is_perfect and top.number != 1:
            yield i + 1


def shared_unison(pair: Pair) -> Iterator[int]:
    """V5."""
    for i in range(1, len(pair.upper) - 1):
        if pair.upper[i].midi == pair.lower[i].midi:
            yield i


def _chord_rule(spec: tuple[str, str], check, prefix_safe: bool = True) -> Rule:
    """A rule about whole chords."""
    return Rule(*spec, Scope.SONORITY, check, prefix_safe)


CHORD_RULES = (
    _chord_rule(("V1", "dissonance with the lowest voice"), dissonant),
    _chord_rule(("V2", "2nd or 7th between upper voices"), clashing_upper),
    _chord_rule(("V6", "lowest voice is not on the final"), bass_off_final, False),
    _chord_rule(("V7", "bad first chord"), bad_opening),
    _chord_rule(("V8", "bad last chord"), bad_ending, False),
    _chord_rule(("V9", "no voice makes the cadence"), no_cadence, False),
)
DUO_RULES = (
    Rule("V3", "parallel 5ths or octaves", Scope.PAIR, parallel_perfects),
    Rule("V4", "leap into a perfect consonance", Scope.PAIR, leap_into_perfect),
    Rule("V5", "unison away from the ends", Scope.PAIR, shared_unison),
)
# Preferences the generator avoids. Spacing applies to neighbouring voices only.
DUO_STYLE = (Rule("C8", "voices cross", Scope.PAIR, crossed), PARALLELS_RULE)
NEIGHBOUR_STYLE = (
    Rule("C7", "neighbours more than a twelfth apart", Scope.PAIR, too_far_apart),
)
