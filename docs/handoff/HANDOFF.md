# Handoff

**Written:** 30 Nov 2026, a checkpoint in the session after 21 (28-30 Nov 2026).

- **v1.0.82's full release is held** (owner, 29 Nov: "Everything before publishing", "Wait for the fix") for the sub-rumble they felt in the Shimmer demo and the limiter's crackle.
- **v1.0.83** (ADR 0061), the owner's D picks on `renders/sub_rumble` and `renders/headroom`:
  - The saturation's offset comes off at the source (a 40 Hz mean) and the wet gets a 20 Hz high-pass.
  - Look-ahead limiter, loop clip 6 dB up, and a slow leveler above −12 dBFS.
  - Merged into `beta/player-feedback` as `1e0a143`, with the owner's yes.
- **Plateau comparison** (`renders/plateau_compare`, a reference page; `proto/plateau-compare` `f727942`, five suggestions in `docs/research/plateau-compare-2026-11-29.md`). Two suggestions became picks:
  - HALL up front: **P, E eased on long tails**, on all cards of `renders/hall_front` and `renders/hall_front_ease`.
  - The bass build-up: **C2**, the Neve x² eased off past a 2.3 s tail, on all 7 cards of `renders/bass_fix`.
- **v1.0.84** (ADR 0062) ports both picks on `claude/port-hall-bass` `6f3376e`. It's not merged into the beta.
- **The listening material's piano** is now VCSL's Steinway B (CC0); `claude/real-piano` is merged into main.

Start with `/session-start`.

## Where things stand

| Milestone | State |
|---|---|
| Spec | `main` at v1.0.68. `beta/player-feedback` at v1.0.83 (`1e0a143`, PR 1 open). `claude/port-hall-bass` at v1.0.84 (`6f3376e`, not merged). ADRs 0059-0062 live on those branches, not on main |
| M0 | Passed (25 Oct) |
| M1/M4-M8 | Built and listened |
| M2 | Plugin installed `4140997` (v1.0.68), 3 Nov; nothing later installed |
| M3 | v1.0.83's lap build is in `dist/lap-v1.0.83-1e0a143/` and hasn't been lapped. Neither v1.0.83 nor v1.0.84 is lapped. What's on the module now: unsure (last known was beta 3, v1.0.82) |
| M9 | v1.0.68 Latest; `v1.0.82-beta.1` the newest pre-release (28 Nov) |

**Branch state:**
- **main:** `2b91612` plus this checkpoint's commit, 25 commits ahead of origin and not pushed. Those commits are TASKS lines and the real-piano merge (tools only; no Core change).
- **`beta/player-feedback`:** `1e0a143`, 8 ahead of origin and not pushed. It carries the release docs (`5da8c46`) and v1.0.83.

## Start here

**Ask the owner whether to merge v1.0.84 (`claude/port-hall-bass` `6f3376e`) into `beta/player-feedback`, or to lap v1.0.83 first.** The question went to them on 30 Nov with no answer yet.
- **If they say merge:**
  - Merge it in the beta worktree and re-run the gates from a clean `firmware/build`.
  - Make a v1.0.84 lap build in `dist/` (memory "profile builds in dist").
- **If they say lap first:** read their `screenlog.0` lap of `dist/lap-v1.0.83-1e0a143/` (memory "watching a lap").

