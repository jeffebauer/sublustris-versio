#!/usr/bin/env python3
"""Checks for the Diffusio test firmware with the rack fixes (ADR 0067's E, on top of B+D; proto/diffusio-fw4): E is now the
cold build's own path, the desktop hooks (IV_FIX_*) left for measures.

identity  the new cold Renderer unset against the prototype's (proto/diffusio-fixes 1f9ab6d) with the page's E hooks
          (IV_ECHO_LEFT=0.75,0.6 IV_FIX_SHORT=0.6,0.45,0.6 IV_FIX_LP=10000,5000 IV_FIX_HIGHS=0.5 IV_FIX_AIR=1,0.8,4000,7000):
          same_render's cases at their own DIFFUSE, at 0, 0.1 and 0.25, plus S1's and T2's own gestures (SIZE 0 -> 0.7 -> 0 at
          DIFFUSE 0 and 0.1, TONE 0 -> 1 -> 0 at DIFFUSE 0.5, each SPACE, hits and held tones), byte for byte.
none      the new cold Renderer with IV_FIX_NONE=1 against 5d0c072's cold Renderer: the same cases, byte for byte (the hook
          back to the sound before the fixes).
energy    PLATE / HALL / CANYON x SIZE 0 / 0.6 / 1 x DECAY 0.5 / 0.95 x DIFFUSE 0 / 0.25 / 0.5 x ONSET NATURAL / BLOOM (DEPTH
          0.1 / 1): 2 s of noise then 28 s; levels in 0-4 / 4-8 / 16-30 s, E against 5d0c072. Fails if a tail's fall from 4-8
          s to 16-30 s is 0.5 dB shallower than 5d0c072's (unless both 16-30 s windows are under -100 dBFS), or the 16-30 s
          window 1.5 dB over 5d0c072's (T2 lifts PLATE's long tails ~1-1.5 dB, by design: the same fall).

The clicks and the holds reuse diffusio_fixes_checks (sweeps, holds), diffusio_fw2_checks and diffusio_fw3_checks (onset,
flips, sweeps) with the new Renderer against 5d0c072's.

Usage: <main>/.venv/bin/python tools/pages/diffusio_fw4_checks.py <new cold iv_render> <prototype's cold iv_render (1f9ab6d)>
       <5d0c072's cold iv_render> <tmp dir> [identity|none|energy|clicks|holds|all]
"""
import importlib.util
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "pages"))
import diffuse_fw_checks as fw  # noqa: E402  (load, STIM, JOBS)
import diffuse3_checks as c3  # noqa: E402  (bp)
import diffusio_fixes_checks as dfx  # noqa: E402  (run: a clean IV_ environment; sweeps, holds)
import diffusio_fw2_checks as f2  # noqa: E402
import diffusio_fw3_checks as f3  # noqa: E402

spec = importlib.util.spec_from_file_location("same_render", ROOT / "tools" / "same_render.py")
same = importlib.util.module_from_spec(spec)
spec.loader.exec_module(same)

SR = 48000
SPACES = ("PLATE", "HALL", "MASSIVE")
FLOOR_DB = -100.0
E_ENV = {"IV_ECHO_LEFT": "0.75,0.6", "IV_FIX_SHORT": "0.6,0.45,0.6", "IV_FIX_LP": "10000,5000", "IV_FIX_HIGHS": "0.5",
         "IV_FIX_AIR": "1,0.8,4000,7000"}


def cases(tmp):
    stim = tmp / "stim.wav"
    same.write_stimulus(str(stim))
    jobs = []
    for d in (None, 0.0, 0.1, 0.25):
        for name, sets, auto, block in same.cases():
            s = dict(sets)
            if d is not None:
                if "erasweep" in name:
                    continue
                s["era"] = d
            jobs.append((f"{name}@{d}", stim, s, auto, block))
    tri = lambda key, lo, hi: c3.bp(key, [(0, lo), (2, lo), (12, hi), (22, lo)])  # noqa: E731
    st = {"hits": fw.STIM / "02_hits.wav", "held": fw.STIM / "08_held_tones.wav"}
    for sp in SPACES:
        for s, p in st.items():
            for d in (0.0, 0.1):
                jobs.append((f"S1 SIZE sweep {sp} {s} DIFFUSE {d}", p,
                             {"space": sp, "mix": 1.0, "decay": 0.75, "attack": "NATURAL", "time": 0.1, "era": d},
                             tri("size", 0.0, 0.7), None))
            jobs.append((f"T2 TONE sweep {sp} {s}", p, {"space": sp, "mix": 1.0, "decay": 0.8, "era": 0.5, "size": 0.5},
                         tri("tone", 0.0, 1.0), None))
    return stim, jobs


