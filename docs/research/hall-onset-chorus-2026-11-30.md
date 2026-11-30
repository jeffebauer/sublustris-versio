# The chorus that kicks in at ~1 s in demo 02, 30 Nov 2026

The owner on `renders/demos_v1085` (demo 02, "Freeze, then paint", the v1.0.85 row): they still hear "the chorusing
effect kick in quite suddenly", "just after the 1s mark". That is before the freeze tap (1.6 s): the piano's D minor
ninth chord (struck at 0.2 s) ringing into HALL, DECAY 2:30. Measured on the desktop, nothing changed. Branch
`proto/paint-smooth`.

## In short

- **When:** about **0.9 s** into the clip, 0.7 s after the chord is struck, and it arrives within 0.1-0.2 s. In the
  wet, the chord's lines are 81 % steady with 4.2 cents of wobble at 0.6-0.9 s, then 60 % and 7.8 cents at 0.9-1.2 s;
  by 2-3 s, 57 % and 10.8 cents. In the mix at BLEND 1 o'clock (what the page plays), 81 % → 71 % → 67 %.
- **What makes the wavering:** HALL's **modulation floor** (every line's read wandering slowly at random). The
  proving control: the same render with the floor off (`IV_MOD_SCALE=0`) stays 81 → 72 → 79 % steady through the
  same windows (the mix 87 → 85 → 75 %), and a steady sine chord fed to HALL is 92-98 % steady with the floor off
  against 64-75 % with it on.
- **What makes it sudden:** this chord. The floor's movement is there from the start (a steady chord wavers from its
  first 100 ms and never steps), but in a reverb loop it builds with every pass, so it is heard once the tail's
  recirculated sound outweighs the freshly fed sound. Demo 02's piano holds its first level for half a second, then
  its first, fast decay drops the input (about 0.6 dB per 100 ms up to 0.8 s, then about 2 dB per 100 ms to 1.0 s):
  at 1.0 s the wet's level passes the dry's and the modulated tail takes over within a few hundred ms. A different
  held piano chord (A#3 C4 E4 D5) wavers from the start and gets gradually worse, with no step.
- **Not new with v1.0.84 or v1.0.85:** the step arrived with **v1.0.71** (6 Nov 2026, ADR 0047: HALL's floor twice
  as deep below DECAY's endless crossover). v1.0.68 and v1.0.70 hold the chord at 75 → 78 → 81 % steady through
  0.6-1.6 s; v1.0.71 78 → 69 → 68 %; v1.0.82 and v1.0.83 85 → 64 → 57 %; v1.0.84 and v1.0.85 (the same to the
  sample before the freeze) 81 → 60 → 62 %. HALL's first answer (v1.0.84) doesn't make it: v1.0.83, without it,
  steps the same way.
- **Smoothing:** three directions below, two of them a constant's change (about 0 B), one a new control (about 40-80 B
  against the 68 B left).

## The measure

`tools/hall_onset.py <dry> <wet ...> [--mix B] [--partials ...]`: per 100 ms, each chord partial demodulated at the
dry's own pitch of it (a 100 ms Hann lowpass):

- **wobble** (cents): |its instantaneous frequency − the dry's|, level-weighted across the partials;
- **steadiness** (%): over 200 ms, the share of each partial's energy that is one steady line (|Σz|² / N Σ|z|²);
  level-weighted. It stands in for the earlier notes' line purity, which needs 1 s windows.
- `--mix B` measures dry·cos(Bπ/2) + wet·sin(Bπ/2), the site fader's law (BLEND 1 o'clock: 0.6).

The partials are 147, 261, 523, 699, 990 and 1476 Hz: the chord's strong peaks with no neighbour within 29 Hz (the
piano's unison strings sit 1-2 Hz apart and beat in the dry itself; with them in, the dry read as wavering). The
dry stays 95-99 % steady at 1.6-2.7 cents throughout. One render per version, and the floor is random, so the 100 ms
rows are noisy (single steps swing 20-30 %); the windows below average three steps or more, and the per-partial
breakdown is noisier still (the 523 Hz line, the cleanest, shows the step plainest: v1.0.85 90 → 45 → 41 %, v1.0.82
97 → 39 → 22 %, v1.0.71 94 → 55 → 21 %; v1.0.70 46 → 31 → 44 %, never steady; the floor off 66 → 55 → 56 %).

