# MOTION back from the radio: the level hold's overshoot (13 Nov 2026)

The owner: "When I've increased MOTION into the radio side to the point where I get noticeable phasing and narrow
banding, when I turn the knob back to noon, the level seems to jump as it compensates for the bass frequencies coming
back in, then it settles. Can we smooth that out?"

## What it is (measured, `proto/radio-return`)
The wear chain's level hold (`core/dsp/EraTexture.h`) compares the chain's input and output (0.1 s power, above
~200 Hz) and glides a make-up gain over ~0.5 s, up to +15 dB. In deep radio the band takes 7-14 dB (K-weighted) off the
wet, mostly lows, and the hold makes nearly all of it up (the wet sits within ~1 dB of noon's). Back at noon the band is
gone within MOTION's 80 ms glide, but the hold still holds its make-up: its meter needs ~0.1 s to see the full wet and
its gain ~0.5 s more to come down.

Renders: MOTION held at full right (or 0.75 of the way) for 10 s, then back to noon over 0.1, 0.3 and 1 s; PLATE, HALL,
CANYON; keys, pad, bass, the full mix; 50 ms K-weighted windows against the same render with MOTION at noon throughout.

| | overshoot, worst | time > 1 dB over | 
|---|---|---|
| as built, from full right | +3.7 (pad, CANYON) to +9.8 dB (bass, HALL) | 1.1-2.2 s |
| as built, from 0.75 | up to +6.6 dB | up to 1.65 s |
| the hold at unity (diagnosis) | none: a plain rise from -7..-14 dB to the full sound | 0 |

So it is the hold, nothing else (MOTION's own 80 ms smoothing only sets how fast the band leaves). The band's lost lows
below 200 Hz do partly reach the meter (its high-pass is one pole), which is why the make-up is that large on bass.

## How established designs handle it
- **Asymmetric time constants** (fast attack, slow release; release usually 1-2 orders slower) are the norm in
  compressors and AGCs, and some AGCs switch to a faster release after a large gain change: Giannoulis, Massberg &
  Reiss, "Digital Dynamic Range Compressor Design: A Tutorial and Analysis", JAES 60(6), 2012
  (https://www.aes.org/e-lib/browse.cfm?elib=16354); the program-dependent release of the Orban 424A manual
  (https://www.manualslib.com/manual/1197031/Orban-424a.html?page=16); the two-release AGC in US patent 6731768
  (https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/6731768). Here the "attack" direction is the gain
  coming *down*. Limit: a fast gain still waits on its meter, so the meter has to be shortened too, and both make the
  hold follow the music for that moment.
- **Make-up computed from the settings, not the signal.** A compressor's automatic make-up is worked out from its
  threshold and ratio (Giannoulis et al. above); EQs' auto-gain is either estimated from the filter curve (feedforward:
  it moves only when a band moves, never with the music; ZL Equalizer's manual, https://zl-audio.github.io/plugins/zlequalizer/manual;
  Techivation M-EQ, https://techivation.com/m-eq/) or measured before / after the filters (feedback, which "will move
  the volume up and down while the music is playing"). Sonnox Claro's Auto Gain is the hybrid: measured, but updated
  only when the curve changes (https://toolbox.sonnox.com/Claro/Auto%20Gain.html).
- The hybrid fits this chain: the hold stays the measured one (it has to cover the tape's squash, which depends on the
  playing), and only the band's leaving moves it at once, as the setting moves.

## Prototypes (renderer hook `IV_RADIO_RETURN`; the firmware is unchanged)
- **B, gain drops fast** (`=1`; the page's B): while the band's blend falls (and 0.3 s after), the meter reads 20 ms and the gain
  comes down in ~50 ms; rises and every other moment as built.
- **C, make-up follows the knob** (`=2`; the page's C): as the blend falls, the make-up's dB falls with it straight away, in
  proportion to log(1 - 0.7 w) (the band's loss grows faster than its blend near full right; a straight line left
  up to 1.9 dB; 0.8 dipped up to 1.2 dB, 0.6 left more overshoot), and the meter is told what the band no longer takes; then the hold carries on.
- Both read the blend's fall past a 0.005 dead band, so knob noise in deep radio can't ratchet the make-up down. Still,
  or going towards the radio, both are as built to the bit.

## Results (the same renders as above; 72 returns per version, WEAR 0 and 0.5)
| | worst jump | median jump | longest > 1 dB | worst dip |
|---|---|---|---|---|
| A, today | +9.8 dB | +6.4 dB | 2.2 s | 0 |
| B, gain drops fast | +6.1 dB | +3.2 dB | 0.65 s | -0.9 dB |
| C, make-up follows the knob | +3.2 dB (one 0.1 s drum moment in the full mix) | +0.3 dB | 0.15 s | -1.4 dB |

- Clicks (1 ms frames > 3 kHz, from each MOTION breakpoint to 1 s after; every SPACE, DECAY 0.7 and endless, WEAR 0.3:
  slow out and back, 0.2 s jumps, a 0.05 s flick back, a wobble, a swing to the left side): no version over today's (A).
- Knob noise in deep radio (MOTION 0.9 ± 0.01 read every 5 ms): C within 0.17 dB of a still knob; B pumps (to -1.2 dB),
  because its fast meter keeps re-arming on the noise's downward steps.
- Input level -20 / -8 / 0 / +6 dB (HALL, WEAR 0.5): C never over noon's; its dip grows with level to -1.6 dB at +6 dB
  (the tape's squash in the make-up comes out with the band's, and the hold takes ~0.5 s to put it back).
- Still, or going towards the radio: both fixes are today's sound, bit for bit (checked on every SPACE).
- At noon the band is 0, so knob noise there can't reach the hold (with WEAR off the chain isn't even running).

## Flash (release, measured on the branch)
C built in as it would ship (a `refW_` member and ~8 lines in `EraTexture::set`, which is `-Os`): +112 B, so 112,740 B
against 112,640 (100 B over). Paid for by one out-of-line `dbGain(db)` (`dsp/EraStages.h`) in place of nine
`std::pow(10, x / 20)` calls (EraTexture, Engine's ERA make-up and room trim, Output's tone shelves and make-up, Mappings'
level trim): -120 B, the same operations, so the same bits. Together: 112,620 B (20 B left, 8 more than today).
