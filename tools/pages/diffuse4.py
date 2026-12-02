"""renders/diffuse4: DIFFUSE v3's melting echoes, closer together (a pick page, proto/diffuse-echo).

The owner on renders/diffuse3: "I'm actually really enjoying the sound of this! Can I hear a listening page with the shorter
delay between taps but with this same melting smear?" The melt is af040bf's to the bit (the same allpass coefficient, loop
gain, damping and echo level at each DIFFUSE); only the spacing moves, by a desktop hook (IV_ECHO_MS, over SIZE's). The
diffuser keeps its own lengths down to 24.75 ms (its 1,170 samples plus the line's least), so every spacing here has
exactly the same smear per pass.

  A_size_107     af040bf as on diffuse3: the spacing SIZE sets (SIZE noon: 107 ms), DIFFUSE 0     (IV_DIFFUSE_ECHO=1)
  B_25 .. E_60   25 / 35 / 45 / 60 ms apart, DIFFUSE 0                      (IV_DIFFUSE_ECHO=1 IV_ECHO_MS=ms)
  F_25_d15, G_45_d15   25 and 45 ms apart at DIFFUSE 0.15 (a little more melt)

Every card's tank at SIZE noon. Cards: a lone click and snare hits, the dub stabs (site demo 03, on its send), the picked
guitar (demo 07's dry), each in HALL; the stabs in PLATE and in CANYON; the endless pad (demo 01's dry) in HALL.

Usage: <main>/.venv/bin/python tools/pages/diffuse4.py <site demo sources dir>   -> renders/diffuse4 in the main checkout
"""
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
import diffuse3 as p3  # noqa: E402  (render, site, demos, d1, lufs, m3)

PAGE = os.environ.get("IV_PAGE", p3.MAIN + "/renders/diffuse4")
p3.PAGE = PAGE
SR = 48000
R = p3.R_ECHO
SIZE = 0.5


def ver(tag, d, ms):
    env = {"IV_DIFFUSE_ECHO": "1"}
    must = [p3.COLD, p3.V3]
    if ms:
        env["IV_ECHO_MS"] = str(ms)
        must.append(f"IV_ECHO_MS {ms:.1f}: the echoes {ms:.1f} ms apart (SIZE's spacing overridden), the diffuser's lengths x1.000")
    return (tag, R, d, env, must, [] if ms else ["IV_ECHO_MS"])


VERS = [ver("A_size_107", 0.0, None)] + [ver(f"{l}_{ms}", 0.0, ms) for l, ms in zip("BCDE", (25, 35, 45, 60))] \
    + [ver("F_25_d15", 0.15, 25), ver("G_45_d15", 0.15, 45)]
SPACINGS = {v[0]: (float(v[3]["IV_ECHO_MS"]) / 1000 if "IV_ECHO_MS" in v[3] else p3.m3.spacing(SIZE)) for v in VERS}

