"""Chord checks, generation and options for three voices."""

from collections.abc import Sequence
from pathlib import Path
from random import Random

import pytest

from counterpoint.cli import main
from counterpoint.generate_common import Request
from counterpoint.generate_held import generate_held
from counterpoint.generate_moving import Part, generate_moving, resolution_taken
from counterpoint.generate_three import Setting, generate_exercise, new_cantus
from counterpoint.model import Mode
from counterpoint.pitch import Pitch, parse_pitch
from counterpoint.rules.three_voices import (
    bad_first_chord,
    bad_last_chord,
    off_final,
    upper_clash,
)
from counterpoint.textfile import format_exercise, parse_exercise
from counterpoint.validate import style_faults, validate


def chord(names: str) -> Sequence[Pitch]:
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
        "--voices 3 --below",
        "--moving top",
        "--cantus-at top",
        "--voices 3 --moving top",
        "--voices 3 --species 2 --moving bottom",
    ],
)
def test_conflicting_options(options: str) -> None:
    """Options that do not go together are refused."""
    assert main(["generate", *options.split()]) == 2


@pytest.mark.parametrize("species", [2, 3])
@pytest.mark.parametrize("position", [0, 1, 2])
def test_generated_moving_voice_is_valid(species: int, position: int) -> None:
    """One voice moves, with the cantus firmus in every position."""
    rng = Random(1)
    request = Request(Mode.DORIAN, species=species)
    cantus = new_cantus(request, position, rng)
    mover = 1 if position == 0 else 0
    setting = Setting(cantus, Mode.DORIAN, position)
    made = generate_moving(setting, Part(mover, species), rng)
    assert (validate(made), style_faults(made)) == ((), ())
    assert made.voices[mover].species == species
    assert parse_exercise(format_exercise(made)) == made


def test_second_species_uses_a_suspension() -> None:
    """The generator writes W4's held dissonance where it can."""
    rng = Random(2)
    request = Request(Mode.DORIAN, species=2)
    setting = Setting(new_cantus(request, 2, rng), Mode.DORIAN, 2)
    made = generate_moving(setting, Part(0, 2), rng)
    assert any(note.tied for note in made.voices[0].notes)
    assert validate(made) == ()


@pytest.mark.parametrize(
    ("chord", "taken"),
    [
        ("C#5 C#5 E4", True),
        ("C#5 C#4 E3", True),
        ("C#5 A4 E4", False),
        ("D5 F4 D3", False),
        ("D4 F4 D3", False),
        ("D5 D4 G3", True),
    ],
)
def test_resolution_taken(chord: str, taken: bool) -> None:
    """The top voice's resolution may be doubled only by the bass, octaves below."""
    pitches = tuple(parse_pitch(name) for name in chord.split())
    assert resolution_taken(pitches, 0) is taken


@pytest.mark.parametrize("species", [4, 5])
@pytest.mark.parametrize("position", [0, 1, 2])
def test_generated_held_voice_is_valid(species: int, position: int) -> None:
    """A fourth species or florid voice, with the cantus firmus anywhere."""
    rng = Random(1)
    request = Request(Mode.DORIAN, species=species)
    cantus = new_cantus(request, position, rng)
    mover, setting = int(position == 0), Setting(cantus, Mode.DORIAN, position)
    made = generate_held(setting, Part(mover, species), rng)
    assert (validate(made), style_faults(made)) == ((), ())
    assert made.voices[mover].species == species
    assert any(note.tied for note in made.voices[mover].notes)
    assert parse_exercise(format_exercise(made)) == made


def test_wrong_rhythm_among_three_breaks_x1() -> None:
    """X1: a fourth species voice without its rest."""
    text = "mode: dorian\nspecies: 4 1\ncounterpoint: A4:h A4:h D5:w\n"
    text += "counterpoint: F4:w F4:w\ncantus: D4:w D4:w"
    assert "X1" in {v.rule for v in validate(parse_exercise(text))}
