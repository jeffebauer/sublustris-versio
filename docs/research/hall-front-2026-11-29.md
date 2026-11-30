# HALL: speaking sooner, and its width (29 Nov 2026)

Prototype for suggestions 3 and 4 of `plateau-compare-2026-11-29.md`: a HALL that speaks sooner, and HALL's width.
Branch `proto/hall-front`, off `beta/player-feedback` 1e0a143 (v1.0.83). Desktop only: the Renderer's `IV_HALL_FRONT`
hook (`Engine::setHallFrontPrototype`, `Fdn::setFrontPrototype`, all under `#ifndef IV_FIXED_VOICINGS`), so the firmware
is byte-identical. The page is `renders/hall_front` (`tools/pages/hall_front.py`); the measurements are
`tools/pages/hall_front_measure.py`, the checks `tools/pages/hall_front_checks.py`. Nobody has listened yet.

## In short

- **The width is the bass, by design.** Band by band on stereo music HALL's left and right are as unrelated as PLATE's
  from 500 Hz up (correlation within ±0.05 above 1 kHz at every DECAY and SIZE measured). They lean together only below
  300 Hz: 0.66-0.92 at 63 Hz, 0.67-0.75 at 125 Hz, 0.26-0.45 at 250 Hz, 0.12-0.18 at 500 Hz. That is the still low
  tank keeping 0.30 of its side signal (ADR 0052, the owner's pick: a bass note can't lean to one side). With the low
  tank off (`IV_STILL_LOWS=0`) HALL's broadband correlation on the same music is 0.00, PLATE's 0.07. So the 0.40 on the
  Plateau page is all bass, and the lows are left alone, as the brief asked. There is no narrowness above it to widen.
- **The bloom is how the tank starts.** HALL's first sound arrives at once but quietly (the first 10 ms 22 dB under the
  loudest 80 ms window) and builds as the eight lines come back; it's loudest about 77 ms after a hit at SIZE noon, 170 ms
  at SIZE 4 o'clock. Its early taps are laid "louder the later" (`kEarlyTapLow` 0.3), which is a bloom by design.
- **Options, from today's bloom to as up front as PLATE**, on the page: B re-lays the early taps (equal, in each line's
  first half), C and D add the tank's input straight to its output, each side the other side's (PLATE's early tap,
  ADR 0050), at two levels, and E and F do the same with each side's first sound at its own time (4.3 / 11.9 ms), the one
  width change that doesn't touch the bass. E and F don't measure wider on music than D and C (below): their difference
  is when the first sound arrives, not how wide the tail is.
- **Flash:** B fits (+40 B). C or D fits written lean (+208 B, 52 B left). E or F doesn't as tried (+360 B, 100 B over).

## 1. Research: how established halls start and spread

Sources (the research subagent's fetches of valhalladsp.com, CCRMA and the IoA failed; these rest on the posts' and papers'
abstracts and summaries plus what is well known of them. Check before an ADR leans on a detail):

