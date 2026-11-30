"""HALL's onset and width, measured (docs/research/hall-front-2026-11-29.md; proto/hall-front).

Width: the wet (BLEND full) of HALL, PLATE and CANYON on stereo music (pad, piano, drums) and a mono source (lead),
per octave band 63 Hz-8 kHz: the zero-lag L/R correlation and the side-to-mid power (dB). At several DECAY and SIZE.
Onset: one click (centred), the wet's energy envelope (5 ms RMS): its peak (ms), C80 (dB, 0-80 ms over the rest) and
the early (0-80 ms) and late (80-500 ms) L/R correlation per band.

Usage: <main>/.venv/bin/python tools/pages/hall_front_measure.py [width|onset|all] [IV_HALL_FRONT=...]
  IV_RENDER: the renderer (this worktree's build-hf/iv_render). Extra env (the hook) passes through.
"""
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
R = os.environ.get("IV_RENDER", REPO_ + "/build-hf/iv_render")
MAT = MAIN + "/renders/_material"
SR = 48000
BANDS = [63, 125, 250, 500, 1000, 2000, 4000, 8000]
TMP = tempfile.mkdtemp(prefix="hf_measure_")


def stim(name, secs=12.0, tail=4.0):
    out = f"{TMP}/{name}.wav"
    if not os.path.exists(out):
        if name == "click":
            x = np.zeros((int(3 * SR), 2))
            x[int(0.1 * SR)] = 0.5
        else:
            x, _ = sf.read(f"{MAT}/{name}.wav", always_2d=True)
            if x.shape[1] == 1:
                x = np.repeat(x, 2, axis=1)
            x = np.concatenate([x[: int(secs * SR)], np.zeros((int(tail * SR), 2))])
        sf.write(out, x, SR, subtype="FLOAT")
    return out


def render(job):
    src, sets, env_extra = job
    env = {k: v for k, v in os.environ.items() if not k.startswith("IV_") or k in ("IV_HALL_FRONT",)}
    env.update(env_extra)
    fd, out = tempfile.mkstemp(suffix=".wav", dir=TMP)
    os.close(fd)
    args = [R, src, out] + sum([["--set", f"{k}={v}"] for k, v in sets.items()], [])
    p = subprocess.run(args, env=env, capture_output=True, text=True)
    if p.returncode:
        sys.exit(p.stderr)
    y = sf.read(out, always_2d=True)[0]
    os.unlink(out)
    return y


def band(x, f0):
    X = np.fft.rfft(x, axis=0)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X[(f < f0 / np.sqrt(2)) | (f >= f0 * np.sqrt(2))] = 0
    return np.fft.irfft(X, len(x), axis=0)


def width(y):
    """Per band: (correlation, side-to-mid dB); and broadband."""
    out = []
    for f0 in BANDS + [None]:
        b = y if f0 is None else band(y, f0)
        L, Rr = b[:, 0], b[:, 1]
        c = np.dot(L, Rr) / np.sqrt(np.dot(L, L) * np.dot(Rr, Rr) + 1e-30)
        m, s = 0.5 * (L + Rr), 0.5 * (L - Rr)
        out.append((c, 10 * np.log10((s @ s + 1e-30) / (m @ m + 1e-30))))
    return out


def mono_fold(y):
    """The mono sum's power against the stereo mean power (dB): 0 = no loss (centred), -3 = uncorrelated."""
    m = 0.5 * (y[:, 0] + y[:, 1])
    return 10 * np.log10((m @ m) / (0.5 * ((y[:, 0] @ y[:, 0]) + (y[:, 1] @ y[:, 1]))) + 1e-30)


def onset(y):
    t0 = int(0.1 * SR)
    w = y[t0:]
    e = (w ** 2).sum(axis=1)
    mm = w.mean(axis=1)
    env = np.convolve(mm * mm, np.ones(48) / 48, mode="same")  # 1 ms power of the mono sum (as plateau_compare.py)
    pk = env[: int(1.0 * SR)].argmax() / SR * 1000
    i0 = int(np.argmax(env > env.max() * 1e-3))  # first sound: -30 dB re the peak
    first = i0 / SR * 1000
    a, b = int(0.08 * SR), int(3.0 * SR)
    c80 = 10 * np.log10(e[:a].sum() / (e[a:b].sum() + 1e-30))
    c20 = 10 * np.log10(e[: int(0.02 * SR)].sum() / (e[int(0.02 * SR):b].sum() + 1e-30))
    early, late = w[:a], w[a: int(0.5 * SR)]
    # the first 100 ms's spikiness (kurtosis of the mono sum, as the Plateau note)
    seg = mm[i0 + int(0.02 * SR): i0 + int(0.12 * SR)]  # excess kurtosis 20-120 ms after the first sound (0 smooth)
    kurt = float(np.mean(seg ** 4) / (np.mean(seg ** 2) ** 2 + 1e-30) - 3)
    # the build-up: each window's mean power (both sides) re the loudest of them, dB
    wins = [(0, 10), (10, 20), (20, 40), (40, 80), (80, 160), (160, 320)]
    pw = [e[int(a * SR / 1000): int(b * SR / 1000)].mean() for a, b in wins]
    build = [10 * np.log10(p / max(pw) + 1e-30) for p in pw]
    return dict(build=build, peak=pk, first=first, c80=c80, c20=c20, kurt=kurt, early=width(early), late=width(late))


