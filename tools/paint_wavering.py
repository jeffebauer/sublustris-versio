#!/usr/bin/env python3
"""Paint wavering hunt (docs/research/paint-wavering-2026-11-30.md): how much a frozen pad wavers, per 100 ms.

Usage:
  paint_wavering.py measure <wet.wav|.mp3> [more ...] [--from S] [--to S] [--every S]
      prints, per --every seconds (default 0.5 s, from 100 ms frames), three measures on the wet:
        flux   the pad's frame-to-frame spectral change, 100-1500 Hz (dB per 100 ms; a still pad ~0.3-0.6,
               a chorus that beats 1-3 dB): mean |dB(t) - dB(t-0.1 s)| over the bins within 40 dB of the frame's top
        am     the chord's low partials' level wobble (dB): per partial (D3 A3 C4 D4 E4 F4, below the melody's
               lowest A4), the std of its peak level over the last 1 s, averaged
        fm     the same partials' pitch wobble (cents): the std of each one's peak frequency (0.5 s Hann,
               parabolic peak) over the last 1 s, averaged
  paint_wavering.py onset <wet> --after S [--base-from S --base-to S] [--k K]
      the first 100 ms frame after S where flux, smoothed over 0.3 s, rises over K x (default 2) its median
      between base-from and base-to: when the wavering starts.

Only needs numpy and soundfile (ffmpeg for .mp3). The renders themselves come from tools/paint_wavering.sh.
"""
import subprocess
import sys
import tempfile

import numpy as np
import soundfile as sf

SR = 48000
PARTIALS = [146.83, 220.00, 261.63, 293.66, 329.63, 349.23]  # D3 A3 C4 D4 (D3's 2nd) E4 F4: the chord alone


def load(path: str) -> np.ndarray:
    if path.endswith(".mp3"):
        with tempfile.NamedTemporaryFile(suffix=".wav") as f:
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-c:a", "pcm_f32le", "-ar", str(SR), f.name], check=True)
            x, sr = sf.read(f.name, always_2d=True)
    else:
        x, sr = sf.read(path, always_2d=True)
    assert sr == SR, f"{path}: {sr} Hz"
    return x.mean(axis=1)


def frames(x: np.ndarray, win_s: float, hop_s: float = 0.1, nfft: int | None = None):
    w = int(win_s * SR)
    h = int(hop_s * SR)
    nfft = nfft or w
    win = np.hanning(w)
    t, spec = [], []
    for s in range(0, len(x) - w, h):
        spec.append(np.abs(np.fft.rfft(x[s:s + w] * win, nfft)))
        t.append((s + w / 2) / SR)
    return np.array(t), np.array(spec), np.fft.rfftfreq(nfft, 1 / SR)


def flux(x: np.ndarray):
    t, S, f = frames(x, 0.2)
    band = (f >= 100) & (f <= 1500)
    d = 20 * np.log10(S[:, band] + 1e-9)
    out = np.zeros(len(t))
    for i in range(1, len(t)):
        top = max(d[i].max(), d[i - 1].max())
        m = (d[i] > top - 40) | (d[i - 1] > top - 40)
        out[i] = np.abs(d[i][m] - d[i - 1][m]).mean() if m.any() else 0.0
    return t, out


def partials(x: np.ndarray):
    t, S, f = frames(x, 0.3, nfft=1 << 16)
    df = f[1]
    lev = np.zeros((len(t), len(PARTIALS)))
    frq = np.zeros_like(lev)
    for j, p in enumerate(PARTIALS):
        lo, hi = int((p - 5) / df), int((p + 5) / df) + 1
        seg = S[:, lo:hi]
        k = seg.argmax(axis=1)
        k = np.clip(k, 1, seg.shape[1] - 2)
        a, b, c = (np.log(seg[np.arange(len(t)), k + o] + 1e-12) for o in (-1, 0, 1))
        off = 0.5 * (a - c) / (a - 2 * b + c + 1e-12)
        frq[:, j] = (lo + k + off) * df
        lev[:, j] = 20 * np.log10(np.exp(b - 0.25 * (a - c) * off) + 1e-12)
    return t, lev, frq


def rolling_std(v: np.ndarray, n: int) -> np.ndarray:
    out = np.full(len(v), np.nan)
    for i in range(n, len(v) + 1):
        out[i - 1] = v[i - n:i].std(axis=0).mean() if v.ndim > 1 else v[i - n:i].std()
    return out


def measures(path: str):
    x = load(path)
    tf, fl = flux(x)
    tp, lev, frq = partials(x)
    am = rolling_std(lev, 5)
    cents = 1200 * np.log2(frq / np.median(frq, axis=0))
    fm = rolling_std(cents, 5)
    return tf, fl, tp, am, fm


def cmd_measure(paths, t0, t1, every):
    rows = {}
    for p in paths:
        tf, fl, tp, am, fm = measures(p)
        rows[p] = (tf, fl, tp, am, fm)
    edges = np.arange(t0, t1 + 1e-9, every)
    print("t (s)  " + "  ".join(f"{'#' + str(i + 1):>17}" for i in range(len(paths))))
    print("       " + "  ".join(f"{'flux   am    fm':>17}" for _ in paths))
    for a in edges[:-1]:
        b = a + every
        cells = []
        for p in paths:
            tf, fl, tp, am, fm = rows[p]
            m1 = (tf >= a) & (tf < b)
            m2 = (tp >= a) & (tp < b)
            cells.append(f"{fl[m1].mean():5.2f} {np.nanmean(am[m2]):5.2f} {np.nanmean(fm[m2]):5.1f}")
        print(f"{a:5.1f}  " + "  ".join(f"{c:>17}" for c in cells))
    for i, p in enumerate(paths):
        print(f"#{i + 1} {p}")


def cmd_onset(path, after, b0, b1, k):
    _, _, tf, am, fm = measures(path)
    base = np.nanmedian(am[(tf >= b0) & (tf < b1)])
    hit = np.where((tf > after) & (am > k * base))[0]
    print(f"{path}: partials' level wobble {base:.2f} dB ({b0}-{b1} s); " +
          (f"first over {k}x after {after} s: {tf[hit[0]]:.2f} s ({am[hit[0]]:.2f} dB; the 0.5 s window ends there)" if len(hit) else "never over"))


def opt(args, name, default):
    if name in args:
        i = args.index(name)
        v = float(args[i + 1])
        del args[i:i + 2]
        return v
    return default


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    cmd = a.pop(0)
    if "--partials" in a:
        i = a.index("--partials")
        PARTIALS[:] = [float(v) for v in a[i + 1].split(",")]
        del a[i:i + 2]
    if cmd == "measure":
        t0, t1, ev = opt(a, "--from", 0.0), opt(a, "--to", 28.0), opt(a, "--every", 0.5)
        cmd_measure(a, t0, t1, ev)
    elif cmd == "onset":
        after, b0, b1, k = opt(a, "--after", 1.7), opt(a, "--base-from", 2.5), opt(a, "--base-to", 4.0), opt(a, "--k", 2.0)
        for p in a:
            cmd_onset(p, after, b0, b1, k)
    else:
        sys.exit(__doc__)
