"""What the rules compare: two voices together, or one moving voice."""

from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from functools import cached_property

from counterpoint.pitch import Pitch


@dataclass(frozen=True)
class Position:
    """What two voices sound at one moment."""

    upper: Pitch
    lower: Pitch
    measure: int
    tick: int  # eighth of the measure


@dataclass(frozen=True)
class VoicePair:
    """Two voices compared moment by moment."""

    positions: Sequence[Position]
    cantus_is_upper: bool

    @cached_property
    def upper(self) -> Sequence[Pitch]:
        """The upper voice's pitches."""
        return tuple(p.upper for p in self.positions)

    @cached_property
    def lower(self) -> Sequence[Pitch]:
        """The lower voice's pitches."""
        return tuple(p.lower for p in self.positions)

    @cached_property
    def measures(self) -> Sequence[int]:
        """The measure of each position, counted from 0."""
        return tuple(p.measure for p in self.positions)

    @cached_property
    def downbeats(self) -> Sequence[bool]:
        """Whether each position opens a measure."""
        return tuple(p.tick == 0 for p in self.positions)


@dataclass(frozen=True)
class LineNote:
    """One note of the moving voice, and how it sits against the others."""

    pitch: Pitch
    tick: int  # eighth of the measure
    length: int  # in eighths
    held: bool  # tied over from the note before
    clashes: bool  # dissonant against the other voices


@dataclass(frozen=True)
class MovingLine:
    """The voice whose species is being judged."""

    notes: Sequence[LineNote]

    @cached_property
    def pitches(self) -> Sequence[Pitch]:
        """The pitch of each note."""
        return tuple(n.pitch for n in self.notes)

    @cached_property
    def downbeats(self) -> Sequence[bool]:
        """Whether each note opens a measure."""
        return tuple(n.tick == 0 for n in self.notes)

    @cached_property
    def held(self) -> Sequence[bool]:
        """Whether each note is tied over."""
        return tuple(n.held for n in self.notes)

    @cached_property
    def clashes(self) -> Sequence[bool]:
        """Whether each note is dissonant."""
        return tuple(n.clashes for n in self.notes)


@dataclass(frozen=True)
class CounterpointPair(VoicePair):
    """A counterpoint against the cantus firmus, one position per note."""

    line: MovingLine


def on_line(check: Callable) -> Callable:
    """Apply a check on the moving voice to a counterpoint pair."""

    def checked(pair: CounterpointPair) -> Iterator[int]:
        """The notes at which the check fails."""
        return check(pair.line)

    return checked
