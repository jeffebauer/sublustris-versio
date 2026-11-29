# The wet's infrasonic rumble: the owner's "ear pressure" on the Shimmer melody demo (29 Nov 2026)

The owner, on the site's demo 06: "there's a subtle ear pressure when listening to this example" (v1.0.68 and v1.0.82
alike). Branch `proto/sub-rumble` (off `beta/player-feedback` 5da8c46), desktop renderer, hook `IV_SUB_RUMBLE`; page
`renders/sub_rumble`. Tags: **[M]** measured here, **[L]** literature or others' code.

## In one paragraph

Not the limiter (true peak −11.8 dBTP, the brief) and not SHIMMER's shifter. It is **the loop's own saturation
rectifying a hot tank** [M]. `LoopEra` (core/dsp/Era.h) adds the Neve's x² to every line (`kNeveEven` 0.12, always on,
faded only at endless and in a freeze) and takes the x²'s mean off at 5 Hz, then soft-clips. Two things leak: (1) the
x²'s level swell above 5 Hz (a one-pole at 5 Hz passes most of 1–20 Hz), and (2) when the tank runs into the clip's knee,
the clip shaves the x²-skewed wave more on one side, a DC step each pass that nothing removes; the loop holds its DC
(the design keeps it so endless tails keep their lows), so it builds into a drift under 1 Hz that grows over the clip.
SHIMMER and DECAY 3 make demo 06's tank hot; that's why 06 is the worst.

## The measurements against the control [M]

Demo 06's source and the site's settings (HALL, SHIMMER, DECAY 0.8, SIZE 0.7, WEAR 0, MOTION noon, 100 % wet). The site
sidecar says MOTION noon, not 1:30. "sub" = energy 0.5–20 Hz over the energy above 20 Hz, of the mono sum; bands in dBFS.

| 06, one change at a time | sub | < 1 Hz | 1–10 Hz | 40–80 Hz (rel) |
|---|---|---|---|---|
| dry lead | −55.3 | −84.8 | −69.6 | −69.6 |
| A, v1.0.82 | −28.8 | −43.4 | −42.7 | −27.6 |
| NATURAL (no shimmer) | −28.9 | −43.4 | −42.9 | −27.5 |
| tank modulation off (`IV_MOD_SCALE=0`) | −32.0 | | | −30.1 |
| even term off (`IV_SUB_RUMBLE=9`) | −40.0 | −70.3 | −50.7 | −42.4 |
| even off + NATURAL | −57.3 | −81.0 | −68.2 | −57.7 |
| even off + soft clip off (temporary probe) | −58.3 | −87.9 | −71.3 | −58.4 |
| soft clip off, even on (probe) | −26.8 | −62.8 | −38.9 | −24.8 |
| x² mean at 80 Hz instead of 5 (clip kept) | −37.2 | −45.4 | −47.3 | −32.0 |

