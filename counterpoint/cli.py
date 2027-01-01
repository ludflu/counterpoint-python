"""Command line: generate, check and play exercises."""

import argparse
import random
import sys
from collections.abc import Sequence
from pathlib import Path

from counterpoint.generate import generate_counterpoint, generate_exercise
from counterpoint.generate_common import NoSolution, Request
from counterpoint.generate_held import generate_held
from counterpoint.generate_moving import Part, generate_moving
from counterpoint.generate_three import Setting, generate_trio, new_cantus
from counterpoint.midi import DEFAULT_TEMPO, INSTRUMENTS, to_midi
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


def _instruments(text: str) -> Sequence[str]:
    """A comma-separated list of known instruments."""
    names = tuple(text.split(","))
    if unknown := [name for name in names if name not in INSTRUMENTS]:
        known = ", ".join(INSTRUMENTS)
        raise argparse.ArgumentTypeError(f"unknown {unknown[0]!r}; use {known}")
    return names


def _add_sound(command: argparse.ArgumentParser) -> None:
    """The playback speed and instrument options."""
    command.add_argument("--tempo", type=_tempo, help=f"default {DEFAULT_TEMPO}")
    command.add_argument(
        "--instruments",
        type=_instruments,
        default=(),
        help="one per voice, top first, such as piano,clarinet,cello",
    )


def _add_playback(command: argparse.ArgumentParser) -> None:
    """The options for hearing what was generated."""
    command.add_argument("--play", action="store_true")
    _add_sound(command)


def _add_texture(command: argparse.ArgumentParser) -> None:
    """How many voices there are, how they move and where they sit."""
    command.add_argument("--species", type=int, choices=(1, 2, 3, 4, 5), default=1)
    command.add_argument("--below", action="store_true")
    command.add_argument("--voices", type=int, choices=(2, 3), default=2)
    command.add_argument("--cantus-at", choices=POSITIONS, help="with 3 voices")
    command.add_argument("--moving", choices=POSITIONS, help="the faster of 3 voices")


def _add_generate_options(command: argparse.ArgumentParser) -> None:
    """The options of the generate command."""
    modes = [mode.name.lower() for mode in Mode]
    command.add_argument("--mode", choices=modes, help="default dorian")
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
    _add_sound(player)
    return parser


def describe(violation: Violation) -> str:
    """One line of a validator report."""
    voices = ", ".join(str(i + 1) for i in violation.voices)
    place = f"measure {violation.measure}, voice {voices}"
    return f"{violation.rule} {place}: {violation.message}"


def _check_options(args: argparse.Namespace) -> None:
    """Refuse options that do not go together."""
    if args.voices == 3 and args.below:
        raise ValueError("3 voices: use --cantus-at, not --below")
    if args.voices == 2 and (args.cantus_at or args.moving):
        raise ValueError("--cantus-at and --moving need --voices 3")
    if args.moving and args.species == 1:
        raise ValueError("--moving needs --species 2 to 5")
    if args.moving and POSITIONS.index(args.moving) == _position(args):
        raise ValueError("the cantus firmus cannot be the moving voice")
    _check_limits(args)
    _check_sound(args)


def _check_sound(args: argparse.Namespace) -> None:
    """Refuse playback options when nothing is played or saved as MIDI."""
    if (args.tempo or args.instruments) and not (args.play or args.midi):
        raise ValueError("--tempo and --instruments need --play or --midi")


def _check_limits(args: argparse.Namespace) -> None:
    """Refuse what the number of voices or a cantus file rules out."""
    if args.cantus and (args.mode or args.length):
        raise ValueError("the --cantus file sets the mode and length")
    if args.instruments and len(args.instruments) != args.voices:
        raise ValueError(f"--instruments needs {args.voices} names, top first")


def _position(args: argparse.Namespace) -> int:
    """Where the cantus firmus sits among three voices."""
    return POSITIONS.index(args.cantus_at or "bottom")


def _mover(args: argparse.Namespace) -> int:
    """The moving voice: as asked, or the highest that is not the cantus."""
    if args.moving:
        return POSITIONS.index(args.moving)
    return 1 if _position(args) == 0 else 0


def _trio(setting: Setting, args: argparse.Namespace, rng: random.Random) -> Exercise:
    """Three voices around a cantus firmus."""
    if args.species == 1:
        return generate_trio(setting, rng)
    make = generate_held if args.species > 3 else generate_moving
    return make(setting, Part(_mover(args), args.species), rng)


def _from_file(args: argparse.Namespace, rng: random.Random) -> Exercise:
    """Write counterpoint to the cantus firmus in a file."""
    given = parse_exercise(args.cantus.read_text())
    if faults := validate_cantus(given.cantus, given.mode):
        raise NoSolution("\n".join(map(describe, faults)))
    if args.voices == 3:
        setting = Setting(given.cantus, given.mode, _position(args))
        return _trio(setting, args, rng)
    request = Request(given.mode, args.below, species=args.species)
    return generate_counterpoint(given.cantus, request, rng)


def _new_trio(
    request: Request, args: argparse.Namespace, rng: random.Random
) -> Exercise:
    """Three voices on a new cantus firmus, retrying barren ones."""
    for _ in range(5):
        cantus = new_cantus(request, _position(args), rng)
        try:
            setting = Setting(cantus, request.mode, _position(args))
            return _trio(setting, args, rng)
        except NoSolution:
            continue
    raise NoSolution("no exercise found")


def _make(args: argparse.Namespace, rng: random.Random) -> Exercise:
    """Generate what was asked for."""
    _check_options(args)
    if args.cantus:
        return _from_file(args, rng)
    mode = Mode[(args.mode or "dorian").upper()]
    request = Request(mode, args.below, args.length, args.species)
    if args.voices == 3:
        return _new_trio(request, args, rng)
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
    tempo = args.tempo or DEFAULT_TEMPO
    if args.midi:
        args.midi.write_bytes(to_midi(exercise, tempo, args.instruments))
    if args.play:
        play(exercise, tempo, args.instruments)


def _check(args: argparse.Namespace) -> int:
    """Run the check command; exit status 1 means violations."""
    faults = validate(parse_exercise(args.file.read_text()))
    print("\n".join(map(describe, faults)) or "valid")
    return 1 if faults else 0


def _play(args: argparse.Namespace) -> int:
    """Run the play command."""
    exercise = parse_exercise(args.file.read_text())
    play(exercise, args.tempo or DEFAULT_TEMPO, args.instruments)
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
