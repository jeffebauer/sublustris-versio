"""SHIMMER's octave per SPACE on music (renders/shimmer_level's evidence, 12 Nov 2026).

For keys, pad, voice and stabs at DECAY 0.3 and 0.6, DEPTH 9 o'clock (0.2), noon and full, SIZE / MOTION / TONE noon,
WEAR 0, MIX 100 %: the octave is the wet minus the same render at DEPTH 0 (the send adds the octave at the tank's input
and the tank is near linear at WEAR 0: the octave at DEPTH 1 is twice DEPTH 0.5's within -27 to -54 dB). Prints the
octave against the note (K-weighted, BS.1770 ungated) per SPACE, the whole wet's loudness, and CANYON's octave against
PLATE's and HALL's in absolute terms.
Usage: <main checkout>/.venv/bin/python tools/pages/shimmer_level_measure.py   (IV_RENDER, IV_SHIMMER_CANYON_DB as for the page)
"""
import os
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from shimmer_level import MAIN, R, SR, lufs  # noqa: E402

MATS = ["keys", "pad", "voice", "stabs"]
SPACES = ["PLATE", "HALL", "MASSIVE"]
DEPTHS = ["0.2", "0.5", "1"]
DECAYS = ["0.3", "0.6"]


def render(src, sets):
    fd, out = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    args = [R, src, out, "--set", "mix=1", "--set", "era=0", "--set", "tone=0.5"]
    for s in sets:
        args += ["--set", s]
    import subprocess
    subprocess.run(args, check=True, capture_output=True)
    y = sf.read(out, always_2d=True, dtype="float64")[0]
    os.unlink(out)
    return y


if __name__ == "__main__":
    jobs = [(m, s, d, dc) for m in MATS for s in SPACES for d in ["0"] + DEPTHS for dc in DECAYS]

    def one(j):
        m, s, d, dc = j
        return j, render(f"{MAIN}/renders/_material/{m}.wav", [f"space={s}", f"decay={dc}", "size=0.5", "drift=0.5", "attack=SHIMMER", f"time={d}"])

    with ThreadPoolExecutor(max(1, (os.cpu_count() or 2) - 2)) as p:
        Rr = dict(p.map(one, jobs))
    allx = []
    for dc in DECAYS:
        for d in DEPTHS:
            xs, share, wet = [], {s: [] for s in SPACES}, {s: [] for s in SPACES}
            for m in MATS:
                o = {s: lufs(Rr[(m, s, d, dc)] - Rr[(m, s, "0", dc)]) for s in SPACES}
                for s in SPACES:
                    share[s].append(o[s] - lufs(Rr[(m, s, "0", dc)]))
                    wet[s].append(lufs(Rr[(m, s, d, dc)]))
                xs.append(o["MASSIVE"] - 0.5 * (o["PLATE"] + o["HALL"]))
            allx += xs
            print(f"DECAY {dc} DEPTH {d}: CANYON's octave {np.mean(xs):+.2f} dB over PLATE's / HALL's ("
                  + " ".join(f"{m} {x:+.1f}" for m, x in zip(MATS, xs)) + ") | octave against the note P / H / C "
                  + " / ".join(f"{np.mean(share[s]):+.1f}" for s in SPACES) + " | whole wet LUFS P / H / C "
                  + " / ".join(f"{np.mean(wet[s]):.1f}" for s in SPACES))
    print(f"CANYON's octave over PLATE's / HALL's, all: {np.mean(allx):+.2f} dB ({min(allx):+.1f} to {max(allx):+.1f})")
