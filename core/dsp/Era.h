#pragma once
// ERA (P4, SPEC §4.7): one wear amount (v1.0.42, the owner's pick C on renders/era_rethink; it replaces
// ADR 0021's five eras). The Neve's warmth stays in the loop as the base, always on; the wear itself is on
// the wet after the loop (dsp/EraTexture.h), with the tape's in-loop compression, hiss and crackle (the
// Engine). This file has the loop's part:
//
//   LoopEra   one per tank line, inside the loop after the line's loss: the
//             always-on soft saturation, with the Neve's even harmonics.
//
// The Neve's darkening is NOT a filter here: a filter in the loop takes its
// loss on every pass, so a short line (many passes a second) would darken and
// drain far faster than a long one, and an infinite tail would die. It scales
// the tank's high-end T60 instead (voicing::kNeveHighRatio, applied with TONE
// through the Jot loss), which is the same at every length. ERA adds no
// darkening of its own (TONE's job) and no pitch movement (DRIFT's).
//
// Every loop gain stays ≤ 1 (SPEC §2.3 rule 2): the soft clip only ever takes
// energy out.
#include "dsp/SizeOpt.h"
#include "params/EraVoicing.h"

#include <cmath>
#include <cstdint>

namespace iv::dsp {

#ifndef IV_FIXED_VOICINGS
// DIAGNOSTIC (docs/research/bass-buildup-2026-11-29.md, desktop only): the loop's soft-clip ceiling, so a render can
// take the clip out (Engine::setBassDiagPrototype). As built it is voicing::kSatCeiling; the firmware uses the constant.
inline float gSatCeilingDiag = voicing::kSatCeiling;
#endif

// The loop's ERA right now (the Engine fills it from voicing::kNeveEven, faded out by a freeze and
// across DECAY's infinite crossover).
struct EraMix {
    float even = 0.0f; // the Neve's x² share into the soft clip
};

// The loop's soft clip: exactly linear below the knee (so a tail at a normal
// level loses nothing, pass after pass: a cubic curve shaved ~0.1 % per
// pass at −20 dBFS and drained an infinite tail in minutes), then a smooth
// rational curve with slope 1 at the knee, never above ±c.
inline float softClip(float x, float c)
{
    const float k = voicing::kSatKnee * c;
    const float a = x < 0.0f ? -x : x;
    if (a <= k) return x;
    const float t = (a - k) / (c - k);
    const float y = k + (c - k) * t / (1.0f + t);
    return x < 0.0f ? -y : y;
}

// PROTOTYPE (renders/bass_fix; docs/research/bass-buildup-2026-11-29.md): the Neve's difference tones kept out of the bass.
//   bit 1 (B1)  the saturation's mean at kBassFixHz instead of 40 Hz (what the x² and the clip add loses everything under it)
//   bit 2 (B2)  the x² term alone through a one-pole high-pass at kBassFixHz before it's added (the 40 Hz mean stays)
// The desktop sets them at run time (Engine::setBassFixPrototype); a firmware sizing build defines IV_BASS_FIX (bits) and
// IV_BASS_FIX_HZ. A release defines neither: the code below is v1.0.83's.
#ifndef IV_FIXED_VOICINGS
inline int   gBassFix = 0;
inline float gBassFixHz = 150.0f;
#define IV_BF_ON(bit) ((gBassFix & (bit)) != 0)
#define IV_BF_HZ gBassFixHz
#define IV_BF_ANY 1
#elif defined(IV_BASS_FIX)
#ifndef IV_BASS_FIX_HZ
#define IV_BASS_FIX_HZ 150.0f
#endif
#define IV_BF_ON(bit) ((IV_BASS_FIX & (bit)) != 0)
#define IV_BF_HZ IV_BASS_FIX_HZ
#define IV_BF_ANY 1
#endif

class LoopEra {
public:
    void prepare(float sampleRate) { sampleRate_ = sampleRate; reset(); }
#ifdef IV_BF_ANY
    IV_SIZE_OPT void reset() { evenMean_ = 0.0f; evenLow_ = 0.0f; }
#else
    IV_SIZE_OPT void reset() { evenMean_ = 0.0f; }
#endif

