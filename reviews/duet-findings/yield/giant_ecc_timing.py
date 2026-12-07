"""Eclipse spacing and durations against Gaia DR4's eccentricity vectors for the long-box eclipsing giants.

Occultations (conjunction B, giant in front; flat-bottomed, sharp contacts) in QLP SAP flux (30-min bins; the
public bucket's standard paths) are fitted with an exposure-free trapezoid (centre, depth, T14, ingress) on a
quadratic baseline over +-(T14/2 + 2.5 d), errors scaled by the residual rms; a linear ephemeris goes through them.
Transits (A, companion in front of the limb-darkened, spotted giant) sit on trends of tens of ppt, so each is
timed with a family of symmetric models: a trapezoid of fixed T14 (0.9, 1.0, 1.1 times the occultations' mean) with
free depth, ingress and a parabolic limb-darkened bottom, on baselines of order 1-3 over +-(T14/2 + 1.5, 2.5 or
3.5 d); 27 fits per event. An event is kept when there are at least 20 points of baseline on each side and the
16-84% spread of its 27 centres is under 3 h; its time is the median and its error half that spread (at least 0.3 h).
An event with 10-19 points on one side is timed over narrower baselines (1.0-2.5 d) and printed, not kept.
The offset of A from the occultation ephemeris half a period away gives e cos w for the giant's (Gaia's primary's)
w, in which A falls at true anomaly 90 - w:   t_B - t_A - P/2 = (2P/pi) e cos w   (first order in e).
Durations are not used: a transit across a limb-darkened, spotted giant and a flat occultation do not give
comparable trapezoid T14s.
The DR4 values are the house's from each row's own e-w covariance (Fable 5, Dec 6; 68% intervals, primary's w).
Run from the repository root: python3 reviews/duet-findings/yield/giant_ecc_timing.py
Needs numpy, scipy, astropy. Writes giant-ecc-timing-events.csv and giant-ecc-timing-output.txt.
"""
import os, sys, urllib.request
import numpy as np, pandas as pd
from astropy.io import fits
from scipy.optimize import least_squares

HERE = 'reviews/duet-findings/yield/'
BUCKET = 'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/'
OUT = []
def P_(*a): s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)

# star: (period guess, an occultation epoch (BTJD; None: the deepest dip), T14 guess (d), QLP sectors, DR4 e sin w and e cos w (value, 68% lo, hi))
STARS = {
    331825104: (30.94932, 4389.488, 1.78, [7, 34, 61, 88], (-0.014, -0.036, 0.002), (0.047, 0.029, 0.067)),
    196915110: (33.097228, 4389.131, 1.71, [13, 66, 91, 92, 93], (-0.041, -0.062, -0.020), (-0.029, -0.050, -0.006)),
    369760020: (41.0706, None, 1.0, [13, 92], (-0.001, -0.009, 0.006), (0.007, 0.001, 0.015)),
}


def load(tic, s):
    cache = os.path.expanduser(f'~/.cache/eba-tess/tic{tic}'); os.makedirs(cache, exist_ok=True)
    t = f'{tic:016d}'
    k = f'{BUCKET}s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_v01_llc.fits'
    f = os.path.join(cache, k.split('/')[-1])
    if not os.path.exists(f): urllib.request.urlretrieve(k, f)
    d = fits.open(f)[1].data
    m = np.isfinite(d['TIME']) & np.isfinite(d['SAP_FLUX']) & (d['QUALITY'] == 0) & (d['SAP_FLUX'] > 0)
    t, y = (np.array(d[c][m], float) for c in ('TIME', 'SAP_FLUX'))
    b = np.floor((t - t[0]) / (30 / 1440)).astype(int); nb = np.bincount(b); ok = nb > 0
    t, y = (np.bincount(b, v)[ok] / nb[ok] for v in (t, y))
    return t, y / np.median(y) - 1


def trap(x, tc, d, T, tau):
    ax = np.abs(x - tc); y = np.zeros_like(x)
    y[ax <= T / 2 - tau] = -d
    ing = (ax > T / 2 - tau) & (ax < T / 2); y[ing] = -d * (T / 2 - ax[ing]) / tau
    return y


