# Rules

**Status: first and second species approved and built. Third species approved and built. Fourth species (two voices) approved and built. Fifth species (two voices) approved and built. Three voices in fourth and fifth species approved and built. Three voices in first species approved and built; second and third approved and built. P8 is still unreviewed.**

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
| M1 | Notes belong to the mode. B♭ is also allowed in Dorian and Lydian. In a counterpoint, the raised leading tone (C♯, F♯, G♯) is allowed where it steps up to the final, and in Aeolian F♯ where it steps up to G♯. The raised leading tone is also allowed anywhere in the next-to-last measure. | line | Fux |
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
| C4 | Ends on a unison or octave, reached by step in contrary motion: a major 6th expanding to an octave, or a minor 3rd closing to a unison (or its compound). If the voices have crossed, the one sounding higher counts as the upper. In Dorian, Mixolydian and Aeolian this needs a raised note (C♯, F♯, G♯). | pair | Fux |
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

## Fourth species

Half notes tied over the barline, two voices. Rules carry over from first species
unless changed here. "Downbeat" is the first half of a measure and "upbeat" the
second. A **suspension** is a dissonant downbeat held over from the upbeat before.
The Fux column counts his 6 two-voice fourth species solutions, measured before
these rules were written.

| ID | Rule | Scope | Source | Fux |
|----|------|-------|--------|-----|
| F1 | A half rest, then two half notes against each cantus firmus note, ending on a whole note. An upbeat may be tied to the next downbeat. Replaces C1. | pair | Fux | 6 of 6 |
| F2 | Upbeats are consonant. | sonority | Fux | always |
| F3 | A dissonant downbeat is a suspension: tied from a consonance, then moving down by step to a consonance. Narrows C2. | sonority | Fux | all 28 dissonances |
| F4 | A tie may be broken only where the downbeat is consonant. | pair | Fux | broken twice |
| F5 | C3 applies to the first note sounded and C4 to the last upbeat moving to the final note. | pair | Fux | 6 of 6 |
| F6 | C5 applies between any two consecutive notes. A held note cannot break it, so it matters where a tie is broken. | pair | Fux | never broken |
| F7 | A unison may fall on an upbeat, but not on an inner downbeat. Replaces C6. | pair | Fux | 4 upbeat, 0 downbeat |
| F8 | No note is struck twice in a row. Holding it by a tie is not a repeat. | line | Fux | never |

| ID | Preference | Fux |
|----|------------|-----|
| P12 | Tie wherever possible, and prefer suspensions to consonant ties. | 28 suspensions, 2 broken ties |
| P13 | The next-to-last measure has a 7-6 suspension above the cantus firmus, or a 2-3 below. | 6 of 6 |
| P14 | Avoid suspensions that resolve into a unison from a 2nd above, or an octave from a 7th below. | once, with crossed voices |
| P15 | Avoid the same perfect consonance on successive upbeats. | he has 8 |
| C9 | Avoid four 3rds or 6ths in a row on upbeats. Not a rule here. | he does it in 2 |

M4, M5, M6 and C7 stay preferences that the generator never breaks. It lets the
voices cross (C8) only when no line with every tie kept can be found otherwise,
and breaks a tie only when crossing does not help either.

Playback: a written whole note sounds as a half note, as in third species, so
that each suspension and its resolution can be heard.

## Fifth species (florid)

The first four species mixed freely in one line, two voices. Rules carry over from
first species unless changed here. "Beat 1" to "beat 4" are the four quarters of
a measure. The Fux column counts his 12 two-voice florid solutions, measured
before these rules were written. All validate except Fig. 86b.

| ID | Rule | Scope | Source | Fux |
|----|------|-------|--------|-----|
| L1 | A half rest and a half note, then each measure is one of: two halves; two quarters and a half; a half and two quarters; four quarters. The last note is a whole note. Replaces C1. | line | Fux / Modern | 12 of 12 |
| L2 | The quarter on beat 2 or 4 may be split into two eighths. | line | Fux | 12 splits |
| L3 | Only a half note on beat 3 may be tied over the barline, to a half or a quarter. | line | Fux | 69 ties, all so |
| L4 | Beat 1 is consonant unless it is a suspension. | sonority | Fux | all 39 dissonances on beat 1 are suspensions |
| L5 | A suspension steps down to a consonance. It may first leap down to a consonance on beat 2, if the step below it then arrives on beat 3. | sonority | Fux | 39 of 39 |
| L6 | A dissonant quarter off beat 1 is a passing tone, or a nota cambiata from beat 2. | sonority | Fux | all but 1 |
| L7 | Eighths are reached, joined and left by step. A dissonant eighth passes, or is a lower neighbour. | sonority | Fux | always |
| L8 | A half note struck on beat 3 is consonant. | sonority | Fux | always |
| L9 | C3 applies to the first note, C4 to the last note before the final, and C5 between any two consecutive notes. | pair | Fux | 12 of 12 |
| L10 | A unison may fall off beat 1, but not on an inner beat 1. Replaces C6. | pair | Fux | 0 on beat 1 |
| L11 | No repeated notes, except that a quarter may be struck again as a tied half on beat 3. | line | Fux | 3 times |
| L12 | The range is no more than a 12th (M7). | line | Choice | up to a 10th |

