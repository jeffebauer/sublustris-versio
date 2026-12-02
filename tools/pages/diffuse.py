"""renders/diffuse: what a DIFFUSE knob would do on Sublustris (a pick page, proto/diffuse).

A Modwiggler player asked to "replace WEAR with DIFFUSE" ("I prefer ice cold reverbs ... a nice DIFFUSE on a reverb is
hard to come by"). The idea: a separate "cold" firmware where WEAR's knob becomes DIFFUSE, from clear separate early
reflections (low) to an instant smooth wash (high), with no warmth (WEAR off, the Neve base off).
docs/research/diffuse-2026-12-02.md has the sources and the mapping.

  A_today        as shipped, WEAR 0 (the Neve base on)                      (no hooks)
  B_diffuse_0    cold, DIFFUSE 0: input diffusion off, loop's at a quarter   IV_COLD=1 IV_DIFFUSE=0
  C_diffuse_25   cold, DIFFUSE 0.25                                          IV_COLD=1 IV_DIFFUSE=0.25
  D_diffuse_50   cold, DIFFUSE 0.5: today's diffusion (+ ~17 ms of chain)   IV_COLD=1 IV_DIFFUSE=0.5
  E_diffuse_75   cold, DIFFUSE 0.75                                          IV_COLD=1 IV_DIFFUSE=0.75
  F_diffuse_100  cold, DIFFUSE 1: input allpasses 0.8, second chain 0.7, loop 0.7  IV_COLD=1 IV_DIFFUSE=1

Level-matched: each render is moved to its card's median loudness (K-weighted, ungated), then one gain for the whole
page (loudest peak at -1 dBFS). _verify.txt: per version the loudness before matching, the echo density and spikiness of
a single click's first 100 ms in each SPACE, the difference from A, and the worst 1 ms click frame.

Usage: <main checkout>/.venv/bin/python tools/pages/diffuse.py   (IV_RENDER: this worktree's build-diffuse/iv_render)
       -> renders/diffuse in the main checkout (IV_PAGE to move it).
"""
import hashlib
import math
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from shimmer_level import lufs

REPO_ = os.path.abspath(os.path.join(HERE, "../.."))
MAIN = REPO_.split("/.claude/worktrees/")[0]
R = os.environ.get("IV_RENDER", REPO_ + "/build-diffuse/iv_render")
PAGE = os.environ.get("IV_PAGE", MAIN + "/renders/diffuse")
MAT = MAIN + "/renders/_material"
SR = 48000
PEAK_CEILING_DB = -1.0
VERS = [("A_today", {})] + [(f"{l}_diffuse_{int(d * 100)}", {"IV_COLD": "1", "IV_DIFFUSE": str(d)})
                            for l, d in zip("BCDEF", (0.0, 0.25, 0.5, 0.75, 1.0))]
COMMON = ["drift=0.5", "time=0.5", "era=0", "tone=0.5", "size=0.5", "attack=NATURAL"]
rng = np.random.default_rng(7)


def dbg(x):
    return 10 ** (x / 20)


def load(name, t0, t1, tail, fade=0.05):
    y, sr = sf.read(f"{MAT}/{name}.wav", always_2d=True, dtype="float64")
    assert sr == SR
    x = y[int(t0 * SR):int(t1 * SR)].copy()
    n = int(fade * SR)
    x[-n:] *= np.linspace(1, 0, n)[:, None]
    return np.concatenate([x, np.zeros((int(tail * SR), 2))])


def click_snare():
    """A lone click, then a few snare hits (noise and a 190 Hz body): where every reflection shows."""
    y = np.zeros(int(13 * SR))
    y[int(0.3 * SR)] = 0.7
    n = int(0.25 * SR)
    t = np.arange(n) / SR
    for t0, g in ((3.0, -8), (5.0, -10), (6.5, -9), (7.25, -12)):
        body = np.sin(2 * np.pi * 190 * t * (1 - 0.15 * t)) * np.exp(-t / 0.04)
        noise = rng.standard_normal(n) * np.exp(-t / 0.07)
        s = 0.6 * body + 0.5 * noise
        s *= np.minimum(1, t / 0.001)
        i = int(t0 * SR)
        y[i:i + n] += s / np.max(np.abs(s)) * dbg(g)
    return np.stack([y, y], 1)


