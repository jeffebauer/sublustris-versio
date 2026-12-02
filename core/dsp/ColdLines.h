#pragma once
// The cold build's lines (Diffusio; IV_COLD_DIFFUSE only: the shipped build's bytes don't move).
//
// HalfLine, the echo line (Diffusio's melting echoes; docs/research/diffuse-2026-12-02.md "v3 cold firmware"): a DelayLine
// whose ring holds IEEE half floats (binary16), so the same block of D2 SRAM holds twice the samples: 16,384 (341 ms at
// 48 kHz) in the 8k floats the line had (170 ms). A half float keeps 11 bits of significand at every level (each sample within
// 2^-12 of itself, ~-78 dB under it on average), so the rounding falls with the sound: a fading or held tail stays as clean
// relative to itself as a loud one, with no ceiling to clip and no fixed floor to buzz on (int16 would have both).
// The M7 converts in one instruction each way (VCVTB, FPv5; the firmware compiles the cold build with -mfp16-format=ieee);
// the desktop's Arm and x86 compilers round the same way (to nearest, ties to even), so the Renderer hears the module's bits.
#include "dsp/Memory.h"
#include "dsp/SizeOpt.h"

#include <cstddef>
#include <cstdint>

namespace iv::dsp {

#if defined(IV_ECHO_LINE_FLOAT) // measures only (a desktop build): the line in floats, to hear the half floats' rounding against
using Half = float;
#elif defined(__arm__) || defined(__aarch64__)
using Half = __fp16;
#else
using Half = _Float16;
#endif

struct HalfLine {
    Half*    buf IV_ZI;
    uint32_t mask IV_ZI, pos IV_ZI, fill IV_ZI; // fill: writes since the last clear(), up to the length (DelayLine's)

    // Room for at least maxDelay + 4 samples, two to a float of the arena (handed out zeroed: +0 in half floats too).
    IV_SIZE_OPT bool init(Arena& arena, size_t maxDelaySamples)
    {
        const size_t n = nextPow2(maxDelaySamples + 4);
        buf = reinterpret_cast<Half*>(arena.take(n * sizeof(Half) / sizeof(float)));
        mask = uint32_t(n - 1);
        pos = 0;
        fill = mask + 1;
        return buf != nullptr;
    }
    // Lazy (as DelayLine's): the line forgets what it holds, no memory is touched.
    void clear() { fill = 0; }
    // The sample written a ticks ago (a = 1: the last write), silence if that was before a clear().
    float ago(uint32_t a) const { return a <= fill ? float(buf[(pos - a) & mask]) : 0.0f; }
    void  write(float x)
    {
        buf[pos] = Half(x);
        pos = (pos + 1) & mask;
        if (fill <= mask) ++fill;
    }
    // DelayLine::readCubic's Catmull-Rom at a fractional delay d >= 2, the same operations; silence until all four of its
    // samples were written since the last clear() (one compare: flash), so a line's first pass starts a sample or two late.
    IV_INLINE float readCubic(float d) const
    {
        const uint32_t di = uint32_t(int32_t(d));
        if (di + 2 > fill) return 0.0f;
        const float t = d - float(int32_t(d));
        const auto  at = [this](uint32_t a) { return float(buf[(pos - a) & mask]); };
        const float x0 = at(di - 1), x1 = at(di), x2 = at(di + 1), x3 = at(di + 2);
        const float c1 = 0.5f * (x2 - x0);
        const float c2 = x0 - 2.5f * x1 + 2.0f * x2 - 0.5f * x3;
        const float c3 = 0.5f * (x3 - x0) + 1.5f * (x1 - x2);
        return ((c3 * t + c2) * t + c1) * t + x1;
    }
};

// ColdAllpass: Allpass (Diffuser.h) on a DelayLine of its own, for the cold chains (DIFFUSE's short and cloud chains, the
// echo loop's six): the same memory, lengths and operations, to the bit, but every member zero-initialised (IV_ZI: no
// constructor code for 22 of them) and the read's lazy-clear test once (DelayLine::read's full() / ago() as one compare).
struct ColdAllpass {
    float*   buf IV_ZI;
    uint32_t mask IV_ZI, pos IV_ZI, fill IV_ZI, length IV_ZI;
    float    coeff IV_ZI;

    // Allpass::init's: a ring of nextPow2(length + 4) floats, handed out zeroed (set-up only: one copy, built for size).
    IV_NOINLINE IV_SIZE_OPT bool init(Arena& arena, uint32_t samples, float g)
    {
        length = samples < 1 ? 1 : samples;
        coeff = g;
        const size_t n = nextPow2(size_t(length) + 4);
        buf = arena.take(n);
        mask = uint32_t(n - 1);
        pos = 0;
        fill = mask + 1;
        return buf != nullptr;
    }
    void  clear() { fill = 0; } // lazy: the ring forgets what it holds
    float process(float x)
    {
        const float d = length <= fill ? buf[(pos - length) & mask] : 0.0f; // silence from before a clear()
        const float v = x + coeff * d;
        buf[pos] = v;
        pos = (pos + 1) & mask;
        if (fill <= mask) ++fill;
        return d - coeff * v;
    }
};

} // namespace iv::dsp
