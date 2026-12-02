# 0066 — Diffusio: DEPTH plays with the melting echoes

**Status:** Accepted, 3 Dec 2026 (owner: B on all 5 NATURAL cards and D on all 3 BLOOM cards of `renders/diffusio_depth`, level-matched). Diffusio only (ADR 0065): the normal build doesn't change. Prototype `proto/diffusio-depth` `1dd928e` (`IV_DEPTH_IDEA`). Research: `docs/research/diffusio-depth-2026-12-03.md` (on the branch).

**Context:**
- In the Diffusio test build (`bc794e8`) DEPTH did nothing for the echoes but delay them: in NATURAL its predelay sat in front of the echo loop, so a longer DEPTH was only a longer silence before the repeats; in BLOOM the swell faded in the reverb under repeats that melted at DIFFUSE's own pace.
- The owner asked how DEPTH could play with the echoes. Three ideas went to a page: B echoes first, C the reverb on a repeat (built on B), D BLOOM holds the melt.

**Decision:**
- **NATURAL: echoes first (B, idea 1).** The echo loop reads the input before the predelay, so the repeats answer at once at SIZE's gap. Their copy into the reverb joins the input inside the predelay line, so the reverb of the dry and of every repeat arrives DEPTH later: DEPTH is how long the echoes play alone. As Logic's GoldVerb/PlatinumVerb keep separate waits for the early part and the tail. No new memory; DEPTH changes use today's predelay crossfade.
- **BLOOM: the swell holds the melt (D, idea 3).** A longer swell keeps the repeats clearer: the loop's blur, damping and feedback eased toward DIFFUSE 0's by `b × (1 − 0.6 × DEPTH)`, glided over 0.1 s. DIFFUSE still sets the overall amount and the echoes' level; it does nothing at DIFFUSE fully left. No established unit found that ties a delay's blur to its swell: built from v3's measured melt.
- **Not picked:** C (the reverb locked to a repeat). SHIMMER unchanged.

**Consequences:**
- **Flash:** +80 B (B) and +112 B (D) measured alone, against 28 B left in the cold release: about 165 B to find before a test firmware (D's glide can drop its `exp` call).
- **CPU:** B moves the echo loop earlier in the sample; a lap must confirm it against the 98.9 % worst line (`docs/research/m3-diffusio-test-bc794e8-lap.log`).
- **Still to check:** ONSET switches while the echoes ring (B changes the routing at the switch) and SPACE flips with both on.
- One known level change: PLATE at SIZE 0, DECAY 0.5, DIFFUSE 0 is +0.5 dB at 4-8 s (−52 dBFS), from the echoes' reverb copy now passing the input diffusers as the dry does.
