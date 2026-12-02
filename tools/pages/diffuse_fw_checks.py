#!/usr/bin/env python3
"""Checks for the cold test build (IV_COLD_DIFFUSE; docs/research/diffuse-2026-12-02.md, "Firmware test build").

    .venv/bin/python tools/pages/diffuse_fw_checks.py <cold iv_render> <prototype iv_render> <scratch dir> [parity|sweep|events|holds|all]

parity  the cold Renderer (DIFFUSE on the era key) against the prototype (IV_COLD=1 IV_DIFFUSE_V=2 IV_DIFFUSE=d) at d = 0, 0.5,
        1, over tools/same_render.py's cases (their own era settings replaced by d): byte for byte.
sweep   DIFFUSE turned 0 -> 1 -> 0 over 20 s (era breakpoints) in each SPACE at SIZE 0.3 and 0.6 on a steady chord, the
        drums (02_hits), the clicks (01_clicks) and held tones (08_held_tones): the worst 1 ms click frame (> 3 kHz over
        its 2-4 ms neighbours, tools/pages/paint_smooth.py's, counting frames within 50 dB of the wet) against the same
        stimulus at DIFFUSE 0, 0.5 and 1 held still through automation (the worst of the three; +3 dB allowed), and the
        biggest 10 ms-to-10 ms level step of the wet against the same (+1 dB).
events  a SPACE flip each way and a freeze / release, at DIFFUSE 0 and 1, held tones: the click frame around each event
        against DIFFUSE 0.5 (as built, cold).
holds   10-minute endless holds (DECAY 1, SIZE 0.5; energy_check.py's feed and judgement) in PLATE, HALL, CANYON at DIFFUSE 0
        and 1; a freeze held 10 minutes at both ends; an endless hold while DIFFUSE sweeps 0 -> 1 -> 0 every 60 s.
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
SR = 48000
sys.path.insert(0, str(ROOT / "tools" / "pages"))

spec = importlib.util.spec_from_file_location("same_render", ROOT / "tools" / "same_render.py")
same = importlib.util.module_from_spec(spec)
spec.loader.exec_module(same)

SPACES = ("PLATE", "HALL", "MASSIVE")
STIM = ROOT / "test_audio" / "stimulus"
JOBS = max(2, (os.cpu_count() or 4) - 2)


def run(exe, stim, out, sets, auto=None, env_extra=None):
    env = dict(os.environ)
    env.update(env_extra or {})
    cmd = [str(exe), str(stim), str(out)]
    for k, v in sets.items():
        cmd += ["--set", f"{k}={v}"]
    if auto:
        ap = str(out) + ".auto.json"
        with open(ap, "w") as f:
            json.dump(auto, f)
        cmd += ["--auto", ap]
    r = subprocess.run(cmd, capture_output=True, text=True, env=env)
    if auto:
        os.unlink(ap)
    if r.returncode:
        raise RuntimeError(r.stderr[-300:])


def load(path, keep=False):
    y, _ = sf.read(str(path), always_2d=True)
    if not keep:
        os.unlink(path)
    return y.astype(np.float64)


def parity(cold, proto, tmp):
    stim = tmp / "stim.wav"
    same.write_stimulus(str(stim))
    jobs = []
    for d in (0.0, 0.5, 1.0):
        for name, sets, auto, block in same.cases():
            if "erasweep" in name or "_era" in name:
                continue
            s = dict(sets)
            s["era"] = d
            jobs.append((d, name, s, auto, block))

    def one(j):
        d, name, s, auto, block = j
        a, b = tmp / f"p_{name}_{d}.proto.wav", tmp / f"p_{name}_{d}.cold.wav"
        for exe, out, env in ((proto, a, {"IV_COLD": "1", "IV_DIFFUSE_V": "2", "IV_DIFFUSE": str(d)}), (cold, b, {})):
            cmd = [str(exe), str(stim), str(out), "--block", str(block)]
            for k, v in s.items():
                cmd += ["--set", f"{k}={v}"]
            if auto:
                ap = str(out) + ".auto.json"
                with open(ap, "w") as f:
                    json.dump(auto, f)
                cmd += ["--auto", ap]
            e = dict(os.environ)
            e.update(env)
            r = subprocess.run(cmd, capture_output=True, text=True, env=e)
            if auto:
                os.unlink(ap)
            if r.returncode:
                return d, name, "error", r.stderr[-200:]
        verdict, detail = same.compare(str(a), str(b))
        os.unlink(a)
        os.unlink(b)
        return d, name, verdict, detail

    bad = 0
    with ThreadPoolExecutor(JOBS) as ex:
        res = list(ex.map(one, jobs))
    for d in (0.0, 0.5, 1.0):
        rows = [r for r in res if r[0] == d]
        nd = [r for r in rows if r[2] != "same"]
        bad += len(nd)
        print(f"parity DIFFUSE {d}: SAME {len(rows) - len(nd)}/{len(rows)}")
        for r in nd:
            print(f"   {r[2]} {r[1]}: {r[3]}")
    return bad


def level_steps(y):
    m = y.mean(axis=1)
    n = len(m) // 480
    e = 10 * np.log10((m[: n * 480].reshape(n, 480) ** 2).mean(axis=1) + 1e-14)
    loud = e > e.max() - 40  # where the wet is within 40 dB of its loudest (a step in near-silence means nothing)
    d = np.abs(np.diff(e))
    d[~(loud[1:] & loud[:-1])] = 0
    return float(d.max())


def audible_clicks(x, t0, t1, fc=3000.0, floor=50.0):
    """paint_smooth.clicks, counting only frames within `floor` dB of the wet around them (a click 60 dB under the wet
    is a measurement, not a sound): the worst frame's ratio over its neighbours, its time, and its level under the wet."""
    X = np.fft.rfft(x.mean(axis=1))
    X[np.fft.rfftfreq(len(x), 1 / SR) < fc] = 0
    h = np.fft.irfft(X, len(x))
    n = len(h) // 48
    e = (h[:n * 48].reshape(n, 48) ** 2).mean(axis=1)
    w = (x.mean(axis=1)[:n * 48].reshape(n, 48) ** 2).mean(axis=1)
    wet = np.convolve(w, np.ones(101) / 101, mode="same")  # the wet's level over 100 ms
    near = sum(np.roll(e, k) for k in (4, 3, 2, -2, -3, -4)) / 6.0
    idx = np.arange(max(5, int(t0 * 1000)), min(n - 5, int(t1 * 1000)))
    under = 10 * np.log10((wet[idx] + 1e-30) / (e[idx] + 1e-30))
    idx, under = idx[(e[idx] > 1e-12) & (under < floor)], under[(e[idx] > 1e-12) & (under < floor)]
    if len(idx) == 0:
        return 0.0, 0.0, floor
    r = 10 * np.log10(e[idx] / (near[idx] + 1e-30))
    i = int(np.argmax(r))
    return float(r[i]), idx[i] / 1000.0, float(under[i])


