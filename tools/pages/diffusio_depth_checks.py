#!/usr/bin/env python3
"""renders/diffusio_depth's checks: DEPTH's three ideas with Diffusio's melting echoes (IV_DEPTH_IDEA=1..3, the cold renderer;
docs/research/diffusio-depth-2026-12-03.md). Each idea against today (the same renderer, the hook unset).

levels  2 s of noise, then 28 s of tail, the wet's RMS in 0-2 / 2-4 / 4-8 / 8-16 / 16-30 s windows, every SPACE x SIZE 0 /
        0.6 / 1 x DECAY 0.5 / 0.95 x DIFFUSE 0 / 0.3: ideas 1 and 2 in NATURAL at DEPTH 0.75, idea 3 in BLOOM at DEPTH 0.85.
        Idea 3 deliberately moves the melt toward DIFFUSE 0's, so its A is the louder of today at the same DIFFUSE and at 0.
        Fails if B is more than 1 dB over A in 0-2 / 2-4 s (ideas 1, 2 move the echoes earlier: the burst's repeats land in the
        first windows instead of DEPTH later) or 0.5 dB from 4 s on (windows where A is under -90 dBFS skipped), or a DECAY 0.95
        tail grows from 4-8 s to 16-30 s more than 1 dB beyond today's at the same settings.
holds   ten-minute endless holds (DECAY 1) and freezes (DECAY 0.75, frozen at 19 s), DIFFUSE 0, SIZE 0 and noon, each SPACE, with
        each idea on in its ONSET (1, 2: NATURAL DEPTH 0.75; 3: BLOOM DEPTH 0.85 at DIFFUSE 0.3): max - min < 3 dB from 60 s.
clicks  1 ms frames (> 3 kHz, within 50 dB of the wet): DEPTH 0 -> 1 -> 0 over 20 s in NATURAL (ideas 1, 2) and BLOOM (idea 3),
        SIZE 0 -> 1 -> 0 in NATURAL at DEPTH 0.6 (ideas 1, 2), and DEPTH stepped by small hops around idea 2's snap points; on a
        steady chord, drum hits and held tones, HALL / PLATE / CANYON, DIFFUSE 0 (idea 3: 0.3). Fails if a sweep's worst frame
        within 40 dB of the wet is more than 3 dB over today's same sweep and the stills'. The 10 ms level steps against
        today's are reported, not judged (ideas 1, 2 move the echoes in time: a held tone's steps move with them).

Usage: <main>/.venv/bin/python tools/pages/diffusio_depth_checks.py <cold iv_render> <tmp dir> [levels|holds|clicks|all]
"""
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "pages"))
import diffuse_fw_checks as fw  # noqa: E402  (run, load, audible_clicks, level_steps, chord)
import diffuse3_checks as c3  # noqa: E402  (bp)

SR = 48000
SPACES = ("PLATE", "HALL", "MASSIVE")
JOBS = fw.JOBS
AUDIBLE_DB = 40.0  # a click frame counts within 40 dB of the wet around it (45-50 dB under is a measurement, not a sound)


def idea(i):
    return {"IV_DEPTH_IDEA": str(i)} if i else {}


def onset(i):
    """Each idea's own ONSET and DEPTH for the levels and holds."""
    return {"attack": "BLOOM", "time": 0.85} if i == 3 else {"attack": "NATURAL", "time": 0.75}


def wins(y, edges=((0, 2), (2, 4), (4, 8), (8, 16), (16, 30))):
    return [10 * np.log10(np.mean(y[int(a * SR): int(b * SR)] ** 2) + 1e-20) for a, b in edges]


