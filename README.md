# counterpoint

Generate, check and play first to fifth (florid) species counterpoint. The rules are in `RULES.md`.

```sh
uv run python main.py generate --play                   # Dorian, counterpoint above
uv run python main.py generate --mode phrygian --below  # other modes and placement
uv run python main.py generate --species 2 --play       # two notes against one
uv run python main.py generate --species 3 --play       # four notes against one
uv run python main.py generate --species 4 --play       # tied across the barline
uv run python main.py generate --species 5 --play       # florid: all of them mixed
uv run python main.py generate --species 3 --play --tempo 90
uv run python main.py generate --voices 3 --play        # three voices, first species
uv run python main.py generate --voices 3 --cantus-at middle --play
uv run python main.py generate --voices 3 --species 2 --play   # one of three voices moves
uv run python main.py generate --voices 3 --species 5 --play   # species 4 and 5 too
uv run python main.py generate --voices 3 --species 3 --moving bottom --cantus-at top
uv run python main.py generate --seed 5 --out ex.txt --midi ex.mid
uv run python main.py generate --cantus my.txt          # against your own cantus firmus
uv run python main.py check ex.txt                      # list every broken rule
uv run python main.py play ex.txt
make test lint
```

A test compares a few fixed seeds with the output saved in `tests/golden/`. If a
change is meant to alter what gets generated, run `make golden` and review the
differences.

## Text format

A mode line, a `species:` line (1 if left out), then one line per voice from top to
bottom. A counterpoint may open with a rest such as `R:h`. When counterpoints differ,
`species:` lists one number for each, top first, such as `species: 2 1`. `w h q e` are whole to
eighth notes, and a trailing `~` ties a note to the next.

```
mode: dorian
counterpoint: A4:w A4:w G4:w A4:w B4:w C5:w C5:w B4:w D5:w C#5:w D5:w
cantus: D4:w F4:w E4:w D4:w G4:w F4:w A4:w G4:w F4:w E4:w D4:w
```

Playback is on piano and needs `timidity`. Each written whole note sounds as a
quarter note at 120 bpm, except from third species on, where it sounds as a
half note.
`--tempo` changes the speed.

To tell the voices apart, give each its own instrument, top voice first:

```sh
uv run python main.py generate --voices 3 --species 3 --seed 1 --play --instruments piano,clarinet,cello
```

The choices are piano, harpsichord, organ, violin, cello, horn, oboe, bassoon,
clarinet and flute.
