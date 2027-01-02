"""The pure validator: an exercise in, every violation out."""

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from fractions import Fraction
from itertools import chain

from counterpoint.model import Exercise, Mode, Violation, Voice, sung
from counterpoint.rules.base import Rule
from counterpoint.rules.cantus import CANTUS_RULES, unmetred
from counterpoint.rules.first_species import (
    HARMONY_RULES,
    HARMONY_STYLE,
    PARALLELS_RULE,
)
from counterpoint.rules.florid import FLORID_LINE_RULES, FLORID_RULES
from counterpoint.rules.florid_rhythm import bad_bars, bad_ties
from counterpoint.rules.fourth_species import (
    FOURTH_SPECIES_LINE_RULES,
    FOURTH_SPECIES_RULES,
    FOURTH_SPECIES_STYLE,
)
from counterpoint.rules.melody import MELODY_RULES, MELODY_STYLE, Line
from counterpoint.rules.second_species import (
    SECOND_SPECIES_LINE_RULES,
    SECOND_SPECIES_RULES,
)
from counterpoint.rules.third_species import (
    THIRD_SPECIES_LINE_RULES,
    THIRD_SPECIES_RULES,
)
from counterpoint.slots import pair_of
from counterpoint.validate_three import (
    melodic_violations,
    mover_of,
    rule_violations,
    style_violations,
)


@dataclass(frozen=True)
class RuleSet:
    """The rules for the cantus firmus and for each species of counterpoint."""

    cantus: Sequence[Rule]
    lines: dict[int, Sequence[Rule]]
    harmony: dict[int, Sequence[Rule]]


RULES = RuleSet(
    MELODY_RULES + CANTUS_RULES,
    {
        1: MELODY_RULES,
        2: MELODY_RULES + SECOND_SPECIES_LINE_RULES,
        3: MELODY_RULES + THIRD_SPECIES_LINE_RULES,
        4: MELODY_RULES + FOURTH_SPECIES_LINE_RULES,
        5: MELODY_RULES + FLORID_LINE_RULES,
    },
    {
        1: HARMONY_RULES,
        2: SECOND_SPECIES_RULES,
        3: THIRD_SPECIES_RULES,
        4: FOURTH_SPECIES_RULES,
        5: FLORID_RULES,
    },
)
STYLE = RuleSet(
    MELODY_STYLE,
    {species: MELODY_STYLE for species in (1, 2, 3, 4, 5)},
    {
        1: HARMONY_STYLE,
        2: HARMONY_STYLE + (PARALLELS_RULE,),
        3: HARMONY_STYLE + (PARALLELS_RULE,),
        4: HARMONY_STYLE + FOURTH_SPECIES_STYLE,
        5: HARMONY_STYLE,
    },
)


def _report(rule: Rule, subject: object, where: tuple) -> Iterator[Violation]:
    """Run one rule; where is (voices, measure of each position)."""
    voices, measures = where
    for i in rule.check(subject):
        yield Violation(rule.id, measures[i] + 1, voices, rule.message)


def _line_violations(exercise: Exercise, rules: RuleSet) -> Iterator[Violation]:
    """Apply the rules for single lines to each voice."""
    for index, voice in enumerate(exercise.voices):
        is_cantus = index == exercise.cantus_index
        heard = sung(voice)
        line = Line(heard, exercise.mode, is_cantus)
        where = (index,), tuple(int(onset) for onset in heard.onsets)
        for rule in rules.cantus if is_cantus else rules.lines[voice.species]:
            yield from _report(rule, line, where)


def _harmony_violations(exercise: Exercise, rules: RuleSet) -> Iterator[Violation]:
    """Apply the rules that compare each counterpoint with the cantus firmus."""
    for other in exercise.counterpoint_indexes:
        pair, voices = pair_of(exercise, other)
        for rule in rules.harmony[exercise.voices[other].species]:
            yield from _report(rule, pair, (voices, pair.measures))


def _rhythms(species: int, length: int) -> list[tuple[Fraction, list]]:
    """The allowed (opening rest, note values) against a cantus firmus."""
    whole = Fraction(1)
    if species == 1:
        return [(Fraction(0), [whole] * length)]
    per_measure = 4 if species == 3 else 2
    value = whole / per_measure
    moving = [value] * (per_measure * (length - 1))
    rested = (value, [*moving[1:], whole])
    return [rested] if species == 4 else [(Fraction(0), [*moving, whole]), rested]


def _may_tie(voice: Voice, onset: Fraction, length: int) -> bool:
    """Whether a note starting then may be held: W4, or F1's upbeats."""
    half = Fraction(1, 2)
    if voice.species == 4:
        return onset % 1 == half and onset < length - 2
    return onset == length - 3 + half


def _bad_ties(voice: Voice, length: int, suspends: bool) -> bool:
    """Whether any tie is other than those W4 and F1 allow."""
    for i, note in enumerate(voice.notes):
        allowed = suspends and _may_tie(voice, voice.onsets[i], length)
        after = voice.pitches[i + 1 : i + 2]
        if note.tied and not (allowed and after in ((), (note.pitch,))):
            return True
    return False


def _fits(voice: Voice, length: int, suspends: bool = False) -> bool:
    """Whether a counterpoint has the rhythm of its species."""
    values = [note.duration for note in voice.notes]
    rhythmic = (voice.rest, values) in _rhythms(voice.species, length)
    return rhythmic and not _bad_ties(voice, length, suspends)


def _partial_fit(voice: Voice, length: int) -> bool:
    """Whether an unfinished counterpoint stays within the cantus firmus."""
    return int(voice.onsets[-1]) < length


