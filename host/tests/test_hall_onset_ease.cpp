// HALL's movement as a slow drift that eases in (v1.0.86, ADR 0064; the owner's pick D on renders/hall_motion2): HALL's
// modulation floor moves at a quarter of its pace, and a strike slows that pace, which eases back (the calm falls over 4 s
// from full, a smoothstep), so a new phrase starts stiller and wavers in instead of dropping into a chorus at ~1 s.
// Measured here: a strike out of silence calms about half way, not fully. The jump is the dry's ~10 ms level over its own
// ~1.5 s mean, and as the mean catches up that falls as about 10 log10(1.5 s / t), so the 18 dB of a full calm lasts only
// ~25 ms of a strike's first 0.15 s rise: the calm peaks near 0.55 (the pace down to ~0.45 of the quarter) and is back in
// ~2.2 s. That is what renders/hall_motion2's D did (the port renders it to the bit).
//
// Asserted on the floor's pace (Fdn::floorPace, x the base pace), HALL DECAY 0.7, SIZE 0.5, fully wet:
// - at rest, a quarter (0.25), and CANYON's twice (2) untouched by strikes;
// - a chord struck out of silence slows it within 0.3 s (under 0.6 of the quarter), then it comes back gradually, all the
//   way 1.5-4.5 s after the strike;
// - the return is smooth: no block moves the pace by more than a tenth of the quarter;
// - repeated playing (the chord every 0.5 s for 14 s) doesn't hold it still: over 6-14 s the pace averages at least half
//   the quarter and reaches 0.9 of it between the strikes;
// - steady noise calms it once, at its start, and it's back by 6 s while the noise goes on;
// - the output stays finite.

#include "DecayKnobFor.h"
#include "dsp/Engine.h"

#include <cmath>
#include <cstdio>
#include <memory>
#include <string>
#include <vector>

namespace {

int failures = 0;

void check(bool ok, const std::string& what)
{
    std::printf("%s  %s\n", ok ? "PASS" : "FAIL", what.c_str());
    if (!ok) ++failures;
}

constexpr float kSr = 48000.0f;
constexpr int   kBlock = 48;
constexpr float kQuarter = 0.25f;

float uniform(uint32_t& s)
{
    s = s * 1664525u + 1013904223u;
    return float(int32_t(s)) * (1.0f / 2147483648.0f);
}

// A piano-like chord struck at each of `strikes` (s): four partials, a 0.4 s decay, peak ~0.3.
float chord(double t, const std::vector<double>& strikes)
{
    float x = 0.0f;
    for (double at : strikes) {
        const double u = t - at;
        if (u < 0.0 || u > 3.0) continue;
        const double env = std::exp(-u / 0.4);
        x += float(env * (0.12 * std::sin(2 * M_PI * 220.0 * u) + 0.1 * std::sin(2 * M_PI * 277.2 * u)
                          + 0.08 * std::sin(2 * M_PI * 329.6 * u) + 0.05 * std::sin(2 * M_PI * 880.0 * u)));
    }
    return x;
}

struct Run {
    std::vector<float> pace; // per block
    bool finite = true;
};

// noiseFrom >= 0: steady noise (0.1) from then on instead of the chords.
Run run(int space, const std::vector<double>& strikes, double secs, double noiseFrom = -1.0)
{
    auto e = std::make_unique<iv::Engine>();
    e->prepare(kSr, kBlock);
    e->setParam(iv::ParamId::Space, iv::switchToNormalised(space));
    e->setParam(iv::ParamId::Decay, decayKnobFor(0.7f));
    e->setParam(iv::ParamId::Size, 0.5f);
    e->setParam(iv::ParamId::Mix, 1.0f);
    e->reset();
    const int blocks = int(secs * kSr) / kBlock;
    std::vector<float> l(kBlock), r(kBlock), ol(kBlock), orr(kBlock);
    uint32_t s = 11;
    Run res;
    for (int b = 0; b < blocks; ++b) {
        for (int i = 0; i < kBlock; ++i) {
            const double t = double(b * kBlock + i) / kSr;
            const float x = noiseFrom >= 0.0 ? (t >= noiseFrom ? 0.1f * uniform(s) : 0.0f) : chord(t, strikes);
            l[size_t(i)] = x;
            r[size_t(i)] = 0.8f * x;
        }
        e->process(l.data(), r.data(), ol.data(), orr.data(), kBlock);
        for (int i = 0; i < kBlock; ++i)
            if (!std::isfinite(ol[size_t(i)]) || !std::isfinite(orr[size_t(i)])) res.finite = false;
        res.pace.push_back(e->fdn().floorPace());
    }
    return res;
}

int blockAt(double t) { return int(t * kSr) / kBlock; }

// The first block at or after `from` (s) where the pace is at least `level`, in s (-1: never).
double firstAtLeast(const Run& r, double from, float level)
{
    for (int b = blockAt(from); b < int(r.pace.size()); ++b)
        if (r.pace[size_t(b)] >= level) return double(b) * kBlock / kSr;
    return -1.0;
}

} // namespace

