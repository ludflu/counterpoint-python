"""Melodic rules and preferences, applied to single lines."""

from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from itertools import pairwise

from counterpoint.model import Mode, Voice
from counterpoint.pitch import Interval, Pitch, interval
from counterpoint.rules.base import Rule, Scope

ALLOWED = {(0, 0), (1, 1), (1, 2), (2, 3), (2, 4), (3, 5), (4, 7), (7, 12)}
MINOR_SIXTH = (5, 8)
OUTLINES = {(2, 3), (2, 4), (4, 7), (5, 8), (5, 9), (0, 0)}


@dataclass(frozen=True)
class Line:
    """A voice together with what is needed to judge it alone."""

    voice: Voice
    mode: Mode
    is_cantus: bool
    final_third: bool = False


def moves(pitches: Sequence[Pitch]) -> Sequence[Interval]:
    """The melodic intervals of a line."""
    return tuple(interval(a, b) for a, b in pairwise(pitches))


def _leads_up(pitches: Sequence[Pitch], i: int, alter: int) -> bool:
    """Whether the next note is a step higher with the given alteration."""
    after = pitches[i + 1 : i + 2]
    return bool(after) and after[0] == Pitch(pitches[i].step + 1, alter)


def _is_raised(line: Line, i: int) -> bool:
    """Whether a sharp is a leading tone, or the sixth leading to one."""
    pitches, mode = line.voice.pitches, line.mode
    if line.is_cantus or pitches[i].alter != 1:
        return False
    if pitches[i].letter == mode.raised_cadence_letter:
        return _leads_up(pitches, i, 0)
    return (
        mode is Mode.AEOLIAN and pitches[i].letter == "F" and _leads_up(pitches, i, 1)
    )


def _in_mode(line: Line, i: int) -> bool:
    """Whether the note at a position may appear there."""
    pitch = line.voice.pitches[i]
    if pitch.alter == 0:
        return True
    if pitch.alter == -1:
        return pitch.letter == "B" and line.mode.allows_b_flat
    if _is_raised(line, i) or _is_final_third(line, i):
        return True
    return _is_cadence_measure_note(line, i)


def _is_cadence_measure_note(line: Line, i: int) -> bool:
    """M1: the leading tone, anywhere in the next-to-last measure."""
    pitch, onsets = line.voice.pitches[i], line.voice.onsets
    penultimate = int(onsets[i]) == int(onsets[-1]) - 1
    leading = pitch.letter == line.mode.raised_cadence_letter and pitch.alter == 1
    return leading and penultimate and not line.is_cantus


def _is_final_third(line: Line, i: int) -> bool:
    """V8: the raised 3rd of a closing chord."""
    last = i == len(line.voice.notes) - 1
    pitch = line.voice.pitches[i]
    return line.final_third and last and pitch.letter == line.mode.raised_third


def outside_mode(line: Line) -> Iterator[int]:
    """M1."""
    for i in range(len(line.voice.pitches)):
        if not _in_mode(line, i):
            yield i


def forbidden_interval(line: Line) -> Iterator[int]:
    """M2."""
    for i, move in enumerate(moves(line.voice.pitches)):
        size = (move.number, abs(move.semitones))
        if size not in ALLOWED | {MINOR_SIXTH}:
            yield i + 1


def chromatic_step(line: Line) -> Iterator[int]:
    """M3."""
    for i, move in enumerate(moves(line.voice.pitches)):
        if move.steps == 0 and move.semitones != 0:
            yield i + 1


def unrecovered_leap(line: Line) -> Iterator[int]:
    """M4."""
    steps = moves(line.voice.pitches)
    for i, (leap, after) in enumerate(pairwise(steps)):
        if leap.number > 3 and after.direction != -leap.direction:
            yield i + 2


def _same_way_leaps(a: Interval, b: Interval) -> bool:
    """Whether two moves are both leaps in one direction."""
    return min(a.number, b.number) >= 2 and a.direction == b.direction


def bad_leap_chain(line: Line) -> Iterator[int]:
    """M5."""
    pitches = line.voice.pitches
    steps = moves(pitches)
    for i, (a, b) in enumerate(pairwise(steps)):
        if not _same_way_leaps(a, b):
            continue
        third = i > 0 and _same_way_leaps(steps[i - 1], a)
        if third or interval(pitches[i], pitches[i + 2]).simple_size not in OUTLINES:
            yield i + 2


def turning_points(pitches: Sequence[Pitch]) -> Sequence[int]:
    """Positions of the ends of a line and of each change of direction."""
    ways = [(i, m.direction) for i, m in enumerate(moves(pitches)) if m.direction]
    turns = [i for (_, a), (i, b) in pairwise(ways) if a != b]
    return (0, *turns, len(pitches) - 1)


def outlined_tritone(line: Line) -> Iterator[int]:
    """M6."""
    pitches = line.voice.pitches
    points = turning_points(pitches)
    for start, end in pairwise(points):
        if abs(pitches[end].midi - pitches[start].midi) % 12 == 6:
            yield end


def wide_range(line: Line) -> Iterator[int]:
    """M7: a tenth for first species, and fourth in two voices; else a twelfth."""
    # final_third marks a new voice among three.
    narrow = (1,) if line.final_third else (1, 4)
    limit = 9 if line.voice.species in narrow else 11
    steps = [p.step for p in line.voice.pitches]
    for i in range(len(steps)):
        if max(steps[: i + 1]) - min(steps[: i + 1]) > limit:
            yield i
            return


def thrice_repeated(line: Line) -> Iterator[int]:
    """P6."""
    p = line.voice.pitches
    for i in range(2, len(p)):
        if p[i] == p[i - 1] == p[i - 2]:
            yield i


def _rule(spec: tuple[str, str], check: Callable, prefix_safe: bool = True) -> Rule:
    """A line rule from its id and message."""
    return Rule(*spec, Scope.LINE, check, prefix_safe)


MELODY_RULES = (
    _rule(("M1", "note outside the mode"), outside_mode, prefix_safe=False),
    _rule(("M2", "forbidden melodic interval"), forbidden_interval),
    _rule(("M3", "chromatic step"), chromatic_step),
    _rule(("M7", "range too wide"), wide_range),
)
# Preferences: never a violation, but the generator avoids them.
MELODY_STYLE = (
    _rule(("M4", "large leap not followed by a change of direction"), unrecovered_leap),
    _rule(("M5", "too many leaps, or leaps outlining a dissonance"), bad_leap_chain),
    _rule(("M6", "line outlines a tritone"), outlined_tritone, prefix_safe=False),
    _rule(("P6", "note sounded three times in a row"), thrice_repeated),
)
