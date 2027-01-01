"""Fourth species rules F2, F3, F4, F7 and F8. F1 is checked by the validator."""

from collections.abc import Iterator

from counterpoint.pitch import interval
from counterpoint.rules.base import Rule, Scope
from counterpoint.rules.cantus import repeated
from counterpoint.rules.first_species import (
    SHARED_RULES,
    Pair,
    dissonance,
    inner_unison,
    parallel_run,
    vertical,
)


def _dissonances(pair: Pair) -> Iterator[int]:
    """Every position where the counterpoint clashes."""
    judged = pair.clashes or map(dissonance, zip(pair.upper, pair.lower))
    return (i for i, clash in enumerate(judged) if clash)


def dissonant_upbeat(pair: Pair) -> Iterator[int]:
    """F2."""
    return (i for i in _dissonances(pair) if not pair.downbeats[i])


def unresolved_suspension(pair: Pair) -> Iterator[int]:
    """F3: a held dissonance steps down. Its preparation is an upbeat, so F2's."""
    line = pair.lower if pair.cantus_is_upper else pair.upper
    for i in _dissonances(pair):
        judged = pair.downbeats[i] and pair.held[i] and i + 1 < len(line)
        if judged and interval(line[i], line[i + 1]).steps != -1:
            yield i


def struck_dissonance(pair: Pair) -> Iterator[int]:
    """F4."""
    return (i for i in _dissonances(pair) if pair.downbeats[i] and not pair.held[i])


def weak_suspension(pair: Pair) -> Iterator[int]:
    """P14: a 2nd resolving to a unison above, or a 7th to an octave below."""
    gaps = vertical(pair)
    for i in _dissonances(pair):
        if not (pair.downbeats[i] and i + 1 < len(gaps)):
            continue
        before, after = gaps[i].number, gaps[i + 1].number
        below = before % 7 == 6 and after == before + 1
        if below if pair.cantus_is_upper else (before, after) == (1, 0):
            yield i


def upbeat_parallels(pair: Pair) -> Iterator[int]:
    """C9, counted on upbeats."""
    return parallel_run(pair, tuple(not down for down in pair.downbeats))


FOURTH_SPECIES_LINE_RULES = (Rule("F8", "repeated note", Scope.LINE, repeated),)
FOURTH_SPECIES_RULES = SHARED_RULES + (
    Rule("F2", "dissonance on an upbeat", Scope.SONORITY, dissonant_upbeat),
    Rule(
        "F3",
        "suspension does not step down",
        Scope.SONORITY,
        unresolved_suspension,
    ),
    Rule("F4", "dissonance on a downbeat not tied", Scope.SONORITY, struck_dissonance),
    Rule("F7", "unison on a downbeat away from the ends", Scope.PAIR, inner_unison),
)
FOURTH_SPECIES_STYLE = (
    Rule("C9", "four parallel thirds or sixths", Scope.PAIR, upbeat_parallels),
    Rule("P14", "weak suspension", Scope.SONORITY, weak_suspension),
)
