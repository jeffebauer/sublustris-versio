# Headroom: the output limiter, the loop clip and the output LEDs

29 Nov 2026, on `proto/headroom` (off `proto/sub-rumble` fde7f2e, the sub-rumble fix D on in every render: `IV_SUB_RUMBLE=3`). The owner's notes:

- They picked a smoother limiter for this release: "the output limiter crackles on the loudest peaks when the reverb is driven hot".
- "In endless canyon, even when the input LEDs stay in the green, the output LEDs often sit in yellow. How would we tame this so there's more headroom for louder input signals? Ideally without changing the perceived wet/dry level?"
- From `renders/sub_rumble/crackle/`: "No limiter no loop sounds like a smoother reverb overall, with less resonant build-up in the low-mids/mids."

Page: `renders/headroom` (http://192.168.1.93:8766/headroom/). Hook: `IV_HEADROOM` (desktop only, `Engine::setHeadroomPrototype`). Script: `tools/pages/headroom.py`. Scratch measuring scripts were not kept; the numbers are below and in the page's `_verify.txt`.

## The short answer

- **At the owner's go-to settings there is headroom already.** Endless CANYON, WEAR 9 to 12, MOTION 9 or 3, SHIMMER on or off, with the input in the green (peaks −20 to −12 dBFS): the limiter takes nothing and the loop's soft clip never reaches its knee (the lines peak 4 to 11 dB under it). Played at a Eurorack level (10 V p-p, about −4 dBFS) the wet just touches the ceiling (−1.0 dBFS) and the limiter takes at most 0.04 dB. Endless CANYON's level follower already holds a hot tail down.
- **The yellow LEDs are the meter's scale.** The output LEDs are yellow from −12 dBFS and fully amber from −6 (`firmware/LedMeter.h`), after the −1.17 dB output trim. With the module's full scale at about ±8 V, yellow is about 4 V p-p and amber about 8 V p-p: ordinary Eurorack levels. A long tail on sustained playing is as loud as the dry or louder (lead +3.5 LU, pad +5.3 LU at −12 dBFS in) and peaks 9 to 11 dB over its own loudness, where the synth lead's dry peaks 4 dB over. So a wet as loud as the dry reads yellow. Rescaling the output LEDs would change what they show without touching the sound (a separate, zero-sound question for the owner).
- **Endless doesn't build hotter than finite while playing.** Against DECAY 0.80 (the tail endless plays as), endless sits +0.5 to +1.1 dB on a lead, −0.3 to +0.6 on a pad and on steady pink noise, second by second; it only rises after the playing stops (the hold, by design). The level is the long tail on sustained playing, not a make-up: DECAY's make-up at endless CANYON is −0.45 dB, the wet's lift 0, WEAR's make-up +0.2 dB (+0.75 with MOTION's radio band).
- **Where the limiter and the clip work is hot input into long, bright tails:** demo 06 (HALL, SHIMMER, DECAY 3 o'clock, a lead peaking at −6 dBFS, amber on the input LEDs) builds the wet to +3.9 dBFS before the limiter. The limiter takes up to 4.9 dB and acts on 90 % of samples (47 % by 0.5 dB or more: the LEDs' red); the loop's lines pass the clip's knee on 0.95 % of samples, by up to 6.5 dB.
- **B (a look-ahead limiter) removes the ticks** (14 → 0 on demo 06) at the same loudness, ceiling and release. **C** adds the loop clip 6 dB higher and the ceiling at the codec's real top: the fizz falls from 65 % to 37 % noise-like above 4 kHz (31 % with both off; the reverb's own 23 to 26 %). **D** adds a slow leveler on a hot wet: the limiter's 0.5 to 8 Hz wobble halves. **C fits in flash with 4 bytes to spare** (112,636 B); D doesn't.

## 1. Research

**How established units stage the wet against the output.**

- **Eurorack levels.** Audio is nominally 10 V p-p (±5 V); modules commonly swing hotter. Noise Engineering's Versio manuals give the input's clip point, "around 16 V peak to peak" (Desmodus Versio manual, https://noiseengineering.us/manuals/desmodus-versio/), so the codec's 0 dBFS is about ±8 V and a 10 V p-p signal peaks near −4 dBFS (see also `wet-loudness-2026-11-05.md` §6). The same manual on its reverb styles: LIM "a clean reverb, using limiting within the reverb tank to contain feedback", DST "slight saturation" instead. Nothing on output level or metering.
- **Mutable Instruments.** Rings runs its output through `stmlib::Limiter` with a per-model pre-gain (`rings/dsp/part.cc`). That limiter (`stmlib/dsp/limiter.h`) is a smoothed peak follower, not an instant one: `SLOPE(peak_, fabsf(s), 0.05f, 0.00002f)` (attack about 20 samples, release about a second at 48 kHz), gain `1 / peak_` above 1, then a fixed `× 0.8` (−1.9 dB) of headroom on everything. Clouds puts `SoftLimit(x) = x (27 + x²) / (27 + 9x²)` (a Padé tanh) in its feedback path (`clouds/dsp/granular_processor.cc`), and its manual says "soft-clipping occurs when the last LED is on". Beads sets its input gain automatically: "the input gain is chosen to leave some headroom, but in case of big level changes, a limiter kicks in", and each quality setting has its own feedback limiting, "from clean brickwall-limiting to grungy tape saturation" (Beads manual). So Mutable makes headroom at the **input** (a gain stage, automatic in Beads) and keeps the loop safe with a **soft curve**, with a **smoothed** limiter at the output.
- **Valhalla, Strymon.** Not checked for this note (no published figures found in the time; `wet-loudness-2026-11-05.md` §3 measured Valhalla's wet levels from the owner's takes: Room +2 to +3 LU over its dry, no limiting seen).

**Look-ahead against soft-knee peak limiting.**

- Giannoulis, Massberg & Reiss, "Digital Dynamic Range Compressor Design: A Tutorial and Analysis", JAES 60(6), 2012: the gain computer (hard or soft knee) feeds a level detector with attack and release; an instant attack is a hard step in the gain, and a step multiplied into the signal is broadband (their "smooth" detectors exist to avoid that). A soft knee only spreads the static curve; it doesn't stop the gain stepping on a fast peak.
- Zölzer (ed.), DAFX, 2nd ed., Wiley 2011, ch. 4 (nonlinear processing: limiters): a limiter that must not overshoot needs either an instant attack (and its distortion) or a **look-ahead**: delay the signal by the attack time so the gain is already down when the peak arrives. Mastering limiters use 1 to 5 ms.
- Our case: the ticks are today's instant drop (bypassing the limiter removes all 14 on demo 06). A look-ahead removes them without changing the static behaviour, so the loudness stays. A soft knee alone would lower the loudness under the ceiling (it starts earlier) and still step.

**Where headroom is made.** In every design above the clean level is set early (input gain, Beads' automatic gain) and the nonlinear guards (Clouds' feedback soft limit, Desmodus' LIM, the output limiter) are placed so normal playing doesn't reach them: they are last resorts. Our tank's clip is the same idea; its knee (0.84 of the line's normalised level) is low enough that hot, bright tails reach it every pass. Lowering the gain into the clip and raising it after (`eraIn` / `eraOut` in `Fdn.cpp`) is exactly the same as raising the clip's ceiling, so C does it with one constant.

## 2. Measurements (desktop, D on)

**The owner's settings** (endless CANYON, SIZE / TONE / DEPTH noon, WEAR 0.2 or 0.5, MOTION 0.2 or 0.8, SHIMMER or NATURAL; lead, pad, keys and stabs from `renders/_material`, peaks scaled to −20 and −12 dBFS; 64 renders, 100 % wet):

| | wet peak (dBFS) | output LEDs yellow or warmer | fully amber | limiter | loop over the knee |
|---|---|---|---|---|---|
| lead, −12 in | −6.4 to −1.8 | 96 % | 0 to 41 % | 0 | 0 (peaks −4.1 to −5.5 dB under it) |
| pad, −12 in | −8.5 to −7.6 | 55 to 75 % | 0 | 0 | 0 (−10.6 dB) |
| keys, −12 in | −9.5 to −8.6 | 6 to 19 % | 0 | 0 | 0 |
| stabs, −12 in | −13.8 to −12.5 | 0 | 0 | 0 | 0 |
| everything, −20 in | −21.5 to −7.6 | 0 to 38 % | 0 | 0 | 0 |

(LED shares here are before the output trim; the page's are after it.) At −4 dBFS in, the lead's wet peaks at −1.0 with MOTION 3 (the limiter's largest take 0.04 dB), every other material −2.6 to −6.9.

**Where the level comes from** (the lead at −12, limiter off, CANYON endless, WEAR 0.35, MOTION 3, NATURAL: peak −2.3 dBFS, −12.5 LUFS, +3.5 LU over the dry):

| change | peak | wet − dry (LU) |
|---|---|---|
| as above | −2.3 | +3.5 |
| SHIMMER on | −3.4 | +2.4 |
| MOTION 9 (tape) / noon | −5.1 / −4.6 | +2.7 / +2.9 |
| WEAR 0 | −1.5 | +3.5 |
| DECAY 0.80 / 0.70 / 0.50 (finite) | −4.6 / −3.9 / −3.6 | +0.7 / +0.6 / +0.2 (integrated over the file: endless holds after the playing) |
| HALL / PLATE endless | −2.9 / −3.5 | +2.8 / +2.1 |
| SIZE 1 / 0 | −1.8 / −3.8 | +4.2 / +2.9 |

MOTION's radio band (3 o'clock) adds about 2 dB of peak (its band-pass and over-modulation raise the crest; its 0.7 dB make-up trim). WEAR's stages take peaks off (−0.8 dB at 10:30). SHIMMER spreads energy and lowers the peak here. The long tail itself is the rest.

**Demo 06 with each guard off** (100 % wet):

| | LUFS | peak | ticks | fizz (noise-like > 4 kHz) | 200-500 / 500-1k / 1-2k Hz envelope range (p95 − p10, dB) |
|---|---|---|---|---|---|
| A today | −8.7 | −1.0 | 14 | 65 % | 7.7 / 6.5 / 5.8 |
| limiter off | −7.4 | +3.9 | 0 | 64 % | 9.0 / 7.0 / 6.5 |
| limiter and clip off | −6.3 | +6.3 | 2 | 31 % | 9.4 / 7.9 / 7.2 |
| clip off, limiter on | −8.3 | −1.0 | **101** | 44 % | |

- **The "resonant build-up" is the guards flattening the mids' rise and fall.** Between notes the 200 Hz to 2 kHz envelope moves 1.4 to 1.7 dB less with both on (the limiter most of it in 200-500 Hz, the clip the rest at 1-2 kHz): the mids don't fall back between notes, so they pile up. Spectral peakiness (narrow peaks over a 1/3-octave envelope, 200 Hz-2 kHz) doesn't change (7.8 vs 7.7 dB): it isn't a new resonance. The clip also adds 4.5 dB of products at 4-8 kHz (−53.2 vs −57.8 dB under the loudness).
- **Removing the clip alone makes the limiter worse** (101 ticks): the tank then runs 2.4 dB hotter into a limiter that steps. So the clip can only move with a smoother limiter.

## 3. The options (`IV_HEADROOM`, desktop)

- **A** today (D on).
- **B, a look-ahead limiter** (`dsp::SmoothLimiter`, `IV_HEADROOM=1`): today's limiter (down at once to what each sample allows, back over 0.2 s) runs on the wet as it comes in; the gain applied glides after it with a 0.27 ms one-pole (a fifth of the look); the wet comes out 64 samples (1.33 ms) late. The release moves so little in 64 samples that the glide is down within a few hundredths of a dB when the peak gets there; a clamp at the ceiling would catch the rest (in the prototype; left out of the firmware's sizing, measured never to matter). No instant drop. The dry isn't delayed: the wet gains 1.3 ms of predelay.
- **C, the open tank** (`IV_HEADROOM=13 IV_HR_CLIP=6`): B, plus the loop's soft clip 6 dB higher (ceiling 1.2 → 2.39, knee 0.84 → 1.68) and the limiter's ceiling at 0 dBFS (`kLimitCeilingHeadroom`; the module's output trim leaves −1.17 dB at the jack, the margin the −1 dBFS ceiling was meant to give before the trim existed). The closest safe version of the owner's "no limiter, no loop clip".
- **D, the open tank with a leveler** (`IV_HEADROOM=15 IV_HR_CLIP=6 IV_HR_LVL_DB=-12`): C, plus a slow leveler on the wet before the limiter (`dsp::Leveler`): its mean square over 0.3 s above −12 dBFS is brought down 3:1, gliding down over 0.3 s and back over 2 s; unity below.
- (Tried and not on the page: a longer release for B (0.5 and 1 s: wobble 0.46 → 0.40 dB, the wet 0.4 to 0.7 LU quieter); a leveler at −16 and −20 dBFS (3.4 and 6 LU quieter on demo 06).)

**What guards the loop with the clip 6 dB higher (C, D).** The clip is the last resort, not the level control: finite DECAYs have loop gains under 1 (a linear loop can't run away); endless has its level governor, the floor and the −6 dBFS safety ceiling with the hold (ADR 0008); a freeze has gain exactly 1 and its input closed; SIZE's shrink boost is limited to about 6 dB and an invalid tank restarts (ADR 0053); and the clip still caps every line at ±2.39. Checked below.

## 4. Numbers per card (the page; D on; peak before the module's output trim)

Ticks: 1 ms frames above 3 kHz more than 10 dB over their 41 ms median. Amber: the output LEDs' share of lit time fully amber (after the trim). Red: samples where the limiter takes 0.5 dB or more. Loudness against A.

| card | A | B | C | D |
|---|---|---|---|---|
| 1 demo 06 at BLEND 1 o'clock | peak +0.1, amber 69 %, red 47 %, 11 ticks | −0.0, 72 %, 47 %, 0, +0.3 LU | +0.7, 83 %, 47 %, 1, +1.0 LU | +0.7, 62 %, 8 %, 1, −0.1 LU |
| 2 demo 06, 100 % wet | −1.0, 80 %, 47 %, 14 | −1.0, 80 %, 47 %, 0, −0.0 | −0.0, 85 %, 47 %, 1, +0.9 | −0.0, 72 %, 8 %, 1, −0.7 |
| 3 CANYON, lead −20, MOTION 9, SHIMMER | −9.7, 0 %, 0, 0 | the same | the same | the same |
| 4 CANYON, lead −12, MOTION 3, SHIMMER | −3.4, 2 %, 0, 0 | the same | the same | the same |
| 5 CANYON, pad −12, MOTION 9 | −8.3, 0 %, 0, 0 | the same | the same | the same |
| 6 CANYON, keys −4 (10 V p-p), MOTION 3 | −3.7, 1 %, 0, 0 | the same | the same | the same |
| 7 CANYON, lead −4, MOTION 9, SHIMMER, BLEND noon | −1.7, 29 %, 0, 1 | −1.6, 30 %, +0.1 LU | as B | as B |
| 8 HALL endless, pad −1 | −1.0, 69 %, 29 %, 3 | −1.0, 69 %, 29 %, 1, −0.0 | −0.0, 73 %, 11 %, 1, +0.5 | −0.0, 71 %, 1 %, 1, −0.2 |

("The same": within 0.01 LU and 0.1 % amber; B, C and D render the same samples where nothing reaches the clip, the ceiling or the leveler, and B differs from A there only by the 1.3 ms delay.) The page's final numbers are in `renders/headroom/_verify.txt` and README.

**The limiter's gain wobble** (5 ms peaks against the no-limiter render, rms per band, dB):

| | 0.5-2 Hz | 2-8 Hz | 8-30 Hz |
|---|---|---|---|
| demo 06 wet: A / B / C / D | 0.46 / 0.45 / 0.49 / 0.26 | 0.49 / 0.48 / 0.51 / 0.26 | 0.22 / 0.22 / 0.41 / 0.34 |
| HALL endless pad −1: A / B / C / D | 0.33 / 0.33 / 0.26 / 0.10 | 0.27 / 0.27 / 0.19 / 0.08 | 0.15 / 0.15 / 0.16 / 0.12 |

B rides exactly as today (same detector, same release): its gain is smooth, not steady. C rides a little more on demo 06 (the cleaner tank is hotter, so the limiter has 6.2 dB to take); D halves the wobble where it acts. The wobble is the limiter following the music's envelope; only taking less (D) or a longer release (tried: small gain, quieter) reduce it.

**The fizz and the mids** (demo 06 wet): noise-like share above 4 kHz A 65 %, B 63 %, C 37 %, D 35 %; 4-8 kHz level under the loudness A −53.2, C −57.8 dB; the 200-500 / 500-1k / 1-2k Hz envelope ranges A 7.7 / 6.5 / 5.8, B 7.6 / 6.4 / 5.7, C 7.5 / 6.7 / 6.6, D 8.0 / 6.7 / 7.3 dB (both guards off: 9.4 / 7.9 / 7.2).

## 5. Energy and click checks (A / B / C / D, D on)

- **Input sweep, −30 to +6 dB** (pad into endless CANYON, the 06 lead into HALL SHIMMER 0.80, pad into endless PLATE; 6 dB steps): all finite; every option identical up to −12 dB, each 6 dB in moving the loudness 5.9-6.0 LU until the limiter or the follower takes over; peaks never past the ceiling (−1.0 dBFS A, B; 0.0 C, D).
- **Infinite holds** (8 s of pad, then 62 s silent, endless HALL / CANYON / PLATE, NATURAL and SHIMMER at +6 dB): the last 10 s against 12-22 s within −0.48 to +0.16 dB in every option (C's HALL +0.14).
- **Freezes** (a tap while playing hot, held 60 s): within ±0.16 dB, except A's and B's HALL at −0.54 dB, which C and D hold at +0.05 (the clip no longer shaves the frozen pad).
- **The SIZE blast** (ADR 0053's patch: CANYON, BLOOM, DECAY 0.85, a tone at full scale, SIZE 1 → 0.05 in 40 ms): the loudest 50 ms after the move against the 4 s before: CANYON 0.0 / 0.0 / 0.0 / −0.6 dB; HALL +1.7 / +1.7 / +1.8 / +1.7 dB. No restarts, no NaN.
- **Clicks** (1 ms frames > 3 kHz against their neighbours, the 06 lead at +4 dB, SHIMMER, DECAY 0.7; DECAY to endless and back, a WEAR sweep, a SIZE flick, a TONE sweep, a MOTION sweep, freeze taps, a SPACE flip; HALL, CANYON, PLATE): worst A 23.8 dB, B 18.2, C 20.2, D 15.3 (the final limiter). A's worst are its limiter's ticks on the hot lead; B's and C's are the TONE sweep in CANYON near the lead's end (12.1 s and 15.4 s), where the sweep itself scores 10.9 with no limiter (10.1 with no limiter and the clip 6 dB up): the limiter riding a TONE move into the hot tank adds 7-9 dB there, today's adds 13.

- **Gates** (`build-headroom`, the hook off): ctest 100 % tests passed out of 30; `tools/same_render.py` against fde7f2e's renderer SAME 60/60 with D on (`IV_SUB_RUMBLE=3`) and SAME 60/60 without.

## 6. Cost

- **Flash** (release, clean `firmware/build`, `TRIAL_DEFS=$(empty) -DIV_LEAN_LOOPS -DIV_SUB_RUMBLE_FIX=3`, the budget 112,640): control 112,540. B and C as `IV_HEADROOM_FIX` (sizing only, no build defines it): inlined, with the reset zeroing the look-ahead, 112,884-112,892; then the limiter out of line (`noinline` + `IV_SIZE_OPT`), no reset zeroing (the Engine is built zeroed; after a NaN restart the last 1.3 ms of the old tail would play out), and the "allows" as `c / max(a, c)` with no branch: **C at `IV_HEADROOM_FIX=109`: 112,636 (+96, 4 B under the budget)**, profile 127,368, m0test 83,556. B alone (105) the same size class. D's leveler (a mean square a sample, a `pow` a chunk) isn't sized and won't fit without savings elsewhere.
- **D fitted (proto/headroom-fit, 29 Nov 2026): `IV_HEADROOM_FIX=127`** (bits: 1 the look-ahead limiter, 2 the leveler inside it, 4 the clip 6 dB up, 8 the ceiling, 16 the clamp, 32 out of line, 64 no reset zeroing). The leveler (`dsp::Leveler`, shared with the desktop) runs inside the limiter's one out-of-line call, its `powf` (already linked) once a chunk; its coefficients, the limiter's attack and release, its ceiling and the clip's are the desktop's float values to the bit (hex constants), so the firmware runs the maths the owner heard: a renderer built with the firmware's defines (`build-fw`: `IV_FIXED_VOICINGS IV_LEAN_LOOPS IV_SUB_RUMBLE_FIX=3 IV_HEADROOM_FIX=127`; `host/render/main.cpp` now builds that way, its hooks compiled out, the Engine value-initialised as the firmware's) matches the desktop's D bit for bit on the page's cards 03-08, card 08 with the limiter taking 2.6 dB (only the module's newlib `powf` against the Mac's can differ, in the last bit). The limiter's locals (no reloads through `l` / `r`) took 32 B. Room: the ParamSpec table without its keys, labels and choices in the firmware (`IV_PARAM_NO_TEXT`, firmware/Makefile; the module reads none): −432 B in every variant. **Sizes (clean `firmware/build`): control 112,108 / profile 126,832 / m0test 83,556; C (109) 112,172 / 126,896 / 83,556; D (127) 112,380 / 127,032 / 83,556: 260 B under the release budget.**
- **D's CPU (estimate):** the leveler adds 25 instructions a sample to the limiter (a mean square, a glide with a select, two multiplies), about 18-22 cycles with the M7's dual issue, and a `powf` and a divide a chunk (~150-250 cycles over 32 samples, ~5-8 a sample): about 25 cycles a sample, +1.2 M cycles a second, **about +0.25 % of the M7 on top of B / C's +0.25 %** (D about +0.5 % over today's limiter). To check on a lap.
- **RAM:** +1,040 B in the Engine (two 128-float rings).
- **CPU (estimate, not measured on the module):** today's limiter is about 15 cycles a sample (two `fabs`, a compare, a divide only when over). B / C: a divide every sample (VDIV ~14), two ring stores and loads, three multiply-adds, the call (~10): about 40 cycles, +25 a sample, +1.2 M cycles a second, **about +0.25 % of the M7 at 480 MHz**. The worst laps (97.7 %) would read about 98 %. To check on a lap before shipping; a chunk-wise version (one divide per 32-sample chunk, the gain ramped linearly across the chunk; delay by one chunk) would cost less CPU than today, at more code.

## 7. Echo density at endless (no page)

The owner's idea: endless replacing old content with new makes sparse grains audible. Normalized echo density (Abel & Huang, "A Simple, Robust Measure of Reverberation Echo Density", AES 121st Convention 2006, paper 6985: the share of samples over the window's standard deviation, over erfc(1/√2); 1 for Gaussian noise, lower for sparse echoes), 20 ms Hann windows every 5 ms, on CANYON's response to a loud short hit (a 2 ms broadband burst at −3 dBFS), over a quiet pad bed (−24 dBFS) so that endless is "playing"; the hit's response is the render with the hit minus the render without (bit-identical before it). WEAR 0 and 0.35, MOTION 9 and noon, endless against DECAY 0.80 and 0.60, and endless with no bed.

- **The hit's own reverb is dense from its start in every case:** NED 0.96-1.07 over the first 50 ms, 0.98-1.08 at 50-150 ms, 0.97-1.03 at 150-300 ms, over 0.9 within 10-15 ms of its onset. Endless (playing or alone) and finite DECAYs are the same; MOTION 9's tape movement doesn't thin it (0.97-1.07 against 0.98-1.05 at noon).
- **What differs at endless while playing is the onset:** the difference appears 10-30 ms after the hit at endless, but 225-245 ms after it at DECAY 0.80 and 0.60 (the reverb's own onset, CANYON's swell). At endless the hit moves the *old* tail's level at once (the follower and governor react to the new input), so the existing wash changes within 10-30 ms, before the hit's own reverb arrives. That movement is noise-like (NED about 1), not sparse.
- **So the measure doesn't support sparse grains** in the first 300 ms. If the owner hears grains at endless, the candidates are that early level movement of the old wash (a listening check: does it come right on the note?) or MOTION's tape crinkle itself, not echo density.

## 8. Open

- The owner's picks on `renders/headroom`.
- The output LEDs' scale (yellow −12, amber −6 dBFS after the trim): a separate, sound-free choice. Moving it up 6 dB (yellow −6, amber 0) would show 4 V p-p as green; the red (the limiter taking 0.5 dB) is unchanged.
- C's CPU on a lap; its 4 spare bytes.
- Not measured: the wet's 1.3 ms delay against the dry at mid BLEND on percussive material (a reverb's onset is tens of ms; expected inaudible).
