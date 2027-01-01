"""Validation of three voices: all in whole notes, or one of them moving."""

from collections.abc import Iterator
from itertools import combinations

from counterpoint.model import Exercise, Violation
from counterpoint.rules.base import Rule
from counterpoint.rules.melody import MELODY_RULES, MELODY_STYLE, Line
from counterpoint.rules.moving import (
    MOVING_CHORD_RULES,
    MOVING_DUO_RULES,
    MOVING_LINE_RULES,
    Moving,
)
from counterpoint.rules.three_voices import (
    CHORD_RULES,
    DUO_RULES,
    DUO_STYLE,
    NEIGHBOUR_STYLE,
    Chords,
)
from counterpoint.slots import Timeline, duo, timeline


def _columns(exercise: Exercise, line: Timeline) -> tuple:
    """The notes sounding at each moment."""
    pitches = [voice.pitches for voice in exercise.voices]
    return tuple(
        tuple(p[n] for p, n in zip(pitches, row) if n is not None) for row in line.notes
    )


def mover_of(exercise: Exercise) -> int | None:
    """The moving voice, if any; other mixtures are not supported."""
    species = [exercise.voices[i].species for i in exercise.counterpoint_indexes]
    if sorted(species) not in ([1, 1], [1, 2], [1, 3]):
        raise ValueError("three voices allow at most one in second or third species")
    moving = [
        i for i in exercise.counterpoint_indexes if exercise.voices[i].species > 1
    ]
    return moving[0] if moving else None


def chords_of(exercise: Exercise) -> Chords:
    """The exercise seen chord by chord."""
    line, mover = timeline(exercise), mover_of(exercise)
    lines = tuple(voice.pitches for voice in exercise.voices)
    columns = _columns(exercise, line)
    if mover is None:
        return Chords(lines, exercise.cantus_index, exercise.mode, columns)
    voice = exercise.voices[mover]
    positions = tuple(row[mover] for row in line.notes)
    tied = tuple(note.tied for note in voice.notes)
    extra = (mover, voice.species, positions, line.downbeats, tied)
    return Moving(lines, exercise.cantus_index, exercise.mode, columns, *extra)


def _report(rules, subject: object, where: tuple) -> Iterator[Violation]:
    """Run rules; where is (voices, measure of each position)."""
    voices, measures = where
    for rule in rules:
        for i in rule.check(subject):
            yield Violation(rule.id, measures[i] + 1, voices, rule.message)


def line_violations(
    exercise: Exercise, cantus: tuple[Rule, ...], others: tuple[Rule, ...]
) -> Iterator[Violation]:
    """Apply single-line rules; new voices may end on a raised 3rd."""
    for index, voice in enumerate(exercise.voices):
        is_cantus = index == exercise.cantus_index
        line = Line(voice, exercise.mode, is_cantus, final_third=not is_cantus)
        where = (index,), tuple(int(onset) for onset in voice.onsets)
        yield from _report(cantus if is_cantus else others, line, where)


def _keep(rules: tuple[Rule, ...], prefix_only: bool) -> tuple[Rule, ...]:
    """Drop the rules that cannot judge an unfinished exercise."""
    return tuple(r for r in rules if r.prefix_safe or not prefix_only)


def _pair_violations(exercise: Exercise, rules, voices: tuple) -> Iterator:
    """Apply rules about two voices."""
    pair = duo(exercise, *voices)
    yield from _report(rules, pair, (voices, pair.measures))


def _rule_sets(exercise: Exercise) -> tuple:
    """Chord, pair and extra line rules for this texture."""
    if mover_of(exercise) is None:
        return CHORD_RULES, DUO_RULES, ()
    return MOVING_CHORD_RULES, MOVING_DUO_RULES, MOVING_LINE_RULES


def rule_violations(
    exercise: Exercise, cantus_rules: tuple[Rule, ...], prefix_only: bool
) -> Iterator[Violation]:
    """Every broken rule among three aligned voices."""
    chord_rules, duo_rules, extra = _rule_sets(exercise)
    cantus = _keep(cantus_rules, prefix_only)
    others = _keep(MELODY_RULES + extra, prefix_only)
    yield from line_violations(exercise, cantus, others)
    where = (0, 1, 2), timeline(exercise).measures
    rules = _keep(chord_rules, prefix_only)
    yield from _report(rules, chords_of(exercise), where)
    for voices in combinations(range(3), 2):
        yield from _pair_violations(exercise, duo_rules, voices)


def style_violations(exercise: Exercise, prefix_only: bool) -> Iterator[Violation]:
    """Avoided preferences among three aligned voices."""
    style = _keep(MELODY_STYLE, prefix_only)
    yield from line_violations(exercise, style, style)
    for voices in combinations(range(3), 2):
        neighbours = NEIGHBOUR_STYLE if voices[1] - voices[0] == 1 else ()
        yield from _pair_violations(exercise, DUO_STYLE + neighbours, voices)
