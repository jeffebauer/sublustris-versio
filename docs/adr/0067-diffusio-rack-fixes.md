# 0067 — Diffusio: the short-gap spike tamed, the top end and air back

**Status:** Accepted, 3 Dec 2026 (owner: E on cards 01-03, 07 and 08 of `renders/diffusio_fixes` and D on cards 04-06, where E equals D; level-matched). Diffusio only (ADR 0065): the normal build doesn't change. Prototype `proto/diffusio-fixes` `1f9ab6d` (`IV_FIX_*` hooks). Research: `docs/research/diffusio-rack-fixes-2026-12-03.md` (on the branch).

**Context:** the owner's rack notes on the Diffusio test build `e93fa5a` (3 Dec), measured on the desktop against v1.0.86 and `bc794e8` before any fix:
- **"Feels quieter":** not a level drop (within 0.2 LUFS of v1.0.86 at DIFFUSE noon, louder below it); the lost air, a peakier sound than WEAR's density and the limiter at DIFFUSE low read as quieter.
- **"A resonance that spikes; the output LEDs hit red"** (HALL, plucks or stabs, SIZE and DIFFUSE low): the echo loop at short gaps is a comb, and at DIFFUSE 0 the wet ran into the limiter (up to 5.4 dB, red on a quarter of blocks with hot stabs).
- **"Not enough top end":** WEAR's air above 12 kHz was gone (HALL and CANYON run at half rate), and the echo loop's 6 kHz low-pass darkened every repeat.

**Decision (E: all together):**
- **The spike:** the echoes' wet fully left 0.85 → 0.6 (−3 dB, the loop gain kept); under SIZE 0.6 the left end's loop gain and wet ease along a smoothstep toward 0.6 / 0.45 at 25 ms. Hot stabs: the limiter's worst 5.4 → 2.6 dB, red 25 % → 11 % at worst, none on average.
- **Brighter:** the echo loop's low-pass 6 → 10 kHz fully left, 3 → 5 kHz at noon; PLATE's and HALL's highs ring ×1.5 longer at TONE noon (0.45 → 0.675 of the lows', a tent, so TONE's ends are unchanged).
- **Air:** an exciter after the tank, before the limiter (Aphex's chain, US 4,150,253): per side the wet high-passed at 4 kHz, full-wave rectified (even harmonics that follow the level), high-passed twice at 7 kHz, added ×0.8. A shelf can't help: HALL and CANYON have nothing above 12 kHz to lift. About what WEAR at noon added up there.
- **No level make-up:** level-matched, E is within 0.2 LU of v1.0.86 with WEAR at noon at DIFFUSE noon.

**Consequences:**
- **Flash:** E measured 113,004 B against the 112,640 B budget (364 B over; B+D left 52 B). The air is most of it (+216 B ITCM, +64 B flash, +40 B DTCM), the spike's ease +104 B. Savings to find before a test firmware.
- **CPU:** the air runs every sample, about 0.3 % of the M7, against about 1 % headroom on the last lap; a lap must confirm it.
- PLATE at long DECAY rings 1-1.5 dB louder through its tail (the highs last longer; nothing grows).
