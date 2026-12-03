#include "dsp/Engine.h"
#include "dsp/ProfileHook.h"

#include "dsp/SizeOpt.h"
#include "params/Mappings.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstring>


namespace iv {

// The Engine's own record of what the SPACE morph did: desktop only, for test_space_morph_waits.
#ifndef IV_FIXED_VOICINGS
#define IV_MORPH_NOTE(kind, from, to) morphNote(kind, from, to)
#else
#define IV_MORPH_NOTE(kind, from, to) ((void)0)
#endif

// The DIFFUSE prototype's desktop hooks (renders/diffuse, setDiffusePrototype); the cold build (IV_COLD_DIFFUSE) has its own
// path instead (coldDiffuseControl), on desktop and on the module alike.
#if !defined(IV_FIXED_VOICINGS) && !IV_COLD_DIFFUSE
#define IV_DIFFUSE_PROTO 1
#else
#define IV_DIFFUSE_PROTO 0
#endif

// The cold build's DEPTH with the melting echoes (ADR 0066): echoes first in NATURAL (B) and BLOOM holding the melt (D) are how
// it's built, on the desktop and the module. The desktop keeps the older routings behind setDepthIdeaPrototype (1: B alone,
// e93fa5a; 0: bc794e8's, neither).
#if IV_COLD_DIFFUSE && !defined(IV_FIXED_VOICINGS)
#define IV_DEPTH_HOLD (depthIdea_ == 3)
#elif IV_COLD_DIFFUSE
#define IV_DEPTH_HOLD 1
#endif


// The profile build has no wet lift (Engine.h).
#if !defined(IV_MODE_PROFILE)
#define IV_IF_LIFT(x) x
#else
#define IV_IF_LIFT(x)
#endif

namespace {

// The same bits in every field of an ERA mix as the bytes of one kept (so +0 and -0 differ): then
// LoopEra::set would store what it holds.
static_assert(sizeof(dsp::EraMix) == sizeof(float), "sameEra compares EraMix as floats with no padding");
bool sameEra(const unsigned char* kept, const dsp::EraMix& m) { return std::memcmp(kept, &m, sizeof m) == 0; }

#if IV_COLD_DIFFUSE
// One allpass of the cold build's chains, out of line where it's built for size (the echo loop below noon; the cloud's chain
// keeps its own inlined copies: DIFFUSE fully right is the costliest corner).
IV_NOINLINE IV_SIZE_OPT float coldAllpass(dsp::ColdAllpass& s, float x) { return s.process(x); }
#endif

// One-pole smoothing coefficient for a time constant, per control chunk.
float chunkCoeff(float ms, float sampleRate, int n)
{
    if (ms <= 0.0f) return 1.0f;
    return 1.0f - std::exp(-float(n) / (0.001f * ms * sampleRate));
}

// One-pole coefficient for a time constant in seconds, per block of n.
float blockCoeff(float seconds, float sampleRate, int n)
{
    return 1.0f - std::exp(-float(n) / (seconds * sampleRate));
}

float clamp01(float v) { return v < 0.0f ? 0.0f : (v > 1.0f ? 1.0f : v); }

// Moves `now` toward `target` by at most `step` (linear glides).
float approach(float now, float target, float step)
{
    const float d = target - now;
    return d > step ? now + step : (d < -step ? now - step : target);
}

} // namespace

// Early taps per line by SPACE (v1.0.36, ADR 0026; owner's pick B on renders/early_hits): HALL 2,
// MASSIVE 4, of the six laid out (one per line opened MASSIVE's dip before a hit's tail back up:
// 16.9 dB at SIZE full; four 2.9, six 1.9). The twin follows its space.
// And the big tank's loss shelf: HALL's crosses at 6 kHz (v1.0.57, ADR 0035), MASSIVE's at 2.5; the still
// lows keep 2.5 kHz. Set here, where the tanks restart.
IV_SIZE_OPT void Engine::setEarlyTapsForSpace()
{
    const bool massive = activeSpace_ == 2;
    int n = massive ? voicing::kMassiveEarlyTaps : voicing::kHallEarlyTaps;
#ifndef IV_FIXED_VOICINGS
    if (fitEarlyTaps_ > 0) n = fitEarlyTaps_;
#endif
    fdn_.setEarlyTapCount(n);
    lowFdn_.setEarlyTapCount(n);
    fdn_.setLossShelfHz(massive ? voicing::kLossShelfHz : voicing::kHallLossShelfHz);
}

#ifndef IV_FIXED_VOICINGS
void Engine::setEarlyTapPrototype(int earlyTaps)
{
    fitEarlyTaps_ = earlyTaps;
    prepare(sampleRate_, maxBlockSize_);
}

void Engine::setSwellSeedPrototype(uint32_t seed)
{
    fitSwellSeed_ = seed;
    prepare(sampleRate_, maxBlockSize_);
}

void Engine::setLowDecimatePrototype(int d)
{
    lowDecimate_ = d < kLowDecimate ? kLowDecimate : (d > kLowDecimateMax ? kLowDecimateMax : d);
    prepare(sampleRate_, maxBlockSize_);
}

void Engine::setSwellTapsPrototype(int taps)
{
    fitSwellTaps_ = taps;
    prepare(sampleRate_, maxBlockSize_);
}

#endif

// blockCoeff() for this block, kept (CPU save 2, 28 Oct 2026): its callers ask for the same few time constants
// every block, at the two chunk lengths the module alternates, and each std::exp is ~110 cycles on the M7. The same
// function of the same arguments: the same bits. Out of line, so its callers share one copy (flash, v1.0.51).
// The playing's brightness for a held endless tail's settle (v1.0.58, applySpace): every 4th sample's slope and level,
// followed over kEndlessBrightSeconds. Once a chunk, out of line and built for size (flash).
IV_NOINLINE IV_SIZE_OPT void Engine::trackBrightness(const float* inL, const float* inR, int n)
{
    float slope = 0.0f, power = 0.0f;
    for (int i = 3; i < n; i += 4) {
        const float x = inL[i] + inR[i], d = x - (inL[i - 1] + inR[i - 1]);
        slope += d * d;
        power += x * x;
    }
    const float k = blockK(voicing::kEndlessBrightSeconds, n);
    brightSlope_ += k * (slope - brightSlope_);
    brightPower_ += k * (power - brightPower_);
}

IV_NOINLINE IV_SIZE_OPT float Engine::blockK(float seconds, int n)
{
    for (const auto& m : blockMemo_)
        if (m.n == n && m.seconds == seconds) return m.k;
    BlockMemo& m = blockMemo_[blockNext_];
    blockNext_ = (blockNext_ + 1) % kBlockMemo;
    m = {seconds, n, blockCoeff(seconds, sampleRate_, n)};
    return m.k;
}

IV_SIZE_OPT void Engine::attachMemory(float* large, size_t largeCount, float* fast, size_t fastCount, float* axi,
                                      size_t axiCount, float* d2, size_t d2Count)
{
    attachedD2_ = d2;
    attachedD2Count_ = d2Count;
    attachedLarge_ = large;
    attachedLargeCount_ = largeCount;
    attachedFast_ = fast;
    attachedFastCount_ = fastCount;
    attachedAxi_ = axi;
    attachedAxiCount_ = axiCount;
}

IV_SIZE_OPT void Engine::prepare(float sampleRate, int maxBlockSize)
{
    sampleRate_   = sampleRate;
    maxBlockSize_ = maxBlockSize;
    for (auto& m : blockMemo_) m.n = 0; // (the memos hold this rate's: none yet)
    smoothN_[0] = smoothN_[1] = 0;
    for (const auto& p : kParams) {
        values_[static_cast<size_t>(p.id)] = p.defaultValue;
        smooth_[static_cast<size_t>(p.id)] = p.defaultValue;
    }

    float* large = attachedLarge_;
    float* fast = attachedFast_;
    float* axi = attachedAxi_;
    float* d2 = attachedD2_;
    size_t largeCount = attachedLargeCount_, fastCount = attachedFastCount_, axiCount = attachedAxiCount_, d2Count = attachedD2Count_;
#if !defined(IV_NO_HEAP)
    if (!large) {
        ownLarge_.assign(largeFloats(sampleRate), 0.0f);
        large = ownLarge_.data();
        largeCount = ownLarge_.size();
    }
    if (!fast) {
        ownFast_.assign(fastFloats(sampleRate), 0.0f);
        fast = ownFast_.data();
        fastCount = ownFast_.size();
    }
    if (!axi) {
        ownAxi_.assign(axiFloats(sampleRate), 0.0f);
        axi = ownAxi_.data();
        axiCount = ownAxi_.size();
    }
    if (!d2) {
        ownD2_.assign(d2Floats(sampleRate), 0.0f);
        d2 = ownD2_.data();
        d2Count = ownD2_.size();
    }
#endif
    large_.reset(large, largeCount, true); // SDRAM: each line on its own cache set (dsp/Memory.h)
    fast_.reset(fast, fastCount);
    axi_.reset(axi, axiCount, true); // AXI SRAM is cached too: the same stagger
    d2_.reset(d2, d2Count, true);     // and D2 SRAM

    ready_ = true;
    for (auto& p : predelay_) ready_ &= p.init(large_, size_t(voicing::kPredelayMaxSeconds * sampleRate));
    for (int c = 0; c < 2; ++c)
        for (int k = 0; k < 4; ++k) {
            const float s = voicing::kDiffuserSeconds[k] * (c ? voicing::kDiffuserRightScale : 1.0f);
            ready_ &= diffuser_[c].stage[k].init(fast_, uint32_t(s * sampleRate), voicing::kDiffuserCoeff[k]);
        }
#ifndef IV_FIXED_VOICINGS
    swell_.setSeed(fitSwellSeed_); // before prepare(): it lays the taps out from the seed
    twinSwell_.setSeed(fitSwellSeed_);
    swell_.setTapCount(fitSwellTaps_); // likewise the count (0 = as built)
    twinSwell_.setTapCount(fitSwellTaps_);
#endif
    ready_ &= swell_.prepare(large_, sampleRate);
    ready_ &= twinSwell_.prepare(large_, sampleRate); // PLATE's twin's (HALL's and MASSIVE's room has none)
    twinSwell_.setSCurve(true); // eases in, then settles (owner, renders/swell_curve)
    // The tank and its twin at half the rate (v1.0.35, ADR 0026; dsp/HalfRate.h).
    earlyLayouts_.count[0] = earlyLayouts_.count[1] = 0;
    fdn_.setEarlyLayouts(&earlyLayouts_);
    lowFdn_.setEarlyLayouts(&earlyLayouts_);
    fdn_.setFrontRing(frontRings_[0]); // HALL's first answer (v1.0.84, ADR 0062)
    lowFdn_.setFrontRing(frontRings_[1]);
    ready_ &= fdn_.prepare(large_, 0.5f * sampleRate, 0x1D5A7u, voicing::kFdnMaxLineSeconds, &axi_);
    plate_.setCrossfadeState(&plateXf_); // PLATE's SIZE by crossfade (v1.0.68, ADR 0043); its twin glides
    ready_ &= plate_.prepare(large_, sampleRate, voicing::kPlateMaxScale, true, 0x9A7Eu);
    ready_ &= lowFdn_.prepare(large_, sampleRate / float(lowDecimate_), 0x10F7u, voicing::kFdnMaxLineSeconds, &axi_);
    ready_ &= shimmer_.prepare(d2_, axi_, sampleRate); // on chip (CPU hunt, 28 Oct 2026): after the allpasses
    // HALL's and MASSIVE's twin, the small room (v1.0.43), at the tank's rate; its rings in AXI SRAM, one slice.
    ready_ &= room_.prepare(0.5f * sampleRate, 0x5A11u, d2_.take(dsp::TwinRoom::memoryFloats(0.5f * sampleRate)));
    roomGain_[0] = std::pow(10.0f, voicing::kTwinRoomHallDb / 20.0f);
    roomGain_[1] = std::pow(10.0f, voicing::kTwinRoomMassiveDb / 20.0f);
    roomLevel_ = 0.0f;
    roomStepN_ = -1;
    lowFdn_.setGovernorLeader(&fdn_);
    inDcR_ = 1.0f - 2.0f * map::kPi * voicing::kInputDcHz / sampleRate_; // dsp::DcBlocker::setCutoff's
    inDcB_ = 0.5f * (1.0f + inDcR_);
    {
        // The split: a 2nd-order Butterworth pair (bilinear), power complementary (|L|² + |H|² = 1), so tanks that have
        // drifted apart add flat. Early on they ring nearly in step, and a Butterworth pair's two bands are then half a
        // turn apart at the corner: processTwoTanks gives the low tank its input in the opposite sign, so they meet in
        // step rather than cancel across 150-500 Hz (v1.0.71, ADR 0047).
        auto butter = [this](float f, float* lp, float* hp) {
            const float k = dsp::bilinearK(f, sampleRate_);
            const float nrm = 1.0f / (1.0f + 1.41421356f * k + k * k);
            lp[0] = k * k * nrm; lp[1] = 2.0f * lp[0]; lp[2] = lp[0];
            hp[0] = nrm; hp[1] = -2.0f * nrm; hp[2] = nrm;
            lp[3] = hp[3] = 2.0f * (k * k - 1.0f) * nrm;
            lp[4] = hp[4] = (1.0f - 1.41421356f * k + k * k) * nrm;
        };
        float unused[5];
        butter(voicing::kStillLowsHz, xoL_, xoH_);
        butter(kLowAntiAliasHz, aaL_, unused); // flat below the split; with it, −70 dB at 6 kHz
    }
    ready_ &= twinPlate_.prepare(large_, sampleRate, voicing::kPlateMaxScale, true, 0x7B2Fu);
    for (int c = 0; c < 2; ++c)
        for (int k = 0; k < 4; ++k) {
            const float s = voicing::kDiffuserSeconds[k] * (c ? voicing::kDiffuserRightScale : 1.0f) * 1.13f;
            ready_ &= twinDiffuser_[c].stage[k].init(fast_, uint32_t(s * sampleRate), voicing::kDiffuserCoeff[k]);
        }
#if IV_COLD_DIFFUSE
    ready_ &= coldDiffusePrepare(sampleRate); // the cold build's DIFFUSE (coldDiffuseControl)
    // (The tanks' ERA: none to send in the cold build. The Neve's share is 0, so a LoopEra's only setting is its mean's 40 Hz
    // follower, which its prepare() sets: dsp/Era.h.)
#endif
    gesture_.prepare(sampleRate);
    tilt_.prepare(sampleRate);
    toneBell_.prepare(sampleRate);
    transport_.prepare(sampleRate, 0x7a9e5u);
    limiter_.prepare(sampleRate);
    // the wet's 20 Hz high-pass (Butterworth; Simper's SVF, EraTexture's: steady at a corner this low, where a
    // direct-form biquad isn't)
    for (auto& f : subHp_) f.set(20.0f, 0.70710678f, sampleRate);
    reset();
}

IV_SIZE_OPT void Engine::reset()
{
    eraSentOk_ = 0; // the tanks were prepared or reset: send them their ERA afresh
    buttonDown_ = false;
    gateHigh_   = false;
    edgeCount_  = 0;
    clock_      = 0;
    gesture_.reset();
    freezeMix_ = 0.0f;
    tankIn_ = 1.0f;
    tankInTarget_ = 1.0f;
    paint_ = 0.0f;
    paintRoom_ = 1.0f;
    tankInStep_ = 0.0f;
    morphStopTwin(); // the twin stops, as at a change's silent point (one copy of it: flash)
    inputPower_ = 0.0f;
    tankInPower_ = 0.0f;
    quietSince_ = 0;
    endlessPlayedAt_ = 0;
    holdMix_ = holdFloor_ = 0.0f;
    tailCaptured_ = false;
    endlessCalm_ = brightSlope_ = brightPower_ = wearKey_ = onsetPower_ = onsetCalm_ = 0.0f;
    inDcX_[0] = inDcX_[1] = inDcY_[0] = inDcY_[1] = 0.0f;
    smooth_ = values_;
#if !defined(IV_MODE_PROFILE)
    smooth_[static_cast<size_t>(ParamId::Decay)] = map::decayScale(values_[static_cast<size_t>(ParamId::Decay)]);
#endif
    for (auto& p : predelay_) p.clear();
    for (auto& d : diffuser_) d.clear();
#if IV_DIFFUSE_PROTO
    for (auto& d : diffuseExtra_) d.clear();
    for (auto& d : diffuseCloud_) d.clear();
    erLine_.clear();
#elif IV_COLD_DIFFUSE
    coldClear(true);
    air_[0] = air_[1] = AirSide{};
#endif
    activeSpace_ = normalisedToSwitch(values_[static_cast<size_t>(ParamId::Space)]);
    setEarlyTapsForSpace();
    flipPhase_ = 0;
    flipGain_ = 1.0f;
    flipStep_ = 0.0f;
    onsetDip_ = 0.0f;
    morphOld_ = -1;
    morphFast_ = morphFreezeSeen_ = false;
    placeOn_ = false;
    fdn_.setXfSpread(false);
    lowFdn_.setXfSpread(false);
#ifndef IV_FIXED_VOICINGS
    morphLog_.count = 0;
#endif
    fwsWait_ = 0.0f; // the flip waits for SIZE (controlTick)
    ffWaiting_ = false; // SIZE waits for the morph (applySpace's snap below sets ffSize_)
    ufsWaiting_ = false; // the room makes way (applySpace)
    ufsGain_ = 1.0f;
    ufsStep_ = 0.0f;
    applySpace(true);
    swell_.reset();
    fdn_.reset();
    lowFdn_.reset();
    for (auto& c : xoZ_) for (auto& z : c) z[0] = z[1] = 0.0f;
    lowPhase_ = 0;
    lowPrev_[0] = lowPrev_[1] = lowCur_[0] = lowCur_[1] = 0.0f;
    resetHalf(tankHalf_);
    resetHalf(twinHalf_);
    plate_.reset();
    shimmer_.reset();
    tilt_.reset();
    tilt_.set(smoothed(ParamId::Tone));
    tilt_.snap();
    toneBell_.reset();
    toneBell_.set(smoothed(ParamId::Tone), kChunk);
    toneBell_.snap();
    transport_.reset(transportOn_); // (applySpace(true) above set it)
    limiter_.reset();
    for (auto& f : subHp_) f.reset();
    texture_.reset();
    hissLp_[0] = hissLp_[1] = 0.0f;
    noiseSeed_ = 0xA11CEu;
    shimmerMix_ = shimmerTarget_;
    pdXfLeft_ = 0;
    pdOldG_ = 0.0f;
    pdNewG_ = 1.0f;
    pdRest_ = 0.0f;
    const auto g = map::mixGains(smoothed(ParamId::Mix));
    dryNow_ = g.dry;
    wetNow_ = g.wet;
    dryStep_ = wetStep_ = 0.0f;
}

IV_SIZE_OPT void Engine::setParam(ParamId id, float normalised)
{
    if (normalised < 0.0f) normalised = 0.0f;
    if (normalised > 1.0f) normalised = 1.0f;
    values_[static_cast<size_t>(id)] = normalised;
}

// ---- Button and gate (ADR 0011) ---------------------------------------------

IV_SIZE_OPT void Engine::queueEdge(bool isButton, bool level, int offset) // once per edge: built for size (flash)
{
    if (edgeCount_ >= kMaxEdges) return; // more than 16 edges in one block: drop the rest
    // Keep the queue in time order (hosts send each source in order).
    int i = edgeCount_++;
    while (i > 0 && edges_[i - 1].offset > offset) {
        edges_[i] = edges_[i - 1];
        --i;
    }
    edges_[i] = {offset, isButton, level};
}

IV_SIZE_OPT void Engine::handleEdges(int chunkStart, int chunkEnd) // once per block: built for size (flash)
{
    int used = 0;
    while (used < edgeCount_ && edges_[used].offset < chunkEnd) {
        const Edge& e = edges_[used++];
        const bool wasDown = buttonDown_ || gateHigh_;
        (e.isButton ? buttonDown_ : gateHigh_) = e.level;
        const bool down = buttonDown_ || gateHigh_;
        if (down != wasDown) {
            const int at = e.offset < chunkStart ? chunkStart : e.offset;
            onGesture(gesture_.edge(down, clock_ + uint64_t(at - chunkStart)));
        }
    }
    for (int i = used; i < edgeCount_; ++i) edges_[i - used] = edges_[i];
    edgeCount_ -= used;
    onGesture(gesture_.tick(clock_));
}

IV_SIZE_OPT void Engine::onGesture(GestureReader::Event e) // once per gesture: built for size (flash)
{
    const float tankStep = 1.0f / (voicing::kFreezeInputSeconds * sampleRate_);
    switch (e) {
    case GestureReader::Event::Freeze:
        // The big tank keeps the SIZE and DECAY it had; the knobs move to
        // the twin. Its input closes, its colour glides out.
        // A freeze while SIZE waits for the room (applySpace) keeps the lengths the tank has (heldSize_: it never took the
        // waiting SIZE), and a room making way comes back up.
        if (ufsStep_ < 0.0f) ufsStep_ = -ufsStep_;
        if (!ufsWaiting_) {
            heldSize_ = smoothed(ParamId::Size);
            if (sizeHyst_ > 0.0f && sizeHeld_ >= 0.0f) heldSize_ = sizeHeld_; // the SIZE the tank has (hysteresisSize)
        }
        ufsWaiting_ = false;
        // SIZE waits for the morph (ffHold): a freeze while SIZE waits for the old tank ends the wait; the pad keeps the lengths the
        // new tank has (it never took the waiting SIZE), and a morph still running after the unfreeze holds those.
        if (ffWaiting_) heldSize_ = ffSize_;
        ffWaiting_ = false;
        ffSize_ = heldSize_;
        heldDecay_ = smoothed(ParamId::Decay);
        padFloorDb_ = 0.0f; // no cap until the pad has settled (controlTick)
        padCaptured_ = false;
        frozeAt_ = clock_;
        fdn_.resyncHoldLevel();
        lowFdn_.resyncHoldLevel();
        plate_.resyncHoldLevel();
        tankInTarget_ = 0.0f;
        tankInStep_ = tankStep;
        // A freeze during a change: the twin waits for its end (morphAdvance, morphRunOld, morphHoldOld). On top of the reshape's
        // crossfades, or of two tanks, it overloaded the module.
        if (placeOn_ || morphOld_ >= 0) twinInStep_ = 0.0f;
        else startTwin();
        break;
    case GestureReader::Event::Unfreeze:
        tankInTarget_ = 1.0f;
        tankInStep_ = tankStep;
        twinInStep_ = -twinInStep_; // (0 if the twin never started)
        endlessCalm_ = 1.0f; // the let-go pad's movement eases back in from still (applySpace; v1.0.85, ADR 0063)
        break;
    case GestureReader::Event::PaintStart:
        // Room to grow while painting: the pad's level or the floor, + kPaintHeadroomDb.
        padFloorDb_ = (tankSlowLevelDb() > floorDbfs() ? tankSlowLevelDb() : floorDbfs()) + voicing::kPaintHeadroomDb;
        break;
    case GestureReader::Event::PaintStop:
        // The painted pad settles like a fresh one: no ceiling until its slow level has caught up,
        // then its own level (controlTick). Held to the paint headroom instead, the pad's makeup
        // lifted it on up after the paint (owner: once painted "it becomes dominant").
        padFloorDb_ = 0.0f;
        padCaptured_ = false;
        frozeAt_ = clock_;
        break;
    case GestureReader::Event::None:
        break;
    }
}

IV_MORPH_COLD void Engine::startTwin()
{
#ifndef IV_FIXED_VOICINGS
    if (!twinActive_ && !twinOff_) { // setTwinGainPrototype: no twin at all
#else
    if (!twinActive_) {
#endif
        resetHalf(twinHalf_);
        twinPlate_.reset();
        for (auto& d : twinDiffuser_) d.clear();
        twinSwell_.setAttackSeconds(0.0f, true); // PLATE's twin: no attack
        twinSwell_.reset();
        room_.reset();
        roomLevel_ = 0.0f;
        twinSized_ = false;
        twinActive_ = true;
        ufsGain_ = 1.0f; // (the room makes way: a new room starts at full)
        ufsStep_ = 0.0f;
    }
    twinInStep_ = 1.0f / (voicing::kTwinFadeSeconds * sampleRate_);
}

// The room makes way (applySpace): unfrozen in HALL and CANYON, while the room still rings after an unfreeze, a SIZE off the one the
// tank froze with waits (the tank keeps heldSize_) and the room starts its 0.3 s fade-out. Once a block, out of ITCM (flash).
IV_MORPH_COLD float Engine::ufsSize(float size, bool snap)
{
    if (snap || activeSpace_ == 0 || !twinActive_) ufsWaiting_ = false;
    else if (size != heldSize_) ufsWaiting_ = true;
    if (!ufsWaiting_) return size;
    if (ufsStep_ >= 0.0f) ufsStep_ = -1.0f / (0.3f * sampleRate_);
    return heldSize_;
}

// The room's make-way gain over this chunk (the room's own output, before painting reads it): down to 0, where the room stops,
// or back up to 1 after a new freeze. Only in those 0.3 s.
IV_MORPH_COLD void Engine::ufsRamp(int n)
{
    float       g = ufsGain_;
    const float st = ufsStep_;
    float* const l = twinL_;
    float* const r = twinR_;
    for (int i = 0; i < n; ++i) {
        g = clamp01(g + st);
        l[i] *= g;
        r[i] *= g;
    }
    ufsGain_ = g;
    if (st > 0.0f) {
        if (g >= 1.0f) ufsStep_ = 0.0f;
    } else if (g <= 0.0f && !gesture_.frozen()) {
        twinActive_ = false; // the room has made way
    }
}

// SIZE waits for the morph (the owner's pick B on renders/flipflick_size): during a two-tank morph the new tank keeps the SIZE it
// started with (the flip's snap sets ffSize_), so its SIZE crossfade never runs while the old tank still rings (on the module the
// two overloaded it, docs/research/flipflick-size-2026-11-10.md). A SIZE off it waits while the old tank fades over its own 3 s;
// once it has gone (morphOld_ < 0) the latest SIZE lands, once, as any SIZE move does. Once a block, out of ITCM; no per-sample
// work. Not while frozen (the pad has heldSize_). ADR 0057.
IV_MORPH_COLD float Engine::ffHold(float size, bool snap)
{
    if (snap || morphOld_ < 0) {
        ffWaiting_ = false;
        ffSize_ = size;
        return size;
    }
    if (size != ffSize_) ffWaiting_ = true;
    return ffSize_;
}

// The flip waits for SIZE (controlTick; ADR 0058): the tank in use crossfades its SIZE, or has a SIZE waiting for the knob's rest.
IV_SIZE_OPT bool Engine::tankSizeBusy() const
{
    return activeSpace_ == 0 ? plate_.xfBusy() : !(fdn_.xfIdle() && lowFdn_.xfIdle());
}

// ---- Voicing -------------------------------------------------------------------

// SIZE's hysteresis (v1.0.37; setSizeHysteresis): in HALL and MASSIVE, SIZE moves on (held) only once the mean line length it means
// would move by more than sizeHyst_ (relative, in log terms); everything SIZE sets follows the held
// value, so nothing in the tank sees the knob's noise (the lines' targets, MASSIVE's in-loop diffusion
// and pre-delay, which each restarted a rest timer). SIZE sets the mean exponentially (expLerp), so
// log(mean) moves by log(hi / lo) per unit of SIZE: the test is on SIZE itself (no maths a chunk).
// snap or held < 0: take SIZE as it is. The PLATE glides its scale (no rest timer): SIZE as it is.
IV_SIZE_OPT float Engine::hysteresisSize(float size, float& held, bool snap) const
{
    if (sizeHyst_ <= 0.0f) return size;
    // The PLATE crossfades its SIZE (v1.0.68, ADR 0043) with a rest timer too, so it takes the same hysteresis
    // (map::plateScale is exponential: log(max / min) per unit of SIZE); not while it glides (frozen and the
    // unfreeze, setSizeGlideNow), nor the twin (it always glides).
    const bool plateGlides = !plate_.sizeCrossfade() || freezeMix_ > 0.0f || &held == &twinSizeHeld_;
    const float perUnit = activeSpace_ == 2 ? std::log(2.0f / 0.35f) // map::massiveMeanSeconds
                        : activeSpace_ == 0 ? std::log(voicing::kPlateMaxScale / voicing::kPlateMinScale) // map::plateScale
                                            : std::log(voicing::kHallMeanMaxMs / voicing::kHallMeanMinMs); // map::hallMeanSeconds
    if (snap || held < 0.0f || (activeSpace_ == 0 && plateGlides) || std::fabs(size - held) * perUnit > sizeHyst_) held = size;
    return held;
}

// DECAY's loss rate for the SPACE in use (MASSIVE's shortest tail follows SIZE, v1.0.21).
IV_CTL_OPT float Engine::decayRate(float decay, float size) const
{
    return activeSpace_ == 2 ? map::massiveDecayRate(decay, size) : map::decayRate(decay, activeSpace_);
}

// Sets every voicing target for the SPACE in use (activeSpace_). While
// frozen, the big tank keeps the SIZE and DECAY it froze with and its loss
// glides to none (freezeMix_); the knobs play the twin. snap: jump
// straight there (reset, a SPACE flip).
IV_SIZE_OPT void Engine::applySpace(bool snap, int n, bool snapInput) // once per block: built for size (flash)
{
    const bool frozen = gesture_.frozen();
    float size = frozen ? heldSize_ : hysteresisSize(smoothed(ParamId::Size), sizeHeld_, snap);
    // The room makes way (the owner's pick A on renders/unfreeze_size): in HALL and CANYON a SIZE crossfade and the small room
    // never run together (on the module the two overloaded it). Unfrozen, the room runs only while it rings out after an
    // unfreeze (it starts only frozen, and a SPACE change stops it), so this is only ever the second after an unfreeze. A SIZE
    // off the one the tank froze with waits (the tank keeps heldSize_), the room fades out in 0.3 s (a morph's fast drop) and
    // stops (process), and then the latest SIZE lands, once, as ever. A new freeze ends the wait (onGesture).
    if (!frozen) {
        size = ufsSize(size, snap);
        // SIZE waits for the morph (ffHold; ADR 0057): during a PLATE <-> HALL / CANYON morph the new tank keeps the SIZE it
        // started with.
        size = ffHold(size, snap);
        // The flip waits for SIZE (ADR 0058): a SIZE moved inside the flip's 0.05 s fade-out waits for the handover (snap), so
        // the tank about to leave never starts a crossfade under the morph or the reshape.
        if (flipPhase_ == 1 && !snap) size = fwsSize_;
        else fwsSize_ = size;
    }
    // HALL's SIZE also sets its T60 scale, output trim and in-loop diffusion, which act at once (the
    // lines' lengths glide on their own): they follow a ~80 ms glide of SIZE, so a SIZE jump (CV, or an
    // unfreeze after SIZE moved) doesn't step the loop's gains (soak audit).
    if (snap) hallSize_ = size;
    else {
        hallSize_ += blockK(0.08f, n) * (size - hallSize_);
        if (std::fabs(size - hallSize_) < 1e-6f) hallSize_ = size;
    }
    const float decay = frozen ? heldDecay_ : smoothed(ParamId::Decay);
    const float time = smoothed(ParamId::Time), tone = smoothed(ParamId::Tone);
    const int attack = normalisedToSwitch(smoothed(ParamId::Attack));
    const bool massive = activeSpace_ == 2, plate = activeSpace_ == 0;

    // Freezing: loss → 0, highs kept (ratio → 1), the governor caps paint.
    // ERA's darkening scales the high end's T60 share with TONE (Era.h).
#if IV_COLD_DIFFUSE
    // The cold build: WEAR's knob is DIFFUSE (coldDiffuseControl), the wear at 0 (eraMix(0): every field 0).
    coldDiffuseControl(snap && snapInput, n, attack);
    const map::EraWear wear{};
#elif IV_DIFFUSE_PROTO
    const map::EraWear wear = map::eraMix(cold_ ? 0.0f : smoothed(ParamId::Era)); // once a chunk (cold: WEAR 0, renders/diffuse)
#else
    const map::EraWear wear = map::eraMix(smoothed(ParamId::Era)); // once a chunk
#endif
    const float toneRatio = map::toneHighT60Ratio(tone) * voicing::kNeveHighRatio;
    const float sizeT60 = activeSpace_ == 1 ? map::hallT60Scale(hallSize_) : 1.0f;
    // Endless follows the playing (v1.0.61, ADR 0008 amendment; the owner's pick C on renders/decay_endless_match):
    // past the finite top the tail keeps the top's loss, trims and tone while you play, so turning into endless can't
    // step its level, and a hot or a quiet input settles where the longest finite tail would; once the input has gone
    // quiet (kEndlessQuiet*) the loss glides out (holdMix_) and the tail holds. decayFin: the DECAY its loss and level follow.
    const float decayFin = std::fmin(decay, map::kDecayFiniteTop);
    const float rateFin = decayRate(decayFin, size) / sizeT60; // the finite tail's loss (also the Neve's x² share, below)
    float rate = rateFin * (1.0f - freezeMix_);
    const float gw = map::governorWeight(decay); // DECAY's crossover (one call: flash)
    const float endlessHold = gw * holdMix_; // how far the hold is in
    rate *= 1.0f - endlessHold;
    // The dry input's level (the ~10 ms follower): the hiss's and crackle's follow (below), and CANYON's wear key (v1.0.82,
    // kCanyonWear*): the playing's share of the highs' wear, rising over the attack, falling over the release. 0 while the
    // tail is held: new playing ends the hold at once, and the wear then comes in over the attack (a step there clicked the
    // note's arrival in the tank).
    const float inDb = dsp::powerDb(inputPower_);
    {
        const float k = clamp01((inDb - voicing::kCanyonWearSoftDbfs) * (1.0f / (voicing::kCanyonWearLoudDbfs - voicing::kCanyonWearSoftDbfs)));
        const float target = k * k;
        wearKey_ = holdMix_ >= 1.0f ? 0.0f
                 : approach(wearKey_, target, float(n) / sampleRate_
                                              * (target > wearKey_ ? 1.0f / voicing::kCanyonWearAttackSeconds : 1.0f / voicing::kCanyonWearReleaseSeconds));
    }
#if IV_COLD_DIFFUSE
    // Cold: PLATE's and HALL's highs without the Neve's x0.7; CANYON's own share already undoes it (as built). (The prototype's
    // expression, for the same bits.)
    float spaceRatio = massive ? map::massiveHighRatio(toneRatio, decayFin) : toneRatio / voicing::kNeveHighRatio;
    { // ADR 0067's T2: PLATE's and HALL's highs ring longer around TONE noon (a tent, x1 at TONE's ends)
#ifndef IV_FIXED_VOICINGS
        const float highs = fix_.highs;
#else
        constexpr float highs = voicing::diffuse::kToneHighs;
#endif
        if (!massive && highs != 0.0f) spaceRatio *= 1.0f + highs * (1.0f - std::fabs(2.0f * tone - 1.0f));
    }
#elif IV_DIFFUSE_PROTO
    // Cold (renders/diffuse): PLATE's and HALL's highs without the Neve's x0.7; CANYON's own share already undoes it (as built).
    const float spaceRatio = massive ? map::massiveHighRatio(toneRatio, decayFin)
                                     : (cold_ ? toneRatio / voicing::kNeveHighRatio : toneRatio);
#else
    const float spaceRatio = massive ? map::massiveHighRatio(toneRatio, decayFin) : toneRatio;
#endif
    const float highRatio = spaceRatio + freezeMix_ * (1.0f - spaceRatio);
    // Frozen: full weight (only the pad's own hold acts, there's no floor). Not frozen: DECAY's own
    // weight at once, not glided with freezeMix_: gliding it pulled a fed pad (above the floor) down
    // hard on unfreeze, "a pronounced immediate drop" and a too-steep decay (owner, freeze options).
    // Freezing glides the weight up with freezeMix_ (a jump to full changed a finite tail's loss in
    // one sample: a click). PLATE and MASSIVE ease the weight in from DECAY 0.70 (v1.0.56, map::floorWeight).
    // Endless following the playing keeps the finite top's governor while played (PLATE and MASSIVE ease it in from
    // 0.70, today's floor), and goes to full weight with the hold, its floor then only a safety ceiling (endlessHold).
    const float floorFin = map::floorWeight(decayFin, activeSpace_);
    const float floorHold = gw * std::fmax(holdMix_, holdFloor_);
    const float floorW = floorFin + (1.0f - floorFin) * floorHold;
    const float governor = frozen ? std::fmax(floorW, freezeMix_) : floorW;
    // DECAY keeps the loudness (v1.0.28): a shorter tail is made up to the finite top's level, on the
    // wet and the twin alike. A frozen pad keeps heldDecay_, so freezing doesn't move it.
    const float gainWas = decayGain_;
#if !defined(IV_MODE_PROFILE)
    const float wetLiftWas = wetLift_;
#endif
#ifndef IV_FIXED_VOICINGS
    decayGain_ = std::pow(map::decayLevelMakeup(decayFin, activeSpace_), decayMakeup_); // setDecayMakeup: 1 = as built
#else
    decayGain_ = map::decayLevelMakeup(decayFin, activeSpace_); // the module never sets setDecayMakeup (1): no pow
#endif
    // CANYON's whole wet sits lower (v1.0.81, ADR 0049's amendment, renders/canyon_level C): on the tank and the twin room
    // alike, before WEAR, the lift and the limiter; the finite tails' trim crossing to endless's on the floor governor's weight.
    if (massive) decayGain_ *= voicing::kCanyonWetTrim + map::floorWeight(decay, 2) * (voicing::kCanyonWetTrimEndless - voicing::kCanyonWetTrim);
    // The make-up rises no faster than voicing::kDecayRiseShare of the tank's own decay (v1.0.55, ADR 0020
    // amendment, renders/decay_swell): it's a gain after the loop, so jumping up with a DECAY turned down it
    // boosted the long tail still ringing in the tank (+9 dB MASSIVE, +4.5 HALL, the owner's "swell"). Now
    // the old tail fades while the shorter one grows in under it. As a gain over this block: 60 dB x ln 10 / 20
    // = 6.9078 per unit of rate x seconds (a block's step is small, so linear). Finite DECAYs only: across the
    // crossover the make-up rises as DECAY goes up (PLATE's and HALL's long-tail trim letting go) while the
    // tank barely loses, and a cap there held HALL's endless level down. Falls as before; a held DECAY is unchanged.
    const float decayGainFree = decayGain_; // (an in-place flip's ramp, below, goes there uncapped)
    if (!snap && decay < map::kDecayFiniteTop)
        decayGain_ = std::fmin(decayGain_, gainWas * (1.0f + (voicing::kDecayRiseShare * 6.9078f) * rate * float(n) / sampleRate_));
    if (!plate) {
        if (placeOn_) decayGain_ = placeRamp(kPlaceDecayGain, decayGainFree);
        else placeNow_[kPlaceDecayGain] = decayGain_;
    }
#if !defined(IV_MODE_PROFILE)
    // The wet's lift at short tails (v1.0.73, ADR 0049): rises under the same cap, so turning DECAY down can't make a tail
    // still ringing swell; falls at once. The profile build has none of it (2 multiplies and a glide a sample, about
    // 0.1 % of a sample's cycles, and its fixed settings have 4 B to spare).
    wetLift_ = map::decayWetLift(decayFin, activeSpace_);
    const float wetLiftFree = wetLift_;
    if (!snap) wetLift_ = std::fmin(wetLift_, wetLiftWas * (1.0f + (voicing::kDecayRiseShare * 6.9078f) * rate * float(n) / sampleRate_));
    else wetLiftNow_ = wetLift_;
    if (!plate) {
        if (placeOn_) {
            wetLift_ = placeRamp(kPlaceWetLift, wetLiftFree);
            if (snap) wetLiftNow_ = wetLift_;
        } else {
            placeNow_[kPlaceWetLift] = wetLift_;
        }
    }
#endif
    if (snap) {
        decayGainNow_ = decayGain_;
    }
    // The cap: a still pad's own level (or + headroom while painting); an
    // infinite tail's settled level once the input has gone quiet; else the
    // floor. Darkening always stops at the floor (ADR 0008).
    // A pad isn't pulled to the floor: the floor glides away with freezeMix_ (and back on unfreeze).
    // Switched in one sample, a fed infinite tail's governor loss vanished at once and the wet
    // stepped (up to 20x a sample's normal change, PLATE; heard once the dark tilt took the highs out).
    // HALL's endless tail settles voicing::kHallTailDb higher (v1.0.52, ADR 0033: the owner's pick C on renders/hall_level).
    // Endless held has no floor to settle at: the floor glides to a safety ceiling (kEndlessSafetyDbfs) with the hold.
    const float todayFloorDb = activeSpace_ == 1 ? floorDbfs() + hallTailDb() : floorDbfs();
    const float floorDb = (todayFloorDb + (voicing::kEndlessSafetyDbfs - todayFloorDb) * floorHold) * (1.0f - freezeMix_);
    float holdDb = 0.0f;
    if (frozen) holdDb = padFloorDb_;
    else if (tailCaptured_) holdDb = tailCeilingDb_;
    // A held endless tail (v1.0.58, ADR 0008 amended; the owner's pick F with E's tone on renders/review2_endless2).
    // Held: the input quiet for kQuietSeconds at full endless DECAY (tailCaptured_); new playing starts both over.
    // - Its top end mellows: the highs lose at least endlessTop (1/T60 in 1/s, absorbShared()'s top), which fades
    //   over kEndlessTopSeconds while the tail is held, so the top end goes down by about kEndlessTopDb above the
    //   loss shelf and settles. Where TONE's or the infinite fade's own high loss is larger (TONE noon and below),
    //   that one stands. Not while frozen (a pad keeps what it froze with). CANYON too since v1.0.82.
    if (tailCaptured_) endlessTopLeft_ -= endlessTopLeft_ * (float(n) / (sampleRate_ * voicing::kEndlessTopSeconds));
    else endlessTopLeft_ = 1.0f;
    //   Only as far as the playing was bright (kEndlessBrightFromHz .. FullHz, process()): a dark chord gets none
    //   (the owner's picks: still notes alone), a bright wash all of it. Held, nothing is played, so its share holds.
    float endlessTop = 0.0f;
    if (!frozen) {
        const float brightHz = std::sqrt(brightSlope_ / (brightPower_ + 1e-20f)) * (sampleRate_ * (0.5f / map::kPi));
        const float bright = clamp01((brightHz - voicing::kEndlessBrightFromHz) * (1.0f / (voicing::kEndlessBrightFullHz - voicing::kEndlessBrightFromHz)));
        endlessTop = voicing::kEndlessTopDb / (60.0f * voicing::kEndlessTopSeconds) * endlessTopLeft_ * gw
                   * (1.0f - freezeMix_) * bright;
    }
    // - Its modulation calms: what FREEZE glides out (the floor, PLATE's chorus and long-line wander) glides out of
    //   the tail too, over kEndlessCalmSeconds, so held notes stay notes (the smear has nothing to die with at
    //   endless: it built into a noisy haze). New playing brings it back over kUnfreezeMotionSeconds (8 s), as an unfreeze
    //   does (v1.0.85, ADR 0063: an unfreeze sets the calm full, onGesture, so the let-go pad's movement eases back in
    //   instead of returning over the freeze's 1 s; renders/paint_smooth's A); the share held out goes as a smoothstep
    //   of the calm, so the return starts and ends gently. Frozen, it waits (the freeze's own glide rules). MOTION's
    //   own movement stays, as on a pad. PLATE and HALL.
    //   modStill: the share of that modulation glided out, freezeMix_'s or the calm's, whichever is further in.
    float modStill = freezeMix_;
    if (!massive) {
        if (!frozen)
            endlessCalm_ = tailCaptured_ || (holdMix_ >= 1.0f && gw >= 1.0f) ? approach(endlessCalm_, 1.0f, float(n) / (sampleRate_ * voicing::kEndlessCalmSeconds))
                                         : approach(endlessCalm_, 0.0f, float(n) / (sampleRate_ * voicing::kUnfreezeMotionSeconds));
        const float eased = endlessCalm_ * endlessCalm_ * (3.0f - 2.0f * endlessCalm_);
        if (eased > modStill) modStill = eased;
    }

    const bool snapTank = snap && !morphKeepTank_; // an in-place flip or a swap: the tank's sound stays, its lengths crossfade
    if (plate) {
        plate_.setScale(map::plateScale(size), snapTank);
        // Frozen, and while the unfreeze glides back to SIZE, SIZE glides (ADR 0043: the owner's pick A on the
        // frozen card; a crossfade there lost the tail's upper mids).
        plate_.setSizeGlideNow(freezeMix_ > 0.0f);
        plate_.setDecayRate(rate);
        plate_.setHighT60Ratio(highRatio);
        plate_.setGovernor(governor);
        plate_.setFloorDb(floorDb);
        plate_.setModDepth(1.0f - modStill * (1.0f - voicing::kFrozenPlateModDepth));
        plate_.setLongDelayMod(1.0f - modStill);
        // A frozen PLATE's chorus and floor glide out too, so a held chord stays pure (v1.0.22, the
        // DSP audit's A3; it kept 0.15 of the chorus and slowly shimmered out of tune).
#if IV_COLD_DIFFUSE
        plate_.setModScale(modScale_ * (coldD_ < 0.5f ? 0.5f + coldD_ : 1.0f) * (1.0f - modStill)); // half the smear at DIFFUSE 0
#elif IV_DIFFUSE_PROTO
        plate_.setModScale(modScale_ * diffuseModK() * (1.0f - modStill)); // renders/diffuse2: less smear at low DIFFUSE (x1 otherwise)
#else
        plate_.setModScale(modScale_ * (1.0f - modStill));
#endif
        plate_.setHoldDb(holdDb);
        plate_.setAir(voicing::kAirPlateDbPerSecond / 60.0f); // v1.0.25
        plate_.setEndlessTop(endlessTop);
    } else {
        const float mean = massive ? map::massiveMeanSeconds(size) : map::hallMeanSeconds(size);
        const float spread = massive ? map::massiveSpread(size) : 1.0f;
        if (snap || std::fabs(mean - lastMean_) > 1e-6f || std::fabs(spread - lastSpread_) > 1e-6f) {
            lastMean_ = mean;
            lastSpread_ = spread;
            fdn_.setMeanSeconds(mean, spread, snapTank);
            lowFdn_.setMeanSeconds(mean, spread, snapTank);
        }
        const float rampRate = placeRamp(kPlaceRate, rate), rampHigh = placeRamp(kPlaceHigh, highRatio);
        const float rampGov = placeRamp(kPlaceGovernor, governor), rampFloor = placeRamp(kPlaceFloorDb, floorDb);
        fdn_.setDecayRate(rampRate);
        fdn_.setHighT60Ratio(rampHigh);
        fdn_.setGovernor(rampGov);
        fdn_.setFloorDb(rampFloor);
        fdn_.setHoldDb(holdDb);
        // A frozen MASSIVE goes to full in-loop diffusion: its long lines otherwise replay painted
        // material as audible repeats (owner, M5 listening).
        const float diff = massive ? map::massiveDiffusion(size) : 0.0f;
        // HALL's in-loop diffusion is for the small rooms (v1.0.17): full at SIZE fully CCW, gone by
        // noon, so medium and large HALLs stay as they were (with it they measured ~2 dB quieter at
        // full SIZE and no less grainy).
        const float hallDiff = hallInLoop_ * std::fmax(0.0f, 1.0f - hallSize_ / voicing::kHallInLoopUntilSize);
#if IV_COLD_DIFFUSE
        // DIFFUSE over the in-loop amount (a frozen CANYON still goes to at least full). HALL above SIZE noon has none as built:
        // DIFFUSE's comes in from kHallJoinAt and leaves under kHallLeaveAt (hallJoin_, coldDiffuseControl), joining or leaving
        // by the tank's own crossfade once the knobs rest, as a HALL SIZE across noon does.
        const float fdnTop = voicing::diffuse::kLoopTop / voicing::kInLoopCoeff;
        const float dm = diffuseLoopAmount(diff, coldD_, fdnTop, voicing::diffuse::kLoopMin);
        const float dh = hallDiff > 0.0f || hallJoin_ ? diffuseLoopAmount(hallDiff, coldD_, fdnTop, voicing::diffuse::kLoopMin) : 0.0f;
        fdn_.setInLoopDiffusion(massive ? std::fmax(dm, dm + freezeMix_ * (1.0f - dm)) : dh);
#else
#if IV_DIFFUSE_PROTO
        if (diffuse_ >= 0.0f) { // renders/diffuse: DIFFUSE over the in-loop amount (a frozen CANYON still goes to at least full)
            const float dm = diffuseLoopAmount(diff, diffuse_, diffuseFdnTop(), diffuseLoopMin_), dh = diffuseLoopAmount(hallDiff, diffuse_, diffuseFdnTop(), diffuseLoopMin_);
            fdn_.setInLoopDiffusion(massive ? std::fmax(dm, dm + freezeMix_ * (1.0f - dm)) : dh);
        } else
#endif
        fdn_.setInLoopDiffusion(massive ? diff + freezeMix_ * (1.0f - diff) : hallDiff);
#endif
        // HALL's allpasses scale with its mean line, so a small
        // room stays small (MASSIVE's lengths at a 0.2 s mean and up).
        fdn_.setInLoopScale(massive ? 1.0f : std::fmin(1.0f, map::hallMeanSeconds(hallSize_) / 0.2f));
        // HALL's first answer (v1.0.84, ADR 0062; voicing::kHallFront*): E's gain, easing to F's on long tails and back to E
        // across the crossover to endless; set in CANYON too, where the tanks' layout leaves it out (and a morph fades it).
        // frontTrim: HALL's wet against v1.0.83's loudness with it (hallFrontTrim).
        {
            const float g = voicing::kHallFrontGainLong + (voicing::kHallFrontGain - voicing::kHallFrontGainLong)
                                                            * std::fmax(1.0f - map::layer(decay, voicing::kHallFrontEaseFrom, voicing::kHallFrontEaseTo), gw);
            fdn_.setFront(g);
            lowFdn_.setFront(g);
        }
        const float frontTrim = map::hallFrontTrim(hallSize_, decay);
        // The level trims over SIZE and DECAY, once for both tanks (flash, v1.0.86; the same products in the same order).
        const float sizeTrim = massive ? map::massiveDecayLevelTrim(decayFin, size) : map::hallSizeLevelTrim(hallSize_, decayFin);
        fdn_.setOutputTrim(massive ? voicing::kMassiveOutputTrim * sizeTrim : voicing::kHallOutputTrim * sizeTrim * frontTrim);
        fdn_.setEarlyTaps(1.0f); // HALL too (v1.0.25: no gap after the note, its "slap-back")
        // CANYON at endless, while played, its old highs wear (v1.0.82, kCanyonWear*): above the loss shelf they lose at least
        // 1 / kCanyonWearSeconds by the playing's share, faded in across DECAY's crossover, out with the hold and the freeze
        // (rate carries both); the lows' loss as it was. It rides on the air's place (Fdn::setAir below 0: CANYON has no air).
        float highWear = 0.0f;
        if (massive)
            highWear = gw * wearKey_
                     * std::fmax(0.0f, (1.0f - freezeMix_) * (1.0f - endlessHold) * (1.0f / voicing::kCanyonWearSeconds) - rate / spaceRatio);
        fdn_.setAir(placeRamp(kPlaceAir, massive ? -highWear : voicing::kAirHallDbPerSecond / 60.0f)); // v1.0.25
        // CANYON's held top mellows as PLATE's and HALL's since v1.0.82 (the owner's pick on renders/canyon_darken).
        fdn_.setEndlessTop(placeRamp(kPlaceEndlessTop, endlessTop));
        {
            const float shelf = placeRamp(kPlaceShelf, massive ? voicing::kLossShelfHz : voicing::kHallLossShelfHz);
            if (placeOn_) fdn_.setLossShelfHz(shelf);
            lowsOwnNow_ = placeRamp(kPlaceLowsOwn, 0.5f * (1.0f + (massive ? voicing::kCanyonLowsWidth : voicing::kHallLowsWidth)));
        }
        // The floor glides out with the freeze (v1.0.22, A3; Costello: mod depth to 0 for a freeze), and with a held
        // endless tail's calm (v1.0.58, above).
        // HALL's deepens with its tail (v1.0.57, ADR 0035): x1 up to a 5 s tail, x2 from 15 s and at infinite, on
        // the lows' T60 (`rate`: 0 at infinite, and towards 0 while freezing, as the floor glides out); centred on
        // the lines' mean read (Fdn::setFloorCentre), so a DECAY move doesn't retune what the tail holds.
        float floorScale = voicing::kMassiveFloorScale; // MASSIVE (v1.0.71, ADR 0047: at kMassiveFloorPace, below)
        if (!massive) {
            constexpr float kFrom = voicing::kHallFloorLongFromSeconds, kAt = voicing::kHallFloorLongAtSeconds;
            float t = rate > 1.0f / kAt ? (1.0f / rate - kFrom) * (1.0f / (kAt - kFrom)) : 1.0f;
            if (t < 0.0f) t = 0.0f;
            const float target = 1.0f + (voicing::kHallFloorLongScale - 1.0f) * t;
            const float glide = snap ? 1.0f : blockK(voicing::kHallFloorGlideSeconds, n);
            hallFloorNow_ += glide * (target - hallFloorNow_);
            // v1.0.71 (ADR 0047): twice as deep, so the notes' upper partials don't ring on as lines, easing back to
            // once across DECAY's crossover, where clear notes stay steady; glided, so a DECAY flick doesn't retune.
            const float fuller = 2.0f - gw;
            hallFullerNow_ += glide * (fuller - hallFullerNow_);
            floorScale = voicing::kHallFloorScale * hallFloorNow_ * hallFullerNow_;
        }
        floorScale = placeRamp(kPlaceFloorScale, floorScale);
        fdn_.setFloorCentre(placeRamp(kPlaceFloorCentre, massive ? 0.0f : 1.0f - 1.0f / hallFloorNow_));
        // HALL's floor as a slow drift that eases in (v1.0.86, ADR 0064; voicing::kHallFloorPace, kHallOnset*): at a quarter
        // of the pace, and a strike (the dry's ~10 ms level, inDb, over its own ~1.5 s mean power) calms the pace over
        // 0.15 s, by as much as it jumps from +6 dB, the calm falling back over 4 s from full and the pace following its
        // smoothstep (a strike out of silence calms about half way). Only the pace: the reads stop where they are (the
        // depth eased would pull them to centre and bend a held note), so FREEZE's and the endless calm's depth (modStill)
        // are untouched, at endless too. In CANYON a calm still in falls away at the same rate; in PLATE the follower waits
        // (this branch doesn't run). The jump is written out, not dsp::powerDb: the desktop fuses its subtraction, as the
        // prototype's renders did (the module doesn't fuse: the same bits either way there).
        onsetPower_ += blockK(voicing::kHallOnsetMeanSeconds, n) * (inputPower_ - onsetPower_);
        {
            const float jump = inDb - 10.0f * std::log10(onsetPower_ + 1e-20f);
            const float k = massive ? 0.0f : clamp01((jump - voicing::kHallOnsetFromDb) * (1.0f / voicing::kHallOnsetSpanDb));
            onsetCalm_ = k > onsetCalm_ ? approach(onsetCalm_, k, float(n) / (sampleRate_ * voicing::kHallOnsetCalmSeconds))
                                        : approach(onsetCalm_, 0.0f, float(n) / (sampleRate_ * voicing::kHallOnsetEaseSeconds));
        }
        fdn_.setFloorPace(massive ? voicing::kMassiveFloorPace - 1.0f : voicing::kHallFloorPace - 1.0f,
                          onsetCalm_ * onsetCalm_ * (3.0f - 2.0f * onsetCalm_));
#if IV_COLD_DIFFUSE
        fdn_.setModDepth(modScale_ * (coldD_ < 0.5f ? 0.5f + coldD_ : 1.0f) * floorScale * (1.0f - modStill)); // half at DIFFUSE 0
#elif IV_DIFFUSE_PROTO
        fdn_.setModDepth(modScale_ * diffuseModK() * floorScale * (1.0f - modStill)); // renders/diffuse2 (x1 otherwise)
#else
        fdn_.setModDepth(modScale_ * floorScale * (1.0f - modStill));
#endif
        // Still lows: the low tank follows, unmodulated.
        lowFdn_.setDecayRate(rampRate);
        lowFdn_.setHighT60Ratio(rampHigh);
        lowFdn_.setGovernor(rampGov);
        lowFdn_.setFloorDb(rampFloor);
        lowFdn_.setHoldDb(holdDb);
        // HALL's lows keep their own in-loop diffusion at every SIZE, and sit louder to hold their level (v1.0.76, ADR 0052).
#if IV_COLD_DIFFUSE
        lowFdn_.setInLoopDiffusion(massive ? std::fmax(dm, dm + freezeMix_ * (1.0f - dm))
                                           : diffuseLoopAmount(voicing::kHallLowsInLoopDiffusion, coldD_, fdnTop, voicing::diffuse::kLoopMin));
#else
#if IV_DIFFUSE_PROTO
        if (diffuse_ >= 0.0f) { // renders/diffuse: the still lows' in-loop amount follows DIFFUSE too
            const float dm = diffuseLoopAmount(diff, diffuse_, diffuseFdnTop(), diffuseLoopMin_);
            lowFdn_.setInLoopDiffusion(massive ? std::fmax(dm, dm + freezeMix_ * (1.0f - dm))
                                               : diffuseLoopAmount(voicing::kHallLowsInLoopDiffusion, diffuse_, diffuseFdnTop(), diffuseLoopMin_));
        } else
#endif
        lowFdn_.setInLoopDiffusion(massive ? diff + freezeMix_ * (1.0f - diff) : voicing::kHallLowsInLoopDiffusion);
#endif
        // From the SIZE its lines crossfade to, not the glided hallSize_: its allpasses are in the loop at every SIZE now, so
        // still gliding after the crossfade they bent everything through them (a SIZE flick on a held note, ADR 0052).
        lowFdn_.setInLoopScale(massive ? 1.0f : std::fmin(1.0f, mean / 0.2f));
        // CANYON's lows narrowed half way too, +2 dB to hold their level (v1.0.81, ADR 0052's amendment).
        lowFdn_.setOutputTrim(massive ? voicing::kMassiveOutputTrim * sizeTrim * voicing::kCanyonLowsOutputTrim
                                      : voicing::kHallLowsOutputTrim * voicing::kHallOutputTrim * sizeTrim * frontTrim);
        lowFdn_.setEarlyTaps(1.0f);
        lowFdn_.setModDepth(0.0f);
    }

    // ERA in the loop and DRIFT (SPEC §4.6, §4.7). Freezing glides the
    // in-loop colour out (the pad holds still, ADR 0009); DRIFT stays.
    // ERA's wear on the wet (dsp/EraTexture.h), run only while it's in, with MOTION's radio band (v1.0.60, ADR
    // 0036). The band is whole at infinite DECAY too (v1.0.61: halved there, endless sounded unlike the finite tail).
    const map::RadioBand radio = map::radioBand(smoothed(ParamId::Drift));
    {
        dsp::TexMix t = wear.tex;
        t.bandW = radio.bandW;
        t.bandT = radio.bandT;
        texOn_ = t.tapeW > 0.0f || t.breathW > 0.0f || t.grainW > 0.0f || t.bandW > 0.0f
              || !texture_.settled(); // every stage out: runs on (the hold alone) until its gain is back at 1
        texture_.set(t, sampleRate_, n);
    }
#if IV_COLD_DIFFUSE
    // Cold: the Neve bypassed (LoopEra::saturate leaves its term out too). Its share was 0 every chunk, so each tank's ERA
    // never changed after the first send: prepare() sends it once to every tank (flash), and no tape compression (below).
#else
    const float keep = 1.0f - freezeMix_;
    // Neve's even harmonics add energy in proportion to the level: harmless
    // while DECAY loses energy, a runaway in a lossless loop (measured: the
    // tail jumping 2-3 dB, then the governor overshooting into dips). So
    // they fade out across DECAY's infinite crossover.
    dsp::EraMix loopEra;
    loopEra.even = voicing::kNeveEven;
    loopEra.even *= keep * (1.0f - gw);
#if IV_DIFFUSE_PROTO
    if (cold_) loopEra.even = 0.0f; // cold (renders/diffuse): the Neve bypassed
#endif
    // Past a 2.3 s tail the x² share falls as (2.3 s / T60)^2 (v1.0.84, ADR 0062; renders/bass_fix's C2): its difference
    // tones pile up in the bass in proportion to how long the loop holds them, so a long tail keeps a short one's warmth.
    {
        const float k = std::fmin(voicing::kNeveEvenTRefSeconds * rateFin, 1.0f); // rateFin: 1 / T60 (s); (x 1 x 1: the same bits)
        loopEra.even *= k * k;
    }
#endif
    const dsp::DriftAmounts drift = map::driftAmounts(smoothed(ParamId::Drift));
    // MOTION's left side: the tape transport on the wet (v1.0.46); off it, the transport glides out and rests.
    transportOn_ = smoothed(ParamId::Drift) < voicing::kDriftDeadLo;
    if (transportOn_ || !transport_.idle()) transportAmt_ = map::transportAmounts(smoothed(ParamId::Drift));
    // The tape's slow 2:1 compression: more loss above −18 dBFS.
    // Judged like the floor (the lower of its 1.5 s and 50 ms levels): on the 1.5 s level alone it
    // kept compressing for seconds after a loud input stopped, and an infinite tail plunged 20+ dB
    // under the floor (soak audit). A steady tail measures the same.
    const float tankNowDb = activeSpace_ == 0 ? plate_.fastLevelDb() : fdn_.fastLevelDb();
    const float over = std::fmin(tankLevelDb(), tankNowDb) - voicing::kCompressThresholdDb;
#if IV_COLD_DIFFUSE
    // the cold build: no tape (wear.compress 0), so no extra loss (each tank's extraRate_ stays at its 0); its ERA: prepare()
    (void)over;
    if (plate) {
        plate_.setDrift(drift);
    } else {
        fdn_.setDrift(drift);
        lowFdn_.setDrift(dsp::DriftAmounts{}); // still: no wow or flutter
    }
#else
    const float compress = over > 0.0f ? keep * wear.compress * voicing::kCompressRatePerDb * over : 0.0f;
    if (plate) {
        if (eraChanged(EraSentPlate, loopEra)) plate_.setEra(loopEra);
        plate_.setDrift(drift);
        plate_.setExtraRate(compress);
    } else {
        if (eraChanged(EraSentFdn, loopEra)) {
            fdn_.setEra(loopEra);
            lowFdn_.setEra(loopEra);
        }
        fdn_.setDrift(drift);
        fdn_.setExtraRate(compress);
        lowFdn_.setDrift(dsp::DriftAmounts{}); // still: no wow or flutter
        lowFdn_.setExtraRate(compress);
    }
#endif
    // The wet's level after the chain's own hold: the Neve base's, and the band's ~0.7 dB on music (LUFS against the
    // Neve base, HALL and MASSIVE: the skank, keys, the full mix's send; v1.0.42), now following it on MOTION.
#if IV_COLD_DIFFUSE
    eraMakeup_ = dsp::dbGain(0.0f + 0.7f * radio.bandW); // cold: no Neve make-up (the prototype's expression)
#elif IV_DIFFUSE_PROTO
    eraMakeup_ = dsp::dbGain((cold_ ? 0.0f : voicing::kMakeupNeveDb) + 0.7f * radio.bandW);
#else
    eraMakeup_ = dsp::dbGain(voicing::kMakeupNeveDb + 0.7f * radio.bandW);
#endif

    tilt_.set(smoothed(ParamId::Tone));
#ifndef IV_FIXED_VOICINGS
    // setHallTailPrototype (renders/hall_level): HALL at infinite DECAY tilted brighter (lows / highs dB), as far as
    // DECAY's governor weight reaches (0 below 0.85, full at 1) and not while frozen.
    if (activeSpace_ == 1 && (hallTiltLowDb_ != 0.0f || hallTiltHighDb_ != 0.0f)) {
        const float w = map::governorWeight(smoothed(ParamId::Decay)) * (1.0f - freezeMix_);
        tilt_.trimPrototype(w * hallTiltLowDb_, w * hallTiltHighDb_);
    }
#endif
    toneBell_.set(smoothed(ParamId::Tone), n);
    // Hiss follows the input (none in silence, so an infinite tail doesn't
    // fill with noise, ADR 0005); crackle the same.
    const float follow = map::clamp01((inDb - (voicing::kHissFollowFromDbfs - 30.0f)) / 30.0f);
#if !IV_COLD_DIFFUSE // (the cold build: no hiss or crackle, compiled out in process)
    hissGain_ = wear.hiss * follow * std::pow(10.0f, voicing::kHissDbfs / 20.0f);
    crackleChance_ = wear.crackle * follow * voicing::kCracklePerSecond / sampleRate_;
    crackleGain_ = std::pow(10.0f, voicing::kCrackleDbfs / 20.0f);
#else
    (void)follow;
#endif

    // The input diffusers' amount glides (~50 ms): it changes with a SPACE flip and with MASSIVE's SIZE,
    // and a jump stepped the input into the tank (soak audit).
    const float diffusion = massive ? map::massiveDiffusion(size) : 1.0f;
    const float glide = snap && snapInput ? 1.0f : blockK(0.05f, n);
    for (int c = 0; c < 2; ++c)
        for (int k = 0; k < 4; ++k) {
            float& g = diffuser_[c].stage[k].coeff;
#if IV_COLD_DIFFUSE
            const float target = diffuseInputCoeff(voicing::kDiffuserCoeff[k] * diffusion, coldD_);
#elif IV_DIFFUSE_PROTO
            const float target = diffuse_ >= 0.0f ? diffuseInputCoeff(voicing::kDiffuserCoeff[k] * diffusion, diffuse_)
                                                  : voicing::kDiffuserCoeff[k] * diffusion;
#else
            const float target = voicing::kDiffuserCoeff[k] * diffusion;
#endif
            g += glide * (target - g);
            if (std::fabs(target - g) < 1e-6f) g = target;
        }

    // ATTACK (ADR 0015): what TIME means, and the swell stage's attack.
    float predelay = massive ? map::massivePredelaySeconds(size) : 0.0f;
    float attackSeconds = massive ? voicing::kMassiveSwellScale * map::massiveNormalAttackSeconds(decay, size) : 0.0f;
    if (attack == 0)
        predelay += massive ? map::massiveNormalPredelaySeconds(time) : map::normalPredelaySeconds(time);
    if (attack == 1)
        attackSeconds = map::bloomSeconds(time) * (massive ? map::massiveMass(size) : 1.0f);
    swell_.setAttackSeconds(attackSeconds, snap);
    swell_.setSmear(attack == 1); // BLOOM only (owner, renders/swell_smear)
    // An ONSET change (what the swell is: BLOOM's attack is TIME, the others' MASSIVE's own or none): the
    // swell's input and output dip out over kSpaceFlipSeconds, its taps and smear held; it restarts from
    // silence in its new voicing there and dips back in, the tank's tail ringing on. Glided, its taps swept
    // across seconds of their line in ~0.3 s, re-set once a chunk: scrambled, sped-up sound into the tank,
    // 50-80 dB over the tail's highs for its whole length (owner: "a slight burst of noise", SHIMMER to
    // BLOOM; every switch into or out of BLOOM measured it, and NATURAL to SHIMMER in MASSIVE).
    if (snap) swellOnset_ = attack;
    if (attack != swellOnset_ && onsetDip_ >= 1.0f) {
        swellOnset_ = attack;
        swell_.reset(); // its attack jumps to the one just set, and its smear
        swell_.snapSmear();
    }
    // Out while the swell isn't the ONSET's, back in (and resting at 0, exactly) once it is.
    onsetStep_ = (attack != swellOnset_ ? 1.0f : -1.0f) / (voicing::kSpaceFlipSeconds * sampleRate_);
    // SHIMMER (ADR 0024): TIME is how much; it rests while frozen (as REVERSE did, ADR 0015).
    shimmerAmount_ = time;
    shimmerTarget_ = attack == 2 && !frozen ? 1.0f : 0.0f;
    shimmerArmed_ = attack == 2; // the recorder: recording while SHIMMER is selected (frozen too)

#if IV_COLD_DIFFUSE
    // ADR 0066 (B): in NATURAL, while the echoes run, they read the input before the predelay (process), so they answer at
    // once at SIZE's gap and DEPTH only holds back the reverb. (Desktop: setDepthIdeaPrototype(0), bc794e8's routing.) The
    // route follows the swell's ONSET, so an ONSET change moves it at the swell's silent point (onsetDip_ at 1), where the
    // tank's input is out; the loop's input and tank copy dip with it (coldEchoLoop). Moved at once with ONSET, the loop's
    // input jumped by the predelay's length: up to x48 the steady sound's sharpest step (test_soak_regressions).
#ifdef IV_FIXED_VOICINGS
    echoFirst_ = swellOnset_ == 0 && erRun_;
#else
    echoFirst_ = depthIdea_ != 0 && swellOnset_ == 0 && erRun_;
#endif
#endif
    const float pd = predelay * sampleRate_;
    if (snap) predelayNow_ = pd;
    predelayTarget_ = pd;

    // The twin (ADR 0009): the frozen tank's space and the knobs' colour, never frozen. SIZE and
    // DECAY play it while frozen (at the freeze they're where the pad froze, so it starts as the
    // pad's twin); it always fades within kTwinMaxT60. Full in-loop diffusion in MASSIVE, like the pad.
    if (twinActive_) {
        float tSize = hysteresisSize(smoothed(ParamId::Size), twinSizeHeld_, snap || !twinSized_);
        // The room keeps its size (the owner's idea after A on the rack: "fix the twin so size doesn't affect it"): in HALL and
        // CANYON the room takes the SIZE the pad froze with (heldSize_) when it starts, from silence, and keeps it, frozen or
        // ringing out; SIZE never bends its lines (the glide was per-sample work in the second after an unfreeze). A re-freeze
        // while it rings keeps it too (under A a SIZE off heldSize_ waits, so the new freeze's heldSize_ is this one); a new size
        // only ever lands on a room started from silence. Everything the room's SIZE sets (T60 scale, level) follows it.
        if (!plate) {
            if (!twinSized_) roomSize_ = heldSize_;
            tSize = roomSize_;
        }
        const float tDecay = smoothed(ParamId::Decay);
        twinSwell_.setAttackSeconds(0.0f, snap); // PLATE's twin: no attack
        const float tT60 = activeSpace_ == 1 ? map::hallT60Scale(tSize) : 1.0f;
        const float tankRate = decayRate(tDecay, tSize) / tT60;
        const float tRate = std::fmax(tankRate, 1.0f / voicing::kTwinMaxT60);
#if !IV_COLD_DIFFUSE // (cold: the Neve's share 0, sent once in prepare())
        dsp::EraMix tEra;
        tEra.even = voicing::kNeveEven;
        tEra.even *= 1.0f - map::governorWeight(tDecay);
#if IV_DIFFUSE_PROTO
        if (cold_) tEra.even = 0.0f;
#endif
#endif
        if (plate) {
            twinPlate_.setScale(map::plateScale(tSize), snap);
            twinPlate_.setDecayRate(tRate);
            twinPlate_.setHighT60Ratio(toneRatio);
            twinPlate_.setGovernor(0.0f);
#if !IV_COLD_DIFFUSE
            if (eraChanged(EraSentTwinPlate, tEra)) twinPlate_.setEra(tEra);
#endif
            twinPlate_.setDrift(drift);
        } else { // HALL and MASSIVE: the small room (v1.0.43) plays SIZE, DECAY and TONE, as the twin tank did
            room_.set(tSize, tRate, massive ? map::massiveHighRatio(toneRatio, tDecay) : toneRatio);
            // Its level follows the pad (v1.0.43, the owner's pick B on renders/room_level: "follows pad B is the
            // winner"): the page's gain (renders/small_room E) at SIZE 0.9 with DECAY infinite, and elsewhere as the
            // twin tank was: v1.0.41's lift for a twin cut short (up to kTwinRoomLift), its level trims (MASSIVE's
            // DECAY, HALL's SIZE), and the room's line length against SIZE 0.9 (shorter lines, more passes: louder).
            const float over = tankRate * (voicing::kTwinRoomLift * voicing::kTwinRoomLift) / tRate;
            const float trim = map::governorWeight(tDecay) >= 1.0f ? 1.0f
                             : massive ? map::massiveDecayLevelTrim(tDecay, tSize) : map::hallSizeLevelTrim(tSize, tDecay);
            const float dens = std::sqrt((0.008f + 0.042f * tSize) / (0.008f + 0.042f * 0.9f));
            room_.setGain(roomGain_[massive ? 1 : 0] * (trim * dens * (over > 1.0f ? 1.0f / std::sqrt(over) : 1.0f)));
            // The level the owner heard B at on renders/room_motion (v1.0.47), on its output (Paint sends as before).
            const float* k = voicing::kTwinRoomTrimDb;
            const float trimDb = tSize >= 0.9f ? k[2] : tSize >= 0.5f ? k[1] + (k[2] - k[1]) * ((tSize - 0.5f) / 0.4f)
                                                                       : k[0] + (k[1] - k[0]) * (tSize / 0.5f);
            roomTrim_ = dsp::dbGain(trimDb);
            twinSized_ = true; // (PLATE's twin takes SIZE as it comes, as before)
        }
    }
}

// LoopEra::set works out two constants per line (an exp2 and an exp: ~16 libm calls a chunk per
// tank) and stores the mix; with the same mix it would store the same again. So each tank is sent
// its ERA only when it changed (overnight review, 26 Oct 2026; bit-identical).
IV_SIZE_OPT bool Engine::eraChanged(int which, const dsp::EraMix& m)
{
    const unsigned bit = 1u << which;
    if ((eraSentOk_ & bit) && sameEra(eraSent_[which], m)) return false;
    std::memcpy(eraSent_[which], &m, sizeof m);
    eraSentOk_ = uint8_t(eraSentOk_ | bit);
    return true;
}

#if !defined(IV_FIXED_VOICINGS) || IV_COLD_DIFFUSE
// (0.8: the input diffusers' coefficient at DIFFUSE 1, the prototype's kDiffuseInputTop, voicing::diffuse::kInputTop)
float Engine::diffuseInputCoeff(float asBuilt, float d)
{
    return d <= 0.5f ? asBuilt * (2.0f * d) : asBuilt + (0.8f - asBuilt) * (2.0f * d - 1.0f);
}

float Engine::diffuseLoopAmount(float asBuilt, float d, float top, float lo)
{
    if (top < asBuilt) top = asBuilt; // the top never lowers what's built
    return d <= 0.5f ? asBuilt * (lo + (1.0f - lo) * (2.0f * d)) : asBuilt + (top - asBuilt) * (2.0f * d - 1.0f);
}
#endif

#if IV_DIFFUSE_PROTO
// PROTOTYPE (renders/diffuse; docs/research/diffuse-2026-12-02.md): DIFFUSE 0..1, 0.5 as built. Below 0.5 each amount
// falls towards none (the input diffusers to 0: clear reflections; the loop's to a quarter, so the tanks don't turn to bare
// combs); above it each rises to its top (input allpasses 0.8, the loop 0.7 by default: well inside stability), and a second chain
// of four input allpasses comes in (0 -> 0.7).
namespace {
constexpr float kDiffuseExtraTop = 0.7f;                         // the second chain's coefficient at DIFFUSE 1
constexpr float kDiffuseExtraSeconds[4] = {0.0017f, 0.0026f, 0.0053f, 0.0071f};
// v2 (renders/diffuse2). The cloud chain: Schroeder's series allpasses (JAES 1962: incommensurate delays, each shorter than
// the one before, gains about 0.7), here 26-8 ms (1249 / 839 / 563 / 379 samples at 48 kHz, primes) at 0.65, after the
// short chain (v1's, at 0.7) for density. A click's envelope then peaks ~105 ms in (HALL; today 33 ms); a 43-13 ms set
// peaked at ~165-215 ms, past the 50-100 ms bloom asked for. The right side x1.071 as the input diffusers.
constexpr float kCloudSeconds[4] = {1249.0f / 48000.0f, 839.0f / 48000.0f, 563.0f / 48000.0f, 379.0f / 48000.0f};
constexpr float kCloudCoeff = 0.65f;
// The early echoes: Moorer's seven-tap FIR (About this Reverberation Business, CMJ 1979, Table 3; found by trial so it
// doesn't colour as a comb), its six reflections at twice his times (a hard room's discrete echoes, 40-160 ms) and his
// gains; each panned to one side, alternating. They feed the tank (his Fig. 12: the reverberator hears the early echoes)
// and the wet.
constexpr float kErSeconds[6] = {0.0398f, 0.0708f, 0.0778f, 0.0828f, 0.1398f, 0.1592f};
constexpr float kErGain[6]    = {1.02f, 0.818f, 0.635f, 0.719f, 0.267f, 0.242f};
constexpr float kErPan[6]     = {-0.7f, 0.6f, -0.3f, 0.8f, -0.6f, 0.5f}; // -1 left .. 1 right
} // namespace

void Engine::setDiffusePrototype(float amount, float loopTop, int version, float loopMin)
{
    diffuseLoopTop_ = loopTop;
    diffuseV_ = version;
    diffuseLoopMin_ = loopMin >= 0.0f ? loopMin : (version >= 2 ? kDiffuseV2LoopMin : 0.25f);
    diffuse_ = amount < 0.0f ? -1.0f : (amount > 1.0f ? 1.0f : amount);
    if (diffuse_ < 0.0f) return;
    const float d = diffuse_;
    plate_.setDecayDiffusion(diffuseLoopAmount(0.70f, d, loopTop, diffuseLoopMin_),
                             diffuseLoopAmount(0.50f, d, loopTop - 0.1f, diffuseLoopMin_));
    // v2: the short chain at v1's top (0.7) for density, then the cloud chain for the bloom, mixed in together above 0.5.
    const bool v2 = version >= 2;
    diffuseExtraCoeff_ = v2 ? kDiffuseExtraTop : (d <= 0.5f ? 0.0f : kDiffuseExtraTop * (2.0f * d - 1.0f));
    cloudMix_ = v2 && d > 0.5f ? 2.0f * d - 1.0f : 0.0f;
    erWeight_ = v2 && d < 0.5f ? (1.0f - 2.0f * d) * erGain_ : 0.0f;
#if !defined(IV_NO_HEAP)
    size_t n = 0;
    for (int c = 0; c < 2; ++c)
        for (int k = 0; k < 4; ++k) {
            const float r = c ? voicing::kDiffuserRightScale : 1.0f;
            n += dsp::nextPow2(size_t(kDiffuseExtraSeconds[k] * r * sampleRate_) + 4);
            n += dsp::nextPow2(size_t(kCloudSeconds[k] * cloudScale_ * r * sampleRate_) + 4);
        }
    n += dsp::nextPow2(size_t(kErSeconds[5] * sampleRate_) + 8);
    diffuseMem_.assign(n, 0.0f);
    diffuseArena_.reset(diffuseMem_.data(), n);
    for (int c = 0; c < 2; ++c)
        for (int k = 0; k < 4; ++k) {
            const float r = c ? voicing::kDiffuserRightScale : 1.0f;
            diffuseExtra_[c].stage[k].init(diffuseArena_, uint32_t(kDiffuseExtraSeconds[k] * r * sampleRate_), diffuseExtraCoeff_);
            diffuseCloud_[c].stage[k].init(diffuseArena_, uint32_t(kCloudSeconds[k] * cloudScale_ * r * sampleRate_), kCloudCoeff);
        }
    erLine_.init(diffuseArena_, size_t(kErSeconds[5] * sampleRate_) + 4);
#endif
}

// v2's early echoes for one sample (renders/diffuse2): the input's mid into the line, Moorer's taps panned out.
void Engine::diffuseEarly(float l, float r, float& el, float& er)
{
    erLine_.write(0.5f * (l + r));
    el = er = 0.0f;
    for (int k = 0; k < 6; ++k) {
        const float v = kErGain[k] * erLine_.ago(uint32_t(kErSeconds[k] * sampleRate_));
        const float p = 0.5f * (kErPan[k] + 1.0f); // equal power
        el += v * std::sqrt(1.0f - p);
        er += v * std::sqrt(p);
    }
}
#endif // IV_DIFFUSE_PROTO

#if IV_COLD_DIFFUSE
// The cold build's DIFFUSE, once a chunk (applySpace; docs/research/diffuse-2026-12-02.md "Firmware test build"): WEAR's knob,
// glided by ERA's 60 ms smoother, sets every amount the prototype (IV_DIFFUSE_V=2) set once per render. Here: PLATE's decay
// diffusion, HALL's in-loop join (hallJoin_), and the two input-side mixes' ramps across the chunk; applySpace does the rest
// (the input diffusers' targets, glided 50 ms more; the FDNs' in-loop amounts, which glide in the tank; MOTION's depth).
// snap (reset): straight to the targets. Out of ITCM, in flash (a few hundred bytes once a chunk; ITCM is full).
IV_FLASH_OS void Engine::coldDiffuseControl(bool snap, int n, int attack)
{
    namespace df = voicing::diffuse;
    const float d = coldD_ = smoothed(ParamId::Era);
    plate_.setDecayDiffusion(diffuseLoopAmount(0.70f, d, df::kLoopTop, df::kLoopMin),
                             diffuseLoopAmount(0.50f, d, df::kLoopTop - 0.1f, df::kLoopMin));
    if (snap) hallJoin_ = d > 0.5f;
    else if (d >= df::kHallJoinAt) hallJoin_ = true;
    else if (d < df::kHallLeaveAt) hallJoin_ = false;
    // The mixes: the cloud's 2d - 1 above 0.5 (Clouds' dry against diffused), the echoes' 1 - 2d below. They share one block of
    // memory, so the one starting waits while the other still sounds (its ramp reaches 0 within this chunk; the next one starts).
    // The echoes' level 1 - (1 - e)^2, e = 1 - 2d (more of it held as the knob nears noon).
    const float e = d < 0.5f ? 1.0f - 2.0f * d : 0.0f, b = 1.0f - e; // b: 0 at DIFFUSE 0, 1 at noon
    float cloud = d > 0.5f ? 2.0f * d - 1.0f : 0.0f;
    float er = 1.0f - b * b;
    if (snap) {
        cloudMix_ = cloud;
        erWeight_ = er;
    } else {
        cloudMix_ = cloudTo_; // where the last chunk's ramp ended, exactly
        erWeight_ = erTo_;
        if (erWeight_ > 0.0f) cloud = 0.0f;
        if (cloudMix_ > 0.0f) er = 0.0f;
    }
    cloudTo_ = cloud;
    erTo_ = er;
    const float inv = 1.0f / float(n > 0 ? n : 1);
    cloudStep_ = (cloudTo_ - cloudMix_) * inv; // (snapped: 0)
    erStep_ = (erTo_ - erWeight_) * inv;
    // The one that stops forgets its memory (the other may write over it from now on); the echoes' allpasses are the short
    // chain's rings and their line the cloud's block, so either clears every view.
    const bool cloudRun = cloudMix_ > 0.0f || cloudTo_ > 0.0f, erRun = erWeight_ > 0.0f || erTo_ > 0.0f;
    if ((erRun_ && !erRun) || (cloudRun_ && !cloudRun)) coldClear(true);
    cloudRun_ = cloudRun;
    erRun_ = erRun;
    // The echo loop, once a chunk: its spacing from SIZE (held inside kEchoHysteresis of where it rests, so a knob's noise
    // never wobbles the repeats' pitch), blur, gain, damping and wet level from DIFFUSE.
    const float sr = sampleRate_;
#ifndef IV_FIXED_VOICINGS
    float apSum = 0.0f; // the diffuser's length (samples; setEchoSpacingPrototype may scale it)
    for (int k = 0; k < 4; ++k) apSum += float(echoAp_[k].length);
    const float spacing = echoSpacingS_ > 0.0f ? echoSpacingS_ // renders/diffuse4: fixed, over SIZE's
                                               : df::kEchoShortS * std::exp(df::kEchoSizeLn * smoothed(ParamId::Size));
    float fb0 = echoFb0_ >= 0.0f ? echoFb0_ : df::kEchoFbAt0, out0 = echoOut0_ >= 0.0f ? echoOut0_ : df::kEchoOutAt0;
#else
    constexpr float apSum = float(df::echoApSamples48()); // the diffuser's length at the module's 48 kHz (1,169 samples)
    const float spacing = df::kEchoShortS * std::exp(df::kEchoSizeLn * smoothed(ParamId::Size));
    float fb0 = df::kEchoFbAt0, out0 = df::kEchoOutAt0;
#endif
    // (held inside kEchoFadeBand: each move of the held spacing starts a crossfade, so a knob's noise must never move it;
    // e8f5253's glide held it inside kEchoHysteresis)
#ifndef IV_FIXED_VOICINGS
    const float hyst = echoGlide_ ? df::kEchoHysteresis : df::kEchoFadeBand;
#else
    constexpr float hyst = df::kEchoFadeBand;
#endif
    if (snap || std::fabs(spacing - echoSpacing_) > hyst * echoSpacing_) echoSpacing_ = spacing;
    { // ADR 0067's S1: under a gap of gTop, DIFFUSE 0's loop gain and wet eased toward a quieter pair (the comb a short loop
      // makes of a held note builds by 1 / (1 - gain)); from the held spacing, so a knob's noise can't move it
#ifndef IV_FIXED_VOICINGS
        const float gTop = fix_.shortGapS, sFb = fix_.shortFb, sOut = fix_.shortOut;
#else
        constexpr float gTop = df::kShortGapS, sFb = df::kShortFb, sOut = df::kShortOut;
#endif
        if (gTop > df::kEchoShortS && echoSpacing_ < gTop) {
            float u = (gTop - echoSpacing_) / (gTop - df::kEchoShortS);
            u = u > 1.0f ? 1.0f : u;
            u = u * u * (3.0f - 2.0f * u);
            if (sFb >= 0.0f) fb0 += u * (sFb - fb0);
            if (sOut >= 0.0f) out0 += u * (sOut - out0);
        }
    }
    // the line's least: the cubic read's 2 samples under the wobble's reach (SIZE's 25 ms leaves 30: the diffuser fits whole)
    const float target = std::fmin(echoMaxD_, std::fmax(2.0f + df::kEchoModSamples, echoSpacing_ * sr - apSum));
#ifndef IV_FIXED_VOICINGS
    echoTarget_ = target; // (the glide's; the crossfade needs it only here)
#endif
    float bm = b; // the melt's b: DIFFUSE's, or (ADR 0066's D, BLOOM) eased toward DIFFUSE 0's by a long DEPTH
    if (IV_DEPTH_HOLD) {
        // A long swell keeps the repeats clearer for longer: the blur, damping and loop gain move toward DIFFUSE 0's by
        // kDepthHold x DEPTH (DEPTH is the swell's length on a log scale, 0.12-4 s), so DIFFUSE still sets the melt and the
        // echoes' level (erWeight_, echoOut_ keep DIFFUSE's b). Glided over 0.1 s (an ONSET change mustn't step the loop),
        // from the ONSET switch itself (applySpace's attack, passed in: cheaper than reading the knob again).
        constexpr float kDepthHold = 0.6f;
        const float hold = attack == 1 ? kDepthHold * smoothed(ParamId::Time) : 0.0f;
        echoHold_ = snap ? hold : echoHold_ + blockK(0.1f, n) * (hold - echoHold_);
        bm = b * (1.0f - echoHold_);
    }
    const float g = df::kEchoApAt0 + bm * (df::kEchoApAt5 - df::kEchoApAt0);
    const float gs = df::kEchoSideAt0 + bm * (df::kEchoSideAt5 - df::kEchoSideAt0);
#pragma GCC unroll 1
    for (int k = 0; k < 6; ++k) echoAp_[k].coeff = k < 4 ? g : gs;
#ifndef IV_FIXED_VOICINGS
    const float fc = fix_.lp0 > 0.0f && fix_.lp5 > 0.0f ? fix_.lp0 * std::exp(std::log(fix_.lp5 / fix_.lp0) * bm) // T1
                                                        : df::kEchoLpAt0 * std::exp(df::kEchoLpLn * bm);
#else
    const float fc = df::kEchoLpAt0 * std::exp(df::kEchoLpLn * bm);
#endif
    echoLpK_ = 1.0f - std::exp(-6.2831853f * fc / sr);
    const float fb = fb0 + bm * (df::kEchoFbAt5 - fb0);
    echoOut_ = out0 + b * (df::kEchoOutAt5 - out0);
    if (snap) {
        echoDelay_ = echoNext_ = target; // (a crossfade still running then fades between two heads at the same gap)
#ifndef IV_FIXED_VOICINGS
        echoVel_ = 0.0f;
#endif
        echoFb_ = fb;
    } else if (echoXStep_ == 0.0f && target != echoDelay_
#ifndef IV_FIXED_VOICINGS
               && !echoGlide_
#endif
    ) {
        // SIZE moved the held gap and no crossfade runs: the second head jumps to the new gap and the read fades to it over
        // kEchoFadeS (coldEchoLoop); a turn that keeps going is followed fade by fade
        echoNext_ = target;
#ifndef IV_FIXED_VOICINGS
        echoXStep_ = echoFadeK_;
        ++echoFades_;
#else
        constexpr float fade = 1.0f / (df::kEchoFadeS * 48000.0f);
        echoXStep_ = fade;
#endif
    }
    echoFbStep_ = (fb - echoFb_) * inv;
}

#ifndef IV_FIXED_VOICINGS
float Engine::setEchoSpacingPrototype(float seconds)
{
    namespace df = voicing::diffuse;
    echoSpacingS_ = seconds > 0.0f ? seconds : 0.0f;
    float full = 0.0f;
    for (int k = 0; k < 4; ++k) full += float(uint32_t(df::kEchoApSeconds[k] * sampleRate_));
    const float room = echoSpacingS_ * sampleRate_ - (2.0f + df::kEchoModSamples); // what the diffuser may take
    const float scale = echoSpacingS_ > 0.0f && room < full ? (room > 4.0f ? room / full : 4.0f / full) : 1.0f;
    for (int k = 0; k < 4; ++k) {
        const uint32_t want = uint32_t(float(uint32_t(df::kEchoApSeconds[k] * sampleRate_)) * scale);
        echoAp_[k].length = want < 1 ? 1 : (want > echoAp_[k].mask - 1 ? echoAp_[k].mask - 1 : want);
    }
    return scale;
}
#endif

#ifndef IV_FIXED_VOICINGS
void Engine::setEchoMovePrototype(bool glide, float fadeS, int shape)
{
    echoGlide_ = glide;
    echoShape_ = shape == 1 || shape == 2 ? shape : 0;
    echoFadeS_ = fadeS > 0.0f ? fadeS : 0.0f;
    echoFadeK_ = 1.0f / ((echoFadeS_ > 0.0f ? echoFadeS_ : voicing::diffuse::kEchoFadeS) * sampleRate_);
    echoFades_ = 0;
}

void Engine::setRackFixPrototype(const RackFix& f)
{
    fix_ = f;
    airCoefficients();
    air_[0] = air_[1] = AirSide{};
}

void Engine::airCoefficients() // the desktop's T3 at its rate (the module's: coldAir's constants)
{
    airMode_ = fix_.air > 0.0f ? fix_.airMode : 0;
    airAmt_ = fix_.air;
    airKA_ = 1.0f - std::exp(-6.2831853f * fix_.airHz / sampleRate_);
    airKB_ = 1.0f - std::exp(-6.2831853f * fix_.airHz2 / sampleRate_);
}
#endif

// Forget what the cold chains hold (lazily: DelayLine::clear), both sides' short and cloud chains, and with echoes the echo
// loop's line, its allpasses (the short chain's rings, through views of their own) and its filters.
IV_FLASH_OS void Engine::coldClear(bool echoes)
{
    for (auto& side : coldAp_)
        for (auto& a : side) a.clear();
    if (!echoes) return;
    erLine_.clear();
    for (auto& a : echoAp_) a.clear();
    echoLp_ = echoHp_ = 0.0f;
}

// Version 3, per sample: the loop's return (the line, read with a slow wobble), through the diffuser and the damping, fed back
// with the predelayed input's mid (shut with the tank's input: a freeze, a flip); the return into the tank and, through the
// decorrelators, kept in erL_ / erR_ for the wet (not shut: what is in the loop rings out).
IV_NOINLINE IV_SIZE_OPT void Engine::coldEchoLoop(float& pl, float& pr, float dryL, float dryR, int i)
{
    namespace df = voicing::diffuse;
    erWeight_ += erStep_;
    echoFb_ += echoFbStep_;
#ifndef IV_FIXED_VOICINGS
    if (echoGlide_) { // e8f5253's glide (the page's A): the read slides to the new gap, bending the repeats' pitch
        const float vt = std::fmin(df::kEchoMaxRate, std::fmax(-df::kEchoMaxRate, (echoTarget_ - echoDelay_) * echoFollowK_));
        echoVel_ += echoVelK_ * (vt - echoVel_);
        echoDelay_ += echoVel_;
    }
#endif
    echoLfo_ += echoLfoInc_;
    if (echoLfo_ >= 1.0f) echoLfo_ -= 1.0f;
    const float p = echoLfo_ < 0.5f ? echoLfo_ : echoLfo_ - 0.5f;
    const float s = (echoLfo_ < 0.5f ? 8.0f : -8.0f) * p * (1.0f - 2.0f * p); // a parabolic sine
    // the head playing, and in a SIZE move's crossfade the head at the new gap too (one read in a loop: flash)
    const bool fading = echoXStep_ > 0.0f;
    float r[2];
    int heads = 1 + int(fading);
#if defined(__GNUC__) && !defined(__clang__)
    __asm__("" : "+r"(heads)); // (opaque to GCC, so it keeps the one loop rather than two inlined reads: flash)
#endif
#pragma GCC unroll 1
    for (int h = 0; h < heads; ++h) r[h] = erLine_.readCubic((h ? echoNext_ : echoDelay_) + df::kEchoModSamples * s);
    float v = r[0];
    if (fading) { // the head at the new gap fades in as the old one fades out (no pitch)
        const float v2 = r[1];
        echoX_ += echoXStep_;
        const float x = echoX_ < 1.0f ? echoX_ : 1.0f;
        if (x == 1.0f) { // done (this sample is the new head's, the law's ends exact): it plays alone from here, and the next
            echoDelay_ = echoNext_; // move may start the next fade
            echoX_ = echoXStep_ = 0.0f;
        }
#ifndef IV_FIXED_VOICINGS
        if (echoShape_ == 1) // equal power (measures: a small move's two heads are correlated, so it bumps ~+3 dB)
            v = std::cos(1.5707963f * x) * v + std::sin(1.5707963f * x) * v2;
        else if (echoShape_ == 2) // linear (measures: a big move's two heads aren't, so it dips ~3 dB mid-fade)
            v += x * (v2 - v);
        else
#endif
            // between the two: linear plus kEchoFadeMid x (1 - x) of both heads, 0.6 each mid-fade (-1.4 dB on unrelated
            // heads, +1.6 dB on matching ones); the loop's gain x 1.2 at most (0.9 at DIFFUSE 0): no build-up
            v += x * (v2 - v) + df::kEchoFadeMid * x * (1.0f - x) * (v + v2);
    }
#pragma GCC unroll 1
    for (int k = 0; k < 4; ++k) v = coldAllpass(echoAp_[k], v);
    echoLp_ += echoLpK_ * (v - echoLp_);
    echoHp_ += echoHpK_ * (echoLp_ - echoHp_);
    const float o = echoLp_ - echoHp_;
    // The loop's input and its tank copy dip with an ONSET change (the swell's dip; 1 - 0, exactly 1, otherwise): the route
    // moves at their silent point (applySpace). Undipped, the copy stepped into SHIMMER's recorder (x34 a steady tone's step).
    const float og = 1.0f - onsetDip_;
    erLine_.write(og * tankIn_ * 0.5f * (dryL + dryR) + echoFb_ * o);
    float w[2];
#pragma GCC unroll 1
    for (int c = 0; c < 2; ++c) w[c] = erWeight_ * coldAllpass(echoAp_[4 + c], o);
    erL_[i] = w[0];
    erR_[i] = w[1];
#ifndef IV_FIXED_VOICINGS
    const float t = og * (fix_.tank >= 0.0f ? fix_.tank : df::kEchoTank); // renders/diffusio_fixes S2
#else
    const float t = og * df::kEchoTank;
#endif
    pl += t * w[0];
    pr += t * w[1];
}

// ADR 0067's T3, once a chunk on the wet (the tank, its twin and the echoes, before the make-up and MOTION's tape): an exciter,
// Aphex's chain (DiffuseVoicing.h kAir*): the side chain above kAirHz full-wave rectified (its even harmonics, as loud as the
// top is: no drive to set), the harmonics above kAirHz2 (two one-poles: none of the rectifier's DC or lows) added x kAir.
// Then the wet's make-up (eraMakeup_). The two sides side by side (two independent chains for the M7's in-order pipeline),
// their states held in registers through the chunk.
namespace {
struct AirStep {
    float kA, kB, amt;
    IV_INLINE float operator()(float x, float& lp, float& y1, float& y2) const
    {
        lp += kA * (x - lp);
        const float g = std::fabs(x - lp); // the side chain (the wet above kAirHz), full-wave: its even harmonics (2f, 4f ..)
        y1 += kB * (g - y1);
        const float a1 = g - y1;
        y2 += kB * (a1 - y2);
        return x + amt * (a1 - y2); // only the new harmonics above kAirHz2
    }
};
} // namespace

IV_NOINLINE void Engine::coldAir(int n)
{
    namespace df = voicing::diffuse;
    const float m = eraMakeup_;
#ifdef IV_FIXED_VOICINGS // the module's 48 kHz, folded when built (GCC's constant maths)
    constexpr AirStep air{1.0f - __builtin_expf(-6.2831853f * df::kAirHz / 48000.0f),
                          1.0f - __builtin_expf(-6.2831853f * df::kAirHz2 / 48000.0f), df::kAir};
#else
    const AirStep air{airKA_, airKB_, airAmt_};
    if (airMode_ != 1) { // setRackFixPrototype: no air (5d0c072's), or a one-pole high shelf (measured, not picked)
        for (int c = 0; c < 2; ++c) {
            float* w = c ? wetR_ : wetL_;
            for (int i = 0; i < n; ++i) {
                float y = w[i];
                if (airMode_ == 2) {
                    air_[c].lp += airKA_ * (y - air_[c].lp);
                    y = y + airAmt_ * (y - air_[c].lp);
                }
                w[i] = y * m;
            }
        }
        return;
    }
#endif
    float lpL = air_[0].lp, y1L = air_[0].y1, y2L = air_[0].y2;
    float lpR = air_[1].lp, y1R = air_[1].y1, y2R = air_[1].y2;
    for (int i = 0; i < n; ++i) {
        const float l = air(wetL_[i], lpL, y1L, y2L), r = air(wetR_[i], lpR, y1R, y2R);
        wetL_[i] = l * m;
        wetR_[i] = r * m;
    }
    air_[0] = {lpL, y1L, y2L};
    air_[1] = {lpR, y1R, y2R};
}

// Per sample, out of line (ITCM is full: one compact copy, its loops not unrolled), the two sides side by side.
// The short chain, then the cloud chain, mixed in by the cloud's ramp.
IV_NOINLINE void Engine::coldCloud(float& pl, float& pr)
{
    cloudMix_ += cloudStep_;
    float l = pl, r = pr;
#pragma GCC unroll 1
    for (int k = 0; k < 8; ++k) {
        l = coldAp_[0][k].process(l);
        r = coldAp_[1][k].process(r);
    }
    pl += cloudMix_ * (l - pl);
    pr += cloudMix_ * (r - pr);
}

// prepare()'s part (once; in flash, out of ITCM): the short chain in fast_ (DTCM); the cloud's rings, each after a pad, or the
// echoes' line, in one block of d2_ (D2 SRAM: they never run together). The prototype's lengths, to the sample.
IV_FLASH_OS bool Engine::coldDiffusePrepare(float sampleRate)
{
    namespace df = voicing::diffuse;
    bool ok = true;
#ifdef IV_FIXED_VOICINGS
    (void)sampleRate; // the module runs at 48 kHz: the block's length a constant (its 256 B of code out of ITCM)
    constexpr size_t blockN = df::blockFloats(48000.0f, voicing::kDiffuserRightScale);
#else
    const size_t blockN = df::blockFloats(sampleRate, voicing::kDiffuserRightScale);
#endif
    float* const block = d2_.take(blockN);
    dsp::Arena a;
    a.reset(block, block ? blockN : 0);
    ok &= erLine_.init(a, df::erLineSamples(sampleRate));
    a.reset(block, block ? blockN : 0);
    // Each side: the short chain in fast_ (DTCM), then the cloud's rings in the block, each after a pad (the same order and
    // lengths as the test build's two chains: the same memory, to the float).
#ifdef IV_FIXED_VOICINGS
    // the lengths at the module's 48 kHz, worked out when built (the same float expression: the same samples; flash)
    struct Lens {
        uint16_t n[2][8];
    };
    static constexpr Lens kLen = [] {
        Lens l{};
        for (int c = 0; c < 2; ++c)
            for (int k = 0; k < 8; ++k)
                l.n[c][k] = uint16_t(uint32_t((k >= 4 ? df::kCloudSeconds[k - 4] : df::kExtraSeconds[k])
                                              * (c ? voicing::kDiffuserRightScale : 1.0f) * 48000.0f));
        return l;
    }();
#endif
#pragma GCC unroll 1
    for (int c = 0; c < 2; ++c) {
#ifndef IV_FIXED_VOICINGS
        const float r = c ? voicing::kDiffuserRightScale : 1.0f;
#endif
#pragma GCC unroll 1
        for (int k = 0; k < 8; ++k) {
            const bool cloud = k >= 4;
            if (cloud) a.take(df::kRingPadFloats);
            dsp::Arena& at = cloud ? a : fast_;
#ifdef IV_FIXED_VOICINGS
            ok &= coldAp_[c][k].init(at, kLen.n[c][k], cloud ? df::kCloudCoeff : df::kExtraCoeff);
#else
            ok &= coldAp_[c][k].init(at, uint32_t((cloud ? df::kCloudSeconds[k - 4] : df::kExtraSeconds[k]) * r * sampleRate),
                                     cloud ? df::kCloudCoeff : df::kExtraCoeff);
#endif
        }
    }
    cloudRun_ = erRun_ = false;
    // The echo loop's allpasses read and write the short chain's rings (a copy of each line: the same memory), each a ring
    // long enough for it (left 128 / 128 / 512 / 512 floats, right 128 / 256 / 512 / 512).
    {
        static constexpr uint8_t kRing[6] = {2, 8 + 2, 8 + 1, 0, 3, 8 + 3}; // side x 8 + stage
#pragma GCC unroll 1
        for (int k = 0; k < 6; ++k) {
            dsp::ColdAllpass& a = echoAp_[k];
            a = coldAp_[kRing[k] >> 3][kRing[k] & 7]; // (checked above)
#ifdef IV_FIXED_VOICINGS
            static constexpr uint16_t kApLen[6] = {uint16_t(df::kEchoApSeconds[0] * 48000.0f), uint16_t(df::kEchoApSeconds[1] * 48000.0f),
                                                   uint16_t(df::kEchoApSeconds[2] * 48000.0f), uint16_t(df::kEchoApSeconds[3] * 48000.0f),
                                                   uint16_t(df::kEchoApSeconds[4] * 48000.0f), uint16_t(df::kEchoApSeconds[5] * 48000.0f)};
            a.length = kApLen[k]; // (the module's 48 kHz, worked out when built: flash)
#else
            a.length = uint32_t(df::kEchoApSeconds[k] * sampleRate); // each under its ring's length less 4, at any rate
#endif
        }
#if defined(IV_FIXED_VOICINGS) && defined(__GNUC__) && !defined(__clang__)
        // the module's 48 kHz: folded when built (GCC's constant maths), no expf calls here; the line's mask as init() sets it
        constexpr float maxD = float(df::pow2(df::erLineSamples(48000.0f) + 4) - 1) - 4.0f - df::kEchoModSamples - 2.0f;
        constexpr float hp = 1.0f - __builtin_expf(-6.2831853f * df::kEchoHpHz / 48000.0f);
        constexpr float lfo = df::kEchoModHz / 48000.0f;
        echoMaxD_ = maxD;
        echoHpK_ = hp;
        echoLfoInc_ = lfo;
#else
        echoMaxD_ = float(erLine_.mask) - 4.0f - df::kEchoModSamples - 2.0f;
        echoLfoInc_ = df::kEchoModHz / sampleRate;
#ifndef IV_FIXED_VOICINGS
        echoVelK_ = 1.0f - std::exp(-1.0f / (df::kEchoVelS * sampleRate)); // e8f5253's glide (setEchoMovePrototype)
        echoFollowK_ = 1.0f / (df::kEchoFollowS * sampleRate);
        echoFadeK_ = 1.0f / ((echoFadeS_ > 0.0f ? echoFadeS_ : df::kEchoFadeS) * sampleRate);
#endif
        echoHpK_ = 1.0f - std::exp(-6.2831853f * df::kEchoHpHz / sampleRate);
#endif
        echoLfo_ = 0.0f; // (the filters: reset()'s coldClear)
        echoLift_ = 1.0f; // the wet's lift as prepared (wetLiftNow_'s start)
#ifndef IV_FIXED_VOICINGS
        airCoefficients(); // T3 at this rate
#endif
    }
    return ok;
}
#endif

#ifndef IV_FIXED_VOICINGS
// PROTOTYPE (setDiffuserIndependent): lengths of their own for the right side, each shorter
// than the 1.071x copy the buffers were sized for, mutually prime in samples at 48 kHz.
void Engine::setDiffuserIndependent(bool on)
{
    constexpr float kRight[4] = {0.004937f, 0.003437f, 0.013208f, 0.008687f};
    for (int k = 0; k < 4; ++k) {
        const float s = on ? kRight[k] : voicing::kDiffuserSeconds[k] * voicing::kDiffuserRightScale;
        diffuser_[1].stage[k].length = uint32_t(s * sampleRate_);
        twinDiffuser_[1].stage[k].length = uint32_t(s * sampleRate_);
    }
}
#endif

// TIME's pre-delay crossfade (ADR 0025), only while one runs: the old delay fading out (gains stepped
// by a rotation). Out of line, so the per-sample input loop stays as before (flash).
IV_NOINLINE IV_SIZE_OPT void Engine::predelayCrossfade(float l, float r, float& pl, float& pr)
{
    const float d = std::fmax(pdOld_, 2.0f);
    const float ol = pdOld_ > 0.0f ? predelay_[0].readCubic(d) : l, orr = pdOld_ > 0.0f ? predelay_[1].readCubic(d) : r;
    pl = pdOldG_ * ol + pdNewG_ * pl;
    pr = pdOldG_ * orr + pdNewG_ * pr;
    const float o = pdOldG_;
    pdOldG_ = o * pdRotC_ - pdNewG_ * pdRotS_;
    pdNewG_ = pdNewG_ * pdRotC_ + o * pdRotS_;
    if (--pdXfLeft_ == 0) {
        pdOldG_ = 0.0f;
        pdNewG_ = 1.0f;
    }
}

IV_SIZE_OPT void Engine::controlTick(int n) // once per block: built for size (flash)
{
    // The PLATE's first input allpass wanders (Mutable Instruments' Clouds and Beads; owner's pick
    // on renders/diffuser_motion, v1.0.16), so repeated hits don't enter the tank identically.
    // Its depth glides in and out with SPACE, so a flip never jumps the read.
    const float motionTarget = activeSpace_ == 0 ? voicing::kDiffuserMotionSeconds * sampleRate_ : 0.0f;
    diffMotionNow_ += blockK(0.1f, n) * (motionTarget - diffMotionNow_);
    if (diffMotionNow_ > 1e-3f || motionTarget > 0.0f) {
        diffMotionPhase_ += voicing::kDiffuserMotionHz * float(n) / sampleRate_;
        if (diffMotionPhase_ >= 1.0f) diffMotionPhase_ -= 1.0f;
        float depth = diffMotionNow_;
        if (depth > 8.0f) depth = 8.0f; // the buffers' spare room (nextPow2 of the 1.071x lengths)
        const float m = depth * std::sin(6.2831853f * diffMotionPhase_);
        diffuser_[0].stage[0].mod = m;
        diffuser_[1].stage[0].mod = -m;
    } else {
        diffuser_[0].stage[0].mod = diffuser_[1].stage[0].mod = 0.0f; // still: the plain read
    }
    // Smooth every knob toward its value (ParamSpec tiers, ADR 0012). Each knob's coefficient for a chunk of n, kept for
    // the two lengths the module alternates (CPU save 2: 12 std::exp a block, the same every block).
    if (n != smoothN_[0] && n != smoothN_[1]) {
        smoothN_[smoothNext_] = n;
        for (const auto& p : kParams) smoothK_[smoothNext_][static_cast<size_t>(p.id)] = chunkCoeff(p.smoothingMs, sampleRate_, n);
        smoothNext_ ^= 1;
    }
    const float* smoothK = smoothK_[n == smoothN_[0] ? 0 : 1];
    // DECAY's smoother reads the knob on DECAY's scale (map::decayScale, ADR 0048); values_ goes back to the knob after
    // it, so Engine::param is the knob. The profile build reads no knobs: its DECAYs are on the scale already.
#if !defined(IV_MODE_PROFILE)
    float& decayValue = values_[static_cast<size_t>(ParamId::Decay)];
    const float decayKnob = decayValue;
    decayValue = map::decayScale(decayKnob);
#endif
    for (const auto& p : kParams) {
        const size_t i = static_cast<size_t>(p.id);
        if (p.kind == ParamKind::Switch3 || p.smoothing == Smoothing::Slewed) smooth_[i] = values_[i];
        else {
            smooth_[i] += smoothK[i] * (values_[i] - smooth_[i]);
            if (std::fabs(values_[i] - smooth_[i]) < 1e-5f) smooth_[i] = values_[i]; // land exactly (MIX 0 = bit-exact dry)
        }
    }
#if !defined(IV_MODE_PROFILE)
    decayValue = decayKnob;
#endif

    // Freeze glides (ADR 0009): colour out over 0.2 s, back over 1 s.
    const float dt = float(n) / sampleRate_;
    freezeMix_ = gesture_.frozen() ? approach(freezeMix_, 1.0f, dt / voicing::kFreezeColourSeconds)
                                   : approach(freezeMix_, 0.0f, dt / voicing::kUnfreezeSeconds);
    // A still pad's ceiling: its own level once settled (kPadSettleSeconds
    // after the freeze), so it can't creep up afterwards.
    if (gesture_.frozen() && !gesture_.painting() && !padCaptured_ && freezeMix_ >= 1.0f && tankIn_ <= 0.0f
        && clock_ - frozeAt_ > uint64_t(uint32_t(voicing::kPadSettleSeconds * sampleRate_))) {
        // Judged on the 8 s level, which averages a MASSIVE pad's early swings; unless that's still
        // well above the pad's level now (50 ms), as when a fast-dying tail (a short DECAY) was frozen:
        // the slower levels still remember the tail before the freeze (it can fall 130 dB in a second),
        // and the makeup swelled the pad up towards it for minutes, 25-55 dB, even a finished tail from
        // -260 dBFS (soak audit). Then the 8 s level starts over from now (the hold judges on it).
        // Above the 1.5 s level too, so a pad whose level swings (a 50 ms dip) isn't misjudged.
        const float nowDb = activeSpace_ == 0 ? plate_.fastLevelDb() : fdn_.fastLevelDb();
        if (tankSlowLevelDb() > std::fmax(nowDb, tankLevelDb()) + 3.0f) {
            fdn_.resyncHoldLevelToFast();
            lowFdn_.resyncHoldLevelToFast();
            plate_.resyncHoldLevelToFast();
        }
        padFloorDb_ = tankSlowLevelDb() + voicing::kPadCeilingDb;
        padCaptured_ = true;
    }
    // An infinite tail holds where it settled once the input goes quiet: the big tank's own input,
    // after the swell, so a long BLOOM (which feeds the tank for seconds after the input stops)
    // isn't judged while it's still rising (soak audit: its ceiling was taken too low and the tail
    // was pulled 5-6 dB under it).
    const float tankInDb = dsp::powerDb(tankInPower_); // (once for both of its uses: flash)
    const float decayW = map::governorWeight(smoothed(ParamId::Decay));
    const bool tankQuiet = tankInDb <= voicing::kQuietDbfs;
    if (!tankQuiet) {
        quietSince_ = clock_;
        tailCaptured_ = false;
    } else if (decayW >= 1.0f && clock_ - quietSince_ > uint64_t(uint32_t(voicing::kQuietSeconds * sampleRate_))) {
        // Ratchets down with the tail while it settles, then stays put (the
        // hold makeup brings a sagging tail back up to it).
        // Endless has already held (holdMix_) by kQuietSeconds: judged on the 8 s level, which still remembers the
        // playing, the make-up pulled it back up 5-9 dB (soak). Hold it where it is, as a freeze.
        if (!tailCaptured_) {
            fdn_.resyncHoldLevelToFast();
            lowFdn_.resyncHoldLevelToFast();
            plate_.resyncHoldLevelToFast();
        }
        const float c = tankSlowLevelDb() + voicing::kPadCeilingDb;
        // (Each time through 32 bits: a float to uint64_t pulled in libgcc's __aeabi_f2ulz, 72 B of flash.)
        const bool settling = clock_ - quietSince_ < uint64_t(uint32_t((voicing::kQuietSeconds + voicing::kTailSettleSeconds) * sampleRate_));
        if (!tailCaptured_ || (settling && c < tailCeilingDb_)) tailCeilingDb_ = c;
        tailCaptured_ = true;
    }
    if (decayW < 1.0f) tailCaptured_ = false;
    // Endless holds once the input has gone quiet (at any DECAY: the crossover's weight scales it in applySpace);
    // new playing lets go at once.
    // Quiet here is relative: the tank's input kEndlessQuietBelowDb under the tail, for kEndlessQuietSeconds, so a long
    // BLOOM still feeding the tank faintly (seconds over -70 dBFS) doesn't leave the tail fading 20 dB first (soak).
    if (!tankQuiet && tankInDb > tankLevelDb() - voicing::kEndlessQuietBelowDb) endlessPlayedAt_ = clock_;
    holdMix_ = clock_ - endlessPlayedAt_ > uint64_t(uint32_t(voicing::kEndlessQuietSeconds * sampleRate_))
             ? approach(holdMix_, 1.0f, dt / voicing::kEndlessHoldSeconds) : 0.0f;
    // The finite top's floor lets go as soon as the input is quiet (kEndlessFloorSeconds): held on until the hold, it
    // pulled a fed PLATE tail down 8 dB in the second after the playing stopped.
    holdFloor_ = endlessPlayedAt_ != clock_ ? approach(holdFloor_, 1.0f, dt / voicing::kEndlessFloorSeconds) : 0.0f;

    // Paint (ADR 0010): builds over ~3 s while held, lets go over 0.2 s.
    paint_ = gesture_.painting() ? paint_ + (1.0f - paint_) * (1.0f - std::exp(-dt / (voicing::kPaintSeconds / 3.0f)))
                                 : approach(paint_, 0.0f, dt / voicing::kPaintReleaseSeconds);
    // Painting adds less and less as the pad nears its ceiling, so the pad's own layers stay on top
    // (owner: once painted "it becomes dominant"; the slow ceiling let a pad grow 7 dB).
    // Only while painting: at the release the pad's ceiling is lifted (PaintStop), and the room jumped
    // to full while the paint was still letting go, a burst of the twin into the pad (soak audit).
    if (gesture_.painting()) paintRoom_ = clamp01((padFloorDb_ - tankLevelDb()) / voicing::kPaintFadeDb);

    // SPACE change (ADR 0013, 0054): the input dips out and back while the tail carries on: PLATE <-> HALL/CANYON a 3 s morph between
    // two tanks, HALL <-> CANYON the one tank reshaped over 1.5 s (morphFlip, morphAdvance). Not while frozen: the pad waits for the unfreeze.
    int space = normalisedToSwitch(smoothed(ParamId::Space));
    const float flipChunk = float(n) / (voicing::kSpaceFlipSeconds * sampleRate_);
    // Finish, then go (owner, 9 Nov 2026): while a morph or a reshape runs the switch isn't read. When it ends, a switch
    // that differs from the space now playing starts a normal new change; one that's there already does nothing. (A
    // second change on top of a running one overloaded the module: docs/research/m3-morph-s2-lap.log.)
    if (morphOld_ >= 0 || placeOn_) space = activeSpace_;
    // The flip waits for SIZE (ADR 0058): nor while the tank in use crossfades its SIZE (or waits
    // for the knob's rest to), up to kFlipWaitsSizeCapSeconds from the switch. Only before a flip starts: inside its fade-out
    // a switch back where it was cancels the flip, so the wait must not read as one (applySpace holds SIZE there instead).
    if (flipPhase_ == 0 && space != activeSpace_ && !gesture_.frozen() && freezeMix_ == 0.0f && tankSizeBusy()
        && fwsWait_ < kFlipWaitsSizeCapSeconds) {
        fwsWait_ += float(n) / sampleRate_;
        space = activeSpace_;
    } else if (flipPhase_ == 0 && space == activeSpace_) fwsWait_ = 0.0f;
    // A freeze during a morph keeps the sound you hear: the tank that holds the most of it becomes the pad. The other goes
    // in 0.3 s (holding both frozen would be two big tanks and the twin). If that's the old tank, the change waits for the unfreeze.
    if (gesture_.frozen() && morphOld_ >= 0 && !morphFreezeSeen_) {
        morphFreezeSeen_ = true;
        const float oldDb = tankFastDb(morphOld_) + 20.0f * std::log10(morphGOld_ + 1e-9f);
        const float newDb = tankFastDb(activeSpace_ == 0 ? 0 : 1) + 20.0f * std::log10(morphGNew_ + 1e-9f);
        morphFast_ = true;
        if (oldDb > newDb) morphHoldOld();
    }
    if (!gesture_.frozen()) morphFreezeSeen_ = false;
    const bool flipHeld = gesture_.frozen();
    if (flipPhase_ == 0 && space != activeSpace_ && !gesture_.frozen() && freezeMix_ == 0.0f) flipPhase_ = 1;
    if (flipPhase_ == 1) {
        flipStep_ = -flipChunk / float(n);
        if (flipHeld || space == activeSpace_) {
            // A freeze inside the fade-out keeps the old space: it fades back in as the pad, and the
            // flip waits for the unfreeze like any other (soak audit: the tank used to restart under
            // the freeze, so the pad came out silent).
            // So does a switch that's back where it was before the fade bottoms out (v1.0.63, review 2
            // A6): a brushed or bouncing SPACE switch only dips the wet; the tail, an endless pad too,
            // carries on. It used to restart the tank in the same space, losing the whole tail.
            flipPhase_ = 2;
        } else if (flipGain_ <= 0.0f) {
            prof::mark(prof::kControl);
            morphFlip(space, n);
            flipPhase_ = 2;
            prof::mark(prof::kFlip);
        }
    }
    if (flipPhase_ == 2) {
        flipStep_ = flipChunk / float(n);
        if (flipGain_ >= 1.0f) {
            flipPhase_ = 0;
            flipStep_ = 0.0f;
        }
    }
    if (flipPhase_ == 0) flipStep_ = 0.0f;

    morphAdvance(n);
    applySpace(false, n);
    if (onsetStep_ < 0.0f) swell_.control(n); // dipping out for an ONSET change (applySpace), its taps and smear stay put
    twinSwell_.control(n);
    // TIME's pre-delay by crossfade (v1.0.34, ADR 0025; owner's pick C on renders/knob_moves): it jumps
    // and the old delay fades out over kSizeCrossfadeSeconds, equal power, instead of sliding, which swept
    // the input by up to an octave ("a large wash of noise"; a held note's energy away from its pitch -24
    // dB steady, -1 dB while TIME moved). Once TIME has rested kSizeRestSeconds: back to back, each flick
    // jumped the reverb's input back and forth in time, a stutter. (Sliding, it was capped at half a
    // sample per sample after the soak audit: a jump in its target swept it across in one block.)
    pdRest_ = std::fabs(predelayTarget_ - pdLastTarget_) > 0.5f ? 0.0f : pdRest_ + float(n) / sampleRate_;
    pdLastTarget_ = predelayTarget_;
    if (pdXfLeft_ <= 0 && pdRest_ >= voicing::kSizeRestSeconds && std::fabs(predelayTarget_ - predelayNow_) > 0.5f) {
        pdOld_ = predelayNow_;
        predelayNow_ = predelayTarget_;
        pdXfLeft_ = int(voicing::kSizeCrossfadeSeconds * sampleRate_);
        const float step = 1.5707963f / float(pdXfLeft_);
        pdRotC_ = std::cos(step);
        pdRotS_ = std::sin(step);
        pdOldG_ = 1.0f;
        pdNewG_ = 0.0f;
    }

    const auto g = map::mixGains(smoothed(ParamId::Mix));
    dryStep_ = (g.dry - dryNow_) / float(n);
    wetStep_ = (g.wet - wetNow_) / float(n);
}

#ifndef IV_FIXED_VOICINGS
void Engine::poisonTankForTests(int tank)
{
    if (tank == 2) plate_.poisonForTests();
    else (tank == 1 ? lowFdn_ : fdn_).poisonForTests();
}
#endif

IV_LEAN_PROCESS void Engine::process(const float* inL, const float* inR, float* outL, float* outR, int numSamples)
{
    if (!ready_) {
        for (int i = 0; i < numSamples; ++i) {
            outL[i] = inL[i];
            outR[i] = inR[i];
        }
        edgeCount_ = 0;
        return;
    }
    const float attackStep = 1.0f / (voicing::kAttackFadeSeconds * sampleRate_);
    for (int start = 0; start < numSamples; start += kChunk) {
        const int n = (numSamples - start) < kChunk ? (numSamples - start) : kChunk;
        handleEdges(start, start + n);
        controlTick(n);
        limiter_.control(); // the leveler's gain for this chunk
        prof::mark(prof::kControl);
        // The twin's input side runs only while there is a twin (overnight review, 26 Oct 2026). The bits
        // are the same: without a twin its input is shut (twinIn_ 0: only a freeze opens it, and that
        // starts a twin), a freeze clears its diffusers and swell before it starts one (onGesture), and
        // their output is read only while it runs.
        const bool twinRuns = twinActive_;

        if (inputPower_ > 1e-7f) trackBrightness(inL + start, inR + start, n); // above the quiet level (kQuietDbfs, -70 dB)

        // Input side: predelay, diffusion; the swell feeds the big tank; the
        // twin hears the input through its own diffusers.
        for (int i = 0; i < n; ++i) {
            flipGain_ = clamp01(flipGain_ + flipStep_);
            tankIn_ = tankIn_ < tankInTarget_ ? std::fmin(tankInTarget_, tankIn_ + tankInStep_)
                                              : std::fmax(tankInTarget_, tankIn_ - tankInStep_);
            // The wet's input without its DC (v1.0.58): at endless DECAY the loop's gain at DC is 1, so it built up.
            const float l = inputDc(0, inL[start + i]), r = inputDc(1, inR[start + i]);
            inputPower_ += 0.002f * (0.5f * (l * l + r * r) - inputPower_); // ~10 ms follower
#if IV_COLD_DIFFUSE
            // Echoes first (ADR 0066, B; NATURAL): the echo loop hears the input itself (faded with a flip, as the predelayed
            // input is), so the repeats start at once at SIZE's gap; their tank copy joins the input in the predelay, so the
            // reverb (of the dry and of every repeat) arrives DEPTH later than each: the echoes play alone for DEPTH, then the
            // reverb catches them. Their wet copy (erL_ / erR_) is heard as ever. BLOOM and SHIMMER: the loop below, as before.
            const bool echoFirst = echoFirst_;
            float lw = l, rw = r; // what the predelay holds
            if (echoFirst) coldEchoLoop(lw, rw, flipGain_ * l, flipGain_ * r, i); // lw = l + its tank copy
#else
            const float lw = l, rw = r;
#endif
            predelay_[0].write(lw);
            predelay_[1].write(rw);
            float pl = lw, pr = rw;
            if (predelayNow_ >= 2.0f) {
                pl = predelay_[0].readCubic(predelayNow_);
                pr = predelay_[1].readCubic(predelayNow_);
            } else if (predelayNow_ > 0.0f) { // under 2 samples (the cubic's least): between the input and that
                const float t = 0.5f * predelayNow_;
                pl += t * (predelay_[0].readCubic(2.0f) - pl);
                pr += t * (predelay_[1].readCubic(2.0f) - pr);
            }
            if (pdXfLeft_ > 0) predelayCrossfade(lw, rw, pl, pr);
            pl *= flipGain_; // a SPACE flip fades the input side too (the predelay jumps at its silent point)
            pr *= flipGain_;
#if IV_DIFFUSE_PROTO
            diffuseInL_ = pl; // renders/diffuse2: the early echoes read the input before any diffusion
            diffuseInR_ = pr;
#elif IV_COLD_DIFFUSE
            const float dryL = pl, dryR = pr; // the early echoes read the input before any diffusion
#endif
            pl = diffuser_[0].process(pl);
            pr = diffuser_[1].process(pr);
#if IV_COLD_DIFFUSE
            // DIFFUSE (the cold build; the prototype's v2, the same operations in the same order): above 0.5 the short chain then
            // the cloud chain mixed in; below it Moorer's echoes of the predelayed input, into the tank and (below) the wet.
            if (cloudRun_) coldCloud(pl, pr);
            if (erRun_ && !echoFirst) coldEchoLoop(pl, pr, dryL, dryR, i); // version 3, the melting echoes (B: above, in NATURAL)
#endif
#if IV_DIFFUSE_PROTO
            if (diffuse_ >= 0.0f && diffuseV_ < 2) { // renders/diffuse: the second chain (coefficient 0 up to DIFFUSE 0.5: a plain ~17 ms delay)
                pl = diffuseExtra_[0].process(pl);
                pr = diffuseExtra_[1].process(pr);
            }
            if (diffuseV_ >= 2) { // renders/diffuse2
                if (cloudMix_ > 0.0f) { // the cloud chain mixed in (bypassed up to DIFFUSE 0.5)
                    pl += cloudMix_ * (diffuseCloud_[0].process(diffuseExtra_[0].process(pl)) - pl);
                    pr += cloudMix_ * (diffuseCloud_[1].process(diffuseExtra_[1].process(pr)) - pr);
                }
                erL_[i] = erR_[i] = 0.0f;
                if (erWeight_ > 0.0f) { // the early echoes of the predelayed input, into the tank and (below) the wet
                    float el, er;
                    diffuseEarly(diffuseInL_, diffuseInR_, el, er);
                    erL_[i] = erWeight_ * el;
                    erR_[i] = erWeight_ * er;
                    pl += kErTank * erL_[i];
                    pr += kErTank * erR_[i];
                }
            }
#endif
            prof::mark(prof::kInput);
            // SHIMMER: the diffused input, an octave up, joins it into the tank (recording while ONSET is on
            // SHIMMER since v1.0.81, below; always until then). Its recording fades with a SPACE flip as the
            // tank's input does: the predelay jumps at the flip's silent point, and recorded unfaded
            // that edge came back through the heads into the new space as a click (x7 the steady
            // sound's sharpest step, MASSIVE to PLATE; REVERSE's line had the same, soak finding 6).
            shimmerMix_ = approach(shimmerMix_, shimmerTarget_, attackStep);
            {
                float sl = pl, sr = pr; // faded with a SPACE flip (above)
                // v1.0.81 (the Fable review's CPU saving): outside SHIMMER, once its send has faded out, the recorder
                // rests (eight biquads and two ring writes a sample, ~1.1-1.4 % of the module in NATURAL and BLOOM). The
                // same bits in every steady state; flipping into SHIMMER, the octave builds from that moment (its first
                // ~0.8 s), under the send's 50 ms fade-in. The recording fades in over the same 50 ms after a rest, as it
                // does with a SPACE flip: started at full, each head stepped in from silence as the ring filled past it
                // (a 1 ms frame +2.7 dB over the always-recording build's, CANYON keys).
                if (!shimmerArmed_ && shimmerMix_ <= 0.0f) {
                    sl = sr = 0.0f;
                    shimmerResting_ = true;
                } else {
                    if (shimmerResting_) {
                        shimmer_.restart();
                        shimmerRec_ = 0.0f;
                    }
                    shimmerResting_ = false;
                    if (shimmerRec_ < 1.0f) {
                        shimmerRec_ = std::fmin(1.0f, shimmerRec_ + attackStep);
                        sl *= shimmerRec_;
                        sr *= shimmerRec_;
                    }
                    shimmer_.process(sl, sr, shimmerMix_ > 0.0f);
                }
                const float send = shimmerMix_ * voicing::kShimmerSend * shimmerAmount_;
                pl += send * sl;
                pr += send * sr;
            }
            prof::mark(prof::kShimmer);
            // The twin hears the input itself, through its own diffusion: no predelay; in MASSIVE, its own swell.
            twinIn_ = clamp01(twinIn_ + twinInStep_);
            if (twinRuns) { // no twin, nothing to hear: a freeze clears them before it starts (onGesture)
                twinInL_[i] = twinDiffuser_[0].process(twinIn_ * l);
                twinInR_[i] = twinDiffuser_[1].process(twinIn_ * r);
            }
            // MASSIVE's twin swells as its tank does, so what you play over a frozen MASSIVE
            // arrives as a wash, not two distinct repeats first (owner, 22 Oct 2026).
            twinL_[i] = twinR_[i] = 0.0f;
            prof::mark(prof::kTwin);
            onsetDip_ = clamp01(onsetDip_ + onsetStep_);
            const float og = 1.0f - onsetDip_;
            bufL_[i] = og * pl; // the swell's input; it runs over the whole chunk below
            bufR_[i] = og * pr;
            morphInL_[i] = bufL_[i]; // what the old tank hears (it has no swell of its own)
            morphInR_[i] = bufR_[i];
            chunkGain_[i] = tankIn_ * flipGain_ * og;
            wetL_[i] = wetR_[i] = 0.0f;
            prof::mark(prof::kInput);
        }
        // Its swell too: after a MASSIVE freeze its attack stayed set, and with no twin it read 24 taps
        // a sample from a ring of silence until power-off (overnight review, 26 Oct 2026).
        if (twinRuns && activeSpace_ == 0) twinSwell_.processBlock(twinInL_, twinInR_, n); // PLATE's twin (the room has no swell)
        prof::mark(prof::kTwin);
        swell_.processBlock(bufL_, bufR_, n);
        prof::mark(prof::kSwell);
        for (int i = 0; i < n; ++i) {
            float pl = bufL_[i], pr = bufR_[i];
#if !IV_COLD_DIFFUSE // (the cold build: no hiss or crackle)
            if (hissGain_ > 0.0f || crackleChance_ > 0.0f) {
                // ERA's noise into the tank: soft (3 kHz) hiss, sparse crackle.
                for (int c = 0; c < 2; ++c) {
                    noiseSeed_ = noiseSeed_ * 1664525u + 1013904223u;
                    const float w = float(int32_t(noiseSeed_)) * (1.0f / 2147483648.0f);
                    hissLp_[c] += 0.33f * (w - hissLp_[c]);
                }
                pl += hissGain_ * 2.0f * hissLp_[0];
                pr += hissGain_ * 2.0f * hissLp_[1];
                noiseSeed_ = noiseSeed_ * 1664525u + 1013904223u;
                if (float(noiseSeed_ >> 8) * (1.0f / 16777216.0f) < crackleChance_) {
                    const float a = crackleGain_ * (0.3f + 0.7f * float((noiseSeed_ >> 4) & 0xFFu) / 255.0f);
                    pl += (noiseSeed_ & 1u) ? a : -a;
                    pr += (noiseSeed_ & 2u) ? a : -a;
                }
            }
#endif
            const float g = chunkGain_[i];
            bufL_[i] = g * pl;
            bufR_[i] = g * pr;
            if (morphOld_ >= 0) {
                if (swellOnset_ == 1) { // BLOOM: every SPACE swells, so the old tank hears it too
                    morphInL_[i] = bufL_[i];
                    morphInR_[i] = bufR_[i];
                } else {
                    morphInL_[i] *= g;
                    morphInR_[i] *= g;
                }
            }
            tankInPower_ += 0.002f * (0.5f * (bufL_[i] * bufL_[i] + bufR_[i] * bufR_[i]) - tankInPower_);
            prof::mark(prof::kInput);
        }

        // The twin first, so painting can send it into the pad.
        if (twinActive_) {
            if (activeSpace_ == 0) twinPlate_.process(twinInL_, twinInR_, twinL_, twinR_, n);
            else twinHalf_.process(room_, twinInL_, twinInR_, twinL_, twinR_, n);
            if (ufsStep_ != 0.0f) ufsRamp(n); // the room making way (applySpace), or back up after a new freeze
            // The twin stops on its 50 ms level (v1.0.37; overnight review, lit-plate 6): ~15-24 s sooner
            // after an unfreeze than on its 1.5 s level, which kept a silent second tank running.
            float lvl = twinPlate_.fastLevelDb();
#ifndef IV_FIXED_VOICINGS
            if (!twinStopFast_) lvl = twinPlate_.levelDb(); // setTwinStopFast(false)
#endif
            if (activeSpace_ != 0) { // the room's own 50 ms power, under -100 dB: no log a block, the step once per block size
                if (n != roomStepN_) {
                    roomStepN_ = n;
                    roomStep_ = blockK(0.05f, n);
                }
                float p = 0.0f;
                for (int i = 0; i < n; ++i) p += 0.5f * (twinL_[i] * twinL_[i] + twinR_[i] * twinR_[i]);
                roomLevel_ += roomStep_ * (p / float(n) - roomLevel_);
                lvl = roomLevel_ + 1e-30f < 1e-10f ? -200.0f : 0.0f;
            }
            if (!gesture_.frozen() && twinIn_ == 0.0f && lvl < -100.0f) twinActive_ = false;
            // Painting (holding) copies a little of the twin into the pad: what you played becomes a layer of it.
            const float pg = paint_ * paintRoom_ * voicing::kPaintLevel;
            if (pg > 0.0f)
                for (int i = 0; i < n; ++i) {
                    bufL_[i] += pg * twinL_[i];
                    bufR_[i] += pg * twinR_[i];
                }
        } else if (!room_.cleared()) {
            room_.clearSome(kRoomClearSlice); // resting: its rings zeroed a slice a chunk (TwinRoom::reset)
        }

        prof::mark(prof::kTwin);
        if (activeSpace_ == 0) plate_.process(bufL_, bufR_, wetL_, wetR_, n);
#ifndef IV_FIXED_VOICINGS
        else if (!lowTank_) tankHalf_.process(fdn_, bufL_, bufR_, wetL_, wetR_, n); // the test hook's one tank (desktop only)
#endif
        else processTwoTanks(n);
        if (morphOld_ >= 0) morphRunOld(n);
        prof::mark(prof::kTank);

        transport_.control(n, transportAmt_, transportOn_); // MOTION's tape transport (returns at once when out)
        const bool transportLive = !transport_.idle();
        float wetSum = 0.0f; // the tanks' health (below)
#if IV_COLD_DIFFUSE
        // Version 3: the echoes ride the wet's lift (below) but not its jump at a SPACE change's handover (morphFlip's snap; the
        // tanks have their own gains for it, and the old echoes were shut there): echoLift_ follows it over ~40 ms instead.
        float echoK = 1.0f;
#if !defined(IV_MODE_PROFILE)
        if (erRun_) {
            echoLift_ += 0.0005f * float(n) * (wetLiftNow_ - echoLift_);
            echoK = echoLift_ / wetLiftNow_;
        } else {
            echoLift_ = wetLiftNow_;
        }
#endif
#endif
        for (int i = 0; i < n; ++i) {
            // DECAY's level make-up (v1.0.28) on the forward wet and the twin, a ~40 ms glide.
            decayGainNow_ += 0.0005f * (decayGain_ - decayGainNow_);
            // The twin fades with a SPACE flip too (it stops at the flip's silent point).
#ifndef IV_FIXED_VOICINGS
            const float keepTank = layerSolo_ ? 0.0f : 1.0f; // setLayerSoloPrototype: the frozen pad (the tank) out of the wet
            const float fl = keepTank * decayGainNow_ * wetL_[i], fr = keepTank * decayGainNow_ * wetR_[i];
#else
            const float fl = decayGainNow_ * wetL_[i], fr = decayGainNow_ * wetR_[i];
#endif
#ifndef IV_FIXED_VOICINGS
            const float twinK = voicing::kTwinLevel * (activeSpace_ != 0 ? twinGain_ * roomTrim_ : 1.0f); // setTwinGainPrototype (1: exact)
#else
            const float twinK = voicing::kTwinLevel * (activeSpace_ != 0 ? roomTrim_ : 1.0f); // the room's trim (v1.0.47)
#endif
            const float tl = decayGainNow_ * twinK * twinL_[i];
            const float tr = decayGainNow_ * twinK * twinR_[i];
            // A SPACE change: the input side dips as ever (its jumps stay unheard), the tank's sound doesn't; a twin still fading does.
            float wl = fl + tl * flipGain_;
            float wr = fr + tr * flipGain_;
#if IV_DIFFUSE_PROTO
            if (erWeight_ > 0.0f) { // renders/diffuse2: the early echoes heard, shut with the tank's input (a freeze, a flip)
                wl += kErOut * chunkGain_[i] * erL_[i];
                wr += kErOut * chunkGain_[i] * erR_[i];
            }
#elif IV_COLD_DIFFUSE
#ifndef IV_FIXED_VOICINGS
            if (echoSolo_) wl = wr = 0.0f; // version 3's measures: the echo loop alone
#endif
            if (erRun_) { // the echoes heard (not shut by a freeze or a flip: what is in the loop rings out)
                const float k = echoOut_ * echoK;
                wl += k * erL_[i];
                wr += k * erR_[i];
            }
            // (the air and then the make-up: coldAir, over the chunk, below)
#endif
#if !IV_COLD_DIFFUSE
            wl *= eraMakeup_;
            wr *= eraMakeup_;
#endif
            wetL_[i] = wl;
            wetR_[i] = wr;
            wetSum += wl + wr;
            prof::mark(prof::kOutput);
        }
        // The tanks' health, once a chunk, on the wet before anything downstream with a memory hears it (v1.0.77, ADR 0053, issue 2;
        // Pure Data's filters check their state once a block the same way). A NaN or Inf in any sample stays in the sum, so one
        // test on its exponent catches it. Failed: the Engine restarts where it stands (reset(): every tank and filter a NaN could
        // have reached, keeping the knobs), this chunk's wet is dropped, and the reverb builds again from silence with the next sound.
        {
            uint32_t sumBits;
            std::memcpy(&sumBits, &wetSum, sizeof sumBits);
            if ((sumBits << 1) >= 0xFF000000u) { // exponent all ones: NaN or Inf
                reset();
                std::memset(wetL_, 0, sizeof wetL_ + sizeof wetR_); // (adjacent members: one call)
#ifndef IV_FIXED_VOICINGS
                ++tankRestarts_;
#endif
            }
        }
#if IV_COLD_DIFFUSE
        coldAir(n); // ADR 0067's T3, then the make-up (after the health test: a NaN never reaches the air's filters)
#endif
        // MOTION's tape transport (dsp/Transport.h) over the chunk.
        if (transportLive) transport_.processBlock(wetL_, wetR_, n);
        else transport_.writeBlock(wetL_, wetR_, n);
        prof::mark(prof::kOutput);
        // ERA's wear (dsp/EraTexture.h) over the chunk, between the two halves of the output loop (CPU save 2): the
        // same operations on each sample in the same order.
        if (texOn_) texture_.processBlock(wetL_, wetR_, n);
        prof::mark(prof::kEraWear);
        for (int i = 0; i < n; ++i) {
#if !defined(IV_MODE_PROFILE)
            wetLiftNow_ += 0.0005f * (wetLift_ - wetLiftNow_);
            float wl = wetLiftNow_ * wetL_[i], wr = wetLiftNow_ * wetR_[i];
#else
            float wl = wetL_[i], wr = wetR_[i];
#endif
            wl = subHp_[0].hp(wl); // the sub-rumble's 20 Hz high-pass (v1.0.83, ADR 0061)
            wr = subHp_[1].hp(wr);
            tilt_.process(wl, wr);
#ifndef IV_FIXED_VOICINGS
            if (!toneBellOff_)
#endif
                toneBell_.process(wl, wr); // TONE's resonant tilt (v1.0.44)
            limiter_.process(wl, wr); // the slow leveler, then the look-ahead limiter (v1.0.83, ADR 0061)
            dryNow_ += dryStep_;
            wetNow_ += wetStep_;
            outL[start + i] = dryNow_ * inL[start + i] + wetNow_ * wl;
            outR[start + i] = dryNow_ * inR[start + i] + wetNow_ * wr;
            prof::mark(prof::kOutput);
        }
        clock_ += uint64_t(n);
    }
    // Edges beyond this block's length (a host's bad offset) apply next block.
    for (int i = 0; i < edgeCount_; ++i) edges_[i].offset -= numSamples;
}

// Still lows: split the tank's input (Butterworth), the highs through fdn_, the lows
// decimated through lowFdn_ (anti-aliased by the crossover's lowpass and a 2 kHz one), then linearly
// interpolated back up and through the 2 kHz lowpass again (anti-image).
void Engine::processTwoTanks(int n)
{
    auto bq = [](const float* c, float* z, float v) {
        const float y = c[0] * v + z[0];
        z[0] = c[1] * v - c[3] * y + z[1];
        z[1] = c[2] * v - c[4] * y;
        return y;
    };
    // The coefficients and states in locals for the chunk (overnight review, 26 Oct 2026): the stores
    // through bufL_ / wetL_ could alias the members, so every sample reloaded all of them. The same
    // sums in the same order (the same bits); the phase's % 4 as & 3 (it is never negative).
    static_assert((kLowDecimate & (kLowDecimate - 1)) == 0, "the phase wraps with & (lowDecimate_ - 1): a power of two (the desktop prototype's 8 too)");
    const int phase0 = lowPhase_;
    int k = 0;
    float cL[5], cA[5], cH[5], z[2][3][2];
    for (int j = 0; j < 5; ++j) {
        cL[j] = xoL_[j];
        cA[j] = aaL_[j];
        cH[j] = xoH_[j];
    }
    for (int c = 0; c < 2; ++c)
        for (int f = 0; f < 3; ++f) {
            z[c][f][0] = xoZ_[c][f][0];
            z[c][f][1] = xoZ_[c][f][1];
        }
    int ph = phase0;
    for (int i = 0; i < n; ++i) {
        float* buf[2] = {bufL_, bufR_};
        for (int c = 0; c < 2; ++c) {
            const float x = buf[c][i];
            const float lo = bq(cA, z[c][1], bq(cL, z[c][0], x));
            buf[c][i] = bq(cH, z[c][2], x);
            if (ph == 0) (c ? lowInR_ : lowInL_)[k] = -lo; // in step with the main tank across the split (v1.0.71, ADR 0047; see prepare)
        }
        if (ph == 0) ++k;
        ph = (ph + 1) & (lowDecimate_ - 1); // 4 or 8: a power of two
    }
    for (int c = 0; c < 2; ++c)
        for (int f = 0; f < 3; ++f) {
            xoZ_[c][f][0] = z[c][f][0];
            xoZ_[c][f][1] = z[c][f][1];
        }
    tankHalf_.process(fdn_, bufL_, bufR_, wetL_, wetR_, n);
    for (int j = 0; j < k; ++j) lowOutL_[j] = lowOutR_[j] = 0.0f;
    if (k > 0) lowFdn_.process(lowInL_, lowInR_, lowOutL_, lowOutR_, k);
    int j = 0;
    double power = 0.0;
    float zo[2][2] = {{xoZ_[0][4][0], xoZ_[0][4][1]}, {xoZ_[1][4][0], xoZ_[1][4][1]}};
    float prev[2] = {lowPrev_[0], lowPrev_[1]}, cur[2] = {lowCur_[0], lowCur_[1]};
    // HALL's lows narrowed (v1.0.76, ADR 0052): each side keeps kHallLowsWidth of the left-right difference, so a low note
    // can't lean far to one side. In this read, as a loop of its own overflowed the profile build. CANYON's keep
    // kCanyonLowsWidth since v1.0.81 (1 and 0 until then).
    const float own = lowsOwnNow_; // applySpace's: HALL's, CANYON's, or the morph's ramp between them
    const float other = 1.0f - own;
    ph = phase0;
    for (int i = 0; i < n; ++i) {
        if (ph == 0) {
            prev[0] = cur[0]; prev[1] = cur[1];
            cur[0] = own * lowOutL_[j] + other * lowOutR_[j];
            cur[1] = own * lowOutR_[j] + other * lowOutL_[j];
            ++j;
        }
        const float t = float(ph) / float(lowDecimate_);
        float* wet[2] = {wetL_, wetR_};
        for (int c = 0; c < 2; ++c) {
            const float up = prev[c] + t * (cur[c] - prev[c]);
            const float y = bq(cA, zo[c], up); // anti-image (linear interpolation's own sinc² helps)
            wet[c][i] += y;
            power += 0.5 * double(y) * y;
        }
        ph = (ph + 1) & (lowDecimate_ - 1);
    }
    lowPhase_ = ph;
    lowPrev_[0] = prev[0]; lowPrev_[1] = prev[1];
    lowCur_[0] = cur[0]; lowCur_[1] = cur[1];
    for (int c = 0; c < 2; ++c) {
        xoZ_[c][4][0] = zo[c][0];
        xoZ_[c][4][1] = zo[c][1];
    }
    fdn_.setExternalPower(float(power / double(n)));
}

// ---- The SPACE morph (ADR 0054) ------------------------------------------------------------------------------------

#ifndef IV_FIXED_VOICINGS
void Engine::morphNote(int kind, int from, int to)
{
    if (morphLog_.count >= int(sizeof morphLog_.events / sizeof morphLog_.events[0])) return;
    morphLog_.events[morphLog_.count++] = {double(clock_) / double(sampleRate_), kind, from, to};
}
#endif


IV_SIZE_OPT float Engine::placeRamp(int id, float target)
{
    if (!placeOn_) return placeNow_[id] = target;
    return placeNow_[id] = placeStart_[id] + placeS_ * (target - placeStart_[id]);
}

IV_MORPH_COLD void Engine::morphStopTwin()
{
    twinActive_ = false;
    twinIn_ = twinInStep_ = 0.0f;
    room_.reset();
    roomLevel_ = 0.0f;
    twinSized_ = false;
    resetHalf(twinHalf_);
    twinPlate_.reset();
    twinSwell_.reset();
    for (auto& d : twinDiffuser_) d.clear();
}

// The flip's silent point (the input has dipped out; the wet hasn't). Which tank holds what decides what happens to it.
IV_MORPH_COLD void Engine::morphFlip(int to, int n)
{
    // Nothing else is running here: a change waits for the last to end.
    const int from = activeSpace_;
    morphLightWait_ = 2;
    const float keepGain = decayGainNow_;
    IV_IF_LIFT(const float keepLift = wetLiftNow_;)
    activeSpace_ = to;
    if (from != 0 && to != 0) {
        for (int k = 0; k < kPlaceCount; ++k) placeStart_[k] = placeNow_[k];
        placeOn_ = true;
        placeT_ = placeS_ = 0.0f;
        placeSeconds_ = 1.5f;
        fdn_.setXfSpread(true);
        lowFdn_.setXfSpread(true);
        earlyW_ = from == 2 ? 1.0f : 0.0f;
        fdn_.beginEarlyMorph();
        lowFdn_.beginEarlyMorph();
        fdn_.setEarlyMorph(earlyW_);
        lowFdn_.setEarlyMorph(earlyW_);
        morphKeepTank_ = true;
        applySpace(true, n, false);
        morphKeepTank_ = false;
        decayGainNow_ = keepGain;
        IV_IF_LIFT(wetLiftNow_ = keepLift;)
        IV_MORPH_NOTE(3, from, to);
    }
    else {
        // A fresh start for the new tank only; the old one keeps everything it has, its early taps and shelf too.
        if (to != 0) setEarlyTapsForSpace();
        morphOldSize_ = fwsSize_; // the SIZE its lengths are on (applySpace: the last before the fade-out), before the snap moves it
        applySpace(true, n, false);
        if (to != 0) {
            fdn_.reset();
            resetHalf(tankHalf_);
            lowFdn_.reset();
        } else {
            plate_.reset();
        }
        morphOldDecayGain_ = keepGain;
        IV_IF_LIFT(morphOldLift_ = keepLift;)
        morphOld_ = from == 0 ? 0 : 1;
        morphOldSpace_ = from;
        morphX_ = 0.0f;
        morphGOld_ = morphGOldWas_ = 1.0f;
        morphGNew_ = morphGNewWas_ = 0.0f;
        IV_MORPH_NOTE(1, from, to);
    }
    swell_.reset();
    morphStopTwin();
    for (auto& d : diffuser_) d.clear();
#if IV_DIFFUSE_PROTO
    for (auto& d : diffuseExtra_) d.clear();
    for (auto& d : diffuseCloud_) d.clear();
    erLine_.clear();
#elif IV_COLD_DIFFUSE
    coldClear(false); // (the echo loop rings on through the change: its input was shut)
#endif
}

// A freeze early in a morph, the old tank holding most of the sound: it goes back to being the tank in use, under the freeze (its
// input is closing), with no second handover. The change waits for the unfreeze. The two tanks only trade roles and gains, so the
// old tank's sound carries straight on; the new one, with only a whisper in it, stops here unless it's already audible.
IV_MORPH_COLD void Engine::morphHoldOld()
{
    const int from = activeSpace_;
    const float keepGain = decayGainNow_;
    IV_IF_LIFT(const float keepLift = wetLiftNow_;)
    activeSpace_ = morphOldSpace_;
    decayGainNow_ = decayGain_ = morphOldDecayGain_; // this tank's own, held while it rang out
    IV_IF_LIFT(wetLiftNow_ = wetLift_ = morphOldLift_;)
    morphOldDecayGain_ = keepGain;
    IV_IF_LIFT(morphOldLift_ = keepLift;)
    // The pad keeps the lengths this tank has: the flip's snap gave SIZE's memory (sizeHeld_, and so the freeze's heldSize_) the
    // knob as it was then, its noise too, for the new tank. Taken here, that noise was a SIZE move: a frozen CANYON crossfaded
    // all its lines for ~1.7 s (HALL ~0.35 s), on into the unfreeze, and the change waited for it (the module's worst ATFLIP
    // line, CANYON -> PLATE, FREEZE +100 ms, 98.4 %: docs/research/m3-v1081-atflip-lap.log; test_flip_freeze_size).
    heldSize_ = ffSize_ = sizeHeld_ = morphOldSize_;
    morphOld_ = from == 0 ? 0 : 1;
    morphOldSpace_ = from;
    const float o = morphGOld_;
    morphGOld_ = morphGNew_;
    morphGNew_ = o;
    morphX_ = 1.0f - morphX_;
    if (from != 0) std::memset(xoZ_, 0, sizeof xoZ_); // the FDN path's crossover: left holding music, it would feed the next change's new tank
    IV_MORPH_NOTE(2, from, activeSpace_); // (the twin the freeze just started serves either space)
    if (morphGOld_ < kMorphDropGain) {
        IV_MORPH_NOTE(4, morphOldSpace_, activeSpace_);
        morphOld_ = -1;
        morphFast_ = false;
        startTwin(); // waiting since the press
    }
}

IV_MORPH_COLD void Engine::morphAdvance(int n)
{
    const float dt = float(n) / sampleRate_;
    if (placeOn_) {
        placeT_ += dt / placeSeconds_;
        placeS_ = placeT_ >= 1.0f ? 1.0f : 0.5f - 0.5f * std::cos(map::kPi * placeT_);
        const float earlyTo = activeSpace_ == 2 ? 1.0f : 0.0f;
        earlyW_ = approach(earlyW_, earlyTo, dt / placeSeconds_);
        fdn_.setEarlyMorph(earlyW_);
        lowFdn_.setEarlyMorph(earlyW_);
        // The lines' last fades end it, or twice its length if SIZE keeps them busy (under a CV they never rest, and the next
        // SPACE change waits for this): whatever SIZE still has to do goes on at SIZE's own crossfade.
        if (placeT_ >= 1.0f && earlyW_ == earlyTo && ((fdn_.xfIdle() && lowFdn_.xfIdle()) || placeT_ >= 2.0f)) {
            fdn_.endEarlyMorph(activeSpace_ == 2 ? voicing::kMassiveEarlyTaps : voicing::kHallEarlyTaps);
            lowFdn_.endEarlyMorph(activeSpace_ == 2 ? voicing::kMassiveEarlyTaps : voicing::kHallEarlyTaps);
            fdn_.setLossShelfHz(activeSpace_ == 2 ? voicing::kLossShelfHz : voicing::kHallLossShelfHz);
            fdn_.setXfSpread(false);
            lowFdn_.setXfSpread(false);
            placeOn_ = false;
            IV_MORPH_NOTE(5, activeSpace_, activeSpace_);
            if (gesture_.frozen()) startTwin(); // a freeze during the reshape: its twin starts now (a no-op if it's running)
        }
    }
    // Only while a change into CANYON runs with SHIMMER on (the owner's pick C, renders/morph_last_98): half the shimmer's heads rest.
    // Not in the handover's block, the module's heaviest (m3-morph-peak-hunt.log): two control ticks, 48 samples on the module (its
    // 32 + 16), so the whole of that 1 ms block runs the plain loop whichever of the two chunks the flip is in.
    shimmer_.setLighter(activeSpace_ == 2 && (morphOld_ >= 0 || placeOn_) && shimmerTarget_ > 0.0f && morphLightWait_ == 0);
    if (morphLightWait_ != 0) --morphLightWait_;
    if (morphOld_ < 0) return;
    morphGOldWas_ = morphGOld_;
    morphGNewWas_ = morphGNew_;
    // Equal power, on a raised cosine.
    morphX_ = std::fmin(1.0f, morphX_ + dt / (morphFast_ ? 0.3f : 3.0f));
    const float xo = 0.5f - 0.5f * std::cos(map::kPi * morphX_);
    morphGOld_ = std::cos(0.5f * map::kPi * xo);
    morphGNew_ = std::sin(0.5f * map::kPi * xo);
    if (morphX_ >= 1.0f) morphGOld_ = 0.0f, morphGNew_ = 1.0f;
}

// Trades the Engine's tank buffers with the old tank's: its input (morphInL_ / R_) and its output (ol, orr).
IV_MORPH_COLD void Engine::morphLend(float* ol, float* orr)
{
    float* const a[4] = {bufL_, bufR_, wetL_, wetR_};
    float* const b[4] = {morphInL_, morphInR_, ol, orr};
    for (int k = 0; k < 4; ++k)
        for (int i = 0; i < kChunk; ++i) {
            const float t = a[k][i];
            a[k][i] = b[k][i];
            b[k][i] = t;
        }
}

// The old tank over this chunk, on its own held settings, under its own fade.
void Engine::morphRunOld(int n)
{
    float ol[kChunk] = {}, orr[kChunk] = {};
    const bool hears = !morphFast_;
    if (!hears) { // (the swell's input is over for this chunk: this is only what the old tank hears)
        std::memset(morphInL_, 0, sizeof morphInL_);
        std::memset(morphInR_, 0, sizeof morphInR_);
    }
    if (morphOld_ == 0) {
        plate_.process(morphInL_, morphInR_, ol, orr, n);
    } else {
        // The two FDNs' one path reads bufL_ and adds to wetL_: lent to the old tank for this call.
        morphLend(ol, orr);
        const int keepSpace = activeSpace_;
        activeSpace_ = morphOldSpace_;
#ifndef IV_FIXED_VOICINGS
        if (!lowTank_) tankHalf_.process(fdn_, bufL_, bufR_, wetL_, wetR_, n); else // the test hook's one tank
#endif
        processTwoTanks(n);
        activeSpace_ = keepSpace;
        morphLend(ol, orr);
    }
    // Its make-ups are its own (they're one per SPACE and the wet path's are the new space's now).
    const float base = decayGainNow_ IV_IF_LIFT(* wetLiftNow_);
    const float ratio = base > 1e-6f ? (morphOldDecayGain_ IV_IF_LIFT(* morphOldLift_)) / base : 0.0f;
    for (int i = 0; i < n; ++i) {
        const float t = float(i + 1) / float(n);
        const float go = ratio * (morphGOldWas_ + t * (morphGOld_ - morphGOldWas_));
        const float gn = morphGNewWas_ + t * (morphGNew_ - morphGNewWas_);
        wetL_[i] = gn * wetL_[i] + go * ol[i];
        wetR_[i] = gn * wetR_[i] + go * orr[i];
    }
    if (morphGOld_ <= 0.0f && morphGOldWas_ <= 0.0f) {
        IV_MORPH_NOTE(4, morphOldSpace_, activeSpace_);
        morphOld_ = -1;
        morphFast_ = false;
        morphGNew_ = morphGNewWas_ = 1.0f;
        if (gesture_.frozen()) startTwin(); // a freeze during the morph: its twin starts now
    }
}

} // namespace iv
