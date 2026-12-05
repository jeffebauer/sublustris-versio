#!/usr/bin/env python3
"""Checks for the Diffusio cold firmware's low end (v3's melting echoes ported: SIZE 25-300 ms, the louder left end, the half-
float line; docs/research/diffuse-2026-12-02.md "v3 cold firmware"). Reuses diffuse3_checks' measures with the new spacing.

    .venv/bin/python tools/pages/diffusio_fw_checks.py <cold iv_render> <test-build cold iv_render (bec5c54)> <scratch> [which]

gaps    a lone click, the loop alone, HALL: the repeats' spacing (the smoothed energy's autocorrelation) at SIZE 0 / noon / 1,
        DIFFUSE 0 / 0.15 / 0.3, against 25 x 12^SIZE ms.
decay   diffuse3_checks' decay at SIZE 0 / 0.5 / 1 (25 / 87 / 300 ms), DIFFUSE 0 .. 0.45: each of the first six repeats
        quieter than the last, the loop's energy falling block by block; its "-60 dB within 3 s" is printed, not judged
        (a 300 ms loop makes ten passes in 3 s).
wash    the echoes over the wash per repeat (full wet minus the loop alone), HALL, DECAY 0.6, DIFFUSE 0, SIZE 0.2 / 0.5 /
        0.85: repeats above it and within 3 dB of it, as built and with the old left end (IV_ECHO_LEFT=0.65,0.7).
comb    a click's tail (0.7-2.7 s): the tallest narrow peak at SIZE 0 (25 ms), 0.2 and 0.85, DIFFUSE 0 and 0.3, against the test
        build (DIFFUSE 0 and 0.5) and the old left end at DIFFUSE 0; +2 dB over the test build's worse allowed.
sweep   diffuse3_checks' sweeps (DIFFUSE 0 -> 0.5 -> 0, SIZE 0 -> 1 -> 0 at DIFFUSE 0) and DIFFUSE 0 -> 1 -> 0 through noon.
events  diffuse3_checks' SPACE flips and freeze / release at DIFFUSE 0 against the test build.
parity  noon and above as the test build to the bit: same_render's cases at DIFFUSE 0.5 / 0.7 / 0.9 / 1 against bec5c54.
holds   10-minute endless holds, freezes and swept holds at DIFFUSE 0, SIZE 0, 0.5 and 1 (energy_check.py's rule).
"""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "pages"))
import diffuse_fw_checks as fw  # noqa: E402
import diffuse3_checks as c3  # noqa: E402
import diffuse3_measure as m3  # noqa: E402

SR = 48000
OLD = {"IV_ECHO_LEFT": "0.65,0.7"}  # the left end as v3 / renders/diffuse4 had it
IMP = None  # the lone click (main writes it once: the threads share it)


def spacing(size):
    """DiffuseVoicing.h: kEchoShortS x (kEchoLongS / kEchoShortS)^SIZE."""
    return 0.025 * 12.0 ** size


m3.spacing = spacing


def solo(v3, sets, tmp, tag, env=None):
    out = tmp / f"{tag}.wav"
    fw.run(v3, IMP, out, sets, None, {"IV_DIFFUSE_ECHO": "2", **(env or {})})
    return fw.load(out)


def gaps(v3, tmp):
    jobs = [(s, d) for s in (0.0, 0.5, 1.0) for d in (0.0, 0.15, 0.3)]

    def one(j):
        s, d = j
        y = solo(v3, {"space": "HALL", "size": s, "era": d, "mix": 1.0, "decay": 0.6, "time": 0}, tmp, f"g_{s}_{d}")
        seg = y.mean(axis=1)[int(0.2 * SR):int(2.2 * SR)]
        w = int(0.006 * SR)
        e = np.convolve(seg ** 2, np.ones(w) / w, "same")
        e = e[: int(1.2 * SR)] - e[: int(1.2 * SR)].mean()
        ac = np.correlate(e, e, "full")[len(e) - 1:]
        T = spacing(s)
        lo, hi = (int(0.02 * SR), int(0.5 * SR)) if d == 0 else (int(0.5 * T * SR), int(1.5 * T * SR))
        return j, (lo + int(np.argmax(ac[lo:hi]))) / SR

    with ThreadPoolExecutor(fw.JOBS) as ex:
        res = list(ex.map(one, jobs))
    bad = 0
    for (s, d), g in res:
        T = spacing(s)
        good = d > 0 or abs(g - T) < 0.03 * T
        bad += not good
        print(f"gap SIZE {s} DIFFUSE {d}: {g * 1000:6.1f} ms (25 x 12^SIZE: {T * 1000:5.1f} ms)"
              + ("" if d == 0 else " (smeared: searched 0.5-1.5 x)") + f"  {'pass' if good else 'FAIL'}")
    return bad


