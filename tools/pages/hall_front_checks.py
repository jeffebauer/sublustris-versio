"""renders/hall_front's checks (proto/hall-front): clicks at knob moves and endless holds, every version against A.

1. Clicks: the worst 1 ms frame above 3 kHz, dB over its neighbours (canyon_darken.clicks), L, R and the mono sum, on a
   pad and on drums (12 s), BLEND full, with SIZE 0.3 -> 0.85 -> 0.3, DECAY 0.4 -> 0.95 -> 0.4, SPACE HALL -> CANYON ->
   HALL, HALL -> PLATE -> HALL, and FREEZE tapped on and off. Moves at 4 and 8 s (knobs over 0.3 s).
2. Endless holds: HALL at DECAY full, NATURAL and SHIMMER, the pad played 20 s at its own level and +6 dB, then 70 s
   held: the held tail's RMS (dB) at 25-30 s and 85-90 s, and the most it rises over 25-30 s in any later 5 s window.

Usage: <main>/.venv/bin/python tools/pages/hall_front_checks.py   (IV_RENDER: this worktree's build-hf/iv_render)
"""
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import soundfile as sf

from hall_front import MAIN, R, SR, VERS

if os.environ.get("IV_CHECKS") == "ease":  # renders/hall_front_ease's versions (A, E, F, the pick) and its gestures too
    from hall_front_ease import VERS

TMP = tempfile.mkdtemp(prefix="hf_checks_")
MAT = MAIN + "/renders/_material"
BASE = dict(space="HALL", attack="NATURAL", tone=0.5, era=0.0, drift=0.5, time=0.2, size=0.5, decay=0.5, mix=1.0)


def clicks(x, fc=3000.0):
    X = np.fft.rfft(x)
    X[np.fft.rfftfreq(len(x), 1 / SR) < fc] = 0
    h = np.fft.irfft(X, len(x))
    n = len(h) // 48
    e = (h[:n * 48].reshape(n, 48) ** 2).mean(axis=1)
    near = sum(np.roll(e, k) for k in (4, 3, 2, -2, -3, -4)) / 6.0
    idx = np.arange(504, n - 5)
    idx = idx[e[idx] > 1e-9]
    if not len(idx):
        return -99.0, 0.0
    r = 10 * np.log10(e[idx] / (near[idx] + 1e-30))
    i = int(np.argmax(r))
    return float(r[i]), idx[i] / 1000.0


def stim(name, secs, tail, gain_db=0.0):
    out = f"{TMP}/{name}_{secs}_{tail}_{gain_db:+.0f}.wav"
    if not os.path.exists(out):
        x, _ = sf.read(f"{MAT}/{name}.wav", always_2d=True)
        if x.shape[1] == 1:
            x = np.repeat(x, 2, axis=1)
        x = x[: secs * SR] * 10 ** (gain_db / 20)
        sf.write(out, np.concatenate([x, np.zeros((tail * SR, 2))]), SR, subtype="FLOAT")
    return out


def auto(name, body):
    p = f"{TMP}/{name}.json"
    json.dump(body, open(p, "w"))
    return p


def knob(key, a, b):
    return {"breakpoints": [{"t": 0, "key": key, "value": a}, {"t": 4.0, "key": key, "value": a},
                            {"t": 4.3, "key": key, "value": b}, {"t": 8.0, "key": key, "value": b},
                            {"t": 8.3, "key": key, "value": a}]}


def sw(key, a, b):
    return {"breakpoints": [{"t": 0, "key": key, "value": a}, {"t": 3.999, "key": key, "value": a},
                            {"t": 4.0, "key": key, "value": b}, {"t": 7.999, "key": key, "value": b},
                            {"t": 8.0, "key": key, "value": a}]}


def merge(*parts):
    return {"breakpoints": sorted(sum((p["breakpoints"] for p in parts), []), key=lambda b: b["t"])}


GESTURES = [("size", auto("size", knob("size", 0.3, 0.85))),
            ("decay", auto("decay", knob("decay", 0.4, 0.95))),
            ("to_canyon", auto("canyon", sw("space", 0.5, 1.0))),
            ("to_plate", auto("plate", sw("space", 0.5, 0.0))),
            ("freeze", auto("freeze", {"buttons": [[4.0, 4.1], [8.0, 8.1]]}))]
if os.environ.get("IV_CHECKS") == "ease":
    # the first answer's easing crossed both ways (DECAY 0.5 -> 0.8), and a SIZE move during a HALL <-> CANYON change
    GESTURES += [("decay_ease", auto("decay_ease", knob("decay", 0.5, 0.8))),
                 ("canyon_size", auto("canyon_size", merge(sw("space", 0.5, 1.0), knob("size", 0.3, 0.85))))]


def render(job):
    key, src, sets, hook, au = job
    env = {k: v for k, v in os.environ.items() if not k.startswith("IV_")}
    if hook:
        env["IV_HALL_FRONT"] = hook
    fd, out = tempfile.mkstemp(suffix=".wav", dir=TMP)
    os.close(fd)
    args = [R, src, out] + sum([["--set", f"{k}={v}"] for k, v in sets.items()], []) + (["--auto", au] if au else [])
    p = subprocess.run(args, env=env, capture_output=True, text=True)
    if p.returncode:
        sys.exit(p.stderr)
    y = sf.read(out, always_2d=True)[0]
    os.unlink(out)
    return key, y


def rms_db(y, a, b):
    s = y[int(a * SR): int(b * SR)]
    return 10 * np.log10((s ** 2).mean() + 1e-30)


if __name__ == "__main__":
    jobs = []
    for tag, hook in VERS:
        for src in ("pad", "drums"):
            for g, au in GESTURES:
                jobs.append(((tag, src, g), stim(src, 12, 0), BASE, hook, au))
        for onset in ("NATURAL", "SHIMMER"):
            for gdb in (0.0, 6.0):
                jobs.append(((tag, onset, gdb), stim("pad", 20, 70, gdb), dict(BASE, decay=1.0, attack=onset), hook, None))
    with ThreadPoolExecutor(8) as pool:
        out = dict(pool.map(render, jobs))
    print("Clicks: the worst 1 ms frame > 3 kHz, dB over its neighbours (L / R / mono), each gesture; then the worst over all")
    worst = {}
    for tag, _ in VERS:
        row = []
        w = -99.0
        for src in ("pad", "drums"):
            for g, _a in GESTURES:
                y = out[(tag, src, g)]
                c = [clicks(y[:, 0])[0], clicks(y[:, 1])[0], clicks(y.mean(axis=1))[0]]
                w = max(w, max(c))
                row.append(f"{src[0]}{g}:{max(c):4.1f}")
        worst[tag] = w
        print(f"  {tag:17s} " + " ".join(row) + f"   worst {w:4.1f}")
    print("\nEndless holds (the pad 20 s, then held): RMS dB at 25-30 s / 85-90 s, the most a later 5 s window rises over 25-30 s")
    for tag, _ in VERS:
        row = []
        for onset in ("NATURAL", "SHIMMER"):
            for gdb in (0.0, 6.0):
                y = out[(tag, onset, gdb)]
                ref = rms_db(y, 25, 30)
                rise = max(rms_db(y, t, t + 5) - ref for t in range(30, 86, 5))
                row.append(f"{onset[:3]}{gdb:+.0f}dB {ref:6.1f}/{rms_db(y, 85, 90):6.1f} rise {rise:+.1f}")
        print(f"  {tag:17s} " + " | ".join(row))