Renders: demo 02's source rebuilt with `build_sources.py <dir> 02` (`claude/v1084-demos`), HALL, NATURAL, DECAY 2:30,
TONE 12, WEAR 8, SIZE 12, MOTION 12, DEPTH 9, the demo's buttons (the freeze at 1.6 s); the wet at BLEND 1 and the
dry at 0 (sample-identical to the source). Each version built from its own commit.

## When it starts, by version

Wobble (cents) / steadiness (%), the wet:

| render | 0.3-0.6 s | 0.6-0.9 s | 0.9-1.2 s | 1.2-1.6 s | 2-3 s (frozen) |
|---|---|---|---|---|---|
| dry (control) | 2.8 / 90 | 1.6 / 99 | 1.6 / 97 | 2.7 / 96 | 2.1 / 97 |
| v1.0.68 (1868309) | 7.6 / 62 | 6.2 / 75 | 6.1 / 78 | 5.8 / 81 | 7.5 / 61 |
| v1.0.70 (4b95b8a) | 7.6 / 62 | 6.2 / 75 | 6.1 / 78 | 5.8 / 81 | 7.5 / 62 |
| v1.0.71 (1989ec8) | 10.9 / 57 | 5.1 / 78 | 5.0 / 69 | 5.8 / 68 | 10.3 / 64 |
| v1.0.82 (2db5ac6) | 9.7 / 64 | 3.9 / 85 | 5.1 / 64 | 7.5 / 57 | 8.5 / 59 |
| v1.0.83 (1e0a143) | 9.9 / 64 | 3.9 / 85 | 5.1 / 64 | 7.4 / 57 | 8.5 / 59 |
| v1.0.84 (0647623) | 7.5 / 75 | 4.2 / 81 | 7.8 / 60 | 6.3 / 62 | 10.8 / 57 |
| v1.0.85 (595cdd0) | 7.5 / 75 | 4.2 / 81 | 7.8 / 60 | 6.3 / 62 | 10.8 / 57 |

The mix at BLEND 1 o'clock:

| render | 0.3-0.6 s | 0.6-0.9 s | 0.9-1.2 s | 1.2-1.6 s | 2-3 s |
|---|---|---|---|---|---|
| v1.0.70 | 3.3 / 88 | 3.5 / 91 | 4.8 / 86 | 5.6 / 87 | 7.4 / 66 |
| v1.0.71 | 3.9 / 88 | 2.3 / 94 | 4.9 / 77 | 6.5 / 62 | 10.2 / 63 |
| v1.0.82 | 3.8 / 83 | 2.7 / 92 | 3.9 / 74 | 7.7 / 53 | 8.2 / 63 |
| v1.0.85 | 5.1 / 83 | 5.6 / 81 | 7.1 / 71 | 6.3 / 67 | 10.7 / 57 |
| v1.0.85, floor off | 5.3 / 82 | 3.7 / 87 | 3.8 / 85 | 5.5 / 75 | 8.2 / 70 |
| v1.0.85, floor × 0.5 | 5.5 / 82 | 4.5 / 82 | 4.5 / 79 | 7.7 / 67 | 8.4 / 54 |

The first 0.3 s is the chord's attack (the dry reads 90 % there too). The owner's "just after the 1 s mark" is the
0.9-1.2 s window.

## Which part makes it (v1.0.85, one switched off at a time)