def chord(path, seconds=25.0):
    """A steady chord (no attacks of its own, so every click frame in its wet is the knob's)."""
    t = np.arange(int(seconds * SR)) / SR
    s = 0.25 * (0.4 * np.sin(2 * np.pi * 220 * t) + 0.3 * np.sin(2 * np.pi * 277.2 * t)
                + 0.25 * np.sin(2 * np.pi * 329.6 * t) + 0.15 * np.sin(2 * np.pi * 1760 * t))
    s *= np.minimum(1.0, t / 0.5)
    sf.write(str(path), np.stack([s, 0.8 * s], axis=1).astype(np.float32), SR, subtype="FLOAT")


def sweep(cold, tmp):
    auto = {"breakpoints": [{"t": 0.0, "key": "era", "value": 0.0}, {"t": 2.0, "key": "era", "value": 0.0},
                            {"t": 12.0, "key": "era", "value": 1.0}, {"t": 22.0, "key": "era", "value": 0.0}]}
    chord(tmp / "chord.wav")
    stims = {"chord": tmp / "chord.wav", "02_hits": STIM / "02_hits.wav", "01_clicks": STIM / "01_clicks.wav",
             "08_held_tones": STIM / "08_held_tones.wav"}
    jobs = []
    for st in stims:
        for sp in SPACES:
            for size in (0.3, 0.6):
                jobs.append((st, sp, size, None))
                for d in (0.0, 0.5, 1.0):
                    jobs.append((st, sp, size, d))

    def one(j):
        st, sp, size, d = j
        out = tmp / f"s_{st}_{sp}_{size}_{d}.wav"
        sets = {"space": sp, "mix": 1.0, "decay": 0.75, "size": size}
        # Stills go through automation too (constant breakpoints): the Renderer's --auto path differs from --set alone.
        a = auto if d is None else {"breakpoints": [{"t": 0.0, "key": "era", "value": d}, {"t": 30.0, "key": "era", "value": d}]}
        run(cold, stims[st], out, sets, a)
        y = load(out)
        t1 = min(22.0, len(y) / SR - 0.1)
        return j, audible_clicks(y, 2.5, t1), level_steps(y[: int(t1 * SR)]), bool(np.isfinite(y).all())

    with ThreadPoolExecutor(JOBS) as ex:
        res = {r[0]: r[1:] for r in ex.map(one, jobs)}
    bad = 0
    for st in stims:
        for sp in SPACES:
            for size in (0.3, 0.6):
                (ck, at, under), step, ok = res[(st, sp, size, None)]
                cref = max(res[(st, sp, size, d)][0][0] for d in (0.0, 0.5, 1.0))
                sref = max(res[(st, sp, size, d)][1] for d in (0.0, 0.5, 1.0))
                good = ok and ck <= cref + 3.0 and step <= sref + 1.0
                bad += not good
                print(f"sweep {st:13s} {sp:8s} SIZE {size}: click {ck:5.1f} dB at {at:6.3f} s, {under:4.1f} dB under the wet "
                      f"(stills: {cref:5.1f})  10 ms step {step:4.1f} dB (stills {sref:4.1f})  {'pass' if good else 'FAIL'}")
    return bad


