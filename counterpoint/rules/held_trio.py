"""Three voices with one in fourth species or florid: rules X2 to X5, X7 and X8.

The two-voice functions judge the moving voice, told where it clashes with the
chord around it instead of with one other voice.
"""

from collections.abc import Callable, Iterator, Sequence

from counterpoint.pitch import Pitch
from counterpoint.rules import florid, fourth_species
from counterpoint.rules.base import Rule, Scope
from counterpoint.rules.cantus import repeated
from counterpoint.rules.first_species import dissonance
from counterpoint.rules.melody import Line
from counterpoint.rules.moving import (
    Moving,
    bad_entry,
    entry_off_final,
)
from counterpoint.rules.three_voices import (
    bad_ending,
    bad_opening,
    bass_off_final,
    lowest,
    no_cadence,
    upper_clash,
)
from counterpoint.rules.voices import LineNote, MovingLine


def clashes(chord: Sequence[Pitch]) -> bool:
    """V1 or V2 broken."""
    return dissonance(chord) or upper_clash(chord)


def _columns_of_notes(moving: Moving) -> list[int]:
    """The chord at which each note of the moving voice starts."""
    return [i for i, at in enumerate(moving.positions) if at is not None]


def solo(moving: Moving) -> MovingLine:
    """The moving voice, with where it clashes."""
    held = (False, *moving.tied[:-1])
    rows = zip(_columns_of_notes(moving), moving.places, held)
    line = moving.lines[moving.mover]
    return MovingLine(
        tuple(
            LineNote(pitch, *place, tied, clashes(moving.columns[i]))
            for pitch, (i, place, tied) in zip(line, rows)
        )
    )


def _at_columns(*checks: Callable) -> Callable:
    """Turn checks on the moving voice into checks on the chords."""

    def check(moving: Moving) -> Iterator[int]:
        """The chords at which any of the checks fails."""
        line, columns = solo(moving), _columns_of_notes(moving)
        for each in checks:
            yield from (columns[i] for i in each(line))

    return check


def resolution_taken(chord: Sequence[Pitch], mover: int) -> bool:
    """Q6: whether another voice already has the note a suspension resolves to.

    The lowest voice an octave or more below is allowed, as in a 9-8.
    """
    goal = chord[mover]
    return any(
        (other.letter, other.alter) == (goal.letter, goal.alter)
        and not (other == lowest(chord) and goal.step - other.step >= 7)
        for j, other in enumerate(chord)
        if j != mover
    )


def _resolution(moving: Moving, i: int) -> int | None:
    """The chord at which the suspension starting here has stepped down."""
    line, at = moving.lines[moving.mover], moving.positions[i]
    measure = sum(moving.downbeats[: i + 1])
    for j in range(i + 1, len(moving.columns)):
        same_bar = sum(moving.downbeats[: j + 1]) == measure
        if same_bar and line[moving.positions[j]].step == line[at].step - 1:
            return j
    return None


def crowded_resolution(moving: Moving) -> Iterator[int]:
    """Q6."""
    line = solo(moving)
    for at, i in enumerate(_columns_of_notes(moving)):
        if line.downbeats[at] and line.held[at] and line.clashes[at]:
            j = _resolution(moving, i)
            if j is not None and resolution_taken(moving.columns[j], moving.mover):
                yield i


def struck_unison(moving: Moving) -> Iterator[int]:
    """X7: only a held note may meet another in unison on an inner first beat."""
    for i, chord in enumerate(moving.columns[:-1]):
        at = moving.positions[i]
        held = at is not None and at > 0 and moving.tied[at - 1]
        if not (moving.downbeats[i] and i > 0):
            continue
        struck = [p for j, p in enumerate(chord) if not (held and j == moving.mover)]
        if len({p.midi for p in struck}) < len(struck):
            yield i


def repeated_note(line: Line) -> Iterator[int]:
    """X8: as F8 or L11, for whichever voice moves."""
    checks = {4: repeated, 5: florid.repeated_note}
    yield from checks.get(line.voice.species, lambda _: ())(line)


def _chord_rule(
    spec: tuple[str, str], check: Callable, prefix_safe: bool = True
) -> Rule:
    """A rule about whole chords."""
    return Rule(*spec, Scope.SONORITY, check, prefix_safe)


# The rules fourth species and florid share.
COMMON_RULES = (
    _chord_rule(("X7", "unison struck on a first beat"), struck_unison),
    _chord_rule(("V6", "lowest voice is not on the final"), bass_off_final, False),
    _chord_rule(("V6", "lowest voice does not enter on the final"), entry_off_final),
    _chord_rule(("V7", "bad first chord"), bad_opening),
    _chord_rule(("V7", "bad chord where the resting voice enters"), bad_entry),
    _chord_rule(("V8", "bad last chord"), bad_ending, False),
    _chord_rule(("V9", "no voice makes the cadence"), no_cadence, False),
)


def _held_rules(*own: Rule) -> Sequence[Rule]:
    """One species' rules, then the shared ones."""
    return own + COMMON_RULES


CHORD_RULES = {
    4: _held_rules(
        _chord_rule(
            ("X2", "dissonance struck on a first beat"),
            _at_columns(fourth_species.struck_dissonance),
        ),
        _chord_rule(
            ("X3", "suspension does not resolve"),
            _at_columns(fourth_species.unresolved_suspension),
        ),
        _chord_rule(
            ("X4", "dissonance on an upbeat"),
            _at_columns(fourth_species.dissonant_upbeat),
        ),
    ),
    5: _held_rules(
        _chord_rule(
            ("X2", "dissonance struck on a first beat"),
            _at_columns(florid.struck_downbeat),
        ),
        _chord_rule(
            ("X3", "suspension does not resolve"),
            _at_columns(florid.unresolved_suspension),
        ),
        _chord_rule(
            ("X5", "dissonance or eighth off the first beat not allowed"),
            _at_columns(florid.stray_quarter, florid.stray_eighth, florid.struck_half),
        ),
    ),
}
LINE_RULES = (Rule("X8", "repeated note", Scope.LINE, repeated_note),)
STYLE_RULES = (_chord_rule(("Q6", "suspension onto a taken note"), crowded_resolution),)
