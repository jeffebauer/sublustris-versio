# 0060 — MOTION back from the radio: the level hold's make-up follows the band as it leaves

**Status:** Accepted, 13 Nov 2026 (owner, pick C, "make-up follows the knob", on all 7 cards of `renders/radio_return`: PLATE and HALL keys over bass, CANYON pad, each back over 0.3 s and 1 s, and a HALL full mix flicked back in 0.1 s; level-matched, the repeated card agreeing). SPEC v1.0.82. Amends ADR 0036 (the radio band on MOTION's right side). Research: `docs/research/radio-return-2026-11-13.md`.

**Context:**
- **The owner, 13 Nov 2026, at the rack:** "when I've increased MOTION into the radio side to the point where I get noticeable phasing and narrow banding, when I turn the knob back to noon, the level seems to jump as it compensates for the bass frequencies coming back in, then it settles."
- **Measured against a control** (`IV_RADIO_RETURN=9`, the hold at unity): the wet chain's level hold (`EraTexture`, 0.1 s meters above ~200 Hz, its gain gliding over ~0.5 s, up to +15 dB) had made up 7-14 dB for the band's loss in deep radio. MOTION's 80 ms glide takes the band out, but the hold needs 0.1 s to hear it and ~0.5 s to let go, so the full wet came back **+3.7 to +9.8 dB** too loud (worst on bass, HALL) for 1.1-2.2 s. With the hold at unity: no overshoot. MOTION's smoothing plays no part; the meter's one-pole high-pass lets some of the band's lost lows count, so the make-up is largest on bass.
- Established practice: levellers and AGCs take gain down fast and make it up slowly (Giannoulis, Massberg and Reiss, JAES 2012; the Orban 424A); EQs with auto-gain work the make-up out from the settings (Sonnox Claro's hybrid: measured, updated when the curve changes). C follows the hybrid.

**Decision:**
- **As the band's blend falls** past a 0.005 dead band (so a pot's jitter in deep radio can't ratchet the make-up down), the hold's make-up in dB falls with it at once, in proportion to log(1 − 0.7 w) (the band's loss grows faster than its blend near the top), and the output meter is told what the band no longer takes, so the hold doesn't re-learn the old loss. After that the hold goes on as built. Still, or turning towards the radio: as before, to the bit.
- B, "gain drops fast" (a 20 ms meter and ~50 ms gain fall while the band leaves), was not picked: it left a +6 dB bump at worst and pumped down to −1.2 dB on knob noise.

**Consequences:**
- **Sound (the page's measurements, 50 ms K-weighted against MOTION at noon throughout):** the jump's median +0.3 dB (was +4-10 dB), worst +3.2 dB for a 0.1 s drum moment in the full mix; a dip of up to −1.4 dB (−1.6 dB with a hot input at WEAR 0.5, where the tape's share of the make-up leaves with the band's), gone within ~0.5 s. Knob noise (MOTION 0.9 ± 0.01 every 5 ms): within 0.17 dB of a still knob. Level sweep −20 to +6 dB input: never over noon's level. Click check (1 ms frames above 3 kHz at every MOTION move, every SPACE): no worse than before.
- **Flash:** C costs +112 B; paid by one out-of-line `dsp::dbGain` in place of nine `std::pow(10, x / 20)` (−120 B, the same operations, `same_render` 60 of 60 on its own). Release 112,628 B (as before, 12 B left), m0test 83,556, profile 127,344 (+8).
- **Tests and goldens:** no test or golden case moves MOTION back, so `same_render` is 60 of 60 and the goldens don't move. The prototype hook (`IV_RADIO_RETURN` 1 / 2 / 9) stays desktop-only.
- **Not yet on the module:** the module's own pot noise wasn't measured (at noon the band is 0 inside the dead zone, so it can't keep the hold busy there).
