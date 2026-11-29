"""renders/headroom: the limiter's crackle on hot peaks, the loop clip's fizz and build-up, and the output LEDs in amber
at endless CANYON (a pick page, proto/headroom; docs/research/headroom-limiter-2026-11-29.md). D (the sub-rumble fix,
IV_SUB_RUMBLE=3) is on in every version: it ships.

  A_today               v1.0.82 with the sub-rumble fix.                                          IV_HEADROOM=0
  B_smooth_limiter      a look-ahead limiter: the wet 1.3 ms late, the gain down before the peak.  IV_HEADROOM=1
  C_open_tank           B, the loop clip 6 dB higher, the limiter's ceiling at 0 dBFS.            IV_HEADROOM=13 IV_HR_CLIP=6
  D_open_tank_leveler   C and a slow leveler on the hot wet (-12 dBFS mean square, 3:1).          IV_HEADROOM=15 IV_HR_CLIP=6 IV_HR_LVL_DB=-12

Cards: the site's demo 06 (at its BLEND and 100 % wet, docs/minisite/tools/demos/render.py's settings, read from its
sidecar), endless CANYON at the owner's go-to settings (WEAR 10:30, MOTION 9 or 3, SHIMMER on or off) played at medium
and hot input levels that stay green on the input LEDs, the same at a Eurorack level (10 V p-p, about -4 dBFS), and
HALL's hottest case (endless, the pad at -1 dBFS). _verify.txt measures each render; README.txt carries each card's
numbers (peak, the output LEDs' amber share, loudness, ticks).

Usage: <main checkout>/.venv/bin/python tools/pages/headroom.py
  IV_RENDER: this worktree's build-headroom/iv_render. IV_DEMO_SRC: build_sources.py's output (06.wav).
  IV_DEMO_SIDECARS: render.py's work dir (06_wet.json). -> renders/headroom in the main checkout (IV_PAGE to move it).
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
R = os.environ.get("IV_RENDER", REPO_ + "/build-headroom/iv_render")
PAGE = os.environ.get("IV_PAGE", MAIN + "/renders/headroom")
SRC = os.environ["IV_DEMO_SRC"]
SIDE = os.environ["IV_DEMO_SIDECARS"]
MAT = MAIN + "/renders/_material"
SR = 48000
OUT_TRIM = 0.874  # firmware/main.cpp kOutputTrim: the LEDs read the output after it
D_ON = {"IV_SUB_RUMBLE": "3"}
VERS = [("A_today", {"IV_HEADROOM": "0"}),
        ("B_smooth_limiter", {"IV_HEADROOM": "1"}),
        ("C_open_tank", {"IV_HEADROOM": "13", "IV_HR_CLIP": "6"}),
        ("D_open_tank_leveler", {"IV_HEADROOM": "15", "IV_HR_CLIP": "6", "IV_HR_LVL_DB": "-12"})]
OWN = dict(space="CANYON", decay=1.0, size=0.5, tone=0.5, time=0.5, era=0.35)
# card, source (material, input peak dBFS) or "06", settings, BLEND, what it is
CARDS = [("01_shimmer_melody_06", "06", None, 0.6, "Shimmer melody (demo 06, HALL, SHIMMER, DECAY 3 o'clock, its lead peaking at -6 dBFS), at the demo's BLEND (1 o'clock)"),
         ("02_shimmer_melody_06_wet", "06", None, 1.0, "The same, 100 % wet: the limiter and the loop clip at their plainest"),
         ("03_canyon_lead_medium_motion9_shimmer", ("lead", -20), dict(OWN, drift=0.2, attack="SHIMMER"), 1.0,
          "Endless CANYON at your settings (WEAR 10:30, MOTION 9, SHIMMER), a lead at a medium level (input peaks -20 dBFS, the input LEDs green)"),
         ("04_canyon_lead_hot_motion3_shimmer", ("lead", -12), dict(OWN, drift=0.8, attack="SHIMMER"), 1.0,
          "The same lead hot (input peaks -12 dBFS, the top of the green), MOTION 3"),
         ("05_canyon_pad_hot_motion9", ("pad", -12), dict(OWN, drift=0.2, attack="NATURAL"), 1.0,
          "A pad hot (-12 dBFS), MOTION 9, SHIMMER off"),
         ("06_canyon_keys_eurorack_motion3", ("keys", -4), dict(OWN, drift=0.8, attack="NATURAL"), 1.0,
          "Keys at a Eurorack level (10 V p-p, about -4 dBFS: the input LEDs amber), MOTION 3, SHIMMER off: the louder input"),
         ("07_canyon_lead_eurorack_motion9_shimmer", ("lead", -4), dict(OWN, drift=0.2, attack="SHIMMER"), 0.5,
          "The lead at a Eurorack level (-4 dBFS), MOTION 9, SHIMMER, at BLEND noon"),
         ("08_hall_pad_endless_hot", ("pad", -1), dict(space="HALL", decay=1.0, size=0.5, tone=0.5, time=0.5, era=0.0, drift=0.5, attack="NATURAL"), 1.0,
          "HALL at endless, the pad played as hot as the input takes (-1 dBFS): the hottest case known")]


def kweight(x):
    X = np.fft.rfft(x, axis=0)
    z = np.exp(-1j * np.linspace(0, np.pi, X.shape[0]))
    H = lambda b, a: (b[0] + b[1] * z + b[2] * z * z) / (1 + a[1] * z + a[2] * z * z)
    h = H([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, 0.73248077421585]) \
        * H([1, -2, 1], [1, -1.99004745483398, 0.99007225036621])
    return np.fft.irfft(X * h[:, None], len(x), axis=0)


def lufs(y):
    """BS.1770 integrated (gated) loudness."""
    k = kweight(y)
    W, Hp = int(0.4 * SR), int(0.1 * SR)
    p = np.array([(k[i:i + W] ** 2).mean(axis=0).sum() for i in range(0, len(k) - W, Hp)])
    l = -0.691 + 10 * np.log10(p + 1e-30)
    g = p[l > -70]
    rel = -0.691 + 10 * np.log10(g.mean()) - 10
    return float(-0.691 + 10 * np.log10(p[(l > -70) & (l > rel)].mean()))


def leds(y):
    """The output LED meter (firmware/LedMeter.h) on the output after the trim: 1 ms block peaks, instant rise, 0.3 s
    fall. Share of the lit time (above -36 dBFS) it shows yellow or warmer (>= -12 dBFS) and fully amber (>= -6)."""
    a = np.abs(y).max(axis=1) * OUT_TRIM
    n = len(a) // 48
    db = 20 * np.log10(a[: n * 48].reshape(n, 48).max(axis=1) + 1e-12)
    pos = np.clip((db + 48) / 48, 0, 1)
    k = np.exp(-0.001 / 0.3)
    m = np.empty(n)
    cur = 0.0
    for i in range(n):
        cur = pos[i] if pos[i] >= cur else pos[i] + (cur - pos[i]) * k
        m[i] = cur
    mdb = m * 48 - 48
    lit = mdb > -36
    L = max(int(lit.sum()), 1)
    return 100 * ((mdb >= -12) & lit).sum() / L, 100 * ((mdb >= -6) & lit).sum() / L


def ticks(y):
    """1 ms frames above 3 kHz more than 10 dB over their 41 ms local median (the file's last 0.3 s left out)."""
    m = y.mean(axis=1)
    X = np.fft.rfft(m)
    X[np.fft.rfftfreq(len(m), 1 / SR) < 3000] = 0
    h = np.fft.irfft(X, len(m))
    n = len(h) // 48
    e = (h[: n * 48].reshape(n, 48) ** 2).mean(axis=1) + 1e-20
    p = np.pad(e, 20, mode="edge")
    med = np.median(np.lib.stride_tricks.sliding_window_view(p, 41), axis=-1)
    r = 10 * np.log10(e / med)
    r[e < 1e-9] = -99
    r[-300:] = -99
    return int((r > 10).sum())


def sha(y):
    return hashlib.sha1(np.ascontiguousarray(y, dtype=np.float32).tobytes()).hexdigest()[:12]


def render(job):
    key, src, sets, env_extra = job
    env = {k: v for k, v in os.environ.items() if not k.startswith("IV_")}
    env.update(D_ON)
    env.update(env_extra)
    env["IV_HR_PROBE"] = "1"
    fd, out = tempfile.mkstemp(suffix=".wav", dir=PAGE)
    os.close(fd)
    args = [R, src, out] + sum([["--set", f"{k}={v}"] for k, v in sets.items()], [])
    p = subprocess.run(args, env=env, capture_output=True, text=True)
    if p.returncode != 0:
        sys.exit("render failed: {}\n{}".format(" ".join(args), p.stderr))
    y = sf.read(out, always_2d=True, dtype="float32")[0].astype(np.float64)
    os.unlink(out)
    if os.path.exists(out[:-4] + ".json"):
        os.unlink(out[:-4] + ".json")
    hook = [l.replace("iv_render: ", "") for l in p.stderr.splitlines() if "IV_HEADROOM" in l or "IV_SUB_RUMBLE" in l]
    probe = [l[6:] for l in p.stderr.splitlines() if l.startswith("PROBE")]
    return key, (y, hook, probe[0] if probe else "")


def stimulus(mat, peak):
    out = f"{PAGE}/_stim/{mat}_{peak:+d}.wav"
    if not os.path.exists(out):
        x, _ = sf.read(f"{MAT}/{mat}.wav", always_2d=True)
        x = x[: 22 * SR] * 10 ** (peak / 20) / np.abs(x).max()
        sf.write(out, np.concatenate([x, np.zeros((6 * SR, 2))]), SR, subtype="FLOAT")
    return out


if __name__ == "__main__":
    if os.path.isdir(PAGE):
        shutil.rmtree(PAGE)
    os.makedirs(PAGE + "/_stim")
    jobs, desc, dry = [], {}, {}
    for card, src, sets, blend, _ in CARDS:
        if src == "06":
            sets = dict(json.load(open(f"{SIDE}/06_wet.json"))["params"])
            path = f"{SRC}/06.wav"
        else:
            path = stimulus(*src)
        sets = dict(sets, mix=blend)
        desc[card] = sets
        dry[card] = sf.read(path, always_2d=True)[0]
        jobs += [((card, tag), path, sets, env) for tag, env in VERS]
    with ThreadPoolExecutor(8) as pool:
        out = dict(pool.map(render, jobs))
    shutil.rmtree(PAGE + "/_stim")
    top = max(20 * np.log10(np.max(np.abs(y))) for y, _, _ in out.values())
    gain = min(0.0, np.floor((-0.5 - top) * 2) / 2)
    g = 10 ** (gain / 20)
    lines = ["renders/headroom: verification. Every file is written with the same gain, "
             f"{gain:+.1f} dB (the loudest raw peak on the page was {top:+.2f} dBFS); the page level-matches on top.",
             "Per render (raw, before the gain): the hook lines the Renderer printed; sha1; the integrated loudness (LUFS,",
             "BS.1770, gated) and its difference from A; the peak (dBFS, before the module's output trim); the output LEDs'",
             "share of lit time in yellow or warmer (>= -12 dBFS after the trim) and fully amber (>= -6); 1 ms tick frames",
             "(> 3 kHz, > 10 dB over a 41 ms median); and the Renderer's probe (the wet before the limiter: its peak and",
             "the share of samples with 0.5 dB or more taken, the LEDs' red; the loop's share of samples over the clip's knee).", ""]
    bad, notes = [], {}
    for card, src, _, blend, what in CARDS:
        s = desc[card]
        lines.append(f"{card}  ({s['space']}, {s['attack']}, DECAY {s['decay']:.2f}, SIZE {s['size']:.2f}, WEAR {s['era']:.2f}, "
                     f"MOTION {s['drift']:.2f}, BLEND {s['mix']:.2f})")
        shas, nl = {}, []
        la = None
        for tag, env in VERS:
            y, hook, probe = out[(card, tag)]
            want = env["IV_HEADROOM"]
            if not any(f"IV_HEADROOM={want} " in h for h in hook) or not any("IV_SUB_RUMBLE=3 " in h for h in hook):
                bad.append(f"{card}/{tag}: the hook lines don't match ({hook})")
            h = sha(y)
            shas[h] = tag  # identical versions are possible where nothing reaches the limiter, the clip or the leveler (said in README)
            if not np.isfinite(y).all():
                bad.append(f"{card}/{tag}: non-finite samples")
            L = lufs(y)
            la = L if la is None else la
            pk = 20 * np.log10(np.max(np.abs(y)) + 1e-30)
            yel, amb = leds(y)
            tk = ticks(y)
            x = y * g
            if 20 * np.log10(np.max(np.abs(x)) + 1e-30) > -0.1:
                bad.append(f"{card}/{tag}: over -0.1 dBFS after the gain")
            sf.write(f"{PAGE}/{card}_{tag}.wav", x, SR, subtype="PCM_24")
            lines.append(f"  {tag:20s} LUFS {L:6.1f} ({L - la:+5.2f})  peak {pk:6.1f}  LEDs yellow+ {yel:5.1f}% amber {amb:5.1f}%  "
                         f"ticks {tk:4d}  sha1 {h}  [{' / '.join(hook)}]  probe: {probe}")
            red = f"{float(probe.split(' red ')[1].split('%')[0]):.0f}" if " red " in probe else "?"
            nl.append(f"{tag.split('_')[0]}: peak {pk:.1f} dBFS, LEDs amber {amb:.0f}% (yellow or warmer {yel:.0f}%), red {red}%, "
                      f"{tk} ticks, {L - la:+.1f} LU")
        notes[card] = (what, nl, len(shas))
        lines.append("")
        print("\n".join(lines[-(len(VERS) + 2):]), flush=True)
    lines.append("renderer: " + R)
    lines.append("problems: " + ("none" if not bad else "; ".join(bad)))
    open(f"{PAGE}/_verify.txt", "w").write("\n".join(lines) + "\n")
    readme = open(os.path.join(HERE, "headroom_README.txt")).read()
    cards = []
    for i, (card, *_r) in enumerate(CARDS):
        what, nl, distinct = notes[card]
        cards.append(f"{i + 1}  {what}.\n   " + "\n   ".join(nl)
                     + ("" if distinct == len(VERS) else f"\n   ({distinct} distinct renders of {len(VERS)}: where nothing reaches the clip, the limiter or the leveler, versions are the same sound)"))
    open(PAGE + "/README.txt", "w").write(readme.replace("{CARDS}", "\n\n".join(cards)))
    subprocess.run([sys.executable, os.path.join(REPO_, "tools/review/make_review.py"), PAGE, "--title",
                    "Headroom: the limiter, the loop clip and the output LEDs"], check=True)
    print(f"gain {gain:+.1f} dB (top raw peak {top:+.2f})")
    print("problems:", bad or "none")
    print("Wrote", PAGE)
