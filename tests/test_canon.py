"""Fux's own solutions must validate, and breaking one must be noticed."""

from dataclasses import replace
from pathlib import Path

import pytest

from counterpoint.model import Exercise, Voice
from counterpoint.pitch import parse_pitch
from counterpoint.textfile import parse_exercise, parse_voice
from counterpoint.validate import style_faults, validate, validate_cantus

FUX = Path(__file__).parent / "fux"

# Fux's own exceptions to the rules, accepted as such.
# Fig. 41 has a raised F that falls to D before it rises to G (M1).
EXCEPTIONS = {"species2_gap_041_g": {"M1"}}
# Three voices: a chromatic step, an eleventh, and a leap into a fifth or octave.
EXCEPTIONS |= {
    "species1_gap_110_f": {"M2", "M3"},
    "species1_gap_111_f": {"M7"},
    "species1_gap_116_a": {"V4"},
    # One voice moving: a neighbour tone, no cadence, a leap, an eleventh.
    "species2_gap_123_d": {"W3"},
    "species2_gap_125_e": {"V9"},
    "species2_gap_126_e": {"V4"},
    "species2_gap_128_f": {"M7"},
    "species3_gap_132_d": {"W3"},
}
# Florid: a quarter-note neighbour tone.
EXCEPTIONS |= {"species5_gap_086b_g": {"L6"}}
# Three voices, fourth and fifth species: a dissonant upbeat, eighths entered by a
# leap, three faults in one, and dotted notes with an opening G# in Phrygian.
EXCEPTIONS |= {
    "species4_gap_141_d": {"X4"},
    "species5_gap_155_d": {"X5"},
    "species5_gap_156_d": {"X3", "X5", "X8"},
    "species5_gap_158_e": {"M1", "X1"},
    "species5_gap_159_e": {"M1", "X1"},
}
SOLUTIONS = sorted(FUX.glob("species*.txt"))


def figure(path: Path) -> str:
    """The figure number in a file name."""
    return path.stem.split("_")[2]


def load(number: str) -> Exercise:
    """A solution by figure number."""
    (path,) = FUX.glob(f"species?_gap_{number}_*.txt")
    return parse_exercise(path.read_text())


def altered(exercise: Exercise, index: int, changes: dict[int, str]) -> Exercise:
    """A copy with some pitches of one voice replaced, counting notes from 0."""
    notes = list(exercise.voices[index].notes)
    for position, name in changes.items():
        notes[position] = replace(notes[position], pitch=parse_pitch(name))
    voices = list(exercise.voices)
    voices[index] = replace(voices[index], notes=tuple(notes))
    return replace(exercise, voices=tuple(voices))


@pytest.mark.parametrize("path", SOLUTIONS, ids=lambda p: p.stem)
def test_fux_solution_validates(path: Path, request: pytest.FixtureRequest) -> None:
    """Every solution is valid, bar the recorded exceptions."""
    if path.stem in EXCEPTIONS:
        request.applymarker(pytest.mark.xfail(reason="recorded exception", strict=True))
    assert validate(parse_exercise(path.read_text())) == ()


@pytest.mark.parametrize("stem", EXCEPTIONS)
def test_exceptions_are_exactly_as_recorded(stem: str) -> None:
    """An excepted solution breaks the listed rules and no others."""
    exercise = parse_exercise((FUX / f"{stem}.txt").read_text())
    assert {v.rule for v in validate(exercise)} == EXCEPTIONS[stem]


@pytest.mark.parametrize("path", SOLUTIONS, ids=lambda p: p.stem)
def test_fux_cantus_firmus_validates(path: Path) -> None:
    """Every cantus firmus Fux uses is valid."""
    exercise = parse_exercise(path.read_text())
    assert validate_cantus(exercise.cantus, exercise.mode) == ()


