"""renders/diffuse3: DIFFUSE v3, echoes that melt (a pick page, proto/diffuse-echo).

The owner on the cold test firmware (WEAR's knob is DIFFUSE): "why do I only hear one clear repeat rather than multiple?"
and "what I'm hoping for is for the individual echoes to slowly diffuse into the reverb". v3 (IV_DIFFUSE_ECHO=1 in the cold
build; docs/research/diffuse-2026-12-02.md, "Version 3: echoes that melt"): below noon one feedback echo loop instead of
Moorer's six taps. SIZE sets the spacing (60 ms small .. 190 ms big), DIFFUSE how fast the repeats blur (each pass runs
through a diffuser whose smear rises toward noon); every pass feeds the tank, so the repeats hand over into the wash.
Noon and above: the test build as it is, to the bit.

  A_today      v1.0.86 as shipped, WEAR 0                    (the normal renderer)
  B_test_0     the test firmware now, DIFFUSE 0             (the cold renderer at proto/diffuse-fw)
  C_echo_0 .. F_echo_45   v3 at DIFFUSE 0 / 0.15 / 0.3 / 0.45  (this worktree's cold renderer, IV_DIFFUSE_ECHO=1)
  G_echo_50    v3 at noon (= the test build at noon)

Cards: a lone click and snare hits, the site's dub stabs (demo 03, on its send) and its picked guitar (demo 07's dry, no
automation), each in HALL at small and big SIZE; the stabs in PLATE and the guitar in CANYON at SIZE noon. Level-matched to
each card's median loudness (make_review --level-match too). _verify.txt: every hook confirmed from the renderer's stderr,
G against the test build at noon, the lone click's repeats, 1 ms click frames per card and version.

Usage: <main>/.venv/bin/python tools/pages/diffuse3.py <site demo sources dir>   -> renders/diffuse3 in the main checkout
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
from shimmer_level import lufs  # noqa: E402
import diffuse as d1  # noqa: E402
import diffuse3_measure as m3  # noqa: E402

REPO_ = os.path.abspath(os.path.join(HERE, "../.."))
MAIN = REPO_.split("/.claude/worktrees/")[0]
sys.path.insert(0, os.path.join(REPO_, "docs/minisite/tools/demos"))
import render as demos  # noqa: E402

R_NORMAL = os.environ.get("IV_RENDER_NORMAL", REPO_ + "/build-echo-base/iv_render")
R_ECHO = os.environ.get("IV_RENDER", REPO_ + "/build-echo/iv_render")
R_TEST = os.environ.get("IV_RENDER_TEST", MAIN + "/.claude/worktrees/diffuse-fw/build-cold/iv_render")
PAGE = os.environ.get("IV_PAGE", MAIN + "/renders/diffuse3")
d1.MAT = MAIN + "/renders/_material"
SR = 48000
PEAK_CEILING_DB = -1.0
FADE_S = 1.5
COLD = "cold build (IV_COLD_DIFFUSE)"
V3 = "IV_DIFFUSE_ECHO 1: version 3"

# tag, renderer, DIFFUSE (the era key), env, what stderr must say, what it must not
VERS = [("A_today", R_NORMAL, 0.0, {}, [], [COLD]),
        ("B_test_0", R_TEST, 0.0, {}, [COLD], ["IV_DIFFUSE_ECHO"])]
VERS += [(f"{l}_echo_{int(round(d * 100))}", R_ECHO, d, {"IV_DIFFUSE_ECHO": "1"}, [COLD, V3], [])
         for l, d in zip("CDEFG", (0.0, 0.15, 0.3, 0.45, 0.5))]
SIZES = {"small": 0.2, "big": 0.85, "mid": 0.5}


def render(job):
    key, inp, ver, sets = job
    tag, r, d, env_extra, must, mustnt = ver
    env = {k: v for k, v in os.environ.items() if not k.startswith("IV_")}
    env.update(env_extra)
    fd, out = tempfile.mkstemp(suffix=".wav", dir=PAGE)
    os.close(fd)
    args = [r, inp, out] + sum([["--set", s] for s in sets + [f"era={d}"]], [])
    p = subprocess.run(args, env=env, capture_output=True, text=True)
    if p.returncode != 0:
        sys.exit("render failed: {}\n{}".format(" ".join(args), p.stderr))
    for w in must:
        if w not in p.stderr:
            sys.exit(f"{key}/{tag}: '{w}' not confirmed by the renderer:\n{p.stderr}")
    for w in mustnt:
        if w in p.stderr:
            sys.exit(f"{key}/{tag}: '{w}' should not be there:\n{p.stderr}")
    y = sf.read(out, always_2d=True, dtype="float32")[0].astype(np.float64)
    os.unlink(out)
    return (key, tag), (y, p.stderr.strip().replace("\n", " | "))


def site(cid, space, size):
    c = demos.CLIPS[cid]
    sets = [f"{k}={demos.value(k, v)}" for k, v in c["set"].items() if k not in ("era",)]
    sets += [f"space={space}", f"size={size}", "mix=1"]
    return c, sets


if __name__ == "__main__":
    src = sys.argv[1]
    if os.path.isdir(PAGE):
        shutil.rmtree(PAGE)
    os.makedirs(PAGE + "/_stim")
    cs = d1.click_snare()
    sf.write(f"{PAGE}/_stim/click_snare.wav", cs, SR, subtype="FLOAT")
    guitar_dry = sf.read(f"{src}/07.wav", always_2d=True, dtype="float64")[0]
    cards = []  # card, description, input, sets, (dry, blend, dur) or None
    for sz in ("small", "big"):
        cards.append((f"0{len(cards) + 1}_click_snare_hall_{sz}", f"HALL, SIZE {SIZES[sz]} ({sz}), DECAY 0.55, full wet; a lone click, then snare hits",
                      f"{PAGE}/_stim/click_snare.wav",
                      d1.COMMON + ["space=HALL", "decay=0.55", "mix=1", f"size={SIZES[sz]}"], None))
    for cid, slug, name, inp in (("03", "dub_stabs", "dub stabs (site demo 03, on its send)", f"{src}/03_send.wav"),
                                 ("07", "guitar", "picked guitar (site demo 07's dry, no automation)", f"{src}/07.wav")):
        for sz in ("small", "big"):
            c, sets = site(cid, "HALL", SIZES[sz])
            cards.append((f"0{len(cards) + 1}_{slug}_hall_{sz}", f"HALL, SIZE {SIZES[sz]} ({sz}); {name}, BLEND {c['blend']}",
                          inp, sets, (sf.read(f"{src}/{cid}.wav", always_2d=True, dtype="float64")[0], c["blend"], c["dur"])))
    c, sets = site("03", "PLATE", 0.5)
    cards.append(("07_dub_stabs_plate_mid", f"PLATE, SIZE noon; dub stabs (site demo 03), BLEND {c['blend']}", f"{src}/03_send.wav", sets,
                  (sf.read(f"{src}/03.wav", always_2d=True, dtype="float64")[0], c["blend"], c["dur"])))
    c, sets = site("07", "CANYON", 0.5)
    cards.append(("08_guitar_canyon_mid", f"CANYON, SIZE noon; picked guitar (site demo 07's dry), BLEND {c['blend']}", f"{src}/07.wav", sets,
                  (guitar_dry, c["blend"], c["dur"])))
    jobs = [(card, inp, v, sets) for card, _, inp, sets, _ in cards for v in VERS]
    # G against the test build at noon (the same renders must come out to the bit)
    tv = ("T_test_50", R_TEST, 0.5, {}, [COLD], ["IV_DIFFUSE_ECHO"])
    jobs += [(card, inp, tv, sets) for card, _, inp, sets, _ in cards]
    with ThreadPoolExecutor(7) as pool:
        res = dict(pool.map(render, jobs))
    shutil.rmtree(PAGE + "/_stim")
    out = {k: v[0] for k, v in res.items()}
    same50 = [card for card, *_ in cards if np.array_equal(out[(card, "G_echo_50")], out[(card, "T_test_50")])]

    fade = np.linspace(1, 0, int(FADE_S * SR))[:, None] ** 2
    for card, _, _, _, mix in cards:
        if mix is None:
            continue
        dry, blend, dur = mix
        b = demos.c2v(blend)
        n = int(dur * SR)
        for tag, *_ in VERS:
            w = out[(card, tag)]
            k = min(n, len(w), len(dry))
            y = dry[:k] * np.cos(b * np.pi / 2) + w[:k] * np.sin(b * np.pi / 2)
            y[-len(fade):] *= fade
            out[(card, tag)] = y

    names = [c[0] for c in cards]
    tags = [v[0] for v in VERS]
    raw = {(c, t): lufs(out[(c, t)]) for c in names for t in tags}
    gains = {}
    for card in names:
        med = float(np.median([raw[(card, t)] for t in tags]))
        for t in tags:
            gains[(card, t)] = med - raw[(card, t)]
    top = max(20 * np.log10(np.max(np.abs(out[k])) + 1e-30) + g for k, g in gains.items())
    page_gain = np.floor((PEAK_CEILING_DB - top) * 2) / 2

    lines = ["renders/diffuse3: verification (proto/diffuse-echo, DIFFUSE v3 echoes that melt; docs/research/diffuse-2026-12-02.md).",
             f"Level matching: each render to its card's median loudness, then {page_gain:+.1f} dB for the page "
             f"(the loudest matched peak was {top:+.2f} dBFS).", "",
             "Renderers: A " + R_NORMAL, "           B " + R_TEST, "           C-G " + R_ECHO, "",
             "The renderer's confirmation per version (stderr of card 01):"]
    for tag in tags:
        lines.append(f"  {tag:10s} {res[(names[0], tag)][1] or '(no hooks)'}")
    lines += ["", f"G (v3 at noon) against the test build at noon, to the bit: {len(same50)}/{len(cards)} cards identical"
              + ("" if len(same50) == len(cards) else f" (differ: {sorted(set(names) - set(same50))})"), ""]
    bad = [] if len(same50) == len(cards) else ["G differs from the test build at noon"]
    # the lone click's repeats: the echo loop alone (IV_DIFFUSE_ECHO=2), HALL
    lines += ["A lone click, HALL, DECAY 0.6, the echo loop alone (IV_DIFFUSE_ECHO=2, the tank muted). Per repeat: level (dB against",
              "the first), spread (ms holding the middle 80 % of its energy: a crisp repeat ~10 ms, a melted one fills the window),",
              "kurtosis (3 = noise-like, >> 3 a sharp click)."]
    imp = np.zeros((int(4 * SR), 2))
    imp[int(0.2 * SR)] = 0.5
    fd, ip = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    sf.write(ip, imp, SR, subtype="FLOAT")
    m3.R = R_ECHO
    for sz in ("small", "big"):
        T = m3.spacing(SIZES[sz])
        lines.append(f"  SIZE {SIZES[sz]} ({sz}): repeats every {T * 1000:.0f} ms")
        for d in m3.DS:
            y, err = m3.render(ip, m3.COMMON + ["space=HALL", f"size={SIZES[sz]}", f"era={d}"], {"IV_DIFFUSE_ECHO": "2"})
            rs = m3.repeats(y, 0.2, T)
            lines.append(f"    DIFFUSE {d:4.2f}  " + "  ".join(f"#{k + 1} {l:+5.1f} dB {s:5.1f} ms k{kk:6.1f}" for k, (l, s, kk) in enumerate(rs[:6])))
    os.unlink(ip)
    lines += ["", "Per card and version: sha1 of the raw samples; loudness before matching and the gain; the worst 1 ms click",
              "frame after the page gain (> 3 kHz, dB over its neighbours, time); the peak after the gains. On 01 / 02 a click",
              "frame at low DIFFUSE is the lone click's own crisp repeat (by design), not a glitch.", ""]
    for card, desc, *_ in cards:
        lines.append(f"{card}  ({desc})")
        ca, shas = None, set()
        for tag in tags:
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
            elif ck > max(ca + 6.0, 12.0) and "click_snare" not in card:
                bad.append(f"{card}/{tag}: click frame {ck:.1f} dB at {ct:.2f} s (A {ca:.1f})")
            sf.write(f"{PAGE}/{card}_{tag}.wav", x, SR, subtype="PCM_24")
            lines.append(f"  {tag:10s} sha1 {s}  {raw[(card, tag)]:6.1f} LUFS  gain {gains[(card, tag)]:+5.1f} dB"
                         f"  click {ck:5.1f} at {ct:5.2f} s  peak {pk:5.1f}")
        lines.append("")
    lines.append("problems: " + ("none" if not bad else "; ".join(bad)))
    open(f"{PAGE}/_verify.txt", "w").write("\n".join(lines) + "\n")
    shutil.copy(os.path.join(HERE, "diffuse3_README.txt"), PAGE + "/README.txt")
    subprocess.run([sys.executable, os.path.join(REPO_, "tools/review/make_review.py"), PAGE, "--title",
                    "DIFFUSE v3: echoes that melt", "--level-match"], check=True)
    print("problems:", bad or "none")
    print("Wrote", PAGE)
