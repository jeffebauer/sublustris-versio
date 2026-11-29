# The bass that grows with DECAY, and the low-mid build-up (29 Nov 2026)

Research and measurement only (`proto/bass-buildup`, off `beta/player-feedback` 1e0a143, v1.0.83): no fix, no page.
Marks: [M] measured here, [S] sourced, [I] inferred, [K] known product behaviour I didn't re-check this session.

**The question.** Two notes. (1) The Plateau comparison (`proto/plateau-compare` f727942) measured our tail getting
fuller below 125 Hz as DECAY grows: 63 + 125 Hz against 1 kHz, wet over dry, +2.5 dB at PLATE DECAY 0.5 and +5.7 dB at
0.7, where Plateau stays level, with the 125 Hz decay matched. (2) The owner heard "resonant build up in the
low-mids/mids" on hot material, eased with the loop clip and limiter off (ADR 0061). Where do they come from?

## 1. What I found, in plain words

- **The "+5.7 dB of bass" is not a fuller bass on music that has bass.** [M] It's the mean of four materials, and one of
  them, the lead, has no bass at all (its dry 63 and 125 Hz bands sit 58 and 52 dB under its 1 kHz). Our wet puts a
  faint sub-bass under it, and against an almost empty dry band that reads as +12 dB at DECAY 0.5 and +24 dB at 0.7.
  Without the lead, the pad, piano and drums sit at −1.0 / −0.8 / −0.5 dB at DECAY 0.3 / 0.5 / 0.7: level, if anything
  a touch lean, at every length. I reproduced the comparison's numbers exactly (−0.6 / +2.5 / +5.7) before splitting them.
- **That faint sub-bass is the Neve's x² in the loop.** [M] With the x² switched off (everything else as built) it's
  gone: the lead's wet 63 Hz falls from 33 dB under its 1 kHz to 58 dB under, at every DECAY. The x² makes difference
  tones each pass (two notes or partials f1 and f2 add a little of f1 − f2), the loop keeps them, and a longer tail keeps
  more passes of them [I]: from DECAY 0.3 to 0.7 the products grow 27 dB while the tail's 1 kHz grows 1.7 dB. HALL keeps
  the most (20 dB under the 1 kHz at DECAY 0.85), CANYON next (30), PLATE (27). Endless has none: the x² fades out across
  DECAY's infinite crossover (as built since before v1.0.83).
- **On music with bass the x² is 18-40 dB under every band** [M] (the difference it makes, as built against x² off), so
  switching it off moves the balance by 0.3 dB or less. One exception: keys in HALL, where the difference is 5-8 dB under
  the band yet the band levels move only up to +1.3 dB (63 Hz) [M]: there the x² mostly reshapes the waveform rather than
  adding energy [I]. Plateau shows none of this; as far as the comparison describes
  it, its tank is Dattorro's linear one [I: I didn't read its code].
- **Nothing in the bass rings longer than it should.** [M] Per-band T60s from a pink burst are matched within 17 %
  (PLATE DECAY 0.7: 63 Hz 14.1 s, 125 Hz 13.8, 250 Hz 13.6, 500 Hz 12.9, 1 kHz 12.1), so the lows carry at most +0.7 dB
  more energy than 1 kHz for being a little longer; making every band one T60 takes 0.5-0.8 dB off the lows and
  low-mids together. The tank's lows are louder or quieter from the start of the tail, not longer.