Then, in order:
1. The rack listen on the final build: CANYON's long tails (C2), playing hot (the limiter and leveler), and HALL's front.
2. Re-render the site demos on the final build. Make the caption edits for 07 ("while its lows stay full") and 09 ("soon narrows"). The owner re-listens to 03's mix.
3. The read-me notes draft and the site changelog entry, with its date, both on the beta. The owner OKs the notes. Then a beta (`tools/make_release.sh --beta`, from the beta worktree).
4. With the owner's OK: merge PR 1 into main, push, `tools/make_release.sh --publish`, then `site/src/data/release.json`.
5. Later and separate:
   - Endless PLATE drains about 48 dB under constant SIZE moves (PLATE's SIZE crossfade; v1.0.82 does the same).
   - The LED scale question (yellow from −12 dBFS, maybe 6 dB up).
   - The manual's twin "about 8 dB under" line may now be about 6.7 dB at DECAY 0.5.

## Waiting on Jesse

- The v1.0.84 merge question above.
- The CPU lap(s) at the rack, and the rack listen.
- Pushing main (25 commits) and the beta (8 commits).
- **A clean-up list to OK** (the project file needs the owner's OK to delete):
  - **Worktrees whose branch is merged:** `real-piano` (into main); `port-headroom`, `headroom`, `sub-rumble`, `v1082` (into the beta).
  - **`headroom-fit`:** merged, but it holds 5 untracked logs.
  - **Older worktrees:** `release` (detached at `2db5ac6`), `v1082-demos`, `fable-review`, `radio-return`.
  - **Pages:**

    | Page | Size |
    |---|---|
    | `renders/plateau_compare` | 1.1 GB |
    | `hall_front` | 460 MB |
    | `headroom` | 426 MB |
    | `bass_fix` | 416 MB |
    | `sub_rumble` | 358 MB |
    | `radio_return` | 262 MB |
    | `hall_front_ease` | 160 MB |

  - **Older lap builds:** `dist/lap-v1.0.82-*`.
  - **Disk:** 19 GB free (96 %).
- The rest is in `docs/TASKS.md` ("At the rack", "Waiting on Claude").

## In flight

**Nothing running.** Every subagent this session finished, and I reviewed and re-gated each:
- the headroom fit and port;
- Plateau;
- the bass investigation and page;
- the HALL front prototype, fit and ease page;
- the real piano;
- the v1.0.84 port.

**Kept on purpose:**
- `claude/port-hall-bass` (worktree `port-hall-bass`): v1.0.84, waiting on the merge question.
- `proto/hall-front` `bbf7028` and `proto/bass-buildup` `1f3a115`: the prototypes v1.0.84 was merged from, kept until v1.0.84 is in the beta.
- `proto/plateau-compare` `f727942`: its research note isn't on main yet.
- `beta/player-feedback` (worktree `beta`).

The page server runs on port 8766, serving main's `renders/` at http://192.168.1.93:8766/. Unsure whether it's still running.

## Will bite

- **Flash: v1.0.84's release is 112,628 B, 12 B under budget.** The profile build is 127,304 B, 97 %. Any further change needs bytes freed first (memory "flash-libm-costs").
- **CPU is unlapped since v1.0.82.**
  - v1.0.83 adds about +0.3 % by estimate, and v1.0.84 about +0.2 % on top.
  - `Fdn::runFront` runs from flash (-Os, IV_FLASH_OS) and CANYON runs it too, so the real cost may beat the estimate.
  - v1.0.82's worst line was 97.7 %.
- **v1.0.84 makes a frozen HALL pad at short DECAY 1.6-2.4 dB quieter** (the front's loudness trim). No page played it; check it at the rack listen.
- **`same_render` can read DIFFER at ~1e-7 from desktop `powf`** against `k*k` (memory "desktop powf vs k*k").
- **`LIBDAISY_DIR` goes on the make command line in worktrees**, and firmware sizes need a deleted `firmware/build` (memory "firmware clean rebuild").
- **`make_material.py`'s CC0 path** resolves from the home folder, so it runs from worktrees. The piano needs `test_audio/demo_sources/vcsl_steinway` (or `$IV_PIANO_DIR`).

## Gates

**`claude/port-hall-bass`, at `6f3376e`** (v1.0.84; my re-run, 30 Nov):
- ctest: "100% tests passed out of 31".
- Firmware (clean build):

  | Variant | Bytes | Share |
  |---|---|---|
  | release | 112,628 B | 99.99 %, 12 B left |
  | m0test | 83,556 B | |
  | profile | 127,304 B | 97 % |

- SAME 60/60 against each prototype.

**`beta/player-feedback`, at `1e0a143`** (v1.0.83):
- 100 % of 31.
- Release 112,380 B and profile 127,032 B: the sizes of the files in `dist/lap-v1.0.83-1e0a143/`, the lap build.

**`main`, at `2b91612`:** not re-run since `01d7752` (100 % of 24; release 111,828 B). There's no Core change since, only tools and docs.

**Plugin installed:** `4140997` (v1.0.68), against main's HEAD `2b91612`.

## Where to look

- `docs/TASKS.md` ("Waiting on Claude", the full v1.0.82 release)
- `docs/adr/0061-*` and `0062-*` on `claude/port-hall-bass`
- `SPEC.md` changelog lines v1.0.83 and v1.0.84 on `claude/port-hall-bass`
- `docs/research/plateau-compare-2026-11-29.md`, `bass-buildup-2026-11-29.md`, `hall-front-2026-11-29.md` (on their proto branches)
