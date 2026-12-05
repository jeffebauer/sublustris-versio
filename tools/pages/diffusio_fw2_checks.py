#!/usr/bin/env python3
"""Checks for the Diffusio test firmware with echoes first in NATURAL (ADR 0066's B; proto/diffusio-fw2): the gestures the
page (renders/diffusio_depth) didn't try, the new cold Renderer against bc794e8's (today) on the same gestures.

onset   ONSET switched while the echoes ring (DIFFUSE 0, DEPTH 0.6, SIZE 0 and noon, DECAY 0.75): NATURAL -> BLOOM -> SHIMMER
        -> NATURAL -> SHIMMER -> BLOOM -> NATURAL, one switch every 4 s, on a steady chord, drum hits and held tones, in
        PLATE / HALL / CANYON. The worst 1 ms click frame (> 3 kHz over its 2-4 ms neighbours, within 40 dB of the wet)
        from 50 ms before each switch to 600 ms after, against today's at the same switch. Fails 3 dB over today's.
flips   SPACE flipped while the echoes ring (NATURAL, DIFFUSE 0, DEPTH 0.6, SIZE 0 / noon / 1): PLATE -> HALL -> CANYON ->
        PLATE -> CANYON -> HALL -> PLATE, every 4 s; judged as onset's.
sweeps  DEPTH 0 -> 1 -> 0 over 20 s (SIZE 0 and noon) and SIZE 0 -> 1 -> 0 (DEPTH 0.6) in NATURAL at DIFFUSE 0: the sweep's
        worst frame against today's same sweep and the new build's still (the knob held at 1). Fails 3 dB over both.
holds   ten-minute endless holds (DECAY 1) and freezes (DECAY 0.75, frozen at 19 s) in NATURAL, DEPTH 0.75, DIFFUSE 0, SIZE 0
        and noon, each SPACE: max - min under 3 dB from 60 s on, never 1 dB over the first minute's level.

Usage: <main>/.venv/bin/python tools/pages/diffusio_fw2_checks.py <new cold iv_render> <today's cold iv_render> <tmp dir>
       [onset|flips|sweeps|holds|all]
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

SR = 48000
SPACES = ("PLATE", "HALL", "MASSIVE")
AUDIBLE_DB = 40.0
ONSETS = ("NATURAL", "BLOOM", "SHIMMER")


def stims(tmp):
    s = {"chord": tmp / "chord.wav", "hits": fw.STIM / "02_hits.wav", "held": fw.STIM / "08_held_tones.wav"}
    fw.chord(s["chord"], seconds=30.0)
    return s


def steps(key, seq, every=4.0):
    """A switch stepped through seq, one position every `every` s (1 ms between positions)."""
    pts = [(0.0, seq[0])]
    for k in range(1, len(seq)):
        t = every * k
        pts += [(t - 0.001, seq[k - 1]), (t, seq[k])]
    return c3.bp(key, pts)


def events(new, old, tmp, name, sets_list, key, seq):
    st = stims(tmp)
    auto = steps(key, [0.5 * v for v in seq])
    jobs = [(s, sp, i) for s in st for sp in SPACES for i in range(len(sets_list))]

    def one(j):
        s, sp, i = j
        sets = {"space": sp, "mix": 1.0, "decay": 0.75, "era": 0.0, **sets_list[i]}
        out = {}
        for tag, exe in (("new", new), ("old", old)):
            p = tmp / f"{name}_{tag}_{s}_{sp}_{i}.wav"
            fw.run(exe, st[s], p, sets, auto)
            y = fw.load(p)
            end = len(y) / SR - 0.1
            out[tag] = [fw.audible_clicks(y, 4.0 * k - 0.05, min(4.0 * k + 0.6, end), floor=AUDIBLE_DB)
                        for k in range(1, len(seq)) if 4.0 * k + 0.1 < end]
            out[tag + "ok"] = bool(np.isfinite(y).all())
        return j, out

    with ThreadPoolExecutor(min(fw.JOBS, 8)) as ex:
        res = list(ex.map(one, jobs))
    bad = 0
    by = {}  # each switch: the worst over stimuli, spaces and settings, new against old
    for (s, sp, i), out in res:
        for k, (a, b) in enumerate(zip(out["new"], out["old"])):
            sw = f"{label(key, seq[k])} -> {label(key, seq[k + 1])}"
            d = a[0] - b[0]
            good = out["newok"] and d <= 3.0
            bad += not good
            if not good:
                print(f"  FAIL {name} {sw} {s} {sp} {sets_list[i]}: {a[0]:.1f} dB at {a[1]:.3f} s ({a[2]:.0f} under) "
                      f"against today's {b[0]:.1f}")
            w = by.get(sw)
            if w is None or d > w[0]:
                by[sw] = (d, a[0], b[0], s, sp, i, a[2])
    for sw, (d, a, b, s, sp, i, under) in by.items():
        print(f"{name} {sw:20s}: the closest to today's {s} {sp} {sets_list[i]}: {a:5.1f} dB ({under:4.1f} under the wet) "
              f"against {b:5.1f} ({d:+.1f})")
    worst_new = max(max(x[0] for x in out["new"]) for _, out in res)
    worst_old = max(max(x[0] for x in out["old"]) for _, out in res)
    print(f"{name}: worst frame anywhere {worst_new:.1f} dB, today's {worst_old:.1f} dB")
    return bad


def label(key, v):
    return ONSETS[v] if key == "attack" else ("PLATE", "HALL", "CANYON")[v]


def onset(new, old, tmp):
    return events(new, old, tmp, "onset", [{"size": 0.0, "time": 0.6}, {"size": 0.5, "time": 0.6}], "attack",
                  [0, 1, 2, 0, 2, 1, 0])


def flips(new, old, tmp):
    return events(new, old, tmp, "flips", [{"size": z, "time": 0.6, "attack": "NATURAL"} for z in (0.0, 0.5, 1.0)], "space",
                  [0, 1, 2, 0, 2, 1, 0])


def sweeps(new, old, tmp):
    st = stims(tmp)
    tri = lambda key: c3.bp(key, [(0, 0.0), (2, 0.0), (12, 1.0), (22, 0.0)])  # noqa: E731
    sw = [("DEPTH SIZE 0", {"size": 0.0}, tri("time")), ("DEPTH SIZE noon", {"size": 0.5}, tri("time")),
          ("SIZE DEPTH 0.6", {"time": 0.6}, tri("size"))]
    jobs = [(n, s, sp, kind) for n, *_ in sw for s in st for sp in SPACES for kind in ("new", "old", "still")]
    by = {x[0]: x for x in sw}

    def one(j):
        n, s, sp, kind = j
        _, sets, auto = by[n]
        key = auto["breakpoints"][0]["key"]
        sets = {"space": sp, "mix": 1.0, "decay": 0.75, "era": 0.0, "attack": "NATURAL", **sets}
        if kind == "still":
            sets[key] = 1.0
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
                    print(f"  FAIL {n} {s} {sp}: {a:.1f} dB at {at:.3f} s against today's {b:.1f}, still {c:.1f}")
                if worst is None or a - max(b, c) > worst[0]:
                    worst = (a - max(b, c), s, sp, a, at, under, b, c)
        d, s, sp, a, at, under, b, c = worst
        top = max(res[(n, s_, sp_, "new")][0][0] for s_ in st for sp_ in SPACES)
        top_old = max(res[(n, s_, sp_, "old")][0][0] for s_ in st for sp_ in SPACES)
        print(f"sweep {n:16s}: the closest {s} {sp}: {a:5.1f} dB at {at:6.3f} s ({under:4.1f} under) against today's {b:5.1f} "
              f"/ still {c:5.1f} ({d:+.1f}); worst of 9 {top:.1f} dB, today's {top_old:.1f}")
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
        sets = {"space": sp, "size": sz, "mix": 1.0, "era": 0.0, "decay": 1.0, "attack": "NATURAL", "time": 0.75}
        auto = None
        if kind == "freeze":
            sets["decay"] = 0.75
            auto = {"buttons": [[19.0, 19.1]]}
        out = tmp / ("h_" + "_".join(map(str, j)) + ".wav")
        fw.run(new, hold, out, sets, auto)
        y = fw.load(out)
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
    for name, f in (("onset", onset), ("flips", flips), ("sweeps", sweeps), ("holds", holds)):
        if which in (name, "all"):
            bad += f(new, old, tmp)
    print("checks:", "pass" if not bad else f"{bad} failure(s)")
    raise SystemExit(1 if bad else 0)


if __name__ == "__main__":
    main()
