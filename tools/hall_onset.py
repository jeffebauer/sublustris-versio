#!/usr/bin/env python3
"""HALL onset chorus hunt (docs/research/hall-onset-chorus-2026-11-30.md): when a held chord's lines start to waver.

Usage:
  hall_onset.py <dry.wav> <wet.wav> [more wet ...] [--to S] [--every S] [--mix B] [--partials f1,f2,...]
      The chord's partials: --partials, or the 6 strongest isolated peaks 100 Hz-2 kHz in the dry's 0.1-1.5 s (no
      neighbour within 25 Hz less than 25 dB under it: a piano's unison strings sit 1-2 Hz apart and beat in the dry
      itself); each at the dry's own pitch (its demodulated median there). Per --every seconds (default 0.1) from 0 to --to (default 4):
        wob  pitch wobble, cents: |instantaneous frequency - the dry's| per partial (demodulated, a 100 ms Hann
             lowpass by default, --lp S; about that much time resolution), weighted by the partial's level, averaged over the step
        st   line steadiness, %: per partial, |sum z|^2 / (N sum |z|^2) of the demodulated line over 200 ms around the
             step (100 % a single steady line; a chorus of detuned copies falls), level-weighted
      --mix B: measure dry*cos(B pi/2) + wet*sin(B pi/2) instead of each wet (the site's fader law; BLEND 1 o'clock 0.6).
      Last: the onset (first step after 0.2 s where wob is over twice its 0.1-0.5 s median and stays so for 0.3 s) and
      the rise (from there to 90 % of its 2-4 s level).
Only numpy and soundfile.
"""
import sys

import numpy as np
import soundfile as sf

SR = 48000
LP = 0.1  # the demodulation lowpass (s): --lp


def mono(path):
    x, sr = sf.read(path, always_2d=True)
    assert sr == SR, path
    return x


