"""Validation of three voices in first species."""

from collections.abc import Iterator
from itertools import combinations

from counterpoint.model import Exercise, Violation
from counterpoint.rules.base import Rule
from counterpoint.rules.first_species import Pair
from counterpoint.rules.melody import MELODY_RULES, MELODY_STYLE, Line
from counterpoint.rules.three_voices import (
    CHORD_RULES,
    DUO_RULES,
    DUO_STYLE,
    NEIGHBOUR_STYLE,
    Chords,
)


def chords_of(exercise: Exercise) -> Chords:
    """The exercise seen chord by chord."""
    lines = tuple(voice.pitches for voice in exercise.voices)
    return Chords(lines, exercise.cantus_index, exercise.mode)


def duo(exercise: Exercise, top: int, bottom: int) -> Pair:
    """Any two voices, note against note."""
    upper, lower = exercise.voices[top].pitches, exercise.voices[bottom].pitches
    measures = tuple(range(len(upper)))
    cantus_is_upper = top == exercise.cantus_index
    return Pair(upper, lower, cantus_is_upper, measures, (True,) * len(upper))


def _report(rules, subject: object, voices: tuple) -> Iterator[Violation]:
    """Run rules whose positions are measures."""
    for rule in rules:
        for i in rule.check(subject):
            yield Violation(rule.id, i + 1, voices, rule.message)


def line_violations(
    exercise: Exercise, cantus: tuple[Rule, ...], others: tuple[Rule, ...]
) -> Iterator[Violation]:
    """Apply single-line rules; new voices may end on a raised 3rd."""
    for index, voice in enumerate(exercise.voices):
        is_cantus = index == exercise.cantus_index
        line = Line(voice, exercise.mode, is_cantus, final_third=not is_cantus)
        yield from _report(cantus if is_cantus else others, line, (index,))


def _keep(rules: tuple[Rule, ...], prefix_only: bool) -> tuple[Rule, ...]:
    """Drop the rules that cannot judge an unfinished exercise."""
    return tuple(r for r in rules if r.prefix_safe or not prefix_only)


def rule_violations(
    exercise: Exercise, cantus_rules: tuple[Rule, ...], prefix_only: bool
) -> Iterator[Violation]:
    """Every broken rule among three aligned voices."""
    cantus = _keep(cantus_rules, prefix_only)
    yield from line_violations(exercise, cantus, _keep(MELODY_RULES, prefix_only))
    chords = chords_of(exercise)
    yield from _report(_keep(CHORD_RULES, prefix_only), chords, (0, 1, 2))
    for pair in combinations(range(3), 2):
        yield from _report(DUO_RULES, duo(exercise, *pair), pair)


def style_violations(exercise: Exercise, prefix_only: bool) -> Iterator[Violation]:
    """Avoided preferences among three aligned voices."""
    style = _keep(MELODY_STYLE, prefix_only)
    yield from line_violations(exercise, style, style)
    for pair in combinations(range(3), 2):
        neighbours = NEIGHBOUR_STYLE if pair[1] - pair[0] == 1 else ()
        yield from _report(DUO_STYLE + neighbours, duo(exercise, *pair), pair)
