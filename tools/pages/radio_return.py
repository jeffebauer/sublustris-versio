"""renders/radio_return: MOTION back from deep radio to noon without the level jumping (a pick page, proto/radio-return).

The owner (13 Nov 2026): "When I've increased MOTION into the radio side to the point where I get noticeable phasing and
narrow banding, when I turn the knob back to noon, the level seems to jump as it compensates for the bass frequencies
coming back in, then it settles. Can we smooth that out?"

  A_today               v1.0.82: the wear's level hold glides its make-up out over ~0.5 s after its 0.1 s meter.
  B_gain_drops_fast     while the band leaves: a 20 ms meter, the gain down in ~50 ms.          IV_RADIO_RETURN=1
  C_follows_the_knob    while the band leaves: the make-up falls with the knob at once.          IV_RADIO_RETURN=2

Each card: MOTION at noon, up to full right at 2-3 s, held, then back to noon at 11 s over the card's time. Every version is
the same render, bit for bit, until the knob starts back (checked in _verify.txt).
Per card, _verify.txt measures the jump: 50 ms K-weighted windows against the same render with MOTION at noon throughout.

Usage: <main checkout>/.venv/bin/python tools/pages/radio_return.py   (IV_RENDER: this worktree's build-radio/iv_render)
       -> renders/radio_return in the main checkout (IV_PAGES_ROOT or IV_PAGE to move it).
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ = os.path.abspath(os.path.join(HERE, "../.."))
MAIN = REPO_.split("/.claude/worktrees/")[0]
R = os.environ.get("IV_RENDER", REPO_ + "/build-radio/iv_render")
PAGE = os.environ.get("IV_PAGE", os.environ.get("IV_PAGES_ROOT", MAIN) + "/renders/radio_return")
MAT = MAIN + "/renders/_material"
SR = 48000
PEAK_CEILING_DB = -1.0
T_BACK = 11.0
VERS = [("A_today", {}), ("B_gain_drops_fast", {"IV_RADIO_RETURN": "1"}), ("C_follows_the_knob", {"IV_RADIO_RETURN": "2"})]
# card, SPACE, material, the return's seconds
CARDS = [("01_plate_keys_bass_quick", "PLATE", "keysbass", 0.3), ("02_plate_keys_bass_slow", "PLATE", "keysbass", 1.0),
         ("03_hall_keys_bass_quick", "HALL", "keysbass", 0.3), ("04_hall_keys_bass_slow", "HALL", "keysbass", 1.0),
         ("05_canyon_pad_quick", "CANYON", "pad", 0.3), ("06_canyon_pad_slow", "CANYON", "pad", 1.0),
         ("07_hall_fullmix_flick", "HALL", "fullmix", 0.1)]
COMMON = ["mix=1", "decay=0.6", "size=0.5", "era=0", "tone=0.5", "time=0.5", "attack=NATURAL"]


def kweight(x):
    X = np.fft.rfft(x, axis=0)
    z = np.exp(-1j * np.linspace(0, np.pi, X.shape[0]))
    H = lambda b, a: (b[0] + b[1] * z + b[2] * z * z) / (1 + a[1] * z + a[2] * z * z)
    h = H([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, 0.73248077421585]) \
        * H([1, -2, 1], [1, -1.99004745483398, 0.99007225036621])
    return np.fft.irfft(X * h[:, None], len(x), axis=0)


def st(y, win=0.05):
    k = kweight(y)
    n = int(win * SR)
    m = len(k) // n
    return 10 * np.log10((k[:m * n] ** 2).mean(axis=1).reshape(m, n).mean(axis=1) + 1e-20)


def clicks(x, t0, t1, fc=3000.0):
    """The worst 1 ms frame (> fc) in t0..t1 s, dB over its neighbours 2-4 ms each side (motion_radio_checks.clicks)."""
    X = np.fft.rfft(x.mean(axis=1))
    X[np.fft.rfftfreq(len(x), 1 / SR) < fc] = 0
    h = np.fft.irfft(X, len(x))
    n = len(h) // 48
    e = (h[:n * 48].reshape(n, 48) ** 2).mean(axis=1)
    near = sum(np.roll(e, k) for k in (4, 3, 2, -2, -3, -4)) / 6.0
    idx = np.arange(max(504, int(t0 * 1000)), min(n - 5, int(t1 * 1000)))
    idx = idx[e[idx] > 1e-9]
    if not len(idx):
        return -99.0, 0.0
    r = 10 * np.log10(e[idx] / (near[idx] + 1e-30))
    i = int(np.argmax(r))
    return float(r[i]), idx[i] / 1000.0


def sha(y):
    return hashlib.sha1(np.ascontiguousarray(y, dtype=np.float32).tobytes()).hexdigest()[:12]


def material(name):
    if name == "keysbass":  # keys over a bass line (renders/_material), each 3 dB down
        k, _ = sf.read(MAT + "/keys.wav", always_2d=True)
        b, _ = sf.read(MAT + "/bass.wav", always_2d=True)
        n = min(len(k), len(b))
        y = (k[:n] + b[:n]) * 10 ** (-3 / 20)
    else:
        y, _ = sf.read(f"{MAT}/{name}.wav", always_2d=True)
    return np.concatenate([y, np.zeros((4 * SR, y.shape[1]))])


def render(job):
    key, src, sets, auto, env_extra = job
    env = {k: v for k, v in os.environ.items() if not k.startswith("IV_")}
    env.update(env_extra)
    fd, out = tempfile.mkstemp(suffix=".wav", dir=PAGE)
    os.close(fd)
    args = [R, src, out]
    for s in sets:
        args += ["--set", s]
    af = None
    if auto:
        fd, af = tempfile.mkstemp(suffix=".json", dir=PAGE)
        os.close(fd)
        open(af, "w").write(json.dumps({"breakpoints": [{"t": t, "key": "drift", "value": v} for t, v in auto]}))
        args += ["--auto", af]
    p = subprocess.run(args, env=env, capture_output=True, text=True)
    if p.returncode != 0:
        sys.exit("render failed: {}\n{}".format(" ".join(args), p.stderr))
    y = sf.read(out, always_2d=True, dtype="float32")[0].astype(np.float64)
    os.unlink(out)
    if af:
        os.unlink(af)
    return key, y


if __name__ == "__main__":
    if os.path.isdir(PAGE):
        shutil.rmtree(PAGE)
    os.makedirs(PAGE + "/_stim")
    jobs = []
    for card, space, mat, d in CARDS:
        path = f"{PAGE}/_stim/{mat}.wav"
        if not os.path.exists(path):
            sf.write(path, material(mat), SR, subtype="FLOAT")
        sets = COMMON + [f"space={space}"]
        auto = [(0.0, 0.5), (2.0, 0.5), (3.0, 1.0), (T_BACK, 1.0), (T_BACK + d, 0.5)]
        jobs += [((card, tag), path, sets, auto, env) for tag, env in VERS]
        jobs.append(((card, "noon"), path, sets + ["drift=0.5"], None, {}))
    with ThreadPoolExecutor(9) as pool:
        out = dict(pool.map(render, jobs))
    shutil.rmtree(PAGE + "/_stim")
    top = max(20 * np.log10(np.max(np.abs(y))) for k, y in out.items() if k[1] != "noon")
    gain = np.floor((PEAK_CEILING_DB - top) * 2) / 2
    g = 10 ** (gain / 20)
    lines = ["renders/radio_return: verification. Every file is written with the same gain, "
             f"{gain:+.1f} dB (the loudest raw peak on the page was {top:+.2f} dBFS); the page level-matches on top.",
             "Per render: sha1 of the 32-bit samples; whether it equals A up to the knob's start back (it must) and after (it",
             "must not); the jump: the most the 50 ms K-weighted level sits over the same render with MOTION at noon throughout,",
             "from the start back to 4 s after, when, and how long it is more than 1 dB over; the deepest dip under it after the",
             "knob reaches noon; the worst 1 ms click frame (> 3 kHz, dB over its neighbours) from 2 s (the move out) to 4 s after the start",
             "back (the material's own read ~10-12); peak after the gain.", ""]
    bad = []
    for card, space, mat, d in CARDS:
        A = out[(card, "A_today")]
        c = st(out[(card, "noon")])
        i0 = int(T_BACK * SR)
        lines.append(f"{card}  ({space}, {mat}, MOTION back from full right to noon over {d:.1f} s at {T_BACK:.0f} s)")
        for tag, env in VERS:
            y = out[(card, tag)]
            before = np.array_equal(y[:i0], A[:i0])
            after = np.array_equal(y[i0:], A[i0:])
            if not before:
                bad.append(f"{card}/{tag}: differs from A before the knob moves back")
            if tag != "A_today" and after:
                bad.append(f"{card}/{tag}: identical to A after the knob moves back")
            diff = st(y) - c
            w0, w1 = int(T_BACK / 0.05), int((T_BACK + 4) / 0.05)
            seg = diff[w0:w1]
            j = int(np.argmax(seg))
            dip = float(np.min(seg[int(d / 0.05):]))
            over = float(np.sum(seg > 1.0) * 0.05)
            x = y * g
            pk = 20 * np.log10(np.max(np.abs(x)) + 1e-30)
            if pk > -0.1:
                bad.append(f"{card}/{tag}: peak {pk:.2f} dBFS after the gain")
            ck, ct = clicks(x, 2.0, T_BACK + 4.0)
            sf.write(f"{PAGE}/{card}_{tag}.wav", x, SR, subtype="PCM_24")
            lines.append(f"  {tag:19s} sha1 {sha(y)}  = A before: {'yes' if before else 'NO '}  after: {'yes' if after else 'no '}"
                         f"  jump {seg[j]:+5.1f} dB at +{j * 0.05:.2f} s, > 1 dB for {over:.2f} s  dip {dip:+5.1f} dB"
                         f"  click {ck:5.1f} at {ct:6.2f} s  peak {pk:6.1f}")
        lines.append("")
        print("\n".join(lines[-(len(VERS) + 2):]), flush=True)
    lines.append("renderer: " + R)
    lines.append("problems: " + ("none" if not bad else "; ".join(bad)))
    open(f"{PAGE}/_verify.txt", "w").write("\n".join(lines) + "\n")
    shutil.copy(os.path.join(HERE, "radio_return_README.txt"), PAGE + "/README.txt")
    subprocess.run([sys.executable, os.path.join(REPO_, "tools/review/make_review.py"), PAGE, "--title",
                    "MOTION back from the radio"], check=True)
    print(f"gain {gain:+.1f} dB (top raw peak {top:+.2f})")
    print("problems:", bad or "none")
    print("Wrote", PAGE)
