#!/usr/bin/env python3
"""Checks for the Diffusio test firmware with BLOOM holding the melt (ADR 0066's D, on top of B; proto/diffusio-fw3): the new
cold Renderer against e93fa5a's (B alone) on BLOOM's gestures, the echoes running.

sweeps  DEPTH 0 -> 1 -> 0 over 20 s in BLOOM at DIFFUSE 0.15 / 0.3 / 0.45 (SIZE noon), and DIFFUSE 0.3 -> 0.7 -> 0.3 through
        noon in BLOOM (DEPTH 1): the sweep's worst 1 ms click frame (> 3 kHz over its 2-4 ms neighbours, within 40 dB of the
        wet) against e93fa5a's same sweep and the new build's still (the knob held at its top). Fails 3 dB over both.
onset   ONSET switched while the echoes ring (DIFFUSE 0.3, DEPTH 1, SIZE 0 and noon, DECAY 0.75): NATURAL -> BLOOM -> SHIMMER
        -> NATURAL -> SHIMMER -> BLOOM -> NATURAL, one switch every 4 s (diffusio_fw2_checks.events). Fails 3 dB over e93fa5a's.
flips   SPACE flipped in BLOOM (DIFFUSE 0.3, DEPTH 1, SIZE 0 / noon / 1): PLATE -> HALL -> CANYON -> PLATE -> CANYON -> HALL
        -> PLATE, every 4 s; judged as onset's.
energy  BLOOM, PLATE / HALL / CANYON x SIZE 0 / 0.6 / 1 x DECAY 0.5 / 0.95 x DIFFUSE 0.15 / 0.3 x DEPTH 0 / 0.5 / 1: 2 s of
        noise then 28 s, levels in 0-4 / 4-8 / 16-30 s against e93fa5a's (same settings) and e93fa5a's at DIFFUSE 0 (D's
        range). Fails if a tail's fall from 4-8 s to 16-30 s is 0.5 dB shallower than e93fa5a's (unless both 16-30 s
        windows are under -100 dBFS: gone), or a window is 1 dB over the louder of the two references.
holds   ten-minute endless holds (DECAY 1) and freezes (DECAY 0.75, frozen at 19 s) in BLOOM, DEPTH 1, DIFFUSE 0.3, SIZE 0 and
        noon, each SPACE: max - min under 3 dB from 60 s on, never 1 dB over the first minute's level.

Usage: <main>/.venv/bin/python tools/pages/diffusio_fw3_checks.py <new cold iv_render> <e93fa5a's cold iv_render> <tmp dir>
       [sweeps|onset|flips|energy|holds|all]
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "pages"))
import diffuse_fw_checks as fw  # noqa: E402  (run, load, audible_clicks, chord, STIM)
import diffuse3_checks as c3  # noqa: E402  (bp)
import diffusio_fw2_checks as f2  # noqa: E402  (stims, events)

SR = 48000
SPACES = ("PLATE", "HALL", "MASSIVE")
AUDIBLE_DB = 40.0
FLOOR_DB = -100.0  # a 16-30 s window under this (both builds) is a tail that has gone, not one that grows


def sweeps(new, old, tmp):
    st = f2.stims(tmp)
    tri = lambda key, lo, hi: c3.bp(key, [(0, lo), (2, lo), (12, hi), (22, lo)])  # noqa: E731
    sw = [(f"DEPTH at DIFFUSE {d}", {"era": d}, tri("time", 0.0, 1.0)) for d in (0.15, 0.3, 0.45)]
    sw += [("DIFFUSE thru noon", {"time": 1.0}, tri("era", 0.3, 0.7))]
    jobs = [(n, s, sp, kind) for n, *_ in sw for s in st for sp in SPACES for kind in ("new", "old", "still")]
    by = {x[0]: x for x in sw}

    def one(j):
        n, s, sp, kind = j
        _, sets, auto = by[n]
        key = auto["breakpoints"][0]["key"]
        sets = {"space": sp, "size": 0.5, "mix": 1.0, "decay": 0.75, "attack": "BLOOM", **sets}
        if kind == "still":
            sets[key] = auto["breakpoints"][2]["value"]
            auto = None
        p = tmp / f"sw_{n.replace(' ', '')}_{s}_{sp}_{kind}.wav"
        fw.run(new if kind != "old" else old, st[s], p, sets, auto)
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
                c = res[(n, s, sp, "still")][0][0]
                good = ok and a <= max(b, c) + 3.0
                bad += not good
                if not good:
                    print(f"  FAIL {n} {s} {sp}: {a:.1f} dB at {at:.3f} s against e93fa5a's {b:.1f}, still {c:.1f}")
                if worst is None or a - b > worst[0]:
                    worst = (a - b, s, sp, a, at, under, b, c)
        d, s, sp, a, at, under, b, c = worst
        top = max(res[(n, s_, sp_, "new")][0][0] for s_ in st for sp_ in SPACES)
        top_old = max(res[(n, s_, sp_, "old")][0][0] for s_ in st for sp_ in SPACES)
        print(f"sweep {n:20s}: the closest {s} {sp}: {a:5.1f} dB at {at:6.3f} s ({under:4.1f} under) against e93fa5a's "
              f"{b:5.1f} ({d:+.1f}; still {c:5.1f}); worst of 9 {top:.1f} dB, e93fa5a's {top_old:.1f}")
    return bad


def onset(new, old, tmp):
    return f2.events(new, old, tmp, "onset", [{"size": z, "time": 1.0, "era": 0.3} for z in (0.0, 0.5)], "attack",
                     [0, 1, 2, 0, 2, 1, 0])


def flips(new, old, tmp):
    return f2.events(new, old, tmp, "flips", [{"size": z, "time": 1.0, "era": 0.3, "attack": "BLOOM"} for z in (0.0, 0.5, 1.0)],
                     "space", [0, 1, 2, 0, 2, 1, 0])


def energy(new, old, tmp):
    rng = np.random.default_rng(3)
    burst = tmp / "burst.wav"
    x = np.zeros((int(30 * SR), 2))
    x[: 2 * SR] = 0.25 * rng.uniform(-1, 1, (2 * SR, 2))
    sf.write(str(burst), x.astype(np.float32), SR, subtype="FLOAT")
    grid = [(sp, sz, dc, d, t) for sp in SPACES for sz in (0.0, 0.6, 1.0) for dc in (0.5, 0.95) for d in (0.15, 0.3)
            for t in (0.0, 0.5, 1.0)]
    W = ((0, 4), (4, 8), (16, 30))

    def lv(exe, sets, tag):
        p = tmp / f"e_{tag}.wav"
        fw.run(exe, burst, p, sets)
        y = fw.load(p)
        return [10 * np.log10(np.mean(y[a * SR: b * SR] ** 2) + 1e-20) for a, b in W], bool(np.isfinite(y).all())

    def one(g):
        sp, sz, dc, d, t = g
        sets = {"space": sp, "size": sz, "decay": dc, "mix": 1.0, "attack": "BLOOM", "time": t}
        tag = "_".join(map(str, g))
        n, ok = lv(new, {**sets, "era": d}, "n" + tag)
        o, _ = lv(old, {**sets, "era": d}, "o" + tag)
        z, _ = lv(old, {**sets, "era": 0.0}, "z" + tag)
        return g, n, o, z, ok

    with ThreadPoolExecutor(fw.JOBS) as ex:
        res = list(ex.map(one, grid))
    burst.unlink()
    bad = 0
    dmax = [-99.0] * 3
    dmin = [99.0] * 3
    over_ref = -99.0
    fall = -99.0
    for g, n, o, z, ok in res:
        for k in range(3):
            dmax[k] = max(dmax[k], n[k] - o[k])
            dmin[k] = min(dmin[k], n[k] - o[k])
        over_ref = max(over_ref, max(n[k] - max(o[k], z[k]) for k in range(3)))
        f = (n[1] - n[2]) - (o[1] - o[2])  # negative: the new tail falls less
        if max(n[2], o[2]) < FLOOR_DB:
            f = 0.0  # the tail has gone (numerical silence): no fall to compare
        fall = max(fall, -f)
        good = ok and -f < 0.5 and all(n[k] <= max(o[k], z[k]) + 1.0 for k in range(3))
        bad += not good
        if not good:
            print(f"  FAIL energy {g}: new {np.round(n, 2)} e93fa5a {np.round(o, 2)} at DIFFUSE 0 {np.round(z, 2)}")
    names = ("0-4 s", "4-8 s", "16-30 s")
    print(f"energy ({len(res)} settings): new - e93fa5a " + ", ".join(f"{names[k]} {dmin[k]:+.2f} .. {dmax[k]:+.2f} dB"
                                                                      for k in range(3)))
    print(f"energy: the most over the louder of e93fa5a's same DIFFUSE and DIFFUSE 0 {over_ref:+.2f} dB; the tail's fall "
          f"(4-8 -> 16-30 s) at most {fall:.2f} dB shallower than e93fa5a's")
    return bad


def holds(new, old, tmp):
    rng = np.random.default_rng(7)
    hold = tmp / "hold.wav"
    h = np.zeros((int(620 * SR), 2))
    h[: int(20 * SR)] = 0.3 * rng.uniform(-1, 1, (int(20 * SR), 1))
    sf.write(str(hold), h.astype(np.float32), SR, subtype="FLOAT")
    jobs = [(sp, sz, k) for sp in SPACES for sz in (0.0, 0.5) for k in ("endless", "freeze")]

    def one(j):
        sp, sz, kind = j
        sets = {"space": sp, "size": sz, "mix": 1.0, "era": 0.3, "decay": 1.0, "attack": "BLOOM", "time": 1.0}
        auto = None
        if kind == "freeze":
            sets["decay"] = 0.75
            auto = {"buttons": [[19.0, 19.1]]}
        out = tmp / ("h_" + "_".join(map(str, j)) + ".wav")
        fw.run(new, hold, out, sets, auto)
        y = fw.load(out)  # (deleted once read)
        w = [20 * np.log10(np.sqrt(np.mean(y[n: n + 10 * SR] ** 2)) + 1e-12) for n in range(0, len(y) - 10 * SR + 1, 10 * SR)]
        return j, w[6], min(w[6:]), max(w[6:]), w[-1], bool(np.isfinite(y).all())

    with ThreadPoolExecutor(6) as ex:  # ten-minute WAVs are ~240 MB each
        res = list(ex.map(one, jobs))
    hold.unlink()
    bad = 0
    for (sp, sz, kind), first, lo, hi, last, ok in res:
        good = ok and hi - lo < 3.0 and hi <= first + 1.0 and lo > -60.0
        bad += not good
        print(f"hold {kind:7s} {sp:8s} SIZE {sz}: 1-10 min {lo:6.1f} .. {hi:6.1f} dBFS (spread {hi - lo:4.2f} dB; "
              f"minute 1 {first:6.1f}, the last 10 s {last:6.1f})  {'pass' if good else 'FAIL'}")
    return bad


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        raise SystemExit(2)
    new, old, tmp = (Path(a).resolve() for a in sys.argv[1:4])
    which = sys.argv[4] if len(sys.argv) > 4 else "all"
    tmp.mkdir(parents=True, exist_ok=True)
    bad = 0
    for name, f in (("sweeps", sweeps), ("onset", onset), ("flips", flips), ("energy", energy), ("holds", holds)):
        if which in (name, "all"):
            bad += f(new, old, tmp)
    print("checks:", "pass" if not bad else f"{bad} failure(s)")
    raise SystemExit(1 if bad else 0)


if __name__ == "__main__":
    main()
