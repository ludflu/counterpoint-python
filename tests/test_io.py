"""Text, MIDI and command line behaviour."""

from pathlib import Path

import pytest
from helpers import exercise

from counterpoint.cli import main
from counterpoint.midi import to_midi
from counterpoint.pitch import parse_pitch
from counterpoint.textfile import format_exercise, parse_exercise, parse_note


def test_text_round_trip() -> None:
    """Writing then reading returns the same exercise."""
    assert parse_exercise(format_exercise(exercise())) == exercise()


def test_pitch_numbers() -> None:
    """Spellings keep their letter and sound."""
    assert parse_pitch("C4").midi == 60
    assert parse_pitch("C#4").midi == parse_pitch("Db4").midi
    assert parse_pitch("C#4") != parse_pitch("Db4")


@pytest.mark.parametrize("token", ["H4:w", "C:w", "C4", "C4:x"])
def test_bad_notes_are_rejected(token: str) -> None:
    """Malformed input raises."""
    with pytest.raises(ValueError):
        parse_note(token)


def test_midi_ties_join_notes() -> None:
    """A tied pair sounds once."""
    tied = parse_exercise("mode: dorian\ncantus: D4:h~ D4:h")
    assert to_midi(tied).count(bytes([0x90, 62, 80])) == 1


def test_check_exit_status(tmp_path: Path) -> None:
    """0 for valid, 1 for violations, 2 for unreadable input."""
    path = tmp_path / "e.txt"
    path.write_text(format_exercise(exercise()))
    assert main(["check", str(path)]) == 0
    path.write_text(format_exercise(exercise("A4 " * 11)))
    assert main(["check", str(path)]) == 1
    path.write_text("nonsense")
    assert main(["check", str(path)]) == 2


def test_generate_from_saved_cantus(tmp_path: Path) -> None:
    """The generate command writes files and accepts a supplied cantus firmus."""
    out, midi = tmp_path / "out.txt", tmp_path / "out.mid"
    cantus = tmp_path / "cf.txt"
    cantus.write_text(
        "mode: dorian\ncantus: " + format_exercise(exercise()).split("cantus: ")[1]
    )
    args = ["generate", "--cantus", str(cantus), "--seed", "3"]
    assert main([*args, "--out", str(out), "--midi", str(midi)]) == 0
    assert main(["check", str(out)]) == 0
    assert midi.read_bytes().startswith(b"MThd")


def test_generate_rejects_bad_cantus(tmp_path: Path) -> None:
    """A supplied cantus firmus must itself be valid."""
    path = tmp_path / "cf.txt"
    path.write_text("mode: dorian\ncantus: D4:w D4:w")
    assert main(["generate", "--cantus", str(path)]) == 2


def test_midi_plays_whole_notes_as_quarters_on_piano() -> None:
    """One whole note lasts 480 ticks and uses program 0."""
    data = to_midi(parse_exercise("mode: dorian\ncantus: D4:w"))
    assert bytes([0xC0, 0]) in data
    assert b"\x83\x60" + bytes([0x80, 62, 0]) in data


def test_midi_gives_each_voice_its_instrument() -> None:
    """Instruments are named top first, one per channel."""
    two = parse_exercise("mode: dorian\ncounterpoint: A4:w\ncantus: D4:w")
    data = to_midi(two, instruments=("flute", "cello"))
    assert bytes([0xC0, 73]) in data
    assert bytes([0xC1, 42]) in data


def test_midi_evens_out_the_instruments() -> None:
    """A clarinet is turned down so that it does not drown the piano."""
    two = parse_exercise("mode: dorian\ncounterpoint: A4:w\ncantus: D4:w")
    data = to_midi(two, instruments=("piano", "clarinet"))
    assert bytes([0xB0, 7, 127]) in data
    assert bytes([0xB1, 7, 74]) in data


def test_instruments_must_match_the_voices(tmp_path: Path) -> None:
    """One name per voice, and only known names."""
    path = tmp_path / "e.txt"
    path.write_text(format_exercise(exercise()))
    assert main(["play", str(path), "--instruments", "piano"]) == 2
    assert main(["generate", "--instruments", "piano,organ,cello"]) == 2
    with pytest.raises(SystemExit):
        main(["generate", "--instruments", "kazoo,piano"])


def test_second_species_text_and_midi() -> None:
    """A rest delays the first note, and the text round-trips."""
    text = "mode: dorian\nspecies: 2\ncounterpoint: R:h A4:h D5:w\ncantus: D4:w D4:w"
    parsed = parse_exercise(text)
    assert parse_exercise(format_exercise(parsed)) == parsed
    assert parsed.voices[0].onsets == (0.5, 1)
    assert b"\x81\x70" + bytes([0x90, 69, 80]) in to_midi(parsed)


@pytest.mark.parametrize("line", ["species: 6", "counterpoint: R:x A4:h"])
def test_bad_species_or_rest_is_rejected(line: str) -> None:
    """Unsupported input raises."""
    with pytest.raises(ValueError):
        parse_exercise(f"mode: dorian\ncantus: D4:w\n{line}")


def test_third_species_plays_at_half_speed_and_tempo_is_settable() -> None:
    """Third species stretches each written note; tempo goes in the file."""
    text = "mode: dorian\nspecies: 3\ncounterpoint: D5:w\ncantus: D4:w"
    data = to_midi(parse_exercise(text), tempo=60)
    assert b"\x87\x40" + bytes([0x80, 74, 0]) in data  # 960 ticks
    assert b"\xff\x51\x03" + (1_000_000).to_bytes(3, "big") in data


def test_silly_tempo_is_rejected() -> None:
    """The command line refuses an unplayable speed."""
    with pytest.raises(SystemExit):
        main(["play", "x", "--tempo", "0"])
