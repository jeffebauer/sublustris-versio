#!/usr/bin/env python3
"""Checks for SIZE's crossfade in the Diffusio echoes (proto/diffusio-fw5; docs/research/diffusio-size-crossfade-2026-12-03.md):
a SIZE turn at low DIFFUSE now crossfades two read heads (no pitch) instead of e8f5253's glide (the repeats bent in pitch).

identity  the new cold Renderer with IV_ECHO_GLIDE=1 against e8f5253's cold Renderer: same_render's cases at their own DIFFUSE
          and at 0 / 0.1 / 0.25, plus S1's SIZE sweeps and T2's TONE sweeps (diffusio_fw4_checks' set), byte for byte.
still     the new cold Renderer unset against e8f5253's on the same set's cases where SIZE never moves (no fade ever starts,
          so they must match to the bit).
noise     the module's pot noise (+-0.0002 of SIZE's travel, a new value every 1 ms block, as the lap adds it) on a resting
          SIZE, every SPACE, SIZE 0 / 0.3 / 0.6 / 1, DIFFUSE 0: no crossfade may start (IV_ECHO_COUNT); then a turn followed by
          8 s of noisy rest must start no more fades than the same turn without noise, plus one.
clicks    1 ms frames above 3 kHz, each against its neighbours (2-4 ms away), only frames within 40 dB of the loudest: SIZE
          gestures (a slow turn, a fast turn, a jump, nudges, a long sweep that retargets fade after fade) x PLATE / HALL /
          CANYON x DIFFUSE 0 / 0.25 x hits / held tones, glide against crossfades of 70 and 220 ms. Fails if a crossfade's
          worst frame is over 12 dB and 6 dB worse than the glide's on the same render.
energy    the same grid's SIZE gestures plus held SIZE sweeps at DECAY 0.95 and endless (1.0): the level in 0-4 / 4-8 / 8-20 s
          against the glide's, and endless DECAY with SIZE swept back and forth for 60 s (fade after fade): the last 10 s
          may not be more than 1 dB over the glide's, nor rise from 10-20 s more than 1 dB more than the glide's does.
solo      the click check on the echo loop alone (IV_DIFFUSE_ECHO=2), so the tank's own SIZE move can't hide or add frames.
holds     ten minutes of endless DECAY at DIFFUSE 0 / 0.25 with SIZE swept 0 -> 1 -> 0 every 40 s, every SPACE: the 1-10 min
          windows' spread under 3 dB and never over minute 1 by 1 dB, as diffusio_fixes_checks' holds.

Usage: <main>/.venv/bin/python tools/pages/diffusio_xfade_checks.py <new cold iv_render> <e8f5253's cold iv_render> <tmp dir>
       [identity|still|noise|clicks|solo|energy|holds|all]
"""
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "pages"))
import diffuse_fw_checks as fw  # noqa: E402  (load, STIM, JOBS)
import diffuse3_checks as c3  # noqa: E402  (bp)
import diffusio_fixes_checks as dfx  # noqa: E402  (run: a clean IV_ environment)
import diffusio_fw4_checks as f4  # noqa: E402  (cases, compare)

SR = 48000
SPACES = ("PLATE", "HALL", "MASSIVE")
GLIDE = {"IV_ECHO_GLIDE": "1"}
FADES = {"x70": {"IV_ECHO_XFADE": "70"}, "x220": {"IV_ECHO_XFADE": "220"}}


def gestures():
    """SIZE gestures (name, automation), each over 14 s."""
    bp = c3.bp
    g = [("slow turn", bp("size", [(0, 0.2), (3, 0.2), (9, 0.8), (14, 0.8)])),
         ("fast turn", bp("size", [(0, 0.1), (3, 0.1), (3.6, 0.7), (8, 0.7), (8.6, 0.25), (14, 0.25)])),
         ("jump", bp("size", [(0, 0.15), (4, 0.15), (4.01, 0.9), (9, 0.9), (9.01, 0.3), (14, 0.3)])),
         ("nudges", bp("size", [(0, 0.5), (3, 0.5), (3.2, 0.52), (5, 0.52), (5.2, 0.505), (7, 0.505), (7.2, 0.53),
                                (9, 0.53), (9.2, 0.49), (14, 0.49)])),
         ("long sweep", bp("size", [(0, 0.0), (2, 0.0), (12, 1.0), (14, 1.0)]))]
    return g


