"""renders/diffuse2: DIFFUSE v2, both ends pushed harder (a pick page, proto/diffuse).

The owner on renders/diffuse: "Even with diffusion at 0, the change isn't very obvious." v2 (IV_DIFFUSE_V=2;
docs/research/diffuse-2026-12-02.md, "Version 2"):
  below noon  Moorer's seven-tap early echoes (x2: 40-160 ms) fade in towards 0, into the tank and heard in the wet; the
              loop's diffusion falls to a tenth of today's; MOTION's tank modulation to half
  noon        today's diffusion exactly (the extra chain bypassed; only the cold base differs from A)
  above noon  v1's short chain then a cloud chain (Schroeder's series allpasses, 26-8 ms at 0.65) mixed in (Clouds'
              diffuser), so a hit's attack blooms over ~100 ms

  A_today        as shipped                                   (no hooks)
  B_v2_0 .. F_v2_100   cold, v2 DIFFUSE 0 / 0.25 / 0.5 / 0.75 / 1    IV_COLD=1 IV_DIFFUSE=d IV_DIFFUSE_V=2
  G_v1_0, H_v1_100     cold, v1 DIFFUSE 0 and 1 (the first page's)   IV_COLD=1 IV_DIFFUSE=d IV_DIFFUSE_V=1

Cards: the click+snare in PLATE and HALL and the drums in CANYON (tools/pages/diffuse.py's), then six of the site's demos
with their own settings and automation (tools/pages/diffuse_site.py's way: rendered wet, mixed at the clip's BLEND).
Level-matched: each render to its card's median loudness, one page gain (peak -1 dBFS). _verify.txt: the renderer's
confirmation of every hook, the lone-click measures per SPACE, and the worst 1 ms click frame per card and version.

Usage: <main checkout>/.venv/bin/python tools/pages/diffuse2.py <site demo sources dir>
       (IV_RENDER: this worktree's build-diffuse/iv_render) -> renders/diffuse2 in the main checkout (IV_PAGE to move it).
"""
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
sys.path.insert(0, HERE)
from shimmer_level import lufs  # noqa: E402
import diffuse as d1  # noqa: E402  (click_snare, load, density, clicks, sha, dbg, COMMON)

REPO_ = os.path.abspath(os.path.join(HERE, "../.."))
MAIN = REPO_.split("/.claude/worktrees/")[0]
sys.path.insert(0, os.path.join(REPO_, "docs/minisite/tools/demos"))
import render as demos  # noqa: E402

R = os.environ.get("IV_RENDER", REPO_ + "/build-diffuse/iv_render")
PAGE = os.environ.get("IV_PAGE", MAIN + "/renders/diffuse2")
d1.MAT = MAIN + "/renders/_material"
SR = 48000
PEAK_CEILING_DB = -1.0
FADE_S = 1.5
SITE = ("03", "02", "05", "06", "10", "01")


def cold(d, v):
    return {"IV_COLD": "1", "IV_DIFFUSE": str(d), "IV_DIFFUSE_V": str(v)}


VERS = ([("A_today", {})]
        + [(f"{l}_v2_{int(d * 100)}", cold(d, 2)) for l, d in zip("BCDEF", (0.0, 0.25, 0.5, 0.75, 1.0))]
        + [("G_v1_0", cold(0.0, 1)), ("H_v1_100", cold(1.0, 1))])


def render(job):
    key, inp, env_extra, sets, auto = job
    env = {k: v for k, v in os.environ.items() if not k.startswith("IV_")}
    env.update(env_extra)
    fd, out = tempfile.mkstemp(suffix=".wav", dir=PAGE)
    os.close(fd)
    args = [R, inp, out]
    for s in sets:
        args += ["--set", s]
    if auto:
        args += ["--auto", auto]
    p = subprocess.run(args, env=env, capture_output=True, text=True)
    if p.returncode != 0:
        sys.exit("render failed: {}\n{}".format(" ".join(args), p.stderr))
    # the renderer confirms each hook and its value: a mislabelled version can't pass
    for k, v in env_extra.items():
        want = {"IV_DIFFUSE": f"IV_DIFFUSE {float(v):.3f}", "IV_DIFFUSE_V": f"IV_DIFFUSE_V {v}", "IV_COLD": f"IV_COLD {v}"}[k]
        if want not in p.stderr:
            sys.exit(f"{key}: {k}={v} not confirmed by the renderer:\n{p.stderr}")
    y = sf.read(out, always_2d=True, dtype="float32")[0].astype(np.float64)
    os.unlink(out)
    return key, (y, p.stderr.strip().replace("\n", " | "))


