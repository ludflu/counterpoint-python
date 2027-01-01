"""Command line: generate, check and play exercises."""

import argparse
import random
import sys
from pathlib import Path

from counterpoint.generate import (
    NoSolution,
    Request,
    generate_counterpoint,
    generate_exercise,
)
from counterpoint.generate_three import Setting, generate_trio
from counterpoint.generate_three import generate_exercise as generate_three
from counterpoint.midi import DEFAULT_TEMPO, to_midi
from counterpoint.model import Exercise, Mode, Violation
from counterpoint.play import play
from counterpoint.textfile import format_exercise, parse_exercise
from counterpoint.validate import validate, validate_cantus

POSITIONS = ("top", "middle", "bottom")


def _tempo(text: str) -> int:
    """Beats per minute, within a playable range."""
    value = int(text)
    if not 20 <= value <= 400:
        raise argparse.ArgumentTypeError("tempo must be from 20 to 400")
    return value


def _add_tempo(command: argparse.ArgumentParser) -> None:
    """The playback speed option."""
    command.add_argument("--tempo", type=_tempo, default=DEFAULT_TEMPO)


def _add_playback(command: argparse.ArgumentParser) -> None:
    """The options for hearing what was generated."""
    command.add_argument("--play", action="store_true")
    _add_tempo(command)


def _add_texture(command: argparse.ArgumentParser) -> None:
    """How many voices there are, how they move and where they sit."""
    command.add_argument("--species", type=int, choices=(1, 2, 3), default=1)
    command.add_argument("--below", action="store_true")
    command.add_argument("--voices", type=int, choices=(2, 3), default=2)
    command.add_argument("--cantus-at", choices=POSITIONS, help="with 3 voices")


def _add_generate_options(command: argparse.ArgumentParser) -> None:
    """The options of the generate command."""
    modes = [mode.name.lower() for mode in Mode]
    command.add_argument("--mode", choices=modes, default="dorian")
    _add_texture(command)
    command.add_argument("--length", type=int, choices=range(8, 15))
    command.add_argument("--seed", type=int)
    command.add_argument("--cantus", type=Path, help="file with a cantus firmus")
    command.add_argument("--out", type=Path, help="save the exercise as text")
    command.add_argument("--midi", type=Path, help="save a MIDI file")
    _add_playback(command)


def build_parser() -> argparse.ArgumentParser:
    """The argument parser."""
    parser = argparse.ArgumentParser(prog="counterpoint")
    commands = parser.add_subparsers(dest="command", required=True)
    _add_generate_options(commands.add_parser("generate"))
    commands.add_parser("check").add_argument("file", type=Path)
    player = commands.add_parser("play")
    player.add_argument("file", type=Path)
    _add_tempo(player)
    return parser


def describe(violation: Violation) -> str:
    """One line of a validator report."""
    voices = ", ".join(str(i + 1) for i in violation.voices)
    place = f"measure {violation.measure}, voice {voices}"
    return f"{violation.rule} {place}: {violation.message}"


def _check_options(args: argparse.Namespace) -> None:
    """Refuse options that do not go together."""
    if args.voices == 3 and (args.species != 1 or args.below):
        raise ValueError("3 voices: first species only, and use --cantus-at")
    if args.voices == 2 and args.cantus_at:
        raise ValueError("--cantus-at needs --voices 3")


def _position(args: argparse.Namespace) -> int:
    """Where the cantus firmus sits among three voices."""
    return POSITIONS.index(args.cantus_at or "bottom")


def _from_file(args: argparse.Namespace, rng: random.Random) -> Exercise:
    """Write counterpoint to the cantus firmus in a file."""
    given = parse_exercise(args.cantus.read_text())
    if faults := validate_cantus(given.cantus, given.mode):
        raise NoSolution("\n".join(map(describe, faults)))
    if args.voices == 3:
        setting = Setting(given.cantus, given.mode, _position(args))
        return generate_trio(setting, rng)
    request = Request(given.mode, args.below, species=args.species)
    return generate_counterpoint(given.cantus, request, rng)


def _make(args: argparse.Namespace, rng: random.Random) -> Exercise:
    """Generate what was asked for."""
    _check_options(args)
    if args.cantus:
        return _from_file(args, rng)
    mode = Mode[args.mode.upper()]
    request = Request(mode, args.below, args.length, args.species)
    if args.voices == 3:
        return generate_three(request, _position(args), rng)
    return generate_exercise(request, rng)


def _generate(args: argparse.Namespace) -> int:
    """Run the generate command."""
    seed = args.seed if args.seed is not None else random.randrange(1_000_000)
    made = _make(args, random.Random(seed))
    print(f"# seed {seed}\n{format_exercise(made)}", end="")
    _deliver(made, args)
    return 0


def _deliver(exercise: Exercise, args: argparse.Namespace) -> None:
    """Save and play as asked."""
    if args.out:
        args.out.write_text(format_exercise(exercise))
    if args.midi:
        args.midi.write_bytes(to_midi(exercise, args.tempo))
    if args.play:
        play(exercise, args.tempo)


def _check(args: argparse.Namespace) -> int:
    """Run the check command; exit status 1 means violations."""
    faults = validate(parse_exercise(args.file.read_text()))
    print("\n".join(map(describe, faults)) or "valid")
    return 1 if faults else 0


def _play(args: argparse.Namespace) -> int:
    """Run the play command."""
    play(parse_exercise(args.file.read_text()), args.tempo)
    return 0


def main(argv: list[str] | None = None) -> int:
    """Entry point."""
    args = build_parser().parse_args(argv)
    run = {"generate": _generate, "check": _check, "play": _play}[args.command]
    try:
        return run(args)
    except (NoSolution, ValueError, OSError, RuntimeError) as error:
        print(error, file=sys.stderr)
        return 2
