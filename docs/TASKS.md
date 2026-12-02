# Owner tasks

**Last updated:** 3 Dec 2026: Diffusio's low end is the melting echoes, 25 ms at SIZE fully left (your pick on `renders/diffuse4`); next is a v3 cold firmware for the rack, once it fits the flash.
**Plugin installed:** `917cc37` (v1.0.86, the released build), 1 Dec 2026; AU check passed. Rescan in Ableton (Option-click Rescan).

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
  - In Ableton now: v1.0.86 (installed 1 Dec). Rescan first (Option-click Rescan).
  - Sets saved with DECAY between about 0.85 and 0.95 used to be endless and now open as long tails.
- [ ] **Check Ableton's sample rate** (Settings → Audio)
  - At 96 kHz the plugin's HALL and CANYON come out much brighter above 12 kHz than the module. At 48 kHz they match.

### Decide
- [x] **Post the v1.0.86 update on Modwiggler**: posted (session 23). (Drafted in BBCode: `dist/v1.0.86-modwiggler-post.txt`; thanks lfad by name).
- [x] **Reply on Modwiggler about DIFFUSE**: posted 2 Dec 2026 (the cold test build, the melting echoes next, custom panels and a call for interest; `dist/v1.0.86-modwiggler-diffuse-reply.txt`). Watch the thread for panel interest and replies.
- [ ] **Three leftover branches** (no worktrees; say if they can go): `claude/rack-levels` (the 29 Oct HALL/CANYON level match, overtaken), `proto/lap-v1082` (v1.0.82's lap build), `proto/radio-return-ship` (shipped in v1.0.82; merged into `main`, nothing lost). `claude/input-stop` stays for `input_stop2`.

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

- **A DIFFUSE prototype, now Diffusio** (ADR 0065, 3 Dec: one codebase behind `COLD_DIFFUSE`, its own release schedule with betas first, a WEAR/DIFFUSE switch inside the plugin; low end picked 3 Dec: the melting echoes, 25 ms at SIZE fully left to about 190 ms fully right; still open: "Sublustris Versio Diffusio" or "Diffusio Versio") (a Modwiggler player's request, 2 Dec 2026: "replace WEAR with DIFFUSE", "ice cold reverbs"; your ask to hear it): a possible separate "cold" firmware with DIFFUSE on WEAR's knob, from clear separate reflections to an instant wash, WEAR and the Neve base off. **Page ready: `renders/diffuse`** (`proto/diffuse` `e5ce2ef`, desktop only; 9 cards: A today, B-F cold DIFFUSE 0 / 0.25 / 0.5 / 0.75 / 1, 0.5 being today's diffusion; level-matched, picks and notes). Checked: shipped sound and firmware unchanged (SAME 60/60, my re-run; firmware byte-identical), no clicks, 10-minute endless holds steady. High DIFFUSE makes tails 3-8 % longer; DIFFUSE 0 rings metallic in PLATE by design. Research: `docs/research/diffuse-2026-12-02.md` on the branch. A real cold firmware would drop WEAR's chain to make room. **Second page: `renders/diffuse_demos`** (`ead9ab1`): the same six versions on the site's nine demos, each with its own settings and knob moves (A checked against the site's MP3s: correlation 0.9996 or better); the cold versions hold WEAR fully left, so 07 and 10 stay clean. **v2 page: `renders/diffuse2`** (`56ab2cf`, `IV_DIFFUSE_V=2`; your note "even at 0 the change isn't very obvious", both ends pushed): below noon, Moorer's early-echo pattern at twice his times (echoes 40-160 ms, left and right), a grainier loop and MOTION halved at 0; noon is today's to the bit (no 17 ms delay); above noon, a longer Schroeder chain (8-26 ms) so hits bloom over ~80-150 ms. 9 cards x 8 versions (today, v2 0-1, v1's 0 and 1). Checked: SAME 60/60 and firmware identical to v1.0.86 (my re-runs), ctest 100 % of 31, no clicks, endless holds and freezes steady at both ends. **Test firmware: `dist/diffuse-test-bec5c54/`** (`proto/diffuse-fw` `bec5c54`, your ask to try it on the module): WEAR's knob is a live DIFFUSE, WEAR's chain and the Neve compiled out; 112,428 B (212 B under budget); bit-identical to the v2 prototype at 0, 0.5 and 1. Checked (my re-runs): the normal release still byte-identical to v1.0.86, my rebuild of the test .bin identical to dist, SAME 60/60; agent: ctest 100 % of 31, 15/15 holds, 22/24 knob sweeps (2 flags: HALL at SIZE past noon as DIFFUSE passes noon, a high-frequency rise 42-50 dB under the wet). CPU only estimated: DIFFUSE fully right with SPACE flips may reach 99-100 %; **Lapped clean on the module** (2 Dec, `docs/research/m3-diffuse-test-bec5c54-lap.log`): 54 lines, worst 98.2 % (PLATE->CANYON flips at DIFFUSE fully right, the same worst as v1.0.86's lap), 0 late blocks. README in the folder: flashing, going back to v1.0.86, the lap. **v3, echoes that melt: `renders/diffuse3`** (`proto/diffuse-echo` `af040bf`, your ask: "individual echoes slowly diffuse into the reverb", spacing following SIZE): below noon one feedback echo through a diffuser (Gardner's allpass loop, Valhalla Delay's diffused repeats), 60 ms apart at SIZE fully left to 190 ms fully right, each repeat blurrier; DIFFUSE sets how fast they melt; noon and above unchanged. 8 cards x 7 versions. Checked (my re-runs): SAME 60/60 normal and against the test build, release identical to v1.0.86, ctest 100 % of 31; agent: no clicks, the loop always decays, holds steady. Firmware: about 1.4 KB over the flash budget as built, so a test build needs a flash-saving pass first. **Closer echoes: `renders/diffuse4`** (`3ce5522`, your ask for shorter gaps with the same melt): 25 / 35 / 45 / 60 ms at DIFFUSE 0, 25 and 45 ms at 0.15, against diffuse3's SIZE-set spacing; the melt unchanged, the smear kept whole down to 24.75 ms. A SIZE mapping could run 25 ms fully left to 190 ms fully right (two constants). Checked (my re-runs): SAME 60/60 normal and cold with the hook unset; agent: no clicks, repeats always fall, holds steady at 25 ms, no 40 Hz buzz measured (CANYON a narrow 3.1 kHz peak 3.3 dB over the test build's).
- **[Issue 2](https://github.com/jeffebauer/sublustris-versio/issues/2)** (the SIZE blast, chriisu): they confirmed on 12 Nov it's gone on the v1.0.80 beta, and v1.0.86 is now the full release. **Ready to close with a thank-you** (your OK on the reply). Still rising on the desktop, unchanged by the fix: a steady low note into a short CANYON (about 12 dB) and a big PLATE shrink on a steady 70 Hz (up to 13.7 dB).
- **Endless PLATE drains under constant SIZE moves** (found 29 Nov, v1.0.82 the same): a minute of steady SIZE moves drains the tail about 48 dB. Harmless, but a fix belongs in PLATE's SIZE crossfade, as its own task.
- **The output LEDs' scale** (your note, 29 Nov: endless CANYON's output LEDs sit in yellow while the inputs are green): yellow starts at −12 dBFS and amber at −6, so the LEDs could move up 6 dB without touching the sound. A question for you, once the release is out.
- **Your "juddery" rack note** (CANYON, WEAR 9-12, MOTION 9 or 3, maybe SHIMMER: sparse early echoes, then diffusing): measured on 29 Nov as echo density at endless; nothing proposed yet.
- **Plateau's other suggestions** (`docs/research/plateau-compare-2026-11-29.md`; 2, 3 and 4 are done): a chorus stretch on MOTION's left, and a stiller PLATE at noon. Untried.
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
- **Custom panels** (PaleontologistNo1098 on Reddit, keen to buy): your small run, with an interest sign-up when you're ready. Your research (2 Dec): `docs/research/custom-panels-2026-12-02.md` (a PCB fab is the cheapest route; a test panel fitted to a real Versio first). The Modwiggler DIFFUSE reply mentions it and asks who'd be keen.
- **The reviews' housekeeping list** (no sound change): a NaN guard on the Plugin's input (one bad sample from the host silences it until reload; 0 B of firmware); SPEC §3, §4.1, §4.5, §5, §5.1-5.3, §6.2 and §7 brought in line with the code. Then:
  - from review 1 (26 Oct, section 8 item 7): the desktop Core built without fused multiply-adds like the firmware; the stimulus as a CTest fixture; the Plugin's mono-input aliasing fix; the sieve as a static initialiser; ~1.7 KB of flash in the constructors (not `queueEdge`, 98 B); dead headers and stale comments;
  - from review 2 (sections 4, 5 and 7): the stale comments in section 5 (including `main.cpp`'s "libDaisy's 2 ms" slew, which does nothing); tests for DC in an endless tail, the long-hold spectrum, the Plugin's mono bus, 44.1 / 96 kHz and odd block sizes, gate chatter; a desktop build of the shipped configuration; a note for CV users that SIZE and DEPTH follow slow CV only.
- **Shimmer inside the reverb** (after v1.0): re-shifting each trip collapsed the tail, and a stronger blend grew held chords. It needs the energy compensation from the 2026 DAFx shimmer paper (Dal Santo et al., DAFx26 §4.1: a DC blocker and an adaptive gain after each in-loop shifter; ~10-19 % CPU per shifter).

## Done
- [x] **v1.0.86 installed in Ableton** (1 Dec 2026, your ask): from `917cc37`, the release commit; `auval -v aumf ImVs Ombr` passed with Ableton closed.
- [x] **Old worktrees removed** (1 Dec 2026, your OK): all 22 under `.claude/worktrees/` and their 21 local branches (`beta/player-feedback` stays on GitHub; tags untouched). Every branch is backed up in `dist/branches-backup-2026-12-01.bundle`; the Plateau comparison note is now on main. 26 GB free.
- [x] **Clean-up** (1 Dec 2026, your OK, about 8 GB freed, 25 GB free): the judged pages in `renders/` (all but `_material` and `site_final`), the lap and listen builds in `dist/` and the release folders before v1.0.86 (all on GitHub), every worktree's build folders, and the session's scratch.
- [x] **v1.0.86 released** (30 Nov 2026, your OK): `v1.0.86-beta.1` first, then PR 1 merged into main and v1.0.86 published as Latest from `917cc37` (https://github.com/jeffebauer/sublustris-versio/releases/tag/v1.0.86): firmware 112,596 B (the build you lapped and played), the plugin, your OK'd notes. It carries everything since v1.0.68: v1.0.83 (rumble, headroom), v1.0.84 (HALL up front, bass C2), v1.0.85 (the freeze let-go eases in), v1.0.86 (HALL drift D, your pick on all 9 cards of `renders/hall_motion2`; ADR 0064; lapped clean, worst 98.2 %). The site shows v1.0.86 with the demos re-rendered on it (your picks on `renders/demos_v1086`: the drone at 09, the guitar 10 with WEAR up and back).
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
