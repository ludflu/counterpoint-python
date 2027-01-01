"""L5 and L6 depend on where in the bar a note starts, not on its length."""

from counterpoint.pitch import parse_pitch
from counterpoint.rules.florid import stray_quarter, unresolved_suspension
from counterpoint.rules.voices import LineNote, MovingLine


def line(*notes: tuple) -> MovingLine:
    """A line from (pitch, tick, length, held, clashes) for each note."""
    return MovingLine(tuple(LineNote(parse_pitch(p), *rest) for p, *rest in notes))


def test_suspension_may_leap_down_on_the_second_beat() -> None:
    """The decoration is a quarter on beat 2, then the step on beat 3."""
    decorated = line(
        ("D5", 0, 4, True, True),
        ("A4", 2, 2, False, False),
        ("C5", 4, 4, False, False),
    )
    assert list(unresolved_suspension(decorated)) == []


def test_cambiata_may_start_on_the_second_beat_only() -> None:
    """The same figure is a stray dissonance from the fourth beat."""
    figure = (("D5", False), ("C5", True), ("A4", False), ("B4", False))
    on_two = line(*[(p, 2 * i, 2, False, c) for i, (p, c) in enumerate(figure)])
    ticks = (4, 6, 0, 2)
    on_four = line(*[(p, t, 2, False, c) for t, (p, c) in zip(ticks, figure)])
    assert list(stray_quarter(on_two)) == []
    assert list(stray_quarter(on_four)) == [1]
