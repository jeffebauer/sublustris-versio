# DEPTH and Diffusio's melting echoes (3 Dec 2026; proto/diffusio-depth, renders/diffusio_depth)

The owner asked for three ways DEPTH could play with the melting echoes (docs/research/diffuse-2026-12-02.md, "v3 cold
firmware"), each heard as its own version. On the test firmware (bc794e8) the echo loop reads the predelayed input, so in
NATURAL DEPTH delays the echoes and the reverb together; in BLOOM it only sets the swell; the echoes ignore it.

1. **Echoes first, then the reverb (NATURAL):** the echoes start at once at SIZE's gap; DEPTH holds back only the reverb.
2. **Predelay locked to the echo rhythm (NATURAL, on 1):** DEPTH's wait snaps to a whole number of gaps.
3. **BLOOM's swell slows the melt:** a long DEPTH keeps the repeats clearer while the reverb swells in.

## How established units order predelay, echoes and swell

- **Logic's GoldVerb and PlatinumVerb (Apple, Logic Pro 9 effects manual, ch. 11.4-11.5).** Two separate waits: *Predelay*
  is "the time between the start of the original signal and the arrival of the early reflections", and *Initial Delay*
  "the time between the original signal and the diffuse reverb tail", set "as long as possible, without a noticeable gap
  between the early reflections and the reverb tail". Idea 1 is this split: the echoes are the early part (no wait of their
  own beyond SIZE's gap), DEPTH is the tail's initial delay.
- **ValhallaRoom (valhalladsp.com, "The Early Controls"; from search excerpts, the site refuses automated fetches).** The
  other convention: PREDELAY "delays the onset of the Early and Late reverberation" together, and *Early Send* feeds the
  early section into the late one (0 parallel, 1 in series; "an Early Size of 150 ms or more with Early Send at 1.0" gives
  "a slow onset to the Late reverb"). That is today (A): one wait in front of both, the echoes feeding the tank.
- **Lexicon PCM / 480L (the PCM 80 manual's "RefLvl, RefDly" pages, the 480L v3 "Preecho Delay Time" page; search
  excerpts, the manuals weren't fetchable).** The reflections / pre-echoes have delays and levels of their own beside the
  reverb's predelay: the same separation as Logic's, in the units the field copied.
- **Strymon BigSky (strymon.net, BigSky page; QuickStart).** Pre-Delay is "the time between the dry signal and the onset
  of the reverb", 0-1.5 s, and an external tap switch sets it: a predelay played in time. On Nonlinear and Magneto the same
  knob becomes the feedback of a delay stage that feeds the reverb ("pre-delay feedback comes from the last head"): delay
  into reverb, the echoes ahead of the tank.
- **Eventide H90 (Reverb algorithms manual, 1.1.4).** Hall, TremoloVerb and others: "Pre Delay: pre-delay in milliseconds
  or note-based with Tempo Sync ON". Native Instruments' Raum sets predelay in musical intervals too. Mixing practice (the
  same search: "set predelay to a note value so the reverb lands on the beat", e.g. 1/16 at 120 bpm = 125 ms) is idea 2's
  root, with one caveat from the same sources: locked to the tempo, the predelay can "get lost in the rhythm". Here the
  rhythm is the echoes' own, so the reverb's entry lands on one of them rather than between two (a flam).
- **Meris Mercury7 (QuickStart and manual; Sound On Sound 2016).** Its swell is an envelope on the reverb's input (an Alt
  "Attack Time"; "the attack transients of the input sound are slowed down"), and predelay is a separate Alt control: the
  swell and the wait are independent. Strymon BigSky's Bloom has its own Length and a Feedback around the bloom section
  before the tank. Neither slows a delay's blur with the swell; idea 3 has no direct precedent, so it is built from v3's
  own measured melt (diffuse-2026-12-02.md) rather than a borrowed curve: it moves the loop along DIFFUSE's own path.