def events(cold, tmp):
    # SPACE flips (switch positions by name; automation takes the normalised value) and a freeze / release, held tones.
    cases = {
        "flip PLATE->CANYON": ({"space": "PLATE"}, {"breakpoints": [{"t": 0.0, "key": "space", "value": 0.0},
                                                                     {"t": 6.0, "key": "space", "value": 0.0},
                                                                     {"t": 6.01, "key": "space", "value": 1.0}]}, 6.0),
        "flip CANYON->HALL": ({"space": "MASSIVE"}, {"breakpoints": [{"t": 0.0, "key": "space", "value": 1.0},
                                                                      {"t": 6.0, "key": "space", "value": 1.0},
                                                                      {"t": 6.01, "key": "space", "value": 0.5}]}, 6.0),
        "flip HALL->PLATE": ({"space": "HALL"}, {"breakpoints": [{"t": 0.0, "key": "space", "value": 0.5},
                                                                  {"t": 6.0, "key": "space", "value": 0.5},
                                                                  {"t": 6.01, "key": "space", "value": 0.0}]}, 6.0),
    }
    for sp in SPACES:
        cases[f"freeze {sp}"] = ({"space": sp}, {"buttons": [[6.0, 6.1]]}, 6.0)
        cases[f"release {sp}"] = ({"space": sp}, {"buttons": [[4.0, 4.1], [9.0, 9.1]]}, 9.0)
    jobs = [(name, d) for name in cases for d in (0.0, 0.5, 1.0)]

    def one(j):
        name, d = j
        sets, auto, at = cases[name]
        out = tmp / f"e_{name.replace(' ', '_').replace('>', '')}_{d}.wav"
        run(cold, STIM / "08_held_tones.wav", out, {**sets, "mix": 1.0, "era": d, "decay": 0.75}, auto)
        y = load(out)
        return j, audible_clicks(y, at - 0.5, at + 2.5)[0], bool(np.isfinite(y).all())

    with ThreadPoolExecutor(JOBS) as ex:
        res = {r[0]: r[1:] for r in ex.map(one, jobs)}
    bad = 0
    for name in cases:
        ref = res[(name, 0.5)][0]
        for d in (0.0, 1.0):
            ck, ok = res[(name, d)]
            good = ok and ck <= ref + 3.0
            bad += not good
            print(f"event {name:20s} DIFFUSE {d}: click {ck:5.1f} dB (DIFFUSE 0.5: {ref:5.1f})  {'pass' if good else 'FAIL'}")
    return bad


