"""Play an exercise through TiMidity++, on piano unless told otherwise."""

import shutil
import subprocess
from collections.abc import Sequence
from pathlib import Path
from tempfile import TemporaryDirectory

from counterpoint.midi import DEFAULT_TEMPO, to_midi
from counterpoint.model import Exercise


def play(
    exercise: Exercise, tempo: int = DEFAULT_TEMPO, instruments: Sequence[str] = ()
) -> None:
    """Sound an exercise and wait for it to finish."""
    if not shutil.which("timidity"):
        raise RuntimeError("playback needs timidity and its instrument patches")
    with TemporaryDirectory() as folder:
        path = Path(folder) / "exercise.mid"
        path.write_bytes(to_midi(exercise, tempo, instruments))
        subprocess.run(["timidity", "-Od", "-idqq", str(path)], check=True)