def levels(r, tmp):
    rng = np.random.default_rng(7)
    stim = tmp / "burst.wav"
    x = np.zeros((int(30 * SR), 2))
    x[: int(2 * SR)] = 0.3 * rng.uniform(-1, 1, (int(2 * SR), 1))
    sf.write(str(stim), x.astype(np.float32), SR, subtype="FLOAT")
    jobs = [(i, sp, sz, dc, d) for i in (1, 2, 3) for sp in SPACES for sz in (0.0, 0.6, 1.0) for dc in (0.5, 0.95) for d in (0.0, 0.3)]

    def one(j):
        i, sp, sz, dc, d = j
        sets = {"space": sp, "size": sz, "decay": dc, "era": d, "mix": 1.0, "drift": 0.5, **onset(i)}
        tag = "_".join(map(str, j))
        out = tmp / f"lv_{tag}.wav"
        fw.run(r, stim, out, sets)
        same = wins(fw.load(out))
        a = same
        if i == 3 and d > 0:
            fw.run(r, stim, out, {**sets, "era": 0.0})
            a = [max(u, v) for u, v in zip(a, wins(fw.load(out)))]
        fw.run(r, stim, out, sets, None, idea(i))
        y = fw.load(out)
        return j, a, same, wins(y), bool(np.isfinite(y).all())

    with ThreadPoolExecutor(JOBS) as ex:
        res = list(ex.map(one, jobs))
    bad = 0

    def over(a, b, lo, hi):  # B - A over windows lo..hi-1, skipping windows where A is under -90 dBFS (numerical dust)
        return [bb - aa for aa, bb in list(zip(a, b))[lo:hi] if aa > -90.0]

    for i in (1, 2, 3):
        rows = [x for x in res if x[0][0] == i]
        early = max(max(over(a, b, 0, 2) or [-99]) for _, a, _, b, _ in rows)
        late = max(max(over(a, b, 2, 5) or [-99]) for _, a, _, b, _ in rows)
        least = min(min(over(a, b, 0, 5)) for _, a, _, b, _ in rows)
        # growth: B's 0.95 tail from 4-8 s to 16-30 s, over today's at the same settings (a long swell still rises early on)
        grow = max((b[-1] - b[2]) - (s[-1] - s[2]) for j, a, s, b, _ in rows if j[3] == 0.95)
        fails = [(j, a, b) for j, a, s, b, ok in rows if (not ok) or max(over(a, b, 0, 2) or [-99]) > 1.0
                 or max(over(a, b, 2, 5) or [-99]) > 0.5 or (j[3] == 0.95 and (b[-1] - b[2]) - (s[-1] - s[2]) > 1.0)]
        bad += len(fails)
        print(f"levels idea {i}: {len(rows)} settings, B - A {least:+.2f} .. {early:+.2f} dB in 0-4 s, at most {late:+.2f} dB from 4 s on; "
              f"DECAY 0.95 tails grow at most {grow:+.2f} dB more than today's  {'pass' if not fails else 'FAIL'}")
        for j, a, b in fails:
            print(f"    {j}: A " + " ".join(f"{v:6.1f}" for v in a) + "  B-A " + " ".join(f"{bb - aa:+5.2f}" for aa, bb in zip(a, b)))
    return bad


def holds(r, tmp):
    rng = np.random.default_rng(7)
    hold = tmp / "hold.wav"
    h = np.zeros((int(620 * SR), 2))
    h[: int(20 * SR)] = 0.3 * rng.uniform(-1, 1, (int(20 * SR), 1))
    sf.write(str(hold), h.astype(np.float32), SR, subtype="FLOAT")
    jobs = [(i, sp, sz, k) for i in (1, 2, 3) for sp in SPACES for sz in (0.0, 0.5) for k in ("endless", "freeze")]

    def one(j):
        i, sp, sz, kind = j
        sets = {"space": sp, "size": sz, "mix": 1.0, "era": 0.3 if i == 3 else 0.0, "decay": 1.0, **onset(i)}
        auto = None
        if kind == "freeze":
            sets["decay"] = 0.75
            auto = {"buttons": [[19.0, 19.1]]}
        out = tmp / ("h_" + "_".join(map(str, j)) + ".wav")
        fw.run(r, hold, out, sets, auto, idea(i))
        y = fw.load(out)
        w = [20 * np.log10(np.sqrt(np.mean(y[n: n + 10 * SR] ** 2)) + 1e-12) for n in range(0, len(y) - 10 * SR + 1, 10 * SR)]
        return j, w[6], min(w[6:]), max(w[6:]), bool(np.isfinite(y).all())

    with ThreadPoolExecutor(min(JOBS, 6)) as ex:  # ten-minute WAVs are ~240 MB each
        res = list(ex.map(one, jobs))
    bad = 0
    for (i, sp, sz, kind), first, lo, hi, ok in res:
        good = ok and hi - lo < 3.0 and hi <= first + 1.0 and lo > -60.0
        bad += not good
        print(f"hold idea {i} {kind:7s} {sp:8s} SIZE {sz}: 10 min {lo:6.1f} .. {hi:6.1f} dBFS (spread {hi - lo:4.2f} dB)  "
              f"{'pass' if good else 'FAIL'}")
    return bad


