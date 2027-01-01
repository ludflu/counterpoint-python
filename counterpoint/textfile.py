"""The text format.

A mode line, an optional species line, then one line per voice from top to bottom.
"""

from fractions import Fraction

from counterpoint.model import Exercise, Mode, Note, Voice
from counterpoint.pitch import parse_pitch

DURATIONS = {"w": Fraction(1), "h": Fraction(1, 2), "q": Fraction(1, 4)}
DURATIONS["e"] = Fraction(1, 8)
NAMES = {value: name for name, value in DURATIONS.items()}


def parse_note(token: str) -> Note:
    """Read a note such as D4:w, with a trailing ~ for a tie."""
    pitch, _, value = token.rstrip("~").partition(":")
    if value not in DURATIONS:
        raise ValueError(f"not a note: {token!r}")
    return Note(parse_pitch(pitch), DURATIONS[value], token.endswith("~"))


def format_note(note: Note) -> str:
    """Write a note in the text format."""
    return f"{note.pitch}:{NAMES[note.duration]}{'~' if note.tied else ''}"


def _fields(text: str) -> list[tuple[str, str]]:
    """The name and value of each line that is not blank or a comment."""
    lines = [line.strip() for line in text.splitlines()]
    lines = [line for line in lines if line and not line.startswith("#")]
    return [
        (name.strip().lower(), value.strip())
        for name, _, value in (line.partition(":") for line in lines)
    ]


def _mode(fields: list[tuple[str, str]]) -> Mode:
    """The mode named in the file."""
    names = [value.upper() for name, value in fields if name == "mode"]
    if len(names) != 1 or names[0] not in Mode.__members__:
        raise ValueError("expected one 'mode:' line naming a church mode")
    return Mode[names[0]]


def _species(fields: list[tuple[str, str]], count: int) -> list[int]:
    """The species of each counterpoint, top first; one number serves for all."""
    values = [value for name, value in fields if name == "species"] or ["1"]
    words = values[0].split()
    words = words * count if len(words) == 1 else words
    known = set(values[0].split()) <= {"1", "2", "3", "4"}
    if len(values) != 1 or len(words) != count or not known:
        raise ValueError("'species:' takes 1, 2, 3 or 4, one for each counterpoint")
    return [int(word) for word in words]


def parse_voice(text: str, species: int = 1) -> Voice:
    """Read one voice, which may open with a rest such as R:h."""
    tokens = text.split()
    rest = Fraction(0)
    if tokens and tokens[0].startswith("R:"):
        rest = DURATIONS.get(tokens.pop(0)[2:], rest)
        if not rest:
            raise ValueError("unknown rest value")
    if not tokens:
        raise ValueError("a voice has no notes")
    return Voice(tuple(map(parse_note, tokens)), rest, species)


def format_voice(voice: Voice) -> str:
    """Write one voice."""
    rest = [f"R:{NAMES[voice.rest]}"] if voice.rest else []
    return " ".join(rest + [format_note(note) for note in voice.notes])


def parse_exercise(text: str) -> Exercise:
    """Read an exercise, which may hold only a cantus firmus."""
    fields = _fields(text)
    parts = [(n, v) for n, v in fields if n not in ("mode", "species")]
    names = [name for name, _ in parts]
    if names.count("cantus") != 1 or set(names) - {"cantus", "counterpoint"}:
        raise ValueError("expected one 'cantus:' line and 'counterpoint:' lines")
    species = iter(_species(fields, len(parts) - 1))
    voices = tuple(
        parse_voice(v, 1 if n == "cantus" else next(species)) for n, v in parts
    )
    return Exercise(_mode(fields), voices, names.index("cantus"))


def format_exercise(exercise: Exercise) -> str:
    """Write an exercise in the text format."""
    species = [str(exercise.voices[i].species) for i in exercise.counterpoint_indexes]
    shared = species[:1] if len(set(species)) < 2 else species
    lines = [
        f"mode: {exercise.mode.name.lower()}",
        f"species: {' '.join(shared or '1')}",
    ]
    for i, voice in enumerate(exercise.voices):
        name = "cantus" if i == exercise.cantus_index else "counterpoint"
        lines.append(f"{name}: {format_voice(voice)}")
    return "\n".join(lines) + "\n"
