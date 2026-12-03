"""Musical test material (48 kHz stereo float WAVs in $IV_MEASURE_DIR/w/mat), all peaking at -4 dBFS (inputs in the amber).
plucks: a Karplus-Strong melody (A minor pentatonic, 110-440 Hz), stabs: dub-style saw-triad stabs on the offbeat,
skank: the stimulus 04_skank re-levelled, pluck_<midi>: four plucks of one pitch 0.35 s apart then 4 s of tail
(the resonance hunt), stab_<midi>: the same with a minor-triad stab rooted on that pitch."""
import numpy as np, soundfile as sf, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from ivrun import FS, TMP, M

OUT = f"{TMP}/mat"; os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)
PEAK_DB = -4.0


def hz(m): return 440.0 * 2 ** ((m - 69) / 12)


def ks(f, dur=1.2, bright=0.5):
    """Karplus-Strong pluck."""
    n = int(dur * FS); p = FS / f; L = int(p); frac = p - L
    buf = rng.uniform(-1, 1, L)
    # a brighter or duller pick: pre-filter the burst
    for _ in range(int((1 - bright) * 4)):
        buf = 0.5 * (buf + np.roll(buf, 1))
    out = np.zeros(n); line = list(buf); idx = 0
    y = np.zeros(n)
    d = np.concatenate([buf, np.zeros(n)])
    for i in range(n):
        a = d[i]; b = d[i + 1]
        v = 0.996 * (0.5 * (a + b))
        d[i + L] = v if i + L < len(d) else 0
        y[i] = a
    env = np.exp(-np.arange(n) / (0.5 * FS))
    return y * env


def saw(f, n):
    t = np.arange(n) / FS
    ph = (f * t) % 1.0
    return 2 * ph - 1


def onepole_lp(x, fc):
    a = np.exp(-2 * np.pi * fc / FS); y = np.zeros_like(x); s = 0.0
    for i in range(len(x)):
        s = (1 - a) * x[i] + a * s; y[i] = s
    return y


def stab(root, dur=0.18):
    n = int(dur * FS) + int(0.05 * FS)
    x = sum(saw(hz(root + k), n) for k in (0, 3, 7, 12)) / 4
    env = np.minimum(1, np.arange(n) / (0.002 * FS)) * np.exp(-np.arange(n) / (0.06 * FS))
    return onepole_lp(onepole_lp(x * env, 2500), 2500)


def place(total_s, events):
    y = np.zeros(int(total_s * FS))
    for t, sig in events:
        s = int(t * FS); e = min(len(y), s + len(sig)); y[s:e] += sig[:e - s]
    return y


def save(y, name):
    y = y * 10 ** (PEAK_DB / 20) / np.abs(y).max()
    sf.write(f"{OUT}/{name}.wav", np.stack([y, y], 1).astype(np.float32), FS, subtype="FLOAT")


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("all", "music"):
        pent = [45, 48, 50, 52, 55, 57, 60, 62, 64, 67, 69]
        ev = []; t = 0.5
        for k in range(32):
            ev.append((t, ks(hz(pent[rng.integers(len(pent))]), 1.5, 0.6)))
            t += [0.25, 0.5, 0.5, 0.75][rng.integers(4)]
        save(place(t + 6, ev), "plucks")
        ev = []; spb = 60 / 90
        roots = [45, 45, 48, 43]
        for bar in range(8):
            for beat in range(4):
                ev.append((0.5 + (bar * 4 + beat + 0.5) * spb, stab(roots[bar % 4] + 12)))
        save(place(0.5 + 32 * spb + 6, ev), "stabs")
        x, fs = sf.read(f"{M}/test_audio/stimulus/04_skank.wav", always_2d=True)
        save(x[:, 0], "skank")
    if which in ("all", "hunt"):
        for m in range(40, 68):  # E2 82 Hz .. G4 392 Hz
            save(place(5.6, [(0.2 + 0.35 * k, ks(hz(m), 1.0, 0.7)) for k in range(4)]), f"pluck_{m}")
            save(place(5.6, [(0.2 + 0.35 * k, stab(m)) for k in range(4)]), f"stab_{m}")
