// Renderer: offline CLI Host. WAV in -> Core -> WAV out (SPEC §6.2).
// M1 adds presets, automation, sweeps, metrics/sidecars and --analyze
// (docs/m1-contracts.md Stream B).
//
// Usage:
//   iv_render <in.wav> <out.wav> [--set key=value ...] [--preset p.json]
//             [--auto a.json] [--block N] [--sidecar]
//   iv_render --sweep sweep.json --out-dir DIR [--set key=value ...]
//   iv_render --analyze <in.wav> [--sidecar-out x.json] [--channel L|R|mix]
//   A sweep JSON may name an automation file
//   ("auto": "a.json", Automation.h), applied to every render (gesture renders).

#include "Automation.h"
#include "Json.h"
#include "Metrics.h"
#include "ParamsJson.h"
#include "Sidecar.h"
#include "Spectrogram.h"
#include "Sweep.h"
#include "Wav.h"
#include "dsp/Engine.h"
#if defined(IV_PROFILE_HOOKS)
#include "dsp/ProfileHook.h"
#include <chrono>
#endif

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <string>
#include <vector>

namespace {

using iv::wav::Audio;

void usage(const char* argv0)
{
    std::fprintf(stderr,
        "usage: %s <in.wav> <out.wav> [--set key=value ...] [--preset p.json] [--auto a.json] [--block N] [--sidecar]\n"
        "       %s --sweep sweep.json --out-dir DIR [--set key=value ...]\n"
        "       %s --analyze <in.wav> [--sidecar-out x.json] [--channel L|R|mix]\n",
        argv0, argv0, argv0);
    std::fprintf(stderr, "keys (--set key=value, 0..1; the panel's name in brackets):");
    for (const auto& p : iv::kParams) {
        if (p.kind == iv::ParamKind::Switch3) std::fprintf(stderr, " %s [%s: %s %s %s]", p.key, p.name, p.choices[0], p.choices[1], p.choices[2]);
        else std::fprintf(stderr, " %s [%s]", p.key, p.name);
    }
    std::fprintf(stderr, "\n  (attack=NORMAL still reads as NATURAL)\n");
}

// Mono downmix used by every analysis metric (sum of channels / channel
// count, matching the metrics contract).
std::vector<float> downmix(const Audio& a)
{
    const size_t frames = a.frames();
    std::vector<float> mono(frames, 0.0f);
    const size_t ch = a.channels.size();
    for (size_t i = 0; i < frames; ++i) {
        double sum = 0.0;
        for (size_t c = 0; c < ch; ++c) sum += double(a.channels[c][i]);
        mono[i] = ch ? float(sum / double(ch)) : 0.0f;
    }
    return mono;
}

std::string isoTimestamp()
{
    std::time_t t = std::time(nullptr);
    char buf[32];
    std::strftime(buf, sizeof buf, "%Y-%m-%dT%H:%M:%SZ", std::gmtime(&t));
    return buf;
}

// Renders `in` through `engine`, applying automation at <=16-sample
// granularity: breakpoints re-interpolated at every micro-block boundary;
// gate and button events at their exact sample offset within the
// micro-block they land in.
Audio renderWithAutomation(iv::Engine& engine, const Audio& in, int block, const iv::automation::Automation* autom)
{
    const std::vector<float>& srcL = in.channels[0];
    const std::vector<float>& srcR = in.channels.size() > 1 ? in.channels[1] : in.channels[0];
    const size_t frames = in.frames();
    const float sr = float(in.sampleRate);

    // Output is always stereo, like the Versio's outputs and the Plugin:
    // the Engine is stereo even for a mono input.
    Audio out = in;
    out.channels.assign(2, std::vector<float>(frames));
    float* dstR = out.channels[1].data();

    std::vector<std::pair<size_t, bool>> gateSamples; // THROW (ADR 0039): sample-accurate gate changes
    if (autom)
        for (const auto& [t, high] : autom->gateEvents) gateSamples.emplace_back(size_t(std::lround(t * double(sr))), high);
    size_t nextGate = 0;
    std::vector<std::pair<size_t, bool>> buttonSamples; // the button (ADR 0043): sample-accurate presses and releases
    if (autom)
        for (const auto& [t, down] : autom->buttonEvents) buttonSamples.emplace_back(size_t(std::lround(t * double(sr))), down);
    size_t nextButton = 0;
    int microBlock = autom ? std::min(block, 16) : block;
#if defined(IV_PROFILE_HOOKS)
    // Per-block, per-section timing on the desktop (a build with -DIV_PROFILE_HOOKS only; env
    // IV_BLOCK_PROFILE=<file.csv>): one row a block, the ns each prof::Section took. Desktop timings are
    // a relative guide to the module's (which block spikes, and in which section), not its numbers.
    static FILE* profFile = nullptr;
    static std::chrono::steady_clock::time_point profLast;
    static double profNs[iv::prof::kNumSections];
    if (const char* pf = std::getenv("IV_BLOCK_PROFILE")) {
        profFile = std::fopen(pf, "w");
        microBlock = block; // the module's blocks (automation read once a block, as the release reads knobs)
        iv::prof::markHook = [](int sec) {
            const auto now = std::chrono::steady_clock::now();
            profNs[sec] += double(std::chrono::duration_cast<std::chrono::nanoseconds>(now - profLast).count());
            profLast = now;
        };
    }
#endif
    for (size_t pos = 0; pos < frames; pos += size_t(microBlock)) {
        const int n = int(std::min<size_t>(size_t(microBlock), frames - pos));
        if (autom) {
            const double t = double(pos) / double(sr);
            for (const auto& track : autom->tracks)
                engine.setParam(track.key, float(iv::automation::valueAt(track, t)));
        }
        while (nextGate < gateSamples.size() && gateSamples[nextGate].first < pos + size_t(n)) {
            const size_t at = std::max(gateSamples[nextGate].first, pos);
            engine.gate(gateSamples[nextGate].second, int(at - pos));
            ++nextGate;
        }
        while (nextButton < buttonSamples.size() && buttonSamples[nextButton].first < pos + size_t(n)) {
            const size_t at = std::max(buttonSamples[nextButton].first, pos);
            engine.button(buttonSamples[nextButton].second, int(at - pos));
            ++nextButton;
        }
#if defined(IV_PROFILE_HOOKS)
        if (profFile) {
            for (double& v : profNs) v = 0.0;
            profLast = std::chrono::steady_clock::now();
        }
#endif
        engine.process(srcL.data() + pos, srcR.data() + pos, out.channels[0].data() + pos, dstR + pos, n);
#if defined(IV_PROFILE_HOOKS)
        if (profFile) {
            std::fprintf(profFile, "%zu", pos);
            for (double v : profNs) std::fprintf(profFile, ",%.0f", v);
            std::fprintf(profFile, ",%d,%d,%d", iv::prof::xfStarts, iv::prof::xfLineBlocks, iv::prof::xfTanks); // SIZE crossfades
            iv::prof::xfStarts = iv::prof::xfLineBlocks = iv::prof::xfTanks = 0;
            std::fprintf(profFile, "\n");
        }
#endif
    }
#if defined(IV_PROFILE_HOOKS)
    if (profFile) std::fclose(profFile);
#endif
#if IV_COLD_DIFFUSE && !defined(IV_FIXED_VOICINGS)
    if (const char* c = std::getenv("IV_ECHO_COUNT"); c && std::atoi(c) != 0)
        std::fprintf(stderr, "iv_render: IV_ECHO_COUNT: %u echo crossfades started\n", unsigned(engine.echoFadeCount()));
#endif
    return out;
}

// Builds an Engine prepared with defaults, applies preset then --set
// overrides. Returns false with `error` set on a bad preset/--set.
bool buildEngine(iv::Engine& engine, float sampleRate, int block, const std::string& presetPath,
               const std::vector<std::string>& sets, std::string& error)
{
    // review2/cpu's trials (28 Oct 2026) are built in since v1.0.81: the loss filters on std::exp, the shimmer window
    // as a polynomial, and (the overnight review's c1) the shimmer's recorder resting outside SHIMMER.
    for (const char* h : {"IV_ABSORB_EXP", "IV_SHIMMER_POLY", "IV_SHIMMER_LAZY"})
        if (std::getenv(h)) std::fprintf(stderr, "iv_render: %s ignored: built in since v1.0.81\n", h);
    if (std::getenv("IV_CANYON_WET_DB") || std::getenv("IV_CANYON_WET_ENDLESS_DB"))
        std::fprintf(stderr, "iv_render: IV_CANYON_WET_DB / _ENDLESS_DB ignored: CANYON's wet is -1.7 dB finite, -0.45 dB endless (C) since v1.0.81\n");
    if (std::getenv("IV_SHIMMER_CANYON_DB"))
        std::fprintf(stderr, "iv_render: IV_SHIMMER_CANYON_DB ignored: not picked (SHIMMER's octave share is equal across the SPACEs); CANYON's whole wet came down instead (v1.0.81)\n");
    if (std::getenv("IV_SUB_RUMBLE") || std::getenv("IV_HEADROOM"))
        std::fprintf(stderr, "iv_render: IV_SUB_RUMBLE / IV_HEADROOM ignored: their picks D are as built since v1.0.83 (ADR 0061)\n");
    engine.prepare(sampleRate, block);
#ifndef IV_FIXED_VOICINGS // the prototype hooks (a build with the firmware's defines renders the firmware's maths)
    if (const char* hd = std::getenv("IV_HALL_DIFFUSION")) engine.setHallInLoopDiffusion(float(std::atof(hd)));
    if (const char* di = std::getenv("IV_DIFF_INDEPENDENT")) engine.setDiffuserIndependent(std::atoi(di) != 0);
#if IV_COLD_DIFFUSE // the cold test build (firmware COLD_DIFFUSE=1): DIFFUSE is WEAR's knob, the key "era" (--set / --auto)
    std::fprintf(stderr, "iv_render: cold build (IV_COLD_DIFFUSE): the era key is DIFFUSE, WEAR and the Neve are out\n");
    if (std::getenv("IV_DIFFUSE") || std::getenv("IV_COLD"))
        std::fprintf(stderr, "iv_render: IV_DIFFUSE / IV_COLD ignored in the cold build: set the era key instead\n");
    if (const char* de = std::getenv("IV_DIFFUSE_ECHO")) { // renders/diffuse3: below DIFFUSE 0.5, echoes that melt (version 3)
        engine.setDiffuseEchoPrototype(std::atoi(de) != 0, std::atoi(de) == 2); // 2: the loop alone (measures)
        if (const char* em = std::getenv("IV_ECHO_MS")) { // renders/diffuse4: the echoes' spacing in ms, over SIZE's
            const float sc = engine.setEchoSpacingPrototype(float(std::atof(em)) * 0.001f);
            std::fprintf(stderr, "iv_render: IV_ECHO_MS %.1f: the echoes %.1f ms apart (SIZE's spacing overridden), the diffuser's lengths x%.3f\n",
                         std::atof(em), std::atof(em), sc);
        }
        engine.reset();
        std::fprintf(stderr, "iv_render: IV_DIFFUSE_ECHO %d: %s\n", std::atoi(de),
                     std::atoi(de) == 2 ? "version 3, the echo loop alone (measures)" : "version 3, echoes that melt below DIFFUSE 0.5 (always on now)");
    }
    if (const char* el = std::getenv("IV_ECHO_LEFT")) { // tuning: "fb,out", the loop gain and the wet's level at DIFFUSE 0
        float fb = -1.0f, out = -1.0f;
        std::sscanf(el, "%f,%f", &fb, &out);
        engine.setEchoLeftPrototype(fb, out);
        engine.reset();
        std::fprintf(stderr, "iv_render: IV_ECHO_LEFT: loop gain %.3f, wet %.3f at DIFFUSE 0\n", fb, out);
    }
    { // renders/diffusio_fixes: the rack notes' fixes (docs/research/diffusio-rack-fixes-2026-12-03.md; ADR 0067: E, as built
      // now). IV_FIX_NONE=1: 5d0c072's sound, before them (the other IV_FIX_* then add one at a time, as on the page).
        iv::Engine::RackFix f;
        bool any = false;
        if (const char* v = std::getenv("IV_FIX_NONE"); v && std::atoi(v) != 0) {
            f = iv::Engine::RackFix::none();
            if (!std::getenv("IV_ECHO_LEFT")) engine.setEchoLeftPrototype(-1.0f, 0.85f); // S2 undone
            std::fprintf(stderr, "iv_render: IV_FIX_NONE: the rack fixes off (5d0c072's sound)\n");
            any = true;
        }
        if (const char* v = std::getenv("IV_FIX_SHORT")) { // S1 "fb,out,size": under SIZE size, DIFFUSE 0's loop gain and wet eased
            float size = 0.0f;
            std::sscanf(v, "%f,%f,%f", &f.shortFb, &f.shortOut, &size);
            f.shortGapS = iv::voicing::diffuse::kEchoShortS * std::exp(iv::voicing::diffuse::kEchoSizeLn * size);
            std::fprintf(stderr, "iv_render: IV_FIX_SHORT: under SIZE %.2f (a %.1f ms gap) toward loop gain %.3f, wet %.3f at "
                         "DIFFUSE 0\n", size, 1000.0f * f.shortGapS, f.shortFb, f.shortOut);
            any = true;
        }
        if (const char* v = std::getenv("IV_FIX_TANK")) { // S2: the echoes' copy into the tank
            f.tank = float(std::atof(v));
            std::fprintf(stderr, "iv_render: IV_FIX_TANK: the echoes into the tank x %.3f\n", f.tank);
            any = true;
        }
        if (const char* v = std::getenv("IV_FIX_LP")) { // T1 "hz0,hz5": the loop's low-pass at DIFFUSE 0 and noon
            std::sscanf(v, "%f,%f", &f.lp0, &f.lp5);
            std::fprintf(stderr, "iv_render: IV_FIX_LP: the echoes' low-pass %.0f Hz at DIFFUSE 0, %.0f Hz at noon\n", f.lp0, f.lp5);
            any = true;
        }
        if (const char* v = std::getenv("IV_FIX_HIGHS")) { // T2: PLATE's and HALL's highs' T60 share x (1 + v) at TONE noon
            f.highs = float(std::atof(v));
            std::fprintf(stderr, "iv_render: IV_FIX_HIGHS: PLATE's and HALL's highs ring x %.3f longer at TONE noon\n", 1.0f + f.highs);
            any = true;
        }
        if (const char* v = std::getenv("IV_FIX_AIR")) { // T3 "mode,amount,hz,hz2": 1 the exciter, 2 the shelf
            std::sscanf(v, "%d,%f,%f,%f", &f.airMode, &f.air, &f.airHz, &f.airHz2);
            std::fprintf(stderr, "iv_render: IV_FIX_AIR: %s x %.3f, side chain above %.0f Hz%s\n",
                         f.airMode == 1 ? "the exciter" : "the shelf", f.air, f.airHz, f.airMode == 1 ? ", harmonics above" : "");
            if (f.airMode == 1) std::fprintf(stderr, "iv_render: IV_FIX_AIR: harmonics' high-pass %.0f Hz\n", f.airHz2);
            any = true;
        }
        if (any) {
            engine.setRackFixPrototype(f);
            engine.reset();
        }
    }
    if (const char* di = std::getenv("IV_DEPTH_IDEA")) { // renders/diffusio_depth: how DEPTH plays with the echoes
        // 3 as built (B, echoes first in NATURAL, and D, BLOOM's swell slowing the melt); 1 B alone (e93fa5a); 0 bc794e8's
        // routing (A). Idea 2 was dropped (proto/diffusio-depth 1dd928e has it): anything else reads as 3.
        const int idea = std::atoi(di) == 0 || std::atoi(di) == 1 ? std::atoi(di) : 3;
        static const char* const kIdea[4] = {"A: bc794e8's routing (the echoes after the predelay)",
                                             "B alone (e93fa5a: NATURAL's echoes first, DEPTH holds back only the reverb)", "",
                                             "as built (B, and D: in BLOOM a long DEPTH slows the melt)"};
        engine.setDepthIdeaPrototype(idea);
        engine.reset();
        std::fprintf(stderr, "iv_render: IV_DEPTH_IDEA %d: %s\n", idea, kIdea[idea]);
    }
    { // renders/diffusio_xfade: how a SIZE turn moves the echoes' gap. IV_ECHO_GLIDE=1: e8f5253's glide (the repeats bend in
      // pitch). IV_ECHO_XFADE="ms[,shape]": the crossfade's length (as built: kEchoFadeS) and shape (0 as built, kEchoFadeMid's
      // law; 1 equal power, 2 linear: measures). IV_ECHO_COUNT=1 prints the crossfades started.
        const char* gl = std::getenv("IV_ECHO_GLIDE");
        const char* xf = std::getenv("IV_ECHO_XFADE");
        if ((gl && std::atoi(gl) != 0) || xf) {
            const bool glide = gl && std::atoi(gl) != 0;
            float ms = 0.0f;
            int shape = 0;
            if (xf) std::sscanf(xf, "%f,%d", &ms, &shape);
            engine.setEchoMovePrototype(glide, ms * 0.001f, shape);
            engine.reset();
            if (glide) std::fprintf(stderr, "iv_render: IV_ECHO_GLIDE: e8f5253's glide (SIZE bends the repeats' pitch)\n");
            else std::fprintf(stderr, "iv_render: IV_ECHO_XFADE: SIZE crossfades the echoes over %.1f ms, %s\n",
                              ms > 0.0f ? ms : 1000.0f * iv::voicing::diffuse::kEchoFadeS, shape == 1 ? "equal power" : shape == 2 ? "linear" : "as built (between linear and equal power)");
        }
    }
#else
    if (const char* df = std::getenv("IV_DIFFUSE")) { // renders/diffuse: DIFFUSE 0..1 (0.5 as built), off when unset
        const char* lt = std::getenv("IV_DIFFUSE_LOOP_TOP"); // the in-loop coefficient at DIFFUSE 1 (default: as built)
        const float top = lt ? float(std::atof(lt)) : iv::Engine::kDiffuseLoopTopDefault;
        const char* dv = std::getenv("IV_DIFFUSE_V");        // renders/diffuse2: 2 = both ends pushed harder (default 1)
        const char* lm = std::getenv("IV_DIFFUSE_LOOP_MIN"); // the loop's diffusion at DIFFUSE 0, x today's (default: the version's)
        const int ver = dv ? std::atoi(dv) : 1;
        if (const char* cs = std::getenv("IV_DIFFUSE_CLOUD_SCALE")) { // v2's cloud chain lengths x k (tuning)
            engine.setDiffuseCloudScale(float(std::atof(cs)));
            std::fprintf(stderr, "iv_render: IV_DIFFUSE_CLOUD_SCALE %s\n", cs);
        }
        if (const char* eg = std::getenv("IV_DIFFUSE_ER_GAIN")) { // v2's early echoes x g (tuning)
            engine.setDiffuseEarlyGain(float(std::atof(eg)));
            std::fprintf(stderr, "iv_render: IV_DIFFUSE_ER_GAIN %s\n", eg);
        }
        engine.setDiffusePrototype(float(std::atof(df)), top, ver, lm ? float(std::atof(lm)) : -1.0f);
        std::fprintf(stderr, "iv_render: IV_DIFFUSE %.3f (loop top %.2f)\n", std::atof(df), top);
        std::fprintf(stderr, "iv_render: IV_DIFFUSE_V %d%s%s\n", ver, lm ? ", IV_DIFFUSE_LOOP_MIN " : "", lm ? lm : "");
    }
    if (const char* co = std::getenv("IV_COLD")) { // renders/diffuse: WEAR 0 and the Neve bypassed
        engine.setColdPrototype(std::atoi(co) != 0);
        std::fprintf(stderr, "iv_render: IV_COLD %d\n", std::atoi(co));
    }
#endif
    if (const char* sl = std::getenv("IV_STILL_LOWS")) engine.setStillLows(std::atoi(sl) != 0);
    if (const char* ms = std::getenv("IV_MOD_SCALE")) engine.setModulationScale(float(std::atof(ms)));
    if (const char* dm = std::getenv("IV_DECAY_MAKEUP")) engine.setDecayMakeup(float(std::atof(dm)));
    if (std::getenv("IV_DARKEN_TOP") || std::getenv("IV_DARKEN_TURN_S") || std::getenv("IV_DARKEN_TRIM_DB")) // renders/canyon_darken
        std::fprintf(stderr, "iv_render: IV_DARKEN_* ignored: CANYON's held top mellowing and its highs' wear while played (C) are built in since v1.0.82\n");
    if (std::getenv("IV_ENDLESS_MATCH") || std::getenv("IV_DECAY_CROSS")) // renders/decay_endless_match: C is built in since v1.0.61
        std::fprintf(stderr, "iv_render: IV_ENDLESS_MATCH / IV_DECAY_CROSS ignored: endless follows the playing, crossed at the knob's pace (C) since v1.0.61\n");
    if (std::getenv("IV_DECAY_RISE")) // renders/decay_swell: B is built in since v1.0.55
        std::fprintf(stderr, "iv_render: IV_DECAY_RISE ignored: DECAY's make-up rise is capped (B) since v1.0.55\n");
    if (const char* et = std::getenv("IV_FIT_EARLY_TAPS")) engine.setEarlyTapPrototype(std::atoi(et)); // fit_cpu's D (re-prepares)
    if (const char* ss = std::getenv("IV_SWELL_SEED")) engine.setSwellSeedPrototype(uint32_t(std::strtoul(ss, nullptr, 0))); // swell_seed
    if (const char* sh = std::getenv("IV_SIZE_HYST")) engine.setSizeHysteresis(float(std::atof(sh))); // overnight review, arch F1
    if (const char* hp = std::getenv("IV_HALFRATE_PRIME")) engine.setHalfRatePrime(std::atoi(hp) != 0); // overnight review, arch F2
    if (const char* rr = std::getenv("IV_RADIO_RETURN")) engine.setRadioReturnPrototype(std::atoi(rr)); // renders/radio_return
    if (const char* ts = std::getenv("IV_TWIN_STOP_FAST")) engine.setTwinStopFast(std::atoi(ts) != 0); // overnight review, lit-plate 6
    // The overnight review's CPU options (26 Oct 2026), each re-preparing the Engine so the layout is
    // made for it; stderr confirms what was built (a count set after prepare() once mislabelled a page).
    if (const char* ld = std::getenv("IV_LOW_DECIMATE")) {
        engine.setLowDecimatePrototype(std::atoi(ld)); // renders/still_lows_rate
        std::fprintf(stderr, "iv_render: IV_LOW_DECIMATE: still lows' tank at 1/%d (%.0f Hz)\n", engine.lowDecimate(),
                     double(sampleRate) / engine.lowDecimate());
    }
    if (const char* ls = std::getenv("IV_LAYER_SOLO")) { // renders/twin_alternatives: the layer alone
        engine.setLayerSoloPrototype(std::atoi(ls) != 0);
        std::fprintf(stderr, "iv_render: IV_LAYER_SOLO: %s\n", std::atoi(ls) ? "the pad out of the wet" : "off");
    }
    if (std::getenv("IV_TWIN_ALT") || std::getenv("IV_TWIN_LIGHT")) // the twin prototypes before v1.0.43: the twin tank is gone
        std::fprintf(stderr, "iv_render: IV_TWIN_ALT / IV_TWIN_LIGHT ignored: HALL's and CANYON's twin is the small room (E) since v1.0.43\n");
    if (std::getenv("IV_TRANSPORT_ALWAYS")) // renders/motion_entry: A (as built) was the pick
        std::fprintf(stderr, "iv_render: IV_TRANSPORT_ALWAYS ignored: the tape transport comes in on MOTION's left side only (A, as built) since v1.0.46\n");
    if (std::getenv("IV_ROOM_WANDER")) // renders/room_motion: B is built in since v1.0.47
        std::fprintf(stderr, "iv_render: IV_ROOM_WANDER ignored: the small room's wander scales with each line's length (B) since v1.0.47\n");
    if (std::getenv("IV_ROOM_LEVEL")) // renders/room_level: B is built in since v1.0.43
        std::fprintf(stderr, "iv_render: IV_ROOM_LEVEL ignored: the room's level follows the pad (B) since v1.0.43\n");
    if (const char* tg = std::getenv("IV_TWIN_GAIN_DB")) { // renders/twin_louder: dB, or "off"
        const bool off = std::strcmp(tg, "off") == 0;
        engine.setTwinGainPrototype(off ? 0.0f : float(std::atof(tg)), off);
        std::fprintf(stderr, "iv_render: IV_TWIN_GAIN_DB: %s\n", off ? "no twin" : tg);
    }
    // renders/level_duck's floor hook; as built since v1.0.51 (-21). The duck's hooks went with the duck (v1.0.61).
    if (std::getenv("IV_DUCK_RATIO") || std::getenv("IV_DUCK_RELEASE") || std::getenv("IV_DUCK_ADAPTIVE")
        || std::getenv("IV_DUCK_SUSTAIN_CUT") || std::getenv("IV_FREEZE_DUCK"))
        std::fprintf(stderr, "iv_render: IV_DUCK_* / IV_FREEZE_DUCK ignored: endless has no duck since v1.0.61\n");
    if (const char* fl = std::getenv("IV_FLOOR_DB")) {
        engine.setFloorPrototype(float(std::atof(fl)));
        std::fprintf(stderr, "iv_render: IV_FLOOR_DB: %s dBFS\n", fl);
    }
    { // renders/hall_level: HALL's endless tail over the floor, dB (IV_HALL_TAIL_DB; as built 3, v1.0.52) and/or brighter (IV_HALL_TAIL_TILT "low,high" dB)
        const char* td = std::getenv("IV_HALL_TAIL_DB");
        const char* tt = std::getenv("IV_HALL_TAIL_TILT");
        if (td || tt) {
            float lo = 0.0f, hi = 0.0f;
            if (tt && std::sscanf(tt, "%f,%f", &lo, &hi) != 2) lo = hi = 0.0f;
            engine.setHallTailPrototype(td ? float(std::atof(td)) : iv::voicing::kHallTailDb, lo, hi);
            std::fprintf(stderr, "iv_render: IV_HALL_TAIL: HALL's endless tail %+.2f dB over the floor, tilt lows %+.2f / highs %+.2f dB\n",
                         td ? std::atof(td) : double(iv::voicing::kHallTailDb), double(lo), double(hi));
        }
    }
    if (const char* st = std::getenv("IV_SWELL_TAPS")) {
        engine.setSwellTapsPrototype(std::atoi(st));
        std::fprintf(stderr, "iv_render: IV_SWELL_TAPS: %d swell points a side\n", engine.swellTaps());
    }
    if (const char* st = std::getenv("IV_SIZE_STAGGER")) { // renders/size_stagger
        engine.setSizeStagger(std::atoi(st));
        std::fprintf(stderr, "iv_render: IV_SIZE_STAGGER: SIZE crossfades in %d group(s)\n", std::atoi(st) == 1 || std::atoi(st) == 2 || std::atoi(st) == 8 ? std::atoi(st) : 4);
    }
#endif
    if (std::getenv("IV_ERA_LAYOUT") || std::getenv("IV_ERA_SWITCH") || std::getenv("IV_ERA_FADE_SHARE") || std::getenv("IV_TAPE_OUT")
        || std::getenv("IV_TAPE_OS")) // the ERA prototypes before v1.0.42: their eras are gone
        std::fprintf(stderr, "iv_render: IV_ERA_LAYOUT / _SWITCH / _FADE_SHARE, IV_TAPE_OUT / _OS ignored: WEAR (key \"era\") is one wear amount (layout C) since v1.0.42\n");
    if (std::getenv("IV_DRIFT_GROW") || std::getenv("IV_DRIFT_RATE_GROW") || std::getenv("IV_DRIFT_SINE")
        || std::getenv("IV_TAPE_TRANSPORT")) // renders/drift_rethink: the picks are built in since v1.0.46, the rest gone
        std::fprintf(stderr, "iv_render: IV_DRIFT_* / IV_TAPE_TRANSPORT ignored: MOTION's picks (the tape transport with "
                             "Magneto crinkle and a third of the dips; Wander stronger) are built in since v1.0.46\n");
    if (std::getenv("IV_RUMBLE_FIX") || std::getenv("IV_ENDLESS_TOP") || std::getenv("IV_ENDLESS_CALM")) // review2_endless2: F + E since v1.0.58
        std::fprintf(stderr, "iv_render: IV_RUMBLE_FIX / IV_ENDLESS_TOP / IV_ENDLESS_CALM ignored: the endless-tail fix (19), the light "
                             "settle (24:60) and the still notes (10) are built in since v1.0.58\n");
    if (std::getenv("IV_TONE_CHAR")) // renders/tone_character: A is built in since v1.0.44, B and C are gone
        std::fprintf(stderr, "iv_render: IV_TONE_CHAR ignored: TONE's resonant tilt (A) is built in since v1.0.44\n");
    {   // renders/wear_grit, wear_fizz, wear_saturation: the picks are built in since v1.0.49, the rest gone
        static const char* const wearHooks[] = {"IV_WEAR_GRIT_START", "IV_WEAR_GRIT_PARTS", "IV_WEAR_CLOCK_LO", "IV_WEAR_HOLD_MAX_DB",
                                                "IV_WEAR_TAPE_DRIVE", "IV_WEAR_OVERMOD", "IV_WEAR_BREATH_HARM", "IV_WEAR_FIZZ_DB",
                                                "IV_WEAR_PREFILTER", "IV_WEAR_CLOCK_JITTER"};
        for (const char* h : wearHooks)
            if (std::getenv(h))
                std::fprintf(stderr, "iv_render: %s ignored: WEAR's picks (grit from 0.65, a 28 kHz clock, the hold to +15 dB, "
                                     "softer saturation: E) are built in since v1.0.49\n", h);
    }
    if (!presetPath.empty()) {
        iv::json::Value preset;
        if (!iv::json::loadFile(presetPath, preset, error)) return false;
        if (!iv::paramsjson::applyPreset(engine, preset, error)) return false;
    }
    for (const auto& s : sets) {
        if (!iv::paramsjson::applySetArg(engine, s, error)) { error = "bad --set " + s + ": " + error; return false; }
    }
    engine.reset(); // start at the settings, no glide in from the defaults
    return true;
}

// Analyzes `mono` and prints the one-line metrics summary. Returns the
// computed metrics + spectrogram for sidecar writing.
void analyzeAndReport(const Audio& audio, const std::vector<float>& mono, iv::metrics::Metrics& outM,
                       iv::spectrogram::Spectrogram& outSpec)
{
    outM = iv::metrics::compute(audio.channels, float(audio.sampleRate));
    outSpec = iv::spectrogram::compute(mono, float(audio.sampleRate));
    std::printf("%s\n", iv::metrics::summaryLine(outM).c_str());
}

int runAnalyze(const std::string& inPath, const std::string& sidecarOut, const std::string& channel)
{
    Audio in;
    std::string error;
    if (!iv::wav::read(inPath, in, error)) { std::fprintf(stderr, "read: %s\n", error.c_str()); return 1; }

    std::vector<float> mono;
    if (channel == "L") mono = in.channels[0];
    else if (channel == "R") mono = in.channels.size() > 1 ? in.channels[1] : in.channels[0];
    else mono = downmix(in);

    // Metrics use the requested channel selection directly (as `mono`
    // stands in for the whole file here: pass it as a single-channel set
    // so nan/inf + clip counts and every analysis metric read that
    // selection, matching --channel L|R|mix). The stereo metrics
    // (docs/m4-contracts.md Stream E) are unaffected by --channel: pass
    // the file's real channels so they measure its actual stereo image
    // (e.g. a stereo wet take analyzed with --channel L still reports a
    // real stereo_correlation, not "mono").
    std::vector<std::vector<float>> single{mono};
    iv::metrics::Metrics m = iv::metrics::compute(single, float(in.sampleRate), &in.channels);
    iv::spectrogram::Spectrogram spec = iv::spectrogram::compute(mono, float(in.sampleRate));
    std::printf("%s\n", iv::metrics::summaryLine(m).c_str());

    if (!sidecarOut.empty()) {
        iv::json::Value params = iv::json::Value::makeObject(); // no Engine params for a raw analysis
        const double durationS = double(in.frames()) / double(in.sampleRate);
        iv::json::Value side = iv::sidecar::build(inPath, in.sampleRate, durationS, params, m, spec);
        if (!iv::json::saveFile(sidecarOut, side, error)) { std::fprintf(stderr, "write: %s\n", error.c_str()); return 1; }
        std::printf("sidecar -> %s\n", sidecarOut.c_str());
    }
    return 0;
}

int runSweep(const std::string& sweepPath, const std::string& outDir, const std::vector<std::string>& sets)
{
    std::string error;
    iv::sweep::Config cfg;
    if (!iv::sweep::loadFile(sweepPath, cfg, error)) { std::fprintf(stderr, "sweep: %s\n", error.c_str()); return 1; }

    Audio srcIn;
    if (!iv::wav::read(cfg.input, srcIn, error)) { std::fprintf(stderr, "read: %s\n", error.c_str()); return 1; }

    // Append tail_seconds of silence so tails ring out.
    Audio tailed = srcIn;
    const size_t tailFrames = size_t(cfg.tailSeconds * double(srcIn.sampleRate));
    for (auto& ch : tailed.channels) ch.resize(ch.size() + tailFrames, 0.0f);

    // Optional automation (a gesture: TONE swept on a ringing tail...), the
    // same for every render of the sweep.
    iv::automation::Automation sweepAuto;
    if (!cfg.autoPath.empty() && !iv::automation::loadFile(cfg.autoPath, sweepAuto, error)) {
        std::fprintf(stderr, "sweep auto: %s\n", error.c_str());
        return 1;
    }

    std::system(("mkdir -p \"" + outDir + "\"").c_str());

    iv::json::Value manifest = iv::json::Value::makeObject();
    manifest.set("name", iv::json::Value::makeString(cfg.name));
    manifest.set("created", iv::json::Value::makeString(isoTimestamp()));
    manifest.set("input", iv::json::Value::makeString(cfg.input));
    manifest.set("ignore_flags", cfg.ignoreFlags);
    if (!cfg.autoPath.empty()) manifest.set("auto", iv::json::Value::makeString(cfg.autoPath));
    iv::json::Value renders = iv::json::Value::makeArray();

    const auto combos = iv::sweep::cartesian(cfg.grid);
    for (const auto& combo : combos) {
        iv::Engine engine{}; // value-initialised, as the firmware builds it (SizeOpt.h IV_ZI)
        engine.prepare(float(tailed.sampleRate), 48);
        if (!iv::paramsjson::applyPreset(engine, cfg.base, error)) {
            std::fprintf(stderr, "sweep base preset: %s\n", error.c_str());
            return 1;
        }
        for (const auto& s : sets) {
            std::string err;
            if (!iv::paramsjson::applySetArg(engine, s, err)) { std::fprintf(stderr, "sweep: bad --set %s: %s\n", s.c_str(), err.c_str()); return 1; }
        }
        for (const auto& [key, value] : combo) {
            iv::ParamId id;
            if (!iv::paramsjson::findParamId(key, id)) { std::fprintf(stderr, "sweep: unknown grid key '%s'\n", key.c_str()); return 1; }
            engine.setParam(id, float(value));
        }
        engine.reset(); // start at the grid point, no glide in from the defaults

        const std::string base = iv::sweep::fileBaseName(cfg.name, combo);
        const std::string wavName = base + ".wav";
        const std::string sidecarName = base + ".json";
        const std::string wavPath = outDir + "/" + wavName;
        const std::string sidecarPath = outDir + "/" + sidecarName;

        Audio out = renderWithAutomation(engine, tailed, 48, cfg.autoPath.empty() ? nullptr : &sweepAuto);
        if (!iv::wav::write(wavPath, out, error)) { std::fprintf(stderr, "write: %s\n", error.c_str()); return 1; }

        std::vector<float> mono = downmix(out);
        iv::metrics::Metrics m; iv::spectrogram::Spectrogram spec;
        analyzeAndReport(out, mono, m, spec);

        const iv::json::Value params = iv::sidecar::paramsToJson(engine);
        const double durationS = double(out.frames()) / double(out.sampleRate);
        iv::json::Value side = iv::sidecar::build(wavName, out.sampleRate, durationS, params, m, spec);
        if (!iv::json::saveFile(sidecarPath, side, error)) { std::fprintf(stderr, "write: %s\n", error.c_str()); return 1; }

        iv::json::Value entry = iv::json::Value::makeObject();
        entry.set("wav", iv::json::Value::makeString(wavName));
        entry.set("sidecar", iv::json::Value::makeString(sidecarName));
        entry.set("params", params);
        renders.push(entry);
        std::printf("rendered %s\n", wavName.c_str());
    }
    manifest.set("renders", renders);
    const std::string manifestPath = outDir + "/manifest.json";
    if (!iv::json::saveFile(manifestPath, manifest, error)) { std::fprintf(stderr, "write: %s\n", error.c_str()); return 1; }
    std::printf("manifest -> %s\n", manifestPath.c_str());
    return 0;
}

int runRender(const std::string& inPath, const std::string& outPath, int block, const std::string& presetPath,
              const std::string& autoPath, const std::vector<std::string>& sets, bool writeSidecar)
{
    Audio in;
    std::string error;
    if (!iv::wav::read(inPath, in, error)) { std::fprintf(stderr, "read: %s\n", error.c_str()); return 1; }
    if (in.channels.size() > 2) { std::fprintf(stderr, "read: only mono or stereo input\n"); return 1; }

    iv::Engine engine{}; // value-initialised, as the firmware builds it (SizeOpt.h IV_ZI)
    if (!buildEngine(engine, float(in.sampleRate), block, presetPath, sets, error)) {
        std::fprintf(stderr, "%s\n", error.c_str());
        return 2;
    }

    iv::automation::Automation autom;
    const iv::automation::Automation* automPtr = nullptr;
    if (!autoPath.empty()) {
        if (!iv::automation::loadFile(autoPath, autom, error)) { std::fprintf(stderr, "auto: %s\n", error.c_str()); return 2; }
        automPtr = &autom;
    }

    Audio out = renderWithAutomation(engine, in, block, automPtr);
    if (!iv::wav::write(outPath, out, error)) { std::fprintf(stderr, "write: %s\n", error.c_str()); return 1; }
    std::printf("rendered %zu frames @ %d Hz -> %s\n", out.frames(), in.sampleRate, outPath.c_str());

    std::vector<float> mono = downmix(out);
    iv::metrics::Metrics m; iv::spectrogram::Spectrogram spec;
    analyzeAndReport(out, mono, m, spec);

    if (writeSidecar) {
        const iv::json::Value params = iv::sidecar::paramsToJson(engine);
        const double durationS = double(out.frames()) / double(out.sampleRate);
        // Sidecar file name mirrors the WAV stem, next to it.
        std::string stem = outPath;
        const auto dot = stem.find_last_of('.');
        if (dot != std::string::npos) stem = stem.substr(0, dot);
        const std::string sidecarPath = stem + ".json";
        const auto slash = outPath.find_last_of('/');
        const std::string wavBase = slash == std::string::npos ? outPath : outPath.substr(slash + 1);
        iv::json::Value side = iv::sidecar::build(wavBase, out.sampleRate, durationS, params, m, spec);
        if (!iv::json::saveFile(sidecarPath, side, error)) { std::fprintf(stderr, "write: %s\n", error.c_str()); return 1; }
        std::printf("sidecar -> %s\n", sidecarPath.c_str());
    }
    return 0;
}

} // namespace

