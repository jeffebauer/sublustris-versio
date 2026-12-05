#!/usr/bin/env python3
"""Checks for renders/diffusio_fixes (proto/diffusio-fixes; docs/research/diffusio-rack-fixes-2026-12-03.md): the rack notes'
candidates are desktop hooks on the cold Renderer (IV_FIX_* and IV_ECHO_LEFT); these run them against 5d0c072's cold Renderer.

identity  the hooks unset: same_render's cases at their own DIFFUSE (the era key), at 0 and at 0.25, byte for byte.
energy    NATURAL, PLATE / HALL / CANYON x SIZE 0 / 0.6 / 1 x DECAY 0.5 / 0.95 x DIFFUSE 0 / 0.25 (DEPTH 0.1): 2 s of noise then
          28 s; levels in 0-4 / 4-8 / 16-30 s, the candidate against 5d0c072 (with the air off: the loop changes alone, and
          with it). Fails if a tail's fall from 4-8 s to 16-30 s is 0.5 dB shallower than 5d0c072's (unless both 16-30 s
          windows are under -100 dBFS), or the 16-30 s window is 1 dB over 5d0c072's.
holds     ten-minute endless holds (DECAY 1) and freezes (DECAY 0.75, frozen at 19 s), NATURAL, DIFFUSE 0 and noon, SIZE 0
          and noon, each SPACE, with the candidate: max - min under 3 dB from 60 s on, never 1 dB over the first minute's.
sweeps    1 ms click frames (> 3 kHz over their 2-4 ms neighbours, within 40 dB of the wet): SIZE 0 -> 0.45 -> 0 over 20 s
          (through S1's region; DIFFUSE 0) and DIFFUSE 0.3 -> 0.7 -> 0.3 (through noon; SIZE 0.2), each SPACE, on a steady
          chord, drum hits and held tones: the candidate against 5d0c072's same sweep. Fails 3 dB over it.

Usage: <main>/.venv/bin/python tools/pages/diffusio_fixes_checks.py <worktree cold iv_render> <5d0c072's cold iv_render>
       <tmp dir> "<candidate env: K=V;K=V>" [identity|energy|holds|sweeps|all]
"""
import importlib.util
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "pages"))
import diffuse_fw_checks as fw  # noqa: E402  (load, audible_clicks, chord, STIM, JOBS)
import diffuse3_checks as c3  # noqa: E402  (bp)
import diffusio_fw2_checks as f2  # noqa: E402  (stims)

spec = importlib.util.spec_from_file_location("same_render", ROOT / "tools" / "same_render.py")
same = importlib.util.module_from_spec(spec)
spec.loader.exec_module(same)

SR = 48000
SPACES = ("PLATE", "HALL", "MASSIVE")
AUDIBLE_DB = 40.0
FLOOR_DB = -100.0


def clean_env(extra):
    e = {k: v for k, v in os.environ.items() if not k.startswith("IV_")}
    e.update(extra or {})
    return e


def run(exe, stim, out, sets, auto=None, env=None, block=None):
    cmd = [str(exe), str(stim), str(out)]
    if block:
        cmd += ["--block", str(block)]
    for k, v in sets.items():
        cmd += ["--set", f"{k}={v}"]
    if auto:
        ap = str(out) + ".auto.json"
        with open(ap, "w") as f:
            json.dump(auto, f)
        cmd += ["--auto", ap]
    r = subprocess.run(cmd, capture_output=True, text=True, env=clean_env(env))
    if auto:
        os.unlink(ap)
    if r.returncode:
        raise RuntimeError(r.stderr[-300:])
    return r.stderr


def identity(new, old, tmp, env):
    stim = tmp / "stim.wav"
    same.write_stimulus(str(stim))
    jobs = []
    for d in (None, 0.0, 0.25):
        for name, sets, auto, block in same.cases():
            s = dict(sets)
            if d is not None:
                if "erasweep" in name:
                    continue
                s["era"] = d
            jobs.append((d, name, s, auto, block))

    def one(j):
        d, name, s, auto, block = j
        a, b = tmp / f"i_{name}_{d}.a.wav", tmp / f"i_{name}_{d}.b.wav"
        run(old, stim, a, s, auto, {}, block)
        run(new, stim, b, s, auto, {}, block)
        verdict, detail = same.compare(str(a), str(b))
        a.unlink()
        b.unlink()
        return d, name, verdict

    with ThreadPoolExecutor(fw.JOBS) as ex:
        res = list(ex.map(one, jobs))
    bad = 0
    for d in (None, 0.0, 0.25):
        rows = [r for r in res if r[0] == d]
        nd = [r[1] for r in rows if r[2] != "same"]
        bad += len(nd)
        print(f"identity, DIFFUSE {'as the case sets it' if d is None else d}: SAME {len(rows) - len(nd)}/{len(rows)}"
              + (f"  DIFFER: {', '.join(nd)}" if nd else ""))
    stim.unlink()
    return bad


