"""Preferences P1 to P19: how good a valid exercise is. Higher is better."""

from collections.abc import Sequence
from itertools import combinations, pairwise

from counterpoint.model import Exercise, Voice, sung
from counterpoint.pitch import Pitch, interval
from counterpoint.rules.first_species import vertical
from counterpoint.rules.held_trio import solo
from counterpoint.rules.melody import moves
from counterpoint.rules.voices import CounterpointPair, VoicePair
from counterpoint.slots import duo, pair_of, timeline
from counterpoint.validate_three import chords_of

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


def _overlaps(upper: Sequence[Pitch], lower: Sequence[Pitch]) -> list[bool]:
    """P7: whether a voice passes the other's previous note."""
    return [
        lower[i].midi > upper[i - 1].midi or upper[i].midi < lower[i - 1].midi
        for i in range(1, len(upper))
    ]


def _motion_score(pair: VoicePair) -> float:
    """P2 and P7."""
    ways = zip(moves(pair.upper), moves(pair.lower))
    moving = [
        (a.direction, b.direction) for a, b in ways if a.direction and b.direction
    ]
    contrary = _share([a != b for a, b in moving])
    return 2 * contrary - _share(_overlaps(pair.upper, pair.lower))


def _spacing_score(pair: VoicePair) -> float:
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


def _cadence_fifth(pair: VoicePair) -> bool:
    """P9: the penultimate measure opens on a fifth."""
    first = pair.measures.index(pair.measures[-1] - 1)
    return vertical(pair)[first].simple == (4, 7)


def _repeated_perfects(pair: VoicePair, upbeats: bool = False) -> float:
    """P10: the share of downbeats repeating the previous perfect consonance."""
    gaps = zip(vertical(pair), pair.downbeats)
    chosen = [gap for gap, down in gaps if down != upbeats]
    return _share([a.is_perfect and a.simple == b.simple for a, b in pairwise(chosen)])


def _cadence_run(pair: VoicePair) -> bool:
    """P11: the penultimate measure climbs 3rd, 4th, 5th, 6th above."""
    gaps = zip(vertical(pair), pair.measures)
    run = [gap.number % 7 + 1 for gap, m in gaps if m == pair.measures[-1] - 1]
    return not pair.cantus_is_upper and run == [3, 4, 5, 6]


def _suspension_score(pair: CounterpointPair) -> float:
    """P12, P13 and P15."""
    downs = [
        bool(held and not gap.is_consonant)
        for gap, held, down in zip(vertical(pair), pair.line.held, pair.downbeats)
        if down
    ]
    repeats = _repeated_perfects(pair, upbeats=True)
    return 3 * _share(downs[:-1]) + downs[-2] - 2 * repeats


def _florid_score(pair: VoicePair) -> float:
    """More suspensions, and P10."""
    clashes = [
        not gap.is_consonant
        for gap, down in zip(vertical(pair), pair.downbeats)
        if down
    ]
    return 3 * _share(clashes) - 2 * _repeated_perfects(pair)


def _species_score(pair: VoicePair, species: int) -> float:
    """P9 to P15, which apply to moving counterpoint."""
    if species == 5:
        return _florid_score(pair)
    if species in (1, 4):
        return _suspension_score(pair) if species == 4 else 0.0
    cadence = _cadence_fifth(pair) if species == 2 else _cadence_run(pair)
    return cadence - 2 * _repeated_perfects(pair)


def _full_chords(exercise: Exercise) -> float:
    """Q1: the share of inner first beats holding a 3rd and a 5th or 6th."""
    line, chords = timeline(exercise), chords_of(exercise).columns
    downs = [chord for chord, down in zip(chords, line.downbeats) if down][1:-1]
    full = []
    for chord in downs:
        bass = min(chord, key=lambda p: p.midi)
        sizes = {interval(bass, p).number % 7 for p in chord}
        full.append(2 in sizes and bool(sizes & {4, 5}))
    return _share(full)


def _bass_cadence(exercise: Exercise) -> bool:
    """Q2: the lowest voice falls a 5th or rises a 4th into the final."""
    lines = [voice.pitches for voice in exercise.voices]
    bass = min(lines, key=lambda line: line[-1].midi)
    return interval(bass[-2], bass[-1]).steps in (-4, 3)


def _suspends(exercise: Exercise) -> bool:
    """W4: whether a note is held into the next-to-last measure."""
    return any(note.tied for voice in exercise.voices for note in voice.notes)


def _suspension_share(exercise: Exercise) -> float:
    """The share of first beats opening on a held dissonance, in species 4 and 5."""
    held = [i for i, v in enumerate(exercise.voices) if v.species > 3]
    if not held:
        return 0.0
    chords = chords_of(exercise)
    line = solo(chords)
    downs = zip(line.clashes, line.held, line.downbeats)
    return _share([clash and tied for clash, tied, down in downs if down])


def _trio_score(exercise: Exercise) -> float:
    """Q1 to Q4."""
    total = 4 * _full_chords(exercise) + _bass_cadence(exercise)
    total += 2 * _suspends(exercise) + 3 * _suspension_share(exercise)
    total += sum(
        melody_score(sung(exercise.voices[i])) for i in exercise.counterpoint_indexes
    )
    for top, bottom in combinations(range(3), 2):
        pair = duo(exercise, top, bottom)
        total += (_motion_score(pair) + _spacing_score(pair)) / 2
        total -= 2 * _repeated_perfects(pair)
    return total


def _duet_score(exercise: Exercise, other: int) -> float:
    """One counterpoint against the cantus firmus."""
    pair, (upper, lower) = pair_of(exercise, other)
    voice = exercise.voices[other]
    total = melody_score(sung(voice)) + _motion_score(pair) + _spacing_score(pair)
    total += _climax_score(sung(exercise.voices[upper]), sung(exercise.voices[lower]))
    return total + _species_score(pair, voice.species)


def score(exercise: Exercise) -> float:
    """Rank a valid exercise."""
    if len(exercise.voices) == 3:
        return _trio_score(exercise)
    return sum(_duet_score(exercise, i) for i in exercise.counterpoint_indexes)
