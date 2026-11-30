# Brief: a fix for FREEZE pressed right after a SPACE flip (v1.0.81)

*Written 12 Nov 2026 by the orchestrating session.*

## The goal, in the owner's words
On the rack, v1.0.81: "I did hear one crackle but it was hard to reproduce. It involved moving from canyon to plate
or back, whilst quickly pressing freeze, then unfreezing and quickly turning size from one extreme to the other."
Asked, the crackle came around the FREEZE right after the flip; the direction is unknown. The owner now says:
"Look for a fix for pressing freeze right after a flip." A crackle on the module is an overload (a late block).

## What's measured (read these first)
- `docs/research/m3-v1081-atflip-lap.log` (47 lines, 0 late): the worst line is
  `SPACE CANYON->PLATE ATFLIP S2 ... FRZ +100 ms UNFRZ +120 ms` at **98.4 %** (max at 937 ms, still 98.4 % after
  0.5 s); +150 ms is 97.2 %, +220 ms 95.8 %, +350 ms 96.0 %, +50 ms 89.8 %. Drops start near 99 %, so this is
  ~0.6 points from crackling. Read every line, including PLATE->CANYON and the SIZE-sweep ones, and find which
  stages overlap at that moment (memory: "late blocks name the stage": identical counts = one stage's length).
- The lap build: branch `proto/lap-v1081-atflip` (2812c34), its lap lines and tags in the firmware's profile code.
- An earlier attempt: `proto/unfreeze-reshape` 3bfeb76 ("a freeze during a morph: the twin waits until the old
  tank has gone, as in a reshape, starting then if still frozen") with `docs/research/m3-freeze-at-flip-lap.log`,
  `unfreeze-size-2026-11-10.md`, `flipflick-landing-2026-11-11.md`. Find out why it wasn't shipped and whether it
  still applies to v1.0.81 (the flip-flick landing work changed the morph since).
- `firmware/README.md` (variants, profiling), `CONTEXT.md` for the terms (morph, twin, reshape, freeze).

## What to do
1. Explain in plain words what the module is doing in the ~1 s after a CANYON->PLATE flip with FREEZE at +100 ms
   that makes it the costliest moment (which stages run at once).
2. Design the smallest fix that takes the peak down by at least ~3 points without changing how the flip, freeze
   or unfreeze sound (or, if it must change, by as little as possible: say how it differs, measured on the
   desktop). Prefer deferring or staggering work over removing it. Research how the codebase already avoids such
   overlaps (reshape, the flip-flick landing) and reuse it.
3. Desktop: renders for every gesture in the ATFLIP set, the fix vs 3b77392; any difference listed with its size
   (dB, where, how long). `tools/same_render.py` against a 3b77392 renderer: everything outside the affected
   gestures SAME. 1 ms-frame click check on the affected gestures.
4. Flash: release must stay ≤ 112,640 B; v1.0.81 is 112,580 B (60 B left), and the owner's CANYON pick (being
   fitted on another branch) needs room too, so **the fewer bytes the better**: report the cost exactly (`nm -S`).
5. **A lap build for the owner**: the ATFLIP lap (all 47 lines, same tags pattern, new tag e.g.
   `[V1081-FLIPFIX]`) on the fix, profile variant copied to the main checkout's
   `dist/lap-v1.0.81-flipfix-<sha>/sublustris_versio_profile.bin` plus the matching release `.bin` beside it
   (memory "profile builds in dist/": never `firmware/build`). Say which lines should move and by how much.
   If the fix needs no lap to be judged (it can't: desktop timing is not the module), say what to look for.

## Where you work
- Worktree `/Users/jesse/Documents/Sites/sublustris-versio/.claude/worktrees/flip-freeze`, branch `proto/flip-freeze`,
  made off `claude/port-fable` at 3b77392. Commit only there, explicit paths, never `-a`/`-am`; `git status --short`
  first. End messages with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Never push, merge or publish.
  For the lap lines, make a second branch off your fix (e.g. `proto/lap-flipfix`), as 2812c34 was made.
- Build dir `build-flip/`. **Never touch, delete or recreate the main checkout's `build/`.**
- First `python3 tools/make_stimulus.py`. Numpy: the main checkout's `.venv/bin/python`.
- Firmware: `export PATH="$HOME/.local/arm-gnu-toolchain/bin:$PATH"`;
  `make -C firmware all-variants LIBDAISY_DIR=/Users/jesse/Documents/Sites/sublustris-versio/libs/libDaisy`
  (don't init submodules). Delete the worktree's `firmware/build` before sizes you report.
- No `auval`, no killing audio processes, no plugin install. `ls` is eza (`/bin/ls`); literal `rm` targets.
- Another agent is working in `.claude/worktrees/canyon-darken-fit` on `Engine.cpp`'s CANYON endless code; stay
  out of that worktree.

## Gates (quote each)
ctest "100% tests passed out of N" from a log file; SAME n/n (and the list of differing cases with sizes); click
check; energy check if the loop changes; three firmware sizes.

## What to send back
A short report: the cause in plain words, the fix (file:line) and how it follows existing code, desktop
differences, the gates, the flash cost, commits, the `dist/` paths and which lap lines should move, what you
couldn't check, questions for the owner as musical choices. No raw logs.
