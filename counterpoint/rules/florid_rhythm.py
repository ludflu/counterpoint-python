"""Fifth species rhythm, L1 to L3. Lengths are counted in eighth notes."""

from collections.abc import Iterator
from itertools import product

from counterpoint.model import Voice

HALF, QUARTER = 4, 2
CELLS = {
    "hh": (4, 4),
    "qqh": (2, 2, 4),
    "hqq": (4, 2, 2),
    "qqqq": (2, 2, 2, 2),
}
# Where a quarter may be split into eighths: beats 2 and 4.
SPLITTABLE = (2, 6)


def _splits(cell: tuple[int, ...]) -> Iterator[tuple[int, ...]]:
    """A measure rhythm with each way of splitting its weak quarters."""
    offsets = [sum(cell[:i]) for i in range(len(cell))]
    choices = [
        ((2,), (1, 1)) if n == QUARTER and at in SPLITTABLE else ((n,),)
        for n, at in zip(cell, offsets)
    ]
    for parts in product(*choices):
        yield tuple(n for part in parts for n in part)


INNER = frozenset(split for cell in CELLS.values() for split in _splits(cell))


def lengths(voice: Voice) -> tuple[int, ...]:
    """The length of each note."""
    return tuple(int(note.duration * 8) for note in voice.notes)


def _bars(voice: Voice) -> dict[int, tuple[int, ...]]:
    """The note lengths that start in each measure."""
    bars: dict[int, tuple[int, ...]] = {}
    for tick, length in zip(voice.ticks, lengths(voice)):
        bars[tick // 8] = (*bars.get(tick // 8, ()), length)
    return bars


def bad_bars(voice: Voice, measures: int) -> Iterator[int]:
    """L1 and L2: the measures with a rhythm that is not allowed."""
    bars = _bars(voice)
    for m in range(max(measures, max(bars) + 1)):
        allowed = {0: {(HALF,)}, measures - 1: {(8,)}}.get(m, INNER)
        if m >= measures or bars.get(m) not in allowed:
            yield m
    if voice.ticks[0] != HALF:
        yield 0


def _may_be_tied(voice: Voice, i: int, measures: int) -> bool:
    """L3: a half on beat 3 held onto a half or quarter of the same pitch."""
    tick, size = voice.ticks[i], lengths(voice)
    after = i + 1 < len(voice.notes)
    return (
        after
        and (size[i], tick % 8) == (HALF, HALF)
        and tick // 8 < measures - 2
        and size[i + 1] in (HALF, QUARTER)
        and voice.pitches[i + 1] == voice.pitches[i]
    )


def bad_ties(voice: Voice, measures: int) -> Iterator[int]:
    """L3: the measures holding a tie that is not allowed."""
    for i, note in enumerate(voice.notes):
        if note.tied and not _may_be_tied(voice, i, measures):
            yield voice.ticks[i] // 8