- **The only real low-end lift with DECAY's tails is CANYON's still lows** [M]: +0.8 to +2.8 dB below 177 Hz against
  one tank (piano, CANYON DECAY 0.3: +3.9 → +1.1 with one tank; endless CANYON pink burst: +4.5 → +0.9). That's the
  +2 dB trim its lows were given "to hold their level" (ADR 0052's amendment, v1.0.81), working as designed. HALL's still
  lows go the other way (piano −3.2 dB as built, −0.3 with one tank).
- **The owner's low-mid build-up is a different thing, already traced and mostly fixed.** [S: `docs/research/headroom-
  limiter-2026-11-29.md` on `beta/player-feedback`, its demo 06 findings; M there] It was the guards flattening the mids' rise and fall between notes (v1.0.82's loop
  clip at 1.2 and the instant limiter), not a resonance: narrow-peak prominence 200 Hz-2 kHz didn't change. In v1.0.83
  the clip isn't reached on any material here [M: off against on, the outputs are bit-identical in CANYON and the
  difference is 30-45 dB under every band in PLATE and HALL]. What remains [M]: on hot long PLATE and HALL tails the new
  leveler still holds the 200 Hz-1 kHz envelope 1.1-1.6 dB flatter than with no guards (lead and pad; keys mixed). At the owner's go-to settings
  (endless CANYON, WEAR 0.3, MOTION 9 or 3, a Eurorack-level input) nothing acts at all: 0.0 dB.
- **No tank mode in the low-mids stands out.** [M] On a pink burst's tail the strongest narrow peak 60 Hz-1 kHz is
  PLATE's 539 Hz at 11 dB over its third-octave (both DECAYs; Dattorro's own lengths [I]); HALL's 129 Hz 6 dB (the still
  lows; 188 Hz with one tank), CANYON's 814 Hz 9 dB, everything else 4-7 dB, which is a dense tail's normal spread. The
  ringing metric (`Metrics.cpp`, Ringing at 15 dB) reads 0-9 dB everywhere. x² off and one T60 for every band change
  none of the peaks.

So: the Plateau note's headline should read "ours adds a faint sub-bass under bass-less material on long tails, from
the loop's x²"; for music with bass, ours and Plateau are both level with the dry. And the owner's low-mid note was the
guards, mostly gone in v1.0.83; the little that's left is the leveler on hot long PLATE / HALL tails.

## 2. Method

- **Hook (desktop only, compiled out of the firmware):** `IV_BASS_DIAG` (bits; `Engine::setBassDiagPrototype`):
  1 the Neve's x² in every loop, 2 the loop's soft clip (ceiling 10⁶), 4 TONE's bell, 8 TONE's tilt, 16 the leveler and
  the limiter, 32 the wet's 20 Hz high-pass, 64 the short-tail wet lift, 128 every band one T60 (the tanks' high T60
  ratio at 1). `IV_BASS_SATC` sets the loop clip's ceiling (v1.0.82's 1.2). Existing hooks for the rest:
  `IV_STILL_LOWS=0` (one tank) and `IV_DECAY_MAKEUP=0` (no make-up). The firmware has `IV_FIXED_VOICINGS`, so none of it.
- **Material:** a 0.25 s pink burst at −30 and −6 dBFS peak (the Plateau comparison's hit), then 23 s of tail; pad,
  piano, drums, lead and keys from `renders/_material` at their own level and +6 dB (hot: pad and piano peak −1 to 0
  dBFS), 8 s of tail after. BLEND 1, TONE / SIZE / MOTION noon, WEAR 0, DEPTH 0, NATURAL, unless stated. The owner's
  settings: CANYON, WEAR 0.3, MOTION 0.25 or 0.75. DECAY 0.2, 0.3, 0.5, 0.7, 0.85 and endless.
- **Measures:** band power by FFT brick wall (octaves 63-2k, the owner's 200-500 and 500-1k, the reference 1-4 kHz),
  wet over dry, minus the reference's: the tail's colour against the input. The Plateau comparison's own figure, (63 +
  125)/2 − 1 kHz, where it's quoted. Bursts: the whole tail and three windows; Schroeder T60 per octave (−5 to −25 dB).
  A part's share of a band: as built minus the control (both renders are deterministic), its power under the band's.
  Narrow peaks: Welch PSD of the tail (8192 points, 5.9 Hz), each bin over its third-octave median. The envelope range:
  50 ms band levels while playing, p95 − p10.
- **Linearity:** the pink burst's tail colour is the same at −30 and −6 dBFS to 0.1-0.2 dB in every SPACE and DECAY [M]
  (endless HALL and CANYON differ 1-2 dB, the floor governor's level): nothing level-dependent is shaping the bass on
  normal material.
- Scripts in the session's scratchpad (not kept, as the brief asked: measurement, no page).

## 3. The numbers

**The Plateau comparison's figure, split by material** (PLATE, (63 + 125)/2 − 1 kHz, wet over dry, dB) [M]:

| DECAY | pad | piano | drums | lead | mean of 4 (the comparison's) | mean without the lead |
|---|---|---|---|---|---|---|
| 0.3 | −0.3 | −1.5 | −1.1 | +0.5 | −0.6 | −1.0 |
| 0.5 | +0.6 | −2.6 | −0.5 | **+12.3** | +2.5 | −0.8 |
| 0.7 | +1.0 | −3.0 | +0.4 | **+24.4** | +5.7 | −0.5 |

The same, every SPACE (mean of pad, piano, drums; one tank = `IV_STILL_LOWS=0`; the lead's wet 63 Hz under its wet
1 kHz, x² off in brackets) [M]:

| SPACE, DECAY | 4-material mean | pad/piano/drums | one tank | lead's 63 Hz under its 1 kHz |
|---|---|---|---|---|
| PLATE 0.2 / 0.5 / 0.85 | −0.8 / +2.5 / +7.1 | −1.0 / −0.8 / −0.4 | (no still lows) | 58 / 44 / 27 dB (58 / 58 / 58) |
| HALL 0.2 / 0.5 / 0.85 | +1.4 / +5.2 / +8.1 | +0.2 / −1.2 / −1.6 | +1.3 / +0.6 / +0.4 | 50 / 29 / 20 dB (60 / 58 / 56) |
| CANYON 0.2 / 0.5 / 0.85 | +2.5 / +4.1 / +7.2 | +1.1 / +0.8 / +1.1 | −0.1 / −0.3 / −0.3 | 50 / 43 / 30 dB (57 / 57 / 54) |
| endless PLATE / HALL / CANYON | — / +0.7 / +2.7 | — / −0.4 / +0.2 | — / +2.0 / −0.7 | 53 / 53 / 47 dB (the same: x² is out) |

At endless the lead's small sub-bass is there with the x² off too [I: endless holds its lows while the highs fade
(ADR 0008), so the dry lead's own −95 dBFS lows accumulate]; it wasn't traced further.

**The pink burst's whole tail** (lows 44-177 Hz / 200-500 / 500-1k, each re 1-4 kHz, wet over dry, dB; −6 dBFS) [M]:

| DECAY | PLATE | HALL | CANYON | CANYON, WEAR 0.3, MOTION 9 | CANYON, WEAR 0.3, MOTION 3 |
|---|---|---|---|---|---|
| 0.2 | −0.3 / +0.2 / +0.4 | −1.3 / +0.2 / −0.1 | +0.5 / +0.8 / +0.8 | +0.4 / +0.7 / +0.5 | −5.4 / −1.0 / +2.2 |
| 0.5 | +0.4 / +0.7 / +0.7 | −0.8 / −0.2 / +0.1 | +0.3 / +0.1 / +0.4 | +0.2 / 0.0 / +0.3 | −5.5 / −1.7 / +2.1 |
| 0.7 | +1.2 / +1.4 / +1.3 | −0.3 / +0.3 / +0.3 | +1.8 / 0.0 / +0.5 | +1.6 / −0.1 / +0.5 | −4.4 / −2.0 / +2.0 |
| endless | +2.4 / +2.6 / +2.4 | −1.0 / −0.1 / +0.6 | +4.3 / +2.8 / +1.0 | +4.5 / +3.0 / +0.9 | −1.8 / +0.3 / +1.8 |

PLATE's rise is everything under 1 kHz together (the 4 kHz shelf takes the 1-4 kHz reference down faster), not the
bass alone. MOTION at 3 o'clock (its right side, the radio band) thins the lows 4-6 dB, as designed [I]. Endless CANYON's +4.3 is the still
lows (+0.9 with one tank).

**Parts switched off one at a time** (hot pad and piano, +6 dB; lows / 200-500 / 500-1k re 1-4 kHz against the dry;
the change from as built, dB) [M]:

| Part off | PLATE 0.7 | HALL 0.7 | CANYON 0.3, owner's | endless CANYON, owner's |
|---|---|---|---|---|
| x² (1) | 0.0 | +0.3 / +0.2 / +0.2 | 0.0 | 0.0 (faded out there) |
| loop clip (2) | 0.0 | 0.0 | 0.0 | 0.0 |
| TONE's bell (4) | +0.3 to +0.5 (and −1.8 to −3 dB of level: its noon make-up) | 0.0 | +0.2 to +0.5 | 0.0 |
| TONE's tilt (8), 20 Hz HP (32) | 0.0 | 0.0 | 0.0 | 0.0 |
| leveler + limiter (16) | +0.3 to +0.5 (level +1.1 to +1.3) | 0.0 | +0.2 to +0.5 | 0.0 |
| wet lift (64), make-up (`IV_DECAY_MAKEUP=0`) | ≤ ±0.4 (level only) | ≤ ±0.2 | ≤ ±0.6 (through the leveler) | 0.0 |
| one T60 for every band (128) | −0.5 to −0.8 | −0.2 to −0.5 | 0.0 | 0.0 |
| still lows (one tank) | — | pad +0.8, piano **+2.9** | pad −0.8, piano **−2.8** | pad +0.5, piano −1.2 |

Every post-loop gain (the make-up, the lift, the Neve's make-up) is one number for all frequencies: it can't tilt the
bass against the mids [I, and the table agrees]. TONE's bell at noon is flat by design (its +3 dB make-up only).

**The owner's low-mids on hot playing** (the 50 ms envelope's range, p95 − p10, dB: smaller means flatter; as built →
no guards) [M]:

| Material | 200-500 Hz | 500 Hz-1 kHz | 1-2 kHz |
|---|---|---|---|
| HALL, SHIMMER, DECAY 0.75, lead at −6 dBFS (demo 06-like) | 40.4 → 41.5 | 28.8 → 30.4 | 26.8 → 28.5 |
| PLATE 0.7, pad at −1 dBFS | 46.0 → 47.3 | 48.6 → 50.1 | 54.4 → 54.5 |
| PLATE 0.7, keys at −1 dBFS | 48.5 → 49.1 | 47.8 → 46.9 | 56.1 → 56.2 |
| endless CANYON, owner's, keys / pad at −4 dBFS | 8.4 → 8.4 / 7.2 → 7.2 | 6.1 → 6.2 / 6.8 → 6.8 | 7.3 → 7.4 / 5.7 → 5.8 |

The guards (now the leveler; the clip is out of reach) still hold hot long PLATE and HALL tails 1.1-1.7 dB flatter in the
low-mids and mids on the lead and the pad (keys mixed: +0.6 / −0.9); the owner's own settings, nothing. On the demo 06-like lead the x² also lifts 1-2 kHz 1.5 dB and puts a
sub-bass 17 dB under the 200-500 Hz body (−39.5 dBFS against −73.8 with the x² off): there the x² is the largest
colour in the low end.

## 4. How established reverbs handle the bass as the decay grows

- **Dattorro** (1997, "Effect Design Part 1", JAES 45(9)) [S]: one decay gain for the whole tank and a one-pole
  low-pass ("damping") in each branch. The lows decay with the decay gain alone; nothing on the output corrects the
  balance, so a darker tank leans to the lows. Plateau follows this [I: linear, from the comparison note].
- **Jot & Chaigne** (1991; Jot, ICMC 1997; Smith, PASP, "Tonal Correction Filter") [S, `docs/research/dsp-audit.md` F4,
  `fuller-tail-2026-11-05.md`]: an absorbent filter on each line so every frequency's T60 is independent of the line's
  length, then a **tonal correction filter** on the output, about 1/√T60(f), because a band's energy grows with its T60:
  without it a band that rings 1.5× longer sits 1.8 dB louder.
- **Lexicon (Bass Multiply with its Crossover), Valhalla (VintageVerb's Bass Multiply and Crossover; Room's low
  multiplier), Strymon's and Eventide's low decay** [K; Lexicon and Supermassive's Libra in `dsp-audit.md`]: the lows get
  their own decay ratio, set by the player; their level then follows that ratio by Jot's rule, uncorrected, as a sound
  choice (a longer bass is meant to bloom).
- **A nonlinearity in a loop** [S, ADR 0061]: the practice is a DC blocker where they meet (Rings, Smith's DC blocker,
  Dal Santo et al. 2026); ours takes the mean off what the saturation adds (40 Hz), so the infrasonic part is gone, but
  difference tones above 40 Hz stay and recirculate. I found no published reverb that runs even harmonics inside the
  tank on every pass [I: tape and BBD echoes saturate in the loop, but their repeats are few].

**Which ours follows** [I]: Jot's absorbents (a first-order shelf per line: 4 kHz PLATE, 6 kHz HALL, 2.5 kHz CANYON and
the still lows) with no tonal correction filter (`dsp-audit.md` F4, still open), and a broadband make-up across DECAY
(Jot's correction at a single frequency). With the T60s matched within 17 % that costs the bass under 1 dB. Two things
are ours alone: the still-lows tank in HALL and CANYON (Barr's dual-band idea, ADR 0052, with CANYON's +2 dB), and the
x² on every pass, which no linear reverb has and which grows with the tail's length.

## 5. Fix directions (none built)

**A. Leave the sound; correct the comparison's headline.** [I]
- *Musically:* nothing changes. The long tails' bass on music with bass is level with the dry, like Plateau's.
- *Cost:* 0 B, 0 CPU. A line in the Plateau note: the lows figure excludes bass-less material, or quotes it apart.

**B. Keep the Neve's difference tones out of the bass.** Raise the corner of the saturation's mean (`Era.h`, now 40 Hz)
or give the x² term its own one-pole high-pass before it's added, at about 120-200 Hz.
- *Musically:* the faint sub-bass under a lead or a high pad on a long tail goes (−20 to −30 dB under it today, the most
  in HALL); the Neve's warmth on the notes themselves stays (its 2f harmonics above the corner pass); music with bass
  unchanged (the products are 18-40 dB under there). The question: "on a long HALL, should a bass-less lead grow a
  shadow underneath, or stay clean?"
- *Cost:* the corner alone is a constant: 0 B, 0 CPU, but it also returns the clip's shaving below the corner (the
  clip is unreachable on today's material, so likely moot; to check on a hot endless tank) [I]. The x²-only high-pass: one
  state and two multiply-adds per line per sample (PLATE 2 saturations, HALL / CANYON 8 lines and the still lows' 8 at a
  quarter rate: about 0.1-0.2 % of the M7 [I]), flash about 20-60 B in the shared `saturate` [I], inside the 260 B left.
- *Prototype:* the x² share per band before and after, the goldens' moved cards, a page with 2-3 corners on the
  lead, keys and the demo 06-like card.

**C. Hold the x² steady across DECAY.** Scale the Neve's share down as the tail lengthens (as it already fades across
the infinite crossover), so the injection per pass times the passes stays about constant.
- *Musically:* a long tail keeps the same amount of Neve colour as a short one instead of piling it up; also removes the
  1-2 kHz lift on hot long HALL. Short tails unchanged.
- *Cost:* a multiply in the control chunk from the T60 the Engine already has: about 20-40 B [I], CPU ~0.
- *Prototype:* the same measures; plus an endless-crossover check (its fade must still meet this one).

Not a fix direction but on the list for the owner's ear: **CANYON's still lows' +2 dB** (ADR 0052's amendment) is the one
true bass lift with long tails here (+0.8 to +2.8 dB); a constant, 0 B, if he ever finds CANYON boomy. And the leveler's
1.1-1.6 dB on hot long PLATE / HALL tails is the last of the guards' "build-up"; his D pick on `renders/headroom` was made
hearing it.

## 6. Not checked

- The module itself (desktop only); a subwoofer; the owner's ears on any of it.
- Demo 06 itself (its source needs the site's demo builder): the demo 06-like card is the lead at −6 dBFS with demo
  06's SPACE, ONSET and DECAY.
- v1.0.82's whole output stage: `IV_BASS_SATC=1.2` restores its clip, not its instant limiter, so the old build-up isn't
  re-measured here (the headroom note has it).
- The endless lead's small sub-bass with the x² out (inferred above, not traced).
- Frequencies under 44 Hz (the 20 Hz high-pass and the sub-rumble fix own those, ADR 0061).

## 7. Gates

- ctest (`build-bb`, the hook in): **100% tests passed out of 30**; `tools/same_render.py` against 1e0a143's renderer with no hook set: **SAME 60/60**.
- Firmware, clean `firmware/build`: release **112,380 B, byte-identical** to `dist/lap-v1.0.83-1e0a143/sublustris_versio.bin`;
  profile 127,032 B byte-identical to its pair; m0test 83,556 B.

## 8. Prototype B and C, and the page (renders/bass_fix)

The owner asked to hear directions B and C against today's build. They sit behind a desktop-only hook,
`IV_BASS_FIX="bits[:hz[:tRef[:power]]]"` (Engine::setBassFixPrototype; ':' or ','). A release defines neither the hook
nor `IV_BASS_FIX`, so the firmware is v1.0.83's byte for byte. A sizing build defines `IV_BASS_FIX` (and `_HZ`, `_TREF`, `_POW`).

| Version | Hook | What changes |
|---|---|---|
| A_today | none | v1.0.83 |
| B1_mean_200 | `1:200` | LoopEra's mean at 200 Hz, not 40 Hz: everything the saturation adds (the x² and the clip's shaving) loses what's under 200 Hz |
| B2_x2_hp_200 | `2:200` | the x² term alone through a 200 Hz one-pole high-pass before it's added (the 40 Hz mean stays) |
| C1_gentle | `4:150:2.3:1` | `even` × (2.3 s / T60) once T60 > 2.3 s |
| C2_matched | `4:150:2.3:2` | `even` × (2.3 s / T60)² |

**Picking the corner (B).** On the bass-less lead on long tails, the change at 63 Hz against A:
- 120 Hz: −5 to −6 dB
- 150 Hz: −6 to −8 dB
- 200 Hz: −8.6 to −10 dB, and −4 to −5.5 dB at 125 Hz

Nothing above 250 Hz moves at any of them, so the page uses 200 Hz. B+C isn't on the page: C already takes out most of what B does.

**What the page measures** (whole file, change from A, `renders/bass_fix/_verify.txt`):

| Card | B1 / B2 at 63 Hz | C1 / C2 at 63 Hz |
|---|---|---|
| Lead, long PLATE | −8.5 / −9.7 | −15.3 / −29.0 |
| Lead, long HALL | −8.7 / −8.0 | −17.5 / −20.7 |
| SHIMMER lead, HALL | −9.2 / −9.9 | −20.0 / −33.3 |

- Keys in HALL: −0.6 dB at 63 Hz for every version.
- Real piano, long PLATE: 0.0 dB.
- Endless CANYON: every version is A bit for bit (the x² has already faded out at endless).
- Short PLATE (0.3): C is A bit for bit; B is −3.6 dB at 63 Hz on a −80 dBFS floor.
- 250 Hz–4 kHz: within 0.1 dB everywhere.
- On long HALL, C also removes the x²'s slight 1–2 kHz lift (about 2 dB in-band).

**Safety** (`tools/pages/bass_fix_checks.py`: **checks: pass**):
- Hot endless PLATE, HALL and CANYON, NATURAL and SHIMMER, pink noise at −12 and −6 dBFS RMS, 100 s held, wet and raw:
  - The worst over A is +0.2 dB raw and +0.06 dB as heard (B1).
  - Held growth is at most +0.49 dB, the same as A.
  - Sub-20 Hz energy is at most +0.2 dB over A.
- Freeze and paint: never over A; clicks within 1 dB of A's.
- DECAY, SIZE, SPACE and WEAR moves: the worst 1 ms click frame is within 3.0 dB of A's. The worst case is C on HALL SIZE flicks, where A itself reads 10–13 dB. The C−A difference is 14–24 dB under the wet, and its worst frame isn't at a move. So this is judged noise in the metric, by inference.
- `tools/energy_check.py` (135 settings and 10-minute holds) passes for all four hooks. B is never more than 0.04 dB over A.

**Size and CPU** (release, clean builds; the budget is 112,640 B):

| Build | Release | Change | Within budget |
|---|---|---|---|
| Control | 112,380 B | | yes |
| B1, as the macro build | 112,516 B | +136 | yes |
| B2 | 112,668 B | +288 | **no, 28 B over** |
| C, power 1 | 112,612 B | +232 | yes |
| C, power 2 | 112,620 B | +240 | yes |

- A B1 shipped as just the constant 40 → 200 should cost about 0 B (not built).
- CPU is estimated, not lapped:
  - B1: 0.
  - B2: one state and two multiply-adds per line per sample, about 0.1–0.2 % of the M7.
  - C: once per control chunk, about 0.

**Gates** (with the prototype in):
- ctest **100% tests passed out of 30**.
- same_render with no hook set: **SAME 60/60** against 0ba3aa2's renderer. 0ba3aa2 is itself SAME 60/60 against 1e0a143 (§7).
- Firmware, clean `firmware/build`: release 112,380 B and profile 127,032 B, **byte-identical** to `dist/lap-v1.0.83-1e0a143`; m0test 83,556 B.
