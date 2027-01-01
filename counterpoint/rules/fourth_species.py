"""Fourth species rules F2, F3, F4, F7 and F8. F1 is checked by the validator."""

from collections.abc import Iterator

from counterpoint.pitch import interval
from counterpoint.rules.base import Rule, Scope
from counterpoint.rules.cantus import repeated
from counterpoint.rules.first_species import (
    SHARED_RULES,
    inner_unison,
    parallel_run,
    vertical,
)
from counterpoint.rules.voices import CounterpointPair, MovingLine, VoicePair, on_line


def _dissonances(line: MovingLine) -> Iterator[int]:
    """Every note that clashes."""
    return (i for i, clash in enumerate(line.clashes) if clash)


def dissonant_upbeat(line: MovingLine) -> Iterator[int]:
    """F2."""
    return (i for i in _dissonances(line) if not line.downbeats[i])


def unresolved_suspension(line: MovingLine) -> Iterator[int]:
    """F3: a held dissonance steps down. Its preparation is an upbeat, so F2's."""
    pitches = line.pitches
    for i in _dissonances(line):
        judged = line.downbeats[i] and line.held[i] and i + 1 < len(pitches)
        if judged and interval(pitches[i], pitches[i + 1]).steps != -1:
            yield i


def struck_dissonance(line: MovingLine) -> Iterator[int]:
    """F4."""
    return (i for i in _dissonances(line) if line.downbeats[i] and not line.held[i])


def weak_suspension(pair: CounterpointPair) -> Iterator[int]:
    """P14: a 2nd resolving to a unison above, or a 7th to an octave below."""
    gaps = vertical(pair)
    for i in _dissonances(pair.line):
        if not (pair.downbeats[i] and i + 1 < len(gaps)):
            continue
        before, after = gaps[i].number, gaps[i + 1].number
        below = before % 7 == 6 and after == before + 1
        if below if pair.cantus_is_upper else (before, after) == (1, 0):
            yield i


def upbeat_parallels(pair: VoicePair) -> Iterator[int]:
    """C9, counted on upbeats."""
    return parallel_run(pair, tuple(not down for down in pair.downbeats))


FOURTH_SPECIES_LINE_RULES = (Rule("F8", "repeated note", Scope.LINE, repeated),)
FOURTH_SPECIES_RULES = SHARED_RULES + (
    Rule("F2", "dissonance on an upbeat", Scope.SONORITY, on_line(dissonant_upbeat)),
    Rule(
        "F3",
        "suspension does not step down",
        Scope.SONORITY,
        on_line(unresolved_suspension),
    ),
    Rule(
        "F4",
        "dissonance on a downbeat not tied",
        Scope.SONORITY,
        on_line(struck_dissonance),
    ),
    Rule("F7", "unison on a downbeat away from the ends", Scope.PAIR, inner_unison),
)
FOURTH_SPECIES_STYLE = (
    Rule("C9", "four parallel thirds or sixths", Scope.PAIR, upbeat_parallels),
    Rule("P14", "weak suspension", Scope.SONORITY, weak_suspension),
)