def fmt(ws):
    return " ".join(f"{c:+.2f}/{sm:+5.1f}" for c, sm in ws)


HALL = dict(space="HALL", attack="NATURAL", tone=0.5, era=0.0, drift=0.5, time=0.0, mix=1.0)  # DEPTH 0: no predelay


def main(what):
    env_extra = {}
    head = "band Hz: " + " ".join(f"{b:>10d}" for b in BANDS) + "      broad   (corr/side-to-mid dB)"
    if what in ("width", "all"):
        jobs, keys = [], []
        for space in ("HALL", "PLATE", "CANYON"):
            for decay, size in ((0.3, 0.5), (0.5, 0.5), (0.8, 0.5), (0.5, 0.15), (0.5, 0.9), (1.0, 0.5)):
                if space != "HALL" and (decay, size) not in ((0.5, 0.5), (0.8, 0.5)):
                    continue
                for src in ("pad", "piano", "drums", "lead"):
                    keys.append((space, decay, size, src))
                    jobs.append((stim(src), dict(HALL, space=space, decay=decay, size=size), env_extra))
        # HALL with the still lows off (one tank): what the lows' narrowing does
        for src in ("pad", "piano", "drums", "lead"):
            keys.append(("HALL_nolows", 0.5, 0.5, src))
            jobs.append((stim(src), dict(HALL, decay=0.5, size=0.5), {"IV_STILL_LOWS": "0"}))
        with ThreadPoolExecutor(8) as pool:
            ys = list(pool.map(render, jobs))
        print(head)
        res = {}
        for k, y in zip(keys, ys):
            y = y[int(0.5 * SR):]
            res[k] = (width(y), mono_fold(y))
            print(f"{k[0]:12s} D{k[1]:.2f} S{k[2]:.2f} {k[3]:6s} {fmt(res[k][0])}  mono {res[k][1]:+.1f}")
        print("\nmeans over pad/piano/drums (stereo music):")
        groups = sorted({k[:3] for k in keys})
        for g in groups:
            ws = np.mean([res[g + (s,)][0] for s in ("pad", "piano", "drums")], axis=0)
            mf = np.mean([res[g + (s,)][1] for s in ("pad", "piano", "drums")])
            print(f"{g[0]:12s} D{g[1]:.2f} S{g[2]:.2f} music  {fmt(ws)}  mono {mf:+.1f}")
    if what in ("onset", "all"):
        jobs, keys = [], []
        for space, decay, size in (("HALL", 0.4, 0.5), ("HALL", 0.4, 0.15), ("HALL", 0.4, 0.9), ("HALL", 0.7, 0.5),
                                   ("PLATE", 0.4, 0.5), ("CANYON", 0.3, 0.5)):
            keys.append((space, decay, size))
            jobs.append((stim("click"), dict(HALL, space=space, decay=decay, size=size), env_extra))
        with ThreadPoolExecutor(8) as pool:
            ys = list(pool.map(render, jobs))
        print("\nclick: peak ms, first (-30 dB) ms, C80, C20, kurtosis; early 0-80 ms and late 80-500 ms widths")
        print(head)
        for k, y in zip(keys, ys):
            o = onset(y)
            print(f"{k[0]:7s} D{k[1]:.2f} S{k[2]:.2f} peak {o['peak']:5.0f} first {o['first']:4.1f} C80 {o['c80']:+5.1f} "
                  f"C20 {o['c20']:+5.1f} kurt {o['kurt']:4.1f}  build 0-10/10-20/20-40/40-80/80-160/160-320 ms "
                  + " ".join(f"{b:+.0f}" for b in o["build"]))
            print("   early " + fmt(o["early"]))
            print("   late  " + fmt(o["late"]))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "all")
