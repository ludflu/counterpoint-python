"""Fifth species rules L4 to L8, L10 and L11."""

from collections.abc import Callable, Iterator, Sequence
from fractions import Fraction

from counterpoint.pitch import Pitch
from counterpoint.rules.base import Rule, Scope
from counterpoint.rules.first_species import (
    SHARED_RULES,
    inner_unison,
)
from counterpoint.rules.florid_rhythm import HALF, QUARTER
from counterpoint.rules.melody import Line, moves
from counterpoint.rules.second_species import is_passing
from counterpoint.rules.third_species import follows_cambiata
from counterpoint.rules.voices import MovingLine, on_line

EIGHTH = 1


def _steps(line: Sequence[Pitch], start: int, end: int) -> int:
    """The signed distance between two notes of a line."""
    return line[end].step - line[start].step


def struck_downbeat(line: MovingLine) -> Iterator[int]:
    """L4."""
    for i, note in enumerate(line.notes):
        if note.tick == 0 and not note.held and note.clashes:
            yield i


def _decorated(line: MovingLine, i: int) -> bool:
    """L5: a consonant leap down on beat 2, then the step down on beat 3."""
    notes, leap = line.notes, i + 1
    if not (notes[leap].tick == QUARTER and _steps(line.pitches, i, leap) < -1):
        return False
    for j in range(leap + 1, len(notes)):
        if notes[j].tick == HALF:
            return _steps(line.pitches, i, j) == -1 and not notes[j].clashes
    return True


def _resolves(line: MovingLine, i: int) -> bool:
    """Whether a suspension resolves, as far as the line has been written."""
    if i + 1 == len(line.notes):
        return True
    if line.notes[i + 1].clashes:
        return False
    return _steps(line.pitches, i, i + 1) == -1 or _decorated(line, i)


def unresolved_suspension(line: MovingLine) -> Iterator[int]:
    """L5."""
    for i, note in enumerate(line.notes):
        held = note.tick == 0 and note.held and note.clashes
        if held and not _resolves(line, i):
            yield i


def _excused(line: MovingLine, i: int) -> bool:
    """Whether a quarter passes, is a cambiata, or may yet become either."""
    if i == len(line.notes) - 1 or is_passing(line.pitches, i):
        return True
    return line.notes[i].tick == QUARTER and follows_cambiata(line.pitches, i)


def stray_quarter(line: MovingLine) -> Iterator[int]:
    """L6."""
    for i, note in enumerate(line.notes):
        weak = note.length == QUARTER and note.tick != 0
        if weak and note.clashes and not _excused(line, i):
            yield i


def _lower_neighbour(line: Sequence[Pitch], i: int) -> bool:
    """Whether a note is a step below both its neighbours' approach and exit."""
    if not 0 < i < len(line) - 1:
        return False
    return [(m.number, m.direction) for m in moves(line[i - 1 : i + 2])] == [
        (1, -1),
        (1, 1),
    ]


def _bad_eighth(line: MovingLine, i: int) -> bool:
    """L7, judging only the moves that exist so far."""
    pitches = line.pitches
    around = moves(pitches[max(i - 1, 0) : i + 2])
    if any(move.number != 1 for move in around):
        return True
    unfinished = i == len(pitches) - 1
    ornament = is_passing(pitches, i) or _lower_neighbour(pitches, i)
    return line.notes[i].clashes and not (unfinished or ornament)


def stray_eighth(line: MovingLine) -> Iterator[int]:
    """L7."""
    for i, note in enumerate(line.notes):
        if note.length == EIGHTH and _bad_eighth(line, i):
            yield i


def struck_half(line: MovingLine) -> Iterator[int]:
    """L8."""
    for i, note in enumerate(line.notes):
        if (note.tick, note.length) == (HALF, HALF) and note.clashes:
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


def _sonority(spec: tuple[str, str], check: Callable) -> Rule:
    """A sonority rule from its id and message."""
    return Rule(*spec, Scope.SONORITY, check)


FLORID_LINE_RULES = (Rule("L11", "repeated note", Scope.LINE, repeated_note),)
FLORID_RULES = SHARED_RULES + (
    _sonority(("L4", "dissonance on beat 1 not held over"), on_line(struck_downbeat)),
    _sonority(("L5", "suspension does not resolve"), on_line(unresolved_suspension)),
    _sonority(
        ("L6", "dissonant quarter neither passes nor is a cambiata"),
        on_line(stray_quarter),
    ),
    _sonority(
        ("L7", "eighth not stepwise, or wrongly dissonant"), on_line(stray_eighth)
    ),
    _sonority(("L8", "dissonant half note struck on beat 3"), on_line(struck_half)),
    Rule("L10", "unison on a first beat away from the ends", Scope.PAIR, inner_unison),
)