def clicks_db(y, floor_db=40.0):
    """The worst 1 ms frame above 3 kHz against its neighbours (dB) and its time, frames within floor_db of the loudest."""
    X = np.fft.rfft(y.mean(axis=1))
    X[np.fft.rfftfreq(len(y), 1 / SR) < 3000.0] = 0
    h = np.fft.irfft(X, len(y))
    n = len(h) // 48
    e = (h[:n * 48].reshape(n, 48) ** 2).mean(axis=1)
    near = sum(np.roll(e, k) for k in (4, 3, 2, -2, -3, -4)) / 6.0
    idx = np.arange(200, n - 5)
    idx = idx[e[idx] > e.max() * 10 ** (-floor_db / 10)]
    if len(idx) == 0:
        return 0.0, 0.0
    r = 10 * np.log10(e[idx] / (near[idx] + 1e-30))
    i = int(np.argmax(r))
    return float(r[i]), idx[i] / 1000.0


def identity(new, old, tmp):
    return f4.compare_runs(old, {}, new, GLIDE, tmp, "identity: IV_ECHO_GLIDE=1 against e8f5253")


def still(new, old, tmp):
    stim, jobs = f4.cases(tmp)
    moving = lambda a: a and any(b.get("key") == "size" for b in a.get("breakpoints", []))  # noqa: E731
    jobs = [j for j in jobs if not moving(j[3])]

    def one(j):
        name, p, s, auto, block = j
        tag = abs(hash(name))
        a, b = tmp / f"s_{tag}.a.wav", tmp / f"s_{tag}.b.wav"
        dfx.run(old, p, a, s, auto, {}, block)
        dfx.run(new, p, b, s, auto, {}, block)
        v, d = f4.same.compare(str(a), str(b))
        a.unlink()
        b.unlink()
        return name, v, d

    with ThreadPoolExecutor(fw.JOBS) as ex:
        res = list(ex.map(one, jobs))
    stim.unlink()
    nd = [(n, d) for n, v, d in res if v != "same"]
    print(f"still (SIZE never moves; the crossfade as built against e8f5253): SAME {len(res) - len(nd)}/{len(res)}")
    for n, d in nd[:20]:
        print(f"  DIFFER {n}: {d}")
    return len(nd)


def fades(stderr):
    m = re.search(r"IV_ECHO_COUNT: (\d+) echo crossfades", stderr)
    return int(m.group(1)) if m else -1


def noisy(points, seconds, amp, seed):
    """Breakpoints every 1 ms through the piecewise-linear points, plus uniform noise of +-amp."""
    rng = np.random.default_rng(seed)
    t = np.arange(0, seconds, 0.001)
    v = np.interp(t, [p[0] for p in points], [p[1] for p in points]) + rng.uniform(-amp, amp, len(t))
    return c3.bp("size", list(zip(t, np.clip(v, 0, 1))))


