"""renders/bass_fix's safety checks (docs/research/bass-buildup-2026-11-29.md §8): every version against A (v1.0.83).

1. Hot endless tanks: PLATE / HALL / CANYON x NATURAL / SHIMMER at DECAY 1, steady pink noise at -12 and -6 dBFS RMS (the
   second +6 dB hotter, peaks over full scale) for 20 s, then 100 s held. The wet as heard, and raw (leveler and limiter out,
   IV_BASS_DIAG=16, to see what the loop itself does): RMS in 10 s windows, the peak, and the energy under 20 Hz. Fails if a
   version is more than 0.5 dB over A in any window, or its held tail grows more than 1 dB over where it stood 10 s after
   the noise, or its raw sub-20 Hz energy is more than 3 dB over A's.
2. Freeze and paint: each SPACE at DECAY 0.7 on a hot pad: freeze at 4 s, a paint 8-12 s, unfreeze at 16 s; the same windows.
3. Knob moves: DECAY 0.3 -> 1 -> 0.5, SIZE flicks and a slow turn, SPACE flips, WEAR 0 -> 1 -> 0.3, on keys and the lead at
   hot levels; the worst 1 ms frame (> 3 kHz, over its 2-4 ms neighbours), which must not exceed A's by more than 3 dB.
   (The energy_check.py grid and 10-minute holds run separately, per hook.)

Usage: <main>/.venv/bin/python tools/pages/bass_fix_checks.py   (IV_RENDER: this worktree's build-bb/iv_render)
"""
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ = os.path.abspath(os.path.join(HERE, "../.."))
MAIN = REPO_.split("/.claude/worktrees/")[0]
R = os.environ.get("IV_RENDER", REPO_ + "/build-bb/iv_render")
MAT = MAIN + "/renders/_material"
TMP = os.environ.get("IV_TMP", tempfile.gettempdir())
SR = 48000
sys.path.insert(0, HERE)
from bass_fix import VERS  # noqa: E402

BASE = dict(mix=1, tone=0.5, era=0, size=0.5, drift=0.5, time=0, attack="NATURAL")


def pink(n, rms_db, seed=3):
    rng = np.random.default_rng(seed)
    w = np.fft.irfft(np.fft.rfft(rng.standard_normal(n)) / np.sqrt(np.maximum(np.fft.rfftfreq(n, 1 / SR), 20)), n)
    w *= 10 ** (rms_db / 20) / np.sqrt(np.mean(w ** 2))
    return w


def stim(name, make):
    p = os.path.join(TMP, f"bfc_{name}.wav")
    if not os.path.exists(p):
        sf.write(p, make(), SR, subtype="FLOAT")
    return p


def render(args):
    src, sets, env_extra, auto = args
    env = {k: v for k, v in os.environ.items() if not k.startswith("IV_")}
    env.update(env_extra)
    fd, out = tempfile.mkstemp(suffix=".wav", dir=TMP)
    os.close(fd)
    a = [R, src, out] + sum([["--set", f"{k}={v}"] for k, v in {**BASE, **sets}.items()], [])
    if auto:
        fa = out + ".auto.json"
        json.dump(auto, open(fa, "w"))
        a += ["--auto", fa]
    subprocess.run(a, check=True, capture_output=True, env=env)
    y, _ = sf.read(out, always_2d=True)
    os.unlink(out)
    if auto:
        os.unlink(fa)
    return y


def win_db(y, a, b):
    return 10 * np.log10(np.mean(y[int(a * SR): int(b * SR)] ** 2) + 1e-20)


def sub20(y):
    m = y.mean(axis=1)
    X = np.abs(np.fft.rfft(m)) ** 2
    f = np.fft.rfftfreq(len(m), 1 / SR)
    return 10 * np.log10(2 * X[(f > 0.5) & (f < 20)].sum() / len(m) ** 2 + 1e-30)


