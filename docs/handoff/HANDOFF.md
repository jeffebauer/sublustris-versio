# Handoff

**Written:** 5 Dec 2026, end of session 24 (3-5 Dec 2026).

- **Diffusio went from a test build to a public beta.** Diffusio is the cold flavour, with DIFFUSE on WEAR's knob (ADR 0065).
  - Three rounds of the owner's picks, each with its ADR:
    - DEPTH and the echoes (ADR 0066).
    - The rack fixes (ADR 0067): the spike tamed, a brighter top, and the air back.
    - SIZE crossfades the echoes over 220 ms instead of bending their pitch (ADR 0068).
  - Each round went to the module as a test build in `dist/diffusio-test-*`.
- **Diffusio beta 1 is published** as the pre-release `diffusio-v1.0.86-beta.1` (4 Dec, firmware only), from `beta/diffusio`, with [PR #3](https://github.com/jeffebauer/sublustris-versio/pull/3) into `main`.
  - `tools/make_release.sh` gained `--diffusio` (on the beta branch only), and `releases/README-diffusio.md` is the player read-me.
  - The owner's Modwiggler post is drafted: `dist/diffusio-beta1-modwiggler-post.txt`. The owner posts it.
- **Clean-up (5 Dec, the owner's OK):** the ten Diffusio prototype worktrees and branches, all the judged DIFFUSE and Diffusio pages, and three old branches. About 6 GB freed; 20 GB free.

Start with `/session-start`.

## Where things stand

| Milestone | State |
|---|---|
| Spec | v1.0.86 on `main` (ADRs through 0068; 0065-0068 are Diffusio's, and Diffusio has no SPEC version of its own yet). `beta/diffusio` `fcd9a02`, PR #3 open |
| M0 | Passed (25 Oct) |
| M1/M4-M8 | Built and listened |
| M2 | Plugin installed `917cc37` (v1.0.86), 1 Dec; AU check passed. Diffusio has no plugin build yet (the WEAR/DIFFUSE switch is later) |
| M3 | The module runs the ce75653 build, the same `.bin` as Diffusio beta 1. One lap was clean (82 lines, worst 99.3 %, 0 late). The older 3c8ba0f went late in 3 of 13 laps (see Will bite) |
| M9 | v1.0.86 is Latest (30 Nov). Pre-release `diffusio-v1.0.86-beta.1` (4 Dec) |

**Git:**
- **main:** at the wrap commit. There has been no code change since `97a01b4`, only docs.
- **Pushed:** `main` at the wrap commit (the owner's OK, 5 Dec), and `beta/diffusio` at `fcd9a02`.

## Start here

**Watch the beta's first player notes and run more laps of the beta's profile build.** Those two decide whether PR #3 can merge.
- Player notes arrive on the Modwiggler thread (screenshots) or GitHub Issues. Record them in TASKS' Diffusio item.
- **Laps:** the profile `.bin` is `dist/diffusio-test-ce75653/sublustris_versio_diffusio-test-profile_ce75653.bin`, and its README covers the lap.
  - Ask the owner to leave it lapping for a long run (10+ laps). Its predecessor went late only in laps 7, 11 and 12.
  - If it goes late, two fixes are ready. Each needs a page, or at least a check that it's identical to what the owner heard, before it goes to the module:
    - read the second head every other sample;
    - start no fade during a SPACE flip.
    - Both are in `coldEchoLoop` in `core/dsp/Engine.cpp` on `beta/diffusio`.
- **Before the merge, on `beta/diffusio`** (TASKS' Diffusio item):
  - take out the prototype hooks (`IV_ECHO_GLIDE`, `IV_ECHO_XFADE`, `IV_ECHO_COUNT` in `host/render/main.cpp` and `Engine`);
  - add the cold path to the goldens;
  - add a SPEC changelog line, or a Diffusio version line.
  - Then a beta 2 if the sound changes, and a full release from the merge with the owner's OK.

Then:
1. The open rack questions in TASKS' Diffusio item: the flip tick, PLATE's sparkle, and the air amount.
2. HALL's endless hold rising 3.5 dB over 10 minutes with SIZE see-sawing. It happens with the old glide too, so it may affect the normal firmware: measure it on `main`'s renderer first.
3. The plugin's WEAR/DIFFUSE switch (ADR 0065).
4. The later items in TASKS' "Waiting on Claude" (custom panels, the plugin UI, housekeeping).

## Waiting on Jesse

- Posting the Modwiggler reply, and passing players' notes on.
- Long laps of the ce75653 profile build.
- The three rack questions in TASKS' Diffusio item.

## In flight

**Nothing running.** No nested sessions; the session's one background agent (the rack-notes measure) finished and was reviewed on 3 Dec.

Worktrees kept on purpose:

| Worktree | Branch | Why |
|---|---|---|
| `.claude/worktrees/beta-diffusio` | `beta/diffusio` `fcd9a02` (pushed) | Diffusio's beta: betas run from here (`make_release.sh` reads the read-me from the running checkout). Its `build-gate/` is a plugin-off desktop build |
| `.claude/worktrees/release` | detached at `fcd9a02` | `make_release.sh`'s own worktree (`git status` there errors on the JUCE symlink; harmless) |

Branches: `claude/input-stop` stays for `input_stop2`. No others besides `main` and `beta/diffusio`.

Local only, untracked in main:
- `hardcopy.0`: a GNU screen hardcopy from 30 Nov.
- `measures.txt`: rack-notes measuring output from 3 Dec, whose findings are in TASKS.

The page server is on port 8766, serving main's `renders/`.

## Will bite

- **Flash:**
  - The normal release has **44 B** left (112,596 B).
  - Diffusio's cold release has **20 B** left (112,620 B).
  - Any Diffusio fix needs savings first: see memory "flash-libm-costs".
- **CPU (Diffusio):**
  - The worst seen is 104.1 % with 76 late blocks, once in 13 laps of 3c8ba0f: a CANYON→PLATE flip with SIZE 0→1 while frozen, DIFFUSE fully left.
  - ce75653's single lap peaked at 99.3 %. The crossfade's second read head costs ~0.7-1 %.
  - One clean lap proves little here.
- **Building the cold firmware:** `make -C firmware all-variants COLD_DIFFUSE=1 LIBDAISY_DIR=<main>/libs/libDaisy` from the beta worktree. The outputs are `-cold` names.
  - Delete `firmware/build` before re-checking sizes (memory "firmware-clean-rebuild").
- **Diffusio releases:** `tools/make_release.sh --beta <ref> <n> --diffusio --publish`, run from the beta worktree, with the branch pushed first.
  - It stamps `diffusio-<sound>-<sha>-beta.<n>` and tags `diffusio-<sound>-beta.<n>`.
  - The site reads only `/releases/latest`, so a pre-release never moves it.
- **A worktree's ctest needs the stimulus:** `test_audio/` isn't in git, so link main's (`mkdir test_audio && ln -s <main>/test_audio/stimulus test_audio/stimulus`). Without it, 5 tests fail (era, metrics, motion, tone, twin_level). `beta-diffusio` has the link now.
- **The cold build's ctest has known failures** (the goldens and soak lines written for the normal sound). The "100 %" gate below is the normal build. Don't read the cold failures as new without comparing line by line.

## Gates

- **main** (`1d3cafe` code, unchanged since `97a01b4`):
  - ctest: "100% tests passed out of 32" (`build/ctest.log`, 5 Dec).
  - Firmware (5 Dec):

    | Variant | Bytes | Left |
    |---|---|---|
    | release | 112,596 B | 44 B under 112,640; `cmp`-identical to v1.0.86 |
    | m0test | 83,556 B | |
    | profile | 127,280 B | of 131,072 |
- **beta/diffusio** (`fcd9a02`, 5 Dec, a clean rebuild):
  - cold release: 112,620 B (20 B left), `cmp`-identical to the published beta 1 `.bin`;
  - cold profile: 128,896 B of 131,072;
  - the normal release: `cmp`-identical to v1.0.86;
  - ctest (plugin off, `build-gate/`, normal sound): 31 of 31. The first run passed 26; the other 5 failed only because the worktree had no `test_audio/stimulus`. After linking it, they passed ("100% tests passed out of 5").
- **Plugin installed:** `917cc37` (v1.0.86), which matches main's sound.

## Where to look

- `docs/TASKS.md`: "Last updated" and the Diffusio item in "Waiting on Claude".
- `docs/adr/0065` to `0068` (Diffusio's decisions).
- `.claude/worktrees/beta-diffusio/docs/research/diffusio-size-crossfade-2026-12-03.md` and `core/dsp/Engine.cpp` (`coldEchoLoop`).
- `docs/research/m3-diffusio-test-ce75653-lap.log` and `m3-diffusio-test-3c8ba0f-laps1-13.log`.
- `dist/diffusio-test-ce75653/README.txt` (the lap steps).
