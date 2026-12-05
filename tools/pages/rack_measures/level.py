"""L1: the wet's loudness (BS.1770, full wet, SIZE noon, DECAY 0.6) on music, per SPACE, DIFFUSE 0 / 0.25 / noon:
A, E against v1.0.86 at WEAR 0 and noon."""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bright
from ivrun import lufs
from concurrent.futures import ThreadPoolExecutor
E = dict(kv.split("=", 1) for kv in "IV_FIX_SHORT=0.6,0.45,0.6;IV_ECHO_LEFT=0.75,0.6;IV_FIX_LP=10000,5000;IV_FIX_HIGHS=0.5;IV_FIX_AIR=1,0.8,4000,7000".split(";"))
MAT = {"stabs": bright.S + "/w/mat/stabs.wav", "plucks": bright.S + "/w/mat/plucks.wav", "guitar": bright.S + "/demo_src/07.wav",
       "pad": bright.ivrun.M + "/renders/_material/pad.wav"}
V = [("v1086 WEAR 0", bright.V1086, {}, 0.0), ("v1086 WEAR noon", bright.V1086, {}, 0.5), ("A", bright.COLD, {}, None), ("E", bright.COLD, E, None)]
def one(j):
    vn, sp, d, m = j
    _, exe, env, w = [v for v in V if v[0] == vn][0]
    sets = dict(space=bright.SPACES[sp], size=0.5, decay=0.6, mix=1.0, tone=0.5, attack="NATURAL", time=0.1, era=d if w is None else w)
    return j, lufs(bright.render(exe, MAT[m], sets, env))
jobs = [(v[0], sp, d, m) for v in V for sp in bright.SPACES for d in (0.0, 0.25, 0.5) for m in MAT if not (v[3] is not None and d != 0.5)]
os.makedirs(bright.FIX + "/tmp", exist_ok=True)
with ThreadPoolExecutor(10) as ex:
    r = dict(ex.map(one, jobs))
print("L1: wet loudness (LUFS, mean over stabs/plucks/guitar/pad), against v1.0.86 at WEAR noon (v1.0.86 is the same at every DIFFUSE)")
for sp in bright.SPACES:
    ref = np.mean([r[("v1086 WEAR noon", sp, 0.5, m)] for m in MAT])
    row = f"  {sp:7s} v1.0.86 WEAR noon {ref:6.1f} LUFS; WEAR 0 {np.mean([r[('v1086 WEAR 0', sp, 0.5, m)] for m in MAT]) - ref:+5.1f}"
    for vn in ("A", "E"):
        for d in (0.0, 0.25, 0.5):
            row += f" | {vn} D{d} {np.mean([r[(vn, sp, d, m)] for m in MAT]) - ref:+5.1f}"
    print(row)