def holds(cold, tmp):
    rng = np.random.default_rng(7)
    hold = tmp / "hold.wav"
    h = np.zeros((int(620 * SR), 2))
    h[: int(20 * SR)] = 0.3 * rng.uniform(-1, 1, (int(20 * SR), 1))  # energy_check.py's / infiniteHoldsTheFloor's feed
    sf.write(str(hold), h.astype(np.float32), SR, subtype="FLOAT")
    tri = {"breakpoints": [{"t": float(t), "key": "era", "value": (t % 60) / 30 if t % 60 < 30 else 2 - (t % 60) / 30}
                           for t in range(0, 621, 5)]}  # 0 -> 1 -> 0 every 60 s
    jobs = []
    for sp in SPACES:
        for d in (0.0, 1.0):
            jobs.append(("endless", sp, d))
            jobs.append(("freeze", sp, d))
        jobs.append(("endless swept", sp, None))

    def one(j):
        kind, sp, d = j
        out = tmp / f"h_{kind.replace(' ', '_')}_{sp}_{d}.wav"
        sets = {"space": sp, "size": 0.5, "time": 0, "mix": 1.0}
        auto = None
        if kind == "freeze":
            sets["decay"] = 0.75
            auto = {"buttons": [[19.0, 19.1]]}  # frozen while the noise still plays
        else:
            sets["decay"] = 1.0
        if d is None:
            auto = tri
        else:
            sets["era"] = d
        run(cold, hold, out, sets, auto)
        y = load(out)
        w = [20 * np.log10(np.sqrt(np.mean(y[i: i + 10 * SR] ** 2)) + 1e-12) for i in range(0, len(y) - 10 * SR + 1, 10 * SR)]
        return j, w[6], min(w[6:]), max(w[6:]), bool(np.isfinite(y).all())

    with ThreadPoolExecutor(JOBS) as ex:
        res = list(ex.map(one, jobs))
    bad = 0
    for (kind, sp, d), first, lo, hi, ok in res:
        # energy_check.py's rule (a sweep moves the level with the knob: 3 dB of spread allowed there too, never growing)
        good = ok and hi - lo < 3.0 and hi <= first + 1.0 and lo > -60.0
        bad += not good
        print(f"hold {kind:13s} {sp:8s} DIFFUSE {'0..1' if d is None else d}: 10 min {lo:6.1f} .. {hi:6.1f} dBFS "
              f"(60-70 s {first:6.1f})  {'pass' if good else 'FAIL'}")
    return bad


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        raise SystemExit(2)
    cold, proto, tmp = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve()
    which = sys.argv[4] if len(sys.argv) > 4 else "all"
    tmp.mkdir(parents=True, exist_ok=True)
    bad = 0
    if which in ("parity", "all"):
        bad += parity(cold, proto, tmp)
    if which in ("sweep", "all"):
        bad += sweep(cold, tmp)
    if which in ("events", "all"):
        bad += events(cold, tmp)
    if which in ("holds", "all"):
        bad += holds(cold, tmp)
    print("diffuse_fw_checks:", "pass" if bad == 0 else f"{bad} failure(s)")
    raise SystemExit(1 if bad else 0)


if __name__ == "__main__":
    main()
