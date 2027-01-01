# Rules

**Status: first and second species approved and built. Third species approved and built. P8 is still unreviewed.**

Source column:

- **Fux**: *Gradus ad Parnassum* (1725)
- **Modern**: later species pedagogy, used where Fux is silent or loose
- **Choice**: our own decision, such as a numeric limit

The sources are from general knowledge and have **not** been checked against the text of *Gradus*. Treat them as provisional.

Scope column: **line** (one voice), **pair** (two voices) or **sonority** (everything sounding, judged from the lowest voice).

Intervals include their compounds unless a rule says otherwise.

## Melody (every voice)

| ID | Rule | Scope | Source |
|----|------|-------|--------|
| M1 | Notes belong to the mode. B♭ is also allowed in Dorian and Lydian. In a counterpoint, the raised leading tone (C♯, F♯, G♯) is allowed where it steps up to the final, and in Aeolian F♯ where it steps up to G♯. | line | Fux |
| M2 | Melodic intervals are limited to: repeated note, minor and major 2nd, minor and major 3rd, perfect 4th, 5th and octave, and minor 6th. | line | Fux / Modern |
| M3 | No chromatic step (such as B♭ to B). | line | Modern |
| M7 | The range is no more than a 10th, or a 12th in second species. | line | Choice |

## Cantus firmus

| ID | Rule | Scope | Source |
|----|------|-------|--------|
| CF1 | 8 to 14 whole notes. | line | Choice |
| CF2 | Begins and ends on the final. | line | Fux |
| CF3 | The last note is approached by step from above. | line | Modern |
| CF4 | No repeated notes. | line | Modern |
| CF5 | The highest note occurs once. | line | Modern |

## First species

| ID | Rule | Scope | Source |
|----|------|-------|--------|
| C1 | One whole note against each cantus firmus note. | pair | Fux |
| C2 | Every vertical interval is consonant: unison, 3rd, perfect 5th, 6th or octave. A 4th above the lowest voice is dissonant. | sonority | Fux |
| C3 | Begins on a perfect consonance. Below the cantus firmus, only a unison or octave. | pair | Fux |
| C4 | Ends on a unison or octave, reached by step in contrary motion: a major 6th expanding to an octave, or a minor 3rd closing to a unison (or its compound). In Dorian, Mixolydian and Aeolian this needs a raised note (C♯, F♯, G♯). | pair | Fux |
| C5 | A perfect consonance is never approached in similar motion. This covers parallel and direct 5ths and octaves. | pair | Fux |
| C6 | Unisons appear only on the first and last notes. | pair | Fux / Modern |
| C9 | No more than three 3rds, or three 6ths, in a row. | pair | Modern |

## Preferences

These rank valid exercises. They never make one invalid.

| ID | Preference |
|----|------------|
| P1 | Mostly stepwise motion, with a few leaps. |
| P2 | Contrary motion over similar motion. |
| P3 | More imperfect consonances (3rds and 6ths) than perfect ones. |
| P4 | One clear high point, not at the same moment as the other voice's. |
| P5 | Voices within a 10th of each other. |
| P6 | No repeated notes. |
| P7 | Neither voice moves past the other voice's previous note (overlap). |
| P8 | A line uses a variety of notes rather than circling a few. |

The generator never produces any of these, though the validator accepts them:

| ID | Preference (formerly a rule) |
|----|------------------------------|
| M4 | A leap larger than a 4th is followed by motion in the opposite direction. |
| M5 | At most two leaps in a row in one direction, and their outer notes form a consonance. |
| M6 | The notes between two changes of direction do not span a tritone from end to end. |
| C7 | The voices are never more than a 12th apart. |
| C8 | The voices do not cross. |

## Not included

Fux's remarks on the *battuta* (certain octaves reached from a wider interval) are left out until checked against the text.

## Second species

