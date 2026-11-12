"""renders/canyon_darken: CANYON endless, built-up highs that slowly darken while the lows stay endless (a pick page,
proto/canyon-darken).

The owner, on renders/canyon_turnover: "it isn't sounding as endless anymore, especially when highs remove the lows. Given
this is more about preventing high-end build-up ... letting highs slowly darken over time?"

  A_as_built        v1.0.81: while played, endless loses what the 120 s finite top does, highs as long as the body
                    (ADR 0022); held, nothing.
  B_held_mellow     PLATE's and HALL's held-tail top mellowing (v1.0.58) for CANYON: once the tail is held its highs (above
                    the 2.5 kHz loss shelf) lose up to ~24 dB over a couple of minutes, in proportion to how bright the
                    playing was; none after a dark chord.                                         IV_DARKEN_TOP=1
  C_mellow_and_wear B, plus a highs-only turnover while played: the highs' T60 at least 10 s at full playing level, less
                    the softer you play (canyon_turnover C's key); the lows' loss unchanged.    + IV_DARKEN_TURN_S=10

Real levels: no level matching, one gain for every file (the loudest peak at -1 dBFS); C carries a make-up only if it sits
more than 1 dB under A while played (IV_DARKEN_TRIM_DB, C_TRIM_DB below).
Per card, _verify.txt measures the lows (< 300 Hz) and highs (> 3 kHz) 10 s after the card's change, against A.

Usage: <main checkout>/.venv/bin/python tools/pages/canyon_darken.py   (IV_RENDER: this worktree's build-darken/iv_render)
       -> renders/canyon_darken in the main checkout (IV_PAGES_ROOT or IV_PAGE to move it).
"""
import hashlib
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
from shimmer_level import lufs

REPO_ = os.path.abspath(os.path.join(HERE, "../.."))
MAIN = REPO_.split("/.claude/worktrees/")[0]
R = os.environ.get("IV_RENDER", REPO_ + "/build-darken/iv_render")
PAGE = os.environ.get("IV_PAGE", os.environ.get("IV_PAGES_ROOT", MAIN) + "/renders/canyon_darken")
SR = 48000
PEAK_CEILING_DB = -1.0
C_TRIM_DB = os.environ.get("IV_DARKEN_PAGE_C_TRIM", "0")
COMMON = ["space=MASSIVE", "decay=1", "mix=1", "size=0.5", "drift=0.5", "time=0.5", "era=0", "tone=0.5", "attack=NATURAL"]
VERS = [("A_as_built", {}),
        ("B_held_mellow", {"IV_DARKEN_TOP": "1"}),
        ("C_mellow_and_wear", {"IV_DARKEN_TOP": "1", "IV_DARKEN_TURN_S": "10", "IV_DARKEN_TRIM_DB": C_TRIM_DB})]
# B acts in proportion to the playing's brightness (none under 1.2 kHz, kEndlessBrightFromHz): a dark drone gets none, so B is A
# there, bit for bit, by design (its hook is live: it differs from A on every other card).
DARK_CARDS = ("05_drone_release",)
ONLY = os.environ.get("IV_DARKEN_PAGE_ONLY")  # a comma list of cards (scratch runs)

rng = np.random.default_rng(11)
HZ = lambda m: 440 * 2 ** ((m - 69) / 12)


def dbg(x):
    return 10 ** (x / 20)


def note(f, dur=0.9, peak_db=-12.0):
    t = np.arange(int(dur * SR)) / SR
    x = sum(np.sin(2 * np.pi * f * h * t + rng.uniform(0, 6.28)) / h ** 1.3 * np.exp(-t * (2.5 + 1.5 * h)) for h in (1, 2, 3, 4))
    x *= np.minimum(1, t / 0.004) * np.minimum(1, (dur - t) / 0.03)
    return x / np.max(np.abs(x)) * dbg(peak_db)


def bell(f, dur=1.2, peak_db=-12.0):
    """A bright high note: inharmonic partials up to ~12 kHz (a glockenspiel / bell), the owner's 'higher frequency notes'."""
    t = np.arange(int(dur * SR)) / SR
    parts = [(1, 1.0), (2.76, 0.6), (5.40, 0.45), (8.93, 0.3)]
    x = sum(a * np.sin(2 * np.pi * f * r * t + rng.uniform(0, 6.28)) * np.exp(-t * (2.0 + 1.2 * r)) for r, a in parts if f * r < 16000)
    x *= np.minimum(1, t / 0.002) * np.minimum(1, (dur - t) / 0.03)
    return x / np.max(np.abs(x)) * dbg(peak_db)


