#!/usr/bin/env python3
"""Checks for renders/diffuse4 (v3's melt at closer spacings, IV_ECHO_MS; docs/research/diffuse-2026-12-02.md "Version 3").

    .venv/bin/python tools/pages/diffuse4_checks.py <v3 iv_render> <af040bf iv_render> <test-build iv_render> <scratch> [which]

decay   the loop alone after a lone click at 25 / 35 / 45 / 60 ms and DIFFUSE 0 .. 0.45 (every 0.05): each of the first six
        repeats quieter than the last, the energy in two-repeat blocks falling (to -80 dB), -60 dB within 3 s.
comb    a click's tail (0.7-2.7 s, full wet), HALL / PLATE / CANYON at SIZE noon: the tallest narrow peak over its sixth-octave
        median at each spacing (DIFFUSE 0 and 0.15; 60 ms is af040bf's loop at its shortest), against af040bf with the same
        tank (SIZE noon: 107 ms) and the test build at DIFFUSE 0 and 0.5; +2 dB over the worst of those allowed.
holds   at 25 ms, DIFFUSE 0: 10-minute endless holds and a 10-minute freeze in PLATE, HALL, CANYON (energy_check.py's rule).
"""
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
MS = (25, 35, 45, 60)


def env(ms, solo=False):
    return {"IV_DIFFUSE_ECHO": "2" if solo else "1", "IV_ECHO_MS": str(ms)}


def decay(v3, tmp):
    ip = c3.impulse(tmp)
    jobs = [(ms, round(d, 2)) for ms in MS for d in np.arange(0, 0.46, 0.05)]

    def one(j):
        ms, d = j
        out = tmp / f"d4_{ms}_{d}.wav"
        fw.run(v3, ip, out, {"space": "HALL", "size": 0.5, "mix": 1.0, "decay": 0.6, "time": 0, "era": d}, None, env(ms, True))
        y = fw.load(out)
        T = ms / 1000
        rs = m3.repeats(y, 0.2, T, n=6)
        six = max(np.diff([r[0] for r in rs]))
        e = y.mean(axis=1) ** 2
        b0, w = int((0.2 + 0.5 * T) * SR), int(2 * T * SR)
        blk = [10 * np.log10(e[b0 + i * w:b0 + (i + 1) * w].sum() + 1e-30) for i in range((len(e) - b0) // w)]
        blk = [v for v in blk if v > blk[0] - 80.0]
        first = 10 * np.log10(np.mean(y[int((0.2 + 0.5 * T) * SR):int((0.2 + 1.5 * T) * SR)] ** 2) + 1e-30)
        return j, max(six, max(np.diff(blk))), 10 * np.log10(np.mean(y[int(3.2 * SR):] ** 2) + 1e-30) - first, bool(np.isfinite(y).all())

    with ThreadPoolExecutor(fw.JOBS) as ex:
        res = list(ex.map(one, jobs))
    bad = 0
    for ms in MS:
        r = [x for x in res if x[0][0] == ms]
        b = [x for x in r if not (x[3] and x[1] < 0 and x[2] < -60)]
        bad += len(b)
        print(f"decay {ms} ms: {len(r)} DIFFUSE settings, smallest drop {-max(x[1] for x in r):.1f} dB, 3.2 s after the click at worst "
              f"{max(x[2] for x in r):.1f} dB under the first repeat  {'pass' if not b else 'FAIL ' + str([x[0] for x in b])}")
    return bad


def comb(v3, ref, test, tmp):
    ip = c3.impulse(tmp)
    jobs = []
    for sp in fw.SPACES:
        jobs += [(sp, "v3", ms, d) for ms in MS for d in (0.0, 0.15)]
        jobs += [(sp, "af040bf", 107, 0.0), (sp, "test", None, 0.0), (sp, "test", None, 0.5)]

    def one(j):
        sp, who, ms, d = j
        out = tmp / f"c4_{sp}_{who}_{ms}_{d}.wav"
        sets = {"space": sp, "size": 0.5, "mix": 1.0, "decay": 0.6, "time": 0, "era": d}
        if who == "v3":
            fw.run(v3, ip, out, sets, None, env(ms))
        elif who == "af040bf":
            fw.run(ref, ip, out, sets, None, {"IV_DIFFUSE_ECHO": "1"})  # the same tank (SIZE noon), its 107 ms
        else:
            fw.run(test, ip, out, sets, None, {})
        return j, m3.tallest_peak(fw.load(out))

    with ThreadPoolExecutor(fw.JOBS) as ex:
        res = dict(ex.map(one, jobs))
    bad = 0
    for sp in fw.SPACES:
        a = res[(sp, "af040bf", 107, 0.0)]
        t0, t5 = res[(sp, "test", None, 0.0)], res[(sp, "test", None, 0.5)]
        ref = max(a[0], t0[0], t5[0])
        print(f"comb {sp:8s} refs: af040bf (SIZE noon, 107 ms) {a[0]:4.1f} dB at {a[1]:5.0f} Hz, test build 0 {t0[0]:4.1f}, 0.5 {t5[0]:4.1f}")
        for ms in MS:
            for d in (0.0, 0.15):
                pk, f = res[(sp, "v3", ms, d)]
                good = pk <= ref + 2.0
                bad += not good
                print(f"comb {sp:8s} {ms} ms DIFFUSE {d}: tallest peak {pk:4.1f} dB at {f:6.0f} Hz  {'pass' if good else 'FAIL'}")
    return bad


def holds(v3, tmp):
    c3.ECHO = env(25)
    return c3.holds(v3, tmp)


def main():
    v3, ref, test, tmp = (Path(a).resolve() for a in sys.argv[1:5])
    which = sys.argv[5] if len(sys.argv) > 5 else "all"
    tmp.mkdir(parents=True, exist_ok=True)
    m3.R = str(v3)
    bad = 0
    if which in ("decay", "all"):
        bad += decay(v3, tmp)
    if which in ("comb", "all"):
        bad += comb(v3, ref, test, tmp)
    if which in ("holds", "all"):
        bad += holds(v3, tmp)
    print("diffuse4_checks:", "pass" if bad == 0 else f"{bad} failure(s)")
    raise SystemExit(1 if bad else 0)


if __name__ == "__main__":
    main()