def fit(t, y, t0, T0, win=1.5):
    half = T0 / 2 + 2.5
    sel = np.abs(t - t0) < half + win; tt, yy = t[sel], y[sel]
    if len(tt) < 60: return None
    def res(p):
        tc, d, T, tau, a0, a1, a2 = p; x = tt - tc
        return yy - (a0 + a1 * x + a2 * x * x + trap(tt, tc, d, T, tau))
    best = None
    for Tg in (0.8 * T0, T0, 1.2 * T0):
        for tc0 in t0 + np.arange(-win, win + 0.01, 0.25):
            r = least_squares(res, [tc0, 0.01, Tg, 0.12 * Tg, 0, 0, 0],
                              bounds=([t0 - win - 0.3, 0, 0.3 * T0, 0.02, -1, -1, -1], [t0 + win + 0.3, 0.3, 2 * T0, 0.45 * T0, 1, 1, 1]))
            if best is None or r.cost < best.cost: best = r
    n = len(tt); s2 = 2 * best.cost / (n - 7)
    cov = np.linalg.pinv(best.jac.T @ best.jac) * s2
    tc, d, T, tau = best.x[:4]
    cover = [np.any(np.abs(tt - c) < 0.1) for c in (tc - T / 2, tc - T / 2 + tau, tc + T / 2 - tau, tc + T / 2)]
    return best.x, np.sqrt(np.diag(cov)), np.sqrt(s2), n, ''.join('1234'[i] for i in range(4) if cover[i])


def find_epoch(tic, P, T0, sectors):
    """F038 has no stored epoch: the deepest box-shaped dip across its sectors is taken as B."""
    best = None
    for s in sectors:
        t, y = load(tic, s)
        for tc in np.arange(t[0] + 1, t[-1] - 1, 0.1):
            inn = np.abs(t - tc) < T0 / 3; out = (np.abs(t - tc) > T0 / 2 + 0.3) & (np.abs(t - tc) < T0 / 2 + 1.5)
            if inn.sum() < 5 or out.sum() < 10: continue
            dep = np.median(y[out]) - np.median(y[inn])
            if best is None or dep > best[0]: best = (dep, tc)
    return best[1]


def fit_transit(t, y, t0, T, order, half, win=1.2):
    sel = np.abs(t - t0) < T / 2 + half; tt, yy = t[sel], y[sel]
    def res(p):
        tc, d, tau, c = p[:4]; m = trap(tt, tc, d, T, tau)
        flat = np.abs(tt - tc) < T / 2 - tau
        m[flat] -= c * (1 - ((tt[flat] - tc) / (T / 2 - tau)) ** 2)
        return yy - np.polyval(p[4:], tt - t0) - m
    best = None
    for tc0 in t0 + np.arange(-win, win + 0.01, 0.2):
        r = least_squares(res, [tc0, 0.008, 0.2 * T, 0] + [0] * (order + 1),
                          bounds=([t0 - win - 0.2, 0, 0.05, -0.01] + [-1] * (order + 1), [t0 + win + 0.2, 0.05, 0.45 * T, 0.02] + [1] * (order + 1)))
        if best is None or r.cost < best.cost: best = r
    return best.x[0], best.x[1]