No code was copied (ADR 0006): these are manuals and descriptions of behaviour.

## What each idea does (Engine.cpp, `IV_DEPTH_IDEA`; desktop hook, unset bit-identical)

### 1. Echoes first (B)
- In NATURAL, while the echoes run (DIFFUSE under noon), the loop hears the input itself (faded with a SPACE flip, shut
  with the tank's input as before), not the predelayed input. So the first repeat comes one gap after what you play.
- **Where the echoes' tank copy goes:** into the predelay line, added to the input (`lw = l + echoes`). The reverb of the
  dry and of every repeat then arrives DEPTH after each, which is what idea 1 asks ("the echoes play alone for DEPTH, then
  the reverb catches them"), as Logic's Initial Delay holds the whole tail. The alternatives: straight into the tank (the
  repeats' own reverb starting at once: DEPTH would only delay the dry's reverb, and the first repeat's would come before
  it) or a delay line of its own (250 ms x 2 more memory, which the cold build hasn't got). The predelay line already
  exists, its crossfade (ADR 0025) carries the echoes over a DEPTH move like everything else, and nothing new is stored.
- The echoes' wet copy is heard as ever. The one side effect: the tank copy now also passes the input diffusers (as the
  dry does), a few ms; measured as a +0.5 dB tail difference in PLATE at SIZE 0 (below).
- BLOOM and SHIMMER keep today's routing (their predelay is 0 outside CANYON): B equals A there, to the bit.

### 2. On the beat (C)
- Idea 1, and the predelay is `gap x n`, n the nearest whole number to DEPTH's own predelay / gap (CANYON's SIZE part
  included), held until DEPTH moves 0.15 of a gap past the halfway point (no flicking on a knob's noise), capped by the
  0.75 s line. The gap is where the echoes are heading (SIZE's spacing, already held inside 0.1 % against knob noise).
- **No new click path:** the predelay still only changes by the existing crossfade (it jumps once DEPTH or SIZE has rested
  50 ms, the old delay fading out over 0.3 s, equal power). A DEPTH turn steps from repeat to repeat; a SIZE turn lands the
  predelay on the new gap's repeat once SIZE rests, while the repeats themselves glide there over up to ~5 s (the tape-style
  glide), so for those seconds the reverb's entry and the gliding repeat drift apart by up to one glide's worth.
- **The reverb lands with the repeat as it lands with the dry:** at predelay n x gap the dry's reverb enters exactly where
  repeat n is, both then reaching the tank's first reflections the same few ms later.
- **Steps over the knob** (today's 0-250 ms range, x^2, rounded to the nearest repeat):

| SIZE | gap | positions | where DEPTH steps up (knob 0-1) |
|---|---|---|---|
| 0 | 25 ms | 11 (0-10 repeats) | 0.22, 0.39, 0.50, 0.59, 0.67, 0.74, 0.81, 0.87, 0.92, 0.97 |
| 0.25 | 47 ms | 6 | 0.31, 0.53, 0.68, 0.81, 0.92 |
| noon | 87 ms | 4 (0, 87, 173, 260 ms) | 0.42, 0.72, 0.93 |
| 0.75 | 161 ms | 3 | 0.57, 0.98 |
| 1 | 300 ms | 2 (none or 300 ms) | 0.77 |

  **Recommendation:** if C is picked, let DEPTH count repeats instead of milliseconds (0-4 repeats at every SIZE, so noon is
  always "the 2nd repeat"), capped by the 0.75 s line (4 from SIZE 0.75 up to ~0.8, 2 at SIZE 1). In milliseconds the knob is
  a fine 11-step control at small SIZE but a two-position switch at big SIZE. That is two constants and a multiply.

### 3. BLOOM holds the melt (D)
- In BLOOM the loop's melt amount b (0 at DIFFUSE 0, 1 at noon; the allpass blur 0.15 -> 0.70, the damping 6 -> 3 kHz, the
  loop gain 0.75 -> 0.40, the side decorrelators) is eased toward DIFFUSE 0's: b x (1 - 0.6 x DEPTH). The echoes' level
  (into the tank and the wet) keeps DIFFUSE's own b, so DIFFUSE still sets how much echo there is and how far it melts;
  DEPTH only slows the melt, up to 60 % of the way back toward crisp at DEPTH fully right.
- **Why DEPTH itself (the swell's length) and not the swell's progress:** DEPTH is the swell time on a log scale (0.12-4 s),
  so the hold follows the length as the ear hears it. Following each note's progress would need an onset detector and
  would move the loop's blur per note (an allpass coefficient changing under a ringing loop, and a guess about which
  repeat belongs to which note when they overlap). The length version is set once a chunk, glided over 0.1 s (an ONSET
  switch never steps the loop), and can't add energy: every setting it reaches is one of DIFFUSE's own between 0 and the
  knob, all measured to decay (diffuse-2026-12-02.md).
- At DIFFUSE fully left it changes nothing (the repeats are already as crisp as they go), so the page's BLOOM cards are at
  DIFFUSE 0.3. A stronger version could go past DIFFUSE 0 (less blur than the crispest), not tried.
- NATURAL and SHIMMER: D equals A, to the bit.

## Measured (`tools/pages/diffusio_depth_checks.py`, `renders/diffusio_depth/_verify.txt`)

- **The timing does what each idea says** (a lone click, HALL, DECAY 0.6, DIFFUSE 0; ms after the click, the wet path's own
  ~28 ms included). SIZE 0 (25 ms), DEPTH noon (62 ms): A's first repeat 115 ms, the reverb 112 ms (together); B's repeats
  from 54 ms, the reverb still 114 ms; C's reverb 127 ms (the 3rd repeat, 75 ms). SIZE 3/4 (161 ms), DEPTH 3/4 (141 ms):
  A's first repeat 329 ms; B's 182 ms, the reverb 193 ms in both; C's 214 ms (on the 1st repeat, 161 ms). SIZE 3/4 at DEPTH
  noon in C: repeat 0, the reverb at 53 ms (no predelay). The tank's onset trails its trigger by the same ~22 ms whether
  that is the dry (P = 0) or repeat n (P = n gaps).
- **Idea 3's melt** (the loop alone, HALL BLOOM, SIZE noon; per repeat level / spread / kurtosis): at DIFFUSE 0.3 and DEPTH
  0.85 the first repeats are 19 / 40 / 65 ms wide (kurtosis 131 / 11 / 4.4) against today's 33 / 66 / 68 (24 / 4.6 / 3.4),
  the first passes -6.3 / -5.4 / -5.1 dB against today's -8.4 / -7.4 / -6.0: DIFFUSE 0.3 melting as DIFFUSE 0.15 does
  today (-6.3 / -5.4 / -5.2). At DEPTH 0.25 it is
  a slight change (29 / 60 ms); at DIFFUSE 0 none.
- **Identical where they should be:** with the hook unset the cold renderer is SAME 60/60 against b3d696a's (bc794e8's
  code); the normal renderer SAME 60/60 against proto/diffusio-fw's; normal ctest 100 % of 31. On the page B and C render
  identical to A on every BLOOM card, D identical to A on every NATURAL card (so they're left off), and every shown version
  differs from the others.
- **Levels** (every SPACE x SIZE 0 / 0.6 / 1 x DECAY 0.5 / 0.95 x DIFFUSE 0 / 0.3, 2 s of noise then 28 s; against today):
  ideas 1 and 2 -1.8 .. +0.9 dB in the first 4 s (the burst's repeats land earlier, inside the burst, instead of DEPTH
  later) and within +0.1 dB from 4 s on, except PLATE SIZE 0 DECAY 0.5 at DIFFUSE 0: +0.5 / +0.6 dB in the 4-8 s window at
  -52 dBFS. That one is the routing (the echoes' tank copy now through the input diffusers): +0.45 dB at DEPTH 0 too. No
  tail grows: a DECAY 0.95 tail falls from 4-8 s to 16-30 s within 0.14 dB of today's. Idea 3: never louder than today at
  the same DIFFUSE or at DIFFUSE 0 (its own range), its tails within 0.22 dB of today's.
- **Holds:** ten-minute endless holds (DECAY 1) and freezes, SIZE 0 and noon, PLATE / HALL / CANYON, each idea on in its
  ONSET (1, 2: NATURAL DEPTH 0.75 at DIFFUSE 0; 3: BLOOM DEPTH 0.85 at DIFFUSE 0.3): all 36 within 0.25 dB over the ten
  minutes, none growing.
- **Clicks** (1 ms frames over 3 kHz within 40 dB of the wet; a steady chord, drum hits, held tones; HALL / PLATE /
  CANYON): DEPTH 0 -> 1 -> 0 over 20 s in NATURAL at SIZE 0 and noon, DEPTH hopping 0.01 every 0.25 s across idea 2's
  snap points at SIZE 0 (25 ms steps), SIZE 0 -> 1 -> 0 at DEPTH 0.6, and DEPTH 0 -> 1 -> 0 in BLOOM (idea 3): no sweep
  more than +1.0 dB over today's same sweep (the worst: the DEPTH hops on drum hits in PLATE, 9.9 dB against 8.6, 17 dB
  under the wet). The 10 ms level steps on held tones are up to 5-9 dB over today's in ideas 1 and 2: their repeats move
  in time with the knob (a predelay change no longer shifts them, so the held note beats against the repeats as SIZE's
  glide does), not frames; frames at 45-50 dB under the wet (inaudible) were not counted.

## Cost for a cold firmware port (measured: `make -C firmware COLD_DIFFUSE=1 DEPTH_IDEA=<n>`, a measure only)

| | cold release | over the 112,640 budget | ITCM | per sample |
|---|---|---|---|---|
| none (bc794e8) | 112,612 B | 28 B left | 62,712 | |
| idea 1 | 112,692 B (+80) | 52 B over | +72 | ~0: the echo loop's work moves, two adds and a branch more |
| idea 2 (with 1) | 112,788 B (+176) | 148 B over | +168 | ~0: a divide and a floor once a chunk (~1 cycle a sample) |
| idea 3 | 112,724 B (+112) | 84 B over | -8 | ~0: an exp and a few multiplies once a chunk (~3 cycles a sample) |

No new libm calls (cosf expf log10f logf powf sinf sqrtf, as bc794e8). None of the three adds a per-sample stage, so the
last lap's 98.9 % worst line (DIFFUSE fully left) shouldn't move by more than a few tenths; idea 1 runs the same echo loop
earlier in the sample, which is the only one a lap needs to confirm. Each needs bytes found first: idea 1 ~50 B, idea 3
~85 B (less without its 0.1 s glide: a fixed per-chunk step instead of `blockK`'s exp), idea 2 ~150 B. Candidates are
those named for v3 (the radio band's hold, the cold build's WEAR remnants), not measured here.


## Open (for the owner)

- B or A: should the echoes answer at once while DEPTH holds back only the reverb?
- C or B: should the reverb always land on a repeat? If so, should DEPTH count repeats (0-4 at every SIZE) rather than keep
  its milliseconds (11 steps at SIZE fully left, only "none or 300 ms" fully right)?
- D or A in BLOOM: should a long swell keep the repeats clear for longer? Strong enough at 60 %, or should it go further
  (past DIFFUSE 0's crispness)?
- B / C and D are independent (NATURAL vs BLOOM): either, both or neither.

## B in firmware (proto/diffusio-fw2, 3 Dec 2026)

The owner picked B on all five NATURAL cards (ADR 0066); "just B for now", so D stays a desktop hook. The cold build's own
path now: in NATURAL, while the echoes run, the loop reads the input before the predelay and its tank copy joins the input
there (Engine.cpp `echoFirst_`). Ideas 2 and 3 aren't compiled into the firmware; the desktop hook keeps `IV_DEPTH_IDEA` 1
(as built, B), 0 (bc794e8's routing, A) and 3 (B and BLOOM holding the melt, D); `make COLD_DIFFUSE=1 DEPTH_IDEA=3` measures D.
Test firmware: `dist/diffusio-test-e93fa5a/` (built from e93fa5a).

**One fix the page didn't need: ONSET switches.** Moved at once with the ONSET switch (as the prototype did), the loop's input
jumped by the predelay's length and its tank copy stepped into SHIMMER's recorder: test_soak_regressions' ONSET checks
failed at up to x48 the steady sound's sharpest step (MASSIVE BLOOM -> NATURAL) and SHIMMER coming in at x34. The route now
follows the swell's ONSET (`swellOnset_`), so it moves at the swell's silent point (the existing ONSET dip, 50 ms out and in),
and the loop's input and tank copy dip with it (`1 - onsetDip_`: exactly 1 otherwise, so the steady sound keeps its bits).
The echoes and their wet copy ring on through the switch.

**Flash** (cold release, against 112,640 B; `nm` against bc794e8's cold ELF):

| | cold release | budget | ITCM |
|---|---|---|---|
| bc794e8 | 112,612 B | 28 left | 62,712 |
| B as the prototype compiled it (`DEPTH_IDEA=1`) | 112,692 (+80) | 52 over | 62,784 |
| B's clean path (process +98 to +110, applySpace +16) | 112,724 (+112) | 84 over | 62,832 |
| ERA sent once: no per-chunk ERA in the cold build | 112,516 (-208) | 124 left | 62,648 |
| the ONSET dip (coldEchoLoop +20; the route test smaller) | **112,532** | **108 left** | **62,664** |
| D on top (`DEPTH_IDEA=3`, a measure) | 112,644 (+112) | 4 over | 62,664 |

Where the bytes came from: the cold build's Neve share is 0 every chunk, so each tank's ERA never changed after its first
send. Its per-chunk plumbing went (applySpace -156: the loopEra and twin's tEra sums, the three `eraChanged` tests, the four
`setEra` and `setExtraRate(0)` calls; `eraChanged` -68; `memcmp` -32 and its veneer -8); `prepare()` now sends each tank its
ERA once (+76: only the 40 Hz mean follower's coefficient, which nothing resets after). Same bits: on bc794e8's routing
(`IV_DEPTH_IDEA=0`) the cold Renderer is SAME 140/140 against bc794e8's. Net against bc794e8: -80 B. No new libm calls (cosf
expf log10f logf powf sinf sqrtf, as bc794e8). RAM unchanged (.bss 502,500, DTCM 93,664, D2 258,280: `echoFirst_` sits in the
cold flags' padding). Cold profile 128,196 B (+112: the lap's NATURAL lines). Normal release 112,596 B, cmp-identical to
v1.0.86; normal profile 127,900 as before.

**Checks** (`tools/pages/diffusio_fw2_checks.py`; the identity runs: same_render's cases, each also at DIFFUSE 0 and 0.25):
- The cold Renderer against proto/diffusio-depth's `IV_DEPTH_IDEA=1`: SAME 140/140 (none of those cases switches ONSET).
  BLOOM and SHIMMER (every case at DIFFUSE 0 and 0.25) against bc794e8's: SAME 159/159; D (`IV_DEPTH_IDEA=3`) against the
  prototype's there: SAME 159/159. Normal build: SAME 60/60 against proto/diffusio-fw, ctest 100 % of 31.
- Cold ctest: 10 of 31 fail, the same ten as bc794e8's cold build (density, era, fdn, golden, massive, motion, output,
  plate_freeze, plate_xfade, twin_level: tests that assume the normal build). Inside them, new failing lines: test_massive's
  "SHIMMER at TIME 0 is the plain reverb" (B by design: NATURAL's echo copy now passes the input diffusers), two more of
  test_twin_level's v1.0.41 level lines (MASSIVE, HALL), one more of test_density's MASSIVE SIZE 1 crossings (reads nan with
  the echoes moved), test_era's SPACE 1 "turned down" (+9.9 dB against +9.0). Lines that pass now: test_era's "grit's start"
  in both spaces (15.6 / 14.6 -> 6.7 / 5.6 dB), plate_freeze's PLATE full SIZE click. test_soak_regressions passes: ONSET
  bursts x0.89-1.19 (bc794e8 x0.82-1.11), SHIMMER coming in x2.3-2.5 (x2.4-2.6).
- ONSET switched every 4 s (NATURAL -> BLOOM -> SHIMMER -> NATURAL -> SHIMMER -> BLOOM -> NATURAL) with the echoes ringing,
  chord / hits / held tones, PLATE / HALL / CANYON, SIZE 0 and noon: every switch within +2.1 dB of bc794e8's (the closest:
  NATURAL -> SHIMMER on hits in PLATE, 8.1 against 6.0 dB, 11 dB under the wet); the worst frame anywhere 9.4 dB, as today.
- SPACE flips in NATURAL with the echoes (the same six flips, SIZE 0 / noon / 1): within +1.6 dB of bc794e8's, but CANYON ->
  HALL at SIZE 1 on the chord: 25.7 dB, 40 dB under the wet, against 21.5 dB, 45 under. It is the morph's own click (the same
  millisecond, 39 ms into the flip; absent from the echo wet alone), less covered: in B the echoes' tank copy fades with the
  flip, in A it kept feeding the tank. A scan of CANYON's flips at SIZE 0.75 / 0.9 / 1 x DEPTH 0 / 0.3 / 0.6 / 1 (chord, held
  tones): bc794e8's frames reach 24.1 dB (the loudest 29-33 dB under the wet), B's 25.8 dB (29 under), setting by setting
  either way (some 20 dB quieter, some up to ~9 dB louder, those mostly 45-60 dB under the wet).
- Sweeps in NATURAL at DIFFUSE 0: DEPTH 0 -> 1 -> 0 at SIZE 0 the worst of nine 8.5 dB (today 10.2), at noon 9.3 (10.0); SIZE
  0 -> 1 -> 0 at DEPTH 0.6 8.8 (8.2); the closest to today's +0.2 dB.
- Ten-minute endless holds and freezes in NATURAL (DEPTH 0.75, DIFFUSE 0, SIZE 0 and noon, PLATE / HALL / CANYON): all twelve
  within 0.25 dB, none growing.

**CPU (estimate; the lap decides).** B moves the echo loop earlier in the sample in NATURAL; per sample it adds a branch, two
multiplies for the loop's input and the dip's subtract and two multiplies inside the loop (every ONSET): a few cycles of
the 10k a sample, under 0.1 %. bc794e8's lap never ran NATURAL (its lines are S1 / S2), so the profile build's lap has 14 more
lines at DF0 in NATURAL (68 lines, ~17 min): the four other directions at +50 / +220 ms, the owner's gesture (CANYON <-> PLATE,
FREEZE, SIZE swept) and the heavy CANYON <-> PLATE flips. NATURAL rests SHIMMER's recorder (~1.1-1.4 % of the module), so its
lines should land about a point under the SHIMMER lines at the same flips: ~97.5-98 % for the gesture (bc794e8's worst,
98.9 %, was the SHIMMER gesture PLATE -> CANYON at DF0), which should stay within a tenth or two.

**Open (for the owner):**
- Switching ONSET while the echoes ring, what you play into them dips for ~0.1 s (with the swell's own dip); the echoes
  already ringing carry on. Does that feel right, or should new playing reach the echoes straight through the switch?
- Flipping SPACE out of CANYON at big SIZE, the faint tick that today's builds already have can come through a little
  clearer in NATURAL with the echoes (they no longer feed the reverb through the flip). Worth a listen at SIZE fully right.
- D (BLOOM holding the melt) is 4 B over the budget on top of this build: ~20 B more to find before it can join.

## D in firmware (proto/diffusio-fw3, 3 Dec 2026)

The owner picked D on all three BLOOM cards (ADR 0066). It is now the cold build's own path (desktop and module), on top of
B: in BLOOM the echo loop's melt is `b x (1 - 0.6 x DEPTH)` (Engine.cpp `IV_DEPTH_HOLD`, `echoHold_`), glided over 0.1 s, the
echoes' level keeping DIFFUSE's own b. The desktop hook `IV_DEPTH_IDEA` keeps 1 (B alone, e93fa5a) and 0 (bc794e8's routing);
3 (unset) is as built. The Makefile's `DEPTH_IDEA` measure is gone. Test firmware: `dist/diffusio-test-5d0c072/` (built from
5d0c072).

**The glide kept its exp.** The brief's first candidate, a fixed per-chunk step for the 0.1 s glide instead of `blockK`, came
out larger: `blockK` is already linked (only a call and an 8 B veneer from flash), while `n / (0.1 x 48000)` costs a convert,
a literal and a multiply (+12 B net), and a divide by the sample rate +20 B. So the glide is the prototype's, to the bit.

**Flash** (cold release, against 112,640 B; `nm` against e93fa5a's cold ELF):

| | cold release | budget | ITCM |
|---|---|---|---|
| e93fa5a (B) | 112,532 B | 108 left | 62,664 |
| D as the prototype compiled it (`DEPTH_IDEA=3`) | 112,644 (+112) | 4 over | 62,664 |
| `echoHold_` moved up with the cold scalars (short offsets; processTwoTanks -24, onGesture -16, applySpace -12, process +12, prepare +8; no `Engine()` initialiser) | 112,612 (-32) | 28 left | 62,640 |
| the ONSET switch passed in (applySpace's `attack`, not the knob read again and mapped) | **112,588** (-24) | **52 left** | **62,640** |

Net against e93fa5a: +56 B (coldDiffuseControl +76, the `blockK` veneer +8, the member move -28). No new libm calls (cosf
expf log10f logf powf sinf sqrtf). RAM unchanged (.bss 502,500, DTCM 93,664, D2 258,280: `echoHold_` sits in padding). Cold
profile 128,808 B (+612: the lap's 14 BLOOM lines). Normal release 112,596 B, cmp-identical to v1.0.86; normal profile
127,900 as before.

**Checks** (`tools/pages/diffusio_fw3_checks.py`; the identity runs: same_render's cases plus nine BLOOM DEPTH sweeps, nine
BLOOM still cases at DEPTH 1 and three ONSET-switching cases, at DIFFUSE as built, 0, 0.15, 0.25 and 0.3):
- Against the prototype's `IV_DEPTH_IDEA=3` (9c1cabd's cold Renderer): SAME 325/325, sweeps and switches included: D is the
  prototype's, bit for bit.
- Against e93fa5a's cold Renderer at DIFFUSE as built, 0, 0.25, 0.5, 0.75: SAME 301/325; the 24 that differ are BLOOM (and
  the ONSET-switching cases) at DIFFUSE 0.25, as they should. NATURAL, SHIMMER, DIFFUSE 0 and DIFFUSE 0.5 and above: SAME.
  With `IV_DEPTH_IDEA=1` the new Renderer equals e93fa5a's everywhere (203/203). Normal build: SAME 60/60 against
  proto/diffusio-fw2's, ctest 100 % of 31.
- Sweeps in BLOOM (SIZE noon, chord / hits / held tones, PLATE / HALL / CANYON), the worst 1 ms frame against e93fa5a's same
  sweep: DEPTH 0 -> 1 -> 0 at DIFFUSE 0.15 within +0.2 dB (worst of 9 15.6 dB, e93fa5a's 15.5), at 0.3 +0.3 (9.9 against
  9.6), at 0.45 +0.0 (8.9, 8.9); DIFFUSE 0.3 -> 0.7 -> 0.3 at DEPTH 1 within +0.5 (worst 7.0 dB, e93fa5a's 14.7). No zipper.
- ONSET switched every 4 s (NATURAL -> BLOOM -> SHIMMER -> NATURAL -> SHIMMER -> BLOOM -> NATURAL) at DIFFUSE 0.3, DEPTH 1,
  SIZE 0 and noon: every switch within +0.7 dB of e93fa5a's (SHIMMER -> NATURAL on hits, 5.4 against 4.7, 21 dB under the
  wet); the worst frame anywhere 11.5 dB, e93fa5a's 11.6.
- SPACE flips in BLOOM (DIFFUSE 0.3, DEPTH 1, SIZE 0 / noon / 1): within +1.3 dB (HALL -> CANYON on hits in PLATE at SIZE 1,
  6.1 against 4.8, 1.7 dB under the wet: the hits' own attacks); the worst frame anywhere 7.0 dB, e93fa5a's 6.9.
- Levels (BLOOM; PLATE / HALL / CANYON x SIZE 0 / 0.6 / 1 x DECAY 0.5 / 0.95 x DIFFUSE 0.15 / 0.3 x DEPTH 0 / 0.5 / 1; 2 s of
  noise, then 28 s): against e93fa5a at the same settings 0-4 s +0.00 .. +1.56 dB, 4-8 s -0.34 .. +0.44 dB (clearer repeats
  carry a little more level), never more than +0.11 dB over the louder of e93fa5a's same DIFFUSE and its DIFFUSE 0 (D's own
  range). No tail grows: the fall from 4-8 s to 16-30 s at most 0.36 dB shallower than e93fa5a's (tails under -100 dBFS left
  out: PLATE SIZE 1 DECAY 0.5 is gone by 16 s in both).
- Ten-minute endless holds and freezes in BLOOM (DEPTH 1, DIFFUSE 0.3, SIZE 0 and noon, PLATE / HALL / CANYON): all twelve
  within 0.43 dB from the first minute to the tenth (the widest CANYON's endless hold at noon, -19.8 .. -19.4 dBFS), none
  growing.
- Cold ctest: 10 of 31 fail, the same ten as e93fa5a's cold build (density, era, fdn, golden, massive, motion, output,
  plate_freeze, plate_xfade, twin_level), and the whole log reads the same, line for line (no test runs BLOOM's echoes with
  DEPTH up).

**CPU (estimate; the lap decides).** D is once a chunk: two knob reads, a compare, three multiplies and `blockK` (its 16-entry
memo scanned, ~100 cycles at worst), ~130 cycles a chunk, ~2,000 chunks a second: ~5 cycles a sample of the ~10,000, about
0.05 %. Nothing per sample changes (the loop's coefficients are set once a chunk as before). So the BLOOM lines at DF0.3
should land where the BLOOM lines at DF0 do (the echoes running either way). The profile build's lap has 14 more lines in
BLOOM at DF0.3 with DEPTH fully right (82 lines, ~21 min): CANYON <-> PLATE at FREEZE +50 / +220 ms, the four other
directions at +220 ms, the owner's gesture (4) and the two heavy CANYON <-> PLATE flips.

**Open (for the owner):** is 60 % enough? At DEPTH fully right, DIFFUSE 0.3 melts about as DIFFUSE 0.15 does with DEPTH left;
the stronger version (past DIFFUSE 0's crispness) wasn't tried.