def _rhythm_rule(exercise: Exercise, species: int) -> str:
    """The id of the rhythm rule: C1, S1, T1 or F1, or W1 among three voices."""
    if len(exercise.voices) == 3 and species > 1:
        return "X1" if species > 3 else "W1"
    return {1: "C1", 2: "S1", 3: "T1", 4: "F1"}[species]


def _rhythm_faults(exercise: Exercise, index: int) -> Iterator[tuple[str, int]]:
    """(rule, measure from 0) for each way a finished rhythm is wrong."""
    length = len(exercise.cantus.notes)
    voice = exercise.voices[index]
    trio = len(exercise.voices) == 3
    if voice.species == 5:
        yield from (("X1" if trio else "L1", m) for m in bad_bars(voice, length))
        yield from (("X1" if trio else "L3", m) for m in bad_ties(voice, length))
    elif not _fits(voice, length, voice.species in ((2, 4) if trio else (4,))):
        yield _rhythm_rule(exercise, voice.species), 0


def _misaligned_voice(
    exercise: Exercise, index: int, prefix_only: bool
) -> Iterator[Violation]:
    """The rhythm of one counterpoint."""
    voice = exercise.voices[index]
    if prefix_only and _partial_fit(voice, len(exercise.cantus.notes)):
        return
    message = f"rhythm is not that of species {voice.species}"
    for rule, measure in _rhythm_faults(exercise, index):
        voices = (index, exercise.cantus_index)
        yield Violation(rule, measure + 1, voices, message)


def _misaligned(exercise: Exercise, prefix_only: bool) -> Iterator[Violation]:
    """The rhythm of the cantus firmus, or else of each counterpoint."""
    if unmetred(exercise.cantus):
        where = (exercise.cantus_index,)
        yield Violation("CF1", 1, where, "needs 8 to 14 whole notes")
        return
    for index in exercise.counterpoint_indexes:
        yield from _misaligned_voice(exercise, index, prefix_only)


def _applicable(rules: RuleSet, prefix_only: bool) -> RuleSet:
    """Drop the rules that cannot judge an unfinished exercise."""

    def keep(group: Sequence[Rule]) -> Sequence[Rule]:
        """The rules of a group that still apply."""
        return tuple(r for r in group if r.prefix_safe or not prefix_only)

    lines = {k: keep(v) for k, v in rules.lines.items()}
    harmony = {k: keep(v) for k, v in rules.harmony.items()}
    return RuleSet(keep(rules.cantus), lines, harmony)


def _is_trio(exercise: Exercise) -> bool:
    """Whether there are three voices, in a supported mixture of species."""
    if len(exercise.voices) > 3:
        raise ValueError("at most three voices are supported")
    if len(exercise.voices) == 3:
        mover_of(exercise)
    return len(exercise.voices) == 3


def _apply(exercise: Exercise, rules: RuleSet, prefix_only: bool) -> Iterator:
    """Every finding of one rule set; harmony needs the rhythm to be right."""
    chosen = _applicable(rules, prefix_only)
    yield from _line_violations(exercise, chosen)
    if next(_misaligned(exercise, prefix_only), None) is None:
        yield from _harmony_violations(exercise, chosen)


def _rule_findings(exercise: Exercise, prefix_only: bool) -> Iterator[Violation]:
    """Broken rules, by the rule set that suits the number of voices."""
    if not _is_trio(exercise):
        return _apply(exercise, RULES, prefix_only)
    if next(_misaligned(exercise, prefix_only), None):
        return melodic_violations(exercise, RULES.cantus, prefix_only)
    return rule_violations(exercise, RULES.cantus, prefix_only)


def _style_findings(exercise: Exercise, prefix_only: bool) -> Iterator[Violation]:
    """Avoided preferences, by the number of voices."""
    if _is_trio(exercise) and not unmetred(exercise.cantus):
        return style_violations(exercise, prefix_only)
    return _apply(exercise, STYLE, prefix_only)


def _all_findings(exercise: Exercise, prefix_only: bool) -> Iterator[Violation]:
    """Broken rules and rhythms, found one at a time."""
    rules = _rule_findings(exercise, prefix_only)
    return chain(rules, _misaligned(exercise, prefix_only))


def validate(exercise: Exercise, prefix_only: bool = False) -> Sequence[Violation]:
    """Every violation in an exercise; empty means valid.

    With prefix_only, apply just the rules that can judge an unfinished one.
    """
    found = _all_findings(exercise, prefix_only)
    return tuple(sorted(found, key=lambda v: (v.measure, v.rule)))


def style_faults(exercise: Exercise, prefix_only: bool = False) -> Sequence[Violation]:
    """Preferences the generator avoids. These never make an exercise invalid."""
    return tuple(_style_findings(exercise, prefix_only))


def breaks(
    exercise: Exercise, voices: set[int], prefix_only: bool, excused: str = ""
) -> bool:
    """Whether any of these voices breaks a rule or an avoided preference.

    Stops at the first finding, which is much quicker than collecting them all.
    The excused preference does not count.
    """
    rules = _all_findings(exercise, prefix_only)
    if any(voices.intersection(v.voices) for v in rules):
        return True
    style = _style_findings(exercise, prefix_only)
    return any(v.rule != excused and voices.intersection(v.voices) for v in style)


def validate_cantus(
    cantus: Voice, mode: Mode, prefix_only: bool = False
) -> Sequence[Violation]:
    """Every violation in a cantus firmus on its own."""
    return validate(Exercise(mode, (cantus,), 0), prefix_only)
