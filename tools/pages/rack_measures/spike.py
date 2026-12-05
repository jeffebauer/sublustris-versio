"""Spike measure per candidate: plucks/stabs of one pitch (E2-G4) x4 at -4 dBFS into HALL NATURAL BLEND 1.
usage: spike.py name 'ENV=val;ENV2=val' [grid]   -> one summary line + json"""
import sys, os, json, itertools, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ivrun
from ivrun import render, db, TMP
from multiprocessing import Pool
FIX = ivrun.S  # the meter build (build_meter.sh) and the results live in IV_MEASURE_DIR
ivrun.BIN["fix"] = FIX + "/iv_meter_cold"
SIZES = [0.0, 0.1, 0.25, 0.5]; DIFFS = [0.0, 0.1]; DECAYS = [0.5, 0.8]; DEPTHS = [0.1]
PITCHES = range(40, 68)

def one(job):
    ver, env, kind, m, size, diff, decay, depth = job
    p = dict(space="HALL", attack="NATURAL", mix=1.0, tone=0.5, drift=0.3, size=size, era=diff, decay=decay, time=depth)
    out, lim, lev = render(ver, f"{TMP}/mat/{kind}_{m}.wav", p, env)
    gr = -db(lim)
    pk = float(db(np.abs(out).max()))
    return (kind, m, size, diff, decay, depth), dict(gr=float(gr.max()), pre=pk + float(gr.max()), red=float(np.mean(gr >= 0.5) * 100),
                                                     rms=float(db(np.sqrt(np.mean(out ** 2)))))

if __name__ == "__main__":
    name, envs = sys.argv[1], sys.argv[2]
    ver = "v1086" if name == "v1086" else "fix"
    env = dict(kv.split("=", 1) for kv in envs.split(";") if kv)
    diffs = [0.0] if ver == "v1086" else DIFFS
    jobs = [(ver, env, k, m, s, d, dc, dp) for k, m, s, d, dc, dp in itertools.product(["pluck", "stab"], PITCHES, SIZES, diffs, DECAYS, DEPTHS)]
    with Pool(10) as pool:
        res = dict(pool.map(one, jobs, chunksize=8))
    json.dump({"|".join(map(str, k)): v for k, v in res.items()}, open(f"{FIX}/spike_{name}.json", "w"))
    allv = list(res.values())
    line = f"{name:14s} GR max {max(v['gr'] for v in allv):4.1f}  red max {max(v['red'] for v in allv):5.1f}%  red mean {np.mean([v['red'] for v in allv]):5.2f}%"
    for s in SIZES:
        for d in diffs:
            vv = [v for k, v in res.items() if k[2] == s and k[3] == d and k[0] == "stab"]
            pre = [v['pre'] for v in vv]
            line += f" | S{s} D{d} stab pre {np.median(pre):+4.1f}/{max(pre):+4.1f} red {max(v['red'] for v in vv):4.1f}/{np.mean([v['red'] for v in vv]):4.1f} GR {max(v['gr'] for v in vv):3.1f} rms {np.median([v['rms'] for v in vv]):+5.1f}"
    print(line)
