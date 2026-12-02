# Handoff

**Written:** 3 Dec 2026, end of session 23 (1-3 Dec 2026).

- **DIFFUSE, a Modwiggler player's request** ("replace WEAR with DIFFUSE… ice cold reverbs"), went from an idea to a test firmware on the owner's module. Everything is on unpushed `proto/` branches; nothing changed in the shipped sound.
  - Five listening pages: `renders/diffuse`, `diffuse_demos`, `diffuse2`, `diffuse3`, `diffuse4`.
  - The cold test build: `dist/diffuse-test-bec5c54/`. It lapped clean, and the owner flashed it and is playing it.
  - The owner is "really enjoying" v3's melting echoes (`renders/diffuse3`). They asked for closer gaps, which is `renders/diffuse4`, waiting for their picks.
- **The Modwiggler reply is posted** (DIFFUSE, plus custom panels and a call for interest). The v1.0.86 update post went out earlier.
- **Custom panel research** (the owner's, from Dia) is saved in `docs/research/custom-panels-2026-12-02.md`.
- **Session start:** a clean-up (~8 GB, the old worktrees removed), and v1.0.86 installed in Ableton.

- **ADR 0065 (3 Dec): the cold flavour is Diffusio.** One codebase behind `COLD_DIFFUSE`, its own release schedule (betas first), a WEAR/DIFFUSE switch inside the plugin; the low end chosen after `renders/diffuse4`.

Start with `/session-start`.

**Update, 3 Dec (session 24, overnight):** the owner picked 25 ms as the fastest gap on `renders/diffuse4`, a top end longer than 190 ms (300 ms), louder and longer repeats fully left, and no ping-pong (ADR 0065). The **Diffusio test firmware is ready: `dist/diffusio-test-bc794e8/`** (`proto/diffusio-fw`, worktree `.claude/worktrees/diffusio-fw`, tip `b3d696a` = `bc794e8` plus its research section). Cold release 112,612 B (28 B left), cold profile 128,084 B; the echo line in half floats. I rebuilt it clean: byte-identical to dist (the profile differs only in its commit label), the normal release identical to v1.0.86. **Start here instead:** the owner flashes it, plays it and laps it; their answers to the three questions in TASKS' DIFFUSE item. The section below is from session 23.


## Where things stand

| Milestone | State |
|---|---|
| Spec | v1.0.86 on `main` (ADRs through 0064). No `beta/` branches, no open PRs |
| M0 | Passed (25 Oct) |
| M1/M4-M8 | Built and listened |
| M2 | Plugin installed `917cc37` (v1.0.86), 1 Dec; AU check passed |
| M3 | The module runs the cold DIFFUSE test build `bec5c54` (not a release). Its lap was clean: 54 lines, worst 98.2 %, 0 late (`docs/research/m3-diffuse-test-bec5c54-lap.log`). v1.0.86 lapped clean before (47 lines, 98.2 %) |
| M9 | v1.0.86 is Latest (30 Nov) |

**Git:**
- **main:** at the handoff commit, docs only since `97a01b4`: TASKS, research notes, the lap log and this handoff.
- **Pushed:** origin/main is at `0c57edd` (the wrap commit, 3 Dec, the owner's OK); only this line's fix-up after it is local.
- **Not pushed:** the handoff fix-up, ADR 0065 (Diffusio) with its TASKS line, and this note (`git log origin/main..main`); docs only.

## Start here

**Wait for the owner's notes on `renders/diffuse4`.** It tests closer echo gaps: 25 / 35 / 45 / 60 ms at DIFFUSE 0, plus 25 and 45 ms at 0.15, with the same melt.
- Their answers set SIZE's echo range. The agent's suggestion: 25 ms fully left to 190 ms fully right (`kEchoShortS` = 0.025, `kEchoSizeLn` = 2.03), which is two constants.
- Then, if they want it on the module, a v3 cold firmware. **It's ~1.4 KB over the flash budget as built**: 114,500 B with v2's taps and v3 both compiled in, against 112,640.
  - A port drops v2's Moorer taps (part of the cost).
  - It still needs ~1.4 KB found elsewhere first: memory "flash-libm-costs"; libDaisy built for size is an unpulled lever.
  - ITCM has 456 B left.
  - Lap it like `bec5c54`.

Then, in order:
1. The open questions from `renders/diffuse3`: louder or longer repeats fully left? Bounce left and right (double the echo memory)?
2. The owner's feel notes on the test build at the rack. HALL with SIZE past noon has a fade-in as DIFFUSE passes noon.
3. Watch the Modwiggler thread for panel interest and replies (screenshots; reddit is blocked in the pane).
4. Issue 2's thank-you reply (the owner's OK on the text).
5. The later items in TASKS' "Waiting on Claude".

## Waiting on Jesse

- Picks and notes on `renders/diffuse4`. The earlier DIFFUSE pages are references; none of them needs picks now.
- How the test build feels at the rack.
- Pushing main's docs commits.
- Whether to delete the earlier DIFFUSE pages (2.3 GB across `diffuse`, `diffuse_demos` and `diffuse2`; disk is at 14 GB free).
- Issue 2's reply; the three leftover branches (TASKS).

## In flight

**Nothing doing work.** Three stale wait loops from the old bass-fix checks (they match their own command line in `pgrep`, so they never end) may still show in the app's Background tasks; they only sleep, and the owner can stop them there. All three DIFFUSE agents finished. I reviewed each and re-ran SAME and the release `cmp` myself.

Branches and worktrees kept on purpose (prototypes, never pushed):

| Branch | Worktree | Tip | What it holds |
|---|---|---|---|
| `proto/diffuse` | `.claude/worktrees/diffuse` | `56ab2cf` | v1/v2, desktop hooks `IV_DIFFUSE`, `IV_DIFFUSE_V=2`, `IV_COLD`; `build-base/` is the reference renderer |
| `proto/diffuse-fw` | `.claude/worktrees/diffuse-fw` | `ceac711` | The cold firmware (`COLD_DIFFUSE=1` / `IV_COLD_DIFFUSE`); `build-cold/` renders exactly what the module runs |
| `proto/diffuse-echo` | `.claude/worktrees/diffuse-echo` | `3ce5522` | v3 melting echoes (`IV_DIFFUSE_ECHO=1`, `IV_ECHO_MS`), the newest; a v3 firmware continues here |

Each branch is built on the one before it. Research for all of it: `docs/research/diffuse-2026-12-02.md`, on the branches only, not on main.

Older leftovers: `claude/input-stop` (kept for `input_stop2`), `claude/rack-levels` and `proto/lap-v1082` (waiting on the owner's OK to remove).

The untracked `hardcopy.0` is a GNU screen hardcopy from 30 Nov, local only. The page server is on port 8766 serving main's `renders/` (http://192.168.1.30:8766/).

## Will bite

- **Flash:**
  - The release has **44 B** left.
  - The cold test build is 112,428 B (212 B left).
  - v3 is 1.4 KB over (see Start here).
  - D2 SRAM in the cold build is 98.7 % full; the echo line and the cloud share one block.
- **CPU:** the cold build's worst lap line is 98.2 %: PLATE→CANYON flips at DIFFUSE fully right, the same as v1.0.86's worst.
- **Checking cold SAME:** compare the cold renderers with `IV_DIFFUSE_ECHO` **unset**. With it set, the DIFFUSE-0 cases differ by design: 46 of 60 differ.
- **Disk:** 14 GB free. Each DIFFUSE page is 0.4-0.7 GB.
- **Site demo sources** for pages are built in two runs (`01 03 06 07 08 10 09`, then `02 05`; `docs/minisite/tools/demos/build_sources.py`). They were in this session's scratchpad, which is gone next session: rebuild them before reusing.
- **`screen -L` flushes late:** an old timestamp right after a lap starts isn't a fault (memory "watching-a-lap").

## Gates

- **main:** no code has changed since `97a01b4`; only docs since.
  - ctest: "100% tests passed out of 32" (`build/ctest.log`, 30 Nov).
  - Firmware (1 Dec, unchanged since):

    | Variant | Bytes | Left |
    |---|---|---|
    | release | 112,596 B | 44 B under the 112,640 budget |
    | m0test | 83,556 B | |
    | profile | 127,280 B | of 131,072 |

    Each prototype worktree's release `.bin` was re-built and `cmp`-identical to `dist/release/v1.0.86-917cc37/`, most recently in `diffuse-echo` at `af040bf` (3 Dec).
- **Prototype branches** (my re-runs):
  - SAME 60/60 normal against `build-base` at `56ab2cf`, `bec5c54`, `af040bf` and `3ce5522`.
  - Cold with the hook unset against `build-cold`: SAME 60/60 at `af040bf` and `3ce5522`.
  - ctest 100 % of 31 (plugin off) in each.
- **Plugin installed:** `917cc37` (v1.0.86), which matches main's sound.

## Where to look

- `docs/TASKS.md`: "Last updated", the DIFFUSE item in "Waiting on Claude".
- `.claude/worktrees/diffuse-echo/docs/research/diffuse-2026-12-02.md`: v1, v2, the firmware build, v3 and the closer gaps.
- `renders/diffuse4/README.txt` and `_verify.txt`.
- `dist/diffuse-test-bec5c54/README.txt`.
- `docs/research/m3-diffuse-test-bec5c54-lap.log`.