def hat(dur=0.12, peak_db=-16.0):
    """A closed hi-hat: white noise high-passed at ~7 kHz, a 25 ms decay."""
    n = int(dur * SR)
    x = rng.standard_normal(n)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    X *= (f / 7000.0) ** 4 / (1 + (f / 7000.0) ** 4)
    x = np.fft.irfft(X, n) * np.exp(-np.arange(n) / SR / 0.025)
    return x / np.max(np.abs(x)) * dbg(peak_db)


def pad(freqs, dur, peak_db=-14.0, att=1.5, rel=1.0):
    t = np.arange(int(dur * SR)) / SR
    x = np.zeros_like(t)
    for f in freqs:
        for det in (-0.004, 0.004):
            x += sum(np.sin(2 * np.pi * f * (1 + det) * h * t + rng.uniform(0, 6.28)) / h ** 1.6 for h in range(1, 7))
    x *= np.minimum(1, t / att) * np.minimum(1, (dur - t) / rel)
    return x / np.max(np.abs(x)) * dbg(peak_db)


def put(y, t0, x):
    i = int(t0 * SR)
    j = min(len(y), i + len(x))
    y[i:j] += x[:j - i]


def melody(y, t0, t1, notes, step, peak_db=-12.0, jitter=0.0, voice=note):
    t, k = t0, 0
    while t < t1 - 0.01:
        put(y, t, voice(notes[k % len(notes)], peak_db=peak_db + rng.uniform(-jitter, jitter)))
        t += step
        k += 1


def hats(y, t0, t1, step=0.25, peak_db=-16.0):
    t, k = t0, 0
    while t < t1 - 0.01:
        put(y, t, hat(peak_db=peak_db + (0 if k % 2 == 0 else -5) + rng.uniform(-1, 1)))
        t += step
        k += 1


def stimuli():
    """(card, seconds played until, the change it is judged at, mono signal)."""
    out = []
    y = np.zeros(int(85 * SR))
    melody(y, 0.5, 20.5, [HZ(m) for m in (84, 88, 91, 86, 89, 93, 91, 96)], 0.6, jitter=2)   # C major
    melody(y, 20.5, 40.5, [HZ(m) for m in (80, 84, 87, 82, 85, 89, 87, 92)], 0.6, jitter=2)  # A flat major
    melody(y, 40.5, 60.5, [HZ(m) for m in (88, 92, 95, 90, 93, 97, 95, 100)], 0.6, jitter=2) # E major
    out.append(("01_melody", 61.0, 20.5, y))
    y = np.zeros(int(75 * SR))
    put(y, 0.5, pad([HZ(m) for m in (50, 57, 62, 65, 69)], 12.0))
    melody(y, 25.0, 55.0, [HZ(m) for m in (86, 89, 93, 91, 96, 93)], 1.5, jitter=1)
    out.append(("02_pad_then_highs", 56.0, 25.0, y))
    y = np.zeros(int(90 * SR))
    put(y, 0.5, pad([HZ(m) for m in (48, 55, 60, 64, 67)], 12.0))
    phrase = [HZ(m) for m in (84, 88, 91, 93, 91, 88)]
    melody(y, 20.0, 40.0, phrase, 1.0, peak_db=-30.0, jitter=1)
    melody(y, 50.0, 70.0, phrase, 1.0, peak_db=-8.0, jitter=1)
    out.append(("03_soft_then_loud", 71.0, 50.0, y))
    y = np.zeros(int(75 * SR))
    put(y, 0.5, pad([HZ(m) for m in (45, 52, 57, 60, 64)], 12.0))
    put(y, 40.0, note(HZ(91), peak_db=-8.0))
    out.append(("04_stray_note", 41.0, 40.0, y))
    y = np.zeros(int(72 * SR))
    put(y, 0.5, pad([HZ(m) for m in (38, 45, 50, 57)], 40.0, peak_db=-12.0, att=3.0, rel=0.5))
    out.append(("05_drone_release", 41.0, 41.0, y))
    # The owner's complaint: bright playing over a pad. Pad to 12 s (held), then hats and a high bell melody 15-45 s, held after.
    y = np.zeros(int(80 * SR))
    put(y, 0.5, pad([HZ(m) for m in (48, 55, 60, 64, 67)], 12.0))
    hats(y, 15.0, 45.0)
    melody(y, 15.0, 45.0, [HZ(m) for m in (91, 96, 98, 100, 103, 100, 98, 96)], 0.75, peak_db=-14.0, jitter=2, voice=bell)
    out.append(("06_bright_over_pad", 45.5, 15.0, y))
    # The long held bright tail: pad, hats and bells for 20 s, then two minutes held.
    y = np.zeros(int(140 * SR))
    put(y, 0.5, pad([HZ(m) for m in (50, 57, 62, 65, 69)], 20.0, rel=0.3))
    hats(y, 2.0, 20.0)
    melody(y, 2.0, 20.0, [HZ(m) for m in (93, 98, 100, 102, 105, 102, 100, 98)], 0.75, peak_db=-14.0, jitter=2, voice=bell)
    out.append(("07_bright_held_2min", 20.5, 20.5, y))
    if ONLY:
        keep = ONLY.split(",")
        out = [o for o in out if o[0] in keep]
    return out