# (rule, figure, (voice counted from the top, {note position: new pitch}))
BROKEN = [
    ("M1", "005", (0, {5: "C#5"})),
    ("M1", "011", (0, {3: "G#4"})),
    ("M2", "005", (0, {5: "F5"})),
    ("M2", "013", (0, {3: "B4"})),
    ("M3", "005", (0, {5: "Bb4"})),
    ("M7", "005", (0, {0: "A3"})),
    ("M7", "011", (0, {2: "F3"})),
    ("C2", "005", (0, {1: "B4"})),
    ("C2", "022", (0, {2: "A4"})),
    ("C3", "005", (0, {0: "F4"})),
    ("C3", "022", (0, {0: "C5"})),
    ("C4", "005", (0, {9: "C5"})),
    ("C4", "011", (0, {8: "C5"})),
    ("C5", "005", (0, {1: "C5", 2: "B4"})),
    ("C6", "005", (0, {3: "D4"})),
    ("C9", "005", (0, {3: "F4", 5: "A4"})),
    ("M1", "033", (0, {1: "C#5"})),
    ("M2", "033", (0, {1: "B5"})),
    ("M3", "033", (0, {4: "Bb4"})),
    ("M7", "033", (0, {1: "E6"})),
    ("C3", "033", (0, {0: "F4"})),
    ("C4", "033", (0, {19: "C5"})),
    ("C5", "033", (0, {3: "D5", 4: "B4"})),
    ("S3", "033", (0, {2: "E4"})),
    ("S3", "036", (0, {1: "D5"})),
    ("S4", "033", (0, {1: "E5"})),
    ("S4", "038", (0, {2: "C4"})),
    ("S8", "033", (0, {2: "F4"})),
    ("S9", "033", (0, {1: "A4"})),
    ("S9", "040", (0, {1: "G4"})),
    ("M1", "055", (0, {1: "C#4"})),
    ("C3", "055", (0, {0: "F4"})),
    ("C4", "055", (0, {39: "C5"})),
    ("C5", "055", (0, {4: "C5"})),
    ("T3", "055", (0, {4: "G4"})),
    ("T4", "055", (0, {1: "E4", 2: "D4"})),  # a neighbour tone
    ("T4", "055", (0, {11: "A4"})),  # a cambiata that does not step back
    ("T8", "055", (0, {4: "F4"})),
    ("T9", "055", (0, {1: "D4"})),
    # Three voices: Fig. 101, cantus firmus on top.
    ("M1", "101", (1, {3: "F#3"})),
    ("V1", "101", (1, {1: "G3"})),
    ("V2", "101", (1, {1: "E4"})),
    ("V3", "101", (2, {1: "F3", 2: "E3"})),
    ("V4", "101", (1, {1: "C5"})),
    ("V5", "101", (1, {1: "D3"})),
    ("V6", "101", (2, {0: "F3"})),
    ("V7", "101", (1, {0: "B3"})),
    ("V8", "101", (1, {10: "F4"})),
    ("V9", "101", (1, {9: "A3"})),
    # One voice moving: Fig. 121, cantus firmus on top.
    ("W2", "121", (1, {1: "G3"})),
    ("W2", "121", (1, {18: "E4"})),  # a suspension that does not step down
    ("W3", "121", (1, {2: "E3"})),
    ("W6", "121", (1, {3: "C3"})),
    ("W7", "121", (1, {1: "F3"})),
    # Fourth species. A tied pair is changed together.
    ("F2", "073", (0, {2: "E5", 3: "E5"})),
    ("F3", "073", (0, {4: "E5", 5: "E5"})),
    ("F4", "073", (0, {9: "E4"})),
    ("F7", "073", (0, {0: "F4", 1: "F4"})),
    ("F8", "073", (0, {8: "A4"})),
    # Florid. A tied pair is changed together.
    ("L4", "082", (0, {5: "F4"})),
    ("L5", "082", (0, {29: "E5"})),
    ("L6", "082", (0, {3: "G4"})),
    ("L7", "082", (0, {22: "A4"})),
    ("L8", "082", (0, {11: "E4", 12: "E4"})),
    ("L10", "082", (0, {0: "F4", 1: "F4"})),
    ("L11", "082", (0, {3: "D4"})),
    # Three voices, fourth species and florid.
    ("X3", "143", (1, {2: "F4", 3: "F4"})),
    ("X4", "143", (1, {2: "E4", 3: "E4"})),
    ("X8", "143", (1, {2: "C4", 3: "C4"})),
    ("X2", "154", (0, {5: "D5"})),
    ("X5", "154", (0, {2: "C4"})),
    ("X7", "154", (0, {5: "C4"})),
    ("CF2", "005", (1, {0: "E4"})),
    ("CF3", "005", (1, {9: "C4"})),
    ("CF4", "005", (1, {2: "F4"})),
    ("CF5", "005", (1, {2: "A4"})),
]


