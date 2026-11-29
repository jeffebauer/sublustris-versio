"""renders/hall_front: HALL's onset (bloom or speak at once) and the width of its first moment (a pick page,
proto/hall-front; docs/research/hall-front-2026-11-29.md). The Renderer's IV_HALL_FRONT hook
("tapLow,fracScale,direct,lowsHz[,spreadLms,spreadRms]", Engine::setHallFrontPrototype; desktop only).

  A_today           as built (v1.0.83).                                                   no hook
  B_taps_sooner     the early taps all equal (no "louder the later"), in the lines' first half.   1,0.5,0,0
  C_speaks_sooner   B + the input straight to the output, each side the other side's, gain 2.     1,0.5,2,0
  D_up_front        B + the same at gain 4.                                                       1,0.5,4,0
  E_up_front_wide   B + the input, from a short ring of it, 4.3 ms (L) / 11.9 ms (R) ago, gain 4.  1,0.5,4,0,4.3,11.9
  F_sooner_wide     B + the same at gain 2.                                                       1,0.5,2,0,4.3,11.9

Usage: <main checkout>/.venv/bin/python tools/pages/hall_front.py
  IV_RENDER: this worktree's build-hf/iv_render. -> renders/hall_front in the main checkout (IV_PAGE to move it).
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
R = os.environ.get("IV_RENDER", REPO_ + "/build-hf/iv_render")
PAGE = os.environ.get("IV_PAGE", MAIN + "/renders/hall_front")
MAT = MAIN + "/renders/_material"
SR = 48000
VERS = [("A_today", None),
        ("B_taps_sooner", "1,0.5,0,0"),
        ("C_speaks_sooner", "1,0.5,2,0"),
        ("D_up_front", "1,0.5,4,0"),
        ("E_up_front_wide", "1,0.5,4,0,4.3,11.9"),
        ("F_sooner_wide", "1,0.5,2,0,4.3,11.9")]
BASE = dict(space="HALL", attack="NATURAL", tone=0.5, era=0.0, drift=0.5, time=0.2, size=0.5)
# card, material, seconds played, seconds of tail, settings, what it is (plain words)
CARDS = [("01_pad_medium", "pad", 16, 6, dict(decay=0.5, mix=0.5),
          "A stereo pad, a medium hall (DECAY noon), BLEND noon"),
         ("02_piano_medium", "piano", 16, 6, dict(decay=0.5, mix=0.5),
          "Piano, the same medium hall, BLEND noon"),
         ("03_drums_short", "drums", 14, 4, dict(decay=0.3, size=0.3, mix=0.5),
          "Drums in a short, smaller hall (DECAY 10 o'clock, SIZE 10 o'clock), BLEND noon: where the hit meets the room"),
         ("04_lead_long_wet", "lead", 16, 8, dict(decay=0.75, mix=1.0),
          "A mono lead in a long hall (DECAY 2 o'clock), fully wet: the width of the first moment on a centred sound"),
         ("05_plucked_line", "skank", 14, 5, dict(decay=0.5, mix=0.6),
          "A plucked guitar line, medium hall, BLEND 1 o'clock"),
         ("06_pad_endless_wet", "pad", 14, 8, dict(decay=1.0, mix=1.0),
          "The pad into endless HALL, fully wet"),
         ("07_lead_motion9", "lead", 16, 6, dict(decay=0.6, drift=0.2, mix=0.5),
          "The lead at your usual MOTION (9 o'clock: the tape's slow wobble), DECAY 1 o'clock, BLEND noon"),
         ("08_stabs_big_wet", "stabs", 14, 5, dict(decay=0.4, size=0.85, mix=1.0),
          "Stabs in a big hall (SIZE 4 o'clock), short-ish DECAY, fully wet: the biggest gap before today's bloom")]


# BS.1770 and the 1 ms tick count, as tools/pages/headroom.py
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
    key, src, sets, hook = job
    env = {k: v for k, v in os.environ.items() if not k.startswith("IV_")}
    if hook:
        env["IV_HALL_FRONT"] = hook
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
    hl = [l.replace("iv_render: ", "") for l in p.stderr.splitlines() if "IV_HALL_FRONT" in l]
    return key, (y, hl)


def stimulus(mat, secs, tail):
    out = f"{PAGE}/_stim/{mat}_{secs}_{tail}.wav"
    if not os.path.exists(out):
        x, _ = sf.read(f"{MAT}/{mat}.wav", always_2d=True)
        if x.shape[1] == 1:
            x = np.repeat(x, 2, axis=1)
        sf.write(out, np.concatenate([x[: secs * SR], np.zeros((tail * SR, 2))]), SR, subtype="FLOAT")
    return out


def width(y):
    L, Rr = y[:, 0], y[:, 1]
    c = float(np.dot(L, Rr) / np.sqrt(np.dot(L, L) * np.dot(Rr, Rr) + 1e-30))
    m = 0.5 * (L + Rr)
    mono = float(10 * np.log10((m @ m) / (0.5 * (L @ L + Rr @ Rr)) + 1e-30))
    return c, mono


if __name__ == "__main__":
    if os.path.isdir(PAGE):
        shutil.rmtree(PAGE)
    os.makedirs(PAGE + "/_stim")
    jobs, desc = [], {}
    for card, mat, secs, tail, sets, _ in CARDS:
        path = stimulus(mat, secs, tail)
        s = dict(BASE, **sets)
        desc[card] = s
        jobs += [((card, tag), path, s, hook) for tag, hook in VERS]
        # the wet alone too, for the width numbers (the dry's own width would hide the reverb's)
        jobs += [((card, tag, "wet"), path, dict(s, mix=1.0), hook) for tag, hook in VERS] if s["mix"] < 1.0 else []
    with ThreadPoolExecutor(8) as pool:
        out = dict(pool.map(render, jobs))
    shutil.rmtree(PAGE + "/_stim")
    top = max(20 * np.log10(np.max(np.abs(y))) for k, (y, _) in out.items() if len(k) == 2)
    gain = min(0.0, np.floor((-0.5 - top) * 2) / 2)
    g = 10 ** (gain / 20)
    lines = ["renders/hall_front: verification. Every file is written with the same gain, "
             f"{gain:+.1f} dB (the loudest raw peak on the page was {top:+.2f} dBFS); the page level-matches on top.",
             "Per render (raw, before the gain): the hook line the Renderer printed (none for A); sha1; the integrated loudness",
             "(LUFS, BS.1770, gated) and its difference from A; the peak (dBFS); 1 ms tick frames (> 3 kHz, > 10 dB over a 41 ms",
             "median); and the wet's (BLEND full) L/R correlation and mono fold-down (dB).", ""]
    bad, notes = [], {}
    for card, mat, secs, tail, _s, what in CARDS:
        s = desc[card]
        lines.append(f"{card}  ({mat}, {s['space']}, DECAY {s['decay']:.2f}, SIZE {s['size']:.2f}, MOTION {s['drift']:.2f}, "
                     f"DEPTH {s['time']:.2f}, BLEND {s['mix']:.2f})")
        shas, nl, la = {}, [], None
        for tag, hook in VERS:
            y, hl = out[(card, tag)]
            wy = out[(card, tag, "wet")][0] if (card, tag, "wet") in out else y
            if hook is None and hl:
                bad.append(f"{card}/{tag}: a hook line on A ({hl})")
            if hook is not None and not any(f"IV_HALL_FRONT={hook} " in h for h in hl):
                bad.append(f"{card}/{tag}: the hook line doesn't match ({hl})")
            h = sha(y)
            if h in shas:
                bad.append(f"{card}/{tag}: the same render as {shas[h]}")
            shas[h] = tag
            if not np.isfinite(y).all():
                bad.append(f"{card}/{tag}: non-finite samples")
            L = lufs(y)
            la = L if la is None else la
            pk = 20 * np.log10(np.max(np.abs(y)) + 1e-30)
            tk = ticks(y)
            c, mono = width(wy[int(0.5 * SR):])
            x = y * g
            if 20 * np.log10(np.max(np.abs(x)) + 1e-30) > -0.1:
                bad.append(f"{card}/{tag}: over -0.1 dBFS after the gain")
            sf.write(f"{PAGE}/{card}_{tag}.wav", x, SR, subtype="PCM_24")
            lines.append(f"  {tag:17s} LUFS {L:6.1f} ({L - la:+5.2f})  peak {pk:6.1f}  ticks {tk:3d}  wet corr {c:+.2f} mono {mono:+.1f}  "
                         f"sha1 {h}  [{' / '.join(hl) or 'no hook'}]")
            nl.append(f"{tag.split('_')[0]}: {L - la:+.1f} LU, correlation {c:+.2f}, mono {mono:+.1f} dB, peak {pk:.1f} dBFS")
        notes[card] = (what, nl)
        lines.append("")
        print("\n".join(lines[-(len(VERS) + 2):]), flush=True)
    lines.append("renderer: " + R)
    lines.append("problems: " + ("none" if not bad else "; ".join(bad)))
    open(f"{PAGE}/_verify.txt", "w").write("\n".join(lines) + "\n")
    readme = open(os.path.join(HERE, "hall_front_README.txt")).read()
    cards = [f"{i + 1}  {notes[c[0]][0]}.\n   " + "\n   ".join(notes[c[0]][1]) for i, c in enumerate(CARDS)]
    open(PAGE + "/README.txt", "w").write(readme.replace("{CARDS}", "\n\n".join(cards)))
    subprocess.run([sys.executable, os.path.join(REPO_, "tools/review/make_review.py"), PAGE, "--title",
                    "HALL: bloom or speak at once"], check=True)
    print(f"gain {gain:+.1f} dB (top raw peak {top:+.2f})")
    print("problems:", bad or "none")
    print("Wrote", PAGE)
