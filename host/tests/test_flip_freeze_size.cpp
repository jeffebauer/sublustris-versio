// A freeze right after a SPACE flip keeps the pad on the lengths it has (the owner on v1.0.81: one crackle "moving from canyon to
// plate or back, whilst quickly pressing freeze, then unfreezing"; docs/research/m3-v1081-atflip-lap.log, CANYON -> PLATE,
// FREEZE +100 ms, 98.4 %). The flip's snap gave SIZE's memory the knob as it was then, for the new tank; a freeze early in the
// morph sends the change back to the old tank (morphHoldOld), and with the knob's noise in that memory the frozen old tank
// started a SIZE crossfade of all its lines, which ran on through the unfreeze while the change waited for it.
//
// Asserted, at the owner's knobs with a pot's noise on every knob (as the module reads them; the lap's ±2e-4 a block), for
// CANYON -> PLATE, HALL -> PLATE, PLATE -> CANYON and PLATE -> HALL, FREEZE tapped 0.1, 0.15, 0.22 and 0.35 s after the switch and
// again 0.12 s later: the freeze sends the change back (morph log kind 2); the tank in use never crossfades its SIZE from the
// freeze until the change starts again; the change starts again within 1.2 s of the unfreeze (its glide back to the knobs, then
// the flip); the output stays finite.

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
constexpr int   kBlock = 48; // 1 ms, as the module

struct Run {
    bool   finite = true, heldOld = false, xfUnderPad = false;
    double restart = -1.0; // the change's second start (morph log kind 1 after the hold), s after the switch
};

Run run(int from, int to, double freezeAfter)
{
    auto e = std::make_unique<iv::Engine>();
    e->prepare(kSr, kBlock);
    const iv::ParamId ids[7] = {iv::ParamId::Mix, iv::ParamId::Decay, iv::ParamId::Tone, iv::ParamId::Era,
                                iv::ParamId::Size, iv::ParamId::Drift, iv::ParamId::Time};
    const float knobs[7] = {1.0f, 0.7f, 0.5f, 0.5f, 0.8f, 0.5f, 0.8f}; // the owner's (the lap's ATFLIP lines)
    for (int k = 0; k < 7; ++k) e->setParam(ids[k], knobs[k]);
    e->setParam(iv::ParamId::Space, iv::switchToNormalised(from));
    e->setParam(iv::ParamId::Attack, iv::switchToNormalised(2)); // SHIMMER
    e->reset();
    std::vector<float> l(kBlock), r(kBlock), ol(kBlock), orr(kBlock);
    uint32_t noise = 0x2545F491u;
    const auto jitter = [&]() {
        noise ^= noise << 13;
        noise ^= noise >> 17;
        noise ^= noise << 5;
        return float(noise) * (2.0f / 4294967296.0f) - 1.0f;
    };
    const int settle = int(6.0f * kSr) / kBlock, sw = settle + 200, fz = sw + int(freezeAfter * 1000.0), uf = fz + 120;
    Run res;
    int clickPhase = 0;
    for (int b = 0; b < sw + 4000; ++b) {
        for (int k = 0; k < 7; ++k) e->setParam(ids[k], knobs[k] + 2.0e-4f * jitter());
        if (b == sw) e->setParam(iv::ParamId::Space, iv::switchToNormalised(to));
        if (b == fz || b == uf) e->button(true, 0);
        if (b == fz + 10 || b == uf + 10) e->button(false, 0);
        for (int i = 0; i < kBlock; ++i) {
            l[size_t(i)] = r[size_t(i)] = (clickPhase == 0 ? 0.5f : 0.0f);
            if (++clickPhase >= 24000) clickPhase = 0;
        }
        e->process(l.data(), r.data(), ol.data(), orr.data(), kBlock);
        for (int i = 0; i < kBlock; ++i)
            if (!std::isfinite(ol[size_t(i)]) || !std::isfinite(orr[size_t(i)])) res.finite = false;
        const auto& log = e->morphLogForTests();
        int held = -1;
        for (int k = 0; k < log.count; ++k) {
            if (log.events[k].kind == 2) held = k;
            if (held >= 0 && k > held && log.events[k].kind == 1 && res.restart < 0.0)
                res.restart = log.events[k].t - double(sw) * kBlock / kSr;
        }
        res.heldOld = held >= 0;
        const bool xf = e->plate().crossfading() || !e->fdn().xfIdle();
        if (b > fz && res.heldOld && res.restart < 0.0 && xf) res.xfUnderPad = true;
    }
    return res;
}

} // namespace

int main()
{
    const char* names[] = {"PLATE", "HALL", "CANYON"};
    const int pairs[][2] = {{2, 0}, {1, 0}, {0, 2}, {0, 1}};
    for (const auto& p : pairs)
        for (double fz : {0.1, 0.15, 0.22, 0.35}) {
            char tag[96];
            std::snprintf(tag, sizeof tag, "%s -> %s, FREEZE %.0f ms after the switch", names[p[0]], names[p[1]], fz * 1000.0);
            const std::string m = tag;
            const Run v = run(p[0], p[1], fz);
            check(v.finite && v.heldOld, m + ": finite, the freeze sends the change back");
            check(!v.xfUnderPad, m + ", the pad keeps its lengths (no SIZE crossfade until the change starts again)");
            char d[96];
            std::snprintf(d, sizeof d, ", the change starts again %.2f s after the switch", v.restart);
            check(v.restart > 0.0 && v.restart < fz + 0.12 + 1.2, m + d);
        }
    std::printf("%s\n", failures == 0 ? "ALL PASS" : "FAILURES");
    return failures == 0 ? 0 : 1;
}