def stimuli():
    """(card, the space, DECAY, BLEND, signal, a line for the README)."""
    cs = click_snare()
    drums = load("drums", 0.0, 9.0, 5.0)
    notes = load("piano", 0.0, 6.3, 5.5)
    chord = load("piano", 6.3, 16.0, 6.0)
    pad = load("pad", 0.0, 13.0, 7.0, fade=1.0)
    return [
        ("01_click_snare_plate", "PLATE", 0.55, 1.0, cs),
        ("02_click_snare_hall", "HALL", 0.55, 1.0, cs),
        ("03_drums_canyon", "CANYON", 0.55, 1.0, drums),
        ("04_drums_plate_mix", "PLATE", 0.6, 0.5, drums),
        ("05_piano_notes_hall", "HALL", 0.6, 1.0, notes),
        ("06_piano_notes_plate", "PLATE", 0.6, 1.0, notes),
        ("07_piano_chord_canyon", "CANYON", 0.6, 1.0, chord),
        ("08_pad_hall", "HALL", 0.67, 1.0, pad),
        ("09_pad_canyon", "CANYON", 0.62, 1.0, pad),
    ]


def sha(y):
    return hashlib.sha1(np.ascontiguousarray(y, dtype=np.float32).tobytes()).hexdigest()[:12]


def clicks(x, fc=3000.0):
    """The worst 1 ms frame (> fc), dB over its neighbours (canyon_darken.clicks), its time and its own level."""
    X = np.fft.rfft(x.mean(axis=1))
    X[np.fft.rfftfreq(len(x), 1 / SR) < fc] = 0
    h = np.fft.irfft(X, len(x))
    n = len(h) // 48
    e = (h[:n * 48].reshape(n, 48) ** 2).mean(axis=1)
    near = sum(np.roll(e, k) for k in (4, 3, 2, -2, -3, -4)) / 6.0
    idx = np.arange(504, n - 5)
    idx = idx[e[idx] > 1e-9]
    if not len(idx):
        return -99.0, 0.0, -99.0
    r = 10 * np.log10(e[idx] / (near[idx] + 1e-30))
    i = int(np.argmax(r))
    return float(r[i]), idx[i] / 1000.0, float(10 * np.log10(e[idx[i]]))


OCTAVES = (125, 250, 500, 1000, 2000, 4000, 8000)


def octaves(y):
    """Octave-band levels (dB) over the whole render: the modulated tanks decorrelate any two renders, so a sample
    difference says nothing; the spectrum says what the cold base does (no Neve: brighter highs)."""
    X = np.abs(np.fft.rfft(y, axis=0)) ** 2
    f = np.fft.rfftfreq(len(y), 1 / SR)
    p = X.sum(axis=1)
    return np.array([10 * np.log10(p[(f >= c / 1.414) & (f < c * 1.414)].sum() + 1e-30) for c in OCTAVES])


