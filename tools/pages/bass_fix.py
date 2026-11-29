"""renders/bass_fix: the Neve's faint sub-bass under bass-less playing on long tails (a pick page, proto/bass-buildup;
docs/research/bass-buildup-2026-11-29.md §8).

  A_today         v1.0.83.
  B1_mean_200     the saturation's added part (x² and clip) loses everything under 200 Hz, not 40 Hz.   IV_BASS_FIX=1:200
  B2_x2_hp_200    the x² term alone high-passed at 200 Hz before it's added (the 40 Hz mean as today). IV_BASS_FIX=2:200
  C1_gentle       the x² share falls as 2.3 s / T60 once the tail rings longer than 2.3 s.             IV_BASS_FIX=4:150:2.3:1
  C2_matched      ... as (2.3 s / T60)^2: a long tail carries as much Neve colour as a 2.3 s one.     IV_BASS_FIX=4:150:2.3:2

Cards (100 % wet, TONE / SIZE noon, DEPTH 0): where the difference shows (a bass-less lead on a long PLATE and a long HALL,
keys in HALL, a demo 06-like lead in HALL with SHIMMER) and controls where it shouldn't (the real piano with its bass, the
owner's endless CANYON, a short PLATE). _verify.txt: per render the hook line the Renderer printed, sha1, the 63 / 125 /
250 Hz-4 kHz bands, the worst 1 ms click frame, the peak after the gain.

Usage: <main checkout>/.venv/bin/python tools/pages/bass_fix.py
  IV_RENDER: this worktree's build-bb/iv_render. -> renders/bass_fix in the main checkout (IV_PAGE to move it).
  The piano is the worktree's renders/_material/piano.wav (VCSL's Steinway B, claude/real-piano 2748139); the rest is the
  main checkout's renders/_material.
"""
import hashlib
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
R = os.environ.get("IV_RENDER", REPO_ + "/build-bb/iv_render")
PAGE = os.environ.get("IV_PAGE", MAIN + "/renders/bass_fix")
MAT = MAIN + "/renders/_material"
PIANO = REPO_ + "/renders/_material/piano.wav"
SR = 48000
PEAK_CEILING_DB = -1.0
PLAY_S, TAIL_S = 17.0, 10.0
VERS = [("A_today", {}), ("B1_mean_200", {"IV_BASS_FIX": "1:200"}), ("B2_x2_hp_200", {"IV_BASS_FIX": "2:200"}),
        ("C1_gentle", {"IV_BASS_FIX": "4:150:2.3:1"}), ("C2_matched", {"IV_BASS_FIX": "4:150:2.3:2"})]
BASE = dict(mix=1, tone=0.5, era=0, size=0.5, drift=0.5, time=0, attack="NATURAL")
# card, material, input peak dBFS, settings, versions expected to equal A (the loop's x² has nothing to change there)
CARDS = [("01_lead_long_plate", "lead", -3, dict(space="PLATE", decay=0.7), ()),
         ("02_lead_long_hall", "lead", -3, dict(space="HALL", decay=0.8), ()),
         ("03_keys_hall", "keys", -1, dict(space="HALL", decay=0.7), ()),
         ("04_shimmer_lead_hall", "lead", -6, dict(space="HALL", decay=0.75, attack="SHIMMER"), ()),
         ("05_piano_long_plate", "piano", -3, dict(space="PLATE", decay=0.7), ()),
         # endless: the x² has faded out (DECAY's infinite crossover) and nothing reaches the clip, so every version is A
         ("06_canyon_endless_owner", "pad", -12, dict(space="CANYON", decay=1.0, era=0.3, drift=0.25),
          ("B1_mean_200", "B2_x2_hp_200", "C1_gentle", "C2_matched")),
         # a short tail: C starts past 2.3 s of T60, so C is A here
         ("07_lead_short_plate", "lead", -3, dict(space="PLATE", decay=0.3), ("C1_gentle", "C2_matched"))]


def sha(y):
    return hashlib.sha1(np.ascontiguousarray(y, dtype=np.float32).tobytes()).hexdigest()[:12]


def bands(y):
    m = y.mean(axis=1)
    X = np.abs(np.fft.rfft(m)) ** 2
    f = np.fft.rfftfreq(len(m), 1 / SR)
    b = lambda a, c: 10 * np.log10(2 * X[(f >= a) & (f < c)].sum() / len(m) ** 2 + 1e-30)
    return b(44, 89), b(89, 177), b(250, 4000)


def clicks(x, t0, t1, fc=3000.0):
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


def render(job):
    key, src, sets, env_extra = job
    env = {k: v for k, v in os.environ.items() if not k.startswith("IV_")}
    env.update(env_extra)
    fd, out = tempfile.mkstemp(suffix=".wav", dir=PAGE)
    os.close(fd)
    args = [R, src, out] + sum([["--set", f"{k}={v}"] for k, v in {**BASE, **sets}.items()], [])
    p = subprocess.run(args, env=env, capture_output=True, text=True)
    if p.returncode != 0:
        sys.exit("render failed: {}\n{}".format(" ".join(args), p.stderr))
    y = sf.read(out, always_2d=True, dtype="float32")[0].astype(np.float64)
    os.unlink(out)
    hook = [l for l in p.stderr.splitlines() if "IV_BASS_FIX" in l]
    return key, (y, hook[0] if hook else "(no hook line)")