@pytest.mark.parametrize("rule, number, change", BROKEN)
def test_broken_solution_fails(
    rule: str, number: str, change: tuple[int, dict[int, str]]
) -> None:
    """A valid solution, altered, reports the rule the alteration breaks."""
    original = load(number)
    assert validate(original) == ()
    found = validate(altered(original, *change))
    assert rule in {v.rule for v in found}


@pytest.mark.parametrize("keep", [slice(0, -1), slice(1, None)])
def test_dropping_a_note_breaks_c1(keep: slice) -> None:
    """C1."""
    original = load("005")
    short = Voice(original.voices[0].notes[keep])
    found = validate(replace(original, voices=(short, original.cantus)))
    assert "C1" in {v.rule for v in found}


def test_truncated_cantus_breaks_cf1() -> None:
    """CF1."""
    original = load("005")
    short = Voice(original.cantus.notes[-4:])
    assert "CF1" in {v.rule for v in validate_cantus(short, original.mode)}


def test_every_rule_has_a_breaking_case() -> None:
    """No rule goes untested. C1, S1, T1, F1, L1, L3, X1 and CF1 are tested apart."""
    rules = {"M1", "M2", "M3", "M7", "C2", "C3", "C4", "C5", "C6", "C9"}
    rules |= {"CF2", "CF3", "CF4", "CF5", "S3", "S4", "S8", "S9"}
    rules |= {"T3", "T4", "T8", "T9"}
    rules |= {f"V{i}" for i in range(1, 10)}
    rules |= {"W2", "W3", "W6", "W7"}
    rules |= {"F2", "F3", "F4", "F7", "F8"}
    rules |= {"L4", "L5", "L6", "L7", "L8", "L10", "L11"}
    rules |= {"X2", "X3", "X4", "X5", "X7", "X8"}
    assert rules == {rule for rule, *_ in BROKEN}


@pytest.mark.parametrize(
    "rest, keep",
    [("R:h", slice(0, -1)), ("R:h", slice(1, None)), ("R:w", slice(None))],
)
def test_wrong_second_species_rhythm_breaks_s1(rest: str, keep: slice) -> None:
    """S1 and S2: a missing note, or a rest of the wrong length."""
    original = load("036")
    part = replace(original.voices[0], notes=original.voices[0].notes[keep])
    part = replace(part, rest=parse_voice(f"{rest} C4:w").rest)
    found = validate(replace(original, voices=(part, original.cantus)))
    assert "S1" in {v.rule for v in found}


@pytest.mark.parametrize(
    "changes, dropped", [({1: "B4"}, 0), ({}, 1)], ids=["tie", "no rest"]
)
def test_wrong_fourth_species_rhythm_breaks_f1(changes: dict, dropped: int) -> None:
    """F1: a tie joining two pitches, or a missing opening note."""
    original = altered(load("073"), 0, changes)
    part = replace(original.voices[0], notes=original.voices[0].notes[dropped:])
    found = validate(replace(original, voices=(part, original.cantus)))
    assert "F1" in {v.rule for v in found}