| control | 0.6-0.9 s | 0.9-1.2 s | 1.2-1.6 s | 2-3 s | reads as |
|---|---|---|---|---|---|
| as built | 4.2 / 81 | 7.8 / 60 | 6.3 / 62 | 10.8 / 57 | the step |
| floor off (`IV_MOD_SCALE=0`) | 4.3 / 81 | 5.0 / 72 | 6.0 / 79 | 8.1 / 69 | no step |
| floor × 0.5 (`IV_MOD_SCALE=0.5`, about v1.0.70's depth) | 4.6 / 84 | 7.1 / 66 | 7.7 / 75 | 8.2 / 52 | a smaller step |
| still lows off (`IV_STILL_LOWS=0`) | 6.4 / 71 | 6.4 / 65 | 7.1 / 68 | 19.7 / 41 | no steady start; the lows waver throughout |
| in-loop diffusion off (`IV_HALL_DIFFUSION=0`) | 4.2 / 81 | 7.8 / 60 | 6.3 / 62 | 10.8 / 57 | the same to the decimal (HALL's is off here) |
| WEAR 0 | 4.2 / 81 | 7.8 / 60 | 6.2 / 63 | 10.8 / 57 | the same |
| HALL's first answer (v1.0.83 against v1.0.84) | 3.9 / 85 → 4.2 / 81 | 5.1 / 64 → 7.8 / 60 | | | steps either way |

- **The floor** is the wavering: off, the step goes and the lines stay 72-79 % steady; what is left (5-8 cents) is the
  chord's own beating with the hall's resonances (it's there with no modulation at all, and in the dry's unisons).
- **The still lows** (below 300 Hz to an unmodulated tank) keep the chord's low partials steady early; off, the start
  is wobbly too and the frozen pad wavers twice as much. They aren't the kick.
- **The first answer** (v1.0.84's clean early sound) isn't it: v1.0.83, without it, steps at the same moment.
- MOTION fully left isn't a control (it adds the tape's wow); MOTION noon is the demo's.
- **Not a cold-start artefact:** the same chord after 3 s of silence steps the same way after its strike (88 → 56 %).

## Why it's sudden: the clip, not the hall

Synthetic chords of six sines (the same partials), wet, v1.0.85:

| source | 0.3-0.6 s | 0.6-0.9 s | 0.9-1.2 s | 1.2-1.6 s | 2-3 s |
|---|---|---|---|---|---|
| held at one level | 2.8 / 74 | 3.5 / 75 | 2.9 / 70 | 2.9 / 64 | 3.9 / 64 |
| held, floor off | 2.6 / 92 | 2.1 / 96 | 1.6 / 97 | 1.1 / 97 | 1.3 / 98 |
| a smooth decay (e-folding 1.5 s) | 2.9 / 73 | 3.8 / 71 | 3.1 / 62 | 3.2 / 58 | 6.1 / 45 |
| a piano-like knee (−1 dB / 100 ms, then −12 dB over 0.8-1.0 s, then −1 dB/s) | 3.1 / 72 | 4.1 / 67 | 3.6 / 52 | 4.1 / 50 | 6.8 / 45 |
| the same start, no knee | 3.1 / 72 | 4.1 / 68 | 3.2 / 58 | 3.3 / 56 | 4.9 / 57 |

- On a steady chord the floor's movement is there within 100 ms of the onset and grows only a little: no kick.
- The more the input falls, the more of what's heard has been round the modulated loop many times, and the more it
  wavers; a sudden fall in the input (the knee) makes the wavering arrive sooner and stronger.
- Demo 02's chord: its partials' summed level holds −27 to −31 dB to 0.8 s, then falls to −35 dB by 1.0 s; the wet
  (which lags) passes the dry at 1.0 s and is 6 dB over it by 1.3 s. That's the takeover the owner hears.
- **Another piano chord** (VCSL Steinway, A#3 C4 E4 D5, the sustain pedal down; held, no freeze): v1.0.85 wavers from
  the start and gets steadily worse (3.1 / 58 → 3.7 / 40 → 3.5 / 51 → 4.5 / 41 → 7.3 / 32), floor off 78-82 %
  throughout, v1.0.70 76 → 68 → 56 → 46 %: the floor's chorus, but no "smooth, then sudden".
- **The pad** (`renders/_material/pad.wav`) and `ff_chord.wav` are detuned synth sounds whose dry partials already sit
  1 Hz apart (they beat on their own), so this measure can't read them, and their own chorus masks the floor's.

So the floor's movement is the same on every note; demo 02 makes it sound sudden because its chord is pure, its low
partials are held steady by the still lows, and its input drops quickly at 0.8-1.0 s.

## How others do it

- **Valhalla Room:** the late reverb is heavily modulated ("several dozen randomized LFOs"; Mod Rate is "more of an
  average rate"), the early reflections have their own, separate modulation controls, and Valhalla suggests Mod Depth
  low or 0 % for a realistic room, higher to emulate older digital reverbs (ValhallaRoom: The Late controls,
  https://valhalladsp.com/?p=781).
- **Lexicon 480L / 960L Random Hall:** random delay elements whose Spin and Wander set how far and how fast the tail
  moves, there to avoid colouration (UA's 480L manual, https://help.uaudio.com/hc/en-us/articles/33194625601044;
  the 960L manual's Random Hall page, https://www.manualslib.com/manual/381897/Lexicon-960l.html?page=64). The
  modulation is a constant voicing of the algorithm; the player picks the algorithm for the source.
- **Dattorro (1997):** the plate tank's modulation is small and constant, about 8 samples of excursion at 29.8 kHz at
  about 1 Hz (about ±3 cents a pass; `docs/research/dsp-audit.md`, `drift-cathedra-side.md`).
- None of these ease modulation in with a tail's age or duck it with the input; what sets how much chorus a
  sustained note gets is the depth and the rate, chosen per algorithm. The established lever is "less depth, or
  slower", per voicing. Not found: a source on modulation that follows the input's envelope.

## Directions

**A. HALL's floor back towards v1.0.70's depth on long tails ("should a long HALL hold its notes, or let them
shimmer?").** v1.0.71's x2 (`hallFullerNow_`'s target `2 − gw`) to a smaller share, e.g. x1.4. The mix's step at 1 s
goes from 81 → 71 % towards v1.0.70's 91 → 86 % at x1 (the whole floor at ×0.5 gives 82 → 79 %). Changes every HALL tail below
the endless crossover: the upper partials ring on more as lines, which v1.0.71 was picked to cure ("a fuller tail").
Flash about 0 B (a constant in the same expression); CPU none.

**B. The same depth, slower movement ("let the tail drift, not warble").** HALL's floor at a slower pace (the
existing `Fdn::setFloorPaceExtra`, which CANYON already sets faster; for HALL below 0: a new target every ~3-6 s
instead of 1.7-3.1 s, the 0.3 Hz smoothing halved). The pitch wobble is the read's speed, so half the pace is about
half the cents, while the lines still wander as far, so resonances keep moving. Changes every HALL tail (a slower,
wider drift). Flash about 0-8 B (one constant in a select that's already there); CPU none. Needs a desktop hook and
a page; not prototyped.

**C. The movement grows with the note ("still while you play, moving as it dies").** The floor's depth follows the
input: held lower while fresh sound is loud against the tail, rising over a couple of seconds as the tail takes over
(an envelope on `tankInPower_` against the tank's level, which the Engine already follows, gliding the depth as the
freeze does). The kick becomes a slow bloom; busy playing stays stiller than now. No unit found does this. Flash
about 40-80 B against the 68 B left (a saving needed first); CPU about 0 (control rate). Changes HALL and PLATE while
playing; the endless calm and the freeze glide already ride the same depth.

A and B are one constant each, so a page could put both beside today (and v1.0.70) on demo 02's chord, the other
piano chord, a sustained pad and drums.

## Not checked

- Seeds: one render per version and the floor is random; the windows average 3-10 steps, the per-partial figures are
  noisy.
- The pad and the ff chord can't be read by this measure (detuned sources); a clean sustained pad (organ, sine) only
  as the synthetic chords above.
- The module (the same Core maths; not listened to on the rack); the site's MP3 itself (the renders are the desktop's
  WAVs; the page's v1.0.85 row is the same build).
- Directions A-C are not prototyped, and their flash figures are estimates, not built.
