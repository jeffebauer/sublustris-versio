"""renders/diffuse_demos: the DIFFUSE prototype on the site's nine demos (a pick page, proto/diffuse).

The same versions as renders/diffuse (tools/pages/diffuse.py: A today, B-F cold DIFFUSE 0 / 0.25 / 0.5 / 0.75 / 1), played
on the site's demo clips with each clip's own settings and knob automation, taken from
docs/minisite/tools/demos/render.py's CLIPS (the site's picks, e.g. 10's variant b). The dry sources are
build_sources.py's, built in the site's two runs (`01 03 06 07 08 10 09`, then `02 05`) so the playing is the site's.

Each version is rendered fully wet (clip 03: from its send) and mixed with the dry at the clip's own BLEND with the
module's equal-power law, as the site's fader starts; the last 1.5 s fade out. The cold versions hold WEAR at 0, so
clips 07 and 10 (WEAR swept) and 03 / 08 (WEAR a little up) lose their wear there: that is what a cold firmware is.

Level-matched like renders/diffuse: each render to its card's median loudness, then one page gain (peak -1 dBFS).

Usage: <main checkout>/.venv/bin/python tools/pages/diffuse_site.py <sources dir>
       (IV_RENDER: this worktree's build-diffuse/iv_render) -> renders/diffuse_demos in the main checkout (IV_PAGE).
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
from shimmer_level import lufs
from diffuse import VERS, sha, clicks, dbg

REPO_ = os.path.abspath(os.path.join(HERE, "../.."))
MAIN = REPO_.split("/.claude/worktrees/")[0]
sys.path.insert(0, os.path.join(REPO_, "docs/minisite/tools/demos"))
import render as demos  # noqa: E402  (CLIPS, ORDER, c2v, value)

R = os.environ.get("IV_RENDER", REPO_ + "/build-diffuse/iv_render")
PAGE = os.environ.get("IV_PAGE", MAIN + "/renders/diffuse_demos")
SR = 48000
PEAK_CEILING_DB = -1.0
FADE_S = 1.5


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
    for k, v in env_extra.items():  # the renderer confirms the hooks it applied
        if f"{k} " not in p.stderr:
            sys.exit(f"{key}: {k}={v} not confirmed by the renderer:\n{p.stderr}")
    y = sf.read(out, always_2d=True, dtype="float32")[0].astype(np.float64)
    os.unlink(out)
    return key, y


if __name__ == "__main__":
    src = sys.argv[1]
    if os.path.isdir(PAGE):
        shutil.rmtree(PAGE)
    os.makedirs(PAGE + "/_auto")
    jobs, cards = [], []
    for cid in demos.ORDER:
        c = demos.CLIPS[cid]
        card = f"{cid}_{c['slug'].replace('-', '_')}"
        sets = [f"{k}={demos.value(k, v)}" for k, v in c["set"].items()] + ["mix=1"]
        auto = None
        if c["auto"]:
            auto = f"{PAGE}/_auto/{cid}.json"
            open(auto, "w").write(json.dumps(c["auto"]))
        inp = f"{src}/{cid}_send.wav" if c.get("send") else f"{src}/{cid}.wav"
        dry = sf.read(f"{src}/{cid}.wav", always_2d=True, dtype="float64")[0]
        cards.append((cid, card, c, dry))
        jobs += [((card, tag), inp, env, sets, auto) for tag, env in VERS]
    with ThreadPoolExecutor(7) as pool:
        wet = dict(pool.map(render, jobs))

    out = {}
    fade = np.linspace(1, 0, int(FADE_S * SR))[:, None] ** 2
    for cid, card, c, dry in cards:
        b = demos.c2v(c["blend"])
        n = int(c["dur"] * SR)
        for tag, _ in VERS:
            w = wet[(card, tag)]
            m = min(n, len(w), len(dry))
            y = dry[:m] * np.cos(b * np.pi / 2) + w[:m] * np.sin(b * np.pi / 2)
            y[-len(fade):] *= fade
            out[(card, tag)] = y

    raw = {k: lufs(v) for k, v in out.items()}
    gains = {}
    for _, card, *_ in cards:
        med = float(np.median([raw[(card, t)] for t, _ in VERS]))
        for t, _ in VERS:
            gains[(card, t)] = med - raw[(card, t)]
    top = max(20 * np.log10(np.max(np.abs(out[k])) + 1e-30) + g for k, g in gains.items())
    page_gain = np.floor((PEAK_CEILING_DB - top) * 2) / 2

    lines = ["renders/diffuse_demos: verification (proto/diffuse; the site's demos, docs/minisite/tools/demos/render.py).",
             f"Level matching: each render to its card's median loudness, then {page_gain:+.1f} dB for the page "
             f"(the loudest matched peak was {top:+.2f} dBFS).",
             "Per card and version: sha1, loudness before matching, the gain, the worst 1 ms click frame (> 3 kHz, dB over its",
             "neighbours, time), the peak after the gains.", ""]
    bad = []
    for cid, card, c, _ in cards:
        lines.append(f"{card}  ({c['title']}; SPACE {c['set']['space']}, ONSET {c['set']['attack']}, BLEND {c['blend']})")
        ca, shas = None, set()
        for tag, _ in VERS:
            y = out[(card, tag)]
            s = sha(y)
            if s in shas:
                bad.append(f"{card}/{tag}: identical to another version")
            shas.add(s)
            x = y * dbg(gains[(card, tag)] + page_gain)
            pk = 20 * np.log10(np.max(np.abs(x)) + 1e-30)
            if pk > -0.1:
                bad.append(f"{card}/{tag}: peak {pk:.2f} dBFS")
            ck, ct, _ = clicks(x)
            if ca is None:
                ca = ck
            elif ck > max(ca + 6.0, 12.0):
                bad.append(f"{card}/{tag}: click frame {ck:.1f} dB at {ct:.2f} s (A {ca:.1f})")
            sf.write(f"{PAGE}/{card}_{tag}.wav", x, SR, subtype="PCM_24")
            lines.append(f"  {tag:14s} sha1 {s}  {raw[(card, tag)]:6.1f} LUFS  gain {gains[(card, tag)]:+5.1f} dB"
                         f"  click {ck:5.1f} at {ct:5.2f} s  peak {pk:5.1f}")
        lines.append("")
        print("\n".join(lines[-(len(VERS) + 2):]), flush=True)
    shutil.rmtree(PAGE + "/_auto")
    lines.append("renderer: " + R)
    lines.append("problems: " + ("none" if not bad else "; ".join(bad)))
    open(f"{PAGE}/_verify.txt", "w").write("\n".join(lines) + "\n")
    shutil.copy(os.path.join(HERE, "diffuse_site_README.txt"), PAGE + "/README.txt")
    subprocess.run([sys.executable, os.path.join(REPO_, "tools/review/make_review.py"), PAGE, "--title",
                    "DIFFUSE on the site's demos", "--level-match"], check=True)
    print("problems:", bad or "none")
    print("Wrote", PAGE)
