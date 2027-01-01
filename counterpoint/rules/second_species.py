"""Second species rules S3, S4 and S9. S1 and S2 are checked by the validator."""

from collections.abc import Iterator

from counterpoint.pitch import Pitch
from counterpoint.rules.base import Rule, Scope
from counterpoint.rules.cantus import repeated
from counterpoint.rules.first_species import (
    SHARED_RULES,
    Pair,
    dissonance,
    inner_unison,
)
from counterpoint.rules.melody import moves


def dissonant_downbeat(pair: Pair) -> Iterator[int]:
    """S3 and T3."""
    for i, sonority in enumerate(zip(pair.upper, pair.lower)):
        if pair.downbeats[i] and dissonance(sonority):
            yield i


def is_passing(line: tuple[Pitch, ...], i: int) -> bool:
    """Whether a note is reached and left by step in one direction."""
    if not 0 < i < len(line) - 1:
        return False
    first, second = moves(line[i - 1 : i + 2])
    return first.number == second.number == 1 and first.direction == second.direction


def unprepared_upbeat(pair: Pair) -> Iterator[int]:
    """S4: a dissonant upbeat must pass. The last note so far is not judged."""
    line = pair.lower if pair.cantus_is_upper else pair.upper
    for i, sonority in enumerate(zip(pair.upper, pair.lower)):
        unfinished = i == len(line) - 1
        judged = not pair.downbeats[i] and not unfinished
        if judged and dissonance(sonority) and not is_passing(line, i):
            yield i


SECOND_SPECIES_LINE_RULES = (Rule("S9", "repeated note", Scope.LINE, repeated),)
SECOND_SPECIES_RULES = SHARED_RULES + (
    Rule("S3", "dissonance on a downbeat", Scope.SONORITY, dissonant_downbeat),
    Rule(
        "S4",
        "dissonant upbeat is not a passing tone",
        Scope.SONORITY,
        unprepared_upbeat,
    ),
    Rule("S8", "unison on a downbeat away from the ends", Scope.PAIR, inner_unison),
)
