#!/usr/bin/env python3
"""Chorus or slow drift? (docs/research/hall-slow-drift-2026-11-30.md). Import and call:
  char(y, partials, a, b)  -> (wobble cents, AM %, one-voice %)
  char2(y, partials, a, b) -> (beat rate Hz, sway cents: the lines pitch moving together, own cents: the rest)
y: a render (frames x 2), partials: the lines (Hz, at the source pitch), a-b: the window (s). numpy only, plus hall_onset."""
import sys, numpy as np
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import hall_onset as ho
SR = 48000
def smooth(x, n):
    h = np.hanning(n); h /= h.sum(); return np.convolve(x, h, mode='same')
def char(y, partials, a, b):
    m = y.mean(1) if y.ndim > 1 else y
    W, AM, OV, WB = [], [], [], []
    for f in partials:
        z = ho.demod(m, f)[1:]  # 1 kHz
        inst = np.diff(np.unwrap(np.angle(z))) * 1000 / (2 * np.pi)
        i0, i1 = int(a * 1000), int(b * 1000)
        env = np.abs(z)
        slow = smooth(env, 1000)
        am = np.std(env[i0:i1] / (slow[i0:i1] + 1e-30) - smooth(env, 200)[i0:i1] * 0 - 0)  # beating around the 1 s envelope
        am = np.std(smooth(env, 50)[i0:i1] / (slow[i0:i1] + 1e-30))
        # follow the line's slow pitch (300 ms), then coherence over 400 ms
        sp = smooth(np.concatenate([[0], inst]), 300)
        ph = np.cumsum(sp) * 2 * np.pi / 1000
        zc = z * np.exp(-1j * ph)
        co = []
        for j in range(i0, i1 - 400, 200):
            s = zc[j:j + 400]; co.append(np.abs(s.sum()) ** 2 / (len(s) * (np.abs(s) ** 2).sum() + 1e-30))
        w = (env[i0:i1] ** 2).mean()
        W.append(w); AM.append(100 * am); OV.append(100 * np.mean(co))
        WB.append(np.mean(np.abs(1200 * np.log2(np.maximum(f + inst[i0:i1], 1e-3) / f))))
    W = np.array(W) / sum(W)
    return float(np.dot(W, WB)), float(np.dot(W, AM)), float(np.dot(W, OV))


def char2(y, partials, a, b):
    """(beat rate Hz: the centroid of the lines' level beating, 0.1-8 Hz; sway cents: the part of the lines' pitch
    moving together, the level-weighted mean signed deviation's rms, the seasick part; own cents: the rest)."""
    m = y.mean(1) if y.ndim > 1 else y
    rates, Ws, C = [], [], []
    for f in partials:
        z = ho.demod(m, f)[1:]
        i0, i1 = int(a * 1000), int(b * 1000)
        env = np.abs(z)
        r = smooth(env, 50)[i0:i1] / (smooth(env, 1000)[i0:i1] + 1e-30) - 1
        P = np.abs(np.fft.rfft(r * np.hanning(len(r)))) ** 2; fr = np.fft.rfftfreq(len(r), 1e-3)
        k = (fr >= 0.1) & (fr <= 8); rates.append(float((P[k] * fr[k]).sum() / P[k].sum()))
        inst = np.diff(np.unwrap(np.angle(z))) * 1000 / (2 * np.pi)
        C.append(smooth(1200 * np.log2(np.maximum(f + inst, 1e-3) / f), 300)[i0:i1])
        Ws.append((env[i0:i1] ** 2).mean())
    Ws = np.array(Ws) / sum(Ws); C = np.array(C); C = C - np.median(C, axis=1, keepdims=True)
    common = (Ws[:, None] * C).sum(0)
    own = np.sqrt((Ws[:, None] * (C - common) ** 2).sum(0).mean())
    return float(np.dot(Ws, rates)), float(np.sqrt((common ** 2).mean())), float(own)