def clicks(r, tmp):
    stims = {"chord": tmp / "chord.wav", "hits": fw.STIM / "02_hits.wav", "held": fw.STIM / "08_held_tones.wav"}
    fw.chord(stims["chord"])
    tri = lambda key, lo=0.0, hi=1.0: c3.bp(key, [(0, lo), (2, lo), (12, hi), (22, lo)])  # noqa: E731
    # idea 2's snap points at SIZE 0 (25 ms): DEPTH hopping across them in small steps, a knob turned slowly
    hops = c3.bp("time", [(0, 0.3)] + [(2 + 0.25 * k, 0.3 + 0.01 * k) for k in range(41)] + [(13, 0.7)]
                 + [(13 + 0.25 * k, 0.7 - 0.01 * k) for k in range(41)])
    sweeps = [  # name, ideas, fixed sets, automation
        ("DEPTH NATURAL", (1, 2), {"attack": "NATURAL", "size": 0.5, "era": 0.0}, tri("time")),
        ("DEPTH NATURAL SIZE 0", (1, 2), {"attack": "NATURAL", "size": 0.0, "era": 0.0}, tri("time")),
        ("DEPTH hops SIZE 0", (1, 2), {"attack": "NATURAL", "size": 0.0, "era": 0.0}, hops),
        ("SIZE NATURAL", (1, 2), {"attack": "NATURAL", "time": 0.6, "era": 0.0}, tri("size")),
        ("DEPTH BLOOM", (3,), {"attack": "BLOOM", "size": 0.5, "era": 0.3}, tri("time")),
    ]
    jobs = []
    for name, ideas, sets, auto in sweeps:
        for st in stims:
            for sp in SPACES:
                for i in (0,) + ideas:
                    jobs.append((name, st, sp, i, "sweep"))
                    if i:
                        jobs.append((name, st, sp, i, "still"))
    by = {s[0]: s for s in sweeps}

    def one(j):
        name, st, sp, i, kind = j
        _, _, sets, auto = by[name]
        key = auto["breakpoints"][0]["key"]
        s = {"space": sp, "mix": 1.0, "decay": 0.75, **sets}
        if kind == "still":  # the stills: the knob held at its ends
            s[key] = 1.0 if key != "time" or "hops" not in name else 0.7
            auto = None
        out = tmp / ("c_" + "_".join(str(x).replace(" ", "") for x in j) + ".wav")
        fw.run(r, stims[st], out, s, auto, idea(i))
        y = fw.load(out)
        t1 = min(22.0 if "hops" not in name else 23.5, len(y) / SR - 0.1)
        return j, fw.audible_clicks(y, 2.5, t1, floor=AUDIBLE_DB), fw.level_steps(y[: int(t1 * SR)]), bool(np.isfinite(y).all())

    with ThreadPoolExecutor(JOBS) as ex:
        res = {x[0]: x[1:] for x in ex.map(one, jobs)}
    bad = 0
    for name, ideas, *_ in sweeps:
        for i in ideas:
            worst = None
            for st in stims:
                for sp in SPACES:
                    (ck, at, under), step, ok = res[(name, st, sp, i, "sweep")]
                    (ca, _, _), sa, _ = res[(name, st, sp, 0, "sweep")]
                    (cs, _, _), ss, _ = res[(name, st, sp, i, "still")]
                    good = ok and ck <= max(ca, cs) + 3.0
                    bad += not good
                    if not good or worst is None or ck - max(ca, cs) > worst[0]:
                        worst = (ck - max(ca, cs), st, sp, ck, at, under, ca, cs, step, sa)
                    if not good:
                        print(f"  FAIL {name} idea {i} {st} {sp}: click {ck:.1f} dB at {at:.3f} s ({under:.0f} dB under), "
                              f"today {ca:.1f}, still {cs:.1f}; step {step:.1f} (today {sa:.1f}, still {ss:.1f})")
            d, st, sp, ck, at, under, ca, cs, step, sa = worst
            stp = max(res[(name, st_, sp_, i, "sweep")][1] - res[(name, st_, sp_, 0, "sweep")][1] for st_ in stims for sp_ in SPACES)
            print(f"clicks {name:22s} idea {i}: 9 sweeps, the closest {st} {sp}: {ck:5.1f} dB at {at:6.3f} s ({under:4.1f} dB under the "
                  f"wet) against today's {ca:5.1f} / its still {cs:5.1f} ({d:+.1f} dB); 10 ms level steps at most {stp:+.1f} dB over today's")
    return bad


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        raise SystemExit(2)
    r, tmp = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    which = sys.argv[3] if len(sys.argv) > 3 else "all"
    tmp.mkdir(parents=True, exist_ok=True)
    bad = 0
    for name, f in (("levels", levels), ("clicks", clicks), ("holds", holds)):
        if which in (name, "all"):
            bad += f(r, tmp)
    print("checks:", "pass" if not bad else f"{bad} failure(s)")
    raise SystemExit(1 if bad else 0)


if __name__ == "__main__":
    main()
