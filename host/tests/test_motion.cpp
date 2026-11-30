// v1.0.46: MOTION (key "drift"), the owner's picks on renders/drift_rethink. Left side: the tape transport on the wet
// (dsp/Transport.h: wow and flutter with more variance at the far end, Magneto crinkle, a third of round 2's crinkle
// dips), the tank's own per-line wobble cut to a third; right side: the radio band on the wet since v1.0.60 (ADR 0036;
// Wander until then).
// Pins: noon and the dead zone untouched (bit for bit, the transport resting); the left side's depth (p95 cents of a
// held 1.3 kHz, the page's own measure) and its crinkle and dip counts at 9 o'clock, 3/4 left and full left to the
// confirm page's B (left_tape_final/_verify.txt) within 10 %; the right side's stillness and its band; the transport's latency and its
// glide out back to rest; no clicks on MOTION sweeps and flicks, nor from the dips (1 ms frames of the highs against
// their neighbours); no energy growth, and 10-minute infinite holds at DECAY 1 at both ends in every SPACE (the
// per-line change is in the loop); music's loudness within ±1 dB of noon across the knob.

#include "DecayKnobFor.h"
#include "DecayV1052.h"
#include "PitchTrack.h"
#include "Wav.h"
#include "dsp/Engine.h"
#include "dsp/Transport.h"
#include "params/Mappings.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <string>
#include <thread>
#include <vector>

