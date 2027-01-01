"""Three voices with one in fourth species or florid: rules X2 to X5, X7 and X8.

The two-voice functions judge the moving voice, told where it clashes with the
chord around it instead of with one other voice.
"""

from bisect import bisect_right
from collections.abc import Callable, Iterator, Sequence

from counterpoint.pitch import Pitch
from counterpoint.rules import florid, fourth_species
from counterpoint.rules.base import Rule, line_rule, sonority_rule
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


def solo(moving: Moving) -> MovingLine:
    """The moving voice, with where it clashes."""
    return MovingLine(
        tuple(
            LineNote(n.pitch, n.tick, n.length, n.held, clashes(moving.columns[n.at]))
            for n in moving.notes
        )
    )


def _at_columns(*checks: Callable) -> Callable:
    """Turn checks on the moving voice into checks on the chords."""

    def check(moving: Moving) -> Iterator[int]:
        """The chords at which any of the checks fails."""
        line = solo(moving)
        for each in checks:
            yield from (moving.notes[i].at for i in each(line))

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


def _resolution(moving: Moving, n: int) -> int | None:
    """The chord at which the suspension starting at a note has stepped down."""
    note = moving.notes[n]
    measure = moving.moments[note.at].measure
    for later in moving.notes[n + 1 :]:
        same_bar = moving.moments[later.at].measure == measure
        if same_bar and later.pitch.step == note.pitch.step - 1:
            return later.at
    return None


def crowded_resolution(moving: Moving) -> Iterator[int]:
    """Q6."""
    for n, note in enumerate(solo(moving).notes):
        if note.tick == 0 and note.held and note.clashes:
            j = _resolution(moving, n)
            if j is not None and resolution_taken(moving.columns[j], moving.mover):
                yield moving.notes[n].at


def _sounds_held(moving: Moving, i: int) -> bool:
    """Whether the moving voice's note at a moment was held, however long ago."""
    n = bisect_right(moving.notes, i, key=lambda note: note.at) - 1
    return n >= 0 and moving.notes[n].held


def _struck(moving: Moving, i: int) -> list[Pitch]:
    """The notes of a chord that were not held into it."""
    held = _sounds_held(moving, i)
    chord = moving.columns[i]
    return [p for j, p in enumerate(chord) if not (held and j == moving.mover)]


def struck_unison(moving: Moving) -> Iterator[int]:
    """X7: only a held note may meet another in unison on an inner first beat."""
    for i, moment in enumerate(moving.moments[:-1]):
        if moment.downbeat and i > 0:
            struck = _struck(moving, i)
            if len({p.midi for p in struck}) < len(struck):
                yield i


def repeated_note(line: Line) -> Iterator[int]:
    """X8: as F8 or L11, for whichever voice moves."""
    checks = {4: repeated, 5: florid.repeated_note}
    yield from checks.get(line.voice.species, lambda _: ())(line)


# The rules fourth species and florid share.
COMMON_RULES = (
    sonority_rule(("X7", "unison struck on a first beat"), struck_unison),
    sonority_rule(("V6", "lowest voice is not on the final"), bass_off_final, False),
    sonority_rule(("V6", "lowest voice does not enter on the final"), entry_off_final),
    sonority_rule(("V7", "bad first chord"), bad_opening),
    sonority_rule(("V7", "bad chord where the resting voice enters"), bad_entry),
    sonority_rule(("V8", "bad last chord"), bad_ending, False),
    sonority_rule(("V9", "no voice makes the cadence"), no_cadence, False),
)


def _held_rules(*own: Rule) -> Sequence[Rule]:
    """One species' rules, then the shared ones."""
    return own + COMMON_RULES


CHORD_RULES = {
    4: _held_rules(
        sonority_rule(
            ("X2", "dissonance struck on a first beat"),
            _at_columns(fourth_species.struck_dissonance),
        ),
        sonority_rule(
            ("X3", "suspension does not resolve"),
            _at_columns(fourth_species.unresolved_suspension),
        ),
        sonority_rule(
            ("X4", "dissonance on an upbeat"),
            _at_columns(fourth_species.dissonant_upbeat),
        ),
    ),
    5: _held_rules(
        sonority_rule(
            ("X2", "dissonance struck on a first beat"),
            _at_columns(florid.struck_downbeat),
        ),
        sonority_rule(
            ("X3", "suspension does not resolve"),
            _at_columns(florid.unresolved_suspension),
        ),
        sonority_rule(
            ("X5", "dissonance or eighth off the first beat not allowed"),
            _at_columns(florid.stray_quarter, florid.stray_eighth, florid.struck_half),
        ),
    ),
}
LINE_RULES = (line_rule(("X8", "repeated note"), repeated_note),)
STYLE_RULES = (
    sonority_rule(("Q6", "suspension onto a taken note"), crowded_resolution),
)
