# Plateau beside Sublustris, by ear and by numbers (29 Nov 2026)

The owner asked to hear Valley Audio's Plateau against our reverb on the same material, with settings as comparable as
their differences allow, as a frame of reference for movement, spectral range, filtering and decay, and for suggestions.
The source-level comparison is `plateau-vs-plate-2026-11-06.md` (read, not redone); its items 1-3 shipped in v1.0.74
(ADR 0050), so this compares Plateau with that PLATE.

Research only: nothing in `core/` changed, so the firmware is byte-identical. The page is `renders/plateau_compare`
(an index and four sub-pages, 10 cards by 3-5 materials, about 1.1 GB, never published). It's a reference page, not a
pick. Nobody has listened yet: everything below is numbers.

**Marks:** **[M]** measured here; **[I]** inferred; **[S]** read from Valley's source (for understanding only, ADR 0006).

## In short

- **Matched by decay, the two plates are close cousins, and the differences are in the edges.** [M]
  - **Plateau starts sooner and rougher.** It answers at 0 ms and peaks at 30 ms; our PLATE answers at 1 ms and peaks
    at 56 ms. How "up front" they are (C80) is now the same within 0.6 dB. But Plateau's first 100 ms are five times
    spikier (kurtosis 10 against 1.9) and take about 45 ms to fill in, against our 18 ms. You hear a crack with a
    spatter of early echoes in Plateau, a quick bloom in ours.
  - **Plateau's top octave goes dark quickly; ours keeps its air.** With the mids and 4 kHz decaying equally, Plateau's
    8 kHz is already 8-10 dB under its 1 kHz a fifth of a second after a hit (ours 3 dB), and 40 dB under after 2.5 s on a
    5 s plate (ours 22 dB).
  - **Ours carries more low end on music.** Against the dry, our 63-125 Hz sit 2.5 dB higher than the mids on a 5 s
    PLATE and 5.7 dB on a 12 s one. Plateau's stay level with the dry (−1.4 to 0 dB). The 125 Hz decay times are matched,
    so this is how loud the lows are in the tail, not how long they ring.
- **Movement is where Plateau has range we don't.** [M] At matched settings both sit at a few cents of pitch waver. But
  ours tops out around 12 cents (MOTION near full left, where the tape's crinkle and dips also come in) and 20 at full
  left. Plateau's moderate setting is about 21 cents and its lush one about 39, as a chorus between the tank's own paths,
  not a tape bend.
- **Plateau is not a hall or a canyon.** [M] Made 2x or 4x bigger it gets grainy fast (its start's spikiness 9 at 2x, 14 at
  4x; at 4x you hear separate slap echoes for the first 0.2 s). Our HALL and CANYON are far smoother, and CANYON's swell
  and its flat, never-darkening decay have no Plateau equivalent.
- **The endless ends are different designs.** [M] Plateau's Hold leaves the input open: playing over it piled the pad up
  by 15 dB in 10 s. Our FREEZE closes the input and holds the level. At the top of Decay, Plateau's held tail darkens
  steadily (8 kHz 44 dB under the mids after 5 s); our endless tail stays bright (11 dB under).

## 1. What was built and how

- **Plateau:** `ValleyAudio/ValleyRackFree` at commit `86f02e431136a7f5c96a872b99b7115b7e133e05` (8 Nov 2023), cloned
  shallow into this session's scratchpad (outside the repo). Its DSP (`Dattorro.cpp` with the delay, filter and LFO
  headers, `OnePoleFilters.cpp`, `Utilities.cpp`) compiles on its own; no VCV Rack headers were needed. A small driver of
  mine, also outside the repo, reads and writes 48 kHz float audio and converts the knobs the way `Plateau::process` and
  `getParameters` do with no CV patched, per sample, as the module does. No Plateau code, constants or harness is in this
  repo; `tools/pages/plateau_compare.py` only calls the driver by path (`IV_PLATEAU`).