def sha(y):
    return hashlib.sha1(np.ascontiguousarray(y, dtype=np.float32).tobytes()).hexdigest()[:12]


def clicks(x, fc=3000.0):
    """The worst 1 ms frame (> fc), dB over its neighbours (motion_radio_checks.clicks), its time and its own level."""
    X = np.fft.rfft(x.mean(axis=1))
    X[np.fft.rfftfreq(len(x), 1 / SR) < fc] = 0
    h = np.fft.irfft(X, len(x))
    n = len(h) // 48
    e = (h[:n * 48].reshape(n, 48) ** 2).mean(axis=1)
    near = sum(np.roll(e, k) for k in (4, 3, 2, -2, -3, -4)) / 6.0
    idx = np.arange(504, n - 5)
    idx = idx[e[idx] > 1e-9]
    if not len(idx):
        return -99.0, 0.0, -99.0
    r = 10 * np.log10(e[idx] / (near[idx] + 1e-30))
    i = int(np.argmax(r))
    return float(r[i]), idx[i] / 1000.0, float(10 * np.log10(e[idx[i]]))


def bands(y, t0, t1, total=False):
    """(< 300 Hz, > 3 kHz[, all]) power in dB over t0..t1 s (both channels)."""
    x = y[int(t0 * SR):int(t1 * SR)]
    X = np.abs(np.fft.rfft(x * np.hanning(len(x))[:, None], axis=0)) ** 2
    f = np.fft.rfftfreq(len(x), 1 / SR)
    p = X.sum(axis=1)
    b = (10 * np.log10(p[f < 300].sum() + 1e-30), 10 * np.log10(p[f > 3000].sum() + 1e-30))
    return b + (10 * np.log10(p.sum() + 1e-30),) if total else b


def wdb(y, a, b):
    return 10 * np.log10(np.mean(y[int(a * SR):int(b * SR)] ** 2) + 1e-20)


def render(job):
    card, path, tag, env_extra, sets = job
    env = {k: v for k, v in os.environ.items() if not k.startswith("IV_")}
    env.update(env_extra)
    fd, out = tempfile.mkstemp(suffix=".wav", dir=PAGE)
    os.close(fd)
    args = [R, path, out]
    for s in sets:
        args += ["--set", s]
    p = subprocess.run(args, env=env, capture_output=True, text=True)
    if p.returncode != 0:
        sys.exit("render failed: {}\n{}".format(" ".join(args), p.stderr))
    y = sf.read(out, always_2d=True, dtype="float32")[0].astype(np.float64)
    os.unlink(out)
    return (card, tag), y


