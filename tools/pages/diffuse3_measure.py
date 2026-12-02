"""DIFFUSE v3 (echoes that melt; docs/research/diffuse-2026-12-02.md "Version 3"): a lone click's repeats, measured.

Renders a lone click through the cold build with IV_DIFFUSE_ECHO=2 (the echo loop alone in the wet, the tank muted) at
DIFFUSE 0 / 0.15 / 0.3 / 0.45 and SIZE small / big, finds each repeat (the loop's spacing), and per repeat window gives:
its level (dB against the first repeat), its spread (the time holding the middle 80 % of its energy, ms) and its kurtosis
(3 = noise, spiky >> 3). Then the same on the full wet (IV_DIFFUSE_ECHO=1) for the tail's tallest narrow spectral peak.

Usage: <main>/.venv/bin/python tools/pages/diffuse3_measure.py [renderer]   (default: build-echo/iv_render)
"""
import os
import subprocess
import sys
import tempfile

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "../.."))
R = sys.argv[1] if len(sys.argv) > 1 else REPO + "/build-echo/iv_render"
SR = 48000
COMMON = ["drift=0.5", "time=0", "tone=0.5", "attack=NATURAL", "mix=1", "decay=0.6"]
SIZES = {"small": 0.2, "big": 0.85}
DS = (0.0, 0.15, 0.3, 0.45)


def spacing(size):
    """The loop's spacing (s), as DiffuseVoicing.h's kEchoShortS .. kEchoLongS."""
    return 0.060 * (0.190 / 0.060) ** size


def render(inp, sets, env_extra):
    env = {k: v for k, v in os.environ.items() if not k.startswith("IV_")}
    env.update(env_extra)
    fd, out = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    p = subprocess.run([R, inp, out] + sum([["--set", s] for s in sets], []), env=env, capture_output=True, text=True)
    if p.returncode != 0:
        sys.exit(p.stderr)
    y = sf.read(out, always_2d=True, dtype="float64")[0]
    os.unlink(out)
    return y, p.stderr


def repeats(y, t0, T, n=8):
    """Per repeat k (1..n): the window [t0 + (k - 0.5) T, t0 + (k + 0.5) T)."""
    m = y.mean(axis=1)
    rows = []
    for k in range(1, n + 1):
        a, b = int((t0 + (k - 0.5) * T) * SR), int((t0 + (k + 0.5) * T) * SR)
        w = m[a:b]
        e = w ** 2
        tot = e.sum() + 1e-30
        c = np.cumsum(e) / tot
        spread = (np.searchsorted(c, 0.9) - np.searchsorted(c, 0.1)) / SR * 1000
        kurt = float(np.mean(w ** 4) / (np.mean(w ** 2) ** 2 + 1e-30))
        rows.append((10 * np.log10(tot), spread, kurt))
    ref = rows[0][0]
    return [(l - ref, s, k) for l, s, k in rows]


def tallest_peak(y, t0=0.7, t1=2.7):
    """The tail's tallest narrow spectral peak: dB over the sixth-octave median around it."""
    x = y[int(t0 * SR):int(t1 * SR)].mean(axis=1)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    p = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
    best = (0.0, 0.0)
    sel = np.where((f > 60) & (f < 8000))[0]
    for i in sel[::3]:
        lo, hi = np.searchsorted(f, f[i] / 2 ** (1 / 12)), np.searchsorted(f, f[i] * 2 ** (1 / 12))
        med = np.median(p[lo:hi]) + 1e-30
        r = 10 * np.log10(p[i] / med)
        if r > best[0]:
            best = (r, f[i])
    return best


if __name__ == "__main__":
    imp = np.zeros((int(4 * SR), 2))
    t0 = 0.2
    imp[int(t0 * SR)] = 0.5
    fd, inp = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    sf.write(inp, imp, SR, subtype="FLOAT")
    for sname, size in SIZES.items():
        T = spacing(size)
        print(f"SIZE {size} ({sname}): spacing {T * 1000:.0f} ms")
        for space in ("HALL",):
            for d in DS:
                y, err = render(inp, COMMON + [f"space={space}", f"size={size}", f"era={d}"], {"IV_DIFFUSE_ECHO": "2"})
                assert "the echo loop alone" in err, err
                rs = repeats(y, t0, T)
                print(f"  DIFFUSE {d:4.2f}  " + "  ".join(f"#{k + 1} {l:+5.1f}dB {s:4.1f}ms k{kk:5.1f}"
                                                         for k, (l, s, kk) in enumerate(rs[:6])))
    os.unlink(inp)
