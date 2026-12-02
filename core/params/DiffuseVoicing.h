#pragma once
// DIFFUSE v2 for the cold test build (IV_COLD_DIFFUSE; docs/research/diffuse-2026-12-02.md, "Version 2" and "Firmware
// test build"): the desktop prototype's numbers (Engine.cpp's renders/diffuse2 block, IV_DIFFUSE_V=2), here so the
// firmware's memory sizes (Engine::fastFloats, d2Floats) can see them. 0.5 is as built; below it Moorer's early echoes,
// a grainier loop and half MOTION's smear; above it the short chain and the cloud chain mixed in.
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
// The early echoes: Moorer's seven-tap FIR (CMJ 1979, Table 3), its six reflections at twice his times, his gains, each
// panned to one side in turn; x kErTank into the tank and x kErOut into the wet.
constexpr float kErSeconds[6] = {0.0398f, 0.0708f, 0.0778f, 0.0828f, 0.1398f, 0.1592f};
constexpr float kErGain[6] = {1.02f, 0.818f, 0.635f, 0.719f, 0.267f, 0.242f};
constexpr float kErPan[6] = {-0.7f, 0.6f, -0.3f, 0.8f, -0.6f, 0.5f}; // -1 left .. 1 right
constexpr float kErTank = 0.5f, kErOut = 0.5f;
// HALL above SIZE noon has no in-loop diffusion as built; DIFFUSE brings it in above 0.5. That joins the loop by a SIZE-style
// crossfade (Fdn: a target crossing 0 waits for the knob to rest), so it joins from kHallJoinAt and leaves under
// kHallLeaveAt: a knob resting near noon, its reading jittering, never sets crossfades going back and forth.
constexpr float kHallJoinAt = 0.53f, kHallLeaveAt = 0.51f;
// The cloud's rings and the echoes' line share one block of memory (the firmware's D2 SRAM): the echoes run only below
// DIFFUSE 0.5, the cloud only above, never both at once. Each ring starts kRingPadFloats after the last one ends, so the
// eight write heads (one position a sample, all in step) fall on different cache sets.
constexpr size_t kRingPadFloats = 128;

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
constexpr size_t erLineFloats(float sampleRate) { return pow2(size_t(uint32_t(kErSeconds[5] * sampleRate)) + 4 + 4); }
constexpr size_t blockFloats(float sampleRate, float rightScale)
{
    return cloudFloats(sampleRate, rightScale) > erLineFloats(sampleRate) ? cloudFloats(sampleRate, rightScale)
                                                                          : erLineFloats(sampleRate);
}

} // namespace iv::voicing::diffuse
