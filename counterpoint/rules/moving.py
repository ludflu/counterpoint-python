"""Three voices with one moving: rules W2, W3, W4, W6 and W7."""

from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass

from counterpoint.pitch import Pitch
from counterpoint.rules.base import Rule, Scope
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
class Moving(Chords):
    """Chords, with where the moving voice is at each of them."""

    mover: int
    species: int
    positions: Sequence[int | None]
    downbeats: Sequence[bool]
    tied: Sequence[bool]
    # (eighth of the measure, length in eighths) of each note of the mover.
    places: Sequence[tuple[int, int]] = ()


def _clashes(chord: Sequence[Pitch]) -> bool:
    """V1 or V2 broken."""
    return dissonance(chord) or upper_clash(chord)


def _suspended(moving: Moving, i: int) -> bool:
    """W4: a held note in the penultimate measure that will step down."""
    at = moving.positions[i]
    line = moving.lines[moving.mover]
    measure_left = len(moving.lines[moving.cantus_index]) - 2
    held = moving.species == 2 and at is not None and moving.tied[at - 1]
    if not held or sum(moving.downbeats[1 : i + 1]) != measure_left:
        return False
    rest = [p for j, p in enumerate(moving.columns[i]) if j != moving.mover]
    after = line[at + 1 : at + 2]
    steps_down = not after or after[0].step == line[at].step - 1
    return steps_down and not _clashes(tuple(rest))


def first_beat_clash(moving: Moving) -> Iterator[int]:
    """W2, excused by W4."""
    for i, chord in enumerate(moving.columns):
        if moving.downbeats[i] and _clashes(chord) and not _suspended(moving, i):
            yield i


def _excused(moving: Moving, at: int) -> bool:
    """W3: passing, a third species cambiata, or possibly still to become one."""
    line = moving.lines[moving.mover]
    if at == len(line) - 1 or is_passing(line, at):
        return True
    after_downbeat = moving.species == 3 and at > 0
    second_beat = after_downbeat and moving.downbeats[moving.positions.index(at) - 1]
    return second_beat and follows_cambiata(line, at)


def stray_dissonance(moving: Moving) -> Iterator[int]:
    """W3."""
    for i, chord in enumerate(moving.columns):
        off_beat = not moving.downbeats[i]
        if off_beat and _clashes(chord) and not _excused(moving, moving.positions[i]):
            yield i


def _entry(moving: Moving) -> int:
    """The first chord in which the moving voice sounds."""
    return next(i for i, at in enumerate(moving.positions) if at is not None)


def entry_off_final(moving: Moving) -> Iterator[int]:
    """V6: a voice that rests first and enters lowest enters on the final."""
    i = _entry(moving)
    chord, first = moving.columns[i], moving.lines[moving.mover][0]
    if i and lowest(chord) == first and off_final(chord, moving.mode):
        yield i


def bad_entry(moving: Moving) -> Iterator[int]:
    """V7: the chord a resting voice enters is a proper first chord too."""
    i = _entry(moving)
    if i and bad_first_chord(moving.columns[i]):
        yield i


def repeated_note(line: Line) -> Iterator[int]:
    """W7: a tie is not a repetition."""
    notes = line.voice.notes
    if line.voice.species == 1:
        return
    yield from (i for i in repeated(line) if not notes[i - 1].tied)


def _chord_rule(
    spec: tuple[str, str], check: Callable, prefix_safe: bool = True
) -> Rule:
    """A rule about whole chords."""
    return Rule(*spec, Scope.SONORITY, check, prefix_safe)


MOVING_CHORD_RULES = (
    _chord_rule(("W2", "dissonance on a first beat"), first_beat_clash, False),
    _chord_rule(("W3", "dissonance is not a passing tone"), stray_dissonance),
    _chord_rule(("V6", "lowest voice is not on the final"), bass_off_final, False),
    _chord_rule(("V6", "lowest voice does not enter on the final"), entry_off_final),
    _chord_rule(("V7", "bad first chord"), bad_opening),
    _chord_rule(("V7", "bad chord where the resting voice enters"), bad_entry),
    _chord_rule(("V8", "bad last chord"), bad_ending, False),
    _chord_rule(("V9", "no voice makes the cadence"), no_cadence, False),
)
MOVING_DUO_RULES = (
    Rule("V3", "parallel 5ths or octaves", Scope.PAIR, parallel_perfects),
    Rule("V4", "leap into a perfect consonance", Scope.PAIR, leap_into_perfect),
    Rule("W6", "unison on a first beat", Scope.PAIR, inner_unison),
)
MOVING_LINE_RULES = (Rule("W7", "repeated note", Scope.LINE, repeated_note),)
