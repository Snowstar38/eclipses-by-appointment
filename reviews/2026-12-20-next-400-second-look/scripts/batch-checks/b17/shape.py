import sys; sys.path.insert(0, '/home/user/work/agent_scripts/b17')
from lc import *
# per-event free trapezoid: depth, T14, fin, centre; local quadratic baseline
tic = sys.argv[1]; P = float(sys.argv[2]); T0 = float(sys.argv[3]); win = float(sys.argv[4])
cycles = [int(c) for c in sys.argv[5:]]


def trap(x, T14, fin):
    half = T14 / 2; flat = half * fin
    a = np.abs(x); out = np.zeros_like(a)
    out[a <= flat] = 1.0
    r = (a > flat) & (a < half)
    out[r] = (half - a[r]) / max(half - flat, 1e-9)
    return out


t, f, s, g = load(tic)
y = f / np.nanmedian(f) - 1
rng = np.random.default_rng(1)
for n in cycles:
    tn = T0 + n * P
    m = np.abs(t - tn) < win
    x = t[m] - tn; yy = y[m]

    def fit(yy):
        best = (np.inf,)
        for T14 in np.arange(2.0, 14.01, 0.5) / 24:
            for fin in (0.0, 0.2, 0.4, 0.6, 0.8):
                for dt in np.arange(-0.04, 0.0401, 0.01):
                    M = np.vstack([np.ones_like(x), x, x * x, -trap(x - dt, T14, fin)]).T
                    cf, *_ = np.linalg.lstsq(M, yy, rcond=None)
                    chi = ((yy - M @ cf) ** 2).sum()
                    if chi < best[0]:
                        best = (chi, cf[3] * 1e3, T14 * 24, fin, dt, M @ cf)
        return best
    b = fit(yy)
    res = yy - b[5]; sig = mad(res)
    # bootstrap by residual resampling
    D = []; W = []; E = []
    for k in range(40):
        bb = fit(b[5] + rng.permutation(res))
        D.append(bb[1]); W.append(bb[2]); E.append(bb[1] * bb[2] * (1 + bb[3]) / 2)
    print(f'n={n} s{int(s[m][0])} depth {b[1]:.2f}+-{np.std(D):.2f} ppt  T14 {b[2]:.1f}+-{np.std(W):.1f} h  fin {b[3]:.1f}  dt {b[4]*1440:+.0f} min  equivalent width {b[1]*b[2]*(1+b[3])/2:.1f}+-{np.std(E):.1f} ppt*h  resid {sig*1e3:.2f} ppt  npts {m.sum()}')