@pytest.mark.parametrize(
    "rule, opening",
    [
        ("L1", "R:h A4:h~ A4:h D4:h~ D4:w"),
        ("L1", "R:q A4:q A4:h~ A4:h D4:h"),
        ("L1", "R:h A4:h~ A4:e B4:e A4:q D4:h"),
        ("L3", "R:h A4:h~ A4:q D4:q~ D4:h"),
        ("L3", "R:h A4:h~ B4:h D4:h"),
    ],
    ids=["whole", "rest", "eighths on beat 1", "tied quarter", "two pitches"],
)
def test_wrong_florid_rhythm(rule: str, opening: str) -> None:
    """L1, L2 and L3."""
    voices = f"counterpoint: {opening} D5:w\ncantus: D4:w E4:w D4:w"
    text = f"mode: dorian\nspecies: 5\n{voices}"
    assert rule in {v.rule for v in validate(parse_exercise(text))}


# Former rules, now preferences: (id, {note position: new pitch}) on figure 5.
AVOIDED = [
    ("M4", {1: "E5", 2: "F5"}),
    ("M5", {0: "D4", 1: "F4", 2: "A4", 3: "D5"}),
    ("M6", {1: "F4", 2: "G4", 5: "A4"}),
    ("C7", {0: "B5"}),
    ("C8", {4: "E4"}),
    ("P6", {2: "A4", 3: "A4"}),
]


@pytest.mark.parametrize("preference, changes", AVOIDED)
def test_preference_is_noticed_but_never_invalidates(
    preference: str, changes: dict[int, str]
) -> None:
    """The generator sees it; the validator does not report it."""
    changed = altered(load("005"), 0, changes)
    assert preference in {v.rule for v in style_faults(changed)}
    assert preference not in {v.rule for v in validate(changed)}


def test_parallels_are_only_a_preference_in_second_species() -> None:
    """Four parallels on downbeats are avoided, not forbidden."""
    changed = altered(load("033"), 0, {10: "A4", 14: "B4"})
    assert "C9" in {v.rule for v in style_faults(changed)}
    assert "C9" not in {v.rule for v in validate(changed)}


@pytest.mark.parametrize("keep", [slice(0, -1), slice(2, None)])
def test_wrong_third_species_rhythm_breaks_t1(keep: slice) -> None:
    """T1: notes missing from the end or the start."""
    original = load("055")
    part = replace(original.voices[0], notes=original.voices[0].notes[keep])
    found = validate(replace(original, voices=(part, original.cantus)))
    assert "T1" in {v.rule for v in found}


def test_third_species_may_open_with_a_quarter_rest() -> None:
    """T2."""
    original = load("055")
    notes = original.voices[0].notes
    part = replace(original.voices[0], notes=notes[1:], rest=notes[0].duration)
    changed = replace(original, voices=(part, original.cantus))
    assert "T1" not in {v.rule for v in validate(changed)}


@pytest.mark.parametrize("keep", [slice(0, -1), slice(1, None)])
def test_wrong_rhythm_among_three_breaks_w1(keep: slice) -> None:
    """W1: notes missing from the moving voice."""
    original = load("121")
    part = replace(original.voices[1], notes=original.voices[1].notes[keep])
    voices = (original.voices[0], part, original.voices[2])
    assert "W1" in {v.rule for v in validate(replace(original, voices=voices))}


def test_a_tie_is_only_allowed_into_the_penultimate_measure() -> None:
    """W4: Fux's suspension moved to the opening is refused."""
    original = load("121")
    notes = list(original.voices[1].notes)
    notes[1] = replace(notes[1], tied=True)
    part = replace(original.voices[1], notes=tuple(notes))
    voices = (original.voices[0], part, original.voices[2])
    assert "W1" in {v.rule for v in validate(replace(original, voices=voices))}
