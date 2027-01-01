"""Fifth species rules L4 to L8, L10 and L11."""

from collections.abc import Iterator
from fractions import Fraction

from counterpoint.pitch import Pitch
from counterpoint.rules.base import Rule, Scope
from counterpoint.rules.first_species import (
    SHARED_RULES,
    Pair,
    dissonance,
    inner_unison,
)
from counterpoint.rules.florid_rhythm import HALF, QUARTER
from counterpoint.rules.melody import Line, moves
from counterpoint.rules.second_species import is_passing
from counterpoint.rules.third_species import follows_cambiata

EIGHTH = 1


def _clashes(pair: Pair, i: int) -> bool:
    """Whether the counterpoint is dissonant at a position."""
    if pair.clashes:
        return pair.clashes[i]
    return dissonance((pair.upper[i], pair.lower[i]))


def _melody(pair: Pair) -> tuple[Pitch, ...]:
    """The counterpoint's pitches."""
    return pair.lower if pair.cantus_is_upper else pair.upper


def _steps(line: tuple[Pitch, ...], start: int, end: int) -> int:
    """The signed distance between two notes of a line."""
    return line[end].step - line[start].step


def struck_downbeat(pair: Pair) -> Iterator[int]:
    """L4."""
    for i, down in enumerate(pair.downbeats):
        if down and not pair.held[i] and _clashes(pair, i):
            yield i


def _decorated(pair: Pair, i: int) -> bool:
    """L5: a consonant leap down on beat 2, then the step down on beat 3."""
    line, leap = _melody(pair), i + 1
    if not (pair.rhythm[leap][0] == QUARTER and _steps(line, i, leap) < -1):
        return False
    for j in range(leap + 1, len(line)):
        if pair.rhythm[j][0] == HALF:
            return _steps(line, i, j) == -1 and not _clashes(pair, j)
    return True


def _resolves(pair: Pair, i: int) -> bool:
    """Whether a suspension resolves, as far as the line has been written."""
    if i + 1 == len(pair.upper):
        return True
    if _clashes(pair, i + 1):
        return False
    return _steps(_melody(pair), i, i + 1) == -1 or _decorated(pair, i)


def unresolved_suspension(pair: Pair) -> Iterator[int]:
    """L5."""
    for i, down in enumerate(pair.downbeats):
        if down and pair.held[i] and _clashes(pair, i) and not _resolves(pair, i):
            yield i


def _excused(pair: Pair, i: int) -> bool:
    """Whether a quarter passes, is a cambiata, or may yet become either."""
    line = _melody(pair)
    if i == len(line) - 1 or is_passing(line, i):
        return True
    return pair.rhythm[i][0] == QUARTER and follows_cambiata(line, i)


def stray_quarter(pair: Pair) -> Iterator[int]:
    """L6."""
    for i, (tick, length) in enumerate(pair.rhythm):
        weak = length == QUARTER and tick != 0
        if weak and _clashes(pair, i) and not _excused(pair, i):
            yield i


def _lower_neighbour(line: tuple[Pitch, ...], i: int) -> bool:
    """Whether a note is a step below both its neighbours' approach and exit."""
    if not 0 < i < len(line) - 1:
        return False
    return [(m.number, m.direction) for m in moves(line[i - 1 : i + 2])] == [
        (1, -1),
        (1, 1),
    ]


def _bad_eighth(pair: Pair, i: int) -> bool:
    """L7, judging only the moves that exist so far."""
    line = _melody(pair)
    around = moves(line[max(i - 1, 0) : i + 2])
    if any(move.number != 1 for move in around):
        return True
    unfinished = i == len(line) - 1
    ornament = is_passing(line, i) or _lower_neighbour(line, i)
    return _clashes(pair, i) and not (unfinished or ornament)


def stray_eighth(pair: Pair) -> Iterator[int]:
    """L7."""
    for i, (_, length) in enumerate(pair.rhythm):
        if length == EIGHTH and _bad_eighth(pair, i):
            yield i


def struck_half(pair: Pair) -> Iterator[int]:
    """L8."""
    for i, place in enumerate(pair.rhythm):
        if place == (HALF, HALF) and _clashes(pair, i):
            yield i


def repeated_note(line: Line) -> Iterator[int]:
    """L11: only a quarter may be struck again, as a tied half on beat 3."""
    voice, half = line.voice, Fraction(1, 2)
    for i in range(1, len(voice.notes)):
        before, note = voice.notes[i - 1], voice.notes[i]
        anticipated = before.duration == half / 2 and note.duration > half
        if before.pitch == note.pitch and not (
            anticipated and voice.onsets[i] % 1 == half
        ):
            yield i


def _sonority(spec: tuple[str, str], check) -> Rule:
    """A sonority rule from its id and message."""
    return Rule(*spec, Scope.SONORITY, check)


FLORID_LINE_RULES = (Rule("L11", "repeated note", Scope.LINE, repeated_note),)
FLORID_RULES = SHARED_RULES + (
    _sonority(("L4", "dissonance on beat 1 not held over"), struck_downbeat),
    _sonority(("L5", "suspension does not resolve"), unresolved_suspension),
    _sonority(
        ("L6", "dissonant quarter neither passes nor is a cambiata"), stray_quarter
    ),
    _sonority(("L7", "eighth not stepwise, or wrongly dissonant"), stray_eighth),
    _sonority(("L8", "dissonant half note struck on beat 3"), struck_half),
    Rule("L10", "unison on a first beat away from the ends", Scope.PAIR, inner_unison),
)
