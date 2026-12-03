# Architecture decision records

Every decision behind `SPEC.md` (v1.0, frozen 21 Oct 2026). Changes after the freeze: a new ADR (or an amendment to one) plus a changelog line in `SPEC.md`. The spec session that produced 0001–0017 is recorded in `docs/spec-session.md`; its decision numbers map here:

| ADR | Title | Spec-session decisions |
|---|---|---|
| [0001](0001-new-repo-seeded-from-resilio.md) | A new repo, seeded from Resilio Versio | Phase 1 finding |
| [0002](0002-internal-flash-and-flash-budget.md) | Internal flash, Firmware Swap, and a flash budget | Phase 1 finding |
| [0003](0003-era-stacks.md) | ERA stacks, weighted to the middle (superseded by 0021) | 1, 5 |
| [0004](0004-era-grain-and-midiverb-box.md) | ERA's grain in two places; the Midiverb box at 24 kHz | 2, 4 |
| [0005](0005-hiss-into-the-tank.md) | Cassette hiss goes into the tank, ducked by the input | 3 |
| [0006](0006-two-engines-and-licence-rules.md) | Two engines: a Plate (also the companion) and one FDN; licence rules | 22 |
| [0007](0007-massive-mass-and-echoes-to-wash.md) | MASSIVE: mass, and SIZE from echoes to wash | 6, 7, 9 (amended by 29) |
| [0008](0008-infinite-evolves-to-a-floor.md) | Infinite tails evolve to a warm floor (its level: ADR 0033; amended v1.0.56: eases in from DECAY 0.70 in PLATE and MASSIVE; v1.0.58: a flat correction, a held tail keeps still notes, only a bright one settles a little; v1.0.61: endless follows the playing, held 0.75 s after you stop, a −6 dBFS safety ceiling, no duck; v1.0.82: CANYON's held top mellows too, and its old highs wear while played) | 8 |
| [0009](0009-freeze-tap-latches-pad-holds-still.md) | Freeze: a tap latches, the pad holds still, unfreeze glides (amended v1.0.58: its hold a flat gain) | 10, 25, 26 |
| [0010](0010-hold-to-paint.md) | Hold to paint into the frozen pad | 11 |
| [0011](0011-gate-mirrors-the-button.md) | The gate mirrors the button: one gesture reader | 12, 13 |
| [0012](0012-mix-size-tone-drift.md) | MIX, SIZE, TONE and DRIFT (HALL's shelf and long-tail floor, PLATE's shelf: ADR 0035) | 14, 15, 18, 20, 25 |
| [0013](0013-space-crossfade-and-true-stereo-in.md) | SPACE flips crossfade; true stereo in | 17, 23 |
| [0014](0014-ducking-is-always-darken.md) | Ducking is always DARKEN, growing with DECAY (amended v1.0.17: 4:1 compression of the wet; v1.0.51: 2:1, eased on held playing; superseded v1.0.61 by 0008's amendment: no duck) | 16, 24, 27 |
| [0015](0015-time-and-attack.md) | P7 is TIME, SW1 is ATTACK (NORMAL / BLOOM / REVERSE) | 27, 28, 29, 30 (supersedes 19) |
| [0016](0016-leds-meters-and-freeze-state.md) | LEDs: level meters plus the freeze state | 21 |
| [0017](0017-panel-layout.md) | Panel layout: P1–P7 mirror Resilio's positions | owner approval of v1.0 |
| [0018](0018-brand-ombra-audio.md) | Brand: Ombra Audio (maker code Ombr) for both plugins | owner, 23 Oct 2026 |
| [0019](0019-vintage-reads-and-tape-out.md) | ERA gains vintage reads and tape out | owner, 24 Oct 2026 |
| [0020](0020-decay-keeps-the-loudness.md) | DECAY keeps the loudness | owner, 24 Oct 2026 |
| [0021](0021-era-sweet-to-gritty.md) | ERA runs from sweet to gritty: five eras, each on its own, over the Neve (superseded by 0027) | owner, 25 Oct 2026 |
| [0022](0022-massive-highs-ring-with-the-body.md) | MASSIVE's highs ring as long as its body (noted v1.0.82: at endless, played, its old highs wear, ADR 0008) | owner, 25 Oct 2026 |
| [0023](0023-massive-shortest-tail-six-trips.md) | MASSIVE's shortest tail lasts six trips round its lines | owner, 25 Oct 2026 |
| [0024](0024-shimmer-replaces-reverse.md) | SHIMMER replaces REVERSE on ATTACK's third position | owner, 25 Oct 2026 |
| [0025](0025-size-and-time-crossfade.md) | HALL's and MASSIVE's SIZE, and TIME's predelay, move by crossfade (amended: four groups; phase 2 done, PLATE in ADR 0043) | owner, 25 Oct 2026 |
| [0026](0026-fitting-the-cpu.md) | Fitting the CPU: the HALL / MASSIVE tank at 24 kHz, a 12-point swell (amended: the candidate lap) | owner, 25 Oct 2026 |
| [0027](0027-wear-replaces-era.md) | WEAR replaces ERA: one wear amount over the Neve (amended v1.0.60: the band moves to MOTION) | owner, 26-27 Oct 2026 |
| [0028](0028-small-room-replaces-the-twin.md) | HALL's and MASSIVE's freeze twin is a small room | owner, 26-27 Oct 2026 |
| [0029](0029-panel-names.md) | The panel names: BLEND, WEAR, MOTION, DEPTH, ONSET, FREEZE / PAINT | owner, 27 Oct 2026 |
| [0030](0030-motion-tape-transport-and-stronger-wander.md) | MOTION: a tape transport on the left, a stronger Wander on the right (amended v1.0.59: the dips come in from ~7:30; v1.0.60: the right side is the radio band, ADR 0036) | owner, 27 Oct 2026 |
| [0031](0031-tone-resonant-tilt.md) | TONE gets a resonant tilt on the wet | owner, 27 Oct 2026 |
| [0032](0032-the-name-sublustris-versio.md) | The name: Sublustris Versio (was Immensio Versio); amended: the repo and folder renamed too | owner, 27 Oct 2026; amended 29 Oct 2026 |
| [0033](0033-governor-floor-21.md) | The endless tail settles 3 dB higher: the floor at −21 dBFS (amended v1.0.52: HALL's at −18) | owner, 28 Oct 2026 |
| [0034](0034-decay-range.md) | DECAY reaches longer tails before the hold: PLATE 30 s, HALL 60 s | owner, 28 Oct 2026 |
| [0035](0035-hall-long-tails.md) | HALL's long tails keep their upper mids and move a little more (its shelf at 6 kHz; its floor ×2 from 15 s; amended v1.0.81: PLATE's shelf at 4 kHz) | owner, 29 Oct 2026 |
| [0036](0036-radio-band-on-motion.md) | The radio band moves from WEAR to MOTION's right side; Wander goes (amended v1.0.61: whole at endless DECAY too; v1.0.81: its blend arrives earlier, 1 − (1 − side)^1.8) | owner, 1 Nov 2026 |
| [0037](0037-canyon.md) | SPACE's third position is CANYON (was MASSIVE); the name only | owner, 1 Nov 2026 |
| [0038](0038-wear-without-the-clock.md) | WEAR without the BBD's clock: tape, breath and grain | owner, 2 Nov 2026 |
| [0039](0039-onset-centred.md) | The onset centred: HALL's and CANYON's early taps re-laid so the first moment sits evenly in the stereo field | owner, 3 Nov 2026 |
| [0040](0040-more-tape.md) | More tape: WEAR's tape driven 5 dB harder, a more worn cassette on MOTION's left (crinkle and dropouts from about 9:30) | owner, 3 Nov 2026 |
| [0041](0041-tape-drive-back.md) | The tape's drive back to 11.25 dB (reverses ADR 0040's drive); the worn cassette stays | owner, 3 Nov 2026 |
| [0042](0042-radio-lighter.md) | The radio's over-modulation 8 dB lighter on MOTION's right side: a faint edge | owner, 3 Nov 2026 |
| [0043](0043-plate-size-crossfade.md) | PLATE's SIZE by crossfade, like HALL and CANYON; small and frozen moves glide (ADR 0025 phase 2 done) | owner, 3 Nov 2026 |
| [0044](0044-wear-taper.md) | WEAR's taper: the wear arrives earlier on the knob (1 − (1 − v)^2.2), the grit from noon; full WEAR unchanged | owner, 5 Nov 2026 |
| [0045](0045-wear-drive.md) | The tape's drive back to 16.25 dB on the new taper (reverses ADR 0041's drive, amends ADR 0044) | owner, 5 Nov 2026 |
| [0046](0046-betas-from-branches.md) | Sound changes go out as betas (pre-releases) from a `beta/<topic>` branch, each with a pull request into `main`, before a release; branch and tag names; tags are never deleted | owner, 5 Nov 2026 |
| [0047](0047-fuller-tail.md) | A fuller tail: the still lows in step with the main tank, more movement in the floor (HALL x2 easing to x1 at endless, CANYON x4 at x2 pace); PLATE unchanged | owner, 6 Nov 2026 |
| [0048](0048-decay-curve.md) | DECAY's curve: the knob onto DECAY's scale, noon kept, more knob for the long tails, endless from half past 4 | owner, 6 Nov 2026 |
| [0049](0049-wet-level.md) | The wet's level: +3 dB, +1.5 dB more at T60 up to 12 s, gone by 26 s, after WEAR; CANYON −1.7 dB finite, −0.45 dB endless (amended 12 Nov) | owner, 6 Nov 2026 |
| [0050](0050-plate-hit.md) | PLATE's hit: the output taps held, an early tap, slower movement (supersedes v1.0.12's long-delay wander for PLATE), trimmed to v1.0.73's loudness | owner, 6 Nov 2026 |
| [0051](0051-wear-ceiling.md) | WEAR's ceiling and noon: the tape's drive 13.5 dB at full on its own gentler taper (amends ADR 0044 and 0045) | owner, 6 Nov 2026 |
| [0052](0052-hall-lows.md) | HALL's low-note resonances: the low tank narrowed to 0.30 and denser (in-loop diffusion 0.60 at every SIZE), +3.3 dB; no modulation (amends ADR 0012's still lows and the v1.0.17 in-loop fade for the low tank; amended v1.0.81: CANYON's narrowed to 0.5, +2 dB) | owner, 6 Nov 2026 |
| [0053](0053-size-blast.md) | The SIZE blast: a shrink's boost limited to about 6 dB, and a tank that goes invalid restarts (amends ADR 0025's one-trip correction) | owner, 9 Nov 2026 |
| [0054](0054-space-morph.md) | The SPACE morph: a change keeps the tail, two tanks for 3 s or one reshaped over 1.5 s, finish then go, half the shimmer's heads resting into CANYON (amends ADR 0013's "only one big tank ever runs") | owner, 9 Nov 2026 |
| [0055](0055-freeze-on-flip.md) | FREEZE just after a SPACE flip holds the old space; the change waits for the unfreeze, the twin for one tank (amends ADR 0054's freeze during a morph) | owner, 10 Nov 2026 |
| [0056](0056-unfreeze-size.md) | SIZE after an unfreeze: the room makes way (SIZE waits while the small room fades out in 0.3 s) and keeps the SIZE the pad froze with | owner, 10 Nov 2026 |
| [0057](0057-size-waits-for-morph.md) | SIZE waits for the morph: during a PLATE <-> HALL / CANYON morph the new tank keeps its SIZE until the old one has gone (amends ADR 0054) | owner, 10 Nov 2026 |
| [0058](0058-flip-waits-for-size.md) | The flip waits for SIZE: SPACE isn't read while SIZE crossfades, 1.3 s at most; SIZE's fast paths on lines still filling (amends ADR 0054) | owner, 11 Nov 2026 |
| [0059](0059-cpu-savings-v1081.md) | Three CPU savings nobody can hear: the loss filters on exp, the shimmer window as a polynomial (both in every build), SHIMMER's recorder resting outside SHIMMER | owner, 12 Nov 2026 |
| [0060](0060-radio-return.md) | MOTION back from the radio: the level hold's make-up follows the band as it leaves, so the full sound returns without a jump (amends ADR 0036) | owner, 13 Nov 2026 |
| [0061](0061-sub-rumble-and-headroom.md) | The wet without its rumble (the saturation's DC kept out of the loop, a 20 Hz high-pass on the wet) and an open tank under a smooth limiter (the loop clip 6 dB higher, a look-ahead limiter at 0 dBFS after a slow leveler) | owner, 29 Nov 2026 |
| [0062](0062-hall-front-and-long-tail-bass.md) | HALL speaks at once (equal early taps in the lines' first half and a first answer, each side the other side's input 4.3 / 11.9 ms late, easing on long tails, the wet trimmed to v1.0.83's loudness) and a long tail keeps a short tail's warmth (the loop's x² × (2.3 s / T60)² past a 2.3 s tail) | owner, 29 Nov 2026 |
| [0063](0063-unfreeze-movement-eases-back.md) | A let-go pad's movement eases back in (an unfreeze sets the endless calm full; the calm, and with it the floor and PLATE's chorus, glides back over 8 s as a smoothstep, after an unfreeze and after new playing breaks a held endless tail; PLATE and HALL) | owner, 30 Nov 2026 |
| [0064](0064-hall-slow-drift.md) | HALL's movement as a slow drift that eases in (its modulation floor at a quarter of the pace; a strike, the dry's ~10 ms level over its ~1.5 s mean, calms that pace, which eases back over up to 4 s as a smoothstep; HALL only) | owner, 30 Nov 2026 |
| [0065](0065-diffusio-second-flavour.md) | Diffusio, a second, cold flavour: WEAR's knob as DIFFUSE behind a build switch on `main` (normal build byte-identical), its own release schedule (betas first), a WEAR/DIFFUSE switch inside the one plugin; its low end the melting echoes, 25 ms at SIZE fully left (picked on `renders/diffuse4`) | owner, 3 Dec 2026 |
| [0066](0066-diffusio-depth-and-echoes.md) | Diffusio's DEPTH plays with the melting echoes (NATURAL: the echoes answer at once and DEPTH holds back only the reverb; BLOOM: a longer swell keeps the repeats clearer); Diffusio only | owner, 3 Dec 2026 |
| [0067](0067-diffusio-rack-fixes.md) | Diffusio's rack fixes, all together (E): the short-gap echo spike tamed (−3 dB echoes fully left, a quieter loop at the shortest gaps), brighter (the echo filter and PLATE/HALL's highs opened), air back after the reverb (an Aphex-style exciter); Diffusio only | owner, 3 Dec 2026 |
| [0068](0068-diffusio-size-crossfade.md) | Diffusio: SIZE crossfades the melting echoes over 220 ms instead of gliding them (no pitch bend); Diffusio only | owner, 3 Dec 2026 |
