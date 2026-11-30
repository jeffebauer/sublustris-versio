"""renders/sub_rumble: the wet's infrasonic rumble, the owner's "subtle ear pressure" on the Shimmer melody demo (a pick
page, proto/sub-rumble; docs/research/sub-rumble-2026-11-29.md).

  A_today        v1.0.82.
  B_at_source    the loop's saturation keeps its DC and rumble out: its residual loses its mean at 40 Hz.  IV_SUB_RUMBLE=1
  C_low_cut      a 2nd-order 20 Hz high-pass on the wet, before TONE and the limiter.                   IV_SUB_RUMBLE=2
  D_both         B and C.                                                                               IV_SUB_RUMBLE=3

Cards: the site's demos 06 (at its BLEND, and 100 % wet), 02, 05 and 10 at their BLEND with the site's settings and
automation (docs/minisite/tools/demos/render.py's CLIPS, read from the sidecars), and keys over a bass line in HALL and
CANYON, 100 % wet, for the lows that must stay. _verify.txt measures each render: the bands under 10 and 20 Hz, 40-80 Hz,
the 1 s running mean, the K-weighted level, the worst 1 ms click frame, the hook line the Renderer printed, and a sha1.

Usage: <main checkout>/.venv/bin/python tools/pages/sub_rumble.py
  IV_RENDER: this worktree's build-rumble/iv_render. IV_DEMO_SRC: build_sources.py's output (the site's material: two runs,
  01 03 06 07 08 09 10 and 02 05). IV_DEMO_SIDECARS: render.py's work dir (<id>_wet.json, <id>_auto.json).
  -> renders/sub_rumble in the main checkout (IV_PAGE to move it).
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
R = os.environ.get("IV_RENDER", REPO_ + "/build-rumble/iv_render")
PAGE = os.environ.get("IV_PAGE", MAIN + "/renders/sub_rumble")
SRC = os.environ["IV_DEMO_SRC"]
SIDE = os.environ["IV_DEMO_SIDECARS"]
MAT = MAIN + "/renders/_material"
SR = 48000
PEAK_CEILING_DB = -1.0
VERS = [("A_today", {}), ("B_at_source", {"IV_SUB_RUMBLE": "1"}), ("C_low_cut", {"IV_SUB_RUMBLE": "2"}),
        ("D_both", {"IV_SUB_RUMBLE": "3"})]
BLEND = {"02": 0.6, "05": 0.6, "06": 0.6, "10": 0.9}  # the clips' BLEND (render.py: 1 o'clock, 1, 1, 4)
BASS = dict(mix=1, decay=0.7, size=0.6, era=0, drift=0.5, time=0.5, tone=0.5, attack="NATURAL")
# card, source, settings, automation
CARDS = [("01_shimmer_melody_06", "06", None, "blend"), ("02_shimmer_melody_06_wet", "06", None, "wet"),
         ("03_freeze_paint_02", "02", None, "blend"), ("04_bloom_swell_05", "05", None, "blend"),
         ("05_dark_drone_wear_10", "10", None, "blend"),
         ("06_hall_keys_bass", "keysbass", dict(BASS, space="HALL"), None),
         ("07_canyon_keys_bass", "keysbass", dict(BASS, space="CANYON"), None)]


def kweight(x):
    X = np.fft.rfft(x, axis=0)
    z = np.exp(-1j * np.linspace(0, np.pi, X.shape[0]))
    H = lambda b, a: (b[0] + b[1] * z + b[2] * z * z) / (1 + a[1] * z + a[2] * z * z)
    h = H([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, 0.73248077421585]) \
        * H([1, -2, 1], [1, -1.99004745483398, 0.99007225036621])
    return np.fft.irfft(X * h[:, None], len(x), axis=0)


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
    r = 10 * np.log10(e[idx] / (near[idx] + 1e-30))
    i = int(np.argmax(r))
    return float(r[i]), idx[i] / 1000.0


def bands(y):
    m = y.mean(axis=1)
    X = np.abs(np.fft.rfft(m * np.hanning(len(m)))) ** 2
    f = np.fft.rfftfreq(len(m), 1 / SR)
    db = lambda a, b: 10 * np.log10(2 * X[(f >= a) & (f < b)].sum() / (len(m) ** 2 * 0.375) + 1e-30)
    c = np.cumsum(np.concatenate([[0], m]))
    rm = (c[SR:] - c[:-SR]) / SR
    k = kweight(y)
    return dict(b10=db(0.5, 10), b20=db(0.5, 20), b4080=db(40, 80), mean1s=20 * np.log10(np.abs(rm).max() + 1e-12),
                lk=10 * np.log10((k ** 2).mean() * 2 + 1e-30) - 0.691)


def sha(y):
    return hashlib.sha1(np.ascontiguousarray(y, dtype=np.float32).tobytes()).hexdigest()[:12]


def render(job):
    key, src, sets, auto, env_extra = job
    env = {k: v for k, v in os.environ.items() if not k.startswith("IV_")}
    env.update(env_extra)
    fd, out = tempfile.mkstemp(suffix=".wav", dir=PAGE)
    os.close(fd)
    args = [R, src, out] + sum([["--set", f"{k}={v}"] for k, v in sets.items()], [])
    if auto:
        args += ["--auto", auto]
    p = subprocess.run(args, env=env, capture_output=True, text=True)
    if p.returncode != 0:
        sys.exit("render failed: {}\n{}".format(" ".join(args), p.stderr))
    y = sf.read(out, always_2d=True, dtype="float32")[0].astype(np.float64)
    os.unlink(out)
    for side in (".json",):
        if os.path.exists(out[:-4] + side):
            os.unlink(out[:-4] + side)
    hook = [l for l in p.stderr.splitlines() if "IV_SUB_RUMBLE" in l]
    return key, (y, hook[0] if hook else "(no hook line)")


if __name__ == "__main__":
    if os.path.isdir(PAGE):
        shutil.rmtree(PAGE)
    os.makedirs(PAGE + "/_stim")
    kb = PAGE + "/_stim/keysbass.wav"
    k, _ = sf.read(MAT + "/keys.wav", always_2d=True)
    b, _ = sf.read(MAT + "/bass.wav", always_2d=True)
    n = min(len(k), len(b), 24 * SR)
    sf.write(kb, np.concatenate([(k[:n] + b[:n]) * 10 ** (-3 / 20), np.zeros((4 * SR, 2))]), SR, subtype="FLOAT")
    jobs, desc = [], {}
    for card, src, sets, how in CARDS:
        auto = None
        if sets is None:
            sets = dict(json.load(open(f"{SIDE}/{src}_wet.json"))["params"])
            sets["mix"] = 1.0 if how == "wet" else BLEND[src]
            if os.path.exists(f"{SIDE}/{src}_auto.json"):
                auto = f"{SIDE}/{src}_auto.json"
            path = f"{SRC}/{src}.wav"
        else:
            path = kb
        desc[card] = sets
        jobs += [((card, tag), path, sets, auto, env) for tag, env in VERS]
    with ThreadPoolExecutor(8) as pool:
        out = dict(pool.map(render, jobs))
    shutil.rmtree(PAGE + "/_stim")
    top = max(20 * np.log10(np.max(np.abs(y))) for y, _ in out.values())
    gain = np.floor((PEAK_CEILING_DB - top) * 2) / 2
    g = 10 ** (gain / 20)
    lines = ["renders/sub_rumble: verification. Every file is written with the same gain, "
             f"{gain:+.1f} dB (the loudest raw peak on the page was {top:+.2f} dBFS); the page level-matches on top.",
             "Per render (raw, before the gain): the hook line the Renderer printed; sha1 of the samples; the mono sum's",
             "energy under 10 Hz, under 20 Hz and in 40-80 Hz (dBFS, whole file); the largest 1 s running mean (dBFS: the slow",
             "push on a speaker cone); K-weighted level (LKFS-like, ungated); the worst 1 ms click frame (> 3 kHz, dB over its",
             "neighbours) from 0.5 s to the end; the peak after the gain.", ""]
    bad = []
    for card, src, _, how in CARDS:
        s = desc[card]
        lines.append(f"{card}  ({s['space']}, {s['attack']}, DECAY {s['decay']:.2f}, SIZE {s['size']:.2f}, WEAR {s['era']:.2f}, "
                     f"MOTION {s['drift']:.2f}, BLEND {s['mix']:.2f})")
        shas = set()
        for tag, env in VERS:
            y, hook = out[(card, tag)]
            want = env.get("IV_SUB_RUMBLE")
            if (want is None) != (hook == "(no hook line)") or (want and f"IV_SUB_RUMBLE={want} " not in hook):
                bad.append(f"{card}/{tag}: the hook line doesn't match ({hook})")
            h = sha(y)
            # Demo 10 sits at endless DECAY (4:30), where the Neve's x² has faded out and its tank never reaches the clip, so
            # B can only equal A there (and D, C): expected, and said on the page.
            if h in shas and not (src == "10" and tag in ("B_at_source", "D_both")):
                bad.append(f"{card}/{tag}: the same samples as another version")
            shas.add(h)
            m = bands(y)
            x = y * g
            pk = 20 * np.log10(np.max(np.abs(x)) + 1e-30)
            if pk > -0.1:
                bad.append(f"{card}/{tag}: peak {pk:.2f} dBFS after the gain")
            ck, ct = clicks(x, 0.5, len(x) / SR - 0.1)
            sf.write(f"{PAGE}/{card}_{tag}.wav", x, SR, subtype="PCM_24")
            lines.append(f"  {tag:12s} <10 Hz {m['b10']:6.1f}  <20 Hz {m['b20']:6.1f}  40-80 Hz {m['b4080']:6.1f}  "
                         f"1 s mean {m['mean1s']:6.1f}  K {m['lk']:6.1f}  click {ck:5.1f} at {ct:6.2f} s  peak {pk:5.1f}  "
                         f"sha1 {h}  [{hook.replace('iv_render: ', '')}]")
        lines.append("")
        print("\n".join(lines[-(len(VERS) + 2):]), flush=True)
    lines.append("renderer: " + R)
    lines.append("problems: " + ("none" if not bad else "; ".join(bad)))
    open(f"{PAGE}/_verify.txt", "w").write("\n".join(lines) + "\n")
    shutil.copy(os.path.join(HERE, "sub_rumble_README.txt"), PAGE + "/README.txt")
    subprocess.run([sys.executable, os.path.join(REPO_, "tools/review/make_review.py"), PAGE, "--title",
                    "The ear pressure (sub-20 Hz rumble)"], check=True)
    print(f"gain {gain:+.1f} dB (top raw peak {top:+.2f})")
    print("problems:", bad or "none")
    print("Wrote", PAGE)
