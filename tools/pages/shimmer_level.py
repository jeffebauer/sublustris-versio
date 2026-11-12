"""renders/shimmer_level: SHIMMER's octave levelled across the SPACEs, a pick page (v1.0.81's port branch).

The owner: SHIMMER is much louder in CANYON. Measured on music (keys, pad, voice, stabs; DECAY 0.3 and 0.6, DEPTH
9 o'clock / noon / full): the octave's share of the wet is the same in every
SPACE (within 0.6 dB), but CANYON's whole wet sits about 3 dB above PLATE's and HALL's at the same settings, in every
ONSET, so its octave is about 3 dB louder with it (+2.1 to +3.9, mean +3.0; tools/pages/shimmer_level_measure.py).
The send is the same in every SPACE.

  A_as_built   v1.0.81 as ported (CANYON's octave as it is)
  B_level      CANYON's octave send -3.0 dB: its octave as loud as PLATE's and HALL's at the same DEPTH   IV_SHIMMER_CANYON_DB=-3
  C_half_way   -1.5 dB                                                                                    IV_SHIMMER_CANYON_DB=-1.5

Cards 1-2 are CANYON at DEPTH noon and full; cards 3-4 are PLATE and HALL at DEPTH full as references (one version each),
each render level-matched to CANYON's A of the same material (3.5 dB down, so nothing clips), so what differs is the octave's share. Every B and C is
level-matched to its A (K-weighted loudness, BS.1770 ungated, over the whole clip), checked to differ from A, and
click-checked (the worst 1 ms frame above 3 kHz against its neighbours).
Not picked (12 Nov 2026): CANYON's whole wet came down instead (renders/canyon_level C) and IV_SHIMMER_CANYON_DB is gone;
to rebuild the page, use the renderer from d39d860.
Usage: <main checkout>/.venv/bin/python tools/pages/shimmer_level.py   (IV_RENDER: this worktree's build-port/iv_render)
       -> renders/shimmer_level in the main checkout.
"""
import hashlib
import os
import shutil
import subprocess
import sys

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import motion_radio_checks as mc

REPO_ = os.path.abspath(os.path.join(HERE, "../.."))
MAIN = REPO_.split("/.claude/worktrees/")[0]  # pages land in the main checkout's renders/
R = os.environ.get("IV_RENDER", REPO_ + "/build-port/iv_render")
PAGE = os.environ.get("IV_PAGE", os.environ.get("IV_PAGES_ROOT", MAIN) + "/renders/shimmer_level")
SRC = MAIN + "/renders/_material"
SR = 48000
MATS = ["keys", "pad", "voice", "stabs"]
HEADROOM_DB = -3.5  # every render plays at CANYON's A of its clip less this, so the references turned up don't clip
COMMON = ["decay=0.6", "size=0.5", "drift=0.5", "attack=SHIMMER"]
VERS = [("A_as_built", {}), ("B_level", {"IV_SHIMMER_CANYON_DB": "-3"}), ("C_half_way", {"IV_SHIMMER_CANYON_DB": "-1.5"})]
# (folder, space, DEPTH, versions; None: a reference, matched to CANYON's A at the same DEPTH)
CARDS = [
    ("01_canyon_depth_noon", "MASSIVE", "0.5", VERS),
    ("02_canyon_depth_full", "MASSIVE", "1", VERS),
    ("03_plate_reference_full", "PLATE", "1", None),
    ("04_hall_reference_full", "HALL", "1", None),
]


def render(src, out, sets, env_extra):
    env = {k: v for k, v in os.environ.items() if not k.startswith("IV_")}
    env.update(env_extra)
    args = [R, src, out, "--set", "mix=1", "--set", "era=0", "--set", "tone=0.5"]
    for s in sets:
        args += ["--set", s]
    p = subprocess.run(args, env=env, capture_output=True, text=True)
    if p.returncode != 0:
        sys.exit("render failed: {}\n{}".format(" ".join(args), p.stderr))
    return sf.read(out, always_2d=True, dtype="float32")[0].astype(np.float64)


def db(p):
    return 10 * np.log10(p + 1e-30)


