"""Rules comparing two voices in first species, most shared with second."""

from collections.abc import Callable, Iterator, Sequence

from counterpoint.pitch import Pitch, interval
from counterpoint.rules.base import Rule, Scope
from counterpoint.rules.melody import moves
from counterpoint.rules.voices import VoicePair


def vertical(pair: VoicePair) -> list:
    """The interval from the lower voice to the upper at each position."""
    return [interval(low, up) for up, low in zip(pair.upper, pair.lower)]


def dissonance(sonority: Sequence[Pitch]) -> bool:
    """C2: whether any note clashes with the lowest one."""
    bass = min(sonority, key=lambda p: p.midi)
    return not all(interval(bass, pitch).is_consonant for pitch in sonority)


def dissonant(pair: VoicePair) -> Iterator[int]:
    """C2."""
    for i, sonority in enumerate(zip(pair.upper, pair.lower)):
        if dissonance(sonority):
            yield i


def bad_opening(pair: VoicePair) -> Iterator[int]:
    """C3."""
    first = interval(pair.lower[0], pair.upper[0])
    allowed = {(0, 0)} if pair.cantus_is_upper else {(0, 0), (4, 7)}
    if first.simple not in allowed or first.steps < 0:
        yield 0


def is_cadence(upper: Sequence[Pitch], lower: Sequence[Pitch]) -> bool:
    """Whether two voices end in a proper cadence, even if they have crossed."""
    if interval(lower[-2], upper[-2]).steps < 0:
        upper, lower = lower, upper
    before, last = (interval(low, up) for up, low in zip(upper[-2:], lower[-2:]))
    upper, lower = moves(upper[-2:])[0], moves(lower[-2:])[0]
    by_step = upper.number == lower.number == 1
    contrary = upper.direction == -lower.direction
    wanted = (5, 9) if upper.direction > 0 else (2, 3)
    return by_step and contrary and before.simple == wanted and last.simple == (0, 0)


def bad_cadence(pair: VoicePair) -> Iterator[int]:
    """C4."""
    if len(pair.upper) < 2 or not is_cadence(pair.upper, pair.lower):
        yield len(pair.upper) - 1


def similar_into_perfect(pair: VoicePair) -> Iterator[int]:
    """C5."""
    both = zip(moves(pair.upper), moves(pair.lower), vertical(pair)[1:])
    for i, (up, low, arrival) in enumerate(both):
        if up.direction == low.direction != 0 and arrival.is_perfect:
            yield i + 1


def inner_unison(pair: VoicePair) -> Iterator[int]:
    """C6 and S8: no unison on a downbeat away from the ends."""
    for i in range(1, len(pair.upper) - 1):
        if pair.downbeats[i] and pair.upper[i].midi == pair.lower[i].midi:
            yield i


def too_far_apart(pair: VoicePair) -> Iterator[int]:
    """C7."""
    for i, gap in enumerate(vertical(pair)):
        if gap.number > 11:
            yield i


def crossed(pair: VoicePair) -> Iterator[int]:
    """C8."""
    for i, (up, low) in enumerate(zip(pair.upper, pair.lower)):
        if up.midi < low.midi:
            yield i


def long_parallels(pair: VoicePair) -> Iterator[int]:
    """C9, counted on downbeats."""
    return parallel_run(pair, pair.downbeats)


def parallel_run(pair: VoicePair, counted: Sequence[bool]) -> Iterator[int]:
    """Where the counted positions complete four 3rds or 6ths in a row."""
    gaps = enumerate(zip(vertical(pair), counted))
    sizes = [(i, gap.number % 7) for i, (gap, wanted) in gaps if wanted]
    for j in range(3, len(sizes)):
        if sizes[j][1] in (2, 5) and len({n for _, n in sizes[j - 3 : j + 1]}) == 1:
            yield sizes[j][0]


def _pair(spec: tuple[str, str], check: Callable, prefix_safe: bool = True) -> Rule:
    """A pair rule from its id and message."""
    return Rule(*spec, Scope.PAIR, check, prefix_safe)


SHARED_RULES = (
    _pair(("C3", "bad opening interval"), bad_opening),
    _pair(("C4", "bad cadence"), bad_cadence, prefix_safe=False),
    _pair(("C5", "perfect consonance reached in similar motion"), similar_into_perfect),
)
# A rule in first species, only a preference in second.
PARALLELS_RULE = _pair(("C9", "four parallel thirds or sixths"), long_parallels)
HARMONY_RULES = SHARED_RULES + (
    PARALLELS_RULE,
    Rule("C2", "dissonance", Scope.SONORITY, dissonant),
    _pair(("C6", "unison away from the ends"), inner_unison),
)
# Preferences: never a violation, but the generator avoids them.
HARMONY_STYLE = (
    _pair(("C7", "voices more than a twelfth apart"), too_far_apart),
    _pair(("C8", "voices cross"), crossed),
)
