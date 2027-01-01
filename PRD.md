Create a program that generates valid counterpoint compositions.

1. generate a well formed cantus firmus
2. follow all the counterpoint rules to create valid first species counter
   melody
3. create a pure function to validate if a given melody and the counterpoint
   melody follow all the rules.

4. then generate the other species:
- 2 notes against 1
- 4 notes against one
- notes offset against each other
- all the first 4 species together as "florid" counterpoint

Make sure we can play the music to make sure it sounds correct


## Decisions (2026-12-31)

Terms are defined in `GLOSSARY.md`, rules in `RULES.md`, and the reasons for the larger choices in `docs/adr/`.

- A command-line tool over a clean library: generate exercises, check hand-written ones, play them.
- Two voices, counterpoint above or below the cantus firmus, and three voices with the cantus firmus on top, in the middle or at the bottom, in first species or with one voice in second or third. Fourth and fifth species are for two voices so far. More voices and more mixtures of species must stay addable.
- Church modes. Fux is the rule authority. Rules decide validity; preferences only rank valid results.
- The five standard species. Fifth (florid) includes Fux's paired eighth notes and decorated suspensions.
- The cantus firmus can be generated or supplied, and is validated either way.
- Generation is a rule-driven search (no machine learning), reproducible from a seed.
- The validator is a pure function returning every violation with its rule, measure and voices.
- Input is a small text format of note names and durations (for example `D4:w F4:w E4:w`), with a mark for ties and a statement of the mode.
- Output is piano playback through `timidity` (a written whole note sounds as a quarter note), a MIDI file and the notes as text. No staff notation yet.
- Fux's model solutions are test cases that must validate. Each failure is reviewed: loosen the rule, demote it to a preference, or record an exception.
- Build one species at a time, end to end. Each is listened to before the next starts, and `RULES.md` grows the same way.
