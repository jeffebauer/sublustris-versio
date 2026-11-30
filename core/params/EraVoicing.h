#pragma once
// Numbers for the loop's character (SPEC §4.6, §4.7; ADR 0005, 0012): DRIFT,
// the always-on soft saturation, and ERA's Neve base and wear.

namespace iv::voicing {

// ---- DRIFT (P6), bipolar (ADR 0012) ----------------------------------------
constexpr float kDriftDeadLo = 0.47f, kDriftDeadHi = 0.53f; // noon: only the modulation floor
// Left: tape wow (random, 0.2 → 1 Hz) and flutter (5 → 9 Hz), cents at full.
constexpr float kWowCents = 15.0f, kWowHzMin = 0.2f, kWowHzMax = 1.0f;
constexpr float kFlutterCents = 3.0f, kFlutterHzMin = 5.0f, kFlutterHzMax = 9.0f;
// Right (v1.0.60, ADR 0036, the owner's pick F on renders/dip_motion): the radio band on the wet (Mappings.h
// radioBand, dsp/EraTexture.h), no pitch movement. Wander (v1.0.20-v1.0.59) is gone.
// v1.0.81 (ADR 0036's amendment, the owner's pick B on renders/fable_review, "earlier everywhere"): the band's blend
// follows 1 - (1 - side)^this, so it narrows from about 1 o'clock (side^1.5 until then); its intensity still follows side.
constexpr float kRadioBlendTaper = 1.8f;
// v1.0.46: the left side's tape transport on the wet (dsp/Transport.h; owner's picks round 3's E with the confirm
// page's B, renders/drift_rethink), at full left before its variance: one shared wow and flutter, crinkle bursts
// a second over the side's last 40 %, and the share of them bringing a dip (about a third of round 2's crinkle dips).
// v1.0.65 (ADR 0040, the owner's pick D on renders/more_tape, "more saturation, crinkle, etc."): a more worn
// cassette. Wow and flutter x1.25 (kTransportWear, applied last so the curve's shape is the same), the crinkle
// from 45 % of the side (kTransportCrinkleFrom: MOTION 0.26, ~9:35; was 60 %, ~8:50) at up to 0.9 bursts a second
// (was 0.6), and the dips from MOTION 0.25 (~9:30; were from 0.026, ~7:30, v1.0.59's "closer to fully CCW") with
// their share rising straight to 0.5 at fully left (was 0.43). The pots' end stops map raw 0.025-0.975 to 0-1
// (firmware/PotEndStops.h).
constexpr float kTransportWowCents = 12.0f, kTransportWowHzMin = 0.5f, kTransportWowHzMax = 1.2f;
constexpr float kTransportFlutterCents = 3.0f, kTransportFlutterHzMin = 6.0f, kTransportFlutterHzMax = 10.0f;
constexpr float kTransportWear = 1.25f;
constexpr float kTransportCrinklePerSecond = 0.9f, kTransportCrinkleFrom = 0.45f, kTransportDipShare = 0.5f;
constexpr float kTransportDipsFrom = 0.25f;
// The tank's own per-line wow and flutter keep this share on the left side: at full, its incoherent ~20 cents
// buried the transport's coherent movement (docs/research/drift-rethink.md).
constexpr float kTransportLineShare = 0.33f;
// A line's drift excursion never exceeds this share of its own length (a
// 24 ms HALL line can't swing by 65 ms), nor kDriftMaxSeconds.
constexpr float kDriftMaxShareOfLine = 0.35f;
constexpr float kDriftMaxSeconds = 0.07f;

// ---- Soft saturation, always on in the loop (SPEC §4.6) -------------------
// Linear below kSatKnee × kSatCeiling, then a smooth curve to ±kSatCeiling
// (internal full scale 1). Era.h softClip.
constexpr float kSatCeiling = 0x1.3278eap+1f; // 2.394315: 1.2 until v1.0.83, now 6 dB higher (dbGain(6) in float, as renders/headroom's D rendered it; ADR 0061)
constexpr float kSatKnee    = 0.7f; // a held tail's peaks (crest ~4-5) stay under it; only a hot tank saturates

// ---- ERA (P4): one wear amount (v1.0.42, the owner's pick C on renders/era_rethink) --------------
// The Neve is the base, always on in the loop; the wear is on the wet (dsp/EraTexture.h, its own numbers
// in tex::), coming in at the start of the knob and deepening with it (Mappings.h eraMix).

// Neve (SPEC §4.7): a little darker (16 kHz in the table, here a shorter
// high-end T60); gentle asymmetric, even harmonics.
constexpr float kNeveHighRatio = 0.7f;   // × the high end's T60 (the Neve's darkening, Era.h)
constexpr float kNeveEven = 0.12f;  // x² share into the soft clip (DC removed in the loop)
// ... x (kNeveEvenTRefSeconds / T60)^2 once the tail rings longer than this (v1.0.84, ADR 0062; renders/bass_fix's C2,
// "matched"): the x²'s difference tones build up in the bass with the tail's length, so a long tail keeps a 2.3 s one's warmth.
constexpr float kNeveEvenTRefSeconds = 2.3f;

// The tape's slow 2:1 compression above −18 dBFS (as extra loop loss) and its hiss into the tank's
// input, up to −66 dBFS, following the input level (ADR 0005), each × ERA's wear.
constexpr float kCompressThresholdDb = -18.0f;
constexpr float kCompressRatePerDb = 0.05f;      // loss (1/T60, 1/s) per dB over the threshold
constexpr float kHissDbfs = -66.0f;
constexpr float kHissFollowFromDbfs = -36.0f;    // input at or above this: full hiss; silence: none
// The Midiverb's sparse crackle into the tank's input, following the input level, × ERA's wear.
constexpr float kCrackleDbfs = -48.0f;
constexpr float kCracklePerSecond = 4.0f;

// The Neve base's loudness makeup (dB on the wet), measured on music (LUFS over the twelve page
// materials, HALL and MASSIVE; v1.0.19). The wear's own is in Mappings.h eraMix.
constexpr float kMakeupNeveDb = 0.2f;

// Where WEAR's grit (the grain; the BBD's clock too until v1.0.64) starts on the knob: noon (v1.0.69, ADR 0044, the
// owner's pick D on renders/wear_taper; 0.65 from v1.0.49, renders/wear_grit D).
constexpr float kWearGritStart = 0.5f;
// WEAR's taper (v1.0.69, ADR 0044): the breath, the in-loop compression, the hiss and the crackle follow 1 - (1 - v)^this,
// so they arrive early on the knob (Mappings.h eraMix).
constexpr float kWearTaperPower = 2.2f;
// The tape's own taper (v1.0.75, ADR 0051, the owner's pick D on renders/wear_ceiling: "reduce the overall ceiling of the
// effect, and have it slightly less present at noon"): gentler, so its drive, emphasis and bias are lower at noon and
// before, and keep climbing all the way to full (tex::kTapeDriveDb; 2.2 like the rest from v1.0.69 to v1.0.74).
constexpr float kWearTapeTaperPower = 1.3f;

} // namespace iv::voicing