| ID | Preference | Fux |
|----|------------|-----|
| P16 | The next-to-last measure is two halves with a 7-6 suspension above the cantus firmus, or a 2-3 below. | 12 of 12 |
| P17 | No measure rhythm three times running. | he does it in 2 |
| P18 | No more than two split beats in a line. | about 1 per solution |
| P19 | The first half note is tied over. | 10 of 12 |
| P10 | Avoid the same perfect consonance on successive first beats. | he has 2 |

M4, M5, M6, C7 and C8 stay preferences that the generator never breaks. It
always writes P16 where the cantus firmus allows: the held note must first be
consonant with the third-from-last cantus note. A new cantus firmus that does not
allow it is replaced.

Left out on purpose: **dotted notes**, and the **quarter-note neighbour tone**
(Fux uses one, in Fig. 86b, as in third species).

Playback: a written whole note sounds as a half note.

## Three voices, first species

Three voices in whole notes, with the cantus firmus on top, in the middle or at
the bottom. The Fux column counts his 16 three-voice first species solutions,
measured before this draft was written. "Lowest voice" means whichever note
sounds lowest at that moment. "Pair" rules apply to all three pairs of voices.

The cantus firmus rules, the melodic rules (M1, M2, M3, M7) and C1 carry over.
These replace C2 to C6 and C9:

| ID | Rule | Scope | Source | Fux |
|----|------|-------|--------|-----|
| V1 | Each upper note is consonant with the lowest one: 3rd, perfect 5th, 6th, octave or unison. | sonority | Fux | always |
| V2 | The two upper voices may form a 4th, augmented 4th or diminished 5th between themselves, but no 2nd or 7th. | sonority | Fux | never a 2nd or 7th |
| V3 | No parallel 5ths or octaves. | pair | Fux | never |
| V4 | Similar motion into a 5th or octave is allowed only if the upper voice of that pair moves by step. | pair | Fux / Modern | 16 of 17 cases |
| V5 | No two voices share a unison except on the first and last notes. | pair | Fux | never |
| V6 | The lowest voice begins and ends on the final. A voice that rests first and enters below the others enters on the final. | sonority | Fux | 16 of 16 |
| V7 | The first chord may contain the 3rd and 5th above the final. So may the chord in which a resting voice enters. | sonority | Fux | 13 have a 3rd |
| V8 | The last chord may contain the 5th or a major 3rd, never a minor 3rd. The 3rd is raised where needed (an exception to M1). | sonority | Fux | 6 contain one |
| V9 | One other voice makes the two-voice cadence (C4) with the cantus firmus. | pair | Fux | 16 of 16 |

| ID | Preference | Fux |
|----|------------|-----|
| Q1 | Full chords: a 3rd with a 5th or 6th above the lowest voice. | 61% of inner chords, every penultimate chord |
| Q2 | The lowest voice falls a 5th or rises a 4th into the final. | 10 of 16 |
| Q3 | The other preferences (P1 to P8) apply to each voice or pair. | |

The generator never produces these, though the validator accepts them: M4, M5,
M6, C8 (voices cross), four parallel 3rds or 6ths, and neighbouring voices more
than a 12th apart. The outer voices may be further apart.

## Three voices, second and third species

One voice moves, in half notes (second species) or quarters (third), against the
cantus firmus and one other voice in whole notes. Any of the three may be lowest.
The Fux column counts his 9 second species and 4 third species solutions of this
kind, measured before this draft was written.

The three-voice first species rules (V1 to V9) carry over, changed as follows.