def density(y, t0):
    """A click's first 100 ms (from its first arrival, both channels): Abel & Huang's normalised echo density (1 = as dense
    as noise, a few sparse echoes ~0.1-0.3), the kurtosis (3 = noise; spiky >> 3) and how many 1 ms frames hold
    a reflection within 20 dB of the loudest."""
    a = np.abs(y).max(axis=1)
    first = int(np.argmax(a > a.max() * 0.01))  # the wet's first arrival (predelay and the chain's delay differ)
    x = y[first:first + int(0.100 * SR)]
    w = int(0.010 * SR)
    ned = []
    for c in range(2):
        s = x[:, c]
        for i in range(0, len(s) - w, w // 2):
            seg = s[i:i + w]
            sd = seg.std() + 1e-20
            ned.append(np.mean(np.abs(seg) > sd) / math.erfc(1 / math.sqrt(2)))
    v = x.ravel()
    k = float(np.mean((v - v.mean()) ** 4) / (v.var() ** 2 + 1e-30))
    fr = (x[:len(x) // 48 * 48].reshape(-1, 48, 2) ** 2).max(axis=(1, 2))
    peaks = int(np.sum(fr > fr.max() * 0.01))
    return float(np.mean(ned)), k, peaks


def render(job):
    key, path, env_extra, sets = job
    env = {k: v for k, v in os.environ.items() if not k.startswith("IV_")}
    env.update(env_extra)
    fd, out = tempfile.mkstemp(suffix=".wav", dir=PAGE)
    os.close(fd)
    args = [R, path, out]
    for s in sets:
        args += ["--set", s]
    p = subprocess.run(args, env=env, capture_output=True, text=True)
    if p.returncode != 0:
        sys.exit("render failed: {}\n{}".format(" ".join(args), p.stderr))
    # the renderer confirms the hooks it applied: a mislabelled version can't pass
    for k, v in env_extra.items():
        if f"{k} " not in p.stderr:
            sys.exit(f"{key}: {k}={v} not confirmed by the renderer:\n{p.stderr}")
    y = sf.read(out, always_2d=True, dtype="float32")[0].astype(np.float64)
    os.unlink(out)
    return key, y


if __name__ == "__main__":
    if os.path.isdir(PAGE):
        shutil.rmtree(PAGE)
    os.makedirs(PAGE + "/_stim")
    stims = stimuli()
    jobs = []
    for card, space, decay, mix, y in stims:
        path = f"{PAGE}/_stim/{card}.wav"
        sf.write(path, y, SR, subtype="FLOAT")
        sets = COMMON + [f"space={space}", f"decay={decay}", f"mix={mix}"]
        jobs += [((card, tag), path, env, sets) for tag, env in VERS]
    # a single click per SPACE, full wet, for the density measures
    imp = np.zeros((int(3 * SR), 2))
    imp[int(0.2 * SR)] = 0.5
    sf.write(f"{PAGE}/_stim/_impulse.wav", imp, SR, subtype="FLOAT")
    for space in ("PLATE", "HALL", "CANYON"):
        sets = COMMON + [f"space={space}", "decay=0.6", "mix=1", "time=0"]
        jobs += [(("_imp_" + space, tag), f"{PAGE}/_stim/_impulse.wav", env, sets) for tag, env in VERS]
    with ThreadPoolExecutor(7) as pool:
        out = dict(pool.map(render, jobs))
    shutil.rmtree(PAGE + "/_stim")

    raw = {k: lufs(v) for k, v in out.items() if not k[0].startswith("_imp_")}
    gains = {}
    for card, *_ in stims:
        med = float(np.median([raw[(card, t)] for t, _ in VERS]))
        for t, _ in VERS:
            gains[(card, t)] = med - raw[(card, t)]
    top = max(20 * np.log10(np.max(np.abs(out[k])) + 1e-30) + g for k, g in gains.items())
    page_gain = np.floor((PEAK_CEILING_DB - top) * 2) / 2

    lines = ["renders/diffuse: verification (proto/diffuse; docs/research/diffuse-2026-12-02.md).",
             f"Level matching: each render to its card's median loudness, then {page_gain:+.1f} dB for the page "
             f"(the loudest matched peak was {top:+.2f} dBFS).", "",
             "A single click (DECAY 0.6, SIZE noon, full wet, no DEPTH predelay), its first 100 ms from the first arrival: NED = normalised echo density",
             "(Abel & Huang: 1 as dense as noise, sparse echoes well under 1), kurt = kurtosis (3 = noise, spiky >> 3), refl = 1 ms",
             "frames within 20 dB of the loudest (of 90).", ""]
    bad = []
    for space in ("PLATE", "HALL", "CANYON"):
        lines.append(f"  {space}")
        prev = None
        for tag, _ in VERS:
            ned, k, pk = density(out[("_imp_" + space, tag)], 0.2)
            yi = out[("_imp_" + space, tag)]
            arr = int(np.argmax(np.abs(yi).max(axis=1) > np.abs(yi).max() * 0.01)) / SR - 0.2
            lines.append(f"    {tag:14s} first arrival {arr * 1000:5.1f} ms  NED {ned:4.2f}  kurt {k:6.1f}  refl {pk:3d}")
            if tag.startswith(("C", "D", "E", "F")) and prev is not None and k > prev * 1.05:
                bad.append(f"{space}: spikier at {tag} (kurtosis {prev:.1f} -> {k:.1f})")  # B..F must get smoother
            if tag != "A_today":
                prev = k
    lines += ["", "Per card and version: sha1 of the raw samples; loudness before matching (LUFS) and the gain applied; the",
              "spectrum's shape against A (dB per octave, mean removed, 125 Hz to 8 kHz; D against A is the cold base alone, the",
              "diffusion being today's); the worst 1 ms click frame after the page gain",
              "(> 3 kHz, dB over its neighbours, time, its level); peak after the gains. A click frame on a card with a click",
              "(01, 02) at DIFFUSE 0 is the click's own reflection reaching the output undiffused (by design), not a glitch.", ""]
    for card, space, decay, mix, _ in stims:
        A = out[(card, "A_today")]
        lines.append(f"{card}  ({space}, DECAY {decay}, BLEND {mix})")
        ca = None
        shas = set()
        for tag, _ in VERS:
            y = out[(card, tag)]
            s = sha(y)
            if s in shas:
                bad.append(f"{card}/{tag}: identical to another version")
            shas.add(s)
            g = gains[(card, tag)] + page_gain
            x = y * dbg(g)
            pk = 20 * np.log10(np.max(np.abs(x)) + 1e-30)
            if pk > -0.1:
                bad.append(f"{card}/{tag}: peak {pk:.2f} dBFS")
            ck, ct, cl = clicks(x)
            if ca is None:
                ca = ck
            elif ck > max(ca + 6.0, 12.0) and not ("click_snare" in card and ct < 1.0):  # the lone click's own echo
                bad.append(f"{card}/{tag}: click frame {ck:.1f} dB at {ct:.2f} s (A {ca:.1f})")
            ob = octaves(y) - octaves(A)
            ob -= ob.mean()  # the shape only (the level is matched anyway)
            sf.write(f"{PAGE}/{card}_{tag}.wav", x, SR, subtype="PCM_24")
            lines.append(f"  {tag:14s} sha1 {s}  {raw[(card, tag)]:6.1f} LUFS  gain {gains[(card, tag)]:+5.1f} dB  vs A by octave 125 Hz-8 kHz {' '.join(f'{v:+4.1f}' for v in ob)}"
                         f"  click {ck:5.1f} at {ct:5.2f} s ({cl:6.1f} dB)  peak {pk:5.1f}")
        lines.append("")
        print("\n".join(lines[-(len(VERS) + 2):]), flush=True)
    lines.append("renderer: " + R)
    lines.append("problems: " + ("none" if not bad else "; ".join(bad)))
    open(f"{PAGE}/_verify.txt", "w").write("\n".join(lines) + "\n")
    shutil.copy(os.path.join(HERE, "diffuse_README.txt"), PAGE + "/README.txt")
    subprocess.run([sys.executable, os.path.join(REPO_, "tools/review/make_review.py"), PAGE, "--title", "DIFFUSE: a cold reverb",
                    "--level-match"], check=True)
    print("problems:", bad or "none")
    print("Wrote", PAGE)