def noise(new, old, tmp):
    stim = fw.STIM / "08_held_tones.wav"
    jobs = []
    for sp in SPACES:
        for sz in (0.0, 0.3, 0.6, 1.0):
            jobs.append(("rest", sp, sz, noisy([(0, sz), (12, sz)], 12, 0.0002, int(sz * 10) + len(sp))))
        for sz, to in ((0.2, 0.7), (0.8, 0.35)):
            pts = [(0, sz), (2, sz), (3, to), (12, to)]
            jobs.append(("turn+noise", sp, f"{sz}->{to}", noisy(pts, 12, 0.0002, 5 + len(sp))))
            jobs.append(("turn", sp, f"{sz}->{to}", c3.bp("size", pts)))

    def one(j):
        kind, sp, sz, auto = j
        out = tmp / f"n_{kind}_{sp}_{sz}.wav".replace(">", "")
        err = dfx.run(new, stim, out, start({"space": sp, "mix": 1.0, "decay": 0.75, "era": 0.0, "time": 0.1}, auto),
                      auto, {"IV_ECHO_COUNT": "1", "IV_ECHO_XFADE": "70"})
        out.unlink()
        return j[:3], fades(err)

    with ThreadPoolExecutor(fw.JOBS) as ex:
        res = dict(ex.map(one, jobs))
    bad = 0
    for (kind, sp, sz), n in res.items():
        if kind == "rest":
            ok = n == 0
            print(f"noise rest   {sp:8s} SIZE {sz}: {n} fades  {'pass' if ok else 'FAIL'}")
            bad += not ok
        elif kind == "turn+noise":
            ref = res[("turn", sp, sz)]
            ok = 0 <= n <= ref + 1
            print(f"noise turn   {sp:8s} SIZE {sz}: {n} fades with the noise, {ref} without  {'pass' if ok else 'FAIL'}")
            bad += not ok
    return bad


def start(sets, auto):
    """The sets with SIZE at the automation's first value (the render starts there: no move from the default SIZE)."""
    b = [x for x in (auto or {}).get("breakpoints", []) if x["key"] == "size"]
    return {**sets, "size": b[0]["value"]} if b else sets


def render_set(exe, stim, sets, auto, env, tag, tmp):
    out = tmp / f"c_{tag}.wav"
    err = dfx.run(exe, stim, out, start(sets, auto), auto, {**env, "IV_ECHO_COUNT": "1"})
    return fw.load(out), fades(err)


def clicks(new, old, tmp):
    st = {"hits": fw.STIM / "02_hits.wav", "held": fw.STIM / "08_held_tones.wav"}
    vers = {"glide": GLIDE, **FADES}
    jobs = [(g, sp, d, s) for g, _ in gestures() for sp in SPACES for d in (0.0, 0.25) for s in st]
    G = dict(gestures())

    def one(j):
        g, sp, d, s = j
        sets = {"space": sp, "mix": 1.0, "decay": 0.75, "era": d, "attack": "NATURAL", "time": 0.1}
        r = {}
        for v, env in vers.items():
            y, nf = render_set(new, st[s], sets, G[g], env, f"{abs(hash(j))}_{v}", tmp)
            r[v] = clicks_db(y) + (nf,)
        return j, r

    with ThreadPoolExecutor(fw.JOBS) as ex:
        res = list(ex.map(one, jobs))
    bad = 0
    worst = {v: (-99.0, None) for v in vers}
    for j, r in res:
        for v in vers:
            if r[v][0] > worst[v][0]:
                worst[v] = (r[v][0], j, r[v][1])
        for v in FADES:
            if r[v][0] > max(12.0, r["glide"][0] + 6.0):
                bad += 1
                print(f"  FLAG {j} {v}: click frame {r[v][0]:.1f} dB at {r[v][1]:.2f} s (glide {r['glide'][0]:.1f})")
    fades_n = {v: sum(r[v][2] for _, r in res) for v in FADES}
    print(f"clicks: {len(res)} renders a version; the worst frame: " + "; ".join(
        f"{v} {w[0]:.1f} dB ({w[1][0]} {w[1][1]} DIFFUSE {w[1][2]} {w[1][3]} at {w[2]:.2f} s)" for v, w in worst.items()))
    print("clicks: crossfades started across the grid: " + ", ".join(f"{v} {n}" for v, n in fades_n.items()))
    for g, _ in gestures():
        row = [r for j, r in res if j[0] == g]
        print(f"  {g:11s} worst " + "  ".join(f"{v} {max(x[v][0] for x in row):5.1f}" for v in vers)
              + "   fades a render " + "  ".join(f"{v} {np.mean([x[v][2] for x in row]):4.1f}" for v in FADES))
    return bad