| ID | Rule | Scope | Source | Fux |
|----|------|-------|--------|-----|
| W1 | The moving voice has 2 (or 4) notes to a measure and ends on a whole note. It may begin with a half (or quarter) rest. | pair | Fux | 13 of 13 |
| W2 | V1 and V2 apply on every first beat. | sonority | Fux | always, except W4 |
| W3 | Off the first beat, a dissonance (a note that breaks V1 or V2) is a passing tone, or in third species a cambiata. | sonority | Fux | all but 2 |
| W4 | Second species only: in the penultimate measure the moving voice may hold a note over the barline as a dissonance (a suspension), then step down. | sonority | Fux | 6 of 9 |
| W5 | V3 and V4 apply between consecutive notes. | pair | Fux | no parallels |
| W6 | A unison may fall off the first beat, but not on an inner first beat. | pair | Fux | never |
| W7 | The moving voice has no repeated notes, and may range over a 12th. | line | Fux | never repeats |
| W8 | V9: one voice's last two notes make the two-voice cadence with the cantus firmus. | pair | Fux | 12 of 13 |

| ID | Preference | Fux |
|----|------------|-----|
| Q4 | Avoid parallel 5ths or octaves from one first beat to the next. | he has 12 |

The generator would use the suspension (W4) where one fits, though not while
another voice already has the note it resolves to (the lowest voice an octave or
more below excepted). It would never write the
things three-voice first species already avoids.

Left out: two voices moving at once in different species (one example, Fig. 134),
and neighbour tones.

## Three voices, fourth and fifth species

One voice is in fourth species or florid, against the cantus firmus and one other
voice in whole notes. Any of the three may be lowest. The Fux columns count his 9
fourth species and 6 florid solutions of this kind, measured before these rules were
written.

The three-voice first species rules (V1 to V9) carry over, changed as follows.

| ID | Rule | Scope | Source | Fourth | Florid |
|----|------|-------|--------|--------|--------|
| X1 | The moving voice keeps its two-voice rhythm (F1, or L1 to L3). | line | Fux | 7 of 9 | 4 of 6 |
| X2 | V1 and V2 apply on every first beat, except to a suspension. | sonority | Fux | all 48 others | all 41 others |
| X3 | A suspension is a held note that breaks V1 or V2. It resolves as in F3 or L5, to a chord that satisfies both. | sonority | Fux | 40 of 40 step down | 16 of 16 |
| X4 | Fourth species: upbeats satisfy V1 and V2. | sonority | Fux | 3 exceptions | |
| X5 | Florid: a dissonance off the first beat follows L6, L7 or L8, and the two upper voices may clash only in the same ways. | sonority | Fux | | all but 1 |
| X6 | V3 and V4 apply between consecutive notes. | pair | Fux | never broken | never broken |
| X7 | A unison may not be struck on an inner first beat. A held one is allowed. | pair | Fux | held once | held once |
| X8 | F8 or L11 on repeated notes, and a range of up to a 12th. | line | Fux | never repeats | repeats once |
| X9 | V9: one voice's last two notes make the two-voice cadence with the cantus firmus. | pair | Fux | 9 of 9 | 6 of 6 |

| ID | Preference | Fux |
|----|------------|-----|
| Q4 | Avoid parallel 5ths or octaves from one first beat to the next. | 8 in fourth |
| Q5 | The next-to-last measure has a suspension. | 13 of 15 |
| Q6 | No suspension onto a note another voice already has (the lowest voice an octave or more below excepted). | once |

The generator always writes Q5 where the other voices allow, never breaks Q6, and
otherwise avoids what three-voice first species avoids. In fourth species it
breaks a tie only when it must.

Figs. 144 and 151 are not among the tests: they rest in ways the text format
cannot write.

Left out: dotted notes, and two voices moving at once.

## Recorded exceptions

| Figure | Rule | What Fux does |
|--------|------|---------------|
| 41 | M1 | A raised F falls to D before rising to G. The rule stays as written. |
| 110 | M2, M3 | Three voices: a B♭ to B step. |
| 111 | M7 | Three voices: a range of an 11th. |
| 116 | V4 | Three voices: a leap into a perfect consonance in similar motion. |
| 123 | W3 | Three voices, one moving: a neighbour tone. |
| 125 | V9 | Three voices, one moving: no voice makes the two-voice cadence. |
| 126 | V4 | Three voices, one moving: a leap into a perfect consonance. |
| 128 | M7 | Three voices, one moving: a range of an 11th. |
| 132 | W3 | Three voices, one moving: a neighbour tone. |
| 86b | L6 | Florid: a quarter-note neighbour tone. |
| 141 | X4 | Three voices: a dissonant upbeat in fourth species. |
| 155 | X5 | Three voices: eighths entered by a leap of a 3rd. |
| 156 | X3, X5, X8 | Three voices: a repeated quarter and an irregular resolution. |
| 158 | M1, X1 | Three voices: dotted notes, and an opening G♯ in Phrygian. |
| 159 | M1, X1 | Three voices: dotted notes, and an opening G♯ in Phrygian. |
