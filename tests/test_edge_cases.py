"""Faults an adversarial review found the validator getting wrong."""

from pathlib import Path

import pytest

from counterpoint.cli import main
from counterpoint.midi import to_midi
from counterpoint.pitch import parse_pitch
from counterpoint.textfile import parse_exercise
from counterpoint.validate import validate, validate_cantus

FUX = Path(__file__).parent / "fux"
CANTUS = "D4:w F4:w E4:w D4:w G4:w F4:w A4:w G4:w F4:w E4:w D4:w"


def rules(text: str) -> set[str]:
    """The ids of the rules an exercise breaks."""
    return {v.rule for v in validate(parse_exercise(text))}


def figure(name: str, old: str, new: str) -> str:
    """One of Fux's solutions with some of its text replaced."""
    text = next(FUX.glob(f"species*_gap_{name}_*.txt")).read_text()
    assert old in text
    return text.replace(old, new, 1)


@pytest.mark.parametrize(
    "cantus",
    [
        f"R:w {CANTUS}",
        f"R:e {CANTUS}",
        CANTUS.replace("D4:w", "D4:h~ D4:h", 1),
    ],
)
def test_cantus_must_be_untied_whole_notes_with_no_rest(cantus: str) -> None:
    """CF1 judges the cantus as written, not as it sounds."""
    exercise = parse_exercise(f"mode: dorian\ncantus: {cantus}")
    assert [v.rule for v in validate(exercise)] == ["CF1"]
    assert validate_cantus(exercise.cantus, exercise.mode)


@pytest.mark.parametrize("name", ["154", "146"])
def test_resting_cantus_under_counterpoint_does_not_crash(name: str) -> None:
    """The harmony cannot be judged, so only the cantus is reported."""
    assert rules(figure(name, "cantus: ", "cantus: R:w ")) == {"CF1"}


def test_dissonant_first_note_after_a_rest_is_reported() -> None:
    """It neither passes nor begins a cambiata."""
    text = figure("130", "A4:q D4:q F4:q G4:q", "R:q C5:q F4:q G4:q")
    assert "W3" in rules(text)


@pytest.mark.parametrize("swapped", [False, True])
def test_cadence_is_judged_by_the_sounding_voices(swapped: bool) -> None:
    """A 3rd closing to a unison is a cadence even when the voices cross."""
    counterpoint = "D4 A4 C5 B4 B3 D4 C4 E4 A4 C#4 D4".replace(" ", ":w ") + ":w"
    lines = [f"counterpoint: {counterpoint}", f"cantus: {CANTUS}"]
    text = "\n".join(["mode: dorian", *(lines[::-1] if swapped else lines)])
    assert "C4" not in rules(text)


def test_bad_rhythm_does_not_hide_melodic_faults_in_three_voices() -> None:
    """Lines are judged even when the voices cannot be lined up."""
    one_note = "mode: dorian\ncounterpoint: A4:w\ncounterpoint: F4:w\n"
    found = rules(one_note + f"cantus: C#4:w F5:w {CANTUS[10:]}")
    assert {"C1", "CF2", "M2"} <= found


def test_bottom_voice_entering_after_a_rest_begins_on_the_final() -> None:
    """V6 judges the first note sounded, not only the first chord."""
    assert "V6" in rules(figure("129", "R:h F3:h", "R:h A2:h"))


def test_upper_voices_may_not_leap_into_a_clash_off_the_beat() -> None:
    """W3: a 2nd against the other upper voice must pass like any dissonance."""
    text = f"""mode: dorian
species: 2 1
counterpoint: R:h F4:h A4:h B4:h C5:h A4:h B4:h E4:h B4:h C5:h D5:h F5:h C5:h \
D5:h E5:h C5:h A4:h D5:h~ D5:h C#5:h D5:w
cantus: {CANTUS}
counterpoint: D3:w D3:w C3:w G3:w E3:w D3:w F3:w C4:w D4:w A3:w D3:w"""
    assert rules(text) == {"W3"}


def test_middle_voice_entering_after_a_rest_makes_a_proper_first_chord() -> None:
    """V7 judges the chord a resting voice enters, not only the opening one."""
    assert "V7" in rules(figure("143", "A3:h~ A3:h", "B3:h~ B3:h"))


@pytest.mark.parametrize("text", ["D10", "C-1", "Bb-2", "F#12"])
def test_any_octave_that_is_written_can_be_read(text: str) -> None:
    """Text the program writes must be readable by it."""
    assert str(parse_pitch(text)) == text


def test_midi_refuses_a_note_it_cannot_sound() -> None:
    """A clear message, not one about bytes."""
    exercise = parse_exercise(f"mode: dorian\ncantus: {CANTUS.replace('4', '10')}")
    with pytest.raises(ValueError, match="D10 is outside"):
        to_midi(exercise)


@pytest.mark.parametrize("option", [["--mode", "lydian"], ["--length", "14"]])
def test_options_a_cantus_file_decides_are_refused(
    option: list[str], capsys: pytest.CaptureFixture
) -> None:
    """They used to be ignored in silence."""
    assert main(["generate", "--cantus", "unread.txt", *option]) == 2
    assert "--cantus" in capsys.readouterr().err


def test_moving_message_names_every_species_allowed(
    capsys: pytest.CaptureFixture,
) -> None:
    """Species 4 and 5 may move too."""
    assert main(["generate", "--voices", "3", "--moving", "top"]) == 2
    assert "2 to 5" in capsys.readouterr().err


@pytest.mark.parametrize("option", [["--tempo", "90"], ["--instruments", "oboe,cello"]])
def test_sound_options_without_any_sound_are_refused(
    option: list[str], capsys: pytest.CaptureFixture
) -> None:
    """They used to be ignored in silence."""
    assert main(["generate", "--seed", "1", *option]) == 2
    assert "--play or --midi" in capsys.readouterr().err