def energy(new, old, tmp, env):
    rng = np.random.default_rng(3)
    burst = tmp / "burst.wav"
    x = np.zeros((int(30 * SR), 2))
    x[: 2 * SR] = 0.25 * rng.uniform(-1, 1, (2 * SR, 2))
    sf.write(str(burst), x.astype(np.float32), SR, subtype="FLOAT")
    grid = [(sp, sz, dc, d) for sp in SPACES for sz in (0.0, 0.6, 1.0) for dc in (0.5, 0.95) for d in (0.0, 0.25)]
    W = ((0, 4), (4, 8), (16, 30))
    loop_env = {k: v for k, v in env.items() if k != "IV_FIX_AIR"}

    def lv(exe, sets, tag, e):
        p = tmp / f"e_{tag}.wav"
        run(exe, burst, p, sets, None, e)
        y = fw.load(p)
        return [10 * np.log10(np.mean(y[a * SR: b * SR] ** 2) + 1e-20) for a, b in W], bool(np.isfinite(y).all())

    def one(g):
        sp, sz, dc, d = g
        sets = {"space": sp, "size": sz, "decay": dc, "mix": 1.0, "attack": "NATURAL", "time": 0.1, "era": d}
        tag = "_".join(map(str, g))
        o, _ = lv(old, sets, "o" + tag, {})
        n, ok = lv(new, sets, "n" + tag, env)
        lo, ok2 = lv(new, sets, "l" + tag, loop_env)
        return g, o, n, lo, ok and ok2

    with ThreadPoolExecutor(fw.JOBS) as ex:
        res = list(ex.map(one, grid))
    burst.unlink()
    bad = 0
    names = ("0-4 s", "4-8 s", "16-30 s")
    for label, idx in (("the loop changes alone (no air)", 3), ("the full candidate", 2)):
        dmin, dmax, fall = [99.0] * 3, [-99.0] * 3, -99.0
        for r in res:
            g, o, n, ok = r[0], r[1], r[idx], r[4]
            for k in range(3):
                dmin[k] = min(dmin[k], n[k] - o[k])
                dmax[k] = max(dmax[k], n[k] - o[k])
            f = (n[1] - n[2]) - (o[1] - o[2])
            if max(n[2], o[2]) < FLOOR_DB:
                f = 0.0
            fall = max(fall, -f)
            good = ok and -f < 0.5 and (n[2] <= o[2] + 1.0 or max(n[2], o[2]) < FLOOR_DB)
            bad += not good
            if not good:
                print(f"  FAIL energy ({label}) {g}: candidate {np.round(n, 2)} 5d0c072 {np.round(o, 2)}")
        print(f"energy, {label} ({len(res)} settings), against 5d0c072: "
              + ", ".join(f"{names[k]} {dmin[k]:+.2f} .. {dmax[k]:+.2f} dB" for k in range(3))
              + f"; the tail's fall (4-8 -> 16-30 s) at most {fall:.2f} dB shallower")
    return bad


