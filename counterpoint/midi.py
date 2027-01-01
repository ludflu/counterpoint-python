"""Turn an exercise into a standard MIDI file."""

from dataclasses import dataclass

from counterpoint.model import Exercise, Voice

TICKS_PER_QUARTER = 480
DEFAULT_TEMPO = 120
VELOCITY = 80
# General MIDI program numbers of patches that TiMidity's freepats provides.
INSTRUMENTS = {
    "piano": 0,
    "harpsichord": 6,
    "organ": 19,
    "violin": 40,
    "cello": 42,
    "horn": 60,
    "oboe": 68,
    "bassoon": 70,
    "clarinet": 71,
    "flute": 73,
}


@dataclass(frozen=True)
class Event:
    """A MIDI message at an absolute time in ticks."""

    tick: int
    data: bytes


def _variable_length(value: int) -> bytes:
    """MIDI's variable-length number."""
    out = [value & 0x7F]
    while value := value >> 7:
        out.append(0x80 | value & 0x7F)
    return bytes(reversed(out))


def _whole_note_ticks(exercise: Exercise) -> int:
    """A written whole note sounds as a quarter, or a half from third species on."""
    fastest = max(voice.species for voice in exercise.voices)
    return TICKS_PER_QUARTER * (2 if fastest >= 3 else 1)


def _spans(voice: Voice, whole: int) -> list[tuple[int, int, int]]:
    """(start, end, key) for each sounded note, joining ties."""
    spans, now, joined = [], int(voice.rest * whole), False
    for note in voice.notes:
        end = now + int(note.duration * whole)
        if joined and spans[-1][2] == note.pitch.midi:
            spans[-1] = (spans[-1][0], end, note.pitch.midi)
        else:
            spans.append((now, end, note.pitch.midi))
        now, joined = end, note.tied
    return spans


def _voice_events(voice: Voice, channel: int, whole: int) -> list[Event]:
    """Note-on and note-off messages for one voice."""
    events = []
    for start, end, key in _spans(voice, whole):
        events.append(Event(start, bytes([0x90 | channel, key, VELOCITY])))
        events.append(Event(end, bytes([0x80 | channel, key, 0])))
    return events


def _track(events: list[Event]) -> bytes:
    """A track chunk; releases sort ahead of new notes at the same tick."""
    body, now = b"", 0
    for event in sorted(events, key=lambda e: (e.tick, e.data[0] & 0xF0 != 0x80)):
        body += _variable_length(event.tick - now) + event.data
        now = event.tick
    body += b"\x00\xff\x2f\x00"
    return b"MTrk" + len(body).to_bytes(4, "big") + body


def _programs(voices: int, instruments: tuple[str, ...]) -> list[int]:
    """One program number per voice: all piano unless instruments are named."""
    names = instruments or ("piano",) * voices
    if len(names) != voices:
        raise ValueError(f"name {voices} instruments, one per voice, top first")
    return [INSTRUMENTS[name] for name in names]


def _tempo_event(tempo: int) -> Event:
    """The message that sets the speed."""
    microseconds = (60_000_000 // tempo).to_bytes(3, "big")
    return Event(0, b"\xff\x51\x03" + microseconds)


def to_midi(
    exercise: Exercise, tempo: int = DEFAULT_TEMPO, instruments: tuple[str, ...] = ()
) -> bytes:
    """A single-track MIDI file with each voice on its own channel."""
    events = [_tempo_event(tempo)]
    whole = _whole_note_ticks(exercise)
    programs = _programs(len(exercise.voices), instruments)
    for channel, voice in enumerate(exercise.voices):
        events.append(Event(0, bytes([0xC0 | channel, programs[channel]])))
        events += _voice_events(voice, channel, whole)
    header = b"MThd\x00\x00\x00\x06\x00\x00\x00\x01"
    return header + TICKS_PER_QUARTER.to_bytes(2, "big") + _track(events)