def echo_times(y, t0):
    """The early echoes a lone click makes: 1 ms-frame peaks within 14 dB of the loudest in the first 250 ms after the
    wet's first arrival, merged within 3 ms (ms from the first arrival)."""
    a = np.abs(y).max(axis=1)
    first = int(np.argmax(a > a.max() * 0.01))
    x = a[first:first + int(0.25 * SR)]
    fr = x[:len(x) // 48 * 48].reshape(-1, 48).max(axis=1)
    thr = fr.max() * 10 ** (-14 / 20)
    pk = [i for i in range(1, len(fr) - 1) if fr[i] > thr and fr[i] >= fr[i - 1] and fr[i] >= fr[i + 1]]
    m = []
    for i in pk:
        if not m or i - m[-1] > 3:
            m.append(i)
    return first / SR - t0, m[:8]


def attack_peak(y, t0):
    """The 5 ms-RMS envelope's peak time after the click (s): a blooming attack peaks later."""
    e = (y ** 2).sum(axis=1)
    w = int(0.005 * SR)
    env = np.convolve(e, np.ones(w) / w, "same")[int(t0 * SR):int((t0 + 0.4) * SR)]
    return env.argmax() / SR


if __name__ == "__main__":
    src = sys.argv[1]
    if os.path.isdir(PAGE):
        shutil.rmtree(PAGE)
    os.makedirs(PAGE + "/_stim")
    jobs, cards = [], []
    # the synthetic cards (tools/pages/diffuse.py's)
    cs = d1.click_snare()
    drums = d1.load("drums", 0.0, 9.0, 5.0)
    for card, space, decay, mix, y, note in (
            ("01_click_snare_plate", "PLATE", 0.55, 1.0, cs, "a lone click, then snare hits"),
            ("02_click_snare_hall", "HALL", 0.55, 1.0, cs, "a lone click, then snare hits"),
            ("03_drums_canyon", "CANYON", 0.55, 1.0, drums, "a drum loop")):
        path = f"{PAGE}/_stim/{card}.wav"
        sf.write(path, y, SR, subtype="FLOAT")
        sets = d1.COMMON + [f"space={space}", f"decay={decay}", f"mix={mix}"]
        cards.append((card, f"{space}, DECAY {decay}, full wet; {note}", None, None, None))
        jobs += [((card, tag), path, env, sets, None) for tag, env in VERS]
    # the site's demos (tools/pages/diffuse_site.py's)
    for k, cid in enumerate(SITE):
        c = demos.CLIPS[cid]
        card = f"{k + 4:02d}_site{cid}_{c['slug'].replace('-', '_')}"
        sets = [f"{kk}={demos.value(kk, v)}" for kk, v in c["set"].items()] + ["mix=1"]
        auto = None
        if c["auto"]:
            auto = f"{PAGE}/_stim/{cid}.json"
            open(auto, "w").write(json.dumps(c["auto"]))
        inp = f"{src}/{cid}_send.wav" if c.get("send") else f"{src}/{cid}.wav"
        dry = sf.read(f"{src}/{cid}.wav", always_2d=True, dtype="float64")[0]
        cards.append((card, f"site demo {cid}: {c['title']}; SPACE {c['set']['space']}, ONSET {c['set']['attack']}, BLEND {c['blend']}",
                      c, dry, cid))
        jobs += [((card, tag), inp, env, sets, auto) for tag, env in VERS]
    # a lone click per SPACE, full wet, no predelay, for the measures
    imp = np.zeros((int(3 * SR), 2))
    imp[int(0.2 * SR)] = 0.5
    sf.write(f"{PAGE}/_stim/_impulse.wav", imp, SR, subtype="FLOAT")
    for space in ("PLATE", "HALL", "CANYON"):
        sets = d1.COMMON + [f"space={space}", "decay=0.6", "mix=1", "time=0"]
        jobs += [(("_imp_" + space, tag), f"{PAGE}/_stim/_impulse.wav", env, sets, None) for tag, env in VERS]
    with ThreadPoolExecutor(7) as pool:
        res = dict(pool.map(render, jobs))
    shutil.rmtree(PAGE + "/_stim")
    out = {k: v[0] for k, v in res.items()}

    fade = np.linspace(1, 0, int(FADE_S * SR))[:, None] ** 2
    for card, _, c, dry, _ in cards:
        if c is None:
            continue
        b = demos.c2v(c["blend"])
        n = int(c["dur"] * SR)
        for tag, _ in VERS:
            w = out[(card, tag)]
            m = min(n, len(w), len(dry))
            y = dry[:m] * np.cos(b * np.pi / 2) + w[:m] * np.sin(b * np.pi / 2)
            y[-len(fade):] *= fade
            out[(card, tag)] = y

    names = [c[0] for c in cards]
    raw = {(c, t): lufs(out[(c, t)]) for c in names for t, _ in VERS}
    gains = {}
    for card in names:
        med = float(np.median([raw[(card, t)] for t, _ in VERS]))
        for t, _ in VERS:
            gains[(card, t)] = med - raw[(card, t)]
    top = max(20 * np.log10(np.max(np.abs(out[k])) + 1e-30) + g for k, g in gains.items())
    page_gain = np.floor((PEAK_CEILING_DB - top) * 2) / 2

    lines = ["renders/diffuse2: verification (proto/diffuse, DIFFUSE v2; docs/research/diffuse-2026-12-02.md).",
             f"Level matching: each render to its card's median loudness, then {page_gain:+.1f} dB for the page "
             f"(the loudest matched peak was {top:+.2f} dBFS).", "",
             "The renderer's confirmation per version (stderr of the lone-click render in PLATE):"]
    for tag, _ in VERS:
        lines.append(f"  {tag:10s} {res[('_imp_PLATE', tag)][1] or '(no hooks)'}")
    lines += ["", "A lone click (DECAY 0.6, SIZE noon, full wet, no DEPTH predelay). From the wet's first arrival: NED = normalised",
              "echo density over the first 100 ms (Abel & Huang: 1 as dense as noise), kurt = kurtosis (3 = noise, spiky >> 3),",
              "echoes = the 1 ms peaks within 14 dB of the loudest in the first 250 ms (ms after the first arrival),",
              "attack = when the 5 ms envelope peaks after the click (a blooming attack peaks later).", ""]
    bad = []
    for space in ("PLATE", "HALL", "CANYON"):
        lines.append(f"  {space}")
        for tag, _ in VERS:
            yi = out[("_imp_" + space, tag)]
            ned, k, _ = d1.density(yi, 0.2)
            arr, pk = echo_times(yi, 0.2)
            lines.append(f"    {tag:10s} first arrival {arr * 1000:5.1f} ms  NED {ned:4.2f}  kurt {k:7.1f}"
                         f"  attack {attack_peak(yi, 0.2) * 1000:4.0f} ms  echoes {pk}")
    lines += ["", "Per card and version: sha1 of the raw samples; loudness before matching and the gain; the worst 1 ms click",
              "frame after the page gain (> 3 kHz, dB over its neighbours, time); the peak after the gains. A click frame in the",
              "first second of 01 / 02 at low DIFFUSE is the lone click's own undiffused echo (by design), not a glitch.", ""]
    for card, desc, *_ in cards:
        lines.append(f"{card}  ({desc})")
        ca, shas = None, set()
        for tag, _ in VERS:
            y = out[(card, tag)]
            s = d1.sha(y)
            if s in shas:
                bad.append(f"{card}/{tag}: identical to another version")
            shas.add(s)
            x = y * d1.dbg(gains[(card, tag)] + page_gain)
            pk = 20 * np.log10(np.max(np.abs(x)) + 1e-30)
            if pk > -0.1:
                bad.append(f"{card}/{tag}: peak {pk:.2f} dBFS")
            ck, ct, _ = d1.clicks(x)
            if ca is None:
                ca = ck
            elif ck > max(ca + 6.0, 12.0) and not ("click_snare" in card and ct < 1.0):
                bad.append(f"{card}/{tag}: click frame {ck:.1f} dB at {ct:.2f} s (A {ca:.1f})")
            sf.write(f"{PAGE}/{card}_{tag}.wav", x, SR, subtype="PCM_24")
            lines.append(f"  {tag:10s} sha1 {s}  {raw[(card, tag)]:6.1f} LUFS  gain {gains[(card, tag)]:+5.1f} dB"
                         f"  click {ck:5.1f} at {ct:5.2f} s  peak {pk:5.1f}")
        lines.append("")
        print("\n".join(lines[-(len(VERS) + 2):]), flush=True)
    lines.append("renderer: " + R)
    lines.append("problems: " + ("none" if not bad else "; ".join(bad)))
    open(f"{PAGE}/_verify.txt", "w").write("\n".join(lines) + "\n")
    shutil.copy(os.path.join(HERE, "diffuse2_README.txt"), PAGE + "/README.txt")
    subprocess.run([sys.executable, os.path.join(REPO_, "tools/review/make_review.py"), PAGE, "--title",
                    "DIFFUSE v2: both ends pushed", "--level-match"], check=True)
    print("problems:", bad or "none")
    print("Wrote", PAGE)