def compare_runs(a_exe, a_env, b_exe, b_env, tmp, label):
    stim, jobs = cases(tmp)

    def one(j):
        name, p, s, auto, block = j
        tag = abs(hash(name))
        a, b = tmp / f"i_{tag}.a.wav", tmp / f"i_{tag}.b.wav"
        dfx.run(a_exe, p, a, s, auto, a_env, block)
        dfx.run(b_exe, p, b, s, auto, b_env, block)
        verdict, detail = same.compare(str(a), str(b))
        a.unlink()
        b.unlink()
        return name, verdict, detail

    with ThreadPoolExecutor(fw.JOBS) as ex:
        res = list(ex.map(one, jobs))
    stim.unlink()
    nd = [(n, d) for n, v, d in res if v != "same"]
    print(f"{label}: SAME {len(res) - len(nd)}/{len(res)}")
    for n, d in nd[:20]:
        print(f"  DIFFER {n}: {d}")
    return len(nd)


def identity(new, proto, old, tmp):
    return compare_runs(proto, E_ENV, new, {}, tmp, "identity: E unset against the prototype's E hooks")


def none(new, proto, old, tmp):
    return compare_runs(old, {}, new, {"IV_FIX_NONE": "1"}, tmp, "none: IV_FIX_NONE=1 against 5d0c072")


def energy(new, proto, old, tmp):
    rng = np.random.default_rng(3)
    burst = tmp / "burst.wav"
    x = np.zeros((int(30 * SR), 2))
    x[: 2 * SR] = 0.25 * rng.uniform(-1, 1, (2 * SR, 2))
    sf.write(str(burst), x.astype(np.float32), SR, subtype="FLOAT")
    grid = [(sp, sz, dc, d, on) for sp in SPACES for sz in (0.0, 0.6, 1.0) for dc in (0.5, 0.95) for d in (0.0, 0.25, 0.5)
            for on in ("NATURAL", "BLOOM")]
    W = ((0, 4), (4, 8), (16, 30))

    def lv(exe, sets, tag):
        p = tmp / f"e_{tag}.wav"
        dfx.run(exe, burst, p, sets, None, {})
        y = fw.load(p)
        return [10 * np.log10(np.mean(y[a * SR: b * SR] ** 2) + 1e-20) for a, b in W], bool(np.isfinite(y).all())

    def one(g):
        sp, sz, dc, d, on = g
        sets = {"space": sp, "size": sz, "decay": dc, "mix": 1.0, "attack": on, "time": 0.1 if on == "NATURAL" else 1.0,
                "era": d}
        tag = "_".join(map(str, g))
        o, _ = lv(old, sets, "o" + tag)
        n, ok = lv(new, sets, "n" + tag)
        return g, o, n, ok

    with ThreadPoolExecutor(fw.JOBS) as ex:
        res = list(ex.map(one, grid))
    burst.unlink()
    bad = 0
    names = ("0-4 s", "4-8 s", "16-30 s")
    dmin, dmax, fall, worst = [99.0] * 3, [-99.0] * 3, -99.0, None
    for g, o, n, ok in res:
        for k in range(3):
            dmin[k] = min(dmin[k], n[k] - o[k])
            dmax[k] = max(dmax[k], n[k] - o[k])
        f = (n[1] - n[2]) - (o[1] - o[2])
        if max(n[2], o[2]) < FLOOR_DB:
            f = 0.0
        if -f > fall:
            fall, worst = -f, g
        good = ok and -f < 0.5 and (n[2] <= o[2] + 1.5 or max(n[2], o[2]) < FLOOR_DB)
        bad += not good
        if not good:
            print(f"  FAIL energy {g}: E {np.round(n, 2)} 5d0c072 {np.round(o, 2)}")
    print(f"energy ({len(res)} settings), E against 5d0c072: "
          + ", ".join(f"{names[k]} {dmin[k]:+.2f} .. {dmax[k]:+.2f} dB" for k in range(3))
          + f"; the tail's fall (4-8 -> 16-30 s) at most {fall:.2f} dB shallower ({worst})")
    return bad


def clicks(new, proto, old, tmp):
    bad = dfx.sweeps(new, old, tmp, {})          # SIZE through S1 (DIFFUSE 0), DIFFUSE through noon (NATURAL)
    for f in (f2.sweeps, f2.onset, f2.flips):    # NATURAL, DIFFUSE 0: DEPTH and SIZE sweeps, ONSET switches, SPACE flips
        bad += f(new, old, tmp)
    for f in (f3.sweeps, f3.onset, f3.flips):    # BLOOM, DIFFUSE 0.15-0.45: DEPTH sweeps, DIFFUSE through noon, ONSET, SPACE
        bad += f(new, old, tmp)
    return bad


def holds(new, proto, old, tmp):
    return dfx.holds(new, old, tmp, {})


def main():
    if len(sys.argv) < 5:
        print(__doc__)
        raise SystemExit(2)
    new, proto, old, tmp = (Path(a).resolve() for a in sys.argv[1:5])
    which = sys.argv[5] if len(sys.argv) > 5 else "all"
    tmp.mkdir(parents=True, exist_ok=True)
    bad = 0
    for name, f in (("identity", identity), ("none", none), ("energy", energy), ("clicks", clicks), ("holds", holds)):
        if which in (name, "all"):
            bad += f(new, proto, old, tmp)
    print("checks:", "pass" if not bad else f"{bad} failure(s)")
    raise SystemExit(1 if bad else 0)


if __name__ == "__main__":
    main()