int main()
{
    // One strike out of 3 s of silence.
    const double at = 3.0;
    const Run one = run(1, {at}, 12.0);
    check(one.finite, "HALL, one strike: the output stays finite");
    check(one.pace[size_t(blockAt(at) - 1)] == kQuarter, "HALL at rest: the floor at a quarter of its pace");
    float low = kQuarter;
    double lowAt = 0.0;
    for (int b = blockAt(at); b < blockAt(at + 1.0); ++b)
        if (one.pace[size_t(b)] < low) {
            low = one.pace[size_t(b)];
            lowAt = double(b) * kBlock / kSr - at;
        }
    const double full = firstAtLeast(one, at + lowAt, 0.999f * kQuarter) - at;
    std::printf("      the strike: the pace down to %.4f (x%.2f of the quarter) %.2f s after it, back %.2f s after it\n",
                double(low), double(low / kQuarter), lowAt, full);
    check(low < 0.6f * kQuarter && lowAt < 0.3, "a strike slows the floor (under 0.6 of the quarter within 0.3 s)");
    check(full >= 1.5 && full <= 4.5, "and it eases back gradually, all the way 1.5-4.5 s after the strike");
    float worstStep = 0.0f;
    for (size_t b = 1; b < one.pace.size(); ++b) worstStep = std::fmax(worstStep, std::fabs(one.pace[b] - one.pace[b - 1]));
    std::printf("      the largest step a block: %.5f\n", double(worstStep));
    check(worstStep < 0.1f * kQuarter, "the pace moves smoothly (no block steps it by a tenth of the quarter)");

    // Repeated playing: the chord every 0.5 s from 1 s to 15 s.
    std::vector<double> often;
    for (double t = 1.0; t < 15.0; t += 0.5) often.push_back(t);
    const Run rep = run(1, often, 15.0);
    double sum = 0.0;
    float top = 0.0f;
    const int b0 = blockAt(6.0), b1 = blockAt(14.0);
    for (int b = b0; b < b1; ++b) {
        sum += rep.pace[size_t(b)];
        top = std::fmax(top, rep.pace[size_t(b)]);
    }
    const double mean = sum / double(b1 - b0);
    std::printf("      repeated playing, 6-14 s: mean pace %.4f, highest %.4f\n", mean, double(top));
    check(rep.finite, "repeated playing: the output stays finite");
    check(mean >= 0.5 * kQuarter, "repeated playing doesn't hold the floor still (mean pace at least half the quarter)");
    check(top >= 0.9f * kQuarter, "and between strikes it moves at nearly the full quarter");

    // Steady noise from 2 s on.
    const Run noise = run(1, {}, 12.0, 2.0);
    const float startNoise = noise.pace[size_t(blockAt(2.2))];
    const float later = noise.pace[size_t(blockAt(8.0))];
    std::printf("      steady noise: pace %.4f at 0.2 s, %.4f at 6 s\n", double(startNoise), double(later));
    check(startNoise < 0.5f * kQuarter, "steady noise calms the floor at its start");
    check(later >= 0.999f * kQuarter, "and it's back by 6 s while the noise goes on");

    // CANYON: its own pace, x2, struck or not.
    const Run canyon = run(2, {at}, 8.0);
    bool steady = true;
    for (float p : canyon.pace) steady &= p == 2.0f;
    check(steady, "CANYON: the floor's pace stays x2 through a strike (HALL only)");
    check(canyon.finite, "CANYON: the output stays finite");

    std::printf("%s\n", failures ? "FAILED" : "ALL PASS");
    return failures ? 1 : 0;
}