namespace {

int failures = 0;
constexpr float kSr = 48000.0f;
const char* kSpaceName[3] = {"PLATE", "HALL", "MASSIVE"};

void check(bool ok, const std::string& what)
{
    std::printf("%s  %s\n", ok ? "PASS" : "FAIL", what.c_str());
    if (!ok) ++failures;
}

struct Stereo {
    std::vector<float> l, r;
};

struct Setting {
    int   space = 1;
    float drift = 0.5f, decay = 0.7f, size = 0.6f;
};

// The Engine on in (mono, both inputs), 48-sample blocks, the page's settings (ERA 0, NORMAL, TIME 0, MIX 100 %);
// driftAt(t) sets MOTION each block (a CV).
template <typename DriftAt>
Stereo render(const std::vector<float>& in, const Setting& s, DriftAt driftAt, iv::Engine* keep = nullptr)
{
    iv::Engine local;
    iv::Engine& e = keep ? *keep : local;
    e.prepare(kSr, 48);
    e.setParam(iv::ParamId::Space, iv::switchToNormalised(s.space));
    e.setParam(iv::ParamId::Decay, decayKnobFor(s.decay));
    e.setParam(iv::ParamId::Size, s.size);
    e.setParam(iv::ParamId::Era, 0.0f);
    e.setParam(iv::ParamId::Mix, 1.0f);
    e.setParam(iv::ParamId::Time, 0.0f);
    e.setParam(iv::ParamId::Drift, driftAt(0.0));
    e.reset();
    Stereo out{std::vector<float>(in.size()), std::vector<float>(in.size())};
    for (size_t pos = 0; pos < in.size(); pos += 48) {
        e.setParam(iv::ParamId::Drift, driftAt(double(pos) / kSr));
        const int n = int(std::min<size_t>(48, in.size() - pos));
        e.process(in.data() + pos, in.data() + pos, out.l.data() + pos, out.r.data() + pos, n);
    }
    return out;
}
Stereo render(const std::vector<float>& in, const Setting& s, iv::Engine* keep = nullptr)
{
    const float d = s.drift;
    return render(in, s, [d](double) { return d; }, keep);
}

Setting pageSetting(int space, float drift) // the page's SPACEs: SIZE 0.6 (MASSIVE 0.7), DECAY 0.7
{
    Setting s;
    s.space = space;
    s.size = space == 2 ? 0.7f : 0.6f;
    s.drift = drift;
    s.decay = decaySameTailAsV1052(0.7f, space); // the page's tail length (v1.0.53: PLATE / HALL tops 30 / 60 s)
    return s;
}

double p95Of(const Stereo& s) { return iv::test::p95Cents(s.l, s.r, 1300.0, kSr); } // 1.3 kHz, 3-9 s

std::vector<float> heldTones() // the page's tones.wav: 9 s of 700 Hz + 1.3 kHz, 24-bit
{
    std::vector<float> x(size_t(9.0f * kSr));
    for (size_t i = 0; i < x.size(); ++i) {
        const double t = double(i) / kSr;
        double v = 0.15 * (std::sin(2.0 * M_PI * 700.0 * t) + std::sin(2.0 * M_PI * 1300.0 * t));
        if (i >= x.size() - 2400) v *= 1.0 - double(i - (x.size() - 2400)) / 2399.0;
        x[i] = float(std::round(v * 8388608.0) / 8388608.0);
    }
    return x;
}

// ---- Checks ------------------------------------------------------------------------------------------------

void deadZone()
{
    std::vector<float> in(size_t(6.0f * kSr), 0.0f);
    uint32_t seed = 5;
    for (size_t i = 0; i < size_t(1.0f * kSr); ++i) {
        seed = seed * 1664525u + 1013904223u;
        in[i] = 0.3f * float(int32_t(seed)) / 2147483648.0f;
    }
    for (int space : {0, 1, 2}) {
        const Stereo noon = render(in, pageSetting(space, 0.5f));
        bool same = true, rests = true;
        for (float d : {iv::voicing::kDriftDeadLo, iv::voicing::kDriftDeadHi}) {
            iv::Engine e;
            const Stereo edge = render(in, pageSetting(space, d), &e);
            same = same && std::memcmp(noon.l.data(), edge.l.data(), noon.l.size() * sizeof(float)) == 0
                   && std::memcmp(noon.r.data(), edge.r.data(), noon.r.size() * sizeof(float)) == 0;
            rests = rests && e.transport().idle();
        }
        check(same && rests, std::string(kSpaceName[space]) + ": MOTION's dead zone (noon to its edges) renders bit for bit "
                                 "as noon, the tape transport resting");
    }
}

// The wet's first sound at full left lands kBase samples after noon's (the transport's centre: the left side's latency).
// Within 8: the wow moves the read point a few samples off its centre at the impulse (v1.0.64: 1004; v1.0.65's
// wow, x1.25, 1005).
void latency()
{
    std::vector<float> in(size_t(0.5f * kSr), 0.0f);
    in[0] = 1.0f;
    auto onset = [](const Stereo& s) {
        for (size_t i = 0; i < s.l.size(); ++i)
            if (std::fabs(s.l[i]) > 1e-4f) return long(i);
        return -1L;
    };
    const long a = onset(render(in, pageSetting(1, 0.5f))), b = onset(render(in, pageSetting(1, 0.0f)));
    char msg[200];
    std::snprintf(msg, sizeof msg, "MOTION full left: the wet arrives %ld samples (%.1f ms) after noon's (the transport's "
                  "centre, %d; within 8)", b - a, double(b - a) / 48.0, int(iv::dsp::Transport::kBase));
    check(a > 0 && std::labs(b - a - long(iv::dsp::Transport::kBase)) <= 8, msg);
}

// Turned back to noon, the transport glides out and rests (the wet as without it again).
void glideOut()
{
    std::vector<float> in(size_t(20.0f * kSr), 0.0f);
    for (size_t i = 0; i < in.size(); ++i) in[i] = 0.1f * std::sin(6.2831853f * 440.0f * float(i) / kSr);
    iv::Engine e;
    bool restedAt6 = false, restedAt10 = false;
    float centreMid = 0.0f;
    render(in, pageSetting(1, 0.5f), [&](double t) {
        if (t > 8.0 && t < 8.01) centreMid = e.transport().centre();
        if (t > 14.0 && t < 14.01) restedAt6 = e.transport().idle(); // 6 s after the return
        if (t > 18.0 && t < 18.01) restedAt10 = e.transport().idle();
        return t < 2.0 ? 0.5f : t < 8.0 ? 0.0f : 0.5f;
    }, &e);
    char msg[200];
    std::snprintf(msg, sizeof msg, "MOTION noon -> full left -> noon: the transport's centre reached %.0f samples, and "
                  "it rests again within 6 s of the return", centreMid);
    check(centreMid == iv::dsp::Transport::kBase && restedAt6 && restedAt10, msg);
}

// The left side's p95 cents and the transport's counts, v1.0.65's own (ADR 0040, the owner's pick D on
// renders/more_tape: wow and flutter x1.25, the crinkle from ~9:35 at up to 0.9 a second, the dips from ~9:30 on
// half the bursts at full left). Until v1.0.64 (the confirm page's B, HALL's v1.0.57): 9 o'clock 13.8 / 15.4 / 5.6 c,
// no crinkle; 3/4 left 16.0 / 15.2 / 9.6, 13 bursts, no dips; full left 19.9 / 19.8 / 15.1, 34 bursts and 15 dips.
// HALL's and MASSIVE's p95s are with v1.0.63's onset centred (ADR 0039) in the same build: the re-laid early taps move
// this one tone's reading (v1.0.65 alone: HALL 15.2 / 16.8 / 23.0, MASSIVE 7.0 / 11.7 / 19.7).
// v1.0.71 (ADR 0047): HALL's floor x2 and CANYON's x4 at x2 pace add to the left side's depth, PLATE as before. Until
// v1.0.70: HALL 14.6 / 19.2 / 25.0, MASSIVE 5.9 / 11.8 / 19.0.
// v1.0.74 (ADR 0050): PLATE's allpass sine at a fifth of its speed takes the constant waver out from under MOTION: noon 11.7 -> 3.1 c,
// and the left side's own movement stays (what MOTION adds, the root of the difference of squares: 3/4 left 11.8 -> 11.3, full left
// 18.0 -> 18.4, 9 o'clock 8.9 -> 5.1 with noon 3 c instead of 12). Until v1.0.73: PLATE 14.7 / 16.5 / 21.5.
// v1.0.84 (ADR 0062): HALL's first answer puts the held tones themselves in HALL's wet 4-12 ms late, unmodulated by the tank
// (MOTION's transport still carries them), so this one tone's reading wanders less there. Until v1.0.83: HALL 20.4 / 25.2 / 27.3.
// v1.0.86 (ADR 0064): HALL's floor at a quarter of its pace, easing in after the tones start: HALL's noon reading 18.9 -> 4.7 c,
// and MOTION's own movement stays (the root of the difference of squares: 3/4 left 13.6 -> 12.1, full left 17.7 -> 20.2; at
// 9 o'clock, under noon's floor before, 7.4 now). Until v1.0.85: HALL 17.8 / 23.3 / 25.9.
void leftSide()
{
    const std::vector<float> tones = heldTones();
    struct Pos { float drift; const char* name; double p95[3]; int crinkles, dips; }; // p95: PLATE, HALL, MASSIVE
    const Pos pos[] = {{0.2f, "9 o'clock (0.2)", {6.0, 8.8, 12.9}, 12, 1},
                       {0.1175f, "3/4 left (0.1175)", {11.7, 13.0, 13.1}, 30, 8},
                       {0.0f, "full left", {18.7, 20.7, 22.0}, 54, 27}};
    for (const Pos& p : pos) {
        for (int space : {0, 1, 2}) {
            const double c = p95Of(render(tones, pageSetting(space, p.drift)));
            char msg[200];
            std::snprintf(msg, sizeof msg, "MOTION %s, %s: p95 %.1f c on a held 1.3 kHz (v1.0.71, HALL v1.0.86: %.1f, within 10 %%)",
                          p.name, kSpaceName[space], c, p.p95[space]);
            check(std::fabs(c / p.p95[space] - 1.0) <= 0.10, msg);
        }
        std::vector<float> minute(size_t(60.0f * kSr), 0.0f);
        iv::Engine e;
        render(minute, pageSetting(1, p.drift), &e);
        const int cr = e.transport().crinkles(), di = e.transport().dips();
        char msg[200];
        std::snprintf(msg, sizeof msg, "MOTION %s: %d crinkle bursts and %d dips a minute (v1.0.65: %d and %d, within 10 %%)",
                      p.name, cr, di, p.crinkles, p.dips);
        check(std::abs(cr - p.crinkles) <= std::max(0, int(std::floor(0.1 * p.crinkles)))
                  && std::abs(di - p.dips) <= std::max(0, int(std::floor(0.1 * p.dips))), msg);
    }
    // The dips' share (v1.0.59; from ~9:30 since v1.0.65): none from kTransportDipsFrom up, rising straight to
    // kTransportDipShare at full left. The crinkle: none from ~9:35 (MOTION 0.2585) up, 0.9 a second at full left.
    using namespace iv::voicing;
    const float from = kTransportDipsFrom;
    check(iv::map::transportAmounts(0.26f).crinkleRate == 0.0f && iv::map::transportAmounts(0.25f).crinkleRate > 0.0f
              && iv::map::transportAmounts(0.0f).crinkleRate == kTransportCrinklePerSecond,
          "MOTION's crinkle: none from ~9:35 (MOTION 0.26) up, 0.9 bursts a second fully left");
    check(iv::map::transportAmounts(from).crinkleDip == 0.0f && iv::map::transportAmounts(0.3f).crinkleDip == 0.0f
              && iv::map::transportAmounts(0.0f).crinkleDip == kTransportDipShare
              && std::fabs(iv::map::transportAmounts(0.5f * from).crinkleDip - 0.5f * kTransportDipShare) < 1e-6f,
          "MOTION's tape dips: none from ~9:30 (MOTION 0.25) up, half the share half way, the full share fully left");
}

// The right side (v1.0.60, ADR 0036; the owner's pick F on renders/dip_motion): the radio band on the wet, no pitch
// movement. A held tone's p95 at 3/4 and full right is noon's (the floor alone) within 2.5 cents (the moving dip's
// phase bends a partial a little: MASSIVE 5.4 -> 7.3 at full), where Wander made it 14-24 cents (v1.0.59: 3/4 14.0 /
// 14.7 / 8.1, full 23.6 / 23.6 / 17.3). The mapping: the tank's lines still on the
// right, the band 0 in the dead zone, in over the side's first twentieth, its blend 1 - (1 - side)^1.8 (v1.0.81; side^1.5 before) and intensity side.
// Since v1.0.63 (ADR 0039) the p95 is the median of four held tones' (0.9, 1.3, 1.7, 2.1 kHz): Wander moved every line,
// so every tone, while a partial that a fixed early tap nearly cancels in one channel reads tens of cents on its own
// (the re-laid taps put such a near-null on MASSIVE's 1.3 kHz at full right: 64 c, where over 31 tones 0.5-3 kHz
// MASSIVE's p95s are as before, median 1.7 against 1.4 c, none over 10 c).
std::vector<float> fourTones()
{
    std::vector<float> x(size_t(9.0f * kSr));
    for (size_t i = 0; i < x.size(); ++i) {
        const double t = double(i) / kSr;
        double v = 0.0;
        for (double f : {900.0, 1300.0, 1700.0, 2100.0}) v += 0.08 * std::sin(2.0 * M_PI * f * t);
        if (i >= x.size() - 2400) v *= 1.0 - double(i - (x.size() - 2400)) / 2399.0;
        x[i] = float(v);
    }
    return x;
}
double p95OfFour(const Stereo& s)
{
    double p[4];
    int k = 0;
    for (double f : {900.0, 1300.0, 1700.0, 2100.0}) p[k++] = iv::test::p95Cents(s.l, s.r, f, kSr);
    std::sort(p, p + 4);
    return 0.5 * (p[1] + p[2]);
}
void rightSide()
{
    const std::vector<float> tones = fourTones();
    for (int space : {0, 1, 2}) {
        const double still = p95OfFour(render(tones, pageSetting(space, 0.5f)));
        for (float d : {0.75f, 1.0f}) {
            const double c = p95OfFour(render(tones, pageSetting(space, d)));
            char msg[200];
            std::snprintf(msg, sizeof msg, "MOTION %s right, %s: p95 %.1f c, noon's %.1f (within 2.5 c: no Wander)",
                          d < 1.0f ? "3/4" : "full", kSpaceName[space], c, still);
            check(std::fabs(c - still) <= 2.5, msg);
        }
    }
    bool still = true;
    for (float d = 0.53f; d <= 1.0f; d += 0.01f) still = still && iv::map::driftAmounts(d).wowCents == 0.0f && iv::map::driftAmounts(d).flutterCents == 0.0f;
    check(still, "MOTION's right side: the tank's lines move no more than at noon");
    const auto off = iv::map::radioBand(iv::voicing::kDriftDeadHi), full = iv::map::radioBand(1.0f);
    const auto in = iv::map::radioBand(iv::voicing::kDriftDeadHi + 0.05f * (1.0f - iv::voicing::kDriftDeadHi));
    const auto half = iv::map::radioBand(iv::voicing::kDriftDeadHi + 0.5f * (1.0f - iv::voicing::kDriftDeadHi));
    check(off.bandW == 0.0f && iv::map::radioBand(0.0f).bandW == 0.0f && iv::map::radioBand(0.5f).bandW == 0.0f && full.bandW == 1.0f
              && full.bandT == 1.0f && std::fabs(in.bandW - (1.0f - std::pow(0.95f, 1.8f))) < 1e-5f
              && std::fabs(half.bandW - (1.0f - std::pow(0.5f, 1.8f))) < 1e-5f && std::fabs(half.bandT - 0.5f) < 1e-6f,
          "MOTION's right side: the radio band out to noon and on the left, 1 - (1 - side)^1.8 from the side's first twentieth (v1.0.81), whole at full");
    const auto left = iv::map::driftAmounts(0.0f);
    check(std::fabs(left.wowCents - iv::voicing::kWowCents * iv::voicing::kTransportLineShare) < 1e-4f,
          "MOTION's left side: the tank's lines keep a third of their wobble (the transport carries the rest)");
}

// The worst 1 ms frame of the highs (> 5 kHz, two RBJ high-passes) against its neighbours 2-4 ms each side, dB
// (test_tone's measure); frames under -90 dBFS are left out.
double spikeDb(const std::vector<float>& l, const std::vector<float>& r, double from)
{
    double z[2][2] = {}, y[2][2] = {};
    const double w0 = 6.283185307 * 5000.0 / kSr, al = std::sin(w0) / (2.0 * 0.7071), c = std::cos(w0);
    const double b0 = (1 + c) / 2 / (1 + al), b1 = -(1 + c) / (1 + al), b2 = b0, a1 = -2 * c / (1 + al), a2 = (1 - al) / (1 + al);
    std::vector<double> e;
    double acc = 0.0;
    for (size_t i = 0; i < l.size(); ++i) {
        double v = 0.5 * (double(l[i]) + r[i]);
        for (int st = 0; st < 2; ++st) {
            const double o = b0 * v + b1 * z[st][0] + b2 * z[st][1] - a1 * y[st][0] - a2 * y[st][1];
            z[st][1] = z[st][0]; z[st][0] = v;
            y[st][1] = y[st][0]; y[st][0] = o;
            v = o;
        }
        acc += v * v;
        if ((i + 1) % 48 == 0) { e.push_back(acc / 48.0); acc = 0.0; }
    }
    double worst = -99.0;
    for (size_t i = size_t(from * 1000.0) + 4; i + 5 < e.size(); ++i) {
        if (e[i] < 1e-9) continue;
        const double near = (e[i - 4] + e[i - 3] + e[i - 2] + e[i + 2] + e[i + 3] + e[i + 4]) / 6.0;
        worst = std::fmax(worst, 10.0 * std::log10(e[i] / (near + 1e-30)));
    }
    return worst;
}

bool skank(std::vector<float>& in)
{
    iv::wav::Audio a;
    std::string error;
    bool read = false;
    for (const char* prefix : {"../test_audio/stimulus/", "test_audio/stimulus/"})
        if (!read) read = iv::wav::read(std::string(prefix) + "04_skank.wav", a, error);
    if (!read) return false;
    in = a.channels[0];
    return true;
}

void sweeps(const std::vector<float>& sk)
{
    struct Move { const char* name; double secs; double (*at)(double); };
    const Move moves[] = {
        {"a 0.1 Hz sweep", 11.0, [](double t) { const double p = std::fmod(t * 0.1 + 0.25, 1.0); return p < 0.5 ? 2.0 * p : 2.0 - 2.0 * p; }},
        {"a 2 Hz sweep", 9.0, [](double t) { const double p = std::fmod(t * 2.0 + 0.25, 1.0); return p < 0.5 ? 2.0 * p : 2.0 - 2.0 * p; }},
        {"flicks noon <-> full left", 9.0, [](double t) { return std::fmod(t, 1.0) < 0.5 ? 0.5 : 0.0; }},
        {"flicks noon <-> full right", 9.0, [](double t) { return std::fmod(t, 1.0) < 0.5 ? 0.5 : 1.0; }},
    };
    for (int space : {0, 1, 2})
        for (const Move& m : moves) {
            std::vector<float> in(sk.begin(), sk.begin() + long(std::min(sk.size(), size_t(m.secs * kSr))));
            auto at = m.at;
            const Stereo s = render(in, pageSetting(space, 0.5f), [at](double t) { return t < 1.0 ? 0.5f : float(at(t - 1.0)); });
            const Stereo n = render(in, pageSetting(space, 0.5f));
            const double on = spikeDb(s.l, s.r, 1.0), off = spikeDb(n.l, n.r, 1.0);
            char msg[200];
            std::snprintf(msg, sizeof msg, "%s, MOTION %s: worst 1 ms spike %.1f dB, %.1f at noon (at most +3)", kSpaceName[space],
                          m.name, on, off);
            check(on <= off + 3.0, msg);
        }
}

// The dips themselves: the transport at full left on a held organ chord (pure tones, where a click shows most),
// with its dips against the same transport without them (the same wow and bursts: the dips' random numbers are their own).
void dipClicks()
{
    std::vector<float> chord(size_t(60.0f * kSr));
    for (size_t i = 0; i < chord.size(); ++i) {
        const double t = double(i) / kSr;
        double v = 0.0;
        for (double f : {261.6, 329.6, 392.0, 523.3, 1046.5, 2093.0}) v += 0.06 * std::sin(2.0 * M_PI * f * t);
        chord[i] = float(v);
    }
    double res[2];
    int dips[2];
    for (int k = 0; k < 2; ++k) {
        iv::dsp::Transport tp;
        tp.prepare(kSr, 0x7a9e5u);
        tp.reset(true);
        auto a = iv::map::transportAmounts(0.0f);
        if (k == 1) a.crinkleDip = 0.0f;
        std::vector<float> l(chord), r(chord);
        for (size_t pos = 0; pos < l.size(); pos += 32) {
            tp.control(32, a, true);
            for (size_t i = pos; i < pos + 32 && i < l.size(); ++i) tp.process(l[i], r[i]);
        }
        res[k] = spikeDb(l, r, 1.0);
        dips[k] = tp.dips();
    }
    char msg[200];
    std::snprintf(msg, sizeof msg, "MOTION full left, a held organ chord: worst 1 ms spike %.1f dB with the dips (%d a minute), "
                  "%.1f without (at most +3)", res[0], dips[0], res[1]);
    check(dips[0] >= 13 && dips[1] == 0 && res[0] <= res[1] + 3.0, msg);
}

double rmsDb(const std::vector<float>& l, const std::vector<float>& r, double from, double to)
{
    const size_t a = size_t(from * kSr), b = std::min(size_t(to * kSr), l.size());
    double sum = 0.0;
    for (size_t i = a; i < b; ++i) sum += double(l[i]) * l[i] + double(r[i]) * r[i];
    return 10.0 * std::log10(sum / double(2 * (b - a)) + 1e-30);
}

// No energy growth: a noise burst's tail at DECAY 0.75, SIZE 1, MOTION at its ends against noon, window by window.
// The left side (the transport) within +0.5 dB of noon in every window. The right side (v1.0.60) carries the radio
// band, whose level hold catches up over the first seconds after the burst (+1.2-1.7 dB in the 2-4 s window, as on
// WEAR before v1.0.60: 1.3-1.7): the first window within +2 dB, and no later one more than 0.5 dB over the first.
// The read point a hair before the ring's start rounded to exactly kSize, so one sample read past the buffer: the left
// got the right's oldest sample, the right whatever follows the buffer, a one-sample tick (from v1.0.46; integrationSweep's
// run 7 at 3.349 s, about 7 times an hour on the left side). A different constant in each channel shows any such read.
void readStaysInTheRing()
{
    iv::dsp::Transport tp;
    tp.prepare(kSr, 0x7a9e5u);
    tp.reset(true);
    const iv::dsp::TransportAmounts a = iv::map::transportAmounts(0.33f);
    const int chunk = 48;
    float l[chunk], r[chunk];
    long wrong = 0;
    const long chunks = long(3600.0f * kSr) / chunk; // an hour: 7 of them before the fix
    for (long c = 0; c < chunks; ++c) {
        for (int i = 0; i < chunk; ++i) {
            l[i] = 0.5f;
            r[i] = -0.5f;
        }
        tp.control(chunk, a, true);
        tp.processBlock(l, r, chunk);
        if (c < 100) continue; // the ring filling
        for (int i = 0; i < chunk; ++i) wrong += l[i] < 0.25f || r[i] > -0.25f;
    }
    char msg[120];
    std::snprintf(msg, sizeof msg, "the transport's read stays in its ring (%ld wrong samples in an hour)", wrong);
    check(wrong == 0, msg);
}

void energy()
{
    std::vector<float> in(size_t(30.0f * kSr), 0.0f);
    uint32_t seed = 9;
    for (size_t i = 0; i < size_t(1.0f * kSr); ++i) {
        seed = seed * 1664525u + 1013904223u;
        in[i] = 0.3f * float(int32_t(seed)) / 2147483648.0f;
    }
    for (int space : {0, 1, 2}) {
        Setting s;
        s.space = space;
        s.decay = 0.75f;
        s.size = 1.0f;
        const Stereo noon = render(in, s);
        double worst = -99.0, first = -99.0, growth = -99.0;
        for (float d : {0.0f, 0.1175f, 0.75f, 1.0f}) {
            s.drift = d;
            const Stereo m = render(in, s);
            double at2 = -99.0;
            for (double w0 : {2.0, 5.0, 10.0, 20.0}) {
                const double w1 = w0 < 10.0 ? w0 * 2.0 : w0 + 10.0;
                const double ref = rmsDb(noon.l, noon.r, w0, w1);
                if (ref < -100.0) continue; // the floor's numerical noise
                const double dd = rmsDb(m.l, m.r, w0, w1) - ref;
                if (d < 0.5f) worst = std::fmax(worst, dd);
                else if (w0 == 2.0) first = std::fmax(first, at2 = dd);
                else growth = std::fmax(growth, dd - at2);
            }
        }
        char msg[260];
        std::snprintf(msg, sizeof msg, "%s, DECAY 0.75, SIZE 1: MOTION's ends add no energy to the tail (left: worst window %+.2f dB "
                      "against noon, at most +0.5; right: %+.2f at 2-4 s, at most +2, later windows %+.2f over it, at most +0.5)",
                      kSpaceName[space], worst, first, growth);
        check(worst <= 0.5 && first <= 2.0 && growth <= 0.5, msg);
    }
}

// 10-minute infinite holds (DECAY 1) at both ends, every SPACE: finite, and the level at the end within 1.5 dB of
// its level 60-70 s in, once the hold has settled (v1.0.58; was 10-20 s, as test_room_motion's painted pads are judged):
// after a loud burst stops, an endless tail dips while its hold is taken and the make-up brings it back over the next
// ~30 s, in HALL 2.4-2.8 dB since v1.0.58 (v1.0.57 1.3-1.4: its still lows took the make-up meant for the main tank);
// that rise is held to 3.5 dB.
void holds()
{
    struct Job { int space; float drift; double a = 0, b = 0, early = 0; bool ok = false; };
    std::vector<Job> jobs;
    for (int space : {0, 1, 2})
        for (float d : {0.0f, 1.0f}) jobs.push_back({space, d});
    std::vector<std::thread> threads;
    for (auto& j : jobs)
        threads.emplace_back([&j] {
            const size_t n = size_t(600.0f * kSr);
            std::vector<float> in(n, 0.0f);
            uint32_t seed = 11;
            for (size_t i = 0; i < size_t(3.0f * kSr); ++i) {
                seed = seed * 1664525u + 1013904223u;
                in[i] = 0.2f * float(int32_t(seed)) / 2147483648.0f;
            }
            Setting s;
            s.space = j.space;
            s.drift = j.drift;
            s.decay = 1.0f;
            s.size = 0.6f;
            const Stereo out = render(in, s);
            bool fin = true;
            for (size_t i = 0; i < n && fin; ++i) fin = std::isfinite(out.l[i]) && std::isfinite(out.r[i]);
            j.early = rmsDb(out.l, out.r, 10.0, 20.0);
            j.a = rmsDb(out.l, out.r, 60.0, 70.0);
            j.b = rmsDb(out.l, out.r, 590.0, 600.0);
            j.ok = fin && j.a > -60.0 && std::fabs(j.b - j.a) <= 1.5 && std::fabs(j.b - j.early) <= 3.5;
        });
    for (auto& t : threads) t.join();
    for (const auto& j : jobs) {
        char msg[260];
        std::snprintf(msg, sizeof msg, "%s infinite, MOTION %s: 10 minutes hold (%.1f dB at 60-70 s, %+.2f dB at the end; within 1.5; "
                      "%+.2f from 10-20 s, within 3.5)", kSpaceName[j.space], j.drift == 0.0f ? "full left" : "full right", j.a, j.b - j.a,
                      j.b - j.early);
        check(j.ok, msg);
    }
}

// BS.1770's K-weighting at 48 kHz, the whole render (as test_tone's).
double kWeightedDb(const Stereo& s)
{
    double sum = 0.0;
    for (const auto* ch : {&s.l, &s.r}) {
        double a1 = 0, a2 = 0, b1 = 0, b2 = 0;
        for (float x : *ch) {
            const double w = x + 1.69065929318241 * a1 - 0.73248077421585 * a2;
            const double y = 1.53512485958697 * w - 2.69169618940638 * a1 + 1.19839281085285 * a2;
            a2 = a1; a1 = w;
            const double v = y + 1.99004745483398 * b1 - 0.99007225036621 * b2;
            const double k = v - 2.0 * b1 + b2;
            b2 = b1; b1 = v;
            sum += k * k;
        }
    }
    return 10.0 * std::log10(sum / double(2 * s.l.size()) + 1e-30) - 0.691;
}

void level(const std::vector<float>& sk)
{
    std::vector<float> in(sk);
    in.resize(in.size() + size_t(4.0f * kSr), 0.0f);
    for (int space : {0, 1, 2}) {
        const double noon = kWeightedDb(render(in, pageSetting(space, 0.5f)));
        double worst = 0.0;
        std::string detail;
        for (float d : {0.0f, 0.1175f, 0.2f, 0.75f, 1.0f}) {
            const double dd = kWeightedDb(render(in, pageSetting(space, d))) - noon;
            if (std::fabs(dd) > std::fabs(worst)) worst = dd;
            char buf[32];
            std::snprintf(buf, sizeof buf, " %.3f: %+.2f", d, dd);
            detail += buf;
        }
        check(std::fabs(worst) <= 1.0, std::string(kSpaceName[space]) + ": music's loudness (LUFS) within ±1 dB of noon across MOTION:" + detail);
    }
}

} // namespace

int main()
{
    deadZone();
    latency();
    glideOut();
    leftSide();
    rightSide();
    dipClicks();
    readStaysInTheRing();
    std::vector<float> sk;
    if (!skank(sk)) {
        check(false, "MOTION on music: test_audio/stimulus/04_skank.wav (python3 tools/make_stimulus.py)");
    } else {
        sweeps(sk);
        level(sk);
    }
    energy();
    holds();
    std::printf("%s\n", failures ? "FAILED" : "ALL PASSED");
    return failures ? 1 : 0;
}
