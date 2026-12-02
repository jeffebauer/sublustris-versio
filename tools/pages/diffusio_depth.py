"""renders/diffusio_depth: how DEPTH plays with Diffusio's melting echoes (a pick page, proto/diffusio-depth).

The owner asked to hear three ideas (docs/research/diffusio-depth-2026-12-03.md), each a desktop hook on the cold renderer
(IV_DEPTH_IDEA; unset it is bc794e8's to the bit):

  A_today         bc794e8 as built: in NATURAL, DEPTH's predelay delays everything, the echoes included
  B_echoes_first  idea 1 (NATURAL): the echoes start at once; DEPTH holds back only the reverb       (IV_DEPTH_IDEA=1)
  C_on_the_beat   idea 2 (NATURAL): B, and the predelay snaps to a whole number of echo gaps     (IV_DEPTH_IDEA=2)
  D_bloom_holds   idea 3 (BLOOM): a long DEPTH keeps the repeats clearer while the reverb swells in (IV_DEPTH_IDEA=3)

Ideas 1 and 2 change only NATURAL, idea 3 only BLOOM: each card carries the versions that differ there, and _verify.txt
confirms the others render identical to A (so they're left off). Cards: DIFFUSE fully left in NATURAL (0.3 in BLOOM, where
idea 3 has something to ease; at DIFFUSE 0 it changes nothing), HALL at SIZE fully left (25 ms gaps) and 3/4 (161 ms),
DEPTH noon (62 ms predelay) and 3/4 (141 ms); CANYON NATURAL; BLOOM at DEPTH 0.25 (0.29 s swell) and 0.85 (2.4 s).

Usage: <main>/.venv/bin/python tools/pages/diffusio_depth.py <site demo sources dir>   -> renders/diffusio_depth in the main checkout
"""
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import diffuse3 as p3  # noqa: E402  (render, site, demos, d1, lufs)

PAGE = os.environ.get("IV_PAGE", p3.MAIN + "/renders/diffusio_depth")
p3.PAGE = PAGE
SR = 48000
R = os.environ.get("IV_RENDER", p3.REPO_ + "/build-cold/iv_render")
IDEA = "IV_DEPTH_IDEA {}: "


def ver(tag, i):
    must = [p3.COLD] + ([IDEA.format(i)] if i else [])
    return (tag, R, None, {"IV_DEPTH_IDEA": str(i)} if i else {}, must, [] if i else ["IV_DEPTH_IDEA"])


VERS = [ver("A_today", 0), ver("B_echoes_first", 1), ver("C_on_the_beat", 2), ver("D_bloom_holds", 3)]
NAT = ("A_today", "B_echoes_first", "C_on_the_beat")
BLOOM = ("A_today", "D_bloom_holds")


def gap(size):
    return 0.025 * 12.0 ** size


def render(job):
    key, inp, v, sets = job
    tag, r, _, env, must, mustnt = v
    # p3.render appends era=<d>; here DIFFUSE is in the card's sets (the last --set wins), so pass the card's own
    d = [s for s in sets if s.startswith("era=")][-1].split("=")[1]
    return p3.render((key, inp, (tag, r, float(d), env, must, mustnt), sets))


