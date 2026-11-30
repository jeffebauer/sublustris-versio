# Brief: port the owner's picks from Fable's review into the beta (v1.0.81) and build the SHIMMER level page

*Written 12 Nov 2026 by the orchestrating session.*

## The goal, in the owner's words
Beta 3 should carry what the owner picked by ear on `renders/fable_review`: MOTION's radio band arriving earlier on
the knob, PLATE's long tails keeping their mids, CANYON's bass centred and fuller in mono; plus three CPU savings
nobody can hear, because the module is at the edge (worst lap line 98.9 %). The owner also wants SHIMMER's octave
**levelled across the SPACEs, so it's no longer much louder in CANYON**: that one needs their ear first (a page).

## Read first
- `CLAUDE.md`, `docs/orchestrator.md`, `SPEC.md` (changelog to v1.0.80), `CONTEXT.md`.
- The review and the picks: `/Users/jesse/Documents/Sites/sublustris-versio/.claude/worktrees/fable-review/docs/research/fable-review-2026-11-12.md`
  (the last section is the owner's picks). The prototype hooks are on branch `proto/fable-review`, commit `f42b089`:
  `git -C <your worktree> show f42b089 -- core host` is the code to port (`IV_FABLE_*` in `Engine.cpp`, `Engine.h`,
  `Plate.h`, `host/render/main.cpp`).
- The CPU savings: `docs/research/review-2026-10-29.md` (rows A `ABSORB_EXP`, S `SHIMMER_POLY`, already lapped on the
  module, +16 B each), and the review's section 4 for **SHIMMER's recorder resting outside SHIMMER** (estimated
  1.1-1.4 %, not lapped; only the first ~0.8 s after flipping into SHIMMER differs).
- ADRs to amend: 0036 (the radio's blend curve), 0052 (CANYON's lows), 0012 / 0035 (the loss shelves), and whatever
  set SHIMMER's level. Next free ADR number: 0059.

## What to port, as built (no hooks left behind for these)
1. **Radio taper:** the band's blend `1 - (1 - side)^1.8` with the 5 % smoothstep fade-in from the hook (was
   side^1.5). Intensity (`bandT`) unchanged.
2. **PLATE's loss shelf at 4 kHz** (was 2.5 kHz). It rang up to +2.9 dB louder in the energy-check windows and its
   ten-minute hold sat +1.3 dB higher; the page level-matched B by K-weighted loudness. Keep PLATE's loudness where
   the owner picked it: measure A vs B on music (as the page did) and add a PLATE level trim if B is more than 0.3 dB
   louder, so the pick is the colour, not a level change. Say what you did.
3. **CANYON's bass:** its low tank narrowed half way (`canyonLowsWidth 0.5`) with **+2.0 dB** make-up, as on cards 7-8.
4. **`ABSORB_EXP` and `SHIMMER_POLY` on by default** in every build (firmware and desktop), so the desktop renders what
   the module plays.
5. **SHIMMER's recorder rests outside SHIMMER** (NATURAL and BLOOM), the review's design.

Tape taper and HALL's held-tail share were **not** picked: leave them as built and drop their hooks.

Each sound change gets its SPEC changelog line (one v1.0.81 entry, as v1.0.80 bundled three) and an ADR (or an
amendment where it refines one); then `IV_GOLDEN_UPDATE="v1.0.81: ..." build-port/iv_test_golden`. CPU items that
change bits (ABSORB_EXP is ~-123 dB, SHIMMER_POLY ~-76 dB) are named in the changelog with their measured difference.

