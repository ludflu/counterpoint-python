"""Cantus firmus rules CF1 to CF5."""

from collections.abc import Iterator

from counterpoint.model import Voice
from counterpoint.rules.base import line_rule
from counterpoint.rules.melody import Line


def bad_length(line: Line) -> Iterator[int]:
    """CF1."""
    if not 8 <= len(line.voice.notes) <= 14:
        yield 0


def unmetred(voice: Voice) -> bool:
    """CF1: whether a cantus has a rest, a tie or a note that is not whole."""
    return bool(voice.rest) or any(n.duration != 1 or n.tied for n in voice.notes)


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
    line_rule(("CF1", "needs 8 to 14 whole notes"), bad_length, prefix_safe=False),
    line_rule(
        ("CF2", "does not begin and end on the final"), off_final, prefix_safe=False
    ),
    line_rule(
        ("CF3", "final not approached from a step above"),
        bad_approach,
        prefix_safe=False,
    ),
    line_rule(("CF4", "repeated note"), repeated),
    line_rule(("CF5", "highest note occurs twice"), repeated_climax, prefix_safe=False),
)
