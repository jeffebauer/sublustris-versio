"""renders/paint_smooth's safety checks: each version (tools/pages/paint_smooth.py VERS) against today.

1. Endless holds, 5 minutes: PLATE / HALL / CANYON at DECAY 1, pink noise for 20 s at -12 dBFS RMS (the owner's level)
   and -6 (6 dB hotter), then held to 300 s. RMS in 10 s windows at 30 / 100 / 200 / 290 s.
2. Freezes, 5 minutes: the same SPACEs at DECAY 0.75 on the pad (RMS -12 and -6 dBFS) playing throughout: freeze at 8 s,
   a paint 20-24 s (what's played goes into the pad), held to 290 s, let go at 290 s (the pad still playing, so B's
   movement comes back), to 300 s. Windows at 30 / 100 / 200 / 280 s (frozen) and 292 s (let go).
3. A freeze let go with nothing playing (the page's case), DECAY 0.75 and 1, each SPACE at -6: freeze 4 s, let go 60 s,
   to 120 s; windows 50 / 62 / 80 / 110 s; and the worst 1 ms click frame (> 3 kHz, over its 2-4 ms neighbours) from
   0.5 s before the release to 1.5 s after.
Fails: a version more than 0.5 dB over today in any window; a held tail or a frozen pad growing more than 1 dB over its
first window; a release click more than 3 dB over today's.

Usage: <main>/.venv/bin/python tools/pages/paint_smooth_checks.py   (IV_RENDER: this worktree's build-hunt/iv_render)
"""
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from paint_smooth import BASE, MAIN, R, SR, VERS, clicks  # noqa: E402

TMP = os.environ.get("IV_TMP", tempfile.gettempdir())
SPACES = ("PLATE", "HALL", "CANYON")


def pink(n, rms_db, seed):
    rng = np.random.default_rng(seed)
    w = np.fft.irfft(np.fft.rfft(rng.standard_normal(n)) / np.sqrt(np.maximum(np.fft.rfftfreq(n, 1 / SR), 20)), n)
    return w * 10 ** (rms_db / 20) / np.sqrt(np.mean(w ** 2))


def stims():
    out = {}
    for lvl in (-12, -6):
        p = os.path.join(TMP, f"psc_pink{lvl}.wav")
        if not os.path.exists(p):
            x = np.stack([pink(20 * SR, lvl, 3), pink(20 * SR, lvl, 4)], 1)
            sf.write(p, np.pad(x, ((0, 280 * SR), (0, 0))), SR, subtype="FLOAT")
        out[("pink", lvl)] = p
        p = os.path.join(TMP, f"psc_pad{lvl}.wav")
        if not os.path.exists(p):
            pad, _ = sf.read(MAIN + "/renders/_material/pad.wav", always_2d=True)
            pad = pad[: 18 * SR]
            n = int(300 * SR)
            x = np.tile(pad, (n // len(pad) + 1, 1))[:n]
            x *= 10 ** (lvl / 20) / np.sqrt(np.mean(x ** 2))
            sf.write(p, x, SR, subtype="FLOAT")
        out[("pad", lvl)] = p
    p = os.path.join(TMP, "psc_chord.wav")
    if not os.path.exists(p):
        c, _ = sf.read(MAIN + "/renders/_material/ff_chord.wav", always_2d=True)
        c = c * 10 ** ((-6 - 20 * np.log10(np.abs(c).max())) / 20)
        sf.write(p, np.pad(c, ((0, 120 * SR - len(c)), (0, 0))), SR, subtype="FLOAT")
    out["chord"] = p
    return out


def run(job):
    key, src, sets, auto, env_extra, wins, click_at = job
    env = {k: v for k, v in os.environ.items() if not k.startswith("IV_")}
    env.update(env_extra)
    fd, out = tempfile.mkstemp(suffix=".wav", dir=TMP)
    os.close(fd)
    a = [R, src, out] + sum([["--set", f"{k}={v}"] for k, v in {**BASE, **sets}.items()], [])
    if auto:
        fa = out + ".json"
        json.dump(auto, open(fa, "w"))
        a += ["--auto", fa]
    p = subprocess.run(a, capture_output=True, text=True, env=env)
    y, _ = sf.read(out, always_2d=True, dtype="float32")
    os.unlink(out)
    if auto:
        os.unlink(fa)
    if p.returncode != 0:
        sys.exit(p.stderr)
    hook = "IV_UNFREEZE_MOTION" in p.stderr
    w = [10 * np.log10(np.mean(y[int(s * SR): int((s + 10) * SR)].astype(np.float64) ** 2) + 1e-20) for s in wins]
    pk = 20 * np.log10(np.abs(y).max() + 1e-30)
    ck = clicks(y[int((click_at - 1) * SR): int((click_at + 2) * SR)].astype(np.float64), 0.5, 2.5)[0] if click_at else None
    return key, (w, pk, ck, hook)


def main():
    S = stims()
    jobs = []
    for lvl in (-12, -6):
        for sp in SPACES:
            for tag, v in VERS:
                jobs.append((("hold", lvl, sp, tag), S[("pink", lvl)], dict(space=sp, decay=1.0), None, v,
                             (30, 100, 200, 290), None))
                jobs.append((("freeze", lvl, sp, tag), S[("pad", lvl)], dict(space=sp, decay=0.75),
                             {"buttons": [[8.0, 8.1], [20.0, 24.0], [289.9, 290.0]]}, v, (30, 100, 200, 280, 291), 290.0))
    for d in (0.75, 1.0):
        for sp in SPACES:
            for tag, v in VERS:
                jobs.append((("letgo", d, sp, tag), S["chord"], dict(space=sp, decay=d),
                             {"buttons": [[4.0, 4.1], [59.9, 60.0]]}, v, (50, 62, 80, 110), 60.0))
    with ThreadPoolExecutor(int(os.environ.get("IV_JOBS", "6"))) as pool:
        res = dict(pool.map(run, jobs))
    fails, lines = [], []
    heads = {"hold": "1. Endless holds (DECAY 1, pink 20 s, held to 300 s): dB at 30 / 100 / 200 / 290 s",
             "freeze": "2. Freezes (pad throughout, DECAY 0.75; freeze 8 s, paint 20-24 s, let go 290 s): dB at 30 / 100 / 200 / 280 / 291 s",
             "letgo": "3. Let go with nothing playing (freeze 4 s, let go 60 s): dB at 50 / 62 / 80 / 110 s"}
    for kind in ("hold", "freeze", "letgo"):
        lines.append(heads[kind])
        for k, (w, pk, ck, hook) in res.items():
            if k[0] != kind:
                continue
            tw, _, tck, _ = res[(k[0], k[1], k[2], VERS[0][0])]
            over = max(a - b for a, b in zip(w, tw))
            held = w[:4] if kind == "freeze" else w
            grow = max(held[1:]) - held[0]
            want_hook = dict(VERS)[k[3]] != {}
            bad = over > 0.5 or grow > 1.0 or (ck is not None and ck > tck + 3.0) or hook != want_hook
            if bad:
                fails.append(str(k))
            lines.append(f"  {str(k[1]):5s} {k[2]:6s} {k[3]:23s} " + " ".join(f"{x:6.1f}" for x in w)
                         + f"  over today {over:+.2f}  growth {grow:+.2f}  peak {pk:+5.1f}"
                         + (f"  release click {ck:5.1f} (today {tck:5.1f})" if ck is not None else "")
                         + ("" if hook == want_hook else "  HOOK?") + ("  FAIL" if bad else ""))
    lines.append("checks: " + ("pass" if not fails else f"{len(fails)} failure(s): " + "; ".join(fails)))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
