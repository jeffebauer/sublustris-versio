"""renders/canyon_level: CANYON's whole wet level trimmed, a pick page (v1.0.81's port branch).

Measured on v1.0.81 (d39d860; keys, pad, voice, stabs, drums, bass; SIZE noon, MOTION noon, DEPTH noon, WEAR off, 100 % wet;
K-weighted loudness, BS.1770 ungated): CANYON's wet reads +3.0 to +3.7 LU over the mean of PLATE's and HALL's at every finite
DECAY (0.3, 0.6), in every ONSET and at every SIZE, but only +0.7 to +1.0 LU at endless (the floor governor holds each
SPACE's floor). The finite mean is +3.37 LU, the endless mean +0.88. v1.0.81's +2.0 dB lows trim added nothing measurable
(-0.04 to 0.00 LU: the narrowed lows band and its trim hold the level).

So the trim is DECAY-dependent: a finite-tail trim that crosses to the endless one as the floor governor comes in
(map::floorWeight, from DECAY 0.70), on DECAY's level make-up (after the loop, so the governor and the endless hold never
see it; on the tank and the twin room alike; before WEAR, the lift and the limiter).

  A_as_built   v1.0.81 as ported
  B_level      CANYON as loud as PLATE and HALL   IV_CANYON_WET_DB=-3.4  IV_CANYON_WET_ENDLESS_DB=-0.9
  C_half_way   half way                           IV_CANYON_WET_DB=-1.7  IV_CANYON_WET_ENDLESS_DB=-0.45
  R1_plate, R2_hall   the references at the same settings: listen only (R<n> variants get no pick button)

No level matching: every file gets the same one gain (HEADROOM_DB), so the levels between versions and SPACEs are real.
The owner picked C on all 25 cards (12 Nov 2026): built in since v1.0.81 (kCanyonWetTrim / kCanyonWetTrimEndless), and the
hooks are gone, so a re-run on a later build renders C as A and B/C trimmed again. To rebuild the page, use the renderer from 5dd9d9b.
Usage: <main checkout>/.venv/bin/python tools/pages/canyon_level.py   (IV_RENDER: this worktree's build-port/iv_render)
       -> renders/canyon_level in the main checkout.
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
sys.path.insert(0, HERE)
import motion_radio_checks as mc
from shimmer_level import lufs, sha, db

REPO_ = os.path.abspath(os.path.join(HERE, "../.."))
MAIN = REPO_.split("/.claude/worktrees/")[0]  # pages land in the main checkout's renders/
R = os.environ.get("IV_RENDER", REPO_ + "/build-port/iv_render")
PAGE = os.environ.get("IV_PAGE", os.environ.get("IV_PAGES_ROOT", MAIN) + "/renders/canyon_level")
SRC = MAIN + "/renders/_material"
SR = 48000
MATS = ["keys", "pad", "voice", "drums", "bass"]
PEAK_CEILING_DB = -1.0  # the one gain for every file: the loudest peak on the page lands here (rounded down to 0.5 dB)
COMMON = ["size=0.5", "drift=0.5", "time=0.5", "era=0", "tone=0.5"]
VERS = [("A_as_built", "MASSIVE", {}),
        ("B_level", "MASSIVE", {"IV_CANYON_WET_DB": "-3.4", "IV_CANYON_WET_ENDLESS_DB": "-0.9"}),
        ("C_half_way", "MASSIVE", {"IV_CANYON_WET_DB": "-1.7", "IV_CANYON_WET_ENDLESS_DB": "-0.45"}),
        ("R1_plate", "PLATE", {}),
        ("R2_hall", "HALL", {})]
# (folder, settings)
CARDS = [
    ("01_natural_short", ["attack=NATURAL", "decay=0.3", "mix=1"]),
    ("02_bloom_noon", ["attack=BLOOM", "decay=0.6", "mix=1"]),
    ("03_shimmer_noon", ["attack=SHIMMER", "decay=0.6", "mix=1"]),
    ("04_natural_endless", ["attack=NATURAL", "decay=1", "mix=1"]),
    ("05_mix_noon", ["attack=NATURAL", "decay=0.6", "mix=0.5"]),
]


def render(job):
    col, sets, m, tag, space, env_extra = job
    env = {k: v for k, v in os.environ.items() if not k.startswith("IV_")}
    env.update(env_extra)
    fd, out = tempfile.mkstemp(suffix=".wav", dir=PAGE)
    os.close(fd)
    args = [R, f"{SRC}/{m}.wav", out, "--set", f"space={space}"]
    for s in COMMON + sets:
        args += ["--set", s]
    p = subprocess.run(args, env=env, capture_output=True, text=True)
    if p.returncode != 0:
        sys.exit("render failed: {}\n{}".format(" ".join(args), p.stderr))
    y = sf.read(out, always_2d=True, dtype="float32")[0].astype(np.float64)
    os.unlink(out)
    return (col, m, tag), y


if __name__ == "__main__":
    if os.path.isdir(PAGE):
        shutil.rmtree(PAGE)
    os.makedirs(PAGE)
    jobs = [(col, sets, m, tag, space, env) for col, sets in CARDS for m in MATS for tag, space, env in VERS]
    with ThreadPoolExecutor(7) as pool:
        out = dict(pool.map(render, jobs))
    top = max(20 * np.log10(np.max(np.abs(y))) for y in out.values())
    gain = np.floor((PEAK_CEILING_DB - top) * 2) / 2
    g = 10 ** (gain / 20)
    lines = ["renders/canyon_level: verification. No level matching: every file plays with the same gain, "
             f"{gain:+.1f} dB (the loudest raw peak on the page was {top:+.2f} dBFS).",
             "Per render: sha1 of the 32-bit samples; loudness (K-weighted, ungated, LUFS, before the gain); against the mean of",
             "PLATE's and HALL's (LU); peak dBFS after the gain; B's and C's difference against A (dB re A); the worst 1 ms click",
             "frame (> 3 kHz, dB over its neighbours; music's own read up to ~15-20).", ""]
    bad = []
    excess = {}
    for col, sets in CARDS:
        os.makedirs(f"{PAGE}/{col}")
        lines.append(f"{col}  ({', '.join(COMMON + sets)})")
        for m in MATS:
            a = out[(col, m, "A_as_built")]
            ref = 0.5 * (lufs(out[(col, m, "R1_plate")]) + lufs(out[(col, m, "R2_hall")]))
            for tag, _, _ in VERS:
                y = out[(col, m, tag)]
                if tag in ("B_level", "C_half_way") and np.array_equal(y, a):
                    bad.append(f"{col}/{m}: {tag} is identical to A (the hook did nothing)")
                x = y * g
                pk = 20 * np.log10(np.max(np.abs(x)) + 1e-30)
                if pk > -0.1:
                    bad.append(f"{col}/{m}/{tag}: peak {pk:.2f} dBFS after the gain")
                ck = mc.clicks(x)
                sf.write(f"{PAGE}/{col}/{m}_{tag}.wav", x, SR, subtype="PCM_24")
                ex = lufs(y) - ref
                excess.setdefault((col, tag), []).append(ex)
                dd = "" if tag != "B_level" and tag != "C_half_way" else f"  diff vs A {db(np.mean((y - a) ** 2)) - db(np.mean(a ** 2)):+6.1f} dB"
                lines.append(f"  {m:6s} {tag:11s} sha1 {sha(y)}  {lufs(y):6.1f} LUFS  vs P/H {ex:+5.1f}  peak {pk:6.1f}  click {ck:5.1f}{dd}")
        lines.append("  mean vs PLATE/HALL: " + "  ".join(f"{t} {np.mean(excess[(col, t)]):+.2f}" for t, _, _ in VERS[:3]))
        lines.append("")
        print(lines[-2], flush=True)
    lines.append("renderer: " + R)
    lines.append("problems: " + ("none" if not bad else "; ".join(bad)))
    open(f"{PAGE}/_verify.txt", "w").write("\n".join(lines) + "\n")
    shutil.copy(os.path.join(HERE, "canyon_level_README.txt"), PAGE + "/README.txt")
    subprocess.run([sys.executable, os.path.join(REPO_, "tools/review/make_review.py"), PAGE, "--title", "CANYON's level",
                    "--no-level-match"], check=True)
    print(f"gain {gain:+.1f} dB (top raw peak {top:+.2f})")
    print("problems:", bad or "none")
    print("Wrote", PAGE + "/index.html")