1. **Valhalla Room's early section is separate and parallel; "Early Send" sets how much of it also feeds the late tank.**
   Early Size 10-50 ms with full send gives a dense, quick late reverb; 150 ms or more a slow onset. Sean Costello,
   "ValhallaRoom: The Early Controls" (https://valhalladsp.com/?p=773), "Early Reflections versus Early Energy"
   (https://valhalladsp.com/?p=746). Costello treats the early part as early *energy* (a diffused build-up), not modelled
   reflections. → An early stage of 10-50 ms that goes to the output (and into the tank) is how a hall speaks at once.
2. **Dattorro takes each output from several points inside the tank, a different set and signs per channel.**
   J. Dattorro, "Effect Design Part 1: Reverberator and Other Filters", JAES 45(9), 1997
   (https://ccrma.stanford.edu/~dattorro/EffectDesignPart1.pdf). Taps early in the tank's delays are why a plate speaks in
   about 30 ms; different taps per side are its width. (Our HALL's early taps are this; PLATE's early tap, ADR 0050.)
3. **Lexicon treats bloom versus attack as the player's shape.** The 960L's Shape moves the late onset from abrupt to
   gradual and Spread stretches it (https://www.manualslib.com/manual/381897/Lexicon-960l.html?page=64); the 480L's Random
   Hall has the same family. A peak at 77 ms is a "high Shape" hall: valid, a voicing choice, so it belongs on a page.
4. **Moorer and Gardner split a reverb into early reflections from a tapped delay line, straight to the output, and a late
   reverberator after them.** J. A. Moorer, "About This Reverberation Business", Computer Music Journal 3(2), 1979;
   W. G. Gardner, "Reverberation Algorithms", in Kahrs & Brandenburg (eds.), *Applications of DSP to Audio and Acoustics*,
   1998. [recalled] Concert halls the listeners rate highly have an initial time-delay gap of about 20 ms or less
   (Beranek), which is where E and F put their first reflection (4-12 ms after the dry, plus DEPTH's predelay).
5. **An FDN alone builds its density over its mean line length.** S. Schlecht & E. Habets, "Feedback Delay Networks: Echo
   Density and Mixing Time", IEEE/ACM TASLP 25(2), 2017. With 35-260 ms mean lines a peak at 50-170 ms is what the tank
   alone does; the first 5-40 ms has to come from an early stage (input diffusion or taps). G. Luff, "Let's Write a
   Reverb" (Signalsmith, 2021, https://signalsmith-audio.co.uk/writing/2021/lets-write-a-reverb): the diffuser builds the
   density, the loop the decay, so the diffused input is itself a usable early sound (what C-F send out).
6. **Width: what drives envelopment is late energy that's decorrelated between the ears, including the lows.**
   D. Griesinger, "Spaciousness and Envelopment in Musical Acoustics", AES 101st Convention, 1996; "Spatial Impression and
   Envelopment in Small Rooms", AES 103rd, 1997 (spaciousness below 500 Hz depends on the phase relation of the direct and
   reverberant sound). So our centred bass trades envelopment in the lows for a steady, centred bass: a choice the owner
   made by ear (ADR 0052). Costello (ValhallaPlate's Width; KVR threads) warns that left and right made different by delay
   or allpasses colour the mono sum; hence the mono fold numbers below.

What it means here: (a) the onset is an early stage's job, at 0-40 ms, sent straight out (C-F), helped by early taps that
aren't held back (B); (b) bloom against attack is a shape to offer, not a fault to fix; (c) the width measured as "narrow"
is the deliberate centred bass, and the parts that set a hall's envelopment above it are already decorrelated.

## 2. Width, measured band by band

Wet only (BLEND full), DEPTH 0, TONE noon, MOTION noon, NATURAL; music = mean over pad, piano, drums (12 s + 4 s tail);
mono source = the lead. Correlation per octave (0 = unrelated, 1 = the same both sides). Measured 29 Nov 2026 on 1e0a143's
sound (hook off; `hall_front_measure.py width`).

| Music | 63 | 125 | 250 | 500 | 1 k | 2 k | 4 k | 8 k | broad | mono fold |
|---|---|---|---|---|---|---|---|---|---|---|
| HALL DECAY 0.3, SIZE noon | 0.89 | 0.67 | 0.34 | 0.13 | 0.02 | 0.05 | 0.04 | 0.04 | 0.47 | −1.4 |
| HALL 0.5, noon | 0.91 | 0.73 | 0.26 | 0.18 | 0.02 | 0.03 | −0.01 | 0.01 | 0.47 | −1.4 |
| HALL 0.8, noon | 0.92 | 0.72 | 0.31 | 0.15 | 0.01 | 0.03 | 0.01 | 0.01 | 0.47 | −1.4 |
| HALL endless, noon | 0.92 | 0.73 | 0.26 | 0.12 | 0.02 | 0.03 | 0.00 | 0.05 | 0.45 | −1.5 |
| HALL 0.5, SIZE 0.15 | 0.43 | 0.74 | 0.45 | 0.13 | −0.01 | 0.03 | −0.01 | 0.02 | 0.50 | −1.3 |
| HALL 0.5, SIZE 0.9 | 0.66 | 0.75 | 0.39 | 0.15 | 0.01 | −0.01 | 0.02 | 0.01 | 0.48 | −1.4 |
| **HALL 0.5, low tank off** | 0.18 | −0.03 | −0.10 | 0.09 | 0.01 | 0.03 | −0.01 | 0.01 | **0.00** | −3.0 |
| PLATE 0.5 | −0.10 | −0.06 | 0.14 | −0.05 | −0.02 | −0.05 | −0.08 | 0.02 | 0.07 | −2.7 |
| PLATE 0.8 | 0.02 | −0.02 | 0.09 | −0.10 | 0.02 | −0.05 | −0.06 | 0.02 | 0.10 | −2.6 |
| CANYON 0.5 | 0.65 | 0.53 | 0.32 | 0.07 | 0.02 | 0.01 | 0.00 | 0.00 | 0.29 | −1.9 |
| CANYON 0.8 | 0.70 | 0.64 | 0.36 | 0.08 | 0.01 | 0.01 | 0.00 | 0.01 | 0.38 | −1.6 |

- **On the mono lead** HALL's mids and highs are unrelated too (±0.1 from 500 Hz up; broadband 0.04-0.24), and its mono
  fold is −2.1 to −2.8 dB, near the −3 of two unrelated channels. PLATE on the same lead leans anti-phase at 250 Hz (−0.89)
  and folds to −4.7 dB. The lead has little below 200 Hz, so its 63-125 Hz figures are noise.
- **On a centred click** (the first 80 ms against 80-500 ms) HALL's first moment sits at 0.1-0.3 from 1 kHz up, the
  centred start ADR 0039 chose, and its later part at 0 ± 0.03. The lows lean together in both, as on music.
- **Why the lows read so high**: the low tank's output keeps 0.30 of its left-right difference (`kHallLowsWidth`), and
  below 300 Hz music carries most of the power, so the broadband figure follows the bass.
- **Prototyped and rejected, not on the page:** narrowing the low tank only below 150 Hz or 100 Hz (a one-pole on its side
  signal, `IV_HALL_FRONT=-1,1,0,150`). It took the broadband figure from 0.47 to 0.27 / 0.20 by un-narrowing 125-250 Hz
  (0.73 → 0.27 / 0.12 at 125 Hz), and at SIZE 0.15 and 0.9 the 63 Hz band swung to −0.05 / 0.28: ADR 0052's leaning bass
  notes (80-240 Hz) come back. That is the bass the brief said to leave alone.

## 3. The onset, and the options

One centred click, wet, DEPTH 0, HALL DECAY 0.4 unless said (`hall_front_measure.py onset`): the peak (1 ms power of the
mono sum, ms after the click), C80 (0-80 ms over 80 ms-3 s, dB), the start's spikiness (excess kurtosis 20-120 ms after the
first sound, as the Plateau note: 0 smooth; Plateau's 2x was 9.2), and the build-up: each window's power re the loudest of
0-10 / 10-20 / 20-40 / 40-80 / 80-160 / 160-320 ms.

| Version (`IV_HALL_FRONT`) | Peak ms, SIZE noon / 0.15 / 0.9 | C80 noon / 0.15 / 0.9 / DECAY 0.7 | Spiky | Build-up, SIZE noon |
|---|---|---|---|---|
| A today | 77 / 89 / 170 | −13.9 / −10.7 / −20.1 / −17.8 | 3.1 | −22 −16 −12 −5 0 −2 |
| B taps sooner (`1,0.5,0,0`) | 77 / 117 / 170 | −11.1 / −9.9 / −12.2 / −15.3 | 1.4 | −14 −10 −6 −3 0 −2 |
| C speaks sooner (`1,0.5,2,0`) | 59 / 2 / 2 | −8.2 / −7.6 / −7.0 / −12.4 | 0.7 | −5 −2 −1 −2 0 −2 |
| D up front (`1,0.5,4,0`) | 2 / 2 / 2 | −4.2 / −4.1 / −2.1 / −8.5 | 0.8 | −4 0 0 −3 −4 −6 |
| E up front, wide (`1,0.5,4,0,4.3,11.9`) | 30 / 26 / 30 | −4.3 / −4.1 / −2.4 / −8.6 | 0.8 | −8 −3 0 −2 −4 −6 |
| F sooner, wide (`1,0.5,2,0,4.3,11.9`) | 77 / 67 / 170 | −8.2 / −7.5 / −7.1 / −12.5 | 0.6 | −9 −4 −1 −1 0 −2 |
| PLATE (for reference) | 2 | −3.0 | 4.3 | −6 −2 −1 0 −3 −5 |

- **What each is.** `tapLow`: HALL's early taps' gain at a line's start (0.3 as built, rising to 1 at its end; 1 = all
  equal, at the same early energy: the layout's own normalisation). `fracScale`: their places along the lines × this
  (0.5: the first half). `direct`: the tank's diffused input added to its output, each side the other side's, × this (in the
  units of a tap on the line, before the tank's output gain; both tanks, so the bass's share is narrowed as the bass is).
  The spread: that input from a short ring of the input alone, 4.3 ms ago on the left, 11.9 ms on the right. CANYON's
  layout (4 taps) and PLATE are untouched: `same_render` with E on differs in the 20 HALL cases and the flips only.
- **Smoothness:** every version is smoother at the start than today (spikiness 0.6-1.4 against 3.1), far from Plateau's
  9-14 grain. D at SIZE 0.9 reads 2.5: the straight-in sound, a gap, then the first returns at 140-370 ms (its build-up
  −3 0 0 −4 −9 −8, a 1 dB rise after the dip). That's the card to listen to for a "slap before the tail".
- **Width of the new first moment:** above 1 kHz every version's first 80 ms is as unrelated as today (±0.1). At
  250-500 Hz C and D's first moment is 0.5 (the two sides' diffusers differ only by 7 % in length), E and F's 0.3-0.4.
  On music E and F are no wider than D and C (per-card correlations in `renders/hall_front/_verify.txt`; the bass
  dominates the figure), so they're offered for when the first sound arrives, a separate early reflection on each side,
  not as a wider hall.

**Loudness** (integrated, before the page's level match; `_verify.txt`): B-F against A, on the medium cards within
−0.5 to +0.8 LU; louder where the start matters most: drums in the short small hall +0.8 to +2.1, stabs at big SIZE +0.4
(B) to +2.3 / +2.5 (D / E); endless −0.4 to −0.5. A port would trim HALL by about the picked version's median.

## 4. Checks (`hall_front_checks.py`, `energy_check.py`)

- **Energy** (`energy_check.py --hook IV_HALL_FRONT=...`, 135 settings, every SPACE x SIZE x DECAY x MOTION): B passes
  (never more than +0.35 dB over today in any window). D and E "fail" 37 / 36 settings, at most +2.33 / +2.31 dB, and every
  one of those is the first window, while the noise burst plays: that's the straight-in sound itself. Window by window at
  the worst case (SIZE full, DECAY 0.5) D against today: +2.27, −0.02, −0.19, −0.17, −0.27 dB (B: +0.21 then the same
  tail). The tails match B's to 0.1 dB; no infinite tail grows (worst growth −0.39 / −0.40 dB). The direct is output only
  and never reaches the loop, so it can't add energy to it. C and F are the same paths at half the gain.
- **10-minute holds** (DECAY full, SIZE noon): HALL −18.7 to −18.6 dBFS and CANYON −18.1 to −17.9 with B, D and E alike:
  pass.
- **Endless holds played** (the pad 20 s then held 70 s, NATURAL and SHIMMER, at its level and +6 dB): every version holds
  at today's level within 0.6 dB (−20.8 / −14.7 / −20.7 / −14.6 dB RMS at 25-30 s against today's −21.2 / −14.9 / −20.1 /
  −14.0), rising at most +0.6 dB in a later window (today +0.9). C-F hold exactly as B: the direct is silent once the
  input is.
- **Clicks**, the worst 1 ms frame above 3 kHz, dB over its neighbours, L / R / mono, pad and drums, BLEND full, SIZE
  0.3 <-> 0.85, DECAY 0.4 <-> 0.95, SPACE HALL -> CANYON -> HALL and HALL -> PLATE -> HALL, FREEZE on and off: today's
  worst 11.5; B 11.6, C 11.9, D 11.7, E 11.0, F 11.1. The worst in every version is the pad at a SPACE flip (today's is
  HALL -> PLATE at 11.5; B-D's HALL -> CANYON at 11.6-11.9, +0.4 over today's 10.8 there). No gesture above 12.
- **Mono fold-down** of the wet on the page's cards: within ±0.5 dB of today in every version (E and F included); on the
  mono lead −2.5 to −2.7 dB against today's −2.9 (`renders/hall_front/_verify.txt`).
- **Gates:** hook off, `tools/same_render.py` against 1e0a143 SAME 60/60 (and SAME 60/60 with the hook at its as-built
  values). With E on: DIFFER 21 of 60, the 20 HALL cases and the flips; every PLATE and CANYON case SAME. ctest 100 % of
  30. Firmware byte-identical to 1e0a143 (release 112,380, m0test 83,556, profile 127,032 B; `cmp` on all three).

## 5. Flash

Built in a scratch copy of 1e0a143 with each option written as the firmware would carry it (behind a trial define, HALL only
through `Engine::applySpace`): release / profile against today's 112,380 / 127,032 B (budget 112,640; 131,072).

| Option | Release | Profile | Fits? |
|---|---|---|---|
| B (the taps' law and places: a branch in `layoutEarly`) | 112,420 (+40) | 127,072 (+40) | yes, 220 B left |
| C or D, as the prototype (B + the input kept per sample, added after the taps) | 112,644 (+264) | 127,360 (+328) | 4 B over |
| C or D, lean (B + the input added into the line sums' own loop, no arrays) | 112,588 (+208) | 127,304 (+272) | yes, 52 B left |
| E or F (B + the direct from a 512-sample ring per side; RAM +4 KB per tank) | 112,740 (+360) | 127,432 (+400) | 100 B over |

- The lean C/D adds the same sum in another order (float differences ~1e-7, the ADR 0050 precedent), and still needs a
  fade of the direct in a HALL <-> CANYON morph (the prototype rides it on HALL's early-tap share): about 20-40 B more [I],
  which the 52 B should hold.
- E/F would need about 100-150 B saved elsewhere, or the ring merged with the lean direct (one ring write per sample in
  the line-sum loop) [I]. Not found in this session.
- CPU: B none; C/D two multiply-adds a sample at the tank's half rate; E/F also two ring writes and reads [I], not measured
  on the module.

## 6. Not checked

- Nobody has listened; every "sounds like" is from numbers.
- The module: CPU, and the lean C/D's flash as a real port (the trial skipped the morph fade).
- SIZE moves with the direct while a morph runs (a HALL <-> CANYON move is in the click checks; a SIZE move during one is not).
- BLOOM with the options (the swell sits before the tank, so the direct follows it [I]); TONE and WEAR corners.
- The loudness trims a port would need.

## 7. The pick, eased and fitted (29 Nov 2026, later)

The owner on `renders/hall_front`: E on 7 cards (the hidden repeat the same), F on card 04 (the long, fully wet lead), and
"ease back on long tails". Built as `voicing::kHallFront*` (SpaceVoicing.h), `map::hallFrontTrim`, `Fdn::setFront` /
`runFront` and `Engine::applySpace`; the desktop runs it with `IV_HALL_FRONT=pick` (`Engine::setHallFrontPick`), the
firmware behind the sizing-only `IV_HALL_FRONT_FIX` (`make -C firmware all-variants HALL_FRONT_FIX=1`).

- **The easing.** The direct's gain is E's (4, in a tap's units) up to the knob's 0.60 (1 o'clock), a smoothstep on DECAY's
  scale (`map::decayScale`: 0.5813 to 0.6917) to F's (2) at 0.75 (2 o'clock, card 04's DECAY: F exactly), F on to the knob's
  0.92, then back to E across DECAY's own crossover to endless (`map::governorWeight`, linear over the knob's 0.92-0.95),
  E at endless (card 06 picked E: the pick renders E there to the bit). Cards 01, 02, 05, 07 (0.5-0.6) and 03, 08 (0.3, 0.4)
  sit at E. DECAY glides, and the gain follows the smoothed knob each block: no step. (A first try put the range on the
  knob's numbers, where the Engine reads DECAY's scale: card 04 landed at 2.67, not F. Fixed before anything was judged.)
  The other reading of "ease back" (stay at F at endless) is one line: drop the `fmax(..., gw)`.
- **The trim** (`map::hallFrontTrim`): the wet x (1 - (0.44 + 0.10 x SIZE) x (1 - smoothstep(DECAY's scale, 0, 0.75))):
  -5.1 dB at DECAY fully CCW and SIZE fully CCW, -5.9 at SIZE noon, -6.8 fully CW, -2.6 at 10 o'clock (SIZE noon), -1.0 at
  noon, none from the knob's 0.81. Fitted to today's BS.1770 loudness, fully wet, 6 sources (pad, piano, drums, lead, stabs,
  skank) x 7 SIZEs x 8 DECAYs, weighted against louder than today. Untrimmed, the pick ran +2 to +6 LU at short DECAYs; trimmed,
  the grid's mean sits within -1.8..+0.9 LU of today (+2.3 at DECAY fully CCW, SIZE full), the hot settings below today
  (drums at SIZE / DECAY 10 o'clock: mean -0.4; stabs at SIZE 4 o'clock, DECAY 0.4: -0.3). SIZE noon sits lowest (-1.0 to
  -1.6 at short DECAYs; why is not known: the untrimmed pick added least there too). On the confirm page's cards (against
  A, before the level-match): the long lead +0.29 LU (F +0.36), the pad at BLEND noon -0.78, the endless pad -0.45 (E), the
  drums at BLEND noon **+0.51** (E +2.11): with the dry in, the first answer adds in step with it (it is the dry 4-12 ms
  later), so a half-wet mix reads louder than the fully wet fit says.
- **A HALL <-> CANYON change.** The direct rides HALL's taps' share (`frontKeep_`: 1 on HALL's layout, 0 on CANYON's,
  sqrt(1 - share) through the morph, as the taps): on steady noise, it dips with the input at the flip (the morph's own
  dip, -27 dB for 100 ms), then fades over the morph's 1.5 s (-3 dB about 1.1 s in, gone by 1.7 s); into HALL it comes up
  over the same 1.5 s, and on the way it runs up to +4 dB over its settled level for about 0.4 s, as HALL's taps do there
  (CANYON's output trim still ramping down over them) [I: the taps' own swell not measured apart].
- **Checks** (final code): energy (`energy_check.py --hook IV_HALL_FRONT=pick`, DECAY 0.3 / 0.5 / 0.75 / 0.95): 19 HALL
  settings over 0.5 dB, every one only in the 0-2 s noise window (the direct itself, at most +1.66 dB at SIZE full and
  DECAY 0.95, E's gain); the tails after it within +0.09 dB, or lower where trimmed (-1.5 at SIZE full, DECAY 0.5); no
  infinite growth; the 10-minute holds pass (HALL -18.7..-18.6 dBFS). Endless holds (pad, NATURAL / SHIMMER, 0 / +6 dB):
  rise +0.2..+0.6 dB (A +0.4..+0.9). Clicks (pad and drums: SIZE, DECAY, SPACE to CANYON and PLATE, FREEZE, DECAY 0.5 <->
  0.8 across the easing, and a SIZE 0.3 <-> 0.85 move during a HALL <-> CANYON change): the pick's worst 10.7 dB, A's 11.5;
  the SIZE-in-a-change gesture 9.7 / 6.3 (A 9.6 / 6.2). Mono fold on the cards: the pick as E and F (-0.6 to -2.6 dB).
- **The firmware.** `IV_HALL_FRONT_FIX` builds the same code: HALL's tap layout (`layoutEarly`: all 1, in the lines' first
  half, as hoisted constants), the easing and the trim in `applySpace`, the ring (512 floats a side, the Engine's last
  member, DTCM +8,216 B) and `Fdn::runFront` (out of line, in flash at -Os: in `runBlock`'s mix it crowded the registers
  and overflowed ITCM). A renderer with the firmware's defines (`build-fw`: `IV_FIXED_VOICINGS IV_LEAN_LOOPS
  IV_HALL_FRONT_FIX`) matches the desktop's `IV_HALL_FRONT=pick` to the bit on 52 of same_render's 60 cases; the other 8
  (SHIMMER and the hunt cases in every SPACE) differ between the fixed-voicings and desktop builds anyway (the same 8 with
  the fix out). Against the same build without the fix, only the 20 HALL cases and the flips move.
- **Flash** (clean `firmware/build`, release / profile / m0test): 1e0a143 112,380 / 127,032 / 83,556. The fix alone cost
  +560 to +624 B (runFront 246, applySpace +130, layoutEarly +52, Engine::prepare +56, the Engine's members moving +44).
  Room found, the same maths (control-rate and set-up code at -Os, or one copy where two ran): `Drift::samplesFor` one
  shared -Os copy (it ran twice: -128), `Arena::take` -Os (about -48: Fdn::prepare -92, ExactLine::init +72),
  `Transport::prepare` and `Tilt::set` -Os (-88 together), `Engine::hysteresisSize` and `Engine::setParam` -Os (-80): this tree without the fix 112,044 / 126,688 /
  83,556 (-336 B), with it **112,628 / 127,264 / 83,556**: 12 B under the release budget. ITCM 63,888 / 64,512 B. The -Os marks
  are firmware-only (desktop builds ignore them), so same_render (SAME 60/60 hook off against 1e0a143) proves the source, not
  them: they rest on -Os keeping the same float operations (`-ffp-contract=off`, no fast-math), as every IV_SIZE_OPT does; the
  audit lap's HASH on the module (SIZESPIKE=5) is the check.

Not checked: the module (the HASH, CPU: runFront runs from flash once a block a tank); listening to the confirm page;
BLOOM, TONE and WEAR corners with the pick; the drums' half-wet +0.5 LU (a deeper trim would leave the fully wet quieter
than today).
