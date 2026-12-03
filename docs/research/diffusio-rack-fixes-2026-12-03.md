# Diffusio: fixes for the rack notes (3 Dec 2026)

The owner's three notes on the cold test firmware (e93fa5a; the base here is B+D, `5d0c072`), measured before any fix
(scratchpad `meter/`, summarised in `docs/TASKS.md`'s DIFFUSE item): (1) "feels quieter": not a level drop, the lost air
and a peakier sound; (2) "at SIZE and DIFFUSE low a resonance spikes, the limiter squashes it, the output LEDs hit red":
confirmed, the echo loop at short gaps is a comb, and at DIFFUSE 0 its loop gain 0.75 and wet 0.85 build a held stab up
+10.6 dB; (3) "not enough top end": confirmed, WEAR's air above 12 kHz is gone (HALL and CANYON run at half rate), the echo
loop's one-pole low-pass darkens every repeat, and TONE noon's damping.

This note: the candidates, how they were picked, their numbers, and their cost in a firmware. Page: `renders/diffusio_fixes`
(`tools/pages/diffusio_fixes.py`; checks `tools/pages/diffusio_fixes_checks.py`). Every candidate is a desktop hook on the cold
Renderer (`Engine::setRackFixPrototype`, env `IV_FIX_SHORT` / `IV_FIX_TANK` / `IV_FIX_LP` / `IV_FIX_HIGHS` / `IV_FIX_AIR`, and
the existing `IV_ECHO_LEFT`); unset, the Renderer is 5d0c072's to the bit. Measure-only firmware defines (`FIX_DEFS`,
`IV_FIX_*`) compile each into a cold release for its size; nothing from them goes to `dist/`.

## Research: adding "air" cheaply (T3)

The problem is specific: HALL and CANYON's tanks run at 24 kHz, so their output has nothing above 12 kHz. An EQ can't lift what
isn't there; only something that makes new high partials can. WEAR did that by accident (its tape stage's harmonics: +13-16 dB
at 12-20 kHz with hot stabs).

