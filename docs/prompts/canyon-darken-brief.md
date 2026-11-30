# Brief: CANYON endless, highs that slowly darken instead of turning over (page renders/canyon_darken)

*Written 12 Nov 2026 by the orchestrating session.*

## The goal, in the owner's words
"If I play in notes with a higher frequency, they build up and never go until I reduce the decay." The turnover
prototype (`proto/canyon-turnover`, 060fa33, page `renders/canyon_turnover`) answered by letting new notes replace
old ones across the whole spectrum; the owner listened and said: "it isn't sounding as endless anymore, especially
when highs remove the lows. Given this is more about preventing high-end build-up ... letting highs slowly darken
over time?" So: **the lows and body of CANYON's endless tail must stay endless; only the built-up highs give way.**
The owner picked two versions to hear, against A (as built):

- **B: PLATE/HALL's held-tail top mellowing (v1.0.58, ADR 0008 amended) turned on for CANYON.** Today
  `core/dsp/Engine.cpp` (around line 590) passes `fdn_.setEndlessTop(massive ? 0.0f : endlessTop)`; the comments in
  `core/params/SpaceVoicing.h` (around 300-320, `kEndlessTop*`, `kEndlessBright*`) and ADR 0008 say MASSIVE was left
  out to keep "its slow wash and ADR 0022's darkening". Read ADR 0022 and check the held-tail calm
  (`endlessCalm_`, `kEndlessCalmSeconds`) is not what you switch on: B is the top mellowing only, unless you find it
  can't work without it (say so). It scales with how bright the playing was, which suits the owner's complaint.
- **C: B plus a highs-only turnover while played.** Playing into CANYON endless slowly wears down the old *highs*
  only: extra loss above the loss shelf (the shelf CANYON's tank uses; find it, `kLossShelfHz` family), keyed to the
  playing as the turnover's C was (louder playing turns over faster, a handful of seconds, ~10 s, at full level),
  with the lows' loss unchanged so the lows hold for ever. Reuse what you can from 060fa33
  (`git show 060fa33 -- core host`: the key, its attack/release, the ramps that made it click-free), but the loss
  goes on the high shelf only, not the whole tank.

Both are desktop-only renderer hooks (`IV_DARKEN_*` env vars in `host/render/main.cpp`, setters on `Engine`, inside
`#ifndef IV_FIXED_VOICINGS`), off = the same bits. Research before designing: say in a line or two how an
established design limits high build-up in an infinite tail (Valhalla Supermassive / Eventide Blackhole style
feedback damping at 100 %, Dattorro's damping) and how C follows it.

## Read first
`CLAUDE.md`, `docs/orchestrator.md`, `CONTEXT.md`, ADRs 0008 and 0022, `docs/research/canyon-endless-turnover.md`
(the measured cause of the build-up and the sourced designs), the turnover commit 060fa33.

## The page: `renders/canyon_turnover`'s material, A / B / C
Decision page `renders/canyon_darken/` in the main checkout (`IV_PAGES_ROOT=/Users/jesse/Documents/Sites/sublustris-versio`,
`IV_RENDER=<worktree>/build-darken/iv_render`), pick buttons, CANYON endless, 100 % wet, the turnover page's cards
(melody moving key, soft-then-loud phrase over a held pad, one stray loud note into a held pad, drone held then let go)
plus **one bright card** (hats or a bright high melody over a pad, the owner's actual complaint) and **a long held
bright tail card** (play bright, stop, two minutes held) where B's mellowing shows. Real levels (no level-matching
unless C sits more than 1 dB under A while played; then add make-up as the turnover page did and say how much).
Per card in the notes, measured: the lows (below ~300 Hz) and the highs (above ~3 kHz) of the old material 10 s after
the change, A vs B vs C. **The lows must stay within 1 dB of A in B and C**; if they don't, fix it before the page
goes out. Confirm every B and C really differs from A (memory "verify voicing labels"). Don't start a page server.

## Where you work
- Worktree `/Users/jesse/Documents/Sites/sublustris-versio/.claude/worktrees/canyon-darken`, branch
  `proto/canyon-darken`, made off `claude/port-fable` at `3b77392` (v1.0.81 with the CANYON level pick). Commit only
  there, explicit paths, never `-a`/`-am`; check `git status --short` first. End messages with
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Never push, merge or publish.
- Build dir `build-darken/` in the worktree (`cmake -S . -B build-darken -G Ninja -DCMAKE_BUILD_TYPE=Release`; the
  plugin may not build, that's fine). **Never touch, delete or recreate the main checkout's `build/`.**
- First: `python3 tools/make_stimulus.py`. Numpy tools: the main checkout's `.venv/bin/python`.
- Firmware: `export PATH="$HOME/.local/arm-gnu-toolchain/bin:$PATH"`;
  `make -C firmware all-variants LIBDAISY_DIR=/Users/jesse/Documents/Sites/sublustris-versio/libs/libDaisy`
  (the worktree's submodules aren't initialised; don't init them). Delete the worktree's `firmware/build` first.
- No `auval`, no killing audio processes, no AU cache resets, no plugin install.
- Disk: ~2 GB at most. `ls` is eza (use `/bin/ls`); list `rm` targets literally.

## Gates (quote each)
- `ctest --test-dir build-darken > build-darken/ctest.log 2>&1; grep 'tests passed' build-darken/ctest.log`.
- `tools/same_render.py` hooks off against a 3b77392 renderer (build one at 3b77392 in a scratch dir, or use the
  worktree's own build before your change): `SAME n/n`.
- Firmware all-variants: byte-identical to 3b77392's (`cmp`), sizes quoted. Also measure **what B and C would cost in
  flash if built in** (a throwaway build with each made the default, `nm -S` / size diff; the release has 60 B left
  of 112,640 B): the owner needs to know which fits.
- Energy checks (`tools/pages/energy_check.py`), ten-minute infinite holds for B and C (level and spectrum: lows
  steady within 0.5 dB, highs settling, no growth), and a 1 ms-frame click check across the cards' changes and
  across playing / stopping in C.

## What to send back
A short report: what changed (file:line), the design in a few lines with its source, the gate numbers, the flash
cost of B and of C built in, the page path with its cards and the per-card lows/highs numbers, commits, what you
couldn't check, and questions for the owner as musical choices. No raw logs.
