# Owner tasks

**Last updated:** 30 Nov 2026: v1.0.85 (the freeze let-go fix) is in the beta, not pushed; next: its line in the notes, demo 02 re-rendered, then `v1.0.85-beta.1` with your OK. Also waiting: 09's pick on `renders/demos_v1084_swap`.
**Plugin installed:** `4140997` on `main` (v1.0.68, Sublustris Versio), 3 Nov 2026; AU check passed. No later plugin installed: the betas' sound (v1.0.76 to v1.0.84) isn't in Ableton yet.

## To do

### At the rack
- [ ] **Measure the module's input level** (10 minutes, rack power, never with USB)
  1. Patch a steady sine (200 Hz to 1 kHz) into IN L, with BLEND fully left.
  2. Raise it until the In L LED just turns red.
  3. Measure its peak-to-peak volts: a scope, or a multimeter's AC volts × 2.83.
  4. Repeat on IN R.
  - Optional: record the kit's `music.wav` through Sublustris (BLEND full, HALL, DECAY noon) and through another reverb fully wet, interface gains untouched, into `test_audio/reference/incoming/`.

### Try in Ableton
- [ ] **Play the plugin**
  - In Ableton now: v1.0.68. Rescan first (Option-click Rescan).
  - The beta's plugin hasn't been installed: say when and I'll install the current beta's.
- [ ] **Check Ableton's sample rate** (Settings → Audio)
  - At 96 kHz the plugin's HALL and CANYON come out much brighter above 12 kHz than the module. At 48 kHz they match.

