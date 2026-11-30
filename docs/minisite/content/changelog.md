---
title: "Changelog: Sublustris Versio releases"
description: "What changed in Sublustris Versio, newest first: the endless hold that keeps its notes, the tape side of MOTION, WEAR, SHIMMER, the small room you play over a freeze, and longer tails."
slug: "changelog"
order: 5
---

# Changelog

Newest first. From the first release on, each version gets its own entry, with the firmware for the Versio and the plugin for macOS. The first release gathers the story so far, in a few steps.

When a player suggests a change, I credit them in its entry. If you have an idea, [suggest a sound](https://github.com/jeffebauer/sublustris-versio/issues/new?template=sound_idea.yml).

## v1.0.86: fuller, louder, and shaped by your feedback

<p class="release-version">v1.0.86, 30 November 2026</p>

Most of this came from players' feedback on Modwiggler and r/modular after the launch, tried out in seven betas. Thanks especially to lfad, whose notes led to the changes to WEAR, the louder wet and the fuller HALL and CANYON tails.

- **Louder wet:** +3 dB everywhere, and up to +1.5 dB more on shorter tails, so it sits closer to other reverbs. CANYON a little under that, closer to PLATE and HALL.
- **Smoother when driven hot.** The output limiter eases into peaks instead of crackling, a slow leveler holds back the loudest stretches, and hot endless tails stay smooth, with less build-up in the low mids. Normal levels are unchanged.
- **No sub-bass rumble.** The deep rumble the warm saturation could add on long, hot tails, felt more as ear pressure than heard, is gone.
- **WEAR comes in earlier on the knob**, and the grit starts from noon. The tape's saturation tops out a little higher. Fully left is still clean.
- **Fuller tails in HALL and CANYON:** more body, less thin or reedy, with more movement in the tail. HALL's notes stay steadier at endless, and PLATE's long tails keep their mids. Long tails keep a short tail's warmth without the bass piling up.
- **DECAY has more of the knob for long tails.** Noon stays where it was; endless now starts from about half past 4. Plugin sets saved with DECAY between about 0.85 and 0.95 used to be endless and now open as long tails.
- **CANYON at endless keeps its lows and lets its highs go.** Bright notes no longer build up and stay until you turn DECAY down: while you play, old highs wear away, and once you stop, the held tail's top end mellows. The lows and body stay endless.
- **PLATE** hits quicker and more solidly, with a stiller tail.
- **HALL speaks at once,** with a wide first answer just after the note (softer on long tails).
- **Low notes sit in the centre** in HALL and CANYON, instead of building up on one side.
- **MOTION's radio side** comes in earlier on the knob, and turning back from it no longer jumps in level.
- **Changing SPACE keeps the tail:** PLATE to HALL or CANYON morphs over about 3 seconds, and HALL to CANYON reshapes the same reverb over about 1.5.
- **Letting go of a freeze is smoother:** the pad's gentle movement now eases back in over a few seconds instead of kicking in all at once (PLATE and HALL).
- **HALL's tail drifts instead of shimmering:** its gentle movement is slower, so a long tail sways like a slow LFO rather than a chorus, and after a new chord it starts still and eases in instead of dropping in.
- **No more crackles on the module** when SIZE, FREEZE and SPACE are used close together. A knob or switch can answer a little late in those moments, up to 3 seconds for SIZE after a SPACE change.
- **A safety limit on SIZE:** a quick shrink from big to small can no longer boost the level without limit, and the reverb restarts itself if its signal ever goes invalid.
- **Fixed:** a very occasional one-sample tick from the tape on MOTION's left.

## The first release

<p class="release-version">v1.0.68, 3 November 2026</p>

Almost every sound change below was made by ear: each option went onto a listening page next to the version before it, and I picked.

### 3 November: a plate that changes size cleanly, and more worn tape

- **PLATE's SIZE crossfades** to its new size, like HALL and CANYON, so turning it no longer bends the pitch.
- **A more worn cassette** on MOTION's left: deeper wow and flutter, and crinkle and dropouts from about 9:30, more often and deeper further left.
- **WEAR without the chip's clock.** The delay chip's clock, which folded the top end back, is gone; WEAR is tape, the chip's breathing and grain.
- **A lighter radio.** Only the loudest peaks flatten on MOTION's right, so fully right no longer sounds overdriven.
- **A centred onset.** The first reflections in HALL and CANYON no longer pull against each other, so they hold up in mono.
- **Sturdier controls.** A short pulse at the FREEZE jack is never missed, and brushing the SPACE switch no longer restarts the tail.
- **CANYON** is the new name for MASSIVE, SPACE's third position. Sets saved with MASSIVE open on it.

### 2 November: endless follows your playing

- **Smooth into and out of endless.** While you play, an endless tail sits at the level of the longest tail before it, so turning DECAY across 3 o'clock no longer jumps, quiet or hot. When you stop, it holds where it is. It no longer steps back while you play.
- **The radio stays the radio.** MOTION's right side keeps its full narrow band in endless too.

### 1 November: an old radio on MOTION's right

- **MOTION's right side is an old AM radio:** the tail narrows to the radio's band and a slow notch wanders through it, so it phases. It replaces the wander, which stayed too subtle.
- **WEAR is tape, bucket-brigade and bit wear** over the warm desk colour; the radio's band moved to MOTION, so the two can be set apart.

### 28–29 October: longer tails, and an endless hold that keeps its notes

- **Longer tails.** DECAY reaches about 30 seconds in PLATE, a minute in HALL and two in CANYON before it turns endless, and the knob spends more of its travel on long, lush tails.
- **Still notes.** Leave an endless PLATE or HALL alone and its movement settles, so held notes stay notes instead of smearing into haze. A bright wash also mellows slowly. Play again and it all comes back.
- **A long HALL keeps its upper mids** ringing nearer the body, so it stays open instead of going dull.
- **Even levels.** HALL and CANYON sit at the same loudness, endless tails sit a little higher, and turning DECAY no longer swells the level on the way.
- **Gentler ducking.** An endless tail steps back about 3 dB while you play, and held chords move it less than stabs.
- **Tape dropouts** on MOTION's left side come in earlier, from about 7:30.

### 25–27 October: the knobs find their jobs

- **WEAR** replaced a knob that ran through five eras of old gear in turn. It's one amount of tape, bucket-brigade, bit and radio wear over a warm desk colour, and it starts clean.
- **MOTION's left side is a tape transport:** the whole tail bends together, with wow, flutter, crinkle and dropouts. Its right side wanders wider.
- **TONE** got a soft, warm swell turned left and a sheen turned right.
- **The small room.** What you play over a freeze in HALL and CANYON now rings in a small, light room on top of the pad, about 8 dB under it.
- **SIZE** moves in HALL and CANYON crossfade instead of bending the pitch.
- **SHIMMER** replaced a reverse reverb on the ONSET switch: one steady octave, in tune.
- **CANYON's highs** ring as long as its body, and its shortest tail lasts longer.
- **New names.** The project became Sublustris Versio, and the controls got their panel names: BLEND, WEAR, MOTION, DEPTH and ONSET were MIX, ERA, DRIFT, TIME and ATTACK. Saved sets in the plugin still load.

### 21–24 October: the first sounds

- The three spaces, PLATE, HALL and CANYON, and the endless hold that settles instead of running away.
- **Freeze and paint**, with the button and the gate.
- **Still lows:** in HALL and CANYON the bass stays still while everything above it moves.
- HALL starts right behind the note, and DECAY keeps the loudness at any setting.

<!-- OWNER: the history above is grouped from SPEC's changelog (v1.0 on 21 Oct to v1.0.68 on 3 Nov 2026). -->
