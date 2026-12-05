#pragma once
// DIFFUSE for the cold build (Diffusio, ADR 0065; IV_COLD_DIFFUSE; docs/research/diffuse-2026-12-02.md, "Version 2",
// "Firmware test build", "Version 3" and "v3 cold firmware"): the prototypes' numbers, here so the firmware's memory sizes
// (Engine::fastFloats, d2Floats) can see them. 0.5 is as built; below it v3's melting echoes, a grainier loop and half
// MOTION's smear; above it the short chain and the cloud chain mixed in (v2).
#include <cstddef>
#include <cstdint>

namespace iv::voicing::diffuse {

constexpr float kInputTop = 0.8f;   // the input diffusers' coefficient at DIFFUSE 1
constexpr float kLoopTop = 0.7f;    // the in-loop allpasses' coefficient at DIFFUSE 1 (PLATE's decay diffusion 2: kLoopTop - 0.1)
constexpr float kLoopMin = 0.1f;    // the in-loop diffusion at DIFFUSE 0, x today's (never 0)
constexpr float kExtraCoeff = 0.7f; // the short chain's coefficient
constexpr float kExtraSeconds[4] = {0.0017f, 0.0026f, 0.0053f, 0.0071f};
// The cloud chain: Schroeder's series allpasses, 26-8 ms (1249 / 839 / 563 / 379 samples at 48 kHz, primes) at 0.65.
constexpr float kCloudSeconds[4] = {1249.0f / 48000.0f, 839.0f / 48000.0f, 563.0f / 48000.0f, 379.0f / 48000.0f};
constexpr float kCloudCoeff = 0.65f;
// HALL above SIZE noon has no in-loop diffusion as built; DIFFUSE brings it in above 0.5. That joins the loop by a SIZE-style
// crossfade (Fdn: a target crossing 0 waits for the knob to rest), so it joins from kHallJoinAt and leaves under
// kHallLeaveAt: a knob resting near noon, its reading jittering, never sets crossfades going back and forth.
constexpr float kHallJoinAt = 0.53f, kHallLeaveAt = 0.51f;
// The cloud's rings and the echoes' line share one block of memory (the firmware's D2 SRAM): the echoes run only below
// DIFFUSE 0.5, the cloud only above, never both at once. Each ring starts kRingPadFloats after the last one ends, so the
// eight write heads (one position a sample, all in step) fall on different cache sets.
constexpr size_t kRingPadFloats = 128;

// Version 3 (renders/diffuse3, renders/diffuse4; docs/research/diffuse-2026-12-02.md "Version 3: echoes that melt" and "v3 cold
// firmware"): below 0.5 one feedback echo loop (Gardner 1992's allpass loop, Valhalla Delay's diffusion inside the repeats).
// e = 1 - 2 d: 1 at DIFFUSE 0, 0 at noon. The spacing (the line plus the diffuser's lengths) follows SIZE, kEchoShortS at 0
// to kEchoLongS at 1, exponentially (the owner's picks, 3 Dec 2026: 25 ms "a different flavor than the flam-like slower
// times", up to about 300 ms, "longer preferred"). A SIZE turn moves the gap as a digital delay's time knob does, without
// pitch (the owner, 3 Dec 2026: "crossfade, no pitch"; docs/research/diffusio-size-crossfade-2026-12-03.md): the spacing
// holds still inside kEchoFadeBand of where it rests (a knob's noise, about +-0.0002 of SIZE's travel, moves it 0.05 %:
// never), and each time it moves, a second read head jumps to the new gap and the loop's read crossfades to it over
// kEchoFadeS (a law between linear and equal power, kEchoFadeMid); a turn that keeps going steps through fades, each
// finished before the next. (e8f5253's glide, critically damped:
// it headed for the target over kEchoFollowS, at most kEchoMaxRate samples a sample, its speed eased over kEchoVelS, the
// spacing held inside kEchoHysteresis; kept as a desktop hook, Engine::setEchoMovePrototype, for the page and the checks.)
// Each pass: the line, four allpasses (kEchoApSeconds, longest first, Schroeder's order) at kEchoApAt0 .. kEchoApAt5
// (DIFFUSE 0 .. noon), a one-pole low-pass kEchoLpAt0 .. kEchoLpAt5 Hz, a one-pole low cut kEchoHpHz, x the loop gain
// kEchoFbAt0 .. kEchoFbAt5. Its level into the tank: 1 - (1 - e)^2 (= erWeight_), x kEchoTank; into the wet, x kEchoOutAt0 ..
// kEchoOutAt5 as well (the owner, 3 Dec: fully left "a bit louder and longer" before they melt: the loop gain 0.65 -> 0.75
// and the wet 0.7 -> 0.85 there, both back to as before at noon).
constexpr float kEchoShortS = 0.025f, kEchoLongS = 0.300f;
constexpr float kEchoFollowS = 0.06f, kEchoVelS = 0.015f, kEchoMaxRate = 0.05f, kEchoHysteresis = 1e-3f;
constexpr float kEchoFadeS = 0.22f, kEchoFadeBand = 0.01f, kEchoFadeMid = 0.4f; // kEchoFadeMid: the fade's law (coldEchoLoop)
// kEchoFadeS: the owner's pick, 3 Dec 2026, C on all 8 cards of renders/diffusio_xfade (220 ms over 70 ms; ADR 0068)
constexpr float kEchoSizeLn = 2.4849066f; // ln(kEchoLongS / kEchoShortS) (no std::log in the firmware: flash)
// The in-loop allpasses and the two decorrelators, in samples at 48 kHz (primes), each fitting a ring of the short chain
// (coldAp_[c][0..3]: left 128 / 128 / 512 / 512, right 128 / 256 / 512 / 512 floats).
constexpr float kEchoApSeconds[6] = {467.0f / 48000.0f, 353.0f / 48000.0f, 241.0f / 48000.0f, 109.0f / 48000.0f, // the loop's
                                     307.0f / 48000.0f, 421.0f / 48000.0f}; // the two decorrelators
// The loop's four together, in samples at 48 kHz, as prepare() sizes them (the firmware's spacing subtracts it as a constant).
constexpr uint32_t echoApSamples48()
{
    uint32_t n = 0;
    for (int k = 0; k < 4; ++k) n += uint32_t(kEchoApSeconds[k] * 48000.0f);
    return n;
}
static_assert(echoApSamples48() == 1169, "467 + 353 + 240 + 109 samples (241 / 48000 x 48000 rounds under 241 in floats)");
constexpr float kEchoApAt0 = 0.15f, kEchoApAt5 = 0.70f;
constexpr float kEchoSideAt0 = 0.15f, kEchoSideAt5 = 0.65f;
constexpr float kEchoFbAt0 = 0.75f, kEchoFbAt5 = 0.40f;
// ADR 0067 (renders/diffusio_fixes' E, the owner's pick on the rack notes): the loop's low-pass opened, 6 -> 10 kHz at DIFFUSE 0
// and 3 -> 5 kHz at noon (T1: brighter repeats; the same halving, so kEchoLpLn as before), and the echoes' wet fully left
// 0.85 -> 0.6 (S2: the wide lever on the spike at short gaps; the loop gain stays 0.75, as long).
constexpr float kEchoLpAt0 = 10000.0f, kEchoLpAt5 = 5000.0f, kEchoHpHz = 50.0f;
constexpr float kEchoLpLn = -0.6931472f; // ln(kEchoLpAt5 / kEchoLpAt0)
constexpr float kEchoModSamples = 16.0f, kEchoModHz = 0.6f; // the read's wobble (~3 cents): no fixed comb
constexpr float kEchoTank = 0.5f, kEchoOutAt0 = 0.6f, kEchoOutAt5 = 0.7f;
// S1 (ADR 0067): under SIZE 0.6 (kShortGapS, a 111 ms gap: kEchoShortS x exp(kEchoSizeLn x 0.6), the float the desktop's exp
// gives), DIFFUSE 0's loop gain and wet eased along a smoothstep toward kShortFb / kShortOut, all the way at SIZE 0's 25 ms: a
// short loop's comb builds a held note by 1 / (1 - gain). DIFFUSE still glides both to noon's as built.
constexpr float kShortGapS = 0x1.c6c9a6p-4f, kShortFb = 0.6f, kShortOut = 0.45f;
// T2 (ADR 0067): PLATE's and HALL's highs' T60 share x (1 + kToneHighs) at TONE noon, a tent (x1 at TONE's ends).
constexpr float kToneHighs = 0.5f;
// T3 (ADR 0067; docs/research/diffusio-rack-fixes-2026-12-03.md "adding air"): an exciter on the wet after the tank and the
// echoes (Aphex's chain): the side chain above kAirHz (one-pole high-pass), full-wave rectified (its even harmonics), the
// harmonics above kAirHz2 (two one-pole high-passes) added x kAir. HALL's and CANYON's half-rate tanks have nothing above
// 12 kHz: this puts back air there, as WEAR's tape harmonics used to.
constexpr float kAir = 0.8f, kAirHz = 4000.0f, kAirHz2 = 7000.0f;

constexpr size_t pow2(size_t n)
{
    size_t p = 1;
    while (p < n) p <<= 1;
    return p;
}
// A ring as DelayLine::init(arena, samples) takes it: the next power of two above samples + 4.
constexpr size_t ringFloats(float seconds, float scale, float sampleRate)
{
    return pow2(size_t(uint32_t(seconds * scale * sampleRate)) + 4);
}
// The short chain's rings (DTCM), both sides.
constexpr size_t extraFloats(float sampleRate, float rightScale)
{
    size_t n = 0;
    for (int c = 0; c < 2; ++c)
        for (float s : kExtraSeconds) n += ringFloats(s, c ? rightScale : 1.0f, sampleRate);
    return n;
}
// The shared block: the cloud's rings with their pads, or the echoes' line, whichever is longer.
constexpr size_t cloudFloats(float sampleRate, float rightScale)
{
    size_t n = 0;
    for (int c = 0; c < 2; ++c)
        for (float s : kCloudSeconds) n += kRingPadFloats + ringFloats(s, c ? rightScale : 1.0f, sampleRate);
    return n;
}
// The echoes' line: kEchoLongS and the cubic read's room, in half floats (dsp::HalfLine), two to a float.
constexpr size_t erLineSamples(float sampleRate) { return size_t(uint32_t(kEchoLongS * sampleRate)) + 4; }
#ifdef IV_ECHO_LINE_FLOAT // measures only (dsp::HalfLine): the line in floats
constexpr size_t erLineFloats(float sampleRate) { return pow2(erLineSamples(sampleRate) + 4); }
#else
constexpr size_t erLineFloats(float sampleRate) { return pow2(erLineSamples(sampleRate) + 4) / 2; }
#endif
constexpr size_t blockFloats(float sampleRate, float rightScale)
{
    return cloudFloats(sampleRate, rightScale) > erLineFloats(sampleRate) ? cloudFloats(sampleRate, rightScale)
                                                                          : erLineFloats(sampleRate);
}

} // namespace iv::voicing::diffuse
