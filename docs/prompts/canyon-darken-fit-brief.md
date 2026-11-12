# Brief: fit the owner's CANYON pick C ("mellow and wear") into flash, as a built-in v1.0.82 candidate

*Written 12 Nov 2026 by the orchestrating session.*

## The goal, in the owner's words
On `renders/canyon_darken` the owner picked **C, "mellow and wear", on all seven cards** (listened level-matched):
CANYON endless keeps its lows for ever, a held tail's highs slowly mellow (B: PLATE/HALL's v1.0.58 top mellowing
turned on for CANYON), and while you play, old highs wear away keyed to how hard you play (~10 s at full level).
It must go on the module, but built in as prototyped it costs **+416 B** and the release has **60 B** left
(112,580 of 112,640 B): 356 B over. B alone frees 8 B.

## Read first
`CLAUDE.md`, `docs/orchestrator.md`, `CONTEXT.md`, your branch's commits 3365835 and 7905e4c (the prototype, the page
script `tools/pages/canyon_darken.py` and its README), its brief `docs/prompts/canyon-darken-brief.md`,
`firmware/README.md` (flash techniques: `IV_SIZE_OPT`, `IV_NOINLINE`), memory notes on flash: one `std::tan` cost
2.7 KB; reuse maths already linked. `docs/research/review-2026-10-29.md` and the Fable review
(`.claude/worktrees/fable-review/docs/research/fable-review-2026-11-12.md`) may list size savings.

## What to do
1. **A lean C that sounds the same.** Rework C's code for size: e.g. an amplitude key without the log (a square of
   the level is close to ((dBFS+42)/28)² over its range), the key folded into an existing follower
   (`trackBrightness`, the tank level, the quiet detector: the Engine already follows the input level several
   ways), the hold ramp shared with an existing glide, the high-band loss folded into the endless-top rate the Fdn
   already takes (`setEndlessTop` / `absShared`), constants inlined. It must render within a hair of the page's C:
   per card, the lows/highs numbers the page printed within 0.5 dB, no new clicks (1 ms-frame check across playing
   and stopping), and A/B listening-equivalent. Report the bytes.
2. **If it still doesn't fit, find bit-identical size savings elsewhere** (`nm -S --size-sort` on the release ELF,
   dead code, duplicated helpers, out-of-lining cold code with `IV_NOINLINE`, tables) until C fits with **at least
   ~40 B spare**, since a FREEZE-after-flip fix is being built on another branch and needs room too. Bit-identical
   = `tools/same_render.py` SAME n/n and the CPU not worse (cold paths only; no hot-loop changes). If you can't get
   there, stop and report the options with their bytes; don't trim anything audible.
3. **Build it in** on this branch: C (with B) as the default for CANYON endless, hooks removed, as a v1.0.82
   candidate. Desktop and firmware render the same. SPEC changelog line (v1.0.82), ADR 0008 amended (CANYON gets the
   held mellowing; the played highs' wear) and ADR 0022 if its "MASSIVE keeps its darkening" note changes; next
   free ADR number 0060 if a new one is cleaner. `IV_GOLDEN_UPDATE="v1.0.82: ..." build-fit/iv_test_golden`.
4. Make-up: the page notes C sits 2.0-2.5 LU under A on bright cards, and the owner listened level-matched. Don't
   add make-up; just measure and report it, so I can ask the owner.

## Where you work
- Worktree `/Users/jesse/Documents/Sites/sublustris-versio/.claude/worktrees/canyon-darken-fit`, branch
  `proto/canyon-darken-fit`, made off `proto/canyon-darken` at 7905e4c (itself on v1.0.81, 3b77392). Commit only
  there, explicit paths, never `-a`/`-am`; `git status --short` first. End messages with
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Never push, merge or publish.
- Build dir `build-fit/`. **Never touch, delete or recreate the main checkout's `build/`.**
- First `python3 tools/make_stimulus.py`. Numpy: the main checkout's `.venv/bin/python`.
- Firmware: `export PATH="$HOME/.local/arm-gnu-toolchain/bin:$PATH"`;
  `make -C firmware all-variants LIBDAISY_DIR=/Users/jesse/Documents/Sites/sublustris-versio/libs/libDaisy`
  (don't init submodules). Delete the worktree's `firmware/build` before sizes you report.
- No `auval`, no killing audio processes, no plugin install. `ls` is eza (`/bin/ls`); literal `rm` targets.
  Disk ~2 GB. Another agent works in `.claude/worktrees/flip-freeze` (the morph / freeze code); stay out of it.

## Gates (quote each)
ctest "100% tests passed out of N" from a log file; SAME n/n for the size savings (against 3b77392's renderer) and,
for C built in, which cases differ (only CANYON endless should) and by how much; energy checks
(`tools/pages/energy_check.py`) and ten-minute CANYON holds; click check; three firmware sizes, release ≤ 112,600 B.
A profile build of the final candidate in the main checkout's `dist/lap-v1.0.82-<sha>/` (profile + release .bin),
with which lap lines should move (CANYON endless lines, by about how much).

## What to send back
A short report: the lean C (file:line) and how close it is to the page's C, each size saving with its bytes, the
final sizes, the gates, the make-up measurement, commits, the `dist/` paths, what you couldn't check, questions for
the owner as musical choices. No raw logs.
