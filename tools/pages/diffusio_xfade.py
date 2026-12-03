"""renders/diffusio_xfade: how a SIZE turn moves the Diffusio echoes (a pick page, proto/diffusio-fw5;
docs/research/diffusio-size-crossfade-2026-12-03.md). The owner on the E test build: "when adjusting SIZE with low diffusion,
the taps change pitch"; asked how a turn should sound, the owner picked "crossfade, no pitch", as a digital delay's time knob.

Every version is the worktree's cold Renderer: A sets IV_ECHO_GLIDE=1 (e8f5253's glide, the test build on the module, to the
bit: diffusio_xfade_checks.py identity), B is as built (a 70 ms crossfade), C sets IV_ECHO_XFADE=220 (a 220 ms crossfade).
Each card turns SIZE (an automation), with DIFFUSE fully left or at 0.25, in HALL or PLATE, on plucks or a sustained pad.

Usage: <main>/.venv/bin/python tools/pages/diffusio_xfade.py   -> renders/diffusio_xfade in the main checkout
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import diffuse3 as p3  # noqa: E402  (lufs, d1, MAIN, REPO_, COLD)
import diffusio_fixes as fx  # noqa: E402  (pluck, phrase, hz)

PAGE = os.environ.get("IV_PAGE", p3.MAIN + "/renders/diffusio_xfade")
SR = 48000
R = os.environ.get("IV_RENDER", p3.REPO_ + "/build-x-cold/iv_render")
MAT = p3.MAIN + "/renders/_material"
PEAK_CEILING_DB = -1.0

VERS = [("A_glide_today", {"IV_ECHO_GLIDE": "1"}), ("B_crossfade_70ms", {}), ("C_crossfade_220ms", {"IV_ECHO_XFADE": "220"})]
MUST = {"A_glide_today": "IV_ECHO_GLIDE:", "C_crossfade_220ms": "IV_ECHO_XFADE: SIZE crossfades the echoes over 220.0 ms"}

# SIZE gestures (seconds, value); each card's render runs 16 s.
GEST = {
    "slow": [(0, 0.2), (3, 0.2), (9, 0.75), (16, 0.75)],
    "fast": [(0, 0.15), (3, 0.15), (3.5, 0.7), (7.5, 0.7), (8.0, 0.25), (16, 0.25)],
    "jump": [(0, 0.2), (4, 0.2), (4.01, 0.85), (9, 0.85), (9.01, 0.35), (16, 0.35)],
    "nudges": [(0, 0.5), (3, 0.5), (3.15, 0.53), (5.5, 0.53), (5.65, 0.505), (8, 0.505), (8.15, 0.54), (10.5, 0.54),
               (10.65, 0.49), (16, 0.49)],
}


def ms(size):
    return 1000.0 * 0.025 * np.exp(2.4849066 * size)


def render(job):
    key, inp, tag, env_extra, sets, auto = job
    env = {k: v for k, v in os.environ.items() if not k.startswith("IV_")}
    env.update(env_extra)
    env["IV_ECHO_COUNT"] = "1"
    fd, out = tempfile.mkstemp(suffix=".wav", dir=PAGE)
    os.close(fd)
    ap = out + ".auto.json"
    with open(ap, "w") as f:
        json.dump({"breakpoints": [{"t": float(t), "key": "size", "value": float(v)} for t, v in auto]}, f)
    args = [R, inp, out, "--auto", ap] + sum([["--set", s] for s in sets + [f"size={auto[0][1]}"]], [])
    p = subprocess.run(args, env=env, capture_output=True, text=True)
    os.unlink(ap)
    if p.returncode != 0:
        sys.exit("render failed: {}\n{}".format(" ".join(args), p.stderr))
    if p3.COLD not in p.stderr:
        sys.exit(f"{key}/{tag}: not the cold build:\n{p.stderr}")
    for t, w in MUST.items():
        if (t == tag) != (w in p.stderr):
            sys.exit(f"{key}/{tag}: hook line {w!r} {'missing' if t == tag else 'unexpected'}:\n{p.stderr}")
    m = re.search(r"IV_ECHO_COUNT: (\d+) echo crossfades", p.stderr)
    y = sf.read(out, always_2d=True, dtype="float32")[0].astype(np.float64)
    os.unlink(out)
    return (key, tag), (y, int(m.group(1)) if m else -1, p.stderr.strip().replace("\n", " | "))


def load(name, t0, t1, tail, fade=0.05):
    y, _ = sf.read(f"{MAT}/{name}.wav", always_2d=True, dtype="float64")
    x = y[int(t0 * SR):int(t1 * SR)].copy()
    n = int(fade * SR)
    x[-n:] *= np.linspace(1, 0, n)[:, None]
    return np.concatenate([x, np.zeros((int(tail * SR), 2))])


if __name__ == "__main__":
    if os.path.isdir(PAGE):
        shutil.rmtree(PAGE)
    os.makedirs(PAGE + "/_stim")
    # Plucks: a slow arpeggio (A minor, two octaves), one every 0.6 s for 13 s, then 3 s of tail, -6 dBFS.
    notes = [57, 60, 64, 69, 72, 69, 64, 60]
    ev = [(0.2 + j * 0.6, fx.pluck(fx.hz(notes[j % len(notes)]), 0.9, seed=j)) for j in range(22)]
    pl = fx.phrase(ev, 16.0, peak_db=-6.0)
    stims = {"plucks": pl, "pad": load("pad", 0.0, 14.0, 2.0, fade=1.0)}
    paths = {}
    for k, y in stims.items():
        paths[k] = f"{PAGE}/_stim/{k}.wav"
        sf.write(paths[k], y.astype(np.float32), SR, subtype="FLOAT")

    def k(space, diffuse, decay=0.6):
        return [f"space={space}", f"era={diffuse}", f"decay={decay}", "attack=NATURAL", "time=0.1", "mix=1.0", "tone=0.5",
                "drift=0.3"]

    D = {0.0: "DIFFUSE fully left", 0.25: "DIFFUSE 9 o'clock (0.25)"}
    G = {"slow": "a slow turn up, SIZE 0.2 -> 0.75 over 6 s ({:.0f} -> {:.0f} ms repeats)".format(ms(0.2), ms(0.75)),
         "fast": "a fast turn up then down, SIZE 0.15 -> 0.7 in half a second, back to 0.25 ({:.0f} -> {:.0f} -> {:.0f} ms)".format(
             ms(0.15), ms(0.7), ms(0.25)),
         "jump": "jumps, SIZE 0.2 -> 0.85 -> 0.35 at once ({:.0f} -> {:.0f} -> {:.0f} ms)".format(ms(0.2), ms(0.85), ms(0.35)),
         "nudges": "small nudges around noon, SIZE 0.5 -> 0.53 -> 0.505 -> 0.54 -> 0.49 ({:.0f}-{:.0f} ms)".format(ms(0.49), ms(0.54))}
    plan = [("01", "slow", "HALL", 0.0, "plucks"), ("02", "slow", "PLATE", 0.25, "pad"),
            ("03", "fast", "PLATE", 0.0, "plucks"), ("04", "fast", "HALL", 0.0, "pad"),
            ("05", "jump", "HALL", 0.25, "plucks"), ("06", "jump", "PLATE", 0.0, "pad"),
            ("07", "nudges", "PLATE", 0.0, "plucks"), ("08", "nudges", "HALL", 0.25, "pad")]
    cards = []
    for n, g, sp, d, st in plan:
        name = f"{n}_{g}_{sp.lower()}_{'left' if d == 0 else 'd025'}_{st}"
        desc = f"{sp} NATURAL, {D[d]}, DECAY 0.6, full wet; {'plucks (a slow arpeggio)' if st == 'plucks' else 'a sustained pad'}; {G[g]}"
        cards.append((name, desc, paths[st], k(sp, d), GEST[g]))

    vers = dict(VERS)
    ALL = [v[0] for v in VERS]
    bad = []
    jobs = [(c[0], c[2], t, vers[t], c[3], c[4]) for c in cards for t in ALL]
    with ThreadPoolExecutor(8) as pool:
        res = dict(pool.map(render, jobs))
    shutil.rmtree(PAGE + "/_stim")
    out = {kk: v[0] for kk, v in res.items()}
    fades = {kk: v[1] for kk, v in res.items()}
    for name, *_ in cards:
        if fades[(name, "A_glide_today")] != 0:
            bad.append(f"{name}: the glide started crossfades")
        for t in ALL[1:]:
            if fades[(name, t)] <= 0:
                bad.append(f"{name}/{t}: no crossfade started")
    for name, _, _, _, auto in cards:  # until SIZE first moves, the three are one sound (to the bit)
        t0 = next(t for (t, v) in auto[1:] if v != auto[0][1])
        prev = [t for (t, v) in auto if t < t0][-1]
        n0 = int(prev * SR)
        for t in ALL[1:]:
            if not np.array_equal(out[(name, t)][:n0], out[(name, ALL[0])][:n0]):
                bad.append(f"{name}/{t}: differs from A before SIZE moves")
    raw = {kk: p3.lufs(y) for kk, y in out.items()}
    gains = {}
    for name, *_ in cards:
        med = float(np.median([raw[(name, t)] for t in ALL]))
        for t in ALL:
            gains[(name, t)] = med - raw[(name, t)]
    top = max(20 * np.log10(np.max(np.abs(out[kk])) + 1e-30) + g for kk, g in gains.items())
    page_gain = np.floor((PEAK_CEILING_DB - top) * 2) / 2

    lines = ["renders/diffusio_xfade: verification (proto/diffusio-fw5; SIZE's crossfade in the Diffusio echoes; "
             "docs/research/diffusio-size-crossfade-2026-12-03.md).",
             f"Level matching: each render to its card's median loudness, then {page_gain:+.1f} dB for the page "
             f"(the loudest matched peak was {top:+.2f} dBFS).", "", "Renderer: " + R, "", "The versions' hooks:"]
    for t, e in VERS:
        lines.append(f"  {t:18s} " + (" ".join(f"{a}={b}" for a, b in e.items()) or "none (as built: the 70 ms crossfade)"))
    lines += ["", "The renderer's confirmation per version (stderr of card 01):"]
    for t in ALL:
        lines.append(f"  {t:18s} {res[(cards[0][0], t)][2]}")
    lines += ["", "Per card and version: sha1; crossfades started (IV_ECHO_COUNT; the glide starts none); loudness before "
              "matching and the gain; the worst 1 ms click frame after the page gain (> 3 kHz, dB over its neighbours, time); "
              "the peak after the gains; the largest sample difference from A, in dB against A's peak (the versions are "
              "the same until SIZE first moves, then the repeats' spacing and so the waveforms part).", ""]
    for name, desc, _, _, _ in cards:
        lines.append(f"{name}  ({desc})")
        shas = set()
        ca = None
        for t in ALL:
            y = out[(name, t)]
            s = p3.d1.sha(y)
            if s in shas:
                bad.append(f"{name}/{t}: identical to another version")
            shas.add(s)
            x = y * p3.d1.dbg(gains[(name, t)] + page_gain)
            pk = 20 * np.log10(np.max(np.abs(x)) + 1e-30)
            if pk > -0.1:
                bad.append(f"{name}/{t}: peak {pk:.2f} dBFS")
            ck, ct, _ = p3.d1.clicks(x)
            if ca is None:
                ca = ck
            elif ck > max(ca + 6.0, 12.0):
                bad.append(f"{name}/{t}: click frame {ck:.1f} dB at {ct:.2f} s (A {ca:.1f})")
            ya = out[(name, "A_glide_today")]
            dif = 20 * np.log10(np.max(np.abs(y - ya)) / (np.max(np.abs(ya)) + 1e-30) + 1e-30) if t != ALL[0] else float("nan")
            sf.write(f"{PAGE}/{name}_{t}.wav", x, SR, subtype="PCM_24")
            lines.append(f"  {t:18s} sha1 {s}  fades {fades[(name, t)]:3d}  {raw[(name, t)]:6.1f} LUFS  gain "
                         f"{gains[(name, t)]:+5.1f} dB  click {ck:5.1f} at {ct:5.2f} s  peak {pk:5.1f}  vs A {dif:6.1f} dB")
        lines.append("")
    extra = os.environ.get("IV_PAGE_VERIFY_EXTRA")  # the checks (diffusio_xfade_checks.py), as is
    if extra:
        for f in extra.split(":"):
            if os.path.isfile(f):
                lines += ["", open(f).read().rstrip()]
    lines.append("problems: " + ("none" if not bad else "; ".join(bad)))
    open(f"{PAGE}/_verify.txt", "w").write("\n".join(lines) + "\n")
    shutil.copy(os.path.join(HERE, "diffusio_xfade_README.txt"), PAGE + "/README.txt")
    subprocess.run([sys.executable, os.path.join(p3.REPO_, "tools/review/make_review.py"), PAGE, "--title",
                    "Diffusio: SIZE without the pitch bend", "--level-match"], check=True)
    print("problems:", bad or "none")
    print("Wrote", PAGE)