- **Its defaults match the module's:** the same constructor (192 kHz maximum, depth 16, Size up to 4x), then the engine
  rate, 48 kHz. Plateau has **no oversampling**: it runs at the host rate, its delay lengths scaled from Dattorro's
  29,761 Hz. [S] Input ±10 V clamp, −20 dB input pad, 0 dB sensitivity, Diffuse Input on, output clamp: as the module. I
  took 1.0 full scale as 5 V. Its wet is ×10 at full Wet (20 dB hot, it clipped), so renders use Wet 10 % (unity) and are
  then brought to our loudness in the file; the page level-matches the rest.
- **Module quirks the harness reproduces by running the module's own code** [S, M]:
  - its four LFOs and the tank's two pairs of cut filters are never told the sample rate, so they assume 44.1 kHz: at 48 kHz
    the modulation runs 8.8 % faster and the in-loop cut frequencies sit 8.8 % above their labels;
  - with no CV patched, Decay gets +0.1 before its curve (the knob's default 0.55 acts as 0.65);
  - the four cut knobs get +5 before clamping to 10, so only the first half of each knob's travel does anything: High Cut
    0-5 sweeps about 440 Hz to 14 kHz, 5-10 all sit at 14 kHz; Low Cut likewise.
- **Ours:** `iv_render` from this worktree (`build-cmp`), v1.0.83 (`beta/player-feedback` 1e0a143). TONE noon, WEAR 0,
  SIZE noon, DEPTH 0 (NATURAL), BLEND full.
- **Material:** `renders/_material`'s pad, piano, drums and lead (each with its 12 s of silence), and a 0.25 s pink-noise
  hit with 22 s after it. The scratchpad had no demo folder, so no demo sources were used.

### Matching, per card

- **Decay:** Plateau's Decay bisected until its mids' T60 (the geometric mean of 500 Hz, 1 kHz, 2 kHz, single click,
  `iv_render --analyze` on both) equals ours. Then its High Cut so its 4 kHz T60 over the mids' equals ours, then Decay
  again; its Low Cut only where its 125 Hz rang over 10 % longer than ours. Result: every band from 125 Hz to 4 kHz within
  about 10 % on every finite card. [M]
- **Size:** for PLATE, Plateau's Size 0.47 = 0.892x Dattorro's lengths, which is our SIZE noon (`plateScale`). For HALL
  and CANYON, chosen not matched: 2x (Size 0.7) and 4x (Size 1.0, its top).
- **First sound:** Plateau's predelay set so its first sound (−30 dB under its peak) lines up with ours: 0 ms for PLATE,
  3 ms for HALL, 115 ms for CANYON, about 21 ms where MOTION's tape delays our wet.
- **Movement:** by the held 1 kHz note's pitch waver (`tools/pitch_track.py`, 2-7.5 s, p95 of both sides). The waver of a
  reverb's held tone is noisy (the paths beat), so treat these as ±2 cents. Our MOTION noon (about 4 cents) matched
  Plateau's Depth 1.6 at Rate 0; Plateau's own default (Depth 0.5) is stiller, about 2 cents.
- **Level:** by integrated loudness (BS.1770) in the files, then the page's own level-match. Wet only; the page's BLEND
  fader blends the same dry back into both at the same law, so the blend is matched too.

**What couldn't be matched,** said on each card: Plateau's input is mono (a panned source's placement goes); our movement
left of noon is a tape transport bending the whole tail, Plateau's is a chorus between paths; HALL and CANYON are FDNs and
Plateau is one plate; FREEZE and Hold differ by design; endless isn't a T60 on either.

### The cards

| Page | Card | Ours | Plateau (its units) |
|---|---|---|---|
| plate | short | PLATE, DECAY 0.3 | Size 0.47, Decay 0.247, High Cut 4.63 |
| plate | medium | PLATE, DECAY 0.5 | Decay 0.494, High Cut 3.86, Low Cut 3.06 |
| plate | long | PLATE, DECAY 0.7 | Decay 0.624, High Cut 3.89 |
| spaces | hall | HALL, DECAY 0.4 | Size 0.7, Decay 0.276, High Cut 4.40, Low Cut 2.88, predelay 3 ms |
| spaces | canyon | CANYON, DECAY 0.3 | Size 1.0, Decay 0.417, cuts open, predelay 115 ms |
| motion | still / moderate / lush | PLATE 0.5, MOTION 0.5 / 0.28 / 0.1 | B Rate 0 / 0.19 / 0.25, Depth 1.6 / 0.55 / 0.75; C (Plateau's own) 0 / 0.2 / 0.3, Depth 0.5 / 1.5 / 3 |
| endless | endless | PLATE, DECAY 1.0 | Decay 0.9 (its top), cuts open |
| endless | freeze | PLATE 0.5, FREEZE tapped at 3 and 16 s | as plate medium, Hold held 3-16 s |

Rows: pad, piano, drums, lead, hit (motion: pad, lead, piano; endless: pad, piano, drums). Every card's files were checked
to differ (no two renders share a hash), to sit under −0.3 dBFS, and to match the dry's length; FREEZE's engagement was
checked (ours decorrelates from the unfrozen render after 3 s; Plateau's grows by 15 dB while held). `_verify.txt` on the
page has every number below.

## 2. The measurements

Decay per band (s) at 125 Hz / 1 kHz / 4 kHz / 8 kHz, ours then Plateau [M]:

| Card | Decay ours | Decay Plateau | Peak ms | C80 dB | Start's spikiness | Fill-in (grain, s) |
|---|---|---|---|---|---|---|
| PLATE short | 2.2 / 2.2 / 1.9 / 1.7 | 2.4 / 2.1 / 1.9 / 1.6 | 56 · 30 | −1.6 · −2.2 | 1.9 · 10.0 | 0.016 · 0.044 |
| PLATE medium | 5.5 / 5.4 / 4.0 / 3.2 | 5.4 / 5.6 / 3.9 / **2.4** | 56 · 30 | −4.7 · −5.2 | 1.9 · 10.0 | 0.018 · 0.045 |
| PLATE long | 13.6 / 11.8 / 6.6 / 4.7 | 14.4 / 11.8 / 6.5 / **3.3** | 56 · 30 | −7.2 · −7.7 | 1.9 · 10.0 | 0.019 · 0.045 |
| HALL | 5.1 / 5.1 / 4.4 / 3.5 | 5.1 / 5.1 / 4.4 / 3.5 | **78** · 34 | **−6.2** · −3.3 | 2.8 · 9.2 | **0.009** · 0.047 |
| CANYON | 17.9 / 18.0 / 17.8 / **17.9** | 18.6 / 18.1 / 15.2 / 11.3 | **1012** · 145 | −9.8 · −6.0 | 1.5 · **14.2** | 0.000 · **0.187** |

The tail's colour, the hit, 8 kHz against 1 kHz at 0.2 s and 2.5 s after it (dB) [M]:

| Card | Ours | Plateau |
|---|---|---|
| PLATE medium | −3 → −22 | −10 → −40 |
| PLATE long | −3 → −22 | −10 → −41 |
| HALL | −2 → −14 | −8 → −20 |
| CANYON | −3 → −3 | −7 → −12 |
| Endless (0.2 → 5 s) | −3 → −11 | −8 → −44 |

Music (the mean over pad, piano, drums, lead) [M]:

| Card | Lows (63 + 125 Hz re 1 kHz, against dry) | L/R correlation (0 wide) | Mono fold (dB) |
|---|---|---|---|
| PLATE short | −0.6 · 0.0 | −0.08 · 0.19 | −3.5 · −2.3 |
| PLATE medium | **+2.5** · −1.4 | −0.03 · 0.09 | −3.2 · −2.7 |
| PLATE long | **+5.7** · −0.2 | 0.00 · −0.01 | about −3 both |
| HALL | **+3.3** · −1.2 | **0.40** · 0.11 | about −1 both |
| CANYON | **+3.7** · +0.3 | 0.38 · 0.16 | about −1 both |

On a single click Plateau's start is close to mono on both sides (early IACC 0.64; at 4x 1.00), ours is wide from the
first moment (0.06-0.13): Plateau sums its input to mono [S]. On stereo music both end up wide.

Movement, the held note's waver (p95 cents at rate Hz) [M]:

| Card | Ours | Plateau matched | Plateau's own |
|---|---|---|---|
| Still | 4.2 at 0.24 | 6.5 at 0.33 | 2.1 at 0.25 (its default) |
| Moderate | 6.5 at 0.77 | 9.3 at 0.57 | 21.4 at 3.5 |
| Lush | 11.9 at 0.53 | 17.1 at 0.45 | 39.4 at 1.5 |
| HALL / CANYON at MOTION noon | 10.1 / 9.9 | 4.4 / 3.7 | |

The matched Plateau versions read a few cents over ours: its depth knob moves in coarse steps of waver at these rates
and the grid I searched stopped there. Our full-left MOTION reads about 20 cents.

Endless and FREEZE (pad, LUFS) [M]: ours endless, 6 / 12 / 18 / 24 s: −15 / −15 / −18 / −19, holding after the pad stops
(−21 dB RMS at 20 and 25 s); Plateau's −19 / −15 / −14 / −16, keeping what comes in. FREEZE: ours holds about the played
level (−18 to −17 dB RMS); Plateau's Hold climbs from −32 to −17 dB RMS between 2 and 15 s.

## 3. In plain words, card by card

- **PLATE.** The same body and length. Plateau speaks a moment sooner and with more "crackle" in its first tenth of a
  second, then turns dark and soft on top, almost felted on a long tail; ours keeps a silvery top and a smoother start, and
  sits fuller in the low end as DECAY grows. Movement at matched settings is the same small drift.
- **HALL.** Plateau at 2x is a big plate: it comes at you at once and grainy. Our HALL blooms in (peak 78 ms), is much
  smoother, moves more, and is noticeably narrower on stereo music (correlation 0.40 against 0.11).
- **CANYON.** Plateau at 4x isn't a canyon: you hear separate early slaps and it darkens as it rings. Ours swells over a
  second and keeps every band ringing equally for 18 s. Different instruments.
- **Movement.** Plateau's chorus can get properly lush and seasick; ours stops at a tape wobble with crinkle. Plateau
  can also be stiller than our MOTION noon.
- **Endless and FREEZE.** Plateau's Hold is a looper-like build-up that gets darker and louder as you play; ours is a still
  pad you play over, staying bright.

## 4. What Plateau does better or differently, and what we do better

**Plateau:**
- **A wide, deep chorus inside the tank** (tens of cents, a chorus between paths). Ours can't reach it. [M]
- **Stiller when wanted** (about 2 cents at its default). Our floor keeps about 4. [M]
- **A sooner peak** (30 ms) in a plate, and a much sooner one than our HALL. [M]
- **A lean low end that doesn't grow with Decay.** [M] Whether that's better is the owner's ear; his recent note on the
  crackle clips asked for "less low-mid build-up".
- **Hold as a build-up instrument** (input open). A design choice, not a quality.

**Ours:**
- **A smoother start** at every size (fill-in 2-10x sooner, spikiness 1.5-2.8 against 9-14). [M]
- **Air on top** that lasts (8 kHz falls about half as fast at matched mids and 4 kHz). [M]
- **True stereo in**, placement kept from the first moment. [M]
- **Calibrated decay** (SIZE doesn't change it), HALL's and CANYON's characters, CANYON's swell, an endless tail that
  stays bright and holds its level, a FREEZE that doesn't run away. [M]

## 5. Suggestions for Sublustris, ranked

Flash today: release 260 B free of 112,640; profile 127,032 of 131,072 (4,040 free).

1. **A "chorus" stretch for MOTION: the tank's own path modulation deepens before the tape takes over.**
   - *Musically:* a lush, detuned shimmer between the tail's voices (Plateau's 20-40 cents), not a whole-tail bend; the
     answer to "can it get dreamy without sounding like worn tape?"
   - *Support:* [M] the range gap above; how it should sound is [I].
   - *Cost:* a mapping change in `driftAmounts` (the line share, kTransportLineShare, rising over, say, noon to 10:30),
     about 30-120 B [I]; CPU none (the modulation already runs).
   - *Against it:* v1.0.46 (ADR 0030) moved most of the wobble onto the transport on purpose, and a deeper in-tank
     modulation can bring back the plate's waver on held notes and change the endless tail. Energy and infinite-hold
     checks needed.
   - *Prototype:* a renderer hook scaling the tank's modulation on MOTION's left side; a page with Plateau's C beside it.
   - *The musical question:* "turning MOTION left, should the tail first shimmer, then wobble like tape?"
2. **Check the low end that grows with DECAY (PLATE, HALL, CANYON).**
   - *Musically:* at long PLATE settings the tail sits 5.7 dB fuller below 125 Hz than the dry; on Plateau it doesn't.
     If that's the "low-mid build-up" the owner heard, a leaner long tail.
   - *Support:* [M] the size of it; the cause [I]. The 125 Hz decay is matched, so it comes from how much low energy is in
     the tail, not how long it rings: candidates are the decay make-up and the wet's lift, the Neve, the loop chain. Measure
     with each switched off before designing anything.
   - *Cost:* if it's a make-up curve, ~0 B; a low shelf in the loss filter, ~100-300 B and a few multiplies a sample [I].
   - *Prototype:* a measurement pass first, then a page with 2-3 low-end amounts at long DECAY.
   - *The musical question:* "on a long plate, should the lows bloom or stay lean?"
3. **A sooner HALL peak** (an early tap off the FDN, as PLATE got in v1.0.74).
   - *Musically:* the hall speaks at once and still blooms; it peaks at 78 ms where Plateau peaks at 34 and Valhalla's
     rooms at 35-57 (`valhalla-comparison.md`).
   - *Support:* [M] the peak and C80 gap; that an early tap helps the FDN as it helped the plate is [I].
   - *Cost:* ~16-60 B, two additions a sample [I] (PLATE's was +16 B).
   - *To check:* graininess must stay well under Plateau's; the owner's "cohesive" other-side answer.
   - *The musical question:* "should a hall bloom or speak at once?"
4. **Look at HALL's width on stereo music.**
   - *Musically:* our HALL is the narrowest thing on the page (correlation 0.40; PLATE about 0). If it's the still lows
     (ADR 0052 keeps 0.30 of their side signal on purpose), leave it; if it reaches the mids, widen them.
   - *Support:* [M] the broadband number; where it comes from [I]. A per-band correlation is the next measure.
   - *Cost:* 0 B to measure; a change ~0-100 B [I].
5. **A stiller PLATE at MOTION noon, or not.** Plateau goes to about 2 cents; our floor keeps about 4 (SPEC §2.3 rule 1,
   the floor that kills metallic ringing). Low priority: the floor exists for a reason, and v1.0.74 already halved PLATE's.
   Cost ~0 B.

**Not suggested:** Plateau's open-input Hold (ADR 0009 keeps ours; it can't run away), its dark top (ours is the more
natural air, `valhalla-comparison.md`), a mono input (ADR 0013), its bigger Sizes as a hall (the grain at 2x and 4x).

## 6. Not checked

- **Nobody has listened.** Every statement about the sound is from numbers.
- The waver measure is noisy (±2 cents); the matched movement cards are close, not exact.
- Plateau's damped top: matching 4 kHz with its one-pole High Cut darkens 8 kHz more than ours; a match on 8 kHz instead
  would leave its 4 kHz ringing longer. Either way one band differs, which is itself the difference in filter shape.
- The hit's late readings (5 s) sit near the noise floor on the shorter cards and weren't used.
- Our endless tail's light settle takes a minute or two; 30 s renders don't reach it.
- No firmware, CPU or flash was built or measured for the suggestions; every cost is [I].
- Only TONE noon, WEAR 0, SIZE noon, NATURAL on our side; no SHIMMER, BLOOM or SIZE sweeps.

## Sources

- [ValleyRackFree](https://github.com/ValleyAudio/ValleyRackFree) (GPL-3.0), commit 86f02e4, built and run outside the
  repo as a reference only.
- [Valley Plateau manual](https://valleyaudio.github.io/rack/plateau/).
- `docs/research/plateau-vs-plate-2026-11-06.md`, `valhalla-comparison.md`, `headroom-limiter-2026-11-29.md`.
