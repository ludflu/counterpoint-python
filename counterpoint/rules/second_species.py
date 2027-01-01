"""Second species rules S3, S4 and S9. S1 and S2 are checked by the validator."""

from collections.abc import Iterator, Sequence

from counterpoint.pitch import Pitch
from counterpoint.rules.base import Rule, Scope
from counterpoint.rules.cantus import repeated
from counterpoint.rules.first_species import (
    SHARED_RULES,
    inner_unison,
)
from counterpoint.rules.melody import moves
from counterpoint.rules.voices import MovingLine, on_line


def dissonant_downbeat(line: MovingLine) -> Iterator[int]:
    """S3 and T3."""
    return (i for i, n in enumerate(line.notes) if n.tick == 0 and n.clashes)


def is_passing(line: Sequence[Pitch], i: int) -> bool:
    """Whether a note is reached and left by step in one direction."""
    if not 0 < i < len(line) - 1:
        return False
    first, second = moves(line[i - 1 : i + 2])
    return first.number == second.number == 1 and first.direction == second.direction


def unprepared_upbeat(line: MovingLine) -> Iterator[int]:
    """S4: a dissonant upbeat must pass. The last note so far is not judged."""
    for i, note in enumerate(line.notes[:-1]):
        if note.tick and note.clashes and not is_passing(line.pitches, i):
            yield i


SECOND_SPECIES_LINE_RULES = (Rule("S9", "repeated note", Scope.LINE, repeated),)
SECOND_SPECIES_RULES = SHARED_RULES + (
    Rule("S3", "dissonance on a downbeat", Scope.SONORITY, on_line(dissonant_downbeat)),
    Rule(
        "S4",
        "dissonant upbeat is not a passing tone",
        Scope.SONORITY,
        on_line(unprepared_upbeat),
    ),
    Rule("S8", "unison on a downbeat away from the ends", Scope.PAIR, inner_unison),
)