if __name__ == "__main__":
    if os.path.isdir(PAGE):
        shutil.rmtree(PAGE)
    os.makedirs(PAGE + "/_stim")
    stims = {}
    for card, mat, peak, sets, _ in CARDS:
        k = (mat, peak)
        if k not in stims:
            x, sr = sf.read(PIANO if mat == "piano" else f"{MAT}/{mat}.wav", always_2d=True)
            assert sr == SR
            x = x[: int(PLAY_S * SR)]
            x = x * 10 ** ((peak - 20 * np.log10(np.abs(x).max())) / 20)
            n = int(0.05 * SR)  # a 50 ms fade at the cut
            x[-n:] *= np.linspace(1, 0, n)[:, None]
            p = f"{PAGE}/_stim/{mat}_{-peak}.wav"
            sf.write(p, np.concatenate([x, np.zeros((int(TAIL_S * SR), x.shape[1]))]), SR, subtype="FLOAT")
            stims[k] = p
    jobs = [((card, tag), stims[(mat, peak)], sets, env) for card, mat, peak, sets, _ in CARDS for tag, env in VERS]
    with ThreadPoolExecutor(6) as pool:
        out = dict(pool.map(render, jobs))
    shutil.rmtree(PAGE + "/_stim")
    top = max(20 * np.log10(np.max(np.abs(y))) for y, _ in out.values())
    gain = np.floor((PEAK_CEILING_DB - top) * 2) / 2
    g = 10 ** (gain / 20)
    lines = ["renders/bass_fix: verification. Every file is written with the same gain, "
             f"{gain:+.1f} dB (the loudest raw peak on the page was {top:+.2f} dBFS); the page level-matches on top.",
             "Per render (raw, before the gain): the hook line the Renderer printed; sha1 of the samples; the mono sum's 44-89 Hz,",
             "89-177 Hz and 250 Hz-4 kHz energy (dBFS, whole file; the lows also as the change from A); the worst 1 ms click",
             "frame (> 3 kHz, dB over its neighbours) from 0.5 s on; the peak after the gain.", ""]
    bad = []
    for card, mat, peak, sets, same_ok in CARDS:
        s = {**BASE, **sets}
        lines.append(f"{card}  ({mat}{' (VCSL Steinway B)' if mat == 'piano' else ''} peaking at {peak} dBFS; {s['space']}, {s['attack']}, "
                     f"DECAY {s['decay']:.2f}, WEAR {s['era']:.2f}, MOTION {s['drift']:.2f}, BLEND 1)")
        ref = None
        shas = {}
        for tag, env in VERS:
            y, hook = out[(card, tag)]
            want = env.get("IV_BASS_FIX")
            if (want is None) != (hook == "(no hook line)") or (want and f"IV_BASS_FIX={want} " not in hook):
                bad.append(f"{card}/{tag}: the hook line doesn't match ({hook})")
            h = sha(y)
            if h in shas.values() and tag not in same_ok:
                bad.append(f"{card}/{tag}: the same samples as another version")
            if tag in same_ok and h != shas.get("A_today"):
                lines.append(f"  (note: {tag} was expected to equal A here and differs)")
            shas[tag] = h
            b63, b125, bmid = bands(y)
            if ref is None:
                ref = (b63, b125, bmid)
            x = y * g
            pk = 20 * np.log10(np.max(np.abs(x)) + 1e-30)
            if pk > -0.1:
                bad.append(f"{card}/{tag}: peak {pk:.2f} dBFS after the gain")
            ck, ct = clicks(x, 0.5, len(x) / SR - 0.1)
            sf.write(f"{PAGE}/{card}_{tag}.wav", x, SR, subtype="PCM_24")
            lines.append(f"  {tag:13s} 63 Hz {b63:6.1f} ({b63 - ref[0]:+5.1f})  125 Hz {b125:6.1f} ({b125 - ref[1]:+5.1f})  "
                         f"250-4k {bmid:6.1f} ({bmid - ref[2]:+5.2f})  click {ck:5.1f} at {ct:6.2f} s  peak {pk:5.1f}  sha1 {h}  "
                         f"[{hook.replace('iv_render: ', '')}]")
        lines.append("")
        print("\n".join(lines[-(len(VERS) + 2):]), flush=True)
    lines.append("renderer: " + R)
    lines.append("problems: " + ("none" if not bad else "; ".join(bad)))
    open(f"{PAGE}/_verify.txt", "w").write("\n".join(lines) + "\n")
    shutil.copy(os.path.join(HERE, "bass_fix_README.txt"), PAGE + "/README.txt")
    subprocess.run([sys.executable, os.path.join(REPO_, "tools/review/make_review.py"), PAGE, "--title",
                    "The low shadow under a bass-less tail"], check=True)
    print(f"gain {gain:+.1f} dB (top raw peak {top:+.2f})")
    print("problems:", bad or "none")
    print("Wrote", PAGE)
