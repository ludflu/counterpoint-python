"""Preferences P1 to P11: how good a valid exercise is. Higher is better."""

from itertools import pairwise

from counterpoint.model import Exercise, Voice
from counterpoint.pitch import Pitch
from counterpoint.rules.first_species import Pair, vertical
from counterpoint.rules.melody import moves
from counterpoint.slots import pair_of

IDEAL_STEP_SHARE = 0.75


def _share(flags: list[bool]) -> float:
    """The fraction of flags that are true."""
    return sum(flags) / len(flags) if flags else 0.0


def line_score(voice: Voice) -> float:
    """P1 and P6: mostly steps with a few leaps, and no repeated notes."""
    sizes = [move.number for move in moves(voice.pitches)]
    steps = _share([s == 1 for s in sizes])
    return -4 * abs(steps - IDEAL_STEP_SHARE) - 2 * _share([s == 0 for s in sizes])


def _peaks(voice: Voice) -> list[int]:
    """Positions of the highest note."""
    heights = [p.midi for p in voice.pitches]
    return [i for i, h in enumerate(heights) if h == max(heights)]


def melody_score(voice: Voice) -> float:
    """P1, P4, P6 and P8: the worth of a line heard alone."""
    variety = len({p.step for p in voice.pitches}) / len(voice.pitches)
    return line_score(voice) + (len(_peaks(voice)) == 1) + 2 * variety


def _overlaps(upper: tuple[Pitch, ...], lower: tuple[Pitch, ...]) -> list[bool]:
    """P7: whether a voice passes the other's previous note."""
    return [
        lower[i].midi > upper[i - 1].midi or upper[i].midi < lower[i - 1].midi
        for i in range(1, len(upper))
    ]


def _motion_score(pair: Pair) -> float:
    """P2 and P7."""
    ways = zip(moves(pair.upper), moves(pair.lower))
    moving = [
        (a.direction, b.direction) for a, b in ways if a.direction and b.direction
    ]
    contrary = _share([a != b for a, b in moving])
    return 2 * contrary - _share(_overlaps(pair.upper, pair.lower))


def _spacing_score(pair: Pair) -> float:
    """P3 and P5."""
    gaps = vertical(pair)
    imperfect = _share([not gap.is_perfect for gap in gaps])
    return 2 * imperfect + _share([gap.number <= 9 for gap in gaps])


def _climax_score(upper: Voice, lower: Voice) -> float:
    """P4."""
    high, low = _peaks(upper), _peaks(lower)
    apart = not {int(upper.onsets[i]) for i in high} & {
        int(lower.onsets[i]) for i in low
    }
    return (len(high) == 1) + (len(low) == 1) + apart


def _cadence_fifth(pair: Pair) -> bool:
    """P9: the penultimate measure opens on a fifth."""
    first = pair.measures.index(pair.measures[-1] - 1)
    return vertical(pair)[first].simple == (4, 7)


def _repeated_perfects(pair: Pair) -> float:
    """P10: the share of downbeats repeating the previous perfect consonance."""
    gaps = zip(vertical(pair), pair.downbeats)
    downs = [gap for gap, down in gaps if down]
    return _share([a.is_perfect and a.simple == b.simple for a, b in pairwise(downs)])


def _cadence_run(pair: Pair) -> bool:
    """P11: the penultimate measure climbs 3rd, 4th, 5th, 6th above."""
    gaps = zip(vertical(pair), pair.measures)
    run = [gap.number % 7 + 1 for gap, m in gaps if m == pair.measures[-1] - 1]
    return not pair.cantus_is_upper and run == [3, 4, 5, 6]


def _species_score(pair: Pair, species: int) -> float:
    """P9 to P11, which apply to moving counterpoint."""
    if species == 1:
        return 0.0
    cadence = _cadence_fifth(pair) if species == 2 else _cadence_run(pair)
    return cadence - 2 * _repeated_perfects(pair)


def score(exercise: Exercise) -> float:
    """Rank a valid exercise."""
    total = 0.0
    for other in exercise.counterpoint_indexes:
        pair, (upper, lower) = pair_of(exercise, other)
        total += melody_score(exercise.voices[other])
        total += _motion_score(pair) + _spacing_score(pair)
        total += _climax_score(exercise.voices[upper], exercise.voices[lower])
        total += _species_score(pair, exercise.voices[other].species)
    return total