if __name__ == "__main__":
    if os.path.isdir(PAGE):
        shutil.rmtree(PAGE)
    os.makedirs(PAGE + "/_stim")
    stims = stimuli()
    jobs = []
    for card, until, change, y in stims:
        path = f"{PAGE}/_stim/{card}.wav"
        sf.write(path, np.stack([y, y], 1), SR, subtype="FLOAT")
        jobs += [(card, path, tag, env, COMMON) for tag, env in VERS]
    with ThreadPoolExecutor(7) as pool:
        out = dict(pool.map(render, jobs))
    shutil.rmtree(PAGE + "/_stim")
    top = max(20 * np.log10(np.max(np.abs(y))) for y in out.values())
    gain = np.floor((PEAK_CEILING_DB - top) * 2) / 2
    g = 10 ** (gain / 20)
    lines = [f"renders/canyon_darken: verification. B is A bit for bit on {', '.join(DARK_CARDS)} by design (a dark drone: no brightness).",
             "renders/canyon_darken: verification. Every file plays with the same gain, "
             f"{gain:+.1f} dB (the loudest raw peak on the page was {top:+.2f} dBFS); C's make-up {float(C_TRIM_DB):+.1f} dB.",
             "Per render: sha1 of the 32-bit samples; loudness while played and of the held part against A (K-weighted, ungated);",
             "the lows (< 300 Hz) and highs (> 3 kHz) over 9-11 s after the card's change, against A; the held part's drift (first to",
             "last 5 s after 5 s held); peak after the gain; the worst 1 ms click frame (> 3 kHz, dB over its neighbours, time, level).", ""]
    bad = []
    for card, until, change, _ in stims:
        A = out[(card, "A_as_built")]
        n = len(A)
        la, ha, ta = bands(A, change + 9, change + 11, total=True)
        has_lows = la > ta - 30.0  # a card with no lows to speak of (high notes alone) isn't judged on them
        lines.append(f"{card}  (played until {until:.0f} s, judged 10 s after {change:.1f} s; in A the lows are {la - ta:+.0f} dB"
                     f" and the highs {ha - ta:+.0f} dB against the whole{'' if has_lows else ': no lows to judge'})")
        for tag, env in VERS:
            y = out[(card, tag)]
            same = tag != "A_as_built" and np.array_equal(y, A)
            if same and not (tag == "B_held_mellow" and card in DARK_CARDS):
                bad.append(f"{card}: {tag} is identical to A")
            x = y * g
            pk = 20 * np.log10(np.max(np.abs(x)) + 1e-30)
            if pk > -0.1:
                bad.append(f"{card}/{tag}: peak {pk:.2f} dBFS after the gain")
            ck, ct, cl = clicks(x)
            end = n / SR
            drift = wdb(y, end - 5, end) - wdb(y, until + 5, until + 10)
            lo, hi = bands(y, change + 9, change + 11)
            if tag != "A_as_built" and has_lows and abs(lo - la) > 1.0:
                bad.append(f"{card}/{tag}: lows {lo - la:+.2f} dB against A")
            played = lufs(y[:int(until * SR)]) - lufs(A[:int(until * SR)])
            held = lufs(y[int(until * SR):]) - lufs(A[int(until * SR):])
            sf.write(f"{PAGE}/{card}_{tag}.wav", x, SR, subtype="PCM_24")
            lines.append(f"  {tag:18s} sha1 {sha(y)}{' (= A)' if same else ''}  played {played:+5.2f} LU  held {held:+5.2f} LU"
                         f"  +10 s: lows {lo - la:+5.2f} highs {hi - ha:+6.2f} dB  held drift {drift:+5.2f} dB  peak {pk:6.1f}"
                         f"  click {ck:5.1f} at {ct:6.2f} s ({cl:6.1f} dBFS)")
        if card == "07_bright_held_2min":
            for t in (60, 135):
                la2, ha2 = bands(A, t - 1, t + 1)
                s = "  ".join(f"{tag[0]} lows {bands(out[(card, tag)], t - 1, t + 1)[0] - la2:+5.2f} highs "
                              f"{bands(out[(card, tag)], t - 1, t + 1)[1] - ha2:+6.2f}" for tag, _ in VERS[1:])
                lines.append(f"  at {t:3d} s against A: {s}")
        lines.append("")
        print("\n".join(lines[-(len(VERS) + 2):]), flush=True)
    lines.append("renderer: " + R)
    lines.append("problems: " + ("none" if not bad else "; ".join(bad)))
    open(f"{PAGE}/_verify.txt", "w").write("\n".join(lines) + "\n")
    shutil.copy(os.path.join(HERE, "canyon_darken_README.txt"), PAGE + "/README.txt")
    if not os.environ.get("IV_DARKEN_PAGE_NO_HTML"):
        subprocess.run([sys.executable, os.path.join(REPO_, "tools/review/make_review.py"), PAGE, "--title", "CANYON endless: highs that darken",
                        "--no-level-match"], check=True)
    print(f"gain {gain:+.1f} dB (top raw peak {top:+.2f})")
    print("problems:", bad or "none")
    print("Wrote", PAGE)