if __name__ == "__main__":
    src = sys.argv[1]
    if os.path.isdir(PAGE):
        shutil.rmtree(PAGE)
    os.makedirs(PAGE + "/_stim")
    sf.write(f"{PAGE}/_stim/click_snare.wav", p3.d1.click_snare(), SR, subtype="FLOAT")
    cards = [("01_click_snare_hall", "HALL, SIZE noon, DECAY 0.55, full wet; a lone click, then snare hits", f"{PAGE}/_stim/click_snare.wav",
              p3.d1.COMMON + ["space=HALL", "decay=0.55", "mix=1", f"size={SIZE}"], None)]

    def site_card(name, cid, space, what, inp):
        c, sets = p3.site(cid, space, SIZE)
        dry = sf.read(f"{src}/{cid}.wav", always_2d=True, dtype="float64")[0]
        cards.append((name, f"{space}, SIZE noon; {what}, BLEND {c['blend']}", inp, sets, (dry, c["blend"], c["dur"])))

    site_card("02_dub_stabs_hall", "03", "HALL", "dub stabs (site demo 03, on its send)", f"{src}/03_send.wav")
    site_card("03_guitar_hall", "07", "HALL", "picked guitar (site demo 07's dry, no automation)", f"{src}/07.wav")
    site_card("04_dub_stabs_plate", "03", "PLATE", "dub stabs (site demo 03)", f"{src}/03_send.wav")
    site_card("05_dub_stabs_canyon", "03", "CANYON", "dub stabs (site demo 03)", f"{src}/03_send.wav")
    site_card("06_pad_hall", "01", "HALL", "the endless pad (site demo 01's dry, DECAY endless)", f"{src}/01.wav")
    jobs = [(card, inp, v, sets) for card, _, inp, sets, _ in cards for v in VERS]
    with ThreadPoolExecutor(7) as pool:
        res = dict(pool.map(p3.render, jobs))
    shutil.rmtree(PAGE + "/_stim")
    out = {k: v[0] for k, v in res.items()}

    fade = np.linspace(1, 0, int(p3.FADE_S * SR))[:, None] ** 2
    for card, _, _, _, mix in cards:
        if mix is None:
            continue
        dry, blend, dur = mix
        b = p3.demos.c2v(blend)
        n = int(dur * SR)
        for tag, *_ in VERS:
            w = out[(card, tag)]
            k = min(n, len(w), len(dry))
            y = dry[:k] * np.cos(b * np.pi / 2) + w[:k] * np.sin(b * np.pi / 2)
            y[-len(fade):] *= fade
            out[(card, tag)] = y

    names = [c[0] for c in cards]
    tags = [v[0] for v in VERS]
    raw = {(c, t): p3.lufs(out[(c, t)]) for c in names for t in tags}
    gains = {}
    for card in names:
        med = float(np.median([raw[(card, t)] for t in tags]))
        for t in tags:
            gains[(card, t)] = med - raw[(card, t)]
    top = max(20 * np.log10(np.max(np.abs(out[k])) + 1e-30) + g for k, g in gains.items())
    page_gain = np.floor((p3.PEAK_CEILING_DB - top) * 2) / 2

    lines = ["renders/diffuse4: verification (proto/diffuse-echo; DIFFUSE v3's melt, closer spacings; docs/research/diffuse-2026-12-02.md).",
             f"Level matching: each render to its card's median loudness, then {page_gain:+.1f} dB for the page "
             f"(the loudest matched peak was {top:+.2f} dBFS).", "", "Renderer: " + R, "",
             "The renderer's confirmation per version (stderr of card 01):"]
    for tag in tags:
        lines.append(f"  {tag:11s} {res[(names[0], tag)][1]}")
    lines += ["", "A lone click, HALL, SIZE noon, DECAY 0.6, the echo loop alone (IV_DIFFUSE_ECHO=2). Per repeat: level (dB against the",
              "first), spread (ms holding the middle 80 % of its energy, capped by the spacing), kurtosis (3 = noise-like)."]
    imp = np.zeros((int(4 * SR), 2))
    imp[int(0.2 * SR)] = 0.5
    fd, ip = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    sf.write(ip, imp, SR, subtype="FLOAT")
    p3.m3.R = R
    for tag, _, d, env, *_ in VERS:
        e2 = dict(env, IV_DIFFUSE_ECHO="2")
        y, err = p3.m3.render(ip, p3.m3.COMMON + ["space=HALL", f"size={SIZE}", f"era={d}"], e2)
        rs = p3.m3.repeats(y, 0.2, SPACINGS[tag], n=8)
        lines.append(f"  {tag:11s} every {SPACINGS[tag] * 1000:5.1f} ms  " + "  ".join(f"#{k + 1} {l:+5.1f} {s:5.1f} k{kk:5.1f}" for k, (l, s, kk) in enumerate(rs[:6])))
    os.unlink(ip)
    lines += ["", "Per card and version: sha1; loudness before matching and the gain; the worst 1 ms click frame after the page gain",
              "(> 3 kHz, dB over its neighbours, time); the peak after the gains. On 01 the click's own crisp repeats are by design.", ""]
    bad = []
    for card, desc, *_ in cards:
        lines.append(f"{card}  ({desc})")
        ca, shas = None, set()
        for tag in tags:
            y = out[(card, tag)]
            s = p3.d1.sha(y)
            if s in shas:
                bad.append(f"{card}/{tag}: identical to another version")
            shas.add(s)
            x = y * p3.d1.dbg(gains[(card, tag)] + page_gain)
            pk = 20 * np.log10(np.max(np.abs(x)) + 1e-30)
            if pk > -0.1:
                bad.append(f"{card}/{tag}: peak {pk:.2f} dBFS")
            ck, ct, _ = p3.d1.clicks(x)
            if ca is None:
                ca = ck
            elif ck > max(ca + 6.0, 12.0) and "click_snare" not in card:
                bad.append(f"{card}/{tag}: click frame {ck:.1f} dB at {ct:.2f} s (A {ca:.1f})")
            sf.write(f"{PAGE}/{card}_{tag}.wav", x, SR, subtype="PCM_24")
            lines.append(f"  {tag:11s} sha1 {s}  {raw[(card, tag)]:6.1f} LUFS  gain {gains[(card, tag)]:+5.1f} dB"
                         f"  click {ck:5.1f} at {ct:5.2f} s  peak {pk:5.1f}")
        lines.append("")
    lines.append("problems: " + ("none" if not bad else "; ".join(bad)))
    open(f"{PAGE}/_verify.txt", "w").write("\n".join(lines) + "\n")
    shutil.copy(os.path.join(HERE, "diffuse4_README.txt"), PAGE + "/README.txt")
    subprocess.run([sys.executable, os.path.join(p3.REPO_, "tools/review/make_review.py"), PAGE, "--title",
                    "DIFFUSE: closer echoes, same melt", "--level-match"], check=True)
    print("problems:", bad or "none")
    print("Wrote", PAGE)