- **Aphex Aural Exciter** (US patent 4,150,253, Knoppel, 1979; [Google Patents](https://patents.google.com/patent/US4150253A)):
  the signal passes on untouched; a side chain high-passes it (the "Frequency" control, usually 3-8 kHz), drives a harmonic
  generator (low-order odd and even harmonics), and a small amount ("Mix") is added back. The high-pass keeps lows out of the
  distortion, so nothing muddy or intermodulated low comes back
  ([Sound On Sound, "How enhancers work"](https://www.soundonsound.com/techniques/how-enhancers-work);
  [Wikipedia, Exciter](https://en.wikipedia.org/wiki/Exciter_(effect))). Logic's Exciter is the same chain in DSP (high-pass,
  then a distortion-like curve, mixed with the dry) ([Apple](https://help.apple.com/logicpro/mac/9.1.6/en/logicpro/effects/chapter_13_section_3.html));
  iZotope's modes note even harmonics read warmer, odd brighter
  ([Neutron Exciter](https://s3.amazonaws.com/izotopedownloads/docs/neutron202/en/exciter/index.html)).
- **BBE Sonic Maximizer**: no new harmonics; band-dependent delay plus a dynamic high-band gain, so it only rearranges what is
  there ([SOS, BBE 462 review](https://www.soundonsound.com/reviews/bbe-sonic-maximizer-model-462);
  [SOS, psychoacoustic enhancers](https://www.soundonsound.com/techniques/psychoacoustic-enhancers)). Useless above a half-rate
  tank's 12 kHz.
- **Reverbs' own "air" controls** (Valhalla VintageVerb's Damping high shelf, 100 Hz-20 kHz; [MusicRadar's reverb parameters](https://www.musicradar.com/how-to/explainers-reverb-parameters-and-how-they-work))
  are shelves on what the tank makes: like T2 here, they keep highs, they don't create them. Mutable Instruments' reverbs
  (Clouds, Rings, Elements; MIT, `pichenettes/eurorack`, `*/dsp/fx/reverb.h`) run the tank at a reduced rate with a one-pole
  low-pass in the loop and add no air stage at all: dark by design, the way a half-rate tank is.

**Pick: an exciter (Aphex's chain), the cheapest form.** Per side: a one-pole high-pass at 4 kHz (the side chain), a full-wave
rectifier `|h|` (even harmonics: 2f, 4f ..; homogeneous, so the air follows the reverb's level with no drive or threshold to
tune), two one-pole high-passes at 7 kHz (only the new partials above about 8 kHz come back, none of the rectifier's DC or
difference tones), x 0.8 added to the wet, after the tank and the echoes, before the limiter. A one-pole high shelf
(`IV_FIX_AIR=2`) was measured too: to reach WEAR's 12 kHz band it has to lift 4-8 kHz by 2+ dB first (harsh), and it adds
nothing above 12 kHz in HALL and CANYON. Its own work (no GPL or unlicensed code; ADR 0006): written here from the patents'
block diagram.

Amount: 0.8 puts HALL's 12-20 kHz share +5.4 dB and CANYON's +4.1 dB over A at DIFFUSE noon, a little under v1.0.86 with WEAR
at noon (+6.0 / +5.5), and 4-8 kHz moves under 1 dB: gentle by WEAR's measure. 1.0 would match WEAR noon.

## The versions on the page

| | hooks | what it does |
|---|---|---|
| A_today | none | 5d0c072 |
| B_spike_fix | `IV_ECHO_LEFT=0.75,0.6` `IV_FIX_SHORT=0.6,0.45,0.6` | S2: the echoes' wet at DIFFUSE 0 0.85 -> 0.6 (-3 dB; the loop gain stays 0.75, as long). S1: under SIZE 0.6 (a 111 ms gap), DIFFUSE 0's loop gain and wet eased by a smoothstep toward 0.6 / 0.45, fully at 25 ms. DIFFUSE still glides both to noon's as built. |
| C_brighter | `IV_FIX_LP=10000,5000` `IV_FIX_HIGHS=0.5` | T1: the loop's low-pass 6 -> 10 kHz at DIFFUSE 0, 3 -> 5 kHz at noon (the same exponential path). T2: PLATE's and HALL's highs' T60 share x 1.5 at TONE noon (0.45 -> 0.675), a tent in TONE (x1 at its ends, so TONE's range and endless's darkening keep their ends). |
| D_brighter_air | C + `IV_FIX_AIR=1,0.8,4000,7000` | T3 above. |
| E_all | B + D | |

How B was chosen (the hunt, `spike.py`: 896 hot plucks and stabs a version; worst render / mean):

| | limiter max | red worst | red mean |
|---|---|---|---|
| A (5d0c072) | 5.4 dB | 25.3 % | 2.43 % |
| S1 alone, toward 0.65 / 0.7 under SIZE 0.3 | 5.3 | 24.8 | 1.36 |
| S1 alone, toward 0.6 / 0.6 under SIZE 0.45 | 4.3 | 24.4 | 0.76 |
| S2: wet 0.6 at DIFFUSE 0 | 3.7 | 18.3 | 0.25 |
| S2: the tank copy 0.5 -> 0.3 | 5.3 | 25.3 | 2.32 |
| wet 0.5 at DIFFUSE 0 | 2.9 | 13.2 | 0.10 |
| **B: wet 0.6, S1 toward 0.6 / 0.45 under SIZE 0.6** | **2.6** | **11.6** | **0.08** |
| v1.0.86 (WEAR 0) | 0 | 0 | 0 |

The spike was never only the short gaps: SIZE 0.5 (87 ms) went red as often as 25 ms, because at DIFFUSE 0 the wet is the
repeats themselves, near the input's own peaks, plus the tank (the median pitch's peak before the limiter was +0.9 dBFS
against v1.0.86's -8.8). So the wide lever is the echoes' wet (S2) and the comb's build-up at short gaps (S1) the narrow one.
The tank copy (`kEchoTank`) barely moves the peaks (on B, the worst pitches lose 0.2-0.3 dB with it at 0.15), so B leaves it as built: it's
the melt's body. What's left: F#2 and F#3 stabs at SIZE 0.25 (46 ms) still take 2.6 / 1.9 dB (red 11.6 / 7.6 % of that
render); every SIZE-0 and 0.1 render is now under 0.5 dB.

## Numbers per version

Brightness (wet band share against A, SIZE 0.5, DECAY 0.7, mean of stabs, plucks, noise; `bright.py`):

| | HALL noon >4k / >8k / >12k | CANYON noon | PLATE noon | HALL DIFFUSE 0 |
|---|---|---|---|---|
| v1.0.86 WEAR noon | -0.5 / -0.1 / +6.0 | +0.1 / +0.3 / +5.5 | -0.4 / +0.1 / +1.3 | +0.1 / +0.8 / -3.7 |
| B | 0 / 0 / 0 | 0 | 0 | +0.2 / +0.1 / -1.6 |
| C | +0.5 / +0.8 / +0.9 | 0 | +0.5 / +0.6 / +0.6 | +1.3 / +2.2 / +3.3 |
| D | +0.5 / +1.0 / +5.4 | 0 / +0.2 / +4.1 | +0.5 / +0.7 / +0.9 | +1.4 / +2.3 / +3.8 |
| E | +0.5 / +1.0 / +5.4 | 0 / +0.2 / +4.1 | +0.5 / +0.7 / +0.9 | +1.3 / +2.0 / +2.5 |

Level (L1; LUFS of the wet on music against v1.0.86 at WEAR noon, `level.py`): at DIFFUSE noon A and E are within 0.2 dB in
every SPACE; fully left A is +3.3 to +4.9 dB, E +2.3 to +3.3; at 0.25 A +1.2 to +2.0, E +1.0 to +1.6. **No wet make-up is
needed by the numbers**: the "quieter" is the missing top and the limiter's squash, which D and B address. If it still reads
small on the module, +1 dB on the cold wet is one constant (`eraMakeup_`'s 0 dB).

The page's own per-card numbers (limiter on cards 01-03 from the metering Renderer, its output checked identical to the
page's; bands; loudness; clicks) are in `renders/diffusio_fixes/_verify.txt`. Card 01 (hot stabs, 25 ms): A 4.3 dB and red
38 % of the time, B and E none; C and D 4.4 dB / 38 %. Card 02 (hot plucks, 32 ms): A 2.4 dB / 9 %, C 3.2 / 16 %, B and E none.

## Checks

- Hooks unset: the cold Renderer against 5d0c072's, same_render's cases SAME 60/60 at their own DIFFUSE, 57/57 at 0, 57/57 at
  0.25. Normal build SAME 60/60 against proto/diffusio-fw3's normal Renderer; normal ctest 100 % of 31.
- Energy (E against 5d0c072, NATURAL, PLATE / HALL / CANYON x SIZE 0 / 0.6 / 1 x DECAY 0.5 / 0.95 x DIFFUSE 0 / 0.25): no
  tail grows (the fall from 4-8 s to 16-30 s at most 0.08 dB shallower). PLATE at DECAY 0.95 is +1.0 to +1.5 dB louder through
  its tail (T2's longer highs; same fall), the only rows over a 1 dB flag. Without T2: 16-30 s -0.71 .. +0.54 dB, fall at most
  0.34 dB shallower (T1's brighter repeats).
- Ten-minute endless holds and freezes with E (24: each SPACE, SIZE 0 / noon, DIFFUSE 0 / noon): all steady, spread
  0.04-0.24 dB, none rising.
- Clicks (1 ms frames > 3 kHz, within 40 dB of the wet; E against 5d0c072 on the same sweeps): SIZE 0 -> 0.45 -> 0 at DIFFUSE 0
  (through S1's region) worst of 9 8.3 dB against 10.1; DIFFUSE 0.3 -> 0.7 -> 0.3 (through noon) 8.7 against 9.4; none more
  than 2.3 dB over 5d0c072's same sweep.

## Firmware cost

Measure-only cold releases (`make -C firmware MODE=release COLD_DIFFUSE=1 FIX_DEFS=...`, each from a deleted `firmware/build`),
against 112,640 B; 5d0c072 is 112,588 (52 B left; reproduced exactly):

| | bytes | left | where |
|---|---|---|---|
| S1 | 112,692 | -52 | +104 flash (control, once a chunk) |
| S2 (wet 0.6) | 112,588 | 52 | a constant |
| T1 | 112,588 | 52 | constants |
| T2 | 112,612 | 28 | +24 ITCM |
| T3 | 112,868 | -228 | +216 ITCM (the wet loop), +64 flash (prepare), +40 B DTCM |
| B (S1 + S2) | 112,692 | -52 | |
| C (T1 + T2) | 112,612 | 28 | fits |
| D | 112,900 | -260 | |
| E | 113,004 | -364 | |

CPU: S1, S2, T1, T2 run once a 1 ms chunk (a few dozen cycles: under 0.01 %). T3 runs every sample, both sides: three one-pole
updates, an abs and a multiply-add each, about 25-30 cycles a stereo sample from ITCM with its state in DTCM, ~0.3 % of the
480 MHz M7 against the last lap's ~1 % headroom (to be confirmed on a lap; desktop timing doesn't carry).

What fits now: S2, T1 and T2 (C, and B without S1). What needs savings: S1 (+104 B over: 52 short) and T3 (280 B: 228 short).
Where they might come from: S1 as a linear ease on SIZE's knob value (no division, no smoothstep; perhaps 50-60 B), or a fixed
quieter pair below one SIZE threshold; T3 out of line once per sample for both sides (one copy instead of two inlined), the
coefficients as constants rather than stored members; and elsewhere the usual levers in `firmware/README.md` (IV_SIZE_OPT /
IV_NOINLINE on control code, reusing linked maths).

## E in firmware (proto/diffusio-fw4, 3 Dec 2026)

E (ADR 0067) is now the cold build's own path, compile-time: the constants in `core/params/DiffuseVoicing.h` (S1 below SIZE 0.6
eases DIFFUSE 0's loop gain / wet toward 0.6 / 0.45; the echoes' wet fully left 0.6; the echo low-pass 10 / 5 kHz; PLATE's and
HALL's highs x1.5 at TONE noon; the air after the tank, HP 4 kHz, rectify, HP 7 kHz twice, x0.8). The desktop hooks stay:
`IV_FIX_NONE=1` gives 5d0c072's sound back (and the other `IV_FIX_*` add one fix at a time, as on the page). The test build is
`dist/diffusio-test-3c8ba0f/`.

Flash (cold release, each from a deleted `firmware/build`; budget 112,640 B):

| step | bytes | |
|---|---|---|
| 5d0c072 | 112,588 | |
| the page's E as hooks | 113,004 | -364 |
| first port (the air inline per side) | 113,036 | |
| the air as one stereo loop over the chunk (`Engine::coldAir`, IV_NOINLINE, constexpr coefficients) | 112,964 | 260 B ITCM |
| EraTexture: the cold build's unused WEAR state (tape, breath, clip) compiled out, layout kept by padding | 112,820 | |
| no ERA send in the cold prepare; LoopEra::prepare sets its own coefficient | 112,700 | |
| LoopEra's unused members dropped (padded) | **112,628** | **12 B left** |

Layout matters: dropping members shifts later offsets and grew the hot code (+32 B), so the dropped space is kept as `coldPad_`
filler. Net against 5d0c072: the air +260, S1 +100 (control), T2 +28, paid by the WEAR/ERA state the cold build never used.
ITCM 62,744 (+104), DTCM 93,688 (+24, the air's state), D2 and .bss unchanged; the profile-cold build 128,904 (+96) of 131,072.
libm unchanged (cosf expf log10f logf powf sinf sqrtf). The normal release is byte-identical to v1.0.86.

Sound: the cold Renderer unset is E to the bit (SAME 249/249 against 1f9ab6d with the page's E hooks: same_render's cases at
their own DIFFUSE and at 0 / 0.1 / 0.25, S1's SIZE sweeps and T2's TONE sweeps); `IV_FIX_NONE=1` is 5d0c072 to the bit (249/249).
The normal Renderer is SAME 60/60 against proto/diffusio-fw3's. Spike (896 hot plucks and stabs): GR max 2.6 dB, red max 11.2 %,
red mean 0.08 % (5d0c072: 5.4 / 25.3 / 2.43), as on the page. Brightness at DIFFUSE noon (>4 / 8 / 12 kHz against 5d0c072): HALL
+0.5 / +1.0 / +5.4 dB, CANYON 0.0 / +0.2 / +4.1, as on the page.

Checks (`tools/pages/diffusio_fw4_checks.py`; the measures in `tools/pages/rack_measures/`):
- Energy, 108 settings (PLATE/HALL/CANYON x SIZE 0/0.6/1 x DECAY 0.5/0.95 x DIFFUSE 0/0.25/0.5 x NATURAL/BLOOM), E against
  5d0c072: 0-4 s -4.22 .. +0.81 dB, 4-8 s +0.01 .. +1.49, 16-30 s -0.02 .. +2.82; every tail still falls (at least 5.5 dB). The
  11 flagged rows (PLATE DECAY 0.95 in BLOOM; HALL DECAY 0.5 in BLOOM 75-97 dB down) are T2's longer highs, by design: E without
  T2 falls as 5d0c072 within 0.2 dB; E without the air is E.
- Holds and freezes (10 min): pass.
- Clicks (1 ms frames above 3 kHz within 40 dB of the wet): the worst frames are lower than 5d0c072's (flips 18.9 dB against
  25.7, ONSET 8.2 against 9.4, SIZE through S1 8.3 against 10.1, DIFFUSE through noon 8.7 against 9.4, BLOOM DEPTH 12.2 against
  15.6). 9 rows flag new frames 38-40 dB under the wet, at the window's edge, where 5d0c072 had none; with the air off 6 rows
  still flag (other ones, as high as 24 dB at 39 under), so they are the changed levels moving frames across the 40 dB line,
  not the air.
- ctest: normal 100 % of 31. Cold 11 failing against 5d0c072's 10: test_soak_regressions newly fails two click-watch lines
  (a flip 2->0 after an unfreeze x1.5 -> x20.7; SHIMMER flip 0->1 while TIME and SIZE glide x2.8 -> x8.7): the air turns a
  ~6-sample handover blip about 62 dB under the wet (-79 dBFS) into high harmonics the second-difference watch sees on a pure
  sine; with the air off both pass (x1.5, x2.7). test_density's two "grainy gate" lines tip over (0.162 / 0.146 s against 0.168 /
  0.149; 17 fails from 15). Now passing: test_fdn's T60 at DECAY 0.20, test_motion's MOTION full left MASSIVE, test_plate_freeze's
  PLATE T60 at DECAY 0.4, two test_twin_level lines.

CPU: S1, T1, T2 once a chunk; the air about 30-40 cycles a stereo sample (~0.35-0.4 % of the M7) on every line. bc794e8's lap
peaked at 98.9 % (SHIMMER PLATE->CANYON at the flip, SIZE 1->0, DIFFUSE 0); E should put that near 99.3 %. The lines most at risk
are that gesture and its NATURAL/BLOOM copies at DIFFUSE 0. The lap is 5d0c072's (82 lines, ~21 min); to be confirmed on the module.