def demod(x, f0, L=None):
    L = L or LP
    n = np.arange(len(x))
    z = x * np.exp(-2j * np.pi * f0 * n / SR)
    h = np.hanning(int(L * SR))
    h /= h.sum()
    N = 1 << int(np.ceil(np.log2(len(z) + len(h))))
    y = np.fft.ifft(np.fft.fft(z, N) * np.fft.fft(h, N))[len(h) // 2:len(h) // 2 + len(z)][::48]  # 1 kHz
    return y


def strongest(m, lo=100.0, hi=2000.0, k=6, gap=25.0, within=25.0):
    """The k strongest isolated peaks in the dry's 0.1-1.5 s: no other peak within `gap` Hz less than `within` dB
    under it (a piano's unison strings, 1-2 Hz apart, beat in the dry itself and would read as wobble)."""
    s = m[int(0.1 * SR): int(1.5 * SR)]
    S = np.abs(np.fft.rfft(s * np.hanning(len(s)), 1 << 18))
    f = np.fft.rfftfreq(1 << 18, 1 / SR)
    dB = 20 * np.log10(S + 1e-12)
    pk = [i for i in range(1, len(S) - 1) if S[i] > S[i - 1] and S[i] > S[i + 1] and lo < f[i] < hi and dB[i] > dB.max() - 40]
    pk = sorted(pk, key=lambda i: -dB[i])[:40]  # the 40 strongest peaks: the candidates and their neighbours
    iso = [i for i in pk if not any(j != i and abs(f[j] - f[i]) < gap and dB[j] > dB[i] - within for j in pk)]
    return sorted(float(f[i]) for i in sorted(iso, key=lambda i: -dB[i])[:k])


def refine(m, f):
    """The dry's own pitch of each partial: the median instantaneous frequency of its demodulated line, 0.2-1.4 s."""
    y = demod(m, f)
    inst = np.diff(np.unwrap(np.angle(y))) * 1000 / (2 * np.pi)
    return f + float(np.median(inst[200:1400]))


def measure(m, partials, to, every):
    W, C, Z = [], [], []
    for f in partials:
        y = demod(m, f)
        inst = np.diff(np.unwrap(np.angle(y))) * 1000 / (2 * np.pi)  # Hz off f, at 1 kHz
        C.append(np.abs(1200 * np.log2(np.maximum(f + inst, 1e-3) / f)))
        W.append(np.abs(y[1:]) ** 2)
        Z.append(y[1:])
    C, W, Z = np.array(C), np.array(W), np.array(Z)
    steps = np.arange(0.0, to - 1e-9, every)
    wob, st = [], []
    for a in steps:
        i0, i1 = int(a * 1000), int((a + every) * 1000)
        w = W[:, i0:i1]
        wob.append(float((C[:, i0:i1] * w).sum() / (w.sum() + 1e-30)))
        j0, j1 = max(0, int((a + every / 2 - 0.1) * 1000)), int((a + every / 2 + 0.1) * 1000)
        z = Z[:, j0:j1]
        p = (np.abs(z) ** 2).sum(1)
        coh = np.abs(z.sum(1)) ** 2 / (z.shape[1] * p + 1e-30)
        st.append(float(100 * (coh * p).sum() / (p.sum() + 1e-30)))
    return steps, np.array(wob), np.array(st)


def onset(steps, wob, every):
    base = np.median(wob[(steps >= 0.1) & (steps < 0.5)])
    n = max(1, int(round(0.3 / every)))
    for i, t in enumerate(steps):
        if t > 0.2 and i + n <= len(wob) and (wob[i:i + n] > 2 * base).all():
            top = np.median(wob[steps >= 2.0]) if (steps >= 2.0).any() else wob[-1]
            k = next((j for j in range(i, len(wob)) if wob[j] >= 0.9 * top), None)
            return base, t, (steps[k] - t if k is not None else float("nan")), top
    return base, float("nan"), float("nan"), float("nan")


def opt(a, name, default, cast=float):
    if name in a:
        i = a.index(name)
        v = cast(a[i + 1])
        del a[i:i + 2]
        return v
    return default


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2:
        sys.exit(__doc__)
    to, every, mix = opt(a, "--to", 4.0), opt(a, "--every", 0.1), opt(a, "--mix", None)
    LP = opt(a, "--lp", LP)
    given = opt(a, "--partials", None, str)
    dry = mono(a[0])
    dm = dry.mean(axis=1)
    partials = [refine(dm, f) for f in ([float(v) for v in given.split(",")] if given else strongest(dm))]
    print("partials (Hz): " + ", ".join(f"{f:.2f}" for f in partials) + (f"; the mix at BLEND {mix}" if mix is not None else "; wet"))
    rows = []
    for p in a[1:]:
        w = mono(p)
        n = min(len(w), len(dry))
        x = (dry[:n] * np.cos(mix * np.pi / 2) + w[:n] * np.sin(mix * np.pi / 2)) if mix is not None else w[:n]
        rows.append((p, *measure(x.mean(axis=1), partials, to, every)))
    if "--windows" in a:
        a.remove("--windows")
    WIN = [(0.3, 0.6), (0.6, 0.9), (0.9, 1.2), (1.2, 1.6), (2.0, 3.0)]
    print("t (s)  " + "  ".join(f"{'#' + str(i + 1) + ' wob   st':>13}" for i in range(len(rows))))
    for k, t in enumerate(rows[0][1]):
        print(f"{t:5.2f}  " + "  ".join(f"{r[2][k]:7.1f} {r[3][k]:5.1f}" for r in rows))
    print("windows (s): " + "  ".join(f"{a0:.1f}-{a1:.1f}" for a0, a1 in WIN) + "   (wobble c / steadiness %)")
    for i, (p, steps, wob, st) in enumerate(rows):
        cells = []
        for a0, a1 in WIN:
            m = (steps >= a0 - 1e-9) & (steps < a1 - 1e-9)
            cells.append(f"{np.mean(wob[m]):4.1f}/{np.mean(st[m]):3.0f}" if m.any() else "   -   ")
        print(f"#{i + 1} " + "  ".join(cells) + f"  {p}")
    for i, (p, steps, wob, st) in enumerate(rows):
        base, t0, rise, top = onset(steps, wob, every)
        print(f"#{i + 1} {p}: wobble {base:.1f} c at 0.1-0.5 s; onset {t0:.2f} s; to 90 % of its 2-4 s level "
              f"({top:.1f} c) in {rise:.2f} s; steadiness 0.1-0.5 s {np.mean(st[(steps >= 0.1) & (steps < 0.5)]):.0f} %, "
              f"2-4 s {np.mean(st[steps >= 2.0]):.0f} %")
