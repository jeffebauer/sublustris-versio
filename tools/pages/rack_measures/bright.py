"""Brightness per candidate: wet band energy (share of the total, dB) for stabs, plucks and noise bursts, per SPACE at
DIFFUSE 0.5 and 0 (SIZE 0.5, DECAY 0.7, BLEND 1, TONE noon). usage: bright.py 'name|ENV=v;ENV=v' ...  (first is the reference)"""
import sys, os, subprocess, tempfile, numpy as np, soundfile as sf
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ivrun
FIX = ivrun.S
S = ivrun.S
W = os.environ.get("IV_WORKTREE", ivrun.M)  # the checkout whose build-cold/iv_render is measured
COLD = W + "/build-cold/iv_render"
V1086 = S + "/meter/iv_meter_v1086"
MAT = {"stabs": S + "/w/mat/stabs.wav", "plucks": S + "/w/mat/plucks.wav", "noise": W + "/test_audio/stimulus/06_noise_bursts.wav"}
SPACES = {"PLATE": "PLATE", "HALL": "HALL", "CANYON": "MASSIVE"}
BANDS = [(4000, 24000), (8000, 24000), (12000, 24000)]
FS = 48000

def render(exe, inp, sets, env):
    fd, out = tempfile.mkstemp(suffix=".wav", dir=FIX + "/tmp"); os.close(fd)
    cmd = [exe, inp, out]
    for k, v in sets.items(): cmd += ["--set", f"{k}={v}"]
    e = dict(os.environ); e.update(env)
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=e)
    y, _ = sf.read(out, always_2d=True); os.unlink(out)
    return y

def bands(y):
    X = np.abs(np.fft.rfft(y.mean(1))) ** 2; f = np.fft.rfftfreq(len(y), 1 / FS)
    tot = X[f > 40].sum()
    return [10 * np.log10(X[(f >= a) & (f < b)].sum() / tot + 1e-30) for a, b in BANDS], 10 * np.log10(tot + 1e-30)

def one(job):
    name, env, sp, d, m = job
    exe = V1086 if name.startswith("v1086") else COLD
    sets = dict(space=SPACES[sp], size=0.5, decay=0.7, mix=1.0, tone=0.5, attack="NATURAL", time=0.1, era=d)
    if name.startswith("v1086"): sets["era"] = float(name.split("_")[1]) if "_" in name else 0.5
    return job[0], sp, d, m, bands(render(exe, MAT[m], sets, env))

if __name__ == "__main__":
    os.makedirs(FIX + "/tmp", exist_ok=True)
    vers = []
    for a in sys.argv[1:]:
        n, e = a.split("|", 1)
        vers.append((n, dict(kv.split("=", 1) for kv in e.split(";") if kv)))
    jobs = [(n, e, sp, d, m) for n, e in vers for sp in SPACES for d in (0.5, 0.0) for m in MAT]
    with ThreadPoolExecutor(10) as ex:
        res = {(r[0], r[1], r[2], r[3]): r[4] for r in ex.map(one, jobs)}
    ref = vers[0][0]
    print("band share vs %s (dB; mean of stabs/plucks/noise): >4k >8k >12k | total level" % ref)
    for sp in SPACES:
        for d in (0.5, 0.0):
            print(f"-- {sp} DIFFUSE {d}")
            for n, _ in vers:
                b = np.mean([res[(n, sp, d, m)][0] for m in MAT], axis=0)
                b0 = np.mean([res[(ref, sp, d, m)][0] for m in MAT], axis=0)
                t = np.mean([res[(n, sp, d, m)][1] - res[(ref, sp, d, m)][1] for m in MAT])
                print(f"  {n:16s} " + " ".join(f"{x - y:+6.1f}" for x, y in zip(b, b0)) + f"   (abs {b[0]:6.1f} {b[1]:6.1f} {b[2]:6.1f})  total {t:+5.1f}")
