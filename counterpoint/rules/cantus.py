"""Cantus firmus rules CF1 to CF5."""

from collections.abc import Iterator

from counterpoint.rules.base import Rule, Scope
from counterpoint.rules.melody import Line


def bad_length(line: Line) -> Iterator[int]:
    """CF1."""
    notes = line.voice.notes
    wrong_value = any(note.duration != 1 or note.tied for note in notes)
    if wrong_value or not 8 <= len(notes) <= 14:
        yield 0


def off_final(line: Line) -> Iterator[int]:
    """CF2."""
    pitches = line.voice.pitches
    for i in (0, len(pitches) - 1):
        if pitches[i].step % 7 != line.mode.final:
            yield i


def bad_approach(line: Line) -> Iterator[int]:
    """CF3."""
    pitches = line.voice.pitches
    if len(pitches) < 2 or pitches[-2].step != pitches[-1].step + 1:
        yield len(pitches) - 1


def repeated(line: Line) -> Iterator[int]:
    """CF4."""
    pitches = line.voice.pitches
    for i in range(1, len(pitches)):
        if pitches[i] == pitches[i - 1]:
            yield i


def repeated_climax(line: Line) -> Iterator[int]:
    """CF5."""
    heights = [p.midi for p in line.voice.pitches]
    peaks = [i for i, h in enumerate(heights) if h == max(heights)]
    yield from peaks[1:]


CANTUS_RULES = (
    Rule("CF1", "needs 8 to 14 whole notes", Scope.LINE, bad_length, False),
    Rule("CF2", "does not begin and end on the final", Scope.LINE, off_final, False),
    Rule(
        "CF3", "final not approached from a step above", Scope.LINE, bad_approach, False
    ),
    Rule("CF4", "repeated note", Scope.LINE, repeated),
    Rule("CF5", "highest note occurs twice", Scope.LINE, repeated_climax, False),
)
