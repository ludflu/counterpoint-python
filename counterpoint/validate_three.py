"""Validation of three voices: all in whole notes, or one of them moving."""

from collections.abc import Iterator, Sequence
from itertools import combinations

from counterpoint.model import Exercise, Violation, Voice, sung
from counterpoint.rules import held_trio
from counterpoint.rules.base import Rule
from counterpoint.rules.melody import MELODY_RULES, MELODY_STYLE, Line
from counterpoint.rules.moving import (
    MOVING_CHORD_RULES,
    MOVING_DUO_RULES,
    MOVING_LINE_RULES,
    MoverNote,
    Moving,
)
from counterpoint.rules.three_voices import (
    CHORD_RULES,
    DUO_RULES,
    DUO_STYLE,
    NEIGHBOUR_STYLE,
    Chords,
    Moment,
)
from counterpoint.slots import PER_MEASURE, Timeline, duo, places, timeline


def _moments(exercise: Exercise, line: Timeline) -> Sequence[Moment]:
    """The chord sounding at each moment, and when it starts."""
    pitches = [voice.pitches for voice in exercise.voices]
    return tuple(
        Moment(
            tuple(p[n] for p, n in zip(pitches, row) if n is not None),
            *divmod(time, PER_MEASURE),
        )
        for time, row in zip(line.times, line.notes)
    )


def mover_of(exercise: Exercise) -> int | None:
    """The moving voice, if any; other mixtures are not supported."""
    species = [exercise.voices[i].species for i in exercise.counterpoint_indexes]
    if len(species) != 2 or min(species) != 1:
        raise ValueError("three voices allow at most one above first species")
    moving = [
        i for i in exercise.counterpoint_indexes if exercise.voices[i].species > 1
    ]
    return moving[0] if moving else None


def _mover_notes(voice: Voice, line: Timeline, mover: int) -> Sequence[MoverNote]:
    """The moving voice's notes, each with the moment it starts."""
    starts = (i for i, row in enumerate(line.notes) if row[mover] is not None)
    tied = (False, *(note.tied for note in voice.notes[:-1]))
    rows = zip(starts, voice.pitches, places(voice), tied)
    return tuple(MoverNote(at, pitch, *place, held) for at, pitch, place, held in rows)


def chords_of(exercise: Exercise) -> Chords:
    """The exercise seen chord by chord."""
    line, mover = timeline(exercise), mover_of(exercise)
    lines = tuple(voice.pitches for voice in exercise.voices)
    shared = (lines, exercise.cantus_index, exercise.mode, _moments(exercise, line))
    if mover is None:
        return Chords(*shared)
    voice = exercise.voices[mover]
    notes = _mover_notes(voice, line, mover)
    return Moving(*shared, mover, voice.species, notes)


def _report(
    rules: Sequence[Rule], subject: object, where: tuple
) -> Iterator[Violation]:
    """Run rules; where is (voices, measure of each position)."""
    voices, measures = where
    for rule in rules:
        for i in rule.check(subject):
            yield Violation(rule.id, measures[i] + 1, voices, rule.message)


def line_violations(
    exercise: Exercise, cantus: Sequence[Rule], others: Sequence[Rule]
) -> Iterator[Violation]:
    """Apply single-line rules; new voices may end on a raised 3rd."""
    for index, voice in enumerate(exercise.voices):
        is_cantus = index == exercise.cantus_index
        heard = sung(voice)
        line = Line(heard, exercise.mode, is_cantus, final_third=not is_cantus)
        where = (index,), tuple(int(onset) for onset in heard.onsets)
        yield from _report(cantus if is_cantus else others, line, where)


def _keep(rules: Sequence[Rule], prefix_only: bool) -> Sequence[Rule]:
    """Drop the rules that cannot judge an unfinished exercise."""
    return tuple(r for r in rules if r.prefix_safe or not prefix_only)


def _pair_violations(
    exercise: Exercise, rules: Sequence[Rule], voices: tuple
) -> Iterator:
    """Apply rules about two voices."""
    pair = duo(exercise, *voices)
    yield from _report(rules, pair, (voices, pair.measures))


def _rule_sets(exercise: Exercise) -> tuple:
    """Chord, pair and extra line rules for this texture."""
    mover = mover_of(exercise)
    if mover is None:
        return CHORD_RULES, DUO_RULES, ()
    species = exercise.voices[mover].species
    if species < 4:
        return MOVING_CHORD_RULES, MOVING_DUO_RULES, MOVING_LINE_RULES
    duos = tuple(r for r in MOVING_DUO_RULES if r.id != "W6")
    return held_trio.CHORD_RULES[species], duos, held_trio.LINE_RULES


def _held_style(exercise: Exercise, prefix_only: bool) -> Iterator[Violation]:
    """Q6, for a fourth species or florid voice."""
    mover = mover_of(exercise)
    if mover is None or exercise.voices[mover].species < 4:
        return
    where = (0, 1, 2), timeline(exercise).measures
    rules = _keep(held_trio.STYLE_RULES, prefix_only)
    yield from _report(rules, chords_of(exercise), where)


def melodic_violations(
    exercise: Exercise, cantus_rules: Sequence[Rule], prefix_only: bool
) -> Iterator[Violation]:
    """Broken single-line rules, which need no alignment between the voices."""
    extra = _rule_sets(exercise)[2]
    cantus = _keep(cantus_rules, prefix_only)
    others = _keep(MELODY_RULES + extra, prefix_only)
    yield from line_violations(exercise, cantus, others)


def rule_violations(
    exercise: Exercise, cantus_rules: Sequence[Rule], prefix_only: bool
) -> Iterator[Violation]:
    """Every broken rule among three aligned voices."""
    chord_rules, duo_rules, _ = _rule_sets(exercise)
    yield from melodic_violations(exercise, cantus_rules, prefix_only)
    where = (0, 1, 2), timeline(exercise).measures
    rules = _keep(chord_rules, prefix_only)
    yield from _report(rules, chords_of(exercise), where)
    for voices in combinations(range(3), 2):
        yield from _pair_violations(exercise, duo_rules, voices)


def style_violations(exercise: Exercise, prefix_only: bool) -> Iterator[Violation]:
    """Avoided preferences among three aligned voices."""
    style = _keep(MELODY_STYLE, prefix_only)
    yield from line_violations(exercise, style, style)
    yield from _held_style(exercise, prefix_only)
    for voices in combinations(range(3), 2):
        neighbours = NEIGHBOUR_STYLE if voices[1] - voices[0] == 1 else ()
        yield from _pair_violations(exercise, DUO_STYLE + neighbours, voices)