def solo(new, old, tmp):
    """The click check on the echo loop alone (IV_DIFFUSE_ECHO=2: the tank muted), so the tank's own SIZE move (HALL's and
    PLATE's line crossfades, ADR 0025) can't hide or add frames: DIFFUSE 0, every gesture, hits and held tones."""
    st = {"hits": fw.STIM / "02_hits.wav", "held": fw.STIM / "08_held_tones.wav"}
    vers = {"glide": GLIDE, **FADES}
    G = dict(gestures())
    jobs = [(g, s, v) for g in G for s in st for v in vers]

    def one(j):
        g, s, v = j
        sets = {"space": "HALL", "mix": 1.0, "decay": 0.75, "era": 0.0, "attack": "NATURAL", "time": 0.1}
        y, _ = render_set(new, st[s], sets, G[g], {**vers[v], "IV_DIFFUSE_ECHO": "2"}, f"solo{abs(hash(j))}", tmp)
        return j, clicks_db(y)

    with ThreadPoolExecutor(fw.JOBS) as ex:
        res = dict(ex.map(one, jobs))
    bad = 0
    for g in G:
        w = {v: max(res[(g, s, v)][0] for s in st) for v in vers}
        flag = [v for v in FADES if w[v] > max(12.0, w["glide"] + 6.0)]
        bad += len(flag)
        print(f"solo clicks {g:11s} " + "  ".join(f"{v} {w[v]:5.1f}" for v in vers) + ("  FLAG " + ",".join(flag) if flag else ""))
    return bad


def lvl(y, a, b):
    return 10 * np.log10(np.mean(y[int(a * SR):int(b * SR)] ** 2) + 1e-20)


