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
