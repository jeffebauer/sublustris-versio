# HALL's movement as a slow drift that eases in, 30 Nov 2026

The owner on `renders/hall_motion`: "I'm liking the slower, but can we make it more like a slow lfo rather than a
chorus? Even the slower version still feels like chorus-like, and can we also slow the transition from still to
wavering so it feels less abrupt? It still feels like it drops into chorusing rather than smoothly transitioning."
Branch `proto/paint-smooth`, page `renders/hall_motion2`. It follows `hall-onset-chorus-2026-11-30.md`.

## In short

- **The guess was wrong.** The guess: B still sounds like a chorus because every line's read wanders on its own path.
  Making the lines share one wander, all the same way or alternate lines opposite, doesn't make the tail move as one.
  It is as chorus-like as B, and wobblier (8.3 cents against B's 4.5 on a steady sine chord).
  - The reason is the loop. A copy of a note picks up the read's pitch shift on every pass, and the copies in a tail
    have made different numbers of passes. So the copies spread in pitch whether the lines move together or not.
  - This repo already found the same thing for MOTION's wow (`drift-rethink.md`): the tank's per-line wow "averages
    out in a diffuse tail". That is why MOTION's tape transport bends the wet outside the loop, so the whole tail
    moves together.
- **What does make it sway like an LFO:** one slow wow outside the loop, the tape transport's, on HALL's whole wet.
  Combined with the in-loop movement at a quarter pace, it is the only version where the part of the pitch moving
  together (sway, 3.7 c) outweighs the part pulling the copies apart (own, 2.9 c). Today is 2.4 against 4.5, and B
  2.0 against 3.5. Its beating is the slowest of all (2.3 Hz, against 3.5 today and 3.0 for B).
- **The onset:** a strike stops the floor's movement over 0.15 s, then it eases back over 2 or 4 s (a smoothstep, as
  v1.0.85's unfreeze ease). On demo 02 the steadiness now falls gradually from 88 % at 0.6-0.9 s to 66 % by 4-6 s.
  Today drops 83 → 66 % at 0.9 s. Easing the *depth* instead, as the endless calm does, bends the held tail's
  pitch at every strike (the read moves); easing the pace doesn't.
- **Cost:** every slower version rings more reedy on bright tails (the bright lead: today 2.0 ‰, B 5.8, the quarter
  pace 7.4-8.0). That is the trade v1.0.71 settled the other way (ADR 0047).

## What established designs do [S]

- **Lexicon (Griesinger):** "Spin" sets how fast the randomiser moves and "Wander" how far it moves, in ms; they break
  up colouration and small-room modes. Griesinger: at slow rates it is hard to notice they move at all (Lexicon
  960L / PCM92 owner's manuals; "Illusions of space", muzines.co.uk). Their randomisation sits inside the loop, as
  our floor does.
- **Valhalla VintageVerb:** "Random Space" randomises the delays "to reduce metallic artifacts without the pitch
  change" of chorused modulation. "Chorus Space" is the same algorithm with chorused modulation instead. Costello:
  the two "can't be combined", they do very different things in the same place (valhalladsp.com, "ValhallaVintageVerb:
  the modes", 2023). ValhallaRoom: randomised LFOs around 0.5 Hz "smooth out any artifacts in the decay"; above 1 Hz
  they chorus (already cited in `fuller-tail-2026-11-05.md`).
- **Dattorro, "Effect Design Part 1", JAES 45(9), 1997:** the plate's tank allpasses are modulated by one slow LFO (a
  sine near 1 Hz, a few samples' excursion). That is one shared source, but still inside the loop. From memory of the
  paper; ccrma.stanford.edu would not load to re-check.
- **Mutable Instruments Clouds, Rings, Beads:** two slow LFOs (0.5 and 0.3 Hz), about 2 cents, inside the loop
  (`mutable-instruments-reverbs.md`).
- **The tape stage outside the loop:** this repo's own MOTION transport (v1.0.46, `drift-rethink.md`, after ChowTape
  and Kinotone Ribbons): one read point for both channels, so "the whole tail bends together as one tape speed would".
- **Eventide:** no source found on how its halls modulate. The H90 manual's modulation page covers its modulation
  effects, not its reverbs.

So the established in-loop methods are randomisation (Lexicon, VintageVerb's Random) or a slow LFO (Dattorro,
Mutable). Neither moves a diffuse tail as one, because the loop spreads the copies. Units that want an audible,
coherent slow sway put it after the tank: a chorus or vibrato stage, or our tape. None of the sources describe ducking
the modulation on a new note. The onset ease is our own (v1.0.85's unfreeze ease), so it is labelled [E] below.

## The measures

`tools/hall_onset.py`, plus two measures for this question (`tools/hall_char.py`):
- **one-voice** (%): each measured line, demodulated (100 ms), after following its own slow pitch (300 ms).
  Coherence over 400 ms. ~100 % means a single voice, even a gliding one; detuned copies fall.
- **beat** (Hz): the centroid (0.1-8 Hz) of the line's level beating. A chorus beats faster.
- **sway / own** (cents): the lines' slow pitch (300 ms), split into the part all lines share (level-weighted mean,
  RMS) and the rest. Sway is what an LFO is; own is what a chorus is.
- **reedy** (‰): ADR 0047's upper peaks on a bright tail (`hall_motion.py`).

Single takes scatter by about ±1 cent, so the onset table is the mean of 5 time offsets.

### The guess, against controls (a steady sine chord at 147-1476 Hz, HALL DECAY 2:30, 1-6 s)

| version | wobble c | one-voice % | beat Hz | sway c | own c |
|---|---|---|---|---|---|
| T today | 6.8 | 72 | 3.47 | 2.4 | 4.5 |
| B half pace | 4.5 | 81 | 2.96 | 2.0 | 3.5 |
| B, lines sharing line 0's wander | 8.3 | 77 | 3.50 | 2.5 | 4.7 |
| B, alternate lines opposite | 5.3 | 81 | 2.83 | 2.1 | 4.4 |
| B, half shared | 6.7 | 79 | 3.24 | 2.3 | 4.1 |
| quarter pace | 3.2 | 85 | 2.64 | 1.8 | 3.1 |
| quarter pace + sway 12 c, 0.2 Hz, ease 4 s (C) | 4.6 | 85 | 2.32 | 3.7 | 2.9 |
| floor off | 1.0 | 98 | 2.14 | 0.4 | 0.9 |

Sharing the wander doesn't raise sway and doesn't lower own. Only the pace and the out-of-loop sway move them.

### The onset (demo 02, wet, no freeze tap, the mean of 5 offsets; wobble c / steadiness %)

| version | 0.6-0.9 | 0.9-1.2 | 1.2-1.6 | 1.6-2.0 | 2-3 | 3-4 | 4-6 |
|---|---|---|---|---|---|---|---|
| T today | 5.0/83 | 7.1/66 | 6.9/72 | 7.4/60 | 8.1/57 | 9.6/50 | 8.8/51 |
| B half pace | 4.7/86 | 5.9/76 | 6.6/75 | 6.5/63 | 6.3/71 | 8.7/60 | 8.5/55 |
| C slow sway, ease 4 s | 4.7/88 | 5.7/74 | 6.4/80 | 7.1/73 | 6.9/71 | 8.1/65 | 7.6/61 |
| D quarter pace, ease 4 s | 4.5/88 | 5.6/77 | 5.8/83 | 6.3/79 | 5.3/83 | 6.4/75 | 6.8/66 |
| E quarter pace, ease 2 s | 4.5/87 | 5.5/77 | 5.7/82 | 6.0/77 | 5.8/78 | 6.8/69 | 6.6/61 |
| quarter pace, no ease | 4.7/87 | 5.9/78 | 5.7/82 | 6.9/76 | 6.2/75 | 6.6/70 | 6.4/65 |
| floor off | 4.3/82 | 5.0/72 | 6.0/79 | 6.6/74 | 6.6/74 | 6.3/76 | 6.2/64 |

Part of the 0.9 s dip is the piano itself: with the floor off it dips too, 82 → 72 %, from its fast first decay.
- **Today:** the movement drops in on top of that dip and stays down (66 → 50 %).
- **D and E:** they follow the floor-off line to about 2-3 s, then fall gradually. E falls sooner (4-6 s: 61 % against
  D's 66 %).
- **C:** the sway comes in over the same ease. C's 0.3-0.6 s reads high (10 c, not shown) because its wet is 21 ms
  late (the transport's centre), so the attack lands in that window.

### Depth or pace? (a strike on a held tail)

A held sine chord, struck by a low thump at 4 s. Measured: the tail lines' pitch in 50 ms steps, the worst step
after the strike, and the mean deviation 4.2-5 s against 3-3.9 s.
- **B:** 12.6 c / 4.6 against 4.7.
- **B, pace eased 4 s:** 18.9 c / 4.9 against 5.7.
- **B, depth eased 4 s:** 45.2 c / 9.5 against 5.1.

Easing the depth moves every read back toward the centre within 0.15 s, which bends the held tail's pitch, here twice
the deviation for the next second. Easing the pace only stops the reads where they are.

### Repeated playing

The piano chord struck every 0.5 s for 10 s, measured 4-10 s (`_checks.txt` 1b): see the checks. The strike is the
level over its own ~1.5 s mean power, so steady playing raises that mean with it, and its jumps stay small.

## The candidates on the page

All are desktop hooks under `#ifndef IV_FIXED_VOICINGS`:
- `IV_HALL_FLOOR="share:pace"` (hall_motion's).
- `IV_HALL_MOTION="share:signs:ease:swayCents:swayHz"`: the shared wander, kept for the record; the onset ease in
  seconds (< 0: the depth instead, the alternative above); the sway through MOTION's transport, wow only.

The candidates:
- **T today** and **B half pace** (hall_motion's): the controls.
- **C slow sway:** `1:0.25` and `0:0:4:12:0.2`. The floor at a quarter pace, one 12 c (wowCents) wow at 0.2 Hz on
  the whole wet, a 4 s ease. The ease also stalls the sway: cents and rate are scaled together, so the read's
  excursion holds and nothing jumps. Its wet is 21 ms later than the others (the transport's centre).
- **D slower, eased 4 s:** `1:0.25` and `0:0:4`.
- **E slower, eased 2 s:** `1:0.25` and `0:0:2`.

## What moves in demo 02 while it's frozen

The previous note measured demo 02's frozen 2-3 s at 10.8 c / 57 %, wobblier than 1.2-1.6 s; with the floor off,
8.1 / 69.

- **The floor:** nothing in it moves. Printed from a scratch build, its depth is 0 from the tap on (freezeMix 1,
  modStill 1).
- **MOTION:** at noon its own movement is off.
- **The twin:** it carries the piano still playing into the freeze, but sits 20 dB under the pad (−42.8 dBFS alone
  at 2-3 s). With it off, the window reads 10.9 c, the same.

A sine chord frozen with nothing played after it shows the same thing. Frozen: T 11-13 c, B about 7, floor off
2.3, each steady over 2.5-9 s. Not frozen: about the same. So what wavers in the pad is the movement held in it.
- **Held copies:** the copies the floor had already pushed off pitch before the tap keep those offsets in the frozen
  loop (a lossless loop doesn't undo a pitch shift) and beat against each other for as long as it's held. They are
  bigger when the floor moved faster before the tap: T more than B.
- **The method's floor:** the rest. With the floor off, frozen 8.1 against 6.6 not frozen. Every reflection is kept at
  full strength, and this measure reads the beating of a dense tail's modes as wobble (`valhalla-comparison.md`).
- **The freeze's own 0.2 s glide out of the floor** may add a small shift of its own as the reads return to centre.
  Not measured separately.

The page's card 2 (demo 02 with no freeze tap) has the same step at 0.9-1.2 s. The chorus arrives with or without
the freeze.

## Porting cost (estimates; release has 68 B free)

Estimated from the code each one needs, not compiled for the module:
- **B or the quarter pace:** a constant in `setFloorPaceExtra` (HALL's −0.5 or −0.75 for 0): about 0-8 B.
- **The onset ease (D, E):** one more mean-power follower, the jump, two `approach`es, a smoothstep, and the floor's
  pace × it in `Fdn::control`. About 100-140 B, and 8 B of RAM. It needs a saving first.
- **The sway (C):** the transport forced on in HALL with wow-only amounts, and the ease's scale. About 50-80 B on top
  of the ease, so 150-220 B in all. CPU: the transport's cubic read runs on every HALL sample, which needs a profile
  lap. The wet arrives 21 ms later.