### Decide
- [ ] **Push** `main` (its unpushed commits: task lines, the handoff and the real piano) and `beta/player-feedback` (8 commits: the release docs and v1.0.83). Pushing main rebuilds the site only if `site/` or `docs/minisite/` changed (they haven't).
- [ ] **OK a clean-up** (the disk is 96 % full, 19 GB free; git-ignored pages can't be restored from the repo, only re-rendered from their branches):
  - judged pages: `renders/plateau_compare` (1.1 GB), `hall_front` (460 MB), `headroom` (426 MB), `bass_fix` (416 MB), `sub_rumble` (358 MB), `radio_return` (262 MB), `hall_front_ease` (160 MB);
  - worktrees whose work is merged: `real-piano`, `port-headroom`, `headroom`, `headroom-fit`, `sub-rumble`, `v1082`; and older ones: `release`, `v1082-demos`, `radio-return`, `fable-review`;
  - the v1.0.82 lap builds in `dist/`;
  - `claude/rack-levels` (the 29 Oct HALL/CANYON level match, overtaken by CANYON's level pick and your "balanced across SPACEs" on 13 Nov).

### When convenient
- [ ] **Record your Ribbons and Magneto** (optional; for matching the tape side, never shared)
  - Play the first 8 s of `test_audio/stimulus/08_held_tones.wav` and `renders/_material_drift_rethink/held_organ.wav`, 20 s each, fully wet.
  - Save to `test_audio/reference/incoming/` as `<unit>_<control>_<setting>.wav`.
  - **Ribbons** (saturation and noise off): wow depth ¼, ½, full; wow frequency min, full; flutter depth ½, full; flutter frequency full; crinkle ¼, ½, full; dropouts ½; your usual tape setting.
  - **Magneto** (wet only): wow & flutter ¼, ½, full; crinkle ¼, ½, full; slow and fast tape speed with crinkle ½.
- [ ] **Re-record Valhalla and Supermassive takes**
  - Supermassive's short settings at a feedback that sounds like a reverb: about 5 % for Andromeda's 2 s, or skip 2 s and record 15 s, 30 s or infinite.
  - Re-export about 6 dB lower (they clipped): Plate Chrome 15 s, Plate Lithium 15 s, Supermassive Andromeda 100 % (measure and music).
  - Check Supermassive's DELAY: its first sound came at different times between takes.
- [ ] **Reference recordings** (guide: `docs/reference-recording-guide.md`)
  - Still to record: Mercury7 Cathedra, VintageVerb, then the rest.
- [ ] **Resilio to Ombra Audio** (for a Resilio session)
  - Changing its maker code makes Ableton see a new plugin, so check the saved sets that use it first.

## Waiting on Claude

- **The next full release** (your call, 28-29 Nov 2026: "publish it as a new main release", "Everything before publishing", and on the rumble, "Wait for the fix"). Where it stands:
  - **v1.0.83** (the sub-rumble fix and the headroom fix, your D picks; ADR 0061) is merged into `beta/player-feedback` (`1e0a143`, not pushed). Release 112,380 B, 100 % of 31 tests.
  - **v1.0.84** (HALL up front, eased on long tails, and bass C2, your picks; ADR 0062) is merged into the beta (`a5f5be1`, not pushed): lapped clean (worst 98.5 % on the 47 lines) and "EXCELLENT" at the rack. Release 112,628 B (12 B left).
  - **Release notes OK'd as written** (30 Nov 2026): the beta's GitHub notes `dist/v1.0.84-beta-notes.md` and the read-me's what's-new block `dist/v1.0.84-readme-notes.txt`; the site changelog entry is v1.0.84 on the beta (`0647623`, dated 30 Nov until the release). The sets-saved-at-DECAY-0.85-0.95 line is in all three.
  - **Site demos:** your picks on `renders/demos_v1082`: ship 01, 02, 05, 06, 07, 08, 09, 10 (10 at DECAY 4:30). They re-render on the final build, with two caption edits: 07 "while its lows stay full", 09 "soon narrows". 03 "Needs work: I don't hear the rim or kick": the page played the wet only; its mix at BLEND is in `renders/demos_v1082/audio/mix/` for your listen.
  - **Site demos re-rendered on v1.0.84** (`claude/v1084-demos` `fc01318`, not merged; page `renders/demos_v1084`, v1.0.82 beside v1.0.84, notes only): your caption edits for 07 and 09 are in and measure true; every other caption still holds; the sub-bass under 20 Hz fell 6-40 dB (06 the most); the wet moved −0.8 to +0.4 dB against the dry. **Listen and paste notes**, including 03's mix with the drums (`renders/demos_v1084/audio/mix/`).
  - **Demos 09 and 10 swapped** (your idea, 30 Nov 2026; `claude/v1084-demos` `d69a7aa`): 09's picked guitar now shows WEAR's whole range (two versions: up only, or up and back), 10's dark drone the radio side of MOTION. **Page `renders/demos_v1084_swap`: pick 09's version and paste notes.** After your pick, the site's diagram mapping swaps too (`site/src/lib/demos.ts`, `metaphors.ts`); also your call: keep the radio at 10, or renumber so it sits right after 08's tape side.
  - **Demos on v1.0.85** (`claude/v1084-demos` `88ab178`): only 02 changes, from its let-go tap; the painted A's wobble after it is 2-4 cents instead of 8-11. **Page `renders/demos_v1085`** (v1.0.84 beside v1.0.85; 09's pick between up-only and up-and-back): listen, pick 09, paste notes. The v1.0.85 notes (`dist/v1.0.85-beta-notes.md`, `dist/v1.0.85-readme-notes.txt`; your freeze line added) wait on your OK.
  - **Next:** players' notes on the beta, then, with your OK, merge PR 1 into main, `tools/make_release.sh --publish`, `site/src/data/release.json`., the players' notes, then merge PR 1 into main, `tools/make_release.sh --publish`, `site/src/data/release.json`.
- **The wavering after a freeze** (your note on demo 02, 30 Nov 2026: "starts out smooth, then kicks to wavering pretty abruptly"; `proto/paint-smooth` `6d87430`, `docs/research/paint-wavering-2026-11-30.md`): it starts at the release tap (22.6 s), not the paint. Letting go brings HALL's movement back at full depth within 1 s, so the pad's lines detune against each other at once (the painted high A, the purest line, shows it most). Proven: with the movement off, no kick. Not new (v1.0.68 the same, at about 60 % of the depth). Directions, desktop prototypes: **A** the movement eases back in over about 8 s (+16 B, needs 4 B freed); **B** a let-go pad stays still until you play (+48 B); **D** the whole release slower (fits, but weakest). **Page ready: `renders/paint_smooth`** (`proto/paint-smooth` `5d951eb`; 8 cards + a repeat; T today, A eases back in over 8 s (+24 B), B stays still until you play (+40 B); both PLATE and HALL only, CANYON identical; holds, freezes and clicks checked). **Your pick (30 Nov 2026): A, "eases back", on all 8 cards** (the repeat the same). **Fitted** (`proto/paint-smooth` `f4bbdf1`): an identical-maths saving of −80 B made room; release 112,572 B with A (68 B left), profile 127,256, m0test 83,556 on my clean rebuild; with A off SAME 60/60 against the beta; with A on the module's maths matches the page's A to the bit; 100 % of 30 tests. **Lapped** (30 Nov, `docs/research/m3-paint-smooth-lap47.log`, two 47-line laps): 0 late, worst 98.3 % then 97.4 %, level with v1.0.84 (mean −0.06 points). **Ported as v1.0.85** (your OK, 30 Nov; ADR 0063; `claude/port-paint-smooth` `fc2b81b`, off the beta `0647623`): A is the sound in every host; renders A to the bit (SAME 60/60); release 112,572 B (68 B left), byte-identical to the lapped build; 100 % of 30 tests on my re-run. One known bug a little worse: endless PLATE under a minute of constant SIZE moves drains about 7 dB deeper on average (still its own task). **Merged into `beta/player-feedback`** (`595cdd0`, your OK, 30 Nov; not pushed; its tree is the port's exactly). Player line: "Letting go of a freeze is smoother: the pad's gentle movement now eases back in over a few seconds instead of kicking in all at once (PLATE and HALL)."
- **Demo 02's chorus at about 1 s** (your note, 30 Nov 2026: on v1.0.85 "still hearing the chorusing effect kick in quite suddenly", "just after the 1s mark"): that's before the freeze (1.6 s), so it's the chord's HALL tail itself, not the let-go. **Measured** (`proto/paint-smooth` `9e1b825`, `docs/research/hall-onset-chorus-2026-11-30.md`): HALL's slow movement (the floor) taking over about 0.7 s after the chord, sudden here because this piano chord drops fast just then and the tail overtakes it; not HALL up front. Since v1.0.71 (HALL's movement doubled for the fuller tails). Directions: A less movement in HALL (0 B; long tails ring more as lines), B the same depth but slower, drifting rather than warbling (0-8 B), C still while you play, moving as it dies (40-80 B). **Picked: D on all 9 cards of `renders/hall_motion2`** (the repeat the same): HALL's floor at a quarter pace, a new phrase easing into movement over 4 s, no sway (`proto/paint-smooth` `c0272a6`, `IV_HALL_FLOOR=1:0.25`, `IV_HALL_MOTION=0:0:4`). **v1.0.86 merged into the beta** (`466a0b4`, your OK 30 Nov; changelog `29e9dc2`; not pushed): HALL drift D (ADR 0064). Re-gated on the beta: 100 % of 31; release 112,596 B (44 B left), profile 127,280, m0test 83,556. **Lapped clean** (30 Nov, `dist/lap47-v1.0.86-1ebefdc/`, `docs/research/m3-v1086-lap47.log`): 47 lines, worst 98.2 %, 0 late blocks (v1.0.85's first lap 98.3 %). **Published: `v1.0.86-beta.1`** (30 Nov, your OK; pre-release from the beta `29e9dc2`, pushed; noted on PR 1). **Next, your call (30 Nov): the full release as v1.0.86 and the site**, with the demos re-rendered on v1.0.86 (`claude/v1084-demos` `cffe0f5`; **page `renders/demos_v1086` ready**: v1.0.85 beside v1.0.86; the six HALL clips change, the three CANYON ones don't; the drone is 09, the guitar 10; **listen and pick 10's version**): the demo order is your call (30 Nov): the dark drone (radio) moves to 09 after 08's tape side, the guitar to 10; pick the guitar's version, then merge PR 1 and the demos into main, `release.json`, the changelog date, `--publish`, push main.
- **[Issue 2](https://github.com/jeffebauer/sublustris-versio/issues/2)** (the SIZE blast, chriisu): they confirmed on 12 Nov it's gone on the v1.0.80 beta. Close it with a thank-you when the full release ships (your OK on the reply). Still rising on the desktop, unchanged by the fix: a steady low note into a short CANYON (about 12 dB) and a big PLATE shrink on a steady 70 Hz (up to 13.7 dB).
- **Endless PLATE drains under constant SIZE moves** (found 29 Nov, v1.0.82 the same): a minute of steady SIZE moves drains the tail about 48 dB. Harmless, but a fix belongs in PLATE's SIZE crossfade, as its own task.
- **The output LEDs' scale** (your note, 29 Nov: endless CANYON's output LEDs sit in yellow while the inputs are green): yellow starts at −12 dBFS and amber at −6, so the LEDs could move up 6 dB without touching the sound. A question for you, once the release is out.
- **Your "juddery" rack note** (CANYON, WEAR 9-12, MOTION 9 or 3, maybe SHIMMER: sparse early echoes, then diffusing): measured on 29 Nov as echo density at endless; nothing proposed yet.
- **Plateau's other suggestions** (`docs/research/plateau-compare-2026-11-29.md` on `proto/plateau-compare`; 2, 3 and 4 are done): a chorus stretch on MOTION's left, and a stiller PLATE at noon. Untried.
- **Open questions** (each needs your ears or the module):
  - Should the three SPACEs add the same warmth at the same playing level? (Needs the input-level measurement first.)
  - SHIMMER's octave in CANYON is 7 dB stronger at full DEPTH: wanted?
  - In an endless SHIMMER hold the octave mellows away over 2-4 minutes: keep, or hold it?
  - CANYON with very hot, bright noise: its lows rise about 4 dB as the highs wear (music: under 0.4 dB). Fine, or should the lows hold exactly?
  - PLATE and HALL sound "pretty similar" (launch feedback): the spaces' contrast, still to look at.
  - CANYON moves 1.5 cents in pitch against Supermassive's 15-17 at long settings (a MOTION comparison).
  - The tight SDRAM timing on rack power, warm (v1.0.63): an hour's warm play settles it, if it hasn't already.
- **`input_stop2`, to re-render** on the current build (rendered on v1.0.58): does the reverb carry on without a dip when you stop playing? Versions A (today), D (your earlier pick), E and F; the branch is `claude/input-stop`.
- **The plugin's own UI** (danishchairs' DM, and your backlog for Resilio and Sublustris): labels under every knob, grouped controls with faint dividers, FREEZE visibly on, PAINT on its own button, no empty space above ZOOM, MOTION's two sides in two colours; a compact DAW layout, designed in Figma first; parameter keys unchanged so saved sets still open.
- **Custom panels** (PaleontologistNo1098 on Reddit, keen to buy): your small run, with an interest sign-up when you're ready.
- **The reviews' housekeeping list** (no sound change): a NaN guard on the Plugin's input (one bad sample from the host silences it until reload; 0 B of firmware); SPEC §3, §4.1, §4.5, §5, §5.1-5.3, §6.2 and §7 brought in line with the code. Then:
  - from review 1 (26 Oct, section 8 item 7): the desktop Core built without fused multiply-adds like the firmware; the stimulus as a CTest fixture; the Plugin's mono-input aliasing fix; the sieve as a static initialiser; ~1.7 KB of flash in the constructors (not `queueEdge`, 98 B); dead headers and stale comments;
  - from review 2 (sections 4, 5 and 7): the stale comments in section 5 (including `main.cpp`'s "libDaisy's 2 ms" slew, which does nothing); tests for DC in an endless tail, the long-hold spectrum, the Plugin's mono bus, 44.1 / 96 kHz and odd block sizes, gate chatter; a desktop build of the shipped configuration; a note for CV users that SIZE and DEPTH follow slow CV only.
- **Shimmer inside the reverb** (after v1.0): re-shifting each trip collapsed the tail, and a stronger blend grew held chords. It needs the energy compensation from the 2026 DAFx shimmer paper (Dal Santo et al., DAFx26 §4.1: a DC blocker and an adaptive gain after each in-loop shifter; ~10-19 % CPU per shifter).

## Done
- [x] **`v1.0.84-beta.1` published** (30 Nov 2026, your OK, notes as written): from `beta/player-feedback` `0647623` (pushed), pre-release, the site stays on v1.0.68; firmware byte-identical to the build you played; PR 1 has a comment linking it. https://github.com/jeffebauer/sublustris-versio/releases/tag/v1.0.84-beta.1
- [x] **v1.0.84 at the rack and into the beta** (30 Nov 2026): your listen on the release build: "It's sounding EXCELLENT!" Merged into `beta/player-feedback` as `a5f5be1` (not pushed); its tree is v1.0.84's exactly (100 % of 31 tests on `6f3376e`), and the clean rebuild's release is byte-identical to the build you played (112,628 B; profile 127,304; m0test 83,556).
- [x] **v1.0.84's 47-line lap** (30 Nov 2026, `docs/research/m3-v1084-lap47.log`, two laps): 0 late blocks, worst 98.5 % then 97.9 % (PLATE -> CANYON with SPACE flipped during SIZE's crossfade, and FREEZE just after a flip). On average 1.6 points over v1.0.82's 47-line laps (worst 97.7 %).
- [x] **v1.0.84's CPU lap** (30 Nov 2026, `docs/research/m3-v1084-lap.log`, 19 lines): 0 late blocks, worst 96.8 % then 96.7 %, the same as v1.0.83 (HALL <-> CANYON lines about 2 points lower).
- [x] **v1.0.83's CPU lap** (30 Nov 2026, `docs/research/m3-v1083-lap.log`, two laps of the 19-line set): 0 late blocks, worst 97.1 % then 96.7 % (PLATE -> CANYON SHIMMER, CANYON -> PLATE -> CANYON). Every line is 2-3 points higher than v1.0.82's (the estimate was +0.8). The 47-line set (FREEZE just after a SPACE flip, v1.0.82's worst at 97.7 %) wasn't in this build.
- [x] **Trash emptied** (done some time before 30 Nov 2026; you confirmed 30 Nov): the November clean-ups and the memory backup.
- [x] **v1.0.84 built** (30 Nov 2026): your picks HALL up front (P, E eased on long tails, `renders/hall_front` and `renders/hall_front_ease`) and bass C2 (`renders/bass_fix`, all 7 cards) ported together on `claude/port-hall-bass` `6f3376e` (ADR 0062). Both render as you heard them (SAME 60/60); release 112,628 B; energy, 5-minute holds, freezes, clicks and mono fold checked. Its lap build: `dist/lap-v1.0.84-6f3376e/`.
- [x] **The listening material's piano is a real Steinway** (29 Nov 2026, your OK): VCSL's Steinway B (CC0), as the site demos use; merged into main.
- [x] **Plateau beside Sublustris** (29 Nov 2026, your ask): `renders/plateau_compare`, Valley's Plateau against v1.0.83, matched and level-matched; five suggestions, of which the bass build-up (investigated: mostly a measuring effect, the real part fixed by C2), a sooner HALL and HALL's width (the width is the still lows you picked) are done.
- [x] **v1.0.83 merged into the beta** (29 Nov 2026, your OK; ADR 0061): your D picks on `renders/sub_rumble` (the saturation's offset removed at the source, a 20 Hz cut on the wet) and `renders/headroom` (a look-ahead limiter, the loop clip 6 dB higher, the ceiling at 0 dBFS, a slow leveler above −12 dBFS). The limiter's ticks on CANYON went from 55-285 a render to 0-5.
- [x] **Beta 3 published** (28 Nov 2026, your OK): `v1.0.82-beta.1` from `2db5ac6`, pre-release (the site stays on v1.0.68); PR 1 has a comment linking it.
- [x] **v1.0.81 and v1.0.82** (12-13 Nov 2026, your picks on Fable's review, `canyon_level`, `canyon_darken` and `radio_return`, and the flip-freeze fix): lapped clean (worst 97.7 %, 0 late); your rack checks: "levels are sounding good and balanced across SPACEs" and "No noticeable dips or peaks". CANYON's endless level kept quieter, no make-up.

Older entries (21 Oct to 13 Nov 2026, v1.0.0 to v1.0.80) are in [`docs/tasks-done-archive.md`](tasks-done-archive.md); every sound change is also in `SPEC.md`'s changelog and `docs/adr/`.
