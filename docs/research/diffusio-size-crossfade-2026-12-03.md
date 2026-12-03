# Diffusio: SIZE crossfades the echoes instead of bending them (3 Dec 2026)

proto/diffusio-fw5, off proto/diffusio-fw4 (e8f5253; its bins from 3c8ba0f). Page: `renders/diffusio_xfade`
(`tools/pages/diffusio_xfade.py`), checks: `tools/pages/diffusio_xfade_checks.py`. Test firmware:
`dist/diffusio-test-055266a/`.

## The note and the pick

The owner on the E test build (3c8ba0f): "sounds really good! One thing remains that feels out of place: when adjusting SIZE
with low diffusion, the taps change pitch." Asked how a SIZE turn should sound, the pick was **crossfade, no pitch**: like a
digital delay's time knob, the repeats at the old gap fade out while repeats at the new gap fade in over a moment, no bend.

Measured first: the bend is the design of bc794e8's glide, not a fault. The read position slid toward SIZE's gap at up to
`kEchoMaxRate` (0.05 samples a sample: a read moving at 5 % of real time, under a semitone) over `kEchoFollowS`; every repeat
in the loop is re-read at the moving position, so it changes pitch while SIZE moves.

## How established delays change time without pitch

Digital delays give a time change one of three behaviours:
- **Repitch** (tape-like): the read head slides, the repeats bend in pitch. What the glide did.
- **Fade / crossfade**: a second read head starts at the new time and the output crossfades from the old head to the new.
  Ableton's Echo: "When Repitch is disabled, changing the delay time creates a crossfade between the old and new delay times"
  (ableton.com/en/packs/echo); Ableton's Delay calls it Fade, beside Repitch and Jump. Eventide's H90 Digital Delay has an
  X-Fade parameter: "When delays change, performs a crossfade function to prevent abrupt changes that could result in
  glitching or clicking. ... Crossfade rates vary from 2 ms to 200 ms" (cdn.eventideaudio.com/manuals/h90, Delay).