Rules carry over from first species unless changed here. "Downbeat" is the first
half note of a measure and "upbeat" the second. The Fux column counts his 12
two-voice second species solutions.

| ID | Rule | Scope | Source | Fux |
|----|------|-------|--------|-----|
| S1 | Two half notes against each cantus firmus note, ending on a whole note. Replaces C1. | pair | Fux | 12 of 12 |
| S2 | The counterpoint may begin with a half rest. | line | Fux | 11 of 12 do |
| S3 | Downbeats are consonant. | sonority | Fux | always |
| S4 | A dissonant upbeat is a passing tone: reached by step and left by step in the same direction. Narrows C2. | sonority | Fux | all 36 dissonances |
| S5 | C3 applies to the first note sounded. | pair | Fux | |
| S6 | C4 applies to the last upbeat moving to the final note. | pair | Fux | |
| S7 | C5 applies between any two consecutive notes, including across the barline. | pair | Fux | never broken |
| S8 | A unison may fall on an upbeat, but not on an inner downbeat. Replaces C6. | pair | Fux | 3 upbeat, 0 downbeat |
| S9 | No repeated notes. Replaces C10. | line | Fux / Modern | none |

| ID | Preference | Fux |
|----|------------|-----|
| P9 | The penultimate measure has a 5th then a 6th above the cantus firmus, or a 5th then a 3rd below. | 11 of 12 |
| P10 | Avoid the same perfect consonance on successive downbeats. Modern pedagogy often forbids it outright. | he does it 3 times |
| C9 | No more than three 3rds, or three 6ths, on successive downbeats. The generator never produces this. A rule in first species only. | he does it in 6 |

## Third species

Four quarter notes against each cantus firmus note. Rules carry over from first
species unless changed here. "Beat 1" to "beat 4" are the four quarters of a
measure. The Fux column counts his 6 two-voice third species solutions, measured
before this draft was written.

| ID | Rule | Scope | Source | Fux |
|----|------|-------|--------|-----|
| T1 | Four quarter notes against each cantus firmus note, ending on a whole note. Replaces C1. | pair | Fux | 6 of 6 |
| T2 | The counterpoint may begin with a quarter rest. | line | Modern | he never does |
| T3 | Beat 1 is consonant. | sonority | Fux | always |
| T4 | A dissonance on beat 2, 3 or 4 is a passing tone, unless T5 applies. | sonority | Fux | 59 of 61 dissonances |
| T5 | Nota cambiata: a dissonance on beat 2 may be reached by step down and left by a 3rd down, if the next note steps back up. | sonority | Fux | the other 2 |
| T6 | C3 applies to the first note and C4 to the last quarter moving to the final note. | pair | Fux | 6 of 6 |
| T7 | C5 applies between any two consecutive notes, including across the barline. | pair | Fux | never broken |
| T8 | A unison may fall on beats 2 to 4, but not on an inner beat 1. Replaces C6. | pair | Fux | 8 off the beat, 0 on beat 1 |
| T9 | No repeated notes. | line | Fux | none |
| T10 | The range is no more than a 12th (M7). | line | Fux | up to a 12th |

| ID | Preference | Fux |
|----|------------|-----|
| P10 | Avoid the same perfect consonance on successive first beats. | he does it in 2 |
| P11 | The penultimate measure is 3rd, 4th, 5th, 6th above the cantus firmus. | all 3 upper solutions |
| C9 | Avoid four 3rds or 6ths in a row on first beats. Not a rule here. | he does it in 5 |

M4, M5, M6, C7 and C8 stay preferences that the generator never breaks.

Left out on purpose: **neighbour tones** and the **double neighbour**. Later
pedagogy allows both, but Fux uses neither in these solutions.

## Recorded exceptions

| Figure | Rule | What Fux does |
|--------|------|---------------|
| 41 | M1 | A raised F falls to D before rising to G. The rule stays as written. |
| 56 | M1 | The same: a raised note falls before rising to the final. |