def main():
    rows = []
    for tic, (P, TB, T0, sectors, es_dr4, ec_dr4) in STARS.items():
        if TB is None: TB = find_epoch(tic, P, T0, sectors)
        for s in sectors:
            t, y = load(tic, s)
            n0 = np.ceil((t[0] - TB - T0) / P); n1 = np.floor((t[-1] - TB + T0) / P)
            for n in np.arange(n0, n1 + 1):
                r = fit(t, y, TB + n * P, T0)
                if r is None: continue
                x, e, rms, npt, cov = r
                if x[1] < 3 * e[1] or cov != '1234': continue
                rows.append(dict(tic=tic, sector=s, kind='B', cycle=float(n), tc=x[0], tc_err=e[0], depth_ppt=1e3 * x[1], T14_h=24 * x[2], spread_h=np.nan))
    d = pd.DataFrame(rows)
    for tic, (P, TB, T0, sectors, es_dr4, ec_dr4) in STARS.items():
        g = d[d.tic == tic]
        X = np.c_[np.ones(len(g)), g.cycle.values]; w = 1 / g.tc_err.values ** 2
        pB = np.linalg.solve(X.T @ (X * w[:, None]), X.T @ (w * g.tc.values))
        T = g.T14_h.mean() / 24
        for s in sectors:
            t, y = load(tic, s)
            for n in np.arange(np.ceil((t[0] - pB[0]) / P - 0.5) - 1, np.floor((t[-1] - pB[0]) / P + 0.5) + 1) - 0.5:
                t0 = pB[0] + n * pB[1]
                pre = np.sum((t > t0 - T / 2 - 1.5) & (t < t0 - T / 2)); post = np.sum((t > t0 + T / 2) & (t < t0 + T / 2 + 1.5))
                if np.sum(np.abs(t - t0) < T / 2) < 30 or min(pre, post) < 10: continue
                partial = min(pre, post) < 20               # timed and printed, not kept
                hs = (1.0, 1.5, 2.5) if partial else (1.5, 2.5, 3.5)
                fits = np.array([fit_transit(t, y, t0, f * T, o, h) for o in (1, 2, 3) for h in hs for f in (0.9, 1.0, 1.1)])
                c = fits[:, 0]; q16, q50, q84 = np.percentile(c, [16, 50, 84])
                spread = 24 * (q84 - q16)
                P_(f'   TIC {tic} s{s} A E{n:+.1f}: offset from the occultation ephemeris {24 * (q50 - t0):+.2f} h, 16-84% spread {spread:.1f} h, '
                   f'depth {1e3 * np.median(fits[:, 1]):.1f} ppt' + (f'  (partly covered: {min(pre, post)} baseline points on one side; '
                   f'e cos w would be {np.pi * (t0 - q50) / (2 * P):+.4f} +- {np.pi * (q84 - q16) / (4 * P):.4f}; not kept)' if partial else
                   '' if spread < 3 else '  (not kept)'))
                if spread < 3 and not partial:
                    rows.append(dict(tic=tic, sector=s, kind='A', cycle=n, tc=q50, tc_err=max(0.3 / 24, (q84 - q16) / 2), depth_ppt=1e3 * np.median(fits[:, 1]),
                                     T14_h=24 * T, spread_h=spread))
    d = pd.DataFrame(rows).sort_values(['tic', 'tc']); d.to_csv(HERE + 'giant-ecc-timing-events.csv', index=False, float_format='%.5f')
    P_('')
    P_('Occultations (B; trapezoid on a quadratic baseline):')
    for r in d[d.kind == 'B'].itertuples():
        P_(f'   TIC {r.tic} s{r.sector} B E{r.cycle:+.0f}: BTJD {r.tc:.4f} +- {r.tc_err:.4f}, {r.depth_ppt:.1f} ppt, T14 {r.T14_h:.1f} h')
    P_('')
    for tic, (P, TB, T0, sectors, es_dr4, ec_dr4) in STARS.items():
        g = d[d.tic == tic]
        if not ((g.kind == 'A').any() and (g.kind == 'B').any()): P_(f'TIC {tic}: no kept transit'); continue
        X = np.c_[np.ones(len(g)), g.cycle.values, (g.kind == 'A').values.astype(float)]
        w = 1 / g.tc_err.values ** 2
        A_ = X.T @ (X * w[:, None]); p = np.linalg.solve(A_, X.T @ (w * g.tc.values))
        res = g.tc.values - X @ p; chi2 = np.sum(w * res ** 2); dof = len(g) - 3
        sc = max(1, np.sqrt(chi2 / dof)) if dof > 0 else 1
        pe = np.sqrt(np.diag(np.linalg.inv(A_))) * sc
        dB_A = -p[2]; ec = np.pi * dB_A / (2 * p[1]); ec_e = np.pi * pe[2] / (2 * p[1])
        c, lo, hi = ec_dr4; s_dr = (hi - c) if ec > c else (c - lo)
        P_(f'TIC {tic}: {(g.kind == "B").sum()} occultations, {(g.kind == "A").sum()} kept transits; P = {p[1]:.5f} +- {pe[1]:.5f} d, '
           f'T_B = BTJD {p[0]:.4f} +- {pe[0]:.4f} (chi2 {chi2:.1f} for {dof} dof)')
        P_(f'   t_B - t_A - P/2 = {24 * dB_A:+.2f} +- {24 * pe[2]:.2f} h  ->  e cos w = {ec:+.4f} +- {ec_e:.4f}; '
           f'DR4 {c:+.3f} [{lo:+.3f}, {hi:+.3f}] ({(ec - c) / np.hypot(ec_e, s_dr):+.1f} sigma), which predicts {24 * 2 * p[1] / np.pi * c:+.1f} h')
    open(HERE + 'giant-ecc-timing-output.txt', 'w').write('\n'.join(OUT) + '\n')


if __name__ == '__main__':
    main()