- **Jump**: straight to the new time, a click (Ableton's Jump).

The fade sketch follows these: two heads on one line, a fade between them, and while a fade runs the next change waits until
it ends (a long turn steps through fades, each clean). Here both heads read the same line *inside* the feedback loop, so the
loop's own repeats re-space themselves at the new gap as they pass the new head.

## The design (cold build only; the normal build's bytes don't move)

- **When a fade starts:** once a chunk. SIZE's spacing is held inside `kEchoFadeBand` (1 %) of where it rests; each time the
  held spacing moves, and no fade runs, the second head (`echoNext_`) jumps to the new gap and `echoXStep_` starts the fade.
- **The fade:** per sample, both heads read the line (the same LFO wobble on both; one copy of the cubic read in a two-pass
  loop), the mix moves from the old head to the new over `kEchoFadeS` (70 ms as built), then the new head plays alone and
  the next fade may start. A SIZE jump becomes two or three fades as the smoothed knob arrives; a slow 6 s turn about 86 at
  70 ms, 28 at 220 ms.
- **The law, picked by measurement** (pink noise through the loop alone, HALL, DIFFUSE 0, one SIZE jump; dB beyond the 20 ms
  level's own spread with no move, -1.8 / +1.4 dB):

  | jump | linear dip / bump | equal power | the law built (linear + 0.4 x(1-x)(a+b)) |
  |---|---|---|---|
  | 0.3 -> 0.33 (heads ~5 ms apart: matching) | -2.1 / -0.6 | +0.6 / +1.4 | -0.7 / +0.4 |
  | 0.3 -> 0.36 | -2.1 / +0.7 | +0.2 / +0.7 | -0.6 / +0.7 |
  | 0.5 -> 0.6 (unrelated) | -0.8 / +0.2 | +1.0 / +0.2 | +0.6 / +0.2 |
  | 0.9 -> 0.2 at 220 ms | -2.5 / -2.9 | +0.7 / -2.5 | -0.9 / -2.9 |

  Linear dips 2-2.5 dB mid-fade when the two heads hold different repeats; equal power bumps up to ~2 dB when they hold
  nearly the same (a small move) and, inside a loop, lifts the loop's gain x1.41 mid-fade (0.75 -> 1.06 at DIFFUSE 0). The
  built law puts 0.6 of each head mid-fade: -1.4 dB on unrelated heads, +1.6 dB on matching ones, the loop's gain x1.2 at
  most (0.9 at DIFFUSE 0: never 1). `IV_ECHO_XFADE="ms,1"` / `"ms,2"` render equal power / linear for measures.
- **Pot noise:** the module's knobs read about +-0.0002 of their travel; on SIZE that's 0.05 % of the gap, a twentieth of the
  1 % band, and release already holds SIZE inside a 0.003 deadband (`firmware/main.cpp`, kCrossfadeDeadband: 0.75 % of the
  gap a step). With the lap's noise added on the desktop (a new value every 1 ms block), a resting SIZE starts no fades in any
  SPACE at SIZE 0 / 0.3 / 0.6 / 1, and a turn followed by 8 s of noisy rest starts as many fades as without the noise (15).
- **The desktop hook back:** `IV_ECHO_GLIDE=1` runs e8f5253's glide (its hysteresis 0.1 %, its three constants) to the bit.

## Checks (desktop; `diffusio_xfade_checks.py`)

- **Identity:** `IV_ECHO_GLIDE=1` against e8f5253's cold Renderer SAME 249/249; the crossfade as built with SIZE never
  moving SAME 209/209; the normal Renderer against e8f5253 SAME 60/60 (`tools/same_render.py`).
- **Pot noise:** above (PLATE, HALL, MASSIVE: 12/12 rests 0 fades; 6/6 turns 16 fades with and without the noise).
- **Clicks** (1 ms frames, 60 renders a version: five gestures x three SPACEs x DIFFUSE 0 / 0.25 x played / held): the
  worst frame per gesture, glide / 70 ms / 220 ms (dB): slow turn 8.9 / 9.0 / 8.9, fast 10.5 / 9.4 / 9.4, jump 11.4 / 9.5
  / 10.0, nudges 15.2 / 15.2 / 13.0, long sweep 12.2 / 8.6 / 17.1. The nudges' 15 dB is HALL's tank moving with SIZE (all
  three alike; the echoes alone stay under 7 dB). One flag: 220 ms on the long sweep, PLATE, DIFFUSE 0, held, 17.1 dB at
  12.6 s against the glide's 10.9; the echoes alone on that gesture 5.3 dB, so it's in the tank's answer to the faded
  echoes, not a step in the fade; C only. Echoes alone, worst: glide 8.4, 70 ms 6.5, 220 ms 7.2.
- **Energy:** held tones through the gestures against the glide: 70 ms -1.8 .. +0.8 dB, 220 ms -2.4 .. +1.2 dB (the
  dips are mid-fade on big jumps); SIZE see-saw 60-70 s against the glide -0.1 .. +0.3 dB. Nothing builds.
- **Endless holds** (10 min, SIZE see-sawing): PLATE and MASSIVE flat in all three (spread 0.10-0.19 dB). HALL rises 3.5 dB
  over the 10 minutes (-22.4 -> -18.9 dBFS) **in the glide too, to the hundredth**: it's e8f5253's HALL under a see-sawing
  SIZE, not the crossfade. Worth its own look (not in this brief).
- **ctest:** normal 100 % tests passed out of 31. Cold 65 %, 11 failed out of 31: the same 11 as e8f5253's cold build
  (they pin the normal voicing); line by line one FAIL fewer (SHIMMER's flip with TIME and SIZE gliding now passes) and
  HALL's SIZE-flick line, failing in both, ends "(5)" where e8f5253's ends "(4)". No test pinned the
  glide, so none changed.

## Firmware

Cold release, each from a deleted `firmware/build` (budget 112,640 B):

| step | bytes |
|---|---|
| e8f5253 (3c8ba0f's bins) | 112,628 |
| the crossfade as first written (two inlined cubic reads) | 112,908 |
| one read in a two-pass loop whose count GCC can't see (`__asm__("" : "+r"(heads))`; `#pragma GCC unroll 1` alone still peeled it) | 112,780 |
| the held spacing as the fade's trigger (no second compare), the fade's end in one place | 112,748 |
| the target a local on the module (its member kept: no offsets move), snap sets both heads | 112,732 |
| prepare()'s 22 lengths as tables worked out when built (the same float expressions: the same samples, checked) | 112,652 |
| the line's reach and the LFO's step folded when built | **112,620** (20 B left) |

Tried and dropped: echoAp_ moved near the Engine's top (+184 B: every later offset moved), the decorrelators' two calls
rolled into a loop (+16 B), `-Oz` on the once-a-chunk functions (+24 B: HalfLine::init went out of line). The fade law is
32 B of it (linear alone 112,588 would leave 52 B). ITCM 62,832 B (+88), DTCM 93,688 B (unchanged). The profile-cold build
128,896 B of 131,072. The normal release is byte-identical to v1.0.86 (`cmp`), its profile 127,900 B.

CPU: no fade, no extra work (the glide's per-sample speed maths is gone). While a fade runs the echo loop reads its line a
second time: the cubic read (four half floats from D2 SRAM, their conversions, the Catmull-Rom) and the law, roughly 60-80
cycles a sample, about 0.7-1 % of the M7 at 48 kHz. 3c8ba0f's lap peaked at 98.6 % on PLATE -> CANYON at the flip with SIZE
1 -> 0 and DIFFUSE 0, a line where fades run back to back: about 99.3-99.6 % expected there. Close to the line; the lap must
confirm it. If it's over, a lever: the fade's second read only every other sample (the heads interpolated), or the fade
held off during a flip.

## Open

- The owner's pick on `renders/diffusio_xfade`: A (the glide), B (70 ms, the firmware's), C (220 ms). The length is one
  constant (`kEchoFadeS`); C's 220 ms costs nothing more.
- The lap on the module (CPU, above), and the feel on the rack: a fast turn on the module arrives through the 0.003 deadband
  and the knob's 10 ms smoothing, so it may step a little differently from the desktop's exact automation.
