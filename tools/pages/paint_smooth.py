"""renders/paint_smooth: the wavering that starts when a frozen pad is let go (a pick page, proto/paint-smooth;
docs/research/paint-wavering-2026-11-30.md).

  T_today                 v1.0.84: at the release HALL's modulation floor comes back in 1 s, a straight line.
  A_eases_back            the movement eases back in over 8 s (smoothstep), on the endless calm: PLATE and HALL.
                          It also slows the calm's return when new playing breaks a held endless tail.  IV_UNFREEZE_MOTION=3:8
  B_still_until_you_play  a released pad stays still until new playing reaches the tank, then the movement
                          comes back as today (1 s). PLATE and HALL.                                     IV_UNFREEZE_MOTION=4:1

Cards start about 4 s before the release (the endless card: before the new playing) and run 10 s past it. Each card's
versions are level-matched on the EBU R128 loudness of the 6 s from the release (today is the reference), then the whole
page gets one gain so its loudest peak sits at -1 dBFS; the page's own level-match starts off (--no-level-match), so
what plays is that window's match. _verify.txt: per render the hook line the Renderer printed, sha1, the match gain,
the painted/held line's pitch wobble and purity after the release, the worst 1 ms click frame around the release.

Usage: <main checkout>/.venv/bin/python tools/pages/paint_smooth.py
  IV_RENDER: this worktree's build-hunt/iv_render. -> renders/paint_smooth in the main checkout (IV_PAGE to move it).
  Demo 02's source is rebuilt with docs/minisite/tools/demos/build_sources.py from the claude/v1084-demos worktree
  (IV_DEMO02 to give a 02.wav instead); the rest is the main checkout's renders/_material.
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
R = os.environ.get("IV_RENDER", REPO_ + "/build-hunt/iv_render")
PAGE = os.environ.get("IV_PAGE", MAIN + "/renders/paint_smooth")
MAT = MAIN + "/renders/_material"
DEMOS = MAIN + "/.claude/worktrees/v1084-demos"
SR = 48000
PEAK_CEILING_DB = -1.0
VERS = [("T_today", {}), ("A_eases_back", {"IV_UNFREEZE_MOTION": "3:8"}),
        ("B_still_until_you_play", {"IV_UNFREEZE_MOTION": "4:1"})]
DEMO = dict(space="HALL", attack="NATURAL", decay=0.75, tone=0.5, era=0.1, size=0.5, drift=0.5, time=0.2)
BASE = dict(mix=1, tone=0.5, era=0, size=0.5, drift=0.5, time=0, attack="NATURAL")
FZ = lambda f, r: {"buttons": [[f, f + 0.1], [r - 0.1, r]]}  # a tap to freeze, a tap to let go (the Unfreeze lands at r)
# card, source, peak dBFS (None: as built), settings, auto, the event (release or new playing), partials to measure,
# versions expected to equal today
CARDS = [
    ("01_demo02_mix", "demo02", None, {**DEMO, "mix": 0.6}, {"buttons": [[1.6, 1.7], [15.4, 20.6], [22.5, 22.6]]}, 22.6,
     (880, 1760, 2640), ()),
    ("02_demo02_wet", "demo02", None, {**DEMO, "mix": 1}, {"buttons": [[1.6, 1.7], [15.4, 20.6], [22.5, 22.6]]}, 22.6,
     (880, 1760, 2640), ()),
    ("03_hall_chord_long", "chord", -6, dict(space="HALL", decay=0.75), FZ(2.5, 14.0), 14.0, None, ()),
    ("04_hall_pad_short", "pad8", -6, dict(space="HALL", decay=0.35), FZ(6.0, 16.0), 16.0, None, ()),
    ("05_hall_piano_bright", "pianochord", None, dict(space="HALL", decay=0.6, tone=0.75, size=0.6), FZ(1.6, 12.0), 12.0,
     None, ()),
    ("06_plate_chord_long", "chord", -6, dict(space="PLATE", decay=0.75), FZ(2.5, 14.0), 14.0, None, ()),
    # the endless calm doesn't run in CANYON, and A and B ride on it: both are today here
    ("07_canyon_chord_long", "chord", -6, dict(space="CANYON", decay=0.75), FZ(2.5, 14.0), 14.0, None,
     ("A_eases_back", "B_still_until_you_play")),
    # A's cost: new playing after a held endless HALL tail (no button). B leaves this alone.
    ("08_hall_endless_new_playing", "keys_gap", -6, dict(space="HALL", decay=1.0), None, 20.0, None,
     ("B_still_until_you_play",)),
]
DUR = {"demo02": 28.0, "chord": 26.0, "pad8": 28.0, "pianochord": 24.0, "keys_gap": 32.0}
PRE, POST = 4.0, 10.0


def sha(y):
    return hashlib.sha1(np.ascontiguousarray(y, dtype=np.float32).tobytes()).hexdigest()[:12]


def lufs(x):
    with tempfile.NamedTemporaryFile(suffix=".wav") as f:
        sf.write(f.name, x.astype(np.float32), SR, subtype="FLOAT")
        p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", f.name, "-af", "ebur128", "-f", "null", "-"],
                           capture_output=True, text=True)
    i = next(l for l in reversed(p.stderr.splitlines()) if l.strip().startswith("I:"))
    return float(i.split()[1])


def clicks(x, t0, t1, fc=3000.0):
    X = np.fft.rfft(x.mean(axis=1))
    X[np.fft.rfftfreq(len(x), 1 / SR) < fc] = 0
    h = np.fft.irfft(X, len(x))
    n = len(h) // 48
    e = (h[:n * 48].reshape(n, 48) ** 2).mean(axis=1)
    near = sum(np.roll(e, k) for k in (4, 3, 2, -2, -3, -4)) / 6.0
    idx = np.arange(max(5, int(t0 * 1000)), min(n - 5, int(t1 * 1000)))
    idx = idx[e[idx] > 1e-12]
    r = 10 * np.log10(e[idx] / (near[idx] + 1e-30))
    i = int(np.argmax(r))
    return float(r[i]), idx[i] / 1000.0


def demod(x, f0, L=0.1):
    n = np.arange(len(x))
    z = x * np.exp(-2j * np.pi * f0 * n / SR)
    h = np.hanning(int(L * SR))
    h /= h.sum()
    N = 1 << int(np.ceil(np.log2(len(z) + len(h))))
    y = np.fft.ifft(np.fft.fft(z, N) * np.fft.fft(h, N))[len(h) // 2:len(h) // 2 + len(z)][::48]
    return np.diff(np.unwrap(np.angle(y))) * 1000 / (2 * np.pi), np.abs(y[1:]) ** 2


def strongest(y, t_ev, lo=100.0, hi=3000.0, k=4):
    """The k strongest spectral peaks in the 2 s before the event (the held lines), at least 15 Hz apart."""
    m = y[int((t_ev - 2.2) * SR): int((t_ev - 0.2) * SR)].mean(axis=1)
    S = np.abs(np.fft.rfft(m * np.hanning(len(m)), 1 << 17))
    f = np.fft.rfftfreq(1 << 17, 1 / SR)
    S[(f < lo) | (f > hi)] = 0
    out = []
    for _ in range(k):
        i = int(np.argmax(S))
        out.append(float(f[i]))
        S[(f > f[i] - 15) & (f < f[i] + 15)] = 0
    return out


def wobble(y, t_ev, partials):
    """Pitch wobble (cents, level-weighted mean |deviation| from the line's median in the 1.8 s before the event) per
    0.5 s after it, and line purity (%: ±1.5 Hz of ±12 Hz around each peak, 1 s windows) before and after."""
    m = y.mean(axis=1)
    C, W = [], []
    for f in partials:
        i, w = demod(m, f)
        C.append(1200 / np.log(2) * i / f)
        W.append(w)
    C, W = np.array(C), np.array(W)
    b0, b1 = int((t_ev - 2.0) * 1000), int((t_ev - 0.2) * 1000)
    d = (np.abs(C - np.median(C[:, b0:b1], axis=1, keepdims=True)) * W).sum(0) / (W.sum(0) + 1e-30)
    steps = [float(d[int((t_ev + 0.5 * k) * 1000): int((t_ev + 0.5 * k + 0.5) * 1000)].mean())
             if (t_ev + 0.5 * k + 0.5) * 1000 <= len(d) else float("nan") for k in range(-2, 12)]

    def purity(t):
        if (t + 1.0) * SR > len(m):
            return float("nan")
        s = m[int(t * SR): int((t + 1.0) * SR)]
        S = np.abs(np.fft.rfft(s * np.hanning(len(s)), 1 << 17)) ** 2
        f = np.fft.rfftfreq(1 << 17, 1 / SR)
        df = f[1]
        num = den = 0.0
        for p in partials:
            lo, hi = int((p - 12) / df), int((p + 12) / df)
            seg = S[lo:hi]
            k = int(seg.argmax())
            num += seg[max(0, k - int(1.5 / df)): k + int(1.5 / df) + 1].sum()
            den += seg.sum()
        return 100 * num / den
    return steps, [purity(t_ev + o) for o in (-1.5, 0.5, 1.5, 3.5, 6.5)]


def make_sources(tmp):
    src = {}
    d02 = os.environ.get("IV_DEMO02")
    if not d02:
        env = dict(os.environ, IV_PIANO_DIR=MAIN + "/test_audio/demo_sources/vcsl_steinway")
        subprocess.run([sys.executable, DEMOS + "/docs/minisite/tools/demos/build_sources.py", tmp, "02", "05"],
                       check=True, capture_output=True, env=env)
        d02 = tmp + "/02.wav"
    x, sr = sf.read(d02, always_2d=True)
    assert sr == SR
    src["demo02"] = (x, None)
    ch = x.copy()
    ch[int(3.9 * SR):] = 0  # demo 02's D minor 9 chord alone (VCSL Steinway B)
    src["pianochord"] = (ch, None)
    c, _ = sf.read(MAT + "/ff_chord.wav", always_2d=True)
    src["chord"] = (c, -6)
    p, _ = sf.read(MAT + "/pad.wav", always_2d=True)
    p = p[: int(8 * SR)].copy()
    p[-int(0.5 * SR):] *= np.linspace(1, 0, int(0.5 * SR))[:, None]
    src["pad8"] = (p, -6)
    k, _ = sf.read(MAT + "/keys.wav", always_2d=True)
    a = k[: int(5 * SR)].copy()
    a[-int(0.1 * SR):] *= np.linspace(1, 0, int(0.1 * SR))[:, None]
    b = k[: int(6 * SR)].copy()
    b[-int(0.1 * SR):] *= np.linspace(1, 0, int(0.1 * SR))[:, None]
    g = np.zeros((int(32 * SR), 2))
    g[: len(a)] += a
    g[int(20 * SR): int(20 * SR) + len(b)] += b  # quiet 5-20 s: the endless tail holds and calms (10 s), then new playing
    src["keys_gap"] = (g, -6)
    paths = {}
    for name, (y, peak) in src.items():
        if peak is not None:
            y = y * 10 ** ((peak - 20 * np.log10(np.abs(y).max())) / 20)
        n = int(DUR[name] * SR)
        y = np.concatenate([y, np.zeros((max(0, n - len(y)), 2))])[:n]
        paths[name] = f"{tmp}/{name}.wav"
        sf.write(paths[name], y, SR, subtype="FLOAT")
    return paths


def render(job):
    key, src, sets, auto, env_extra, tmp = job
    env = {k: v for k, v in os.environ.items() if not k.startswith("IV_")}
    env.update(env_extra)
    fd, out = tempfile.mkstemp(suffix=".wav", dir=tmp)
    os.close(fd)
    args = [R, src, out] + sum([["--set", f"{k}={v}"] for k, v in {**BASE, **sets}.items()], [])
    if auto:
        fa = out + ".json"
        json.dump(auto, open(fa, "w"))
        args += ["--auto", fa]
    p = subprocess.run(args, env=env, capture_output=True, text=True)
    if p.returncode != 0:
        sys.exit("render failed: {}\n{}".format(" ".join(args), p.stderr))
    y = sf.read(out, always_2d=True, dtype="float32")[0].astype(np.float64)
    os.unlink(out)
    if auto:
        os.unlink(fa)
    hook = [l for l in p.stderr.splitlines() if "IV_UNFREEZE_MOTION" in l]
    return key, (y, hook[0] if hook else "(no hook line)")


def main():
    if os.path.isdir(PAGE):
        shutil.rmtree(PAGE)
    os.makedirs(PAGE)
    tmp = tempfile.mkdtemp(dir=PAGE, prefix="_tmp")
    srcs = make_sources(tmp)
    jobs = [((c[0], tag), srcs[c[1]], c[3], c[4], env, tmp) for c in CARDS for tag, env in VERS]
    with ThreadPoolExecutor(6) as pool:
        out = dict(pool.map(render, jobs))
    shutil.rmtree(tmp)
    # level match per card: EBU R128 of the 6 s from the event, today the reference
    gains, clips = {}, {}
    for card, _, _, _, _, t_ev, _, _ in CARDS:
        ref = lufs(out[(card, "T_today")][0][int(t_ev * SR): int((t_ev + 6) * SR)])
        for tag, _ in VERS:
            y = out[(card, tag)][0]
            g = ref - lufs(y[int(t_ev * SR): int((t_ev + 6) * SR)])
            gains[(card, tag)] = g
            clips[(card, tag)] = y[int((t_ev - PRE) * SR): int(min(len(y) / SR, t_ev + POST) * SR)] * 10 ** (g / 20)
    top = max(20 * np.log10(np.abs(y).max()) for y in clips.values())
    gain = np.floor((PEAK_CEILING_DB - top) * 2) / 2
    G = 10 ** (gain / 20)
    lines = ["renders/paint_smooth: verification. Each card's versions are matched on the EBU R128 loudness of the 6 s from",
             f"the release (or the new playing), today the reference; then every file gets {gain:+.1f} dB (the loudest matched",
             f"peak was {top:+.2f} dBFS). Each file is the 4 s before that moment and 10 s after.",
             "Per render: the hook line the Renderer printed; sha1 of the raw render; the match gain; the held lines' pitch",
             "wobble (cents, level-weighted |deviation| from the 2 s before, per 0.5 s from -1 s to +6 s; the lines: the 4",
             "strongest peaks 100 Hz-3 kHz in the 2 s before, or the painted A5's first three partials on demo 02); their",
             "purity (% within ±1.5 Hz, 1 s windows at -1.5 / +0.5 / +1.5 / +3.5 / +6.5 s); the worst 1 ms click frame",
             "(> 3 kHz, dB over its 2-4 ms neighbours) from 0.5 s before to 1.5 s after the moment, against today's.", ""]
    bad = []
    fade = int(0.02 * SR)
    for card, srcname, _, sets, auto, t_ev, parts, same_ok in CARDS:
        s = {**BASE, **sets}
        lines.append(f"{card}  ({srcname}; {s['space']}, DECAY {s['decay']:.2f}, TONE {s['tone']:.2f}, SIZE {s['size']:.2f}, "
                     f"WEAR {s['era']:.2f}, BLEND {s['mix']:.2f}; buttons {auto['buttons'] if auto else 'none'}; moment {t_ev:.1f} s)")
        if parts is None:
            parts = strongest(out[(card, "T_today")][0], t_ev)
        lines.append("  lines measured: " + ", ".join(f"{p:.0f} Hz" for p in parts))
        shas = {}
        ck_today = None
        for tag, env in VERS:
            y, hook = out[(card, tag)]
            want = env.get("IV_UNFREEZE_MOTION")
            if (want is None) != (hook == "(no hook line)") or (want and f"IV_UNFREEZE_MOTION={want} " not in hook):
                bad.append(f"{card}/{tag}: the hook line doesn't match ({hook})")
            h = sha(y)
            if tag in same_ok:
                if h != shas.get("T_today"):
                    bad.append(f"{card}/{tag}: expected to equal today, differs")
            elif h in shas.values():
                bad.append(f"{card}/{tag}: the same samples as another version")
            shas[tag] = h
            st, pu = wobble(y, t_ev, parts)
            x = clips[(card, tag)] * G
            x[:fade] *= np.linspace(0, 1, fade)[:, None]
            x[-fade:] *= np.linspace(1, 0, fade)[:, None]
            ck, ct = clicks(x, PRE - 0.5, PRE + 1.5)
            if ck_today is None:
                ck_today = ck
            if ck > ck_today + 3.0:
                bad.append(f"{card}/{tag}: a click {ck:.1f} dB at {ct:.2f} s (today {ck_today:.1f})")
            pk = 20 * np.log10(np.abs(x).max() + 1e-30)
            if pk > -0.1:
                bad.append(f"{card}/{tag}: peak {pk:.2f} dBFS")
            sf.write(f"{PAGE}/{card}_{tag}.wav", x, SR, subtype="PCM_24")
            lines.append(f"  {tag:23s} match {gains[(card, tag)]:+5.2f} dB  wobble " + " ".join(f"{v:4.1f}" for v in st)
                         + "  purity " + " ".join(f"{v:3.0f}" for v in pu)
                         + f"  click {ck:5.1f} at {ct - PRE:+.2f} s  peak {pk:5.1f}  sha1 {h}  [{hook.replace('iv_render: ', '')}]"
                         + ("  (= today, as expected)" if tag in same_ok else ""))
        lines.append("")
        print("\n".join(lines[-(len(VERS) + 3):]), flush=True)
    lines.append("renderer: " + R)
    lines.append("problems: " + ("none" if not bad else "; ".join(bad)))
    open(f"{PAGE}/_verify.txt", "w").write("\n".join(lines) + "\n")
    shutil.copy(os.path.join(HERE, "paint_smooth_README.txt"), PAGE + "/README.txt")
    subprocess.run([sys.executable, os.path.join(REPO_, "tools/review/make_review.py"), PAGE, "--title",
                    "Letting go of a frozen pad", "--no-level-match"], check=True)
    print(f"gain {gain:+.1f} dB (top matched peak {top:+.2f})")
    print("problems:", bad or "none")
    print("Wrote", PAGE)


if __name__ == "__main__":
    main()