if __name__ == "__main__":
    src = sys.argv[1]
    if os.path.isdir(PAGE):
        shutil.rmtree(PAGE)
    os.makedirs(PAGE + "/_stim")
    sf.write(f"{PAGE}/_stim/click_snare.wav", p3.d1.click_snare(), SR, subtype="FLOAT")
    cs = f"{PAGE}/_stim/click_snare.wav"
    cards = []  # name, description, input, sets, (dry, blend, dur) or None, versions shown

    def knobs(onset, size, depth, diffuse):
        return [f"size={size}", f"time={depth}", f"attack={onset}", f"era={diffuse}"]

    def click_card(name, desc, space, onset, size, depth, diffuse, shown):
        cards.append((name, desc, cs, p3.d1.COMMON + [f"space={space}", "decay=0.55", "mix=1"] + knobs(onset, size, depth, diffuse),
                      None, shown))

    def site_card(name, cid, space, what, inp, onset, size, depth, diffuse, shown):
        c, sets = p3.site(cid, space, size)
        dry = sf.read(f"{src}/{cid}.wav", always_2d=True, dtype="float64")[0]
        cards.append((name, f"{space}, {what}, BLEND {c['blend']}", inp, sets + knobs(onset, size, depth, diffuse),
                      (dry, c["blend"], c["dur"]), shown))

    s3 = f"{src}/03_send.wav"
    g7 = f"{src}/07.wav"
    click_card("01_click_snare_natural_25ms_depth_noon", "HALL NATURAL, SIZE fully left (25 ms gaps), DEPTH noon (62 ms), DIFFUSE 0, "
               "DECAY 0.55, full wet; a lone click, then snare hits", "HALL", "NATURAL", 0.0, 0.5, 0.0, NAT)
    site_card("02_guitar_natural_25ms_depth_3q", "07", "HALL", "NATURAL, SIZE fully left (25 ms), DEPTH 3/4 (141 ms), DIFFUSE 0; "
              "picked guitar (site demo 07's dry)", g7, "NATURAL", 0.0, 0.75, 0.0, NAT)
    site_card("03_stabs_natural_161ms_depth_noon", "03", "HALL", "NATURAL, SIZE 3/4 (161 ms gaps), DEPTH noon (62 ms), DIFFUSE 0; "
              "dub stabs (site demo 03, on its send)", s3, "NATURAL", 0.75, 0.5, 0.0, NAT)
    site_card("04_stabs_natural_161ms_depth_3q", "03", "HALL", "NATURAL, SIZE 3/4 (161 ms), DEPTH 3/4 (141 ms), DIFFUSE 0; dub stabs",
              s3, "NATURAL", 0.75, 0.75, 0.0, NAT)
    site_card("05_stabs_canyon_natural", "03", "MASSIVE", "(CANYON) NATURAL, SIZE noon (87 ms gaps; SIZE adds 25 ms of predelay), "
              "DEPTH 3/4 (188 ms, 213 with SIZE's), DIFFUSE 0; dub stabs", s3, "NATURAL", 0.5, 0.75, 0.0, NAT)
    site_card("06_guitar_bloom_short", "07", "HALL", "BLOOM, DEPTH 0.25 (a 0.29 s swell), SIZE noon (87 ms), DIFFUSE 0.3; picked guitar",
              g7, "BLOOM", 0.5, 0.25, 0.3, BLOOM)
    site_card("07_guitar_bloom_long", "07", "HALL", "BLOOM, DEPTH 0.85 (a 2.4 s swell), SIZE noon (87 ms), DIFFUSE 0.3; picked guitar",
              g7, "BLOOM", 0.5, 0.85, 0.3, BLOOM)
    click_card("08_click_snare_bloom_long", "HALL BLOOM, DEPTH 0.85 (2.4 s swell), SIZE noon (87 ms), DIFFUSE 0.3, DECAY 0.55, full wet; "
               "a lone click, then snare hits", "HALL", "BLOOM", 0.5, 0.85, 0.3, BLOOM)

    # every version on every card: the ones not shown must come out identical to A (checked below)
    jobs = [(c[0], c[2], v, c[3]) for c in cards for v in VERS]
    with ThreadPoolExecutor(7) as pool:
        res = dict(pool.map(render, jobs))
    shutil.rmtree(PAGE + "/_stim")
    out = {k: v[0] for k, v in res.items()}
    tags = [v[0] for v in VERS]
    bad, ident = [], []
    for name, *_, shown in cards:
        for t in tags:
            same = np.array_equal(out[(name, t)], out[(name, "A_today")])
            if t in shown and t != "A_today" and same:
                bad.append(f"{name}/{t}: identical to A but shown as different")
            if t not in shown:
                ident.append((name, t, same))
                if not same:
                    bad.append(f"{name}/{t}: differs from A but left off the card")

    fade = np.linspace(1, 0, int(p3.FADE_S * SR))[:, None] ** 2
    for name, _, _, _, mix, shown in cards:
        if mix is None:
            continue
        dry, blend, dur = mix
        b = p3.demos.c2v(blend)
        n = int(dur * SR)
        for t in shown:
            w = out[(name, t)]
            k = min(n, len(w), len(dry))
            y = dry[:k] * np.cos(b * np.pi / 2) + w[:k] * np.sin(b * np.pi / 2)
            y[-len(fade):] *= fade
            out[(name, t)] = y

    raw = {(c[0], t): p3.lufs(out[(c[0], t)]) for c in cards for t in c[5]}
    gains = {}
    for name, *_, shown in cards:
        med = float(np.median([raw[(name, t)] for t in shown]))
        for t in shown:
            gains[(name, t)] = med - raw[(name, t)]
    top = max(20 * np.log10(np.max(np.abs(out[k])) + 1e-30) + g for k, g in gains.items())
    page_gain = np.floor((p3.PEAK_CEILING_DB - top) * 2) / 2

    lines = ["renders/diffusio_depth: verification (proto/diffusio-depth; DEPTH with the melting echoes; "
             "docs/research/diffusio-depth-2026-12-03.md).",
             f"Level matching: each render to its card's median loudness, then {page_gain:+.1f} dB for the page "
             f"(the loudest matched peak was {top:+.2f} dBFS).", "", "Renderer: " + R, "",
             "The renderer's confirmation per version (stderr of card 01):"]
    for t in tags:
        lines.append(f"  {t:15s} {res[(cards[0][0], t)][1]}")
    lines += ["", "Versions left off a card, against A to the bit (ideas 1 and 2 change only NATURAL, idea 3 only BLOOM):"]
    for name in dict.fromkeys(n for n, _, _ in ident):
        lines.append(f"  {name:40s} " + "  ".join(f"{t} {'identical' if s else 'DIFFERS'}" for n, t, s in ident if n == name))
    lines += ["", "Idea 2's predelay on each NATURAL card (DEPTH's own, CANYON's SIZE part included, snapped to the nearest whole gap):"]
    for name, desc, _, sets, _, shown in cards:
        if "C_on_the_beat" not in shown:
            continue
        kv = dict(s.split("=", 1) for s in sets)
        size, depth = float(kv["size"]), float(kv["time"])
        canyon = kv["space"] == "MASSIVE"
        pd = (0.1 * size * size if canyon else 0.0) + (0.25 * depth if canyon else 0.25 * depth * depth)
        g = gap(size)
        n = np.floor(pd / g + 0.5)
        lines.append(f"  {name:40s} gap {g * 1000:5.1f} ms, DEPTH's predelay {pd * 1000:5.1f} ms -> repeat {int(n)} "
                     f"({n * g * 1000:5.1f} ms)")
    lines += ["", "Per card and version: sha1; loudness before matching and the gain; the worst 1 ms click frame after the page gain",
              "(> 3 kHz, dB over its neighbours, time); the peak after the gains. On 01 and 08 the click's own crisp repeats are by design.", ""]
    for name, desc, _, _, _, shown in cards:
        lines.append(f"{name}  ({desc})")
        ca, shas = None, set()
        for t in shown:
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
            elif ck > max(ca + 6.0, 12.0) and "click_snare" not in name:
                bad.append(f"{name}/{t}: click frame {ck:.1f} dB at {ct:.2f} s (A {ca:.1f})")
            sf.write(f"{PAGE}/{name}_{t}.wav", x, SR, subtype="PCM_24")
            lines.append(f"  {t:15s} sha1 {s}  {raw[(name, t)]:6.1f} LUFS  gain {gains[(name, t)]:+5.1f} dB"
                         f"  click {ck:5.1f} at {ct:5.2f} s  peak {pk:5.1f}")
        lines.append("")
    extra = os.environ.get("IV_PAGE_VERIFY_EXTRA")  # the checks' summary (diffusio_depth_checks.py), appended as is
    if extra and os.path.isfile(extra):
        lines += ["", open(extra).read().rstrip()]
    lines.append("problems: " + ("none" if not bad else "; ".join(bad)))
    open(f"{PAGE}/_verify.txt", "w").write("\n".join(lines) + "\n")
    shutil.copy(os.path.join(HERE, "diffusio_depth_README.txt"), PAGE + "/README.txt")
    subprocess.run([sys.executable, os.path.join(p3.REPO_, "tools/review/make_review.py"), PAGE, "--title",
                    "Diffusio: DEPTH and the melting echoes", "--level-match"], check=True)
    print("problems:", bad or "none")
    print("Wrote", PAGE)