def holds(new, old, tmp, env):
    rng = np.random.default_rng(7)
    hold = tmp / "hold.wav"
    h = np.zeros((int(620 * SR), 2))
    h[: int(20 * SR)] = 0.3 * rng.uniform(-1, 1, (int(20 * SR), 1))
    sf.write(str(hold), h.astype(np.float32), SR, subtype="FLOAT")
    jobs = [(sp, sz, d, k) for sp in SPACES for sz in (0.0, 0.5) for d in (0.0, 0.5) for k in ("endless", "freeze")]

    def one(j):
        sp, sz, d, kind = j
        sets = {"space": sp, "size": sz, "mix": 1.0, "era": d, "decay": 1.0, "attack": "NATURAL", "time": 0.1}
        auto = None
        if kind == "freeze":
            sets["decay"] = 0.75
            auto = {"buttons": [[19.0, 19.1]]}
        out = tmp / ("h_" + "_".join(map(str, j)) + ".wav")
        run(new, hold, out, sets, auto, env)
        y = fw.load(out)
        w = [20 * np.log10(np.sqrt(np.mean(y[n: n + 10 * SR] ** 2)) + 1e-12) for n in range(0, len(y) - 10 * SR + 1, 10 * SR)]
        return j, w[6], min(w[6:]), max(w[6:]), w[-1], bool(np.isfinite(y).all())

    with ThreadPoolExecutor(6) as ex:  # ten-minute WAVs are ~240 MB each
        res = list(ex.map(one, jobs))
    hold.unlink()
    bad = 0
    for (sp, sz, d, kind), first, lo, hi, last, ok in res:
        good = ok and hi - lo < 3.0 and hi <= first + 1.0 and lo > -60.0
        bad += not good
        print(f"hold {kind:7s} {sp:8s} SIZE {sz} DIFFUSE {d}: 1-10 min {lo:6.1f} .. {hi:6.1f} dBFS (spread {hi - lo:4.2f} dB; "
              f"minute 1 {first:6.1f}, the last 10 s {last:6.1f})  {'pass' if good else 'FAIL'}")
    return bad


def sweeps(new, old, tmp, env):
    st = f2.stims(tmp)
    tri = lambda key, lo, hi: c3.bp(key, [(0, lo), (2, lo), (12, hi), (22, lo)])  # noqa: E731
    sw = [("SIZE thru S1", {"era": 0.0, "time": 0.1}, tri("size", 0.0, 0.45)),
          ("DIFFUSE thru noon", {"size": 0.2, "time": 0.1}, tri("era", 0.3, 0.7))]
    jobs = [(n, s, sp, kind) for n, *_ in sw for s in st for sp in SPACES for kind in ("new", "old")]
    by = {x[0]: x for x in sw}

    def one(j):
        n, s, sp, kind = j
        _, sets, auto = by[n]
        sets = {"space": sp, "mix": 1.0, "decay": 0.75, "attack": "NATURAL", **sets}
        p = tmp / f"sw_{n.replace(' ', '')}_{s}_{sp}_{kind}.wav"
        run(new if kind == "new" else old, st[s], p, sets, auto, env if kind == "new" else {})
        y = fw.load(p)
        return j, fw.audible_clicks(y, 2.5, min(22.0, len(y) / SR - 0.1), floor=AUDIBLE_DB), bool(np.isfinite(y).all())

    with ThreadPoolExecutor(fw.JOBS) as ex:
        res = {j: (c, ok) for j, c, ok in ex.map(one, jobs)}
    bad = 0
    for n, *_ in sw:
        worst = None
        for s in st:
            for sp in SPACES:
                (a, at, under), ok = res[(n, s, sp, "new")]
                b = res[(n, s, sp, "old")][0][0]
                good = ok and a <= b + 3.0
                bad += not good
                if not good:
                    print(f"  FAIL {n} {s} {sp}: {a:.1f} dB at {at:.3f} s against 5d0c072's {b:.1f}")
                if worst is None or a - b > worst[0]:
                    worst = (a - b, s, sp, a, at, under, b)
        d, s, sp, a, at, under, b = worst
        top = max(res[(n, s_, sp_, "new")][0][0] for s_ in st for sp_ in SPACES)
        top_old = max(res[(n, s_, sp_, "old")][0][0] for s_ in st for sp_ in SPACES)
        print(f"sweep {n:18s}: the closest {s} {sp}: {a:5.1f} dB at {at:6.3f} s ({under:4.1f} under the wet) against "
              f"5d0c072's {b:5.1f} ({d:+.1f}); worst of 9 {top:.1f} dB, 5d0c072's {top_old:.1f}")
    return bad


def main():
    if len(sys.argv) < 5:
        print(__doc__)
        raise SystemExit(2)
    new, old, tmp = (Path(a).resolve() for a in sys.argv[1:4])
    env = dict(kv.split("=", 1) for kv in sys.argv[4].split(";") if kv)
    which = sys.argv[5] if len(sys.argv) > 5 else "all"
    tmp.mkdir(parents=True, exist_ok=True)
    bad = 0
    for name, f in (("identity", identity), ("energy", energy), ("sweeps", sweeps), ("holds", holds)):
        if which in (name, "all"):
            bad += f(new, old, tmp, env)
    print("checks:", "pass" if not bad else f"{bad} failure(s)")
    raise SystemExit(1 if bad else 0)


if __name__ == "__main__":
    main()
