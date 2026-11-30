# The wavering in demo 02 ("Freeze, then paint"), 30 Nov 2026

The owner, on the site's demo 02 rendered on v1.0.84: "it starts out smooth, then kicks to wavering pretty abruptly.
Where is that movement coming from and can we smooth its transition?" A hunt: measured on the desktop, nothing
changed as built. Branch `proto/paint-smooth` (off `beta/player-feedback` 0647623, v1.0.84).

## In short

- **When:** at **22.6 s**, the release tap (the button lets go of the pad there), not the freeze or the paint.
  Within half a second the painted high A goes from a steady line (about 1.3 cents of pitch wobble) to a chorus
  (8-11 cents), and stays there while the tail fades.
- **What:** HALL's **modulation floor** (CONTEXT: every tank line's read wandering slowly at random) coming back.
  FREEZE glides it out, so the pad and what's painted into it are still; the unfreeze brings it back in
  `kUnfreezeSeconds` (1 s), linearly, at the depth a long HALL tail has (about 5.5 ms of each line's read at
  DECAY 2:30). Every line slides at once from where it was held to where its random walk has got to: that second
  is the "kick".
- **Proof:** the same render with the floor off (`IV_MOD_SCALE=0`) stays steady through the release (1.2-2 cents);
  the freeze without a release never wavers more than the pad did.
- **Not new:** v1.0.82 is the same to the decimal. v1.0.68 does it too, at about 60 % of the depth; v1.0.71 doubled
  HALL's floor below the endless crossover (ADR 0047), which made it plainer.
- **Smoothing:** three directions below, two prototyped on the desktop. The one that removes it outright needs
  about 48 B of flash, the gentler one 16 B; the release build has 12 B left, so either needs a saving first.

## The demo and the controls

Demo 02 (`docs/minisite/tools/demos/render.py`, branch `claude/v1084-demos`): HALL, NATURAL, DECAY 2:30, TONE 12,
WEAR 8, SIZE 12, MOTION 12, DEPTH 9, 100 % wet. Button: tap 1.6-1.7 s (freeze), held 15.4-20.6 s (paint),
tap 22.5-22.6 s (release). Source rebuilt with `build_sources.py <dir> 02 05` (the site's run); my render matches
the site's wet MP3 to -24.7 dB of residual (the MP3 and its fade).

`tools/paint_wavering.sh <iv_render> <02.wav> <dir>` renders the demo and its controls: `full` (the demo),
`none` (never pressed), `freeze` (the first tap only), `nopaint` (freeze and release), `chord` (the demo's
buttons on the chord alone, the source silent from 3.9 s). Everything is deterministic: the variants are
sample-identical until the first event that differs.

## Measures

`tools/paint_wavering.py` has the first two; the note's tables used the same maths at finer steps.

- **Pitch wobble of a partial** (cents): the wet demodulated at the partial's frequency (a 0.1 s Hann lowpass),
  its instantaneous frequency against its own median over 20.6-22.4 s, level-weighted over A5's first three
  partials (880, 1760, 2640 Hz: the held, painted high A, the last thing played and the purest line in the pad).
- **Line purity** (%): of each partial's energy within ±12 Hz, the share within ±1.5 Hz of its peak (1 s Hann
  window). The same "focus" measure the DSP audit's A3 used for a frozen chord.
- Broadband measures (spectral flux, band-level wobble) didn't separate the variants: a dense HALL tail's band
  levels fluctuate ~3 dB per 85 ms frame whatever the button does. Only per-partial measures see this.

## When it starts

A5's pitch wobble, cents, per 0.5 s from 21.0 s (the release tap is at 22.5-22.6 s):

| render | 21.0 | 21.5 | 22.0 | 22.5 | 23.0 | 23.5 | 24.0 | 24.5 | 25.0 | 25.5 | 26.0 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v1.0.84 as built | 1.7 | 1.1 | 1.5 | 4.5 | 8.6 | 8.3 | 10.8 | 10.9 | 10.2 | 9.7 | 9.7 |
| v1.0.84, floor off (`IV_MOD_SCALE=0`) | 1.8 | 1.2 | 1.6 | 1.6 | 1.8 | 1.5 | 1.2 | 1.2 | 1.4 | 1.4 | 1.7 |