## SHIMMER's level across SPACEs: a page, not yet a port
The review measured the octave 7 dB stronger against the note in CANYON than PLATE or HALL at full DEPTH, **on one
test tone**. First measure it properly on music (keys, pad, voice, stabs) at DEPTH 9 o'clock, noon and full, in each
SPACE: the octave's level against the note, K-weighted. Find where CANYON's extra comes from (research before
designing: the send, the tank's gain on the octave, the long delays). Then build a desktop-only hook (`IV_SHIMMER_*`,
off = the same bits) that brings CANYON in line, and a **decision page** `renders/shimmer_level/` in the main checkout
(`IV_PAGES_ROOT=/Users/jesse/Documents/Sites/sublustris-versio`, `IV_RENDER=<worktree>/build-port/iv_render`): per
card A (as built, i.e. with items 1-5 in) vs B (CANYON matched to PLATE/HALL), maybe C (half way), level-matched on
the whole wet, with pick buttons, keys/pad/voice/stabs at two DEPTHs, plus one PLATE and one HALL card as a reference
the owner can compare against. Confirm every B differs from A. Don't start a page server.

## Where you work
- Worktree `/Users/jesse/Documents/Sites/sublustris-versio/.claude/worktrees/port-fable`, branch `claude/port-fable`,
  made off `beta/player-feedback` at `4f6f950`. Commit only there, explicit paths, never `-a` / `-am`; check
  `git status --short` first. End messages with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
  Never push, never merge into the beta (the orchestrator does that with the owner's OK), never publish.
- Build dir `build-port/` in the worktree. **Never touch, delete or recreate the main checkout's `build/`.**
- First: `python3 tools/make_stimulus.py`. Python tools that need numpy: the main checkout's `.venv/bin/python`.
- Firmware: `export PATH="$HOME/.local/arm-gnu-toolchain/bin:$PATH"`;
  `make -C firmware all-variants LIBDAISY_DIR=/Users/jesse/Documents/Sites/sublustris-versio/libs/libDaisy`. Delete
  the worktree's `firmware/build` before the size you report (`make clean` isn't proof).
- No `auval`, no killing audio processes, no AU cache resets, no plugin install.
- Pages ~2 GB at most. `ls` is eza (use `/bin/ls`); list `rm` targets literally.

## Gates (quote each)
- ctest summary from a log file: `ctest --test-dir build-port > build-port/ctest.log 2>&1; grep 'tests passed' build-port/ctest.log`
  ("100% tests passed out of N"; note N; the plugin may not build here).
- `tools/same_render.py` against a `4f6f950` renderer
  (`/private/tmp/claude-501/-Users-jesse-Documents-Sites-sublustris-versio/93d6ad72-0922-40f4-ba03-04d1e7fe1605/scratchpad/ref/build/iv_render`
  is one, already built): this time cases **will** differ; list which and by how much, and show that the cases the
  picks don't touch (HALL with MOTION at or left of noon outside SHIMMER, for example) are the same or differ only by
  ABSORB_EXP's ~-123 dB.
- Energy checks (`tools/pages/energy_check.py`) and ten-minute infinite holds per SPACE on the final build; a 1 ms-frame
  click check across MOTION right sweeps, and flips into and out of SHIMMER (the recorder resting must not click).
- **Flash:** release must stay ≤ 112,640 B (v1.0.80: 112,236 B, 404 B left). Report release, m0test and profile. If it
  doesn't fit, stop and report what each item costs (`nm -S` diffs) rather than trimming something else.
- **A lap build for the owner:** the profile variant of the final v1.0.81, copied to the main checkout's `dist/` under
  a unique name (e.g. `dist/lap-v1.0.81-<sha>/sublustris_versio_profile.bin`, never `firmware/build`), plus the
  matching release `.bin` beside it. Say which lap lines should move (NATURAL/BLOOM lines from the recorder resting,
  every line from ABSORB_EXP, SHIMMER lines from SHIMMER_POLY) and by about how much.

## What to send back
A short report: what changed (file:line), the SPEC line and ADR numbers, the gate numbers (ctest line, same_render
summary, energy and click results, three firmware sizes), commits, the `dist/` paths for the lap, the SHIMMER
measurement (where CANYON's extra comes from) and the page path with its cards, what you couldn't check, and
questions for the owner as musical choices. No raw logs.
