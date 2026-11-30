# Handoff

**Written:** 1 Dec 2026, end of session 22 (28 Nov-1 Dec 2026).

- **v1.0.86 is released as Latest** (30 Nov, the owner's OK), from main `917cc37`: https://github.com/jeffebauer/sublustris-versio/releases/tag/v1.0.86. `v1.0.86-beta.1` came first. PR 1 (`beta/player-feedback`) is merged into main.
- **What v1.0.86 carries since v1.0.68:**
  - v1.0.83: the rumble and headroom fixes (ADR 0061).
  - v1.0.84: HALL up front and bass C2 (ADR 0062).
  - v1.0.85: the freeze let-go eases in.
  - v1.0.86: HALL drift D (ADR 0064). The floor runs at a quarter pace, with an onset ease; it was the owner's pick on all 9 cards of `renders/hall_motion2`.
- **Lapped clean on the module:** 47 lines, worst 98.2 %, 0 late blocks (`docs/research/m3-v1086-lap47.log`). The owner listened at the rack: "flashed and sounding good".
- **The site shows v1.0.86** (`site/src/data/release.json`, updated by hand), with the demos re-rendered on it. The drone is now 09, and the guitar is 10 with WEAR up and back (the owner's pick on `renders/demos_v1086`).
- **A Modwiggler post is drafted** in BBCode: `dist/v1.0.86-modwiggler-post.txt`. The owner posts it.
- **TASKS is tidied for the release**, with a new memory: "full release steps".

Start with `/session-start`.

## Where things stand

| Milestone | State |
|---|---|
| Spec | v1.0.86 on `main` (ADRs through 0064). No beta branch differs from main; no open PRs |
| M0 | Passed (25 Oct) |
| M1/M4-M8 | Built and listened |
| M2 | Plugin installed `4140997` (v1.0.68), 3 Nov; v1.0.86 not installed |
| M3 | v1.0.86 lapped clean (47 lines, worst 98.2 %, 0 late); the module runs the v1.0.86 lap build `dist/lap47-v1.0.86-1ebefdc/` (unsure whether the owner reflashed the release build since; same sound) |
| M9 | v1.0.86 Latest (30 Nov); newest pre-release `v1.0.86-beta.1` |

**Git:**
- **Pushed:** main is at `97a01b4`, and origin/main has it.
- **Not pushed:** this wrap's commit (TASKS and the handoff) is committed on main but not pushed.
- **`beta/player-feedback`:** at `29e9dc2`, pushed and merged.

## Start here

**Close [issue 2](https://github.com/jeffebauer/sublustris-versio/issues/2) with a thank-you to chriisu.** The full release has shipped, but the reply needs the owner's OK on its text.

Then, in order:
1. **The old worktrees and branches** (`docs/TASKS.md`), with the owner's OK. Pages, lap builds, worktree build folders and scratch were deleted on 1 Dec; 25 GB free.
   - Copy `docs/research/plateau-compare-2026-11-29.md` from `proto/plateau-compare` to main before removing that worktree.
   - Archive the session's nested sessions, if any are still listed.
2. **Install v1.0.86 in Ableton** when the owner says so: `tools/install_plugin.sh 97a01b4`, then the "Plugin installed" line.
3. **Later items in "Waiting on Claude"** (`docs/TASKS.md`):
   - Endless PLATE drains under SIZE moves.
   - The output LEDs' scale question.
   - The "juddery" CANYON note.
   - Plateau's two untried suggestions.
   - The housekeeping list.

## Waiting on Jesse

- Posting the Modwiggler update (`dist/v1.0.86-modwiggler-post.txt`). An open question: add a thank-you for danishchairs and dubsackdude?
- Whether to push this wrap's commit. It's docs only, so the site doesn't rebuild.
- The clean-up list, the plugin install, and issue 2's reply.
- The rest is in `docs/TASKS.md` ("To do").

## In flight

**Nothing running.** Every subagent this session finished, and each was reviewed and re-gated.

The worktrees and branches below are kept only because their deletion waits on the owner's clean-up OK (listed in TASKS). Every one's work is released or overtaken, except:
- `proto/plateau-compare`: its research note isn't on main.
- `claude/input-stop`: `input_stop2`, to re-render.

The untracked `hardcopy.0` in the main checkout is a GNU screen hardcopy of a lap log, from 30 Nov 08:24. It's local only and not committed.

The page server runs on port 8766 and serves main's `renders/`. The Mac's address is now http://192.168.1.30:8766/ (the IP changed on 30 Nov).

## Will bite

- **Flash:** the release is 112,596 B, so only **44 B** are left. The profile build is 127,280 B (97 %).
  - Any Core change needs bytes freed first (memory "flash-libm-costs").
  - The lever not yet pulled is libDaisy built for size.
- **The HALL↔CANYON flip statistic doubled in v1.0.86's tests,** with no clicks. Demo 02's wet came out 1-2 dB louder; the site is level-matched.
- **`tools/make_release.sh --publish` doesn't edit the site.** Update `site/src/data/release.json` by hand (memory "full release steps").
- **`LIBDAISY_DIR` goes on the make command line in worktrees,** and firmware sizes need a deleted `firmware/build`.

## Gates

**main, at `97a01b4`:**
- **ctest:** "100% tests passed out of 32" (`build/ctest.log`, 30 Nov 18:36). It ran after the merges. The only commit since, `97a01b4`, changes no code (release.json and TASKS).
- **Firmware:** a clean `make -C firmware all-variants`, run on 1 Dec.

  | Variant | Bytes | Share | Limit |
  |---|---|---|---|
  | release | 112,596 B | 44 B left | 112,640 B budget |
  | m0test | 83,556 B | 63 % | 131,072 B |
  | profile | 127,280 B | 97 % | 131,072 B |

  The release is byte-identical to the published v1.0.86 firmware.
- **Plugin installed:** `4140997` (v1.0.68), against main's `97a01b4` (v1.0.86).

## Where to look

- `docs/TASKS.md`: "To do" and "Waiting on Claude"
- `docs/adr/0064-hall-slow-drift.md`
- `SPEC.md`'s changelog, v1.0.83-v1.0.86
- `docs/research/m3-v1086-lap47.log`
