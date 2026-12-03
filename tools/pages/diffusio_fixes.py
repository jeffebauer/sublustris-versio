"""renders/diffusio_fixes: fixes for the owner's three rack notes on the Diffusio cold firmware (a pick page, proto/diffusio-fixes;
docs/research/diffusio-rack-fixes-2026-12-03.md). Every version is the worktree's cold Renderer; A has every hook unset (5d0c072's
to the bit, checked by diffusio_fixes_checks.py identity), the others set the IV_FIX_* / IV_ECHO_LEFT hooks below.

The spike fix acts only where the echoes run (DIFFUSE under noon), the brighter versions everywhere: each card carries the
versions that differ there, and _verify.txt confirms the ones left off render identical to the version they equal.

Usage: <main>/.venv/bin/python tools/pages/diffusio_fixes.py <site demo sources dir>   -> renders/diffusio_fixes in the main checkout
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
import diffuse3 as p3  # noqa: E402  (site, demos, d1, lufs, MAIN, REPO_)

PAGE = os.environ.get("IV_PAGE", p3.MAIN + "/renders/diffusio_fixes")
SR = 48000
R = os.environ.get("IV_RENDER", p3.REPO_ + "/build-cold/iv_render")
MAT = p3.MAIN + "/renders/_material"
PEAK_CEILING_DB = -1.0

# The candidates (diffusio-rack-fixes-2026-12-03.md "The versions"): env per hook.
SPIKE = {"IV_FIX_SHORT": "0.6,0.45,0.6", "IV_ECHO_LEFT": "0.75,0.6"}
BRIGHT = {"IV_FIX_LP": "10000,5000", "IV_FIX_HIGHS": "0.5"}
AIR = {"IV_FIX_AIR": "1,0.8,4000,7000"}
VERS = [("A_today", {}), ("B_spike_fix", SPIKE), ("C_brighter", BRIGHT), ("D_brighter_air", {**BRIGHT, **AIR}),
        ("E_all", {**SPIKE, **BRIGHT, **AIR})]
# Where the echoes don't run (DIFFUSE noon and up) the spike fix and the echoes' low-pass do nothing: B = A and E = D there.
# CANYON at noon: TONE's highs change (T2) is PLATE's and HALL's only, so C = A there too.
EQUAL_AT_NOON = {"B_spike_fix": "A_today", "E_all": "D_brighter_air", "C_brighter": "A_today"}
MUST = {"IV_FIX_SHORT": "IV_FIX_SHORT:", "IV_ECHO_LEFT": "IV_ECHO_LEFT:", "IV_FIX_LP": "IV_FIX_LP:",
        "IV_FIX_HIGHS": "IV_FIX_HIGHS:", "IV_FIX_AIR": "IV_FIX_AIR:", "IV_FIX_TANK": "IV_FIX_TANK:"}


def render(job):
    key, inp, tag, env_extra, sets = job
    env = {k: v for k, v in os.environ.items() if not k.startswith("IV_")}
    env.update(env_extra)
    fd, out = tempfile.mkstemp(suffix=".wav", dir=PAGE)
    os.close(fd)
    args = [R, inp, out] + sum([["--set", s] for s in sets], [])
    p = subprocess.run(args, env=env, capture_output=True, text=True)
    if p.returncode != 0:
        sys.exit("render failed: {}\n{}".format(" ".join(args), p.stderr))
    if p3.COLD not in p.stderr:
        sys.exit(f"{key}/{tag}: not the cold build:\n{p.stderr}")
    for k, w in MUST.items():
        if (k in env_extra) != (w in p.stderr):
            sys.exit(f"{key}/{tag}: hook {k} {'not confirmed' if k in env_extra else 'set but not asked'}:\n{p.stderr}")
    y = sf.read(out, always_2d=True, dtype="float32")[0].astype(np.float64)
    os.unlink(out)
    return (key, tag), (y, p.stderr.strip().replace("\n", " | "))


METER = os.environ.get("IV_METER")  # the same cold Renderer with the limiter's gain logged per 48-sample block (scratchpad build)


def meter(job):
    """The limiter on a spike card: its largest reduction (dB) and the share of 1 ms blocks at 0.5 dB or more (red LEDs)."""
    key, inp, tag, env_extra, sets = job
    env = {k: v for k, v in os.environ.items() if not k.startswith("IV_")}
    env.update(env_extra)
    fd, out = tempfile.mkstemp(suffix=".wav", dir=PAGE)
    os.close(fd)
    env["IV_METER_OUT"] = out + ".m"
    subprocess.run([METER, inp, out] + sum([["--set", s] for s in sets], []), env=env, capture_output=True, check=True)
    y = sf.read(out, always_2d=True, dtype="float32")[0].astype(np.float64)
    g = np.fromfile(out + ".m", dtype=np.float32).reshape(-1, 2)[:, 0]
    os.unlink(out)
    os.unlink(out + ".m")
    gr = -20 * np.log10(np.maximum(g.astype(float), 1e-12))
    return (key, tag), (float(gr.max()), float(np.mean(gr >= 0.5) * 100), y)


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def stab(root, dur=0.18):
    """A dub stab: a minor triad with its octave in saws, a fast decay, two gentle low-passes (the measuring stabs)."""
    n = int(dur * SR) + int(0.05 * SR)
    t = np.arange(n) / SR
    x = sum(2 * ((hz(root + k) * t) % 1.0) - 1 for k in (0, 3, 7, 12)) / 4
    env = np.minimum(1, np.arange(n) / (0.002 * SR)) * np.exp(-np.arange(n) / (0.06 * SR))
    y = x * env
    a = np.exp(-2 * np.pi * 2500 / SR)
    for _ in range(2):
        z = np.zeros_like(y)
        s = 0.0
        for i in range(len(y)):
            s = (1 - a) * y[i] + a * s
            z[i] = s
        y = z
    return y


def pluck(f, dur=1.2, seed=0):
    """Karplus-Strong (the measuring plucks)."""
    rng = np.random.default_rng(seed)
    p = SR / f
    L = int(p)
    n = int(dur * SR)
    d = np.concatenate([rng.uniform(-1, 1, L), np.zeros(n)])
    for _ in range(1):
        d[:L] = 0.5 * (d[:L] + np.roll(d[:L], 1))
    for i in range(n):
        if i + L < len(d):
            d[i + L] = 0.996 * 0.5 * (d[i] + d[i + 1])
    return d[:n] * np.exp(-np.arange(n) / (0.5 * SR))


def phrase(events, total, peak_db=-4.0):
    y = np.zeros(int(total * SR))
    for t, s in events:
        i = int(t * SR)
        e = min(len(y), i + len(s))
        y[i:e] += s[:e - i]
    y *= 10 ** (peak_db / 20) / np.max(np.abs(y))
    return np.stack([y, y], 1)


def load(name, t0, t1, tail, fade=0.05):
    y, sr = sf.read(f"{MAT}/{name}.wav", always_2d=True, dtype="float64")
    x = y[int(t0 * SR):int(t1 * SR)].copy()
    n = int(fade * SR)
    x[-n:] *= np.linspace(1, 0, n)[:, None]
    return np.concatenate([x, np.zeros((int(tail * SR), 2))])


if __name__ == "__main__":
    src = sys.argv[1]
    if os.path.isdir(PAGE):
        shutil.rmtree(PAGE)
    os.makedirs(PAGE + "/_stim")
    spb = 60 / 118  # dub techno's tempo (site demo 03)
    # 01: hot stabs on the offbeats, B2 (the hunt's worst at SIZE 0.1) then F2 / E2 (its worst at SIZE 0 and 0.25), -4 dBFS
    ev = []
    for bar, root in enumerate((47, 47, 41, 40)):
        for beat in range(4):
            ev.append((0.3 + (bar * 4 + beat + 0.5) * spb, stab(root)))
    st = phrase(ev, 0.3 + 16 * spb + 4.0)
    # 02: plucks, four of a pitch then the next: F2, E2, B2, F#3 (the hunt's worst plucks), -4 dBFS
    ev = []
    for k, m in enumerate((41, 40, 47, 54)):
        for j in range(4):
            ev.append((0.3 + k * 1.6 + j * 0.35, pluck(hz(m), 1.0, seed=k * 4 + j)))
    pl = phrase(ev, 0.3 + 4 * 1.6 + 4.0)
    stims = {"stabs": st, "plucks": pl, "drums": load("drums", 0.0, 9.0, 5.0), "pad": load("pad", 0.0, 13.0, 7.0, fade=1.0),
             "keys": load("piano", 6.3, 16.0, 6.0)}
    paths = {}
    for k, y in stims.items():
        paths[k] = f"{PAGE}/_stim/{k}.wav"
        sf.write(paths[k], y.astype(np.float32), SR, subtype="FLOAT")
    g7, s3 = f"{src}/07.wav", f"{src}/03_send.wav"

    ALL = [v[0] for v in VERS]
    NOON = ["A_today", "C_brighter", "D_brighter_air"]
    NOON_CANYON = ["A_today", "D_brighter_air"]
    cards = []  # name, description, input, sets, (dry, blend, dur) or None, versions shown

    def k(space, size, diffuse, decay, onset="NATURAL", depth=0.1, mix=1.0):
        return [f"space={space}", f"size={size}", f"era={diffuse}", f"decay={decay}", f"attack={onset}", f"time={depth}",
                f"mix={mix}", "tone=0.5", "drift=0.3"]

    def site_card(name, desc, cid, inp, space, size, diffuse, shown, onset="NATURAL", depth=None, blend=None):
        c, sets = p3.site(cid, space, size)
        sets = sets + [f"era={diffuse}", f"attack={onset}"] + ([f"time={depth}"] if depth is not None else [])
        dry = sf.read(f"{src}/{cid}.wav", always_2d=True, dtype="float64")[0]
        cards.append((name, desc, inp, sets, (dry, blend or c["blend"], c["dur"]), shown))

    cards.append(("01_hot_stabs_hall_25ms", "HALL NATURAL, SIZE fully left (25 ms repeats), DIFFUSE fully left, DECAY 0.5, full "
                  "wet; hot dub stabs (-4 dBFS) on B2, then F2 and E2", paths["stabs"], k("HALL", 0.0, 0.0, 0.5), None, ALL))
    cards.append(("02_hot_plucks_hall_32ms", "HALL NATURAL, SIZE 0.1 (32 ms repeats), DIFFUSE fully left, DECAY 0.5, full wet; "
                  "hot plucks (-4 dBFS), four each of F2, E2, B2, F#3", paths["plucks"], k("HALL", 0.1, 0.0, 0.5), None, ALL))
    site_card("03_dub_stabs_hall_low", "HALL NATURAL, SIZE 0.1 (32 ms), DIFFUSE 9 o'clock (0.15), the site's dub stabs on "
              "their send, BLEND 10:30", "03", s3, "HALL", 0.1, 0.15, ALL)
    site_card("04_guitar_hall_noon_wet", "HALL NATURAL, SIZE 11 o'clock, DIFFUSE noon, full wet; the site's picked guitar "
              "(demo 07's dry)", "07", g7, "HALL", 0.42, 0.5, NOON, blend="5")
    site_card("05_guitar_canyon_noon_mix", "CANYON NATURAL, SIZE 11 o'clock, DIFFUSE noon, BLEND noon; picked guitar", "07", g7,
              "MASSIVE", 0.42, 0.5, NOON_CANYON, blend="12")
    cards.append(("06_pad_canyon_noon_wet", "CANYON NATURAL, SIZE noon, DIFFUSE noon, DECAY 0.62, full wet; a slow pad",
                  paths["pad"], k("MASSIVE", 0.5, 0.5, 0.62), None, NOON_CANYON))
    cards.append(("07_drums_plate_low", "PLATE NATURAL, SIZE noon (87 ms repeats), DIFFUSE 0.25, DECAY 0.55, full wet; a drum "
                  "loop", paths["drums"], k("PLATE", 0.5, 0.25, 0.55), None, ALL))
    site_card("08_guitar_bloom_long", "HALL BLOOM, DEPTH 0.85 (a 2.4 s swell, D holding the melt), SIZE noon (87 ms), "
              "DIFFUSE 0.3, BLEND noon; picked guitar", "07", g7, "HALL", 0.5, 0.3, ALL, onset="BLOOM", depth=0.85, blend="12")

    vers = dict(VERS)
    bad = []
    jobs = [(c[0], c[2], t, vers[t], c[3]) for c in cards for t in ALL]
    with ThreadPoolExecutor(8) as pool:
        res = dict(pool.map(render, jobs))
    lim = {}
    if METER:
        spike_cards = [c for c in cards if c[0][:2] in ("01", "02", "03")]
        with ThreadPoolExecutor(8) as pool:
            lim = dict(pool.map(meter, [(c[0], c[2], t, vers[t], c[3]) for c in spike_cards for t in ALL]))
    shutil.rmtree(PAGE + "/_stim")
    out = {kk: v[0] for kk, v in res.items()}
    meter_same = all(np.array_equal(v[2], out[kk]) for kk, v in lim.items())
    if lim and not meter_same:
        bad.append("the metering Renderer's output differs from the page's")
    ident = []
    for name, *_, shown in cards:
        for t in ALL:
            if t in shown:
                for t2 in shown:
                    if t2 < t and np.array_equal(out[(name, t)], out[(name, t2)]):
                        bad.append(f"{name}/{t}: identical to {t2} but shown as different")
            else:
                ref = EQUAL_AT_NOON[t]
                same = np.array_equal(out[(name, t)], out[(name, ref)])
                ident.append((name, t, ref, same))
                if not same:
                    bad.append(f"{name}/{t}: differs from {ref} but left off the card")

    # The limiter's work on the spike cards is in _verify's checks (the metering Renderer); here the page's own numbers.
    def band(y, lo):
        X = np.abs(np.fft.rfft(y.mean(1))) ** 2
        f = np.fft.rfftfreq(len(y), 1 / SR)
        return 10 * np.log10(X[f >= lo].sum() / X[f > 40].sum() + 1e-30)

    wet_bands = {kk: [band(out[kk], lo) for lo in (4000, 8000, 12000)] for kk in out}

    fade = np.linspace(1, 0, int(p3.FADE_S * SR))[:, None] ** 2
    for name, _, _, _, mix, shown in cards:
        if mix is None:
            continue
        dry, blend, dur = mix
        b = p3.demos.c2v(blend)
        n = int(dur * SR)
        for t in shown:
            w = out[(name, t)]
            kk = min(n, len(w), len(dry))
            y = dry[:kk] * np.cos(b * np.pi / 2) + w[:kk] * np.sin(b * np.pi / 2)
            y[-len(fade):] *= fade
            out[(name, t)] = y

    raw = {(c[0], t): p3.lufs(out[(c[0], t)]) for c in cards for t in c[5]}
    gains = {}
    for name, *_, shown in cards:
        med = float(np.median([raw[(name, t)] for t in shown]))
        for t in shown:
            gains[(name, t)] = med - raw[(name, t)]
    top = max(20 * np.log10(np.max(np.abs(out[kk])) + 1e-30) + g for kk, g in gains.items())
    page_gain = np.floor((PEAK_CEILING_DB - top) * 2) / 2

    lines = ["renders/diffusio_fixes: verification (proto/diffusio-fixes; the rack notes' fixes; "
             "docs/research/diffusio-rack-fixes-2026-12-03.md).",
             f"Level matching: each render to its card's median loudness, then {page_gain:+.1f} dB for the page "
             f"(the loudest matched peak was {top:+.2f} dBFS).", "", "Renderer: " + R, "", "The versions' hooks:"]
    for t, e in VERS:
        lines.append(f"  {t:15s} " + (" ".join(f"{a}={b}" for a, b in e.items()) or "none (5d0c072 to the bit)"))
    lines += ["", "The renderer's confirmation per version (stderr of card 01):"]
    for t in ALL:
        lines.append(f"  {t:15s} {res[(cards[0][0], t)][1]}")
    lines += ["", "Versions left off a card (DIFFUSE noon: no echoes, so the spike fix and the echoes' low-pass have nothing to "
              "act on), against the version they equal, to the bit:"]
    for name in dict.fromkeys(x[0] for x in ident):
        lines.append(f"  {name:28s} " + "  ".join(f"{t} = {r}: {'identical' if s else 'DIFFERS'}" for n, t, r, s in ident if n == name))
    if lim:
        lines += ["", "The limiter on the spike cards (the metering Renderer, its output checked identical to the page's: "
                  f"{'yes' if meter_same else 'NO'}): the largest reduction, and the share of 1 ms blocks the output LEDs show red "
                  "(0.5 dB or more):"]
        for name in dict.fromkeys(kk[0] for kk in lim):
            lines.append(f"  {name:28s} " + "  ".join(f"{t[0]} {lim[(name, t)][0]:3.1f} dB {lim[(name, t)][1]:4.1f} %" for t in ALL))
    lines += ["", "Per card and version: sha1; the wet's energy above 4 / 8 / 12 kHz (share of the whole, against A, dB, before",
              "the dry is mixed); loudness before matching and the gain; the worst 1 ms click frame after the page gain (> 3 kHz,",
              "dB over its neighbours, time); the peak after the gains.", ""]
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
            elif ck > max(ca + 6.0, 12.0):
                bad.append(f"{name}/{t}: click frame {ck:.1f} dB at {ct:.2f} s (A {ca:.1f})")
            wb = wet_bands[(name, t)]
            wa = wet_bands[(name, "A_today")]
            sf.write(f"{PAGE}/{name}_{t}.wav", x, SR, subtype="PCM_24")
            lines.append(f"  {t:15s} sha1 {s}  >4k {wb[0] - wa[0]:+5.1f} >8k {wb[1] - wa[1]:+5.1f} >12k {wb[2] - wa[2]:+5.1f}"
                         f"  {raw[(name, t)]:6.1f} LUFS  gain {gains[(name, t)]:+5.1f} dB  click {ck:5.1f} at {ct:5.2f} s  peak {pk:5.1f}")
        lines.append("")
    extra = os.environ.get("IV_PAGE_VERIFY_EXTRA")  # the measures and checks (diffusio_fixes_measure.py, _checks.py), as is
    if extra:
        for f in extra.split(":"):
            if os.path.isfile(f):
                lines += ["", open(f).read().rstrip()]
    lines.append("problems: " + ("none" if not bad else "; ".join(bad)))
    open(f"{PAGE}/_verify.txt", "w").write("\n".join(lines) + "\n")
    shutil.copy(os.path.join(HERE, "diffusio_fixes_README.txt"), PAGE + "/README.txt")
    subprocess.run([sys.executable, os.path.join(p3.REPO_, "tools/review/make_review.py"), PAGE, "--title",
                    "Diffusio: fixes for the rack notes", "--level-match"], check=True)
    print("problems:", bad or "none")
    print("Wrote", PAGE)
