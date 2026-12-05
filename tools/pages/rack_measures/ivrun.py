"""Shared helpers: render with one of the three builds (plus its limiter/leveler meter), then delete the WAVs."""
import os, subprocess, tempfile, numpy as np, soundfile as sf

# IV_MEASURE_DIR: a scratch dir holding meter/iv_meter_<ver> (the renderers with the limiter meter, build_meter.sh) and
# w/ (temporary WAVs; w/mat: make_material.py). IV_MAIN: the main checkout (for renders/_material).

S = os.environ.get("IV_MEASURE_DIR", os.path.join(tempfile.gettempdir(), "iv_measure"))
M = os.environ.get("IV_MAIN", os.path.abspath(os.path.join(os.path.dirname(__file__), "../../..")))
BIN = {"v1086": f"{S}/meter/iv_meter_v1086", "bc794e8": f"{S}/meter/iv_meter_bc794e8", "e93fa5a": f"{S}/meter/iv_meter_e93fa5a"}
SPACE = {"PLATE": 0.0, "HALL": 0.5, "CANYON": 1.0}
ONSET = {"NATURAL": 0.0, "BLOOM": 0.5, "SHIMMER": 1.0}
FS = 48000
TMP = f"{S}/w"
os.makedirs(TMP, exist_ok=True)


def render(ver, in_wav, params, env=None):
    """params: dict of code keys -> 0..1. Returns (out[N,2] float, limiter_gain[blocks], leveler_gain[blocks])."""
    fd, outp = tempfile.mkstemp(suffix=".wav", dir=TMP); os.close(fd)
    meterp = outp + ".m"
    args = [BIN[ver], in_wav, outp]
    for k, v in params.items():
        args += ["--set", f"{k}={v}"]
    e = dict(os.environ); e["IV_METER_OUT"] = meterp
    if env: e.update(env)
    subprocess.run(args, check=True, stdout=subprocess.DEVNULL, env=e)
    out, fs = sf.read(outp, dtype="float64", always_2d=True)
    m = np.fromfile(meterp, dtype=np.float32).reshape(-1, 2)
    os.unlink(outp); os.unlink(meterp)
    return out, m[:, 0].astype(float), m[:, 1].astype(float)


def write_wav(x, name):
    p = f"{TMP}/{name}"
    sf.write(p, x.astype(np.float32), FS, subtype="FLOAT")
    return p


def db(x):
    return 20 * np.log10(np.maximum(x, 1e-12))


def fft_filter(x, stages):
    """Apply biquads' magnitude responses (zero phase) via FFT: fine for energy measures."""
    x = np.asarray(x, float); n = len(x); N = 1 << int(np.ceil(np.log2(n + 1)))
    X = np.fft.rfft(x, N, axis=0)
    z = np.exp(-1j * 2 * np.pi * np.fft.rfftfreq(N, 1 / FS) / FS)
    H = np.ones_like(z)
    for b, a in stages:
        H *= (b[0] + b[1] * z + b[2] * z * z) / (a[0] + a[1] * z + a[2] * z * z)
    H = np.abs(H)
    if X.ndim == 2: H = H[:, None]
    return np.fft.irfft(X * H, N, axis=0)[:n]


def k_weight(x):
    """BS.1770 K-weighting (48 kHz coefficients), x [N] or [N,2]."""
    b1 = [1.53512485958697, -2.69169618940638, 1.19839281085285]; a1 = [1, -1.69065929318241, 0.73248077421585]
    b2 = [1.0, -2.0, 1.0]; a2 = [1, -1.99004745483398, 0.99007225036621]
    return fft_filter(x, [(b1, a1), (b2, a2)])


def lufs(x, gate=True):
    """Integrated loudness (BS.1770, 400 ms blocks, absolute -70 and relative -10 gates)."""
    y = k_weight(x)
    n = int(0.4 * FS); hop = int(0.1 * FS)
    ms = []
    for s in range(0, len(y) - n, hop):
        ms.append(np.sum(np.mean(y[s:s + n] ** 2, axis=0)))
    ms = np.array(ms)
    if len(ms) == 0: return -99.0
    l = -0.691 + 10 * np.log10(np.maximum(ms, 1e-20))
    ms = ms[l > -70]
    if len(ms) == 0: return -99.0
    rel = -0.691 + 10 * np.log10(np.mean(ms)) - 10
    l2 = -0.691 + 10 * np.log10(ms)
    return float(-0.691 + 10 * np.log10(np.mean(ms[l2 > rel])))


def short_term_max(x):
    y = k_weight(x); n = 3 * FS; hop = FS // 10
    best = -99
    for s in range(0, max(1, len(y) - n), hop):
        best = max(best, -0.691 + 10 * np.log10(max(np.sum(np.mean(y[s:s + n] ** 2, axis=0)), 1e-20)))
    return best