def lufs(x):
    """BS.1770 K-weighted loudness (ungated), from the spectrum (wear_taper.py's)."""
    X = np.fft.rfft(x, axis=0)
    z = np.exp(-1j * np.linspace(0, np.pi, X.shape[0]))
    H = lambda b, a: (b[0] + b[1] * z + b[2] * z * z) / (1 + a[1] * z + a[2] * z * z)
    h = H([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, 0.73248077421585]) \
        * H([1, -2, 1], [1, -1.99004745483398, 0.99007225036621])
    p = np.sum(np.abs(X * h[:, None]) ** 2) / len(x) ** 2 * 2 / x.shape[1]
    return db(p) - 0.691


def sha(x):
    return hashlib.sha1(np.ascontiguousarray(x, dtype=np.float32).tobytes()).hexdigest()[:12]


if __name__ == "__main__":
    if os.path.isdir(PAGE):
        shutil.rmtree(PAGE)
    dry = PAGE + "/_dry"
    os.makedirs(dry)
    tmp = PAGE + "/_tmp.wav"
    lines = ["renders/shimmer_level: verification. Per render: sha1 of the 32-bit samples; loudness before the page's gain",
             "(K-weighted, ungated, LUFS) and the gain the page applies (every version and reference is matched to CANYON's A of",
             "the same material and DEPTH, 3.5 dB down for headroom); peak dBFS after it; B's and C's difference against A (dB re A); the octave's share",
             "(the wet minus the same render at DEPTH 0, against that, dB); the worst 1 ms click frame (> 3 kHz, dB over its",
             "neighbours; music's own read up to ~15-20).", ""]
    bad = []
    canyonA = {}
    for col, space, depth, vers in CARDS:
        os.makedirs(f"{PAGE}/{col}")
        sets = [f"space={space}", f"time={depth}"] + COMMON
        lines.append(f"{col}  ({', '.join(sets)})")
        for m in MATS:
            src = f"{SRC}/{m}.wav"
            if not os.path.exists(f"{dry}/{m}.wav"):
                shutil.copy(src, f"{dry}/{m}.wav")
            note = render(src, tmp, [f"space={space}", "time=0"] + COMMON, {})  # the plain wet, for the octave's share
            outs = {}
            for tag, env in (vers or [("A_" + space.lower().replace("massive", "canyon"), {})]):
                outs[tag] = render(src, tmp, sets, env)
            if vers:
                canyonA[(m, depth)] = lufs(outs["A_as_built"])
                tags = list(outs)
                for i, p in enumerate(tags):
                    for q in tags[i + 1:]:
                        if np.array_equal(outs[p], outs[q]):
                            bad.append(f"{col}/{m}: {q} is identical to {p} (the hook did nothing)")
            target = canyonA[(m, depth)] + HEADROOM_DB
            a = outs.get("A_as_built")
            for tag, y in outs.items():
                gain = target - lufs(y)
                x = y * 10 ** (gain / 20)
                pk = 20 * np.log10(np.max(np.abs(x)) + 1e-30)
                if pk > -0.1:
                    bad.append(f"{col}/{m}/{tag}: peak {pk:.2f} dBFS after the gain")
                sf.write(f"{PAGE}/{col}/{m}_{tag}.wav", x, SR, subtype="PCM_24")
                share = lufs(y - note) - lufs(note)
                dd = "" if a is None or tag == "A_as_built" else f"  diff vs A {db(np.mean((y - a) ** 2)) - db(np.mean(a ** 2)):+6.1f} dB"
                lines.append(f"  {m:6s} {tag:13s} sha1 {sha(y)}  {lufs(y):6.1f} LUFS  gain {gain:+5.2f}  peak {pk:6.1f}  octave share {share:+5.1f} dB"
                             f"  click {mc.clicks(x):5.1f}{dd}")
        lines.append("")
        print(*[l for l in lines if l.startswith(col) or l.startswith("  ")][-(len(MATS) * (len(vers or [1])) + 1):], sep="\n", flush=True)
    if os.path.exists(tmp):
        os.unlink(tmp)
    lines.append("renderer: " + R)
    lines.append("problems: " + ("none" if not bad else "; ".join(bad)))
    open(f"{PAGE}/_verify.txt", "w").write("\n".join(lines) + "\n")
    shutil.copy(os.path.join(HERE, "shimmer_level_README.txt"), PAGE + "/README.txt")
    subprocess.run([sys.executable, os.path.join(REPO_, "tools/review/make_review.py"), PAGE, "--title", "SHIMMER's level across the SPACEs",
                    "--no-level-match", "--dry", dry, "--wet-only"], check=True)
    print("problems:", bad or "none")
    print("Wrote", PAGE + "/index.html")