int main(int argc, char** argv)
{
    if (argc < 2) { usage(argv[0]); return 2; }

    const std::string first = argv[1];
    if (first == "--sweep") {
        std::string sweepPath, outDir;
        std::vector<std::string> sets;
        for (int i = 2; i < argc; ++i) {
            const std::string a = argv[i];
            if (a == "--out-dir" && i + 1 < argc) outDir = argv[++i];
            else if (a == "--set" && i + 1 < argc) sets.push_back(argv[++i]);
            else sweepPath = a;
        }
        if (sweepPath.empty() || outDir.empty()) { usage(argv[0]); return 2; }
        return runSweep(sweepPath, outDir, sets);
    }

    if (first == "--analyze") {
        if (argc < 3) { usage(argv[0]); return 2; }
        const std::string inPath = argv[2];
        std::string sidecarOut, channel = "mix";
        for (int i = 3; i < argc; ++i) {
            const std::string a = argv[i];
            if (a == "--sidecar-out" && i + 1 < argc) sidecarOut = argv[++i];
            else if (a == "--channel" && i + 1 < argc) channel = argv[++i];
            else { std::fprintf(stderr, "unknown argument: %s\n", a.c_str()); return 2; }
        }
        if (channel != "L" && channel != "R" && channel != "mix") { std::fprintf(stderr, "--channel must be L, R or mix\n"); return 2; }
        return runAnalyze(inPath, sidecarOut, channel);
    }

    if (argc < 3) { usage(argv[0]); return 2; }
    const std::string inPath = argv[1], outPath = argv[2];
    int block = 48; // matches the Versio's default block size
    std::string presetPath, autoPath;
    bool writeSidecar = false;
    std::vector<std::string> sets;
    for (int i = 3; i < argc; ++i) {
        const std::string a = argv[i];
        if (a == "--set" && i + 1 < argc) sets.push_back(argv[++i]);
        else if (a == "--block" && i + 1 < argc) block = std::atoi(argv[++i]);
        else if (a == "--preset" && i + 1 < argc) presetPath = argv[++i];
        else if (a == "--auto" && i + 1 < argc) autoPath = argv[++i];
        else if (a == "--sidecar") writeSidecar = true;
        else { std::fprintf(stderr, "unknown argument: %s\n", a.c_str()); return 2; }
    }
    if (block < 1) block = 1;

    return runRender(inPath, outPath, block, presetPath, autoPath, sets, writeSidecar);
}