def clicks(x, t0, t1, fc=3000.0):
    X = np.fft.rfft(x.mean(axis=1))
    X[np.fft.rfftfreq(len(x), 1 / SR) < fc] = 0
    h = np.fft.irfft(X, len(x))
    n = len(h) // 48
    e = (h[:n * 48].reshape(n, 48) ** 2).mean(axis=1)
    near = sum(np.roll(e, k) for k in (4, 3, 2, -2, -3, -4)) / 6.0
    idx = np.arange(max(504, int(t0 * 1000)), min(n - 5, int(t1 * 1000)))
    idx = idx[e[idx] > 1e-9]
    r = 10 * np.log10(e[idx] / (near[idx] + 1e-30))
    i = int(np.argmax(r))
    return float(r[i]), idx[i] / 1000.0


def env_of(v, raw=False):
    e = dict(v)
    if raw:
        e["IV_BASS_DIAG"] = "16"
    return e


def main():
    fails = []
    lines = []
    with ThreadPoolExecutor(int(os.environ.get("IV_JOBS", "6"))) as pool:
        # 1. hot endless
        jobs, keys = [], []
        for lvl in (-12, -6):
            src = stim(f"pink{lvl}", lambda lvl=lvl: np.pad(np.stack([pink(20 * SR, lvl), pink(20 * SR, lvl, 4)], 1), ((0, 100 * SR), (0, 0))))
            for sp in ("PLATE", "HALL", "CANYON"):
                for on in ("NATURAL", "SHIMMER"):
                    for tag, v in VERS:
                        for raw in (False, True):
                            jobs.append((src, dict(space=sp, decay=1.0, attack=on), env_of(v, raw), None))
                            keys.append(("hot", lvl, sp, on, tag, raw))
        # 2. freeze and paint
        pad = stim("pad6", lambda: np.pad(sf.read(MAT + "/pad.wav", always_2d=True)[0][: 24 * SR] * 2.0, ((0, 6 * SR), (0, 0))))
        fz = {"buttons": [[4.0, 4.1], [8.0, 12.0], [16.0, 16.1]]}
        for sp in ("PLATE", "HALL", "CANYON"):
            for tag, v in VERS:
                jobs.append((pad, dict(space=sp, decay=0.7), dict(v), fz))
                keys.append(("freeze", 0, sp, "NATURAL", tag, False))
        # 3. knob moves
        keys_ = stim("keys6", lambda: np.pad(sf.read(MAT + "/keys.wav", always_2d=True)[0][: 24 * SR] * 2.0, ((0, 6 * SR), (0, 0))))
        lead = sf.read(MAT + "/lead.wav", always_2d=True)[0][: 24 * SR]
        lead_ = stim("lead0", lambda: np.pad(lead / np.abs(lead).max(), ((0, 6 * SR), (0, 0))))
        moves = {
            "decay": {"breakpoints": [{"t": 0, "key": "decay", "value": 0.3}, {"t": 6, "key": "decay", "value": 0.3}, {"t": 9, "key": "decay", "value": 1.0},
                                      {"t": 16, "key": "decay", "value": 1.0}, {"t": 17, "key": "decay", "value": 0.5}]},
            "size": {"breakpoints": [{"t": 0, "key": "size", "value": 0.2}, {"t": 5, "key": "size", "value": 0.2}, {"t": 5.05, "key": "size", "value": 0.9},
                                     {"t": 10, "key": "size", "value": 0.9}, {"t": 18, "key": "size", "value": 0.1}]},
            "space": {"breakpoints": [{"t": 0, "key": "space", "value": 0.0}, {"t": 6, "key": "space", "value": 0.0}, {"t": 6.0005, "key": "space", "value": 0.5},
                                      {"t": 13, "key": "space", "value": 0.5}, {"t": 13.0005, "key": "space", "value": 1.0},
                                      {"t": 20, "key": "space", "value": 1.0}, {"t": 20.0005, "key": "space", "value": 0.0}]},
            "wear": {"breakpoints": [{"t": 0, "key": "era", "value": 0.0}, {"t": 5, "key": "era", "value": 0.0}, {"t": 10, "key": "era", "value": 1.0},
                                     {"t": 15, "key": "era", "value": 1.0}, {"t": 18, "key": "era", "value": 0.3}]},
        }
        for mv, auto in moves.items():
            for mat, src in (("keys", keys_), ("lead", lead_)):
                for sp in (("PLATE", "HALL", "CANYON") if mv != "space" else ("PLATE",)):
                    for tag, v in VERS:
                        jobs.append((src, dict(space=sp, decay=0.7), dict(v), auto))
                        keys.append(("move", mv + "/" + mat, sp, "NATURAL", tag, False))
        res = dict(zip(keys, pool.map(render, jobs)))

    def A(k):
        return res[(k[0], k[1], k[2], k[3], VERS[0][0], k[5])]

    lines.append("1. Hot endless (DECAY 1, pink 20 s then 100 s held): wet windows 10-20 / 30-40 / 60-70 / 110-120 s dB, peak, <20 Hz; raw = no leveler or limiter")
    for k, y in res.items():
        if k[0] != "hot":
            continue
        a = A(k)
        w = [win_db(y, s, s + 10) for s in (10, 30, 60, 110)]
        wa = [win_db(a, s, s + 10) for s in (10, 30, 60, 110)]
        over = max(x - z for x, z in zip(w, wa))
        grow = max(w[2:]) - w[1]
        s20, s20a = sub20(y), sub20(a)
        pk = 20 * np.log10(np.abs(y).max() + 1e-30)
        bad = over > 0.5 or grow > 1.0 or (k[5] and s20 - s20a > 3.0)
        if bad:
            fails.append(str(k))
        lines.append(f"  {'raw' if k[5] else 'wet'} {k[1]:+d} {k[2]:6s} {k[3]:7s} {k[4]:10s} " + " ".join(f"{x:6.1f}" for x in w)
                     + f"  over A {over:+.2f}  held growth {grow:+.2f}  peak {pk:+5.1f}  <20 Hz {s20:6.1f} (A {s20a:6.1f}){'  FAIL' if bad else ''}")
    lines.append("2. Freeze at 4 s, paint 8-12 s, unfreeze 16 s (hot pad, DECAY 0.7): windows 5-8 / 12-16 / 17-22 / 25-30 s dB, worst click")
    for k, y in res.items():
        if k[0] != "freeze":
            continue
        a = A(k)
        w = [win_db(y, s, e) for s, e in ((5, 8), (12, 16), (17, 22), (25, 30))]
        wa = [win_db(a, s, e) for s, e in ((5, 8), (12, 16), (17, 22), (25, 30))]
        over = max(x - z for x, z in zip(w, wa))
        c, ct = clicks(y, 0.5, len(y) / SR - 0.1)
        ca, _ = clicks(a, 0.5, len(a) / SR - 0.1)
        bad = over > 0.5 or c > ca + 3.0
        if bad:
            fails.append(str(k))
        lines.append(f"  {k[2]:6s} {k[4]:10s} " + " ".join(f"{x:6.1f}" for x in w) + f"  over A {over:+.2f}  click {c:5.1f} at {ct:5.2f} s (A {ca:5.1f}){'  FAIL' if bad else ''}")
    lines.append("3. Knob moves (DECAY 0.7 base, hot keys and a lead at 0 dBFS): the worst 1 ms click frame, dB over its neighbours; level 0.5-end")
    for k, y in res.items():
        if k[0] != "move":
            continue
        a = A(k)
        c, ct = clicks(y, 0.5, len(y) / SR - 0.1)
        ca, _ = clicks(a, 0.5, len(a) / SR - 0.1)
        lv, la = win_db(y, 0.5, len(y) / SR), win_db(a, 0.5, len(a) / SR)
        bad = c > ca + 3.0 or lv - la > 0.5
        if bad:
            fails.append(str(k))
        lines.append(f"  {k[1]:11s} {k[2]:6s} {k[4]:10s} click {c:5.1f} at {ct:5.2f} s (A {ca:5.1f})  level {lv - la:+.2f} dB over A{'  FAIL' if bad else ''}")
    lines.append("checks: " + ("pass" if not fails else f"{len(fails)} failure(s): " + "; ".join(fails)))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