So: the x² makes the 1–20 Hz swell (and the 40–80 Hz difference tones the dry lead doesn't have); the clip acting on the
x²-skewed wave makes the drift under 1 Hz (moving the x²'s corner alone leaves it at −45); SHIMMER only matters through
the clip (with the x² off, SHIMMER's remaining −40 goes when the clip goes too).

The other demos: **02 and 05** carry the piano recording's own rumble (the dry sources: −32.0 and −27.4 sub, the wet
−31.6 and −31.8), so the wet passes it on rather than makes it; the x² off changes nothing there. **10** (CANYON at
endless DECAY with WEAR swept 0→full→0): the dry has none (−112), the wet −34.6, all from WEAR's wet chain (texture off:
−48.3; its tape and its compander each add some, the tape's bias and the compander's x² term alone don't); the loop's x²
is faded out at endless. **01** (CANYON endless, WEAR off) has none (−55.5).

## How established designs deal with it [L]

- **A DC blocker where the nonlinearity meets the loop.** Mutable Instruments' Rings (`rings/dsp/string.cc`, MIT): the
  string's loop has a "curved bridge" (a rectifier-like nonlinearity) and a `dc_blocker_` (one pole at 1 − 20/fs, about
  3 Hz) on the loop signal, after it. Julius O. Smith, *Introduction to Digital Filters*, "DC Blocker": y = x − x₁ + R y₁,
  R ≈ 0.995 at 44.1 kHz, the standard guard in waveguide loops.
- **Even-order saturation makes DC; models take it off.** Our own console research (`docs/research/new-eras.md`,
  "the cheap model everyone uses", from Airwindows Console and common practice): an asymmetric curve x + k₂x² − k₃x³,
  then "a DC blocker (the x² term makes DC)". Pakarinen & Yeh, "A Review of Digital Techniques for Modeling Vacuum-Tube
  Guitar Amplifiers" (Computer Music Journal 33(2), 2009; cited from memory, not re-read for this note): asymmetric clipping shifts the bias with the level; real
  amplifiers' coupling capacitors are the high-pass that takes it off.
- **Nonlinear and shifting FDNs block DC per line.** Dal Santo, Pi, Prawda, Schlecht and Välimäki, "Shimmer Reverberation
  with Nonlinear Feedback Delay Networks" (DAFx26, §4.1; already in `review-2026-10-29.md`): a 76 Hz DC blocker after
  each in-loop shifter.
- **Plateau** (Valley Audio, GPL-3.0: reference only, no code; `plateau-vs-plate-2026-11-06.md`): 20 Hz DC blocks on
  both its input and its output.
- **Why we didn't just put a DC blocker in the loop:** the design rule in Era.h (and the overnight review's "not
  recommended") is that a filter in the loop takes its loss every pass, so an endless tail's lows drain. That rule holds;
  so B filters only what the saturation *adds*, never the line's own sound, the same idea as the x²'s own mean today,
  extended to the clip and moved up to 40 Hz.

## The options on the page

| | what | flash (release, clean build) |
|---|---|---|
| A | v1.0.82 | 112,628 B |
| B | at the source: `saturate` returns y − mean, y = softClip(x + ev·x²), mean a 40 Hz one-pole on (y − x); x never filtered | 112,308 B (−320: one branch-free path) |
| C | a 2nd-order Butterworth high-pass at 20 Hz on the wet (Simper's SVF, EraTexture's `EraSvf`), before TONE and the limiter | 112,860 B (+232: over the 112,640 budget alone) |
| D | B and C | 112,540 B (−88); profile 127,272, m0test 83,556 |

The sizes come from `IV_SUB_RUMBLE_FIX` (1, 2, 3), defined only for sizing builds (`make -C firmware ...
'TRIAL_DEFS=$(empty) -DIV_LEAN_LOOPS -DIV_SUB_RUMBLE_FIX=n'`). The hook-off renderer is the control: `tools/same_render.py`
SAME 60/60 against 5da8c46.

Per card (page renders, dBFS of the mono sum, whole file; `renders/sub_rumble/_verify.txt` has every line):

| card | < 10 Hz A / B / C / D | < 20 Hz A / B / C / D | 40–80 Hz A / B / C / D |
|---|---|---|---|
| 06 at BLEND 1 o'clock | −44.0 / −58.6 / −62.9 / −71.6 | −42.3 / −54.1 / −53.4 / −61.3 | −41.1 / −42.7 / −41.2 / −42.8 |
| 06 100 % wet | −42.1 / −56.9 / −61.5 / −73.0 | −40.4 / −52.3 / −51.7 / −59.9 | −39.2 / −40.8 / −39.3 / −40.9 |
| 02 freeze, paint | −69.0 / −69.4 / −79.5 / −79.4 | −56.2 / −56.5 / −60.9 / −61.2 | −51.6 / −51.7 / −51.6 / −51.7 |
| 05 bloom | −71.5 / −72.7 / −78.5 / −78.5 | −56.0 / −56.0 / −60.7 / −60.7 | −51.2 / −51.2 / −51.3 / −51.3 |
| 10 drone, WEAR swept | −52.3 / = A / −69.0 / = C | −51.2 / = A / −63.9 / = C | −29.1 / = A / −28.9 / = C |
| HALL keys + bass | −65.8 / −67.7 / −81.0 / −82.8 | −58.4 / −59.2 / −65.9 / −66.9 | −36.5 / −36.4 / −36.5 / −36.5 |
| CANYON keys + bass | −66.8 / −69.4 / −85.4 / −88.1 | −56.1 / −57.1 / −61.2 / −62.0 | −28.3 / −28.4 / −28.4 / −28.4 |

The largest 1 s running mean on 06 (the slow push on a cone): A −38.1 dBFS at BLEND, B −61.9, C −62.1, D −63.3. The
K-weighted level moves ≤ 0.1 dB on every card. On 10, B equals A to the bit: at endless DECAY the x² has faded out and
that tank never reaches the clip.

## The checks [M]

- **Energy:** input level (06's lead ×4 and ×0.03 into HALL SHIMMER), endless HALL / CANYON / PLATE after keys and bass
  (12–22 s and the last 10 s of 70 s), endless HALL SHIMMER hot, freezes (HALL, a hot PLATE): B, C and D hold the same
  level as A to within 0.1 dB in every case, and the 40–80 Hz band too. One finding in passing: today's **hot frozen
  PLATE gains sub over a minute** (A: −39.8 → −35.3 dBFS under 20 Hz); B −53.2 → −45.9, C −54.8 → −50.8, D −66.4 → −58.5.
- **Clicks:** 1 ms frames (> 3 kHz) over DECAY into endless and back, a WEAR sweep, SIZE flicks, a TONE sweep and freeze
  taps, in HALL, CANYON and PLATE with SHIMMER: the worst frame of each version is at the same moment as A's, and the
  worst over all is A 25.3, B 24.5, C 24.7, D 24.5 dB (TONE's sweep in CANYON). (The SPACE-flip case didn't flip, so it
  isn't counted.)
- **Not checked:** the module's CPU (B runs its mean at endless too, where today's x² path rests; C is two SVFs a sample
  on the wet, about 0.3 % of the M7 by estimate), and a lap. The lows' feel on a subwoofer is the owner's.