def energy(new, old, tmp):
    held = fw.STIM / "08_held_tones.wav"
    rng = np.random.default_rng(3)
    burst = tmp / "burst.wav"
    x = np.zeros((int(70 * SR), 2))
    x[: 2 * SR] = 0.25 * rng.uniform(-1, 1, (2 * SR, 2))
    sf.write(str(burst), x.astype(np.float32), SR, subtype="FLOAT")
    vers = {"glide": GLIDE, **FADES, "x70pow": {"IV_ECHO_XFADE": "70,1"}}
    jobs = []
    G = dict(gestures())
    for sp in SPACES:
        for d in (0.0, 0.25):
            for g in G:
                jobs.append(("held", sp, d, 0.75, g))
            # endless with SIZE swept back and forth for 60 s (fade after fade), on a 2 s burst
            for dc in (0.95, 1.0):
                jobs.append(("burst", sp, d, dc, "see-saw"))
    saw = c3.bp("size", [(t, 0.1 if (t // 5) % 2 == 0 else 0.9) for t in range(0, 71, 5)])

    def one(j):
        kind, sp, d, dc, g = j
        sets = {"space": sp, "mix": 1.0, "decay": dc, "era": d, "attack": "NATURAL", "time": 0.1}
        r = {}
        for v, env in vers.items():
            if kind == "held":
                y, _ = render_set(new, held, sets, G[g], env, f"e{abs(hash(j))}_{v}", tmp)
                r[v] = [lvl(y, 0, 4), lvl(y, 4, 8), lvl(y, 8, 14)]
            else:
                y, _ = render_set(new, burst, sets, saw, env, f"e{abs(hash(j))}_{v}", tmp)
                r[v] = [lvl(y, 10, 20), lvl(y, 30, 40), lvl(y, 60, 70)]
        return j, r

    with ThreadPoolExecutor(fw.JOBS) as ex:
        res = list(ex.map(one, jobs))
    burst.unlink()
    bad = 0
    for v in vers:
        if v == "glide":
            continue
        dh = [r[v][k] - r["glide"][k] for j, r in res if j[0] == "held" for k in range(3)]
        db = [r[v][2] - r["glide"][2] for j, r in res if j[0] == "burst"]
        rise = [(r[v][2] - r[v][0]) - (r["glide"][2] - r["glide"][0]) for j, r in res if j[0] == "burst"]
        print(f"energy {v:6s}: held tones through the SIZE gestures {min(dh):+.2f} .. {max(dh):+.2f} dB against the glide; "
              f"see-saw 60-70 s {min(db):+.2f} .. {max(db):+.2f} dB against the glide, its rise from 10-20 s against the glide's "
              f"{min(rise):+.2f} .. {max(rise):+.2f} dB")
        if v != "x70pow":
            for j, r in res:
                # (the tank's own level moves with the see-saw's SIZE, the glide's as much: against the glide's rise)
                if j[0] == "burst" and (r[v][2] - r["glide"][2] > 1.0
                                        or (r[v][2] - r[v][0]) - (r["glide"][2] - r["glide"][0]) > 1.0):
                    bad += 1
                    print(f"  FAIL {j} {v}: 10-20 s {r[v][0]:.1f}, 60-70 s {r[v][2]:.1f} (glide {r['glide'][2]:.1f})")
    # the dip/bump of a single crossfade: a held tone, one jump at DIFFUSE 0, the level over the fade against before/after
    return bad


def holds(new, old, tmp):
    rng = np.random.default_rng(7)
    hold = tmp / "hold.wav"
    h = np.zeros((int(620 * SR), 2))
    h[: int(20 * SR)] = 0.3 * rng.uniform(-1, 1, (int(20 * SR), 1))
    sf.write(str(hold), h.astype(np.float32), SR, subtype="FLOAT")
    saw = c3.bp("size", [(0, 0.0)] + [(20 + 20 * k, 0.0 if k % 2 == 0 else 1.0) for k in range(31)])  # 0 -> 1 -> 0 / 40 s
    jobs = [(sp, d, v) for sp in SPACES for d in (0.0, 0.25) for v in ("glide", "x70", "x220")]
    vers = {"glide": GLIDE, **FADES}

    def one(j):
        sp, d, v = j
        sets = {"space": sp, "mix": 1.0, "era": d, "decay": 1.0, "attack": "NATURAL", "time": 0.1}
        out = tmp / ("h_" + "_".join(map(str, j)) + ".wav")
        dfx.run(new, hold, out, start(sets, saw), saw, vers[v])
        y = fw.load(out)
        w = [20 * np.log10(np.sqrt(np.mean(y[n: n + 10 * SR] ** 2)) + 1e-12) for n in range(0, len(y) - 10 * SR + 1, 10 * SR)]
        return j, w[6], min(w[6:]), max(w[6:]), w[-1], bool(np.isfinite(y).all())

    with ThreadPoolExecutor(6) as ex:  # ten-minute WAVs are ~240 MB each
        res = list(ex.map(one, jobs))
    hold.unlink()
    bad = 0
    for (sp, d, v), first, lo, hi, last, ok in res:
        good = ok and hi - lo < 3.0 and hi <= first + 1.0 and lo > -60.0
        bad += (not good) and v != "glide"
        print(f"hold endless, SIZE see-saw, {v:5s} {sp:8s} DIFFUSE {d}: 1-10 min {lo:6.1f} .. {hi:6.1f} dBFS (spread "
              f"{hi - lo:4.2f} dB; minute 1 {first:6.1f}, the last 10 s {last:6.1f})  {'pass' if good else 'FAIL'}")
    return bad


def main():
    new, old, tmp = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    tmp.mkdir(parents=True, exist_ok=True)
    what = sys.argv[4] if len(sys.argv) > 4 else "all"
    steps = {"identity": identity, "still": still, "noise": noise, "clicks": clicks, "solo": solo, "energy": energy, "holds": holds}
    bad = 0
    for k, f in steps.items():
        if what in (k, "all"):
            bad += f(new, old, tmp)
    print("problems:", bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
