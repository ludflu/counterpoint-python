"""Third species rules T3, T4 with T5, T8 and T9."""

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
from counterpoint.rules.second_species import dissonant_downbeat, is_passing

# (diatonic size, direction) of the three moves of a nota cambiata.
CAMBIATA = ((1, -1), (2, -1), (1, 1))


def _follows_cambiata(line: tuple[Pitch, ...], i: int) -> bool:
    """Whether the moves around a note match as much of T5 as exists so far."""
    found = [(m.number, m.direction) for m in moves(line[i - 1 : i + 3])]
    return tuple(found) == CAMBIATA[: len(found)]


def _excused(pair: Pair, line: tuple[Pitch, ...], i: int) -> bool:
    """Whether a dissonance off the beat passes, is a cambiata, or may become one."""
    if i == len(line) - 1 or is_passing(line, i):
        return True
    second_beat = i > 0 and pair.downbeats[i - 1]
    return second_beat and _follows_cambiata(line, i)


def stray_dissonance(pair: Pair) -> Iterator[int]:
    """T4 and T5."""
    line = pair.lower if pair.cantus_is_upper else pair.upper
    for i, sonority in enumerate(zip(pair.upper, pair.lower)):
        judged = not pair.downbeats[i] and dissonance(sonority)
        if judged and not _excused(pair, line, i):
            yield i


THIRD_SPECIES_LINE_RULES = (Rule("T9", "repeated note", Scope.LINE, repeated),)
THIRD_SPECIES_RULES = SHARED_RULES + (
    Rule("T3", "dissonance on a first beat", Scope.SONORITY, dissonant_downbeat),
    Rule(
        "T4",
        "dissonance is neither a passing tone nor a cambiata",
        Scope.SONORITY,
        stray_dissonance,
    ),
    Rule("T8", "unison on a first beat away from the ends", Scope.PAIR, inner_unison),
)