Line purity of the painted A5, %: 87-90 from 18 to 22 s; then 51 (22.5), 28 (23.0), 27-38 to the end. With the
floor off it stays 82-87. Onset at 100 ms steps (smoothed over 0.3 s, first frame over twice the 20.6-22.4 s
level): **22.6 s** in v1.0.84 and v1.0.82, 22.5 s in v1.0.68; never with the floor off. The Unfreeze lands on the
tap's release, 22.6 s, which is also where the as-built and prototype renders first differ by a sample.

Which event, by control:

- **The freeze (1.6 s)** doesn't start it. The frozen chord keeps what the floor had already done to it in the
  1.4 s before the tap (its low partials 52-57 % pure, against 85 % with the floor off throughout) and holds that,
  unchanging, from 2 s to the release: a still pad, with the natural beating of a frozen hall. No kick anywhere in
  2-22 s.
- **The melody over the pad (4-15 s)** is the twin room's; it never reaches the pad before the paint, and its
  lines are clean.
- **The paint (15.4-20.6 s)** doesn't start it: painting lowers the wobble (the pad's partials 8.7 cents before,
  5.3 after, because the painted notes come in as pure lines), and `freeze`/`nopaint` match `full` on the chord's
  own partials to the decimal before 22.5 s.
- **The release (22.6 s)** does: `freeze` (never released) stays at its frozen level to the end; `nopaint` and
  `chord` waver from the release too (their chord partials' wobble about 8-14 → 18-33 cents by 24 s). The paint only makes it
  plainer, because the painted A5 is the purest, loudest line in the pad at that moment.

## The cause in the Core

`Engine::applySpace` (`core/dsp/Engine.cpp`): `modStill = freezeMix_` (and the endless calm's share), then
`fdn_.setModDepth(modScale_ * floorScale * (1 - modStill))`. `freezeMix_` (controlTick) goes to 1 in
`kFreezeColourSeconds` (0.2 s) at a freeze and back to 0 in `kUnfreezeSeconds` (1 s) at the release, a straight
line. HALL's `floorScale` = `kHallFloorScale` 3 (v1.0.25) × `hallFloorNow_` up to 2 for long tails (v1.0.57,
ADR 0035) × `hallFullerNow_` 2 below the endless crossover (v1.0.71, ADR 0047): up to 12 × `kFloorDepthSeconds`
(0.46 ms), about 5.5 ms of read swing. Its random walk (`Fdn::floorA_/floorB_`, a new target every ~1.7-3.1 s,
smoothed twice at 0.3 Hz) keeps running while frozen at zero depth; the release scales it back from 0 to full in one
second, so every line's read moves up to ~5.5 ms in that second, each its own way: the lines detune against each
other at once. After that second the tail wavers as any long HALL tail does, which the owner picked (ADR 0035,
0047: "so the notes' upper partials don't ring on as lines"). What's heard as abrupt is the step from a still,
painted pad to the full long-tail floor in about half a second.

The painted pad itself is fine: paint (ADR 0010) copies the twin room into the pad over ~3 s while the floor is out,
so what's painted is as still as the pad. The release is what moves it.

## Is it new?

| | A5 wobble 23-25 s | A5 purity at 23 s | onset |
|---|---|---|---|
| v1.0.84 | 8-11 cents | 28 % | 22.6 s |
| v1.0.82 (the site's wet MP3) | 6-11 cents | 28 % | 22.6 s |
| v1.0.68 (built from its tag) | 4-9 cents | 50 % | 22.5 s |

Not new: every version since v1.0.22 (A3, the still freeze) lets the floor back in over the 1 s unfreeze. v1.0.71
doubled HALL's floor depth below endless, so since then the jump is about twice as wide.

## How others do it

- **Valhalla (Costello):** for a freeze in Supermassive, turn MOD DEPTH to 0 and FEEDBACK to 100 %; an infinite
  tail without modulation has its own beat patterns from the delays ("Tips and Tricks: Infinite Supermassive",
  https://valhalladsp.com/?p=567197; already the source of our A3, `dsp-audit.md`). The modulation is a knob the
  player sets, so leaving a freeze moves it only as fast as the player turns it.
- **Strymon BigSky:** the hold switch is Infinite (new notes add to the tail) or Freeze (play over it without
  feeding it); MOD is its own knob, unchanged by the hold (BigSky manual, https://www.strymon.net/bigsky/ and
  https://www.strymon.net/manuals/BigSkyMX_QuickStart_RevB.pdf). The modulation runs through the hold and out of
  it, so there's no return to hear.
- **Mutable Instruments:** the reverb (`clouds/dsp/fx/reverb.h`, shared by Rings and Elements) has two fixed LFOs
  (0.5 and 0.3 Hz) that never change with freeze. Elements' freeze sets time 1, input 0 and no damping
  (`elements/dsp/part.cc`, the same as our ADR 0009); Clouds eases its freeze in and out with a one-pole
  (`freeze_lp_`, about 60 ms; `clouds/dsp/granular_processor.cc`). https://github.com/pichenettes/eurorack (MIT).
- The pattern: a unit either keeps its modulation running through the freeze (Strymon, Mutable: no return to hear)
  or leaves it to the player (Valhalla). None we found glides a hidden modulation out at freeze and back at the
  release the way ours does, so there's no established timing to copy; Costello's posts on modulation
  (`dsp-audit.md`'s sources) describe what the floor is for, not how to bring it back.
- Not checked: Eventide's Blackhole/H9 freeze (its manual wasn't read here), and no paper on the subject turned up.

## Smoothing directions

Flash: the release build is 112,628 of 112,640 B (12 B left; checked here with `make -C firmware all-variants`).
CPU: every option below runs once per block in `applySpace` (a few multiplies), nothing per sample; not lapped, but
it's well under what a lap can see (worst line 98.5 %).

Two are prototyped as a desktop-only hook (`IV_UNFREEZE_MOTION=mode:seconds`, `Engine::setUnfreezeMotionPrototype`,
under `#ifndef IV_FIXED_VOICINGS`: the firmware is byte-identical, and the default render is sample-identical to
v1.0.84). Firmware costs were measured by building the cheapest form of each, then reverted.

A5 wobble, cents, per 0.5 s from the release (22.5 s), and purity:

| | 22.5 | 23.0 | 23.5 | 24.0 | 24.5 | 25.0 | 25.5 | purity 23 / 24 / 26 s | level at 24 s |
|---|---|---|---|---|---|---|---|---|---|
| as built | 4.5 | 8.6 | 8.3 | 10.8 | 10.9 | 10.2 | 9.7 | 28 / 38 / 27 % | -23.8 dB |
| A, 4 s eased | 1.7 | 4.4 | 4.1 | 4.7 | 6.2 | 12.0 | 9.7 | 64 / 48 / 40 % | -23.9 dB |
| A, 8 s eased | 1.6 | 2.6 | 2.9 | 4.3 | 3.1 | 7.0 | 6.0 | 76 / 67 / 59 % | -24.3 dB |
| B, still until you play | 1.6 | 1.3 | 1.5 | 0.9 | 1.2 | 1.4 | 1.3 | 86 / 89 / 87 % | -23.0 dB |
| D, 3 s unfreeze | 3.8 | 4.1 | 4.5 | 10.1 | 9.4 | 14.6 | 12.3 | 49 / 40 / 42 % | -22.2 dB |

**A. The movement comes back slowly** ("when you let go, the pad starts to fade and the hall's shimmer eases back
in over several seconds instead of all at once"). The floor gets its own glide back after a release, eased at both
ends, separate from the loss (the fade starts on time). 8 s halves the wobble for the first two seconds and the
tail reaches the full movement around 25-26 s; 4 s has its steepest point (an S-curve's middle) about 2 s in,
which shows as a later, smaller kick (12 cents at 25 s): 6-8 s, or a curve that starts quickly and ends slowly, is
the better shape. Firmware: the cheapest form (the release sets the endless calm to 1, its glide back 6 s, linear)
measured **+16 B** (112,644: 4 B over). It shares the calm with the endless hold, so new playing after a held
endless tail would also bring its movement back over 6 s instead of 1 s; keeping those apart costs more bytes.
Changes nothing while frozen or before the release.

**B. A let-go pad stays still until you play** ("the pad you release fades as still as it was held; the next note
you play brings the hall's movement back"). The same calm the held endless tail uses (v1.0.58: still until new
playing), applied to a released pad. Removes the kick completely in the demo; the tail is 0.8 dB louder at 24 s
(its lines aren't smeared). Firmware: **+48 B** (112,676: 36 B over). Costs musically: a released pad's tail rings
as clear lines, the thing ADR 0035/0047 deepened HALL's floor against ("partials ring on as lines"); on a long DECAY
that's tens of seconds of still tail. PLATE and HALL only as written (the calm doesn't run in CANYON), so CANYON
would keep today's release unless extended (more bytes).

**D. The whole release slower** (`kUnfreezeSeconds` 1 → 3 s: "the pad holds a little longer and lets go more
gently, its movement with it"). **-8 B** (112,620: fits), no CPU. But it only delays the kick about a second (the
floor still returns linearly) and the pad fades later (+1.6 dB at 24 s, +2.4 dB at 26 s). It also slows the
endless calm's return on new playing and the unfreeze's SIZE glide. Weakest of the three.

**C (not prototyped). Keep a little movement in the pad** (Strymon/Mutable's way: "the held pad breathes a little,
so letting go is a smaller change"). v1.0.22's A3 took the floor out of the freeze because a lossless loop turns any
modulation into a growing cluster of sidebands (a held chord went out of tune over minutes; Costello's advice is the
same). Not recommended without its own long-hold measurements.

Any of A, B or D also changes every unfreeze, not just this demo's: it should be heard on a plain freeze-and-release
(no paint) and on PLATE and CANYON too.

A listening page would put as built, A at 8 s and B side by side on demo 02 and on a plain freeze (the renders
come from `tools/paint_wavering.sh` with `IV_UNFREEZE_MOTION=1:8` and `2:4`).

## Not checked

- On the module: no lap, no rack listen (the costs are desktop builds and estimates; the per-block cost is tiny).
- The site's mix at BLEND 1 o'clock (the dry piano is long gone by 22.6 s, so the wet carries it).
- PLATE and CANYON releases, other DECAYs and SIZEs, and a release while still painting.
- Eventide's freeze; no academic source found on bringing modulation back after a freeze.
- Energy checks (sweep level, infinite holds) on the prototypes: they only scale modulation depth down, never
  gain, but a page would want them run first.

## The listening page (30 Nov, later)

`renders/paint_smooth` in the main checkout, built by `tools/pages/paint_smooth.py` (README beside it), checks by
`tools/pages/paint_smooth_checks.py`. Three versions, in the forms that would ship (the endless calm, PLATE and HALL):

- **T_today**: v1.0.84.
- **A_eases_back** (`IV_UNFREEZE_MOTION=3:8`): the release sets the endless calm to full and its glide back takes 8 s,
  eased (smoothstep). Eased rather than linear because the onset is what the owner heard: linear starts the slide at
  its steepest (2.9 cents in the first half second on demo 02, against 1.6 eased); 8 s rather than 4 s because 4 s
  leaves a smaller kick in the curve's middle (12 cents about 2 s in). **+24 B** measured (112,652).
  Its cost: new playing after a held endless PLATE or HALL tail also gets its movement back over 8 s instead of 1 s.
- **B_still_until_you_play** (`IV_UNFREEZE_MOTION=4:1`): the release sets the calm to full and holds it until new
  playing reaches the tank (`endlessPlayedAt_` after the release), then it goes as today. **+40 B** measured
  (112,668). Unlike the +48 B form above, its return after playing is today's 1 s.

Neither acts in CANYON (no endless calm there). The earlier modes 1 and 2 (their own glide, every SPACE) stay in the hook
for reference. With the hook off the render is sample-identical to v1.0.84, and the firmware is byte-identical (clean
builds of all three variants compared with `cmp`).

Per card (pitch wobble of the held lines in cents per 0.5 s from the moment, purity at +0.5 / +3.5 s; `_verify.txt`):

| card | today | A | B |
|---|---|---|---|
| 1-2 demo 02 (mix, wet) | 8.0, 8.4, 10.8, 12.3; 29 / 19 % | 2.7, 4.0, 3.2, 3.8; 72 / 49 % | 1.2-1.6; 87 / 88 %, +0.45 dB |
| 3 HALL chord, DECAY 2:30 | 9.6-11.7; 52 / 59 % | about the same | about the same |
| 4 HALL pad, DECAY 10:30 | 12.7-15.9; 46 / 49 % | about the same | about the same |
| 5 bright piano chord, HALL | 7.4-8.4; 65 / 76 % | 5.3-7.4; 82 / 71 % | 5.2-8.5; 83 / 84 % |
| 6 PLATE chord, DECAY 2:30 | 5.0-6.0; 82 / 86 % | 4.3-6.1; 83 / 74 % | 4.3-6.2; 83 / 73 % |
| 7 CANYON chord | 9.4-13.9 | = today (sha1) | = today (sha1) |
| 8 endless HALL, new playing | the new notes dominate the measure | differs (8 s eased return) | = today (sha1) |

A frozen played chord (cards 3, 4, 6) carries the movement it had before the freeze, so letting go changes little
there. The difference shows where something pure entered the pad: paint (cards 1-2) or a clean piano chord (card 5).

Checks (`renders/paint_smooth/_checks.txt`): 5-minute endless holds (pink, PLATE/HALL/CANYON) and 5-minute freezes with
a paint and a release (the pad playing throughout), at -12 and -6 dBFS RMS: every version within 0.17 dB of today in
every window, nothing grows more than 0.36 dB (today the same). Freezes let go with nothing playing (DECAY 0.75 and 1):
within 0.15 dB; the release's worst 1 ms click frame within 1.2 dB of today's. On the page, every release click is
within 3 dB of today's; every file's hook line matches its label, and every version that should differ does.

## The fit (30 Nov 2026): pick A in the firmware

The owner picked A, "eases back" (3:8), on all 8 cards, the repeat agreeing. `IV_PAINT_SMOOTH_FIX` (firmware
`PAINT_SMOOTH_FIX=1`, the .bin names gain `-paintsmooth`) builds it in: an unfreeze sets the endless calm full
(`onGesture`), the calm glides back over `voicing::kUnfreezeMotionSeconds` (8 s) and the floor's stillness follows its
smoothstep (`applySpace`, PLATE and HALL; CANYON untouched), the same maths as the desktop's `IV_UNFREEZE_MOTION=3:8`.

- **Flash** (clean `firmware/build`, release / profile / m0test): with the fix 112,572 / 127,256 / 83,556 (68 B under
  112,640); without it 112,548 / 127,224 / 83,556. The fix costs +24 B. Room found, the same maths: `Engine::reset` calls
  `morphStopTwin` for the twin's stop instead of its own copy of those nine lines (-80 B). Tried and dropped:
  `map::layer` for the smoothstep (+8 B: the call's set-up costs more than the three multiplies).
- **Gates.** Fix off: `tools/same_render.py` SAME 60/60 against 0647623, as desktop builds and as firmware-defines
  builds (`IV_FIXED_VOICINGS IV_LEAN_LOOPS`). Fix on: a firmware-defines renderer (`+ IV_PAINT_SMOOTH_FIX`) reproduces
  the page's 8 A renders to the bit (raw sha1s in `renders/paint_smooth/_verify.txt`), and so does the desktop hook.
  ctest 100 % of 30. `tools/pages/paint_smooth_checks.py` on the fitted renderer: the holds, freezes and let-go checks
  all within the limits (its "HOOK?" flags are expected: the fitted build has no desktop hook).
