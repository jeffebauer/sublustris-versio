# 0068 — Diffusio: SIZE crossfades the echoes (no pitch bend)

**Status:** Accepted, 3 Dec 2026 (owner: C, the 220 ms crossfade, on all 8 cards of `renders/diffusio_xfade`; level-matched). Diffusio only (ADR 0065): the normal build doesn't change. Built on `proto/diffusio-fw5` (`055266a` the crossfade, `ce75653` the 220 ms pick). Research: `docs/research/diffusio-size-crossfade-2026-12-03.md` (on the branch).

**Context:** the owner on the E test build `3c8ba0f` (3 Dec): "sounding really good! One thing remains that feels out of place: when adjusting size with low diffusion, the pitch of the taps change". SIZE moved the melting echoes' read point with a tape-style glide (ADR 0065), which bends the repeats by up to a semitone while it travels. Asked how a SIZE turn should sound, the owner picked a crossfade with no pitch, like a digital delay's time knob.

**Decision:**
- **Two read heads on the echo line** (`Engine::coldEchoLoop`): when SIZE's gap moves more than 1 % (`kEchoFadeBand`) and no fade runs, the second head starts at the new gap and the read fades over to it; a turn that keeps going steps through fades, each finished before the next. As Ableton's Echo and Delay in Fade mode and the Eventide H90's X-Fade do.
- **The fade: 220 ms** (`kEchoFadeS`; the page's B was 70 ms). Its law sits between linear and equal power (linear + 0.4·x(1−x)(a+b)), measured to stay within about 1 dB of the natural level and the loop's gain ×1.2 at most.
- The repeats' slow wobble stays. A resting knob with the module's noise starts no fades (checked with ±0.0002 every 1 ms).

**Consequences:**
- Cold release 112,620 B (20 B left), paid for by flash savings in the echo loop and `prepare()` (the research note lists them). The normal release stays byte-identical to v1.0.86.
- CPU: a fade adds about 0.7-1 % while it runs; the lap's worst line (98.6 % on `3c8ba0f`) may reach ~99.3-99.6 %. The test build `dist/diffusio-test-ce75653/` needs its lap.
- A slow sweep at 220 ms can sound a touch busier in PLATE (one click-check flag on a long sweep, from the reverb's answer to the faded echoes, not a step in the fade); the owner heard it and chose it.
- Desktop hooks kept on the branch: `IV_ECHO_GLIDE=1` (the old glide, bit-identical), `IV_ECHO_XFADE="ms[,shape]"`.
