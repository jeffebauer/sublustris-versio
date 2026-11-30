#pragma once
// Numbers for the big tanks (SPEC §4.2–4.5). Starting guesses unless a
// milestone has confirmed them by ear; each says where it came from.

namespace iv::voicing {

// ---- FDN (Hall and Massive, SPEC §4.3) -------------------------------------
constexpr int kFdnLines = 8; // 16 is a stretch goal, decided at M3

// Line lengths relative to the mean, spread like Supermassive's Warp at a
// middle setting; rounded to primes at prepare() so no two lines share a
// factor (SPEC §2.3 rule 1).
constexpr float kFdnRatios[kFdnLines] = {0.60f, 0.69f, 0.79f, 0.90f, 1.01f, 1.13f, 1.27f, 1.41f};

// The longest a line may get (Massive's 2 s mean × the longest ratio, plus
// modulation room). Sets the FDN's memory: kFdnLines × this, in SDRAM.
constexpr float kFdnMaxLineSeconds = 2.05f * 1.41f + 0.01f + 0.07f; // + DRIFT's room (EraVoicing.h kDriftMaxSeconds)

// Hall's mean line delay across SIZE (SPEC §3: 40 → 180 ms, exponential).
constexpr float kHallMeanMinMs = 35.0f;  // owner's pick on renders/small_hall (v1.0.17): 20 ms built up "slightly metallic" resonances (was 40, then 20)
constexpr float kHallMeanMaxMs = 260.0f;
// A small HALL's finite tails are shorter (× this at SIZE fully CCW, × 1 at
// CW): a small room can't ring for 16 s, and a long, sparse small-room tail
// let pitched notes build into a buzz (owner, M1 vibes). Infinite stays
// infinite. (start)
constexpr float kHallSmallT60Scale = 0.49f; // v1.0.17: the small end the owner picked (old knob 0.22) had 0.49

// HALL's in-loop diffusion (the audit's F1/F2; owner's pick on renders/small_hall, v1.0.17): two
// allpasses per line at this × kInLoopCoeff, their lengths scaled with the mean line (MASSIVE's at
// 0.2 s and up), so a small room gains modes without sounding bigger.
constexpr float kHallInLoopDiffusion = 0.5f;
constexpr float kHallInLoopUntilSize = 0.5f; // the main tank's; fades to 0 by SIZE noon (the owner heard it at the small end)
// HALL's low tank (v1.0.76, ADR 0052, the owner's pick D on renders/hall_lows; the owner on the rack: "a resonant build up
// in the left channel, but not the right"). It's unmodulated, so its narrow resonances each lean left or right by chance:
// its output keeps this much of the left-right difference, its in-loop diffusion stays this high at every SIZE so fewer
// notes ring out, and it sits +3.3 dB up, which holds the lows' level. CANYON shares the tank (below).
constexpr float kHallLowsWidth = 0.30f;
constexpr float kHallLowsInLoopDiffusion = 0.60f;
constexpr float kHallLowsOutputTrim = 1.46218f; // +3.3 dB
// CANYON's lows (v1.0.81, ADR 0052's amendment, the owner's pick B on renders/fable_review cards 7-8, mono included):
// below 300 Hz its left and right were unrelated, so single bass notes leaned 4-5 dB to a side and the mono sum lost
// 2-4 dB. Its low tank keeps half its left-right difference (HALL's keeps 0.30), +2.0 dB to hold the stereo level;
// its own diffusion is as it was.
constexpr float kCanyonLowsWidth = 0.5f;
constexpr float kCanyonLowsOutputTrim = 1.25892541f; // +2.0 dB
// CANYON's whole wet (v1.0.81, ADR 0049's amendment, the owner's pick C on all 25 cards of renders/canyon_level): its tail
// played 3.0-3.7 dB over PLATE's and HALL's at finite DECAYs (every ONSET and SIZE) and 0.7-1.0 dB at endless, about
// 1.9 dB over the 6 Nov wet-loudness pick. Half way to PLATE/HALL: -1.7 dB on finite tails, -0.45 dB at endless, on
// DECAY's make-up (after the loop: the governor and the endless hold never see it). Linear gains, crossed on the floor
// governor's weight (map::floorWeight, from DECAY 0.70): within 0.02 dB of the crossing in dB, and no libm on the module.
constexpr float kCanyonWetTrim = 0.82224268f;      // -1.70 dB, finite tails
constexpr float kCanyonWetTrimEndless = 0.949511f; // -0.45 dB, endless

// HALL's first answer (renders/hall_front, 29 Nov 2026: the owner's E on 7 of 8 cards, F on the long, fully wet lead, and
// "ease back on long tails"; v1.0.84, ADR 0062, docs/research/hall-front-2026-11-29.md). HALL's two early taps a line are
// all equal and sit in the lines' first half, and the tank's input goes straight to the output, each side the other
// side's, the left kHallFrontSpreadSeconds[0] after the dry, the right [1] (Fdn::setFront), at kHallFrontGain (E) up to
// DECAY kHallFrontEaseFrom, easing (a smoothstep on DECAY's scale) to kHallFrontGainLong (F) by kHallFrontEaseTo, and back to E
// across the crossover to endless (DECAY's own crossover weight; the endless pad card picked E).
constexpr float kHallFrontSpreadSeconds[2] = {0.0043f, 0.0119f};
constexpr float kHallFrontGain     = 4.0f;
constexpr float kHallFrontGainLong = 2.0f;
constexpr float kHallFrontEaseFrom = 0.5813f; // DECAY's scale (map::decayScale) at the knob's 0.60, 1 o'clock
constexpr float kHallFrontEaseTo   = 0.6917f; // at 0.75, 2 o'clock: the long, fully wet lead's card
// map::hallFrontTrim: the wet down by (kHallFrontTrimDepth + kHallFrontTrimDepthSize x SIZE) at DECAY fully CCW (-5.1 dB at
// SIZE fully CCW, -5.9 at noon, -6.8 fully CW), easing (a smoothstep on DECAY's scale) to none at kHallFrontTrimTo (the
// knob's 0.81). Fitted to v1.0.83's loudness (BS.1770) over 6 sources x 7 SIZEs x 8 DECAYs, fully wet (renders/hall_front_ease).
constexpr float kHallFrontTrimDepth     = 0.44f;
constexpr float kHallFrontTrimDepthSize = 0.10f;
constexpr float kHallFrontTrimTo        = 0.75f;

// SIZE moves glide: a line's length changes by at most this fraction of a
// second per second, which is at most a semitone of bend (2^(1/12) − 1).
// SPEC §4.3, ADR 0012.
constexpr float kSizeSlewPerSecond = 0.0595f;
// SIZE and TIME (NORMAL's pre-delay) move by crossfade, not by sliding (v1.0.34, ADR 0025; owner's pick
// C on renders/knob_moves): once the knob has rested kSizeRestSeconds the delays jump and the old
// ones fade out over kSizeCrossfadeSeconds (in the loop: summing to one where the two reads agree,
// keeping their power where they don't). kSizeSlewPerSecond still glides HALL's
// in-loop allpasses when they come in or go out without a SIZE move.
constexpr float kSizeCrossfadeSeconds = 0.3f;
constexpr float kSizeRestSeconds      = 0.05f;
// SIZE's hysteresis in HALL and MASSIVE (v1.0.37; Engine::hysteresisSize): SIZE moves on once the mean
// line length would move by more than 0.1 % (1.7 cents), so a knob's noise never restarts the rest timer.
constexpr float kSizeHysteresis       = 1e-3f;

// Modulation floor (SPEC §2.3 rule 1, CONTEXT "Modulation floor"): every
// line's read wanders slowly at random. Depth in seconds of delay (0.46 ms
// is ~±1.5 cents at the ~0.3 Hz rate below); a new random target every
// kFloorStepSeconds × (1 + line spread).
constexpr float kFloorDepthSeconds = 0.00046f;
// HALL's floor is this many times deeper (v1.0.25, owner's pick on renders/valhalla_round2: a long
// HALL's tail held sharper resonances than Valhalla Room's, drums 11 dB over their surroundings
// against 8.5; ×3 gives 8.9, and a held 1 kHz wavers 6.5 → 7.3 cents).
constexpr float kHallFloorScale = 3.0f;
// HALL's long tails move more (v1.0.57, ADR 0035; the owner's pick D on renders/review2_halltail, after the
// Valhalla Room takes): the floor stays at kHallFloorScale up to a 5 s tail (the lows' T60), rises in a straight
// line to kHallFloorLongScale times that from a 15 s tail and stays there at infinite, gliding over about
// kHallFloorGlideSeconds; the extra depth wanders round the lines' mean read (Fdn::setFloorCentre), so a DECAY
// move doesn't retune a held note. A 15 s HALL's partials spread 4.7 -> 7.5 cents (pad); a held 1 kHz wavers
// 10 -> 15 cents p95 (SIZE 0.6).
constexpr float kHallFloorLongFromSeconds = 5.0f;
constexpr float kHallFloorLongAtSeconds   = 15.0f;
constexpr float kHallFloorLongScale       = 2.0f;
// CANYON's floor (v1.0.71, ADR 0047, the owner's pick C on renders/fuller_tail): deeper and quicker, so the notes' upper
// partials smear instead of ringing on as narrow lines (1.6-6.4 kHz peaks 14.5 -> 7.1 per mille at a 5 s tail; a held
// 1 kHz wavers 0.7 -> 7.4 cents p95). HALL's is x2 up to DECAY's crossover, x1 at endless (Engine::applySpace).
constexpr float kMassiveFloorScale = 4.0f;
constexpr float kMassiveFloorPace  = 2.0f;
constexpr float kHallFloorGlideSeconds    = 1.0f;
// HALL's movement as a slow drift that eases in (v1.0.86, ADR 0064; the owner's pick D on renders/hall_motion2, all 9
// cards: "more like a slow lfo rather than a chorus", and "from still to wavering" smoothly instead of dropping in).
// - The pace: HALL's floor moves at a quarter of the pace (its smoothing and the time between its random targets,
//   Fdn::setFloorPace), its depth as it was (ADR 0035, 0047). A steady sine chord's wobble 6.8 -> 3.2 cents, its
//   copies beating 3.5 -> 2.6 Hz (docs/research/hall-slow-drift-2026-11-30.md).
// - The onset's ease: a strike, the dry's ~10 ms level kHallOnsetFromDb or more over its own kHallOnsetMeanSeconds mean
//   power, calms the floor's pace over kHallOnsetCalmSeconds (all of it kHallOnsetSpanDb further up), and the calm falls
//   back over kHallOnsetEaseSeconds from full, the pace following its smoothstep, so a new phrase starts stiller and
//   wavers in. As the mean catches up the jump falls fast, so a strike out of silence calms about half way (the pace to
//   ~0.45 of the quarter within 0.1 s, back in ~2.2 s; test_hall_onset_ease). Playing on raises its own mean with it, so
//   it jumps less and calms less (a chord every 0.5 s: not at all). The pace, not the depth: easing the depth pulled
//   every read back to centre and bent a held tail's pitch at each strike. HALL only (CANYON's floor as before; PLATE
//   has none).
constexpr float kHallFloorPace         = 0.25f;
constexpr float kHallOnsetMeanSeconds  = 1.5f;
constexpr float kHallOnsetFromDb       = 6.0f;
constexpr float kHallOnsetSpanDb       = 12.0f;
constexpr float kHallOnsetCalmSeconds  = 0.15f;
constexpr float kHallOnsetEaseSeconds  = 4.0f;
// "Air" (v1.0.25, valhalla_round2): HALL's and PLATE's highs lose this much more than their lows
// at every finite DECAY, in dB/s, as air does in a room (Valhalla Room measured 3-7), instead of a
// fixed share of the decay (which made short tails go dull fast: a 2 s HALL's 8 kHz rang 1.1 s
// against Room's 1.8; now 1.8). TONE scales it against noon. MASSIVE keeps the share.
constexpr float kAirHallDbPerSecond = 5.5f, kAirPlateDbPerSecond = 8.0f;
// MASSIVE's built-in swell (NORMAL) at this share of massiveNormalAttackSeconds (v1.0.25,
// valhalla_round2: "less swell… more smoothed out"; it peaks ~0.3 s sooner).
constexpr float kMassiveSwellScale = 0.5f;
// HALL's level with its early taps and air (v1.0.25): music measured 2.3 LU louder (median over SIZE
// 0 / 0.6 / 1 × DECAY 0.3 / 0.5 / 0.77), taken off so SPACE flips stay matched (short HALLs end ~1 dB up).
constexpr float kHallOutputTrim = 0.767f;
// DECAY keeps the loudness (v1.0.28, decay_level: C on every card, "levels should ideally be consistent
// across reverb types"). A tail's level falls with its T60 (music, wet LUFS): 2 → 15 s HALL −8.2 dB,
// MASSIVE −7.4, PLATE −3.2 (its early part carries more of it), so level ∝ T60^p; 15 s → the finite
// top HALL −0.4, MASSIVE −5.3 (a gentler p). It's all made up to the finite top's level, which the
// three SPACEs already share with each other and with infinite (within ~2 dB).
constexpr float kDecayLevelRefSeconds = 15.0f;
constexpr float kDecayLevelPower[3]     = {0.18f, 0.47f, 0.445f}; // PLATE, HALL, MASSIVE: below 15 s
constexpr float kDecayLevelPowerLong[3] = {0.0f, 0.09f, 0.29f};   // from 15 s to the finite top
// The finite tops the make-up above was measured to (v1.0.28): PLATE 12 s, HALL 25 s, MASSIVE 120 s. Since
// v1.0.53 (ADR 0034, the owner's pick B on renders/decay_range) PLATE's and HALL's tops are 30 / 60 s, at
// the level today's had: a tail longer than these gets no make-up, and the trim below.
constexpr float kDecayLevelTopSeconds[3] = {12.0f, 25.0f, 120.0f};
// The make-up rises at most this share of the tank's own decay rate (60 / T60 dB/s) at finite DECAYs (v1.0.55,
// the owner's pick B on renders/decay_swell): a long tail turned down fades at 0.7 of its new rate while the
// make-up catches up, never louder; played, the shorter tail grows in at the level it had.
constexpr float kDecayRiseShare = 0.3f;
// The wet's lift at short tails (v1.0.73, ADR 0049, the owner's picks on renders/wet_loudness): on TONE's flat +3 dB
// (Output.h kMakeupDb), +1.5 dB more at T60 <= kWetLiftFromSeconds, none from kWetLiftToSeconds, every SPACE. As a gain - 1.
constexpr float kWetLiftGain = 0.18850f; // 10^(1.5 / 20) - 1
constexpr float kWetLiftFromSeconds = 12.0f;
constexpr float kWetLiftToSeconds = 26.0f;
// Endless follows the playing (v1.0.61, ADR 0008 amendment; the owner's pick C on renders/decay_endless_match). Past
// the finite top, played, the tail keeps the top's loss, level and governor; held (the input kEndlessQuietBelowDb
// under the tail for kEndlessQuietSeconds) its loss glides out over kEndlessHoldSeconds, and the governor's floor
// (let go within kEndlessFloorSeconds of the input going quiet) is only a safety ceiling.
constexpr float kEndlessHoldSeconds = 0.5f;
constexpr float kEndlessQuietBelowDb = 30.0f;
constexpr float kEndlessQuietSeconds = 0.25f;
constexpr float kEndlessFloorSeconds = 0.05f;
constexpr float kEndlessSafetyDbfs  = -6.0f;
// The longer tails' trim (v1.0.53, ADR 0034): PLATE / HALL ring longer than they did at every DECAY and
// sound louder while you play (the chord on renders/decay_range: up to +2.1 dB at 0.80), so the wet is taken down
// by up to this many dB, eased in across DECAY (a smoothstep from .. to) and back out across the crossover to
// infinite (x (1 - governor weight)^3: 0 dB at 0.85, so infinite is as before). Fitted to the page's level
// match (the owner heard B there at A's level while playing): within 0.45 dB of it on the chord, PLATE and
// HALL at SIZE 0.3 / 0.8 / 1.
constexpr float kDecayLongTrimDb[2]   = {1.95f, 2.10f}; // PLATE, HALL
constexpr float kDecayLongTrimFrom[2] = {0.15f, 0.35f};
constexpr float kDecayLongTrimTo[2]   = {0.85f, 0.75f};
// Still lows (v1.0.18, docs/research/still-lows.md): below this the HALL / MASSIVE tank's input goes to
// a second, unmodulated tank (Butterworth split), so the bass never wavers; above it moves as before.
constexpr float kStillLowsHz = 300.0f;
constexpr float kFloorStepSeconds  = 1.7f;

// Fixed damping (SPEC §4.6): the high end's T60 as a share of the low
// end's, at TONE noon. TONE moves it (Mappings.h toneHighT60Ratio).
constexpr float kDampingHighT60Ratio = 0.45f;
// MASSIVE's own share (v1.0.31, ADR 0022; owner's pick D on renders/massive_highs): × the Neve's
// darkening (EraVoicing kNeveHighRatio 0.7) it's 1, so at TONE noon its highs ring as long as its
// body, as Supermassive's Andromeda and Sagittarius do (they don't damp in the loop).
constexpr float kMassiveHighT60Ratio = 1.43f;

// At infinite DECAY the lows hold but the highs still fade, over about this
// long at TONE noon, so an infinite tail darkens toward its floor (ADR 0008)
// instead of ringing bright forever.
// Every tank's loss is a shelf crossing here (Governor.h absorbent): the upper
// mids fade with the highs (owner's pick on renders/tone_shelf, v1.0.15). HALL's: below.
constexpr float kLossShelfHz = 2500.0f;
// HALL's tank crosses higher (v1.0.57, ADR 0035; the owner's pick D on renders/review2_halltail): a long HALL's
// upper mids ring nearer the body, as Valhalla Room's (15 s: 2 / 4 kHz at 0.91 / 0.73 of 1 kHz's T60, was 0.72 /
// 0.48), and its bass no longer rings a quarter longer than 1 kHz. The top still fades (8 kHz 0.48). MASSIVE
// and the still lows keep kLossShelfHz.
constexpr float kHallLossShelfHz = 6000.0f;
// PLATE's (and its twin's) cross at 4 kHz since v1.0.81 (ADR 0035's amendment, the owner's pick B on
// renders/fable_review): at DECAY 0.8 its 1 kHz rang 0.72 as long as its bass (13.9 against 19.4 s), so a long tail
// sank to a low murmur; at 4 kHz it rings 0.84 (16.4 s) and 8 kHz still fades first (4.6 -> 5.2 s).
constexpr float kPlateLossShelfHz = 4000.0f;

constexpr float kInfiniteHighT60Seconds = 30.0f;

// Input diffusion (SPEC §4.1): Dattorro's four input allpasses, his lengths
// (142, 107, 379, 277 samples at 29.761 kHz) in seconds; the right channel's
// are kDiffuserRightScale longer so the two sides decorrelate.
constexpr float kDiffuserSeconds[4] = {0.004771f, 0.003595f, 0.012735f, 0.009307f};
constexpr float kDiffuserCoeff[4]   = {0.75f, 0.75f, 0.625f, 0.625f};
constexpr float kDiffuserRightScale = 1.071f;
// In PLATE the first stage of each side wanders, L and R in opposite phase (v1.0.16): under a
// cent; the buffers have ~8 samples of spare room at 48 kHz.
constexpr float kDiffuserMotionSeconds = 0.00018f, kDiffuserMotionHz = 0.4f;

// Output level of the FDN's wet, so a Hall tail sits near the dry's level
// at MIX noon (tuned by ear at M1). The tank's stored energy is spread over
// all its delay memory, so longer lines read out quieter (power ∝ 1/length):
// the output is scaled by sqrt(mean length / kFdnLevelRefSeconds), which
// keeps SIZE from turning the tail down (measured: −6.5 dB across HALL's
// range without it).
constexpr float kFdnOutputGain      = 0.6f;
constexpr float kFdnLevelRefSeconds = 0.1f;
constexpr float kMassiveOutputTrim  = 0.60f; // −3.3 dB: MASSIVE matches HALL's loudness (test_massive)

// Early taps (MASSIVE, M4 notes; Fdn::setEarlyTaps): kEarlyTaps reads
// partway along each line, rising from kEarlyTapLow to 1 with their place,
// at kEarlyTapLevel against the lines' ends. Six per line, the 8 lines' taps
// interleaved, at the same total energy as the three they replace (v1.0.21,
// owner's pick on renders/knob_feel: the swell no longer dips before its peak,
// "uneven on Hits"; it dipped 5.8 dB at large SIZE, now 3.5).
constexpr int   kEarlyTaps     = 6;
// Of them, in use (v1.0.36, ADR 0026; owner's pick B on renders/early_hits, for the CPU): HALL 2, MASSIVE 4.
constexpr int   kHallEarlyTaps    = 2;
constexpr int   kMassiveEarlyTaps = 4;
constexpr float kEarlyTapLow   = 0.3f;
constexpr float kEarlyTapLevel = 0.5f * 0.71f;
// MASSIVE's shortest DECAY rings at least this many passes of its mean line
// (v1.0.21, knob_feel: 3; at 2 s and a 0.84 s line one pass lost 25 dB, so DECAY's
// first notch jumped from "the build and one echo" to a real tail). 6 since v1.0.32
// (owner's pick E on renders/massive_drop): at 3 a short MASSIVE at a big SIZE lost ~14 dB a
// pass, held one pass after the input stopped and then dropped; at 6 (≤10 dB a pass) it fades
// smoothly, and the shortest MASSIVE is longer at big SIZEs (~7 s at SIZE 0.7, 12 s at full).
constexpr float kMassiveMinPasses = 6.0f;

// In-loop diffusion (MASSIVE, ADR 0007): two allpasses inside each line,
// coefficient kInLoopCoeff × SIZE's diffusion, so long lines blur into a
// wash within a pass or two instead of returning as distinct echoes.
// Lengths in seconds, distinct per line.
constexpr float kInLoopSeconds[kFdnLines][2] = {
    {0.0297f, 0.0731f}, {0.0331f, 0.0659f}, {0.0373f, 0.0797f}, {0.0419f, 0.0613f},
    {0.0457f, 0.0857f}, {0.0503f, 0.0577f}, {0.0541f, 0.0911f}, {0.0239f, 0.0683f},
};
constexpr float kInLoopMaxSeconds = 0.092f;
constexpr float kInLoopCoeff = 0.62f;

// Floor governor (ADR 0008): an infinite tail's wet settles at this RMS
// level; each dB above it adds kGovernorRatePerDb of loss (1/T60, 1/s),
// measured over kGovernorSeconds. -21 since v1.0.51 (ADR 0033, the owner's pick D on renders/level_duck:
// "on hall and massive with Long decays, I feel the limiter is keeping the level a bit too low"; was -24).
constexpr float kFloorDbfs          = -21.0f;
// HALL's endless tail settles this much above kFloorDbfs, so at -18 dBFS (v1.0.52, ADR 0033 amended: the owner's
// pick C on renders/hall_level, "Hall infinite examples feel slightly less level matched than massive ... reverb
// feels a bit too quiet so when the set stops, there's a less seamless transition").
constexpr float kHallTailDb         = 3.0f;
constexpr float kGovernorRatePerDb  = 0.08f;
// PLATE and MASSIVE: the floor governor eases in from this DECAY, its weight t^3 (t 0..1 from here to the
// crossover's end, 0.85), and PLATE's long-tail trim lets go on the same curve (v1.0.56, ADR 0008 amended: the
// owner's pick B on renders/review2_bump). Switched on across 0.80-0.85 it dropped the level played hot by up to
// 4-5 dB in one 0.01 of DECAY, "a drop at about 3 o'clock". HALL's weight stays linear over 0.80-0.85.
constexpr float kGovernorEaseFrom   = 0.70f;
constexpr float kGovernorSeconds    = 1.5f;
constexpr float kHoldSeconds        = 8.0f; // the slow level a held tail's ceiling is judged on
// A falling infinite tail is judged on this faster level too (soak audit: with the 1.5 s level
// alone it plunged far below the floor after a loud input stopped or faded).
constexpr float kGovernorFallSeconds = 0.05f;

// SPACE flips fade out, then in, over this long each (ADR 0013: ~100 ms
// in all). ATTACK into or out of SHIMMER fades the octave's send over kAttackFadeSeconds.
constexpr float kSpaceFlipSeconds  = 0.05f;
constexpr float kAttackFadeSeconds = 0.05f;

// The Plate's long delays d1 and d2 wander too (owner's pick on renders/plate_modulation, v1.0.12).
constexpr float kPlateLongModSeconds = 0.0003f; // depth: ~1 cent at these rates (v1.0.74, ADR 0050: was 0.0006, the owner's v1.0.12 pick) *(start)*
constexpr float kPlateLongModHz[4]   = {0.23f, 0.31f, 0.19f, 0.37f}; // L d1, L d2, R d1, R d2: none shared with ap1 *(start)*

// ---- SHIMMER (SPEC §4.11, ADR 0024; owner's picks on renders/shimmer4, attack_alts2) ----------
// The input an octave up, sent into the tank with it, no feedback (dsp/Shimmer.h). Measured (rounds
// 1-4): fold-back above 12 kHz heard as "bit crushing" (the 8th-order feed filter: -68 dB at 16 kHz);
// heads at fixed spacings combing certain notes' octaves (random onsets: within 2.6 dB across notes,
// the detuned copies -38 dB); in the reverb, no more off-pitch sound than the plain reverb.
constexpr int   kShimmerHeads         = 8;
constexpr float kShimmerWindowSeconds = 0.4f;    // each grain; its octave starts this smeared
constexpr float kShimmerScatter       = 1.0f;    // random extra delay per grain, x the window
constexpr float kShimmerFeedHz        = 6000.0f; // the feed's 8th-order low-pass: its octave reaches 12 kHz
constexpr float kShimmerAfterHz       = 9000.0f; // a one-pole after: each octave a little softer than the note
constexpr float kShimmerLowCutHz      = 80.0f;   // a one-pole high-pass after
constexpr float kShimmerSend          = 1.2f;    // x TIME: the octave's level into the tank at TIME full

// ---- Plate (SPEC §4.2) -----------------------------------------------------
constexpr float kPlateMaxScale     = 1.59f; // SIZE fully CW (1.6 lined a 9.8 kHz mode up, v1.0.11)
constexpr float kPlateMinScale     = 0.5f;  // SIZE fully CCW
// The Plate's tails measured ~9 % longer than DECAY's mapping (low-band
// T60, test_plate_freeze), so its loss rate is scaled up by this. At the
// very short end with SIZE up, one pass round the figure 8 (~0.55 s at
// full SIZE) is longer than the T60 asked for, so those tails stay longer
// than the mapping: a big plate can't ring for only 0.4 s.
constexpr float kPlateRateCalibration = 1.09f;
constexpr float kPlateOutputTrim   = 0.40f; // −8.0 dB (0.43 until v1.0.74, whose early tap adds about 0.6 dB, ADR 0050): PLATE matches HALL's loudness (test_plate_freeze; +0.4 dB at v1.0.28, DECAY's make-up)

// ---- Freeze and paint (ADR 0009, 0010; SPEC §3 "Button + Gate") -----------
constexpr float kFreezeInputSeconds  = 0.02f; // the big tank's input closes
constexpr float kFreezeColourSeconds = 0.2f;  // in-loop colour glides out
constexpr float kUnfreezeSeconds     = 1.0f;  // the big tank glides back to the knobs
constexpr float kUnfreezeMotionSeconds = 8.0f; // PLATE and HALL: the movement FREEZE glides out eases back over this, after an
                                               // unfreeze and after new playing breaks a held endless tail, as a smoothstep
                                               // (v1.0.85, ADR 0063: renders/paint_smooth's A; over kUnfreezeSeconds until then)
constexpr float kPaintSeconds        = 3.0f;  // painting builds into the pad over ~this
constexpr float kPaintReleaseSeconds = 0.2f;
constexpr float kPaintLevel          = 0.5f;  // the twin's share sent into the pad (× the room left)
// A frozen PLATE's chorus depth (× Dattorro's): a lossless loop piles its
// few cents a pass into a seasick wobble (owner, M5 listening).
constexpr float kFrozenPlateModDepth = 0.15f;
// The freeze twin (ADR 0009, owner's picks on freeze_options and
// freeze_twin): what you play over a pad goes into a twin (PLATE: a second Plate; HALL and MASSIVE: a small
// room since v1.0.43; SIZE and DECAY playing it), heard as a quieter layer over
// the untouched pad, fading back out within kTwinMaxT60 so the pad returns
// to what it was. No predelay or swell on its input ("too much
// predelay... disjointed"). (start)
constexpr float kTwinLevel     = 0.5f;  // −6 dB against the pad (was 0.3, −10.5 dB): "the sweet spot is between plus3 and plus6" (owner, renders/twin_level, v1.0.14)
constexpr float kTwinMaxT60    = 8.0f;  // it always fades, even when DECAY is infinite
// HALL's and MASSIVE's twin is a small room (v1.0.43, the owner's pick E on renders/small_room; dsp/TwinRoom.h), at
// these gains on its output (dB, then kTwinLevel): matched on the page to v1.0.41's twin, which sat about 8 dB under
// a frozen pad (owner, renders/twin_louder: "Let's shoot for 8db under the pad"). PLATE's twin is a second Plate.
constexpr float kTwinRoomHallDb    = -8.63f;
constexpr float kTwinRoomMassiveDb = -7.65f;
// Elsewhere it follows the pad (v1.0.43, the owner's pick B on renders/room_level; Engine::applySpace): v1.0.41's lift
// for a twin cut short, up to this (+5.4 dB), is where the gains above hold; a room under a shorter tank tail is that
// much under them.
constexpr float kTwinRoomLift = 1.862f;
// v1.0.47: the room's wander scaled with its lines (owner's pick B, renders/room_motion) made it louder on short lines;
// the page level-matched B to the room as before, and the owner chose it at that level: these trims on the room's
// output at SIZE 0 / 0.5 / 0.9 (dB, straight between them, held above 0.9).
constexpr float kTwinRoomTrimDb[3] = {-0.93f, -0.88f, -0.53f};
constexpr float kTwinFadeSeconds = 0.02f; // its input opens / closes at freeze / unfreeze
constexpr float kPaintHeadroomDb     = 1.5f;  // a painted pad may grow this far above its frozen level (or the floor)
constexpr float kPaintFadeDb         = 1.0f;  // painting eases off over the last this-many dB below that
// A still pad's ceiling over the level it settled at: its slowly wandering
// reads (the modulation floor) nudge its energy up or down a little; the
// governor stops it creeping up (measured +1.5 dB over 5 min without it).
constexpr float kPadCeilingDb        = 0.25f;
// A fresh pad settles for a while (MASSIVE's 1–3 s lines take several passes
// to spread their energy evenly: measured ±3 dB over its first ~15 s), so
// its ceiling is taken after this long.
constexpr float kPadSettleSeconds    = 20.0f;
// The same for an infinite tail once the input has been quiet (below
// kQuietDbfs) for kQuietSeconds: it holds where it settled instead of
// drifting up toward the floor (measured +4 dB over 10 min without it).
constexpr float kQuietDbfs   = -70.0f;
constexpr float kQuietSeconds = 2.0f;
// The infinite tail's ceiling ratchets down with its slow level for this
// long after the input goes quiet (settling), then stays put.
constexpr float kTailSettleSeconds = 10.0f;
// A held tail below its settled level is raised back by kHoldRatePerDb
// (1/T60 in 1/s per dB), capped at kMakeupMaxRate (0.005 ≈ 0.3 dB/s);
// above it, it loses kGovernorRatePerDb per dB, as at the floor.
constexpr float kHoldRatePerDb = 0.004f;
constexpr float kMakeupMaxRate = 0.005f;
// A held endless tail (v1.0.58, ADR 0008 amended; the owner's pick F with E's tone on renders/review2_endless2):
// - its top end mellows by about kEndlessTopDb above the loss shelf, at as built's early pace (0.4 dB/s at
//   first), most of it within ~2 x kEndlessTopSeconds of the tail being held, then settles (as built it drained
//   for ever, 40+ dB at 4 kHz by 5 minutes, and left a few low resonances ringing; without it, it kept its haze);
// - the modulation FREEZE glides out (the floor, PLATE's chorus and long-line wander) glides out of it too, over
//   kEndlessCalmSeconds, so held notes stay notes instead of smearing into a noisy haze. PLATE and HALL; MASSIVE's
//   slow wash is its own. New playing brings both back (the calm over kUnfreezeMotionSeconds, as an unfreeze, v1.0.85).
//   The top's mellowing is CANYON's too since v1.0.82 (the owner's pick on renders/canyon_darken); the calm isn't.
constexpr float kEndlessTopDb       = 24.0f;
constexpr float kEndlessTopSeconds  = 60.0f;
constexpr float kEndlessCalmSeconds = 10.0f;
// The settle acts in proportion to how bright the playing was (v1.0.58 as built; the owner's picks on
// renders/review2_endless_final: "still notes everywhere, with a light settle only when the held tail is bright").
// Brightness: the playing's mean frequency by its slope, sqrt(power of the sample-to-sample difference / power) x
// fs / 2 pi (a sine reads its own frequency, white noise ~10.8 kHz), followed over kEndlessBrightSeconds while
// the input is above kQuietDbfs and held once it goes quiet. None up to kEndlessBrightFromHz, all of it from
// kEndlessBrightFullHz, in a straight line between. Measured on the pages' material: the pad chord 449 Hz (at most
// 579 while playing), keys 299 (844), stabs 471 (816): none; a saw chord 1.4 kHz (0.04); hats over the pad 4.0 kHz
// (0.59); a cymbal or noise swell over the pad, white noise 9.9-10.8 kHz: all.
constexpr float kEndlessBrightFromHz  = 1200.0f;
constexpr float kEndlessBrightFullHz  = 6000.0f;
constexpr float kEndlessBrightSeconds = 1.0f;
// CANYON's endless highs wear while played (v1.0.82, ADR 0008 amended; the owner's pick C on renders/canyon_darken): above
// the loss shelf (kLossShelfHz) the old highs lose at least 1 / kCanyonWearSeconds (their T60) at full playing level, the
// lows' loss as it was, so the lows and the body stay endless and only the built-up top gives way. The playing's share: the
// dry input's ~10 ms level in dBFS, ((dB - Soft) / (Loud - Soft))^2 clamped 0..1, rising over kCanyonWearAttackSeconds and
// falling over kCanyonWearReleaseSeconds (renders/canyon_turnover's C key); none once the tail holds (holdMix_) or frozen.
constexpr float kCanyonWearSeconds        = 10.0f;
constexpr float kCanyonWearSoftDbfs       = -42.0f;
constexpr float kCanyonWearLoudDbfs       = -14.0f;
constexpr float kCanyonWearAttackSeconds  = 0.03f;
constexpr float kCanyonWearReleaseSeconds = 1.0f;
// The wet's input loses its DC below this (one pole, v1.0.58): at endless DECAY the loop's gain at DC is 1, so an
// input's DC offset built up in the tail for good. -0.2 dB at 20-40 Hz, -3 dB at 5 Hz.
constexpr float kInputDcHz = 5.0f;

// ---- TONE's tilt on the wet (Output.h Tilt; M1 notes) (start) ----------
constexpr float kToneTiltHz       = 600.0f;
constexpr float kToneDarkLowDb    = 4.0f;  // TONE fully CCW
constexpr float kToneDarkHighDb   = -9.0f;
constexpr float kToneBrightLowDb  = -4.0f; // TONE fully CW
constexpr float kToneBrightHighDb = 6.0f;

// ---- Output limiter (SPEC §4.10): the wet only, before MIX (v1.0.83, ADR 0061) ------------
// A slow leveler, then a look-ahead peak limiter (Output.h Leveler, Limiter): the owner's pick D on renders/headroom.
constexpr float kLimitCeiling        = 0x1.ffdb18p-1f; // 0.999718428: 0 dBFS (-1 dBFS 0.891 + 1 dB, in float, as renders/headroom rendered it; the output trim leaves -1.17 dB at the jack). Was 0.891 until v1.0.83
constexpr float kLimitReleaseSeconds = 0.2f;
constexpr int   kLimitLookSamples    = 64;   // the wet comes out 1.3 ms late at 48 kHz, so the gain is down before a peak
constexpr float kLevelThresholdDb    = -12.0f; // the leveler: the wet's mean square above it comes down 3:1
constexpr float kLevelMeanSeconds    = 0.3f;   // its mean square's window, and the gain's glide down
constexpr float kLevelReleaseSeconds = 2.0f;   // the gain's glide back up

// Predelay memory: SIZE's (Massive) + TIME's (NORMAL), SPEC §5.2.
constexpr float kPredelayMaxSeconds = 0.75f;

} // namespace iv::voicing
