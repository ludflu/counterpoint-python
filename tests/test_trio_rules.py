"""Every three-voice rule, broken in one of Fux's solutions, for each species.

The two-voice functions are shared, but each species lists its own rules, so a
rule dropped from one list must be noticed here.
"""

from dataclasses import replace
from pathlib import Path

import pytest

from counterpoint.model import Exercise, Voice
from counterpoint.pitch import parse_pitch
from counterpoint.textfile import parse_exercise
from counterpoint.validate import validate

FUX = Path(__file__).parent / "fux"
FIRST_CHORD = "V7 bad first chord"
ENTRY_CHORD = "V7 bad chord where the resting voice enters"
BASS = "V6 lowest voice is not on the final"
BASS_ENTRY = "V6 lowest voice does not enter on the final"
LAST_CHORD = "V8 bad last chord"
CADENCE = "V9 no voice makes the cadence"
PARALLELS = "V3 parallel 5ths or octaves"
LEAP = "V4 leap into a perfect consonance"

# (rule, figure, (voice counted from the top, {note position: new pitch}))
BROKEN = [
    # Second species
    (PARALLELS, "121", (0, {4: "B3"})),
    (ENTRY_CHORD, "121", (1, {0: "E3"})),
    (LAST_CHORD, "121", (1, {19: "B3"})),
    (BASS, "121", (2, {0: "Bb2"})),
    (FIRST_CHORD, "123", (0, {0: "B4"})),
    # Third species
    (FIRST_CHORD, "130", (0, {0: "B3"})),
    ("W2 dissonance on a first beat", "130", (0, {0: "C4"})),
    ("W7 repeated note", "130", (0, {0: "D4"})),
    (PARALLELS, "130", (0, {7: "D5"})),
    (LEAP, "130", (0, {7: "E5"})),
    ("W6 unison on a first beat", "130", (0, {16: "G4"})),
    (CADENCE, "130", (0, {39: "G4"})),
    (LAST_CHORD, "130", (0, {40: "B4"})),
    (BASS, "130", (2, {0: "F3"})),
    (ENTRY_CHORD, "132", (0, {0: "Bb4"})),
    (BASS_ENTRY, "132", (2, {0: "A2"})),
    # Fourth species
    (CADENCE, "141", (0, {18: "D4"})),
    (LEAP, "141", (0, {19: "A4"})),
    (LAST_CHORD, "141", (0, {19: "B4"})),
    ("X7 unison struck on a first beat", "141", (1, {2: "G3"})),
    (PARALLELS, "141", (1, {4: "E4"})),
    (BASS, "141", (2, {0: "G2"})),
    ("X2 dissonance struck on a first beat", "141", (2, {10: "E4"})),
    (BASS_ENTRY, "147", (1, {0: "A2", 1: "A2"})),
    (FIRST_CHORD, "150", (0, {0: "D5"})),
    # Florid
    (ENTRY_CHORD, "154", (0, {0: "G4", 1: "G4"})),
    (PARALLELS, "154", (0, {4: "D5"})),
    (LEAP, "154", (0, {4: "E5"})),
    (CADENCE, "154", (0, {31: "A4"})),
    (LAST_CHORD, "154", (0, {32: "B4"})),
    (BASS, "154", (2, {10: "F3"})),
    (BASS_ENTRY, "155", (1, {0: "Bb2", 1: "Bb2"})),
    (FIRST_CHORD, "156", (0, {0: "E4"})),
]


def figure(number: str) -> Exercise:
    """One of Fux's solutions."""
    path = next(FUX.glob(f"species*_gap_{number}_*.txt"))
    return parse_exercise(path.read_text())


def repitched(voice: Voice, edits: dict[int, str]) -> Voice:
    """A voice with the pitches at some positions replaced."""
    notes = list(voice.notes)
    for position, name in edits.items():
        notes[position] = replace(notes[position], pitch=parse_pitch(name))
    return replace(voice, notes=tuple(notes))


def broken(exercise: Exercise, index: int, edits: dict[int, str]) -> Exercise:
    """An exercise with one voice repitched."""
    voices = list(exercise.voices)
    voices[index] = repitched(voices[index], edits)
    return replace(exercise, voices=tuple(voices))


def findings(exercise: Exercise, prefix_only: bool = False) -> set[str]:
    """The id and message of every rule broken."""
    return {f"{v.rule} {v.message}" for v in validate(exercise, prefix_only)}


@pytest.mark.parametrize("rule, number, change", BROKEN)
def test_breaking_a_fux_solution_is_reported(
    rule: str, number: str, change: tuple[int, dict[int, str]]
) -> None:
    """The rule is quiet before the change and reports after it."""
    original = figure(number)
    assert rule not in findings(original)
    assert rule in findings(broken(original, *change))


def test_held_note_still_sounding_is_not_a_struck_unison() -> None:
    """X7: in an unfinished exercise the last held note sounds on, still held."""
    original = figure("143")
    voices = tuple(
        replace(v, notes=v.notes[:2]) if v.species > 1 else v for v in original.voices
    )
    unfinished = replace(original, voices=voices)
    assert findings(unfinished, prefix_only=True) == set()