    // Once per control chunk.
    void set(const EraMix& m)
    {
        mix_ = m;
#ifdef IV_BF_ANY
        evenCoeff_ = 1.0f - std::exp(-6.2831853f * (IV_BF_ON(1) ? IV_BF_HZ : 40.0f) / sampleRate_);
        lowCoeff_ = 1.0f - std::exp(-6.2831853f * IV_BF_HZ / sampleRate_);
#else
        evenCoeff_ = 1.0f - std::exp(-6.2831853f * 40.0f / sampleRate_); // the residual's mean: 40 Hz (5 Hz until v1.0.83)
#endif
    }

#ifdef IV_BF_ANY
    float process(float x)
    {
        return IV_BF_ON(2) ? saturateHp(x, mix_.even, evenCoeff_, evenMean_, lowCoeff_, evenLow_)
                           : saturate(x, mix_.even, evenCoeff_, evenMean_);
    }
#else
    float process(float x) { return saturate(x, mix_.even, evenCoeff_, evenMean_); }
#endif

    // process() over a block of one line (the line-major tank, Fdn::lineFast): io[s] = post *
    // process(pre * io[s]), with the mix and the even term's mean in locals (stores into io can't move
    // them).
    void run(float* io, int m, float pre, float post)
    {
        const float ev = mix_.even, ec = evenCoeff_;
        float mean = evenMean_;
#ifdef IV_BF_ANY
        if (IV_BF_ON(2)) {
            const float lc = lowCoeff_;
            float low = evenLow_;
            for (int s = 0; s < m; ++s) io[s] = post * saturateHp(pre * io[s], ev, ec, mean, lc, low);
            evenLow_ = low;
            evenMean_ = mean;
            return;
        }
#endif
        for (int s = 0; s < m; ++s) io[s] = post * saturate(pre * io[s], ev, ec, mean);
        evenMean_ = mean;
    }

private:
    // Soft saturation, always on, with the Neve's even harmonics. The even term (x²) and the soft clip both add
    // their DC to the line; their sum's slow mean (a 40 Hz one-pole) comes off it, never the line's own sound (x passes
    // untouched), so the loop needs no DC blocker, which would drain the lows of an infinite tail, and a hot tank
    // doesn't rectify into the infrasonic rumble the owner heard as ear pressure (v1.0.83, ADR 0061: renders/sub_rumble's
    // B; until then only the x² lost its mean, at 5 Hz).
    static float saturate(float x, float ev, float ec, float& mean)
    {
#ifndef IV_FIXED_VOICINGS
        const float y = softClip(x + ev * (x * x), gSatCeilingDiag);
#else
        const float y = softClip(x + ev * (x * x), voicing::kSatCeiling);
#endif
        mean += ec * ((y - x) - mean);
        return y - mean;
    }
#ifdef IV_BF_ANY
    // B2: the x² term's own lows (under kBassFixHz) come off it before it's added; the 40 Hz mean as above.
    static float saturateHp(float x, float ev, float ec, float& mean, float lc, float& low)
    {
        const float q = ev * (x * x);
        low += lc * (q - low);
#ifndef IV_FIXED_VOICINGS
        const float y = softClip(x + (q - low), gSatCeilingDiag);
#else
        const float y = softClip(x + (q - low), voicing::kSatCeiling);
#endif
        mean += ec * ((y - x) - mean);
        return y - mean;
    }
#endif

    float  sampleRate_ = 48000.0f;
    EraMix mix_;
    float  evenCoeff_ = 0.001f, evenMean_ IV_ZI;
#ifdef IV_BF_ANY
    float  lowCoeff_ = 0.02f, evenLow_ IV_ZI;
#endif
};

} // namespace iv::dsp
