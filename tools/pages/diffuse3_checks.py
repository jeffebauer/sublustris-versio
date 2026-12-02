#!/usr/bin/env python3
"""Checks for DIFFUSE v3, echoes that melt (IV_DIFFUSE_ECHO=1 in the cold build; docs/research/diffuse-2026-12-02.md "Version 3").

    .venv/bin/python tools/pages/diffuse3_checks.py <v3 cold iv_render> <test-build cold iv_render> <scratch dir> [which]

decay    the echo loop alone (IV_DIFFUSE_ECHO=2) after a lone click at DIFFUSE 0 .. 0.45 (every 0.05) and SIZE 0 / 0.5 / 1:
         each of the first six repeats quieter than the one before, then the energy in two-repeat blocks falling (to -80 dB),
         the loop under -60 dB of its first repeat within 3 s.
comb     a lone click's tail (0.7-2.7 s, full wet): the tallest narrow spectral peak over its sixth-octave median, v3 at
         DIFFUSE 0 and 0.3 against the test build at 0 and 0.5, each SPACE, SIZE 0.2 and 0.85.
sweep    DIFFUSE 0 -> 0.5 -> 0 over 20 s, and SIZE 0 -> 1 -> 0 over 20 s at DIFFUSE 0 (the echo spacing gliding), each SPACE,
         four stimuli (diffuse_fw_checks' chord, drums, clicks, held tones): the worst audible 1 ms click frame and 10 ms
         level step against stills (DIFFUSE 0 / 0.25 / 0.5; for SIZE, the test build's same SIZE sweep and v3's stills).
events   SPACE flips and a freeze / release at DIFFUSE 0 (held tones) against the test build at DIFFUSE 0.5.
holds    10-minute endless holds in PLATE, HALL, CANYON at DIFFUSE 0, a 10-minute freeze at DIFFUSE 0 in each, and an endless
         hold while DIFFUSE sweeps 0 -> 0.5 -> 0 every 60 s (energy_check.py's rule).
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "pages"))
import diffuse_fw_checks as fw  # noqa: E402
import diffuse3_measure as m3  # noqa: E402

SR = 48000
SPACES = fw.SPACES
STIM = fw.STIM
JOBS = fw.JOBS
ECHO = {"IV_DIFFUSE_ECHO": "1"}


def bp(key, pts):
    return {"breakpoints": [{"t": float(t), "key": key, "value": float(v)} for t, v in pts]}


def impulse(tmp):
    p = tmp / "imp.wav"
    imp = np.zeros((int(4 * SR), 2))
    imp[int(0.2 * SR)] = 0.5
    sf.write(str(p), imp.astype(np.float32), SR, subtype="FLOAT")
    return p


def decay(v3, tmp):
    ip = impulse(tmp)
    jobs = [(round(d, 2), s) for d in np.arange(0, 0.46, 0.05) for s in (0.0, 0.5, 1.0)]

    def one(j):
        d, s = j
        out = tmp / f"d_{d}_{s}.wav"
        fw.run(v3, ip, out, {"space": "HALL", "size": s, "mix": 1.0, "decay": 0.6, "time": 0, "era": d}, None,
               {"IV_DIFFUSE_ECHO": "2"})
        y = fw.load(out)
        T = m3.spacing(s)
        rs = m3.repeats(y, 0.2, T, n=int(2.5 / T))
        six = max(np.diff([r[0] for r in rs[:6]]))  # the first six repeats, each against the one before
        # then the loop's energy in blocks of two repeats (a melted repeat spills into its neighbours' windows), down to
        # 80 dB under the first block (below that, rounding noise)
        e = y.mean(axis=1) ** 2
        b0, w = int((0.2 + 0.5 * T) * SR), int(2 * T * SR)
        blk = [10 * np.log10(e[b0 + i * w:b0 + (i + 1) * w].sum() + 1e-30) for i in range((len(e) - b0) // w)]
        blk = [v for v in blk if v > blk[0] - 80.0]
        grow = max(six, max(np.diff(blk)))
        first = 10 * np.log10(np.mean(y[int((0.2 + 0.5 * T) * SR):int((0.2 + 1.5 * T) * SR)] ** 2) + 1e-30)
        return j, grow, 10 * np.log10(np.mean(y[int(3.2 * SR):] ** 2) + 1e-30) - first, bool(np.isfinite(y).all())

    with ThreadPoolExecutor(JOBS) as ex:
        res = list(ex.map(one, jobs))
    bad = 0
    worst = max(r[1] for r in res)
    for (d, s), grow, tail, ok in res:
        good = ok and grow < 0.0 and tail < -60.0
        bad += not good
        if not good:
            print(f"decay DIFFUSE {d} SIZE {s}: largest step up (repeats 1-6, then two-repeat blocks) {grow:+.1f} dB, 3.2-4 s {tail:.1f} dB  FAIL")
    print(f"decay: {len(res)} settings, each of the first six repeats quieter than the last and the loop's energy falling block by block (the smallest drop {-worst:.1f} dB); "
          f"the loop 3.2 s after the click at worst {max(r[2] for r in res):.1f} dB under its first repeat  {'pass' if bad == 0 else 'FAIL'}")
    return bad


def comb(v3, test, tmp):
    ip = impulse(tmp)
    jobs = []
    for sp in SPACES:
        for s in (0.2, 0.85):
            for who, d in (("v3", 0.0), ("v3", 0.3), ("test", 0.0), ("test", 0.5)):
                jobs.append((sp, s, who, d))

    def one(j):
        sp, s, who, d = j
        out = tmp / f"c_{sp}_{s}_{who}_{d}.wav"
        fw.run(v3 if who == "v3" else test, ip, out, {"space": sp, "size": s, "mix": 1.0, "decay": 0.6, "time": 0, "era": d},
               None, ECHO if who == "v3" else {})
        y = fw.load(out)
        return j, m3.tallest_peak(y)

    with ThreadPoolExecutor(JOBS) as ex:
        res = dict(ex.map(one, jobs))
    bad = 0
    for sp in SPACES:
        for s in (0.2, 0.85):
            r = {(w, d): res[(sp, s, w, d)] for _, _, w, d in jobs[:4]}
            ref = max(r[("test", 0.0)][0], r[("test", 0.5)][0])
            for d in (0.0, 0.3):
                pk, f = r[("v3", d)]
                good = pk <= ref + 2.0
                bad += not good
                print(f"comb {sp:8s} SIZE {s}: v3 DIFFUSE {d}: tallest peak {pk:4.1f} dB at {f:6.0f} Hz (test build 0: "
                      f"{r[('test', 0.0)][0]:4.1f} at {r[('test', 0.0)][1]:5.0f}, 0.5: {r[('test', 0.5)][0]:4.1f})  {'pass' if good else 'FAIL'}")
    return bad


def sweep(v3, test, tmp):
    fw.chord(tmp / "chord.wav")
    stims = {"chord": tmp / "chord.wav", "02_hits": STIM / "02_hits.wav", "01_clicks": STIM / "01_clicks.wav",
             "08_held_tones": STIM / "08_held_tones.wav"}
    dsw = bp("era", [(0, 0), (2, 0), (12, 0.5), (22, 0)])
    ssw = bp("size", [(0, 0), (2, 0), (12, 1), (22, 0)])
    jobs = []
    for st in stims:
        for sp in SPACES:
            for size in (0.2, 0.85):
                jobs.append(("D", st, sp, size, "v3", None))
                for d in (0.0, 0.25, 0.5):
                    jobs.append(("D", st, sp, size, "v3", d))
            jobs.append(("S", st, sp, None, "v3", None))
            jobs.append(("S", st, sp, None, "test", None))
            for s in (0.0, 0.5, 1.0):
                jobs.append(("S", st, sp, s, "v3", 0.0))

    def one(j):
        kind, st, sp, size, who, d = j
        out = tmp / f"s_{kind}_{st}_{sp}_{size}_{who}_{d}.wav"
        sets = {"space": sp, "mix": 1.0, "decay": 0.75}
        if kind == "D":
            sets["size"] = size
            a = dsw if d is None else bp("era", [(0, d), (30, d)])
        else:
            sets["era"] = 0.0
            a = ssw if size is None else bp("size", [(0, size), (30, size)])
        fw.run(v3 if who == "v3" else test, stims[st], out, sets, a, ECHO if who == "v3" else {})
        y = fw.load(out)
        t1 = min(22.0, len(y) / SR - 0.1)
        return j, fw.audible_clicks(y, 2.5, t1), fw.level_steps(y[: int(t1 * SR)]), bool(np.isfinite(y).all())

    with ThreadPoolExecutor(JOBS) as ex:
        res = {r[0]: r[1:] for r in ex.map(one, jobs)}
    bad = 0
    for st in stims:
        for sp in SPACES:
            for size in (0.2, 0.85):
                (ck, at, under), step, ok = res[("D", st, sp, size, "v3", None)]
                cref = max(res[("D", st, sp, size, "v3", d)][0][0] for d in (0.0, 0.25, 0.5))
                sref = max(res[("D", st, sp, size, "v3", d)][1] for d in (0.0, 0.25, 0.5))
                good = ok and ck <= cref + 3.0 and step <= sref + 1.0
                bad += not good
                print(f"DIFFUSE sweep {st:13s} {sp:8s} SIZE {size}: click {ck:5.1f} dB at {at:6.3f} s, {under:4.1f} dB under "
                      f"(stills {cref:5.1f})  step {step:4.1f} dB (stills {sref:4.1f})  {'pass' if good else 'FAIL'}")
            (ck, at, under), step, ok = res[("S", st, sp, None, "v3", None)]
            (tck, tat, _), tstep, _ = res[("S", st, sp, None, "test", None)]
            cref = max([tck] + [res[("S", st, sp, s, "v3", 0.0)][0][0] for s in (0.0, 0.5, 1.0)])
            sref = max([tstep] + [res[("S", st, sp, s, "v3", 0.0)][1] for s in (0.0, 0.5, 1.0)])
            good = ok and ck <= cref + 3.0 and step <= sref + 1.0
            bad += not good
            print(f"SIZE sweep    {st:13s} {sp:8s} DIFFUSE 0: click {ck:5.1f} dB at {at:6.3f} s, {under:4.1f} dB under "
                  f"(test build's sweep {tck:5.1f}, refs {cref:5.1f})  step {step:4.1f} dB (refs {sref:4.1f})  {'pass' if good else 'FAIL'}")
    return bad


def events(v3, test, tmp):
    cases = {
        "flip PLATE->CANYON": ({"space": "PLATE"}, bp("space", [(0, 0), (6, 0), (6.01, 1)]), 6.0),
        "flip CANYON->HALL": ({"space": "MASSIVE"}, bp("space", [(0, 1), (6, 1), (6.01, 0.5)]), 6.0),
        "flip HALL->PLATE": ({"space": "HALL"}, bp("space", [(0, 0.5), (6, 0.5), (6.01, 0)]), 6.0),
    }
    for sp in SPACES:
        cases[f"freeze {sp}"] = ({"space": sp}, {"buttons": [[6.0, 6.1]]}, 6.0)
        cases[f"release {sp}"] = ({"space": sp}, {"buttons": [[4.0, 4.1], [9.0, 9.1]]}, 9.0)
    jobs = [(name, who, d) for name in cases for who, d in (("v3", 0.0), ("test", 0.5), ("test", 0.0))]

    def one(j):
        name, who, d = j
        sets, auto, at = cases[name]
        out = tmp / f"e_{name.replace(' ', '_').replace('>', '')}_{who}_{d}.wav"
        fw.run(v3 if who == "v3" else test, STIM / "08_held_tones.wav", out, {**sets, "mix": 1.0, "era": d, "decay": 0.75},
               auto, ECHO if who == "v3" else {})
        y = fw.load(out)
        return j, fw.audible_clicks(y, at - 0.5, at + 2.5)[0], bool(np.isfinite(y).all())

    with ThreadPoolExecutor(JOBS) as ex:
        res = {r[0]: r[1:] for r in ex.map(one, jobs)}
    bad = 0
    for name in cases:
        ref = max(res[(name, "test", 0.5)][0], res[(name, "test", 0.0)][0])
        ck, ok = res[(name, "v3", 0.0)]
        good = ok and ck <= ref + 3.0
        bad += not good
        print(f"event {name:20s} v3 DIFFUSE 0: click {ck:5.1f} dB (test build 0.5 / 0: {res[(name, 'test', 0.5)][0]:5.1f} / "
              f"{res[(name, 'test', 0.0)][0]:5.1f})  {'pass' if good else 'FAIL'}")
    return bad


def holds(v3, tmp):
    rng = np.random.default_rng(7)
    hold = tmp / "hold.wav"
    h = np.zeros((int(620 * SR), 2))
    h[: int(20 * SR)] = 0.3 * rng.uniform(-1, 1, (int(20 * SR), 1))
    sf.write(str(hold), h.astype(np.float32), SR, subtype="FLOAT")
    tri = bp("era", [(t, (t % 60) / 60 if t % 60 < 30 else (60 - t % 60) / 60) for t in range(0, 621, 5)])  # 0 -> 0.5 -> 0
    jobs = [(k, sp) for sp in SPACES for k in ("endless", "freeze", "endless swept")]

    def one(j):
        kind, sp = j
        out = tmp / f"h_{kind.replace(' ', '_')}_{sp}.wav"
        sets = {"space": sp, "size": 0.5, "time": 0, "mix": 1.0, "era": 0.0}
        auto = None
        if kind == "freeze":
            sets["decay"] = 0.75
            auto = {"buttons": [[19.0, 19.1]]}
        else:
            sets["decay"] = 1.0
        if kind == "endless swept":
            del sets["era"]
            auto = tri
        fw.run(v3, hold, out, sets, auto, ECHO)
        y = fw.load(out)
        w = [20 * np.log10(np.sqrt(np.mean(y[i: i + 10 * SR] ** 2)) + 1e-12) for i in range(0, len(y) - 10 * SR + 1, 10 * SR)]
        return j, w[6], min(w[6:]), max(w[6:]), w[-1], bool(np.isfinite(y).all())

    with ThreadPoolExecutor(JOBS) as ex:
        res = list(ex.map(one, jobs))
    bad = 0
    for (kind, sp), first, lo, hi, last, ok in res:
        good = ok and hi - lo < 3.0 and hi <= first + 1.0 and lo > -60.0
        bad += not good
        print(f"hold {kind:13s} {sp:8s}: 10 min {lo:6.1f} .. {hi:6.1f} dBFS (60-70 s {first:6.1f}, last 10 s {last:6.1f})  "
              f"{'pass' if good else 'FAIL'}")
    return bad


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        raise SystemExit(2)
    v3, test, tmp = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve()
    which = sys.argv[4] if len(sys.argv) > 4 else "all"
    tmp.mkdir(parents=True, exist_ok=True)
    m3.R = str(v3)
    bad = 0
    if which in ("decay", "all"):
        bad += decay(v3, tmp)
    if which in ("comb", "all"):
        bad += comb(v3, test, tmp)
    if which in ("sweep", "all"):
        bad += sweep(v3, test, tmp)
    if which in ("events", "all"):
        bad += events(v3, test, tmp)
    if which in ("holds", "all"):
        bad += holds(v3, tmp)
    print("diffuse3_checks:", "pass" if bad == 0 else f"{bad} failure(s)")
    raise SystemExit(1 if bad else 0)


if __name__ == "__main__":
    main()