def decay(v3, tmp):
    ip = IMP
    jobs = [(round(d, 2), s) for d in np.arange(0, 0.46, 0.05) for s in (0.0, 0.5, 1.0)]

    def one(j):
        d, s = j
        out = tmp / f"d_{d}_{s}.wav"
        fw.run(v3, ip, out, {"space": "HALL", "size": s, "mix": 1.0, "decay": 0.6, "time": 0, "era": d}, None,
               {"IV_DIFFUSE_ECHO": "2"})
        y = fw.load(out)
        T = spacing(s)
        rs = m3.repeats(y, 0.2, T, n=max(7, int(2.5 / T)))
        six = max(np.diff([r[0] for r in rs[:6]]))
        e = y.mean(axis=1) ** 2
        b0, w = int((0.2 + 0.5 * T) * SR), int(2 * T * SR)
        blk = [10 * np.log10(e[b0 + i * w:b0 + (i + 1) * w].sum() + 1e-30) for i in range((len(e) - b0) // w)]
        blk = [v for v in blk if v > blk[0] - 80.0]
        grow = max(six, max(np.diff(blk)) if len(blk) > 1 else -99.0)
        first = 10 * np.log10(np.mean(y[int((0.2 + 0.5 * T) * SR):int((0.2 + 1.5 * T) * SR)] ** 2) + 1e-30)
        return j, grow, 10 * np.log10(np.mean(y[int(3.2 * SR):] ** 2) + 1e-30) - first, bool(np.isfinite(y).all())

    with ThreadPoolExecutor(fw.JOBS) as ex:
        res = list(ex.map(one, jobs))
    bad = 0
    for s in (0.0, 0.5, 1.0):
        r = [x for x in res if x[0][1] == s]
        b = [x for x in r if not (x[3] and x[1] < 0.0)]
        bad += len(b)
        print(f"decay SIZE {s} ({spacing(s) * 1000:.0f} ms): {len(r)} DIFFUSE settings, each repeat and two-repeat block quieter than "
              f"the last (smallest drop {-max(x[1] for x in r):.1f} dB); 3.2 s after the click at worst {max(x[2] for x in r):.1f} dB under "
              f"the first repeat  {'pass' if not b else 'FAIL ' + str([x[0] for x in b])}")
    return bad


def wash(v3, tmp):
    jobs = [(s, who) for s in (0.2, 0.5, 0.85) for who in ("new", "old")]

    def one(j):
        s, who = j
        sets = {"space": "HALL", "size": s, "era": 0.0, "mix": 1.0, "decay": 0.6, "time": 0, "drift": 0.5, "tone": 0.5}
        env = OLD if who == "old" else {}
        out = tmp / f"w_{s}_{who}.wav"
        fw.run(v3, IMP, out, sets, None, {"IV_DIFFUSE_ECHO": "1", **env})
        full = fw.load(out).mean(axis=1)
        alone = solo(v3, sets, tmp, f"w_{s}_{who}_solo", env).mean(axis=1)
        tank = full - alone
        T = spacing(s)
        rows = []
        for k in range(1, 30):
            a, b = int((0.2 + (k - 0.5) * T) * SR), int((0.2 + (k + 0.5) * T) * SR)
            if b > len(full):
                break
            rows.append(10 * np.log10(((alone[a:b] ** 2).sum() + 1e-30) / ((tank[a:b] ** 2).sum() + 1e-30)))
        above = next((i for i, r in enumerate(rows) if r < 0), len(rows))
        near = next((i for i, r in enumerate(rows) if r < -3), len(rows))
        return j, above, near, rows[:7], 20 * np.log10(np.abs(full).max())

    with ThreadPoolExecutor(fw.JOBS) as ex:
        res = dict((r[0], r[1:]) for r in ex.map(one, jobs))
    tot = {"new": [0, 0], "old": [0, 0]}
    for s in (0.2, 0.5, 0.85):
        for who in ("old", "new"):
            above, near, rows, peak = res[(s, who)]
            tot[who][0] += above
            tot[who][1] += near
            print(f"wash HALL SIZE {s} ({spacing(s) * 1000:.0f} ms) {'as built ' if who == 'new' else 'old left'}: {above} repeats above the "
                  f"wash, {near} within 3 dB; peak {peak:.1f} dBFS | " + " ".join(f"{r:+.1f}" for r in rows))
    print(f"wash: above {tot['old'][0]} -> {tot['new'][0]} (x{tot['new'][0] / max(1, tot['old'][0]):.2f}), within 3 dB "
          f"{tot['old'][1]} -> {tot['new'][1]} (x{tot['new'][1] / max(1, tot['old'][1]):.2f})")
    return 0


def comb(v3, test, tmp):
    ip = IMP
    jobs = []
    for sp in fw.SPACES:
        for s in (0.0, 0.2, 0.85):
            jobs += [(sp, s, "v3", 0.0), (sp, s, "v3", 0.3), (sp, s, "old", 0.0), (sp, s, "test", 0.0), (sp, s, "test", 0.5)]

    def one(j):
        sp, s, who, d = j
        out = tmp / f"c_{sp}_{s}_{who}_{d}.wav"
        sets = {"space": sp, "size": s, "mix": 1.0, "decay": 0.6, "time": 0, "era": d}
        if who == "test":
            fw.run(test, ip, out, sets, None, {})
        else:
            fw.run(v3, ip, out, sets, None, {"IV_DIFFUSE_ECHO": "1", **(OLD if who == "old" else {})})
        return j, m3.tallest_peak(fw.load(out))

    with ThreadPoolExecutor(fw.JOBS) as ex:
        res = dict(ex.map(one, jobs))
    bad = 0
    for sp in fw.SPACES:
        for s in (0.0, 0.2, 0.85):
            t0, t5, old = res[(sp, s, "test", 0.0)], res[(sp, s, "test", 0.5)], res[(sp, s, "old", 0.0)]
            ref = max(t0[0], t5[0])
            for d in (0.0, 0.3):
                pk, f = res[(sp, s, "v3", d)]
                good = pk <= ref + 2.0
                bad += not good
                print(f"comb {sp:8s} SIZE {s} ({spacing(s) * 1000:.0f} ms) DIFFUSE {d}: tallest peak {pk:4.1f} dB at {f:6.0f} Hz "
                      f"(test build 0 / 0.5: {t0[0]:4.1f} at {t0[1]:5.0f} / {t5[0]:4.1f}"
                      + (f"; old left end {old[0]:4.1f} at {old[1]:5.0f} Hz" if d == 0 else "") + f")  {'pass' if good else 'FAIL'}")
    return bad


def sweep(v3, test, tmp):
    bad = c3.sweep(v3, test, tmp)
    # through noon: DIFFUSE 0 -> 1 -> 0 (the echoes hand over to the cloud and back)
    stims = {"chord": tmp / "chord.wav", "02_hits": fw.STIM / "02_hits.wav", "08_held_tones": fw.STIM / "08_held_tones.wav"}
    dsw = c3.bp("era", [(0, 0), (2, 0), (12, 1), (22, 0)])
    jobs = [(st, sp, size, d) for st in stims for sp in fw.SPACES for size in (0.0, 0.85) for d in (None, 0.0, 0.5, 1.0)]

    def one(j):
        st, sp, size, d = j
        out = tmp / f"n_{st}_{sp}_{size}_{d}.wav"
        fw.run(v3, stims[st], out, {"space": sp, "mix": 1.0, "decay": 0.75, "size": size},
               dsw if d is None else c3.bp("era", [(0, d), (30, d)]), c3.ECHO)
        y = fw.load(out)
        t1 = min(22.0, len(y) / SR - 0.1)
        return j, fw.audible_clicks(y, 2.5, t1), fw.level_steps(y[: int(t1 * SR)]), bool(np.isfinite(y).all())

    with ThreadPoolExecutor(fw.JOBS) as ex:
        res = {r[0]: r[1:] for r in ex.map(one, jobs)}
    for st in stims:
        for sp in fw.SPACES:
            for size in (0.0, 0.85):
                (ck, at, under), step, ok = res[(st, sp, size, None)]
                cref = max(res[(st, sp, size, d)][0][0] for d in (0.0, 0.5, 1.0))
                sref = max(res[(st, sp, size, d)][1] for d in (0.0, 0.5, 1.0))
                good = ok and ck <= cref + 3.0 and step <= sref + 1.0
                bad += not good
                print(f"DIFFUSE 0-1-0 {st:13s} {sp:8s} SIZE {size}: click {ck:5.1f} dB at {at:6.3f} s, {under:4.1f} dB under "
                      f"(stills {cref:5.1f})  step {step:4.1f} dB (stills {sref:4.1f})  {'pass' if good else 'FAIL'}")
    return bad


def holds(v3, tmp):
    bad = 0
    import diffuse3_checks as c  # its holds at SIZE 0.5; here at SIZE 0 and 1 too
    c.JOBS = min(c.JOBS, 6)  # ten-minute WAVs are ~240 MB each: six at a time
    for s in (0.0, 0.5, 1.0):
        print(f"holds at SIZE {s} ({spacing(s) * 1000:.0f} ms):")
        sub = tmp / f"holds_{s}"
        sub.mkdir(exist_ok=True)
        orig = fw.run

        def run_at(exe, stim, out, sets, auto=None, env_extra=None, _s=s):
            sets = dict(sets)
            if "size" in sets:
                sets["size"] = _s
            return orig(exe, stim, out, sets, auto, env_extra)

        fw.run = run_at
        try:
            bad += c.holds(v3, sub)
        finally:
            fw.run = orig
    return bad


def parity(v3, test, tmp):
    """Noon and above, as the test build to the bit: same_render's cases (their own era settings replaced by d, the era sweep
    left out) at DIFFUSE 0.5 / 0.7 / 0.9 / 1, this build against bec5c54's cold renderer, byte for byte."""
    stim = tmp / "same_stim.wav"
    fw.same.write_stimulus(str(stim))
    jobs = [(d, name, {**sets, "era": d}, auto, block) for d in (0.5, 0.7, 0.9, 1.0)
            for name, sets, auto, block in fw.same.cases() if "erasweep" not in name]

    def one(j):
        d, name, sets, auto, block = j
        a, b = tmp / f"p_{name}_{d}.test.wav", tmp / f"p_{name}_{d}.v3.wav"
        for exe, out in ((test, a), (v3, b)):
            cmd = [str(exe), str(stim), str(out), "--block", str(block)]
            for k, v in sets.items():
                cmd += ["--set", f"{k}={v}"]
            if auto:
                ap = str(out) + ".auto.json"
                with open(ap, "w") as f:
                    json.dump(auto, f)
                cmd += ["--auto", ap]
            r = subprocess.run(cmd, capture_output=True, text=True, env={k: v for k, v in os.environ.items() if not k.startswith("IV_")})
            if auto:
                os.unlink(ap)
            if r.returncode:
                return d, name, "error", r.stderr[-200:]
        verdict, detail = fw.same.compare(str(a), str(b))
        os.unlink(a)
        os.unlink(b)
        return d, name, verdict, detail

    with ThreadPoolExecutor(fw.JOBS) as ex:
        res = list(ex.map(one, jobs))
    bad = 0
    for d in (0.5, 0.7, 0.9, 1.0):
        rows = [r for r in res if r[0] == d]
        nd = [r for r in rows if r[2] != "same"]
        bad += len(nd)
        print(f"parity with the test build at DIFFUSE {d}: SAME {len(rows) - len(nd)}/{len(rows)}")
        for r in nd:
            print(f"   {r[2]} {r[1]}: {r[3]}")
    return bad


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        raise SystemExit(2)
    v3, test, tmp = (Path(a).resolve() for a in sys.argv[1:4])
    which = sys.argv[4] if len(sys.argv) > 4 else "all"
    tmp.mkdir(parents=True, exist_ok=True)
    m3.R = str(v3)
    global IMP
    IMP = c3.impulse(tmp)
    fw.chord(tmp / "chord.wav")
    bad = 0
    for name, f, args in (("parity", parity, (v3, test, tmp)), ("gaps", gaps, (v3, tmp)), ("decay", decay, (v3, tmp)), ("wash", wash, (v3, tmp)),
                          ("comb", comb, (v3, test, tmp)), ("sweep", sweep, (v3, test, tmp)),
                          ("events", c3.events, (v3, test, tmp)), ("holds", holds, (v3, tmp))):
        if which in (name, "all"):
            bad += f(*args)
    print("diffusio_fw_checks:", "pass" if bad == 0 else f"{bad} failure(s)")
    raise SystemExit(1 if bad else 0)


if __name__ == "__main__":
    main()
