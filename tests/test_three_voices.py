"""Chord checks, generation and options for three voices."""

from pathlib import Path
from random import Random

import pytest

from counterpoint.cli import main
from counterpoint.generate import Request
from counterpoint.generate_three import generate_exercise
from counterpoint.model import Mode
from counterpoint.pitch import parse_pitch
from counterpoint.rules.three_voices import (
    bad_first_chord,
    bad_last_chord,
    off_final,
    upper_clash,
)
from counterpoint.textfile import parse_exercise
from counterpoint.validate import style_faults, validate


def chord(names: str):
    """Pitches from a space-separated list."""
    return tuple(map(parse_pitch, names.split()))


@pytest.mark.parametrize(
    "names, clash",
    [
        ("E4 D4 C3", True),
        ("B4 C4 E3", True),
        ("C#4 C4 A3", True),
        ("A4 E4 C3", False),
        ("B4 F4 D3", False),
        ("C5 C4 C3", False),
    ],
)
def test_upper_clash(names: str, clash: bool) -> None:
    """2nds, 7ths and altered unisons above the bass."""
    assert upper_clash(chord(names)) is clash


def test_end_chords() -> None:
    """A minor 3rd may open but not close."""
    minor, major = chord("A4 F4 D3"), chord("A4 F#4 D3")
    assert not bad_first_chord(minor)
    assert bad_last_chord(minor)
    assert not bad_last_chord(major)
    assert off_final(chord("A4 D4 F3"), Mode.DORIAN)


@pytest.mark.parametrize("position", [0, 1, 2])
@pytest.mark.parametrize("mode", Mode)
def test_generated_trio_is_valid_and_smooth(mode: Mode, position: int) -> None:
    """Every mode works with the cantus firmus in every position."""
    made = generate_exercise(Request(mode), position, Random(1))
    assert made.cantus_index == position
    assert validate(made) == ()
    assert style_faults(made) == ()


def test_crossing_is_avoided_but_allowed() -> None:
    """C8 is a preference among three voices too."""
    text = (Path(__file__).parent / "fux" / "species1_gap_113_g.txt").read_text()
    exercise = parse_exercise(text)
    assert "C8" in {v.rule for v in style_faults(exercise)}
    assert "C8" not in {v.rule for v in validate(exercise)}


@pytest.mark.parametrize(
    "body",
    [
        "species: 2\ncounterpoint: D5:w\ncounterpoint: A4:w\ncantus: D4:w",
        "counterpoint: D5:w\ncounterpoint: A4:w\ncounterpoint: F4:w\ncantus: D4:w",
    ],
)
def test_unsupported_combinations_raise(body: str) -> None:
    """Moving voices or a fourth voice are refused."""
    with pytest.raises(ValueError):
        validate(parse_exercise(f"mode: dorian\n{body}"))


def test_generate_three_voices_from_a_file(tmp_path: Path) -> None:
    """A supplied cantus firmus can go in the middle."""
    cantus, out = tmp_path / "cf.txt", tmp_path / "out.txt"
    cantus.write_text(
        "mode: dorian\ncantus: D4:w F4:w E4:w D4:w G4:w F4:w A4:w G4:w F4:w E4:w D4:w"
    )
    args = ["generate", "--voices", "3", "--cantus-at", "middle", "--seed", "1"]
    assert main([*args, "--cantus", str(cantus), "--out", str(out)]) == 0
    assert parse_exercise(out.read_text()).cantus_index == 1
    assert main(["check", str(out)]) == 0


@pytest.mark.parametrize(
    "options",
    [
        ["--voices", "3", "--below"],
        ["--voices", "3", "--species", "2"],
        ["--cantus-at", "top"],
    ],
)
def test_conflicting_options(options: list[str]) -> None:
    """Options that do not go together are refused."""
    assert main(["generate", *options]) == 2
