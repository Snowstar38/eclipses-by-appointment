"""TIC 399188408: the eclipses of a circularised giant on its 45.1-d Gaia orbit, found by giant_long_box.py.

Each event on QLP SAP flux (30-min bins, the public bucket's standard paths; sectors 11, 37, 38, 64, 65, which are
all tess-point lists for the star) is fitted with an exposure-free trapezoid (centre, depth, T14, ingress) on a
quadratic baseline over +-(T14/2 + 2.5 d), least squares with errors scaled by the residual rms. The occultation
(conjunction B: flat-bottomed) gives the companion's share of the light; the transit (A) with it gives the radius
ratio, and the durations with Gaia's period give a/R1 and b for a circular orbit (uniform discs; the transit depth
is corrected for the giant's limb darkening with a quadratic law, u1 = 0.55, u2 = 0.20, a TESS-band K giant).

Run from the repository root: python3 reviews/duet-findings/yield/tic399188408_events.py
Needs numpy, scipy, astropy. Writes tic399188408-events.csv and tic399188408-events-output.txt.
"""
import os, urllib.request
import numpy as np, pandas as pd
from astropy.io import fits
from scipy.optimize import least_squares, brentq

HERE = 'reviews/duet-findings/yield/'
TIC = 399188408
P_GAIA, SP_GAIA = 45.116231888901794, 0.017073479
BUCKET = 'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/'
CACHE = os.path.expanduser('~/.cache/eba-tess/tic399188408'); os.makedirs(CACHE, exist_ok=True)
OUT = []
def P_(*a): s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)

# approximate event centres (BTJD) and kinds, from giant_long_box.py's boxes
EVENTS = [(11, 'B', 1619.1), (37, 'A', 2318.2), (38, 'B', 2341.4), (64, 'B', 3063.7), (65, 'A', 3086.3)]


def load(s):
    t = f'{TIC:016d}'
    k = f'{BUCKET}s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_v01_llc.fits'
    f = os.path.join(CACHE, k.split('/')[-1])
    if not os.path.exists(f): urllib.request.urlretrieve(k, f)
    d = fits.open(f)[1].data
    m = np.isfinite(d['TIME']) & np.isfinite(d['SAP_FLUX']) & (d['QUALITY'] == 0) & (d['SAP_FLUX'] > 0)
    t, y, bk = (np.array(d[c][m], float) for c in ('TIME', 'SAP_FLUX', 'SAP_BKG'))
    b = np.floor((t - t[0]) / (30 / 1440)).astype(int); nb = np.bincount(b); ok = nb > 0
    t, y, bk = (np.bincount(b, v)[ok] / nb[ok] for v in (t, y, bk))
    return t, y / np.median(y) - 1, bk


def trap(x, tc, d, T, tau):
    ax = np.abs(x - tc); y = np.zeros_like(x)
    y[ax <= T / 2 - tau] = -d
    ing = (ax > T / 2 - tau) & (ax < T / 2); y[ing] = -d * (T / 2 - ax[ing]) / tau
    return y


def fit(t, y, t0):
    sel = np.abs(t - t0) < 4.3; tt, yy = t[sel], y[sel]
    def res(p):
        tc, d, T, tau, a0, a1, a2 = p; x = tt - tc
        return yy - (a0 + a1 * x + a2 * x * x + trap(tt, tc, d, T, tau))
    best = None
    for T0 in (2.6, 3.0, 3.4):
        for tc0 in t0 + np.arange(-0.6, 0.61, 0.2):
            r = least_squares(res, [tc0, 0.03, T0, 0.15, 0, 0, 0],
                              bounds=([t0 - 1.5, 0, 1.0, 0.02, -1, -1, -1], [t0 + 1.5, 0.2, 4.5, 1.2, 1, 1, 1]))
            if best is None or r.cost < best.cost: best = r
    n = len(tt); s2 = 2 * best.cost / (n - 7)
    cov = np.linalg.pinv(best.jac.T @ best.jac) * s2
    # an event cut by a gap: report which contacts have data
    tc, d, T, tau = best.x[:4]
    cover = [np.any(np.abs(tt - c) < 0.15) for c in (tc - T / 2, tc - T / 2 + tau, tc + T / 2 - tau, tc + T / 2)]
    return best.x, np.sqrt(np.diag(cov)), np.sqrt(s2), n, cover


def main():
    rows = []
    for s, k, t0 in EVENTS:
        t, y, bk = load(s)
        x, e, rms, n, cover = fit(t, y, t0)
        rows.append(dict(sector=s, kind=k, tc=x[0], tc_err=e[0], depth_ppt=1e3 * x[1], depth_err=1e3 * e[1], T14_h=24 * x[2], T14_err=24 * e[2],
                         tau_h=24 * x[3], tau_err=24 * e[3], rms_ppt=1e3 * rms, n=n, contacts=''.join('1234'[i] for i in range(4) if cover[i])))
    d = pd.DataFrame(rows); d.to_csv(HERE + 'tic399188408-events.csv', index=False, float_format='%.5f')
    P_('Events (trapezoid on a quadratic baseline, QLP SAP flux):')
    for r in d.itertuples():
        P_(f'   s{r.sector} {r.kind}: BTJD {r.tc:.4f} +- {r.tc_err:.4f}, depth {r.depth_ppt:.1f} +- {r.depth_err:.1f} ppt, T14 {r.T14_h:.1f} +- {r.T14_err:.1f} h, '
           f'ingress {r.tau_h:.1f} +- {r.tau_err:.1f} h, rms {r.rms_ppt:.2f} ppt, contacts with data {r.contacts}')
    B = d[d.kind == 'B']; nB = np.round((B.tc - B.tc.iloc[0]) / P_GAIA).values
    w = 1 / B.tc_err.values ** 2; A_ = np.vstack([np.ones_like(nB), nB]).T
    cov = np.linalg.inv(A_.T @ (A_ * w[:, None])); c = cov @ A_.T @ (w * B.tc.values)
    chi = np.sum(w * (B.tc.values - A_ @ c) ** 2)
    P_(f'\nOccultation ephemeris (3 events, cycles {nB.astype(int).tolist()}): T_B = BTJD {c[0]:.4f} +- {np.sqrt(cov[0, 0]):.4f} + '
       f'{c[1]:.5f} +- {np.sqrt(cov[1, 1]):.5f} E (chi2 {chi:.1f} for 1); Gaia DR3 P = {P_GAIA:.4f} +- {SP_GAIA:.4f} '
       f'({(c[1] - P_GAIA) / SP_GAIA:+.1f} sigma)')
    A = d[d.kind == 'A']
    for r in A.itertuples():
        ph = ((r.tc - c[0]) / c[1]) % 1
        P_(f'   transit s{r.sector} at phase {ph:.4f} of the occultation ephemeris ({(ph - 0.5) * c[1] * 24:+.1f} h from half a period)')
    # Gaia's conjunction times on this ephemeris
    P_(f'   Gaia DR3 e = 0.031 +- 0.011 (2.8 sigma); omega 84.8 +- 21.6 deg')
    # geometry, circular orbit
    occ = B[B.contacts == '1234']; tr = A[A.contacts == '1234']
    dB = np.average(occ.depth_ppt, weights=1 / occ.depth_err ** 2) / 1e3
    T14 = np.average(occ.T14_h, weights=1 / occ.T14_err ** 2) / 24; tau = np.average(occ.tau_h, weights=1 / occ.tau_err ** 2) / 24
    T23 = T14 - 2 * tau
    dA = tr.depth_ppt.mean() / 1e3; T14A = tr.T14_h.mean() / 24
    L2 = dB                                   # companion's share of the TESS light (total occultation)
    u1, u2 = 0.55, 0.20
    P = c[1]
    P_(f'\nGeometry (circular, uniform discs for the occultation): occultation depth {1e3 * dB:.1f} ppt (companion {100 * L2:.1f}% of the light), '
       f'T14 {24 * T14:.1f} h, T23 {24 * T23:.1f} h; transit depth {1e3 * dA:.1f} ppt, T14 {24 * T14A:.1f} h')
    for b_try in (None,):
        # k from the contact ratio: (T14^2 - T23^2) ... solve for k and b with a/R1 from both durations
        def eqs(p):
            k, b, aR = p
            s14 = np.sqrt(max((1 + k) ** 2 - b ** 2, 0)) / aR; s23 = np.sqrt(max((1 - k) ** 2 - b ** 2, 0)) / aR
            # transit: the companion (radius k R1) crosses the limb-darkened giant at impact b; depth diluted by L2
            mu = np.sqrt(max(1 - b ** 2, 0)); I = (1 - u1 * (1 - mu) - u2 * (1 - mu) ** 2) / (1 - u1 / 3 - u2 / 6)
            dtr = k ** 2 * I * (1 - L2)
            return [P / np.pi * np.arcsin(min(s14, 1)) - T14, P / np.pi * np.arcsin(min(s23, 1)) - T23, (dtr - dA) * 10]
        sol = least_squares(eqs, [0.15, 0.3, 8.0], bounds=([0.01, 0, 1.5], [0.6, 1.2, 40]))
        k, b, aR = sol.x
    P_(f'   k = R2/R1 = {k:.3f}, b = {b:.2f}, a/R1 = {aR:.2f} (i = {np.degrees(np.arccos(b / aR)):.1f} deg); residuals {np.round(sol.fun, 4).tolist()}')
    sb = L2 / (1 - L2) / k ** 2
    P_(f'   companion surface brightness in TESS {sb:.2f} times the giant mean')
    # with Gaia's K1 and the giant's photometric radius
    K1 = 39.4155; e = 0.0312
    a1 = K1 * 1e3 * P * 86400 * np.sqrt(1 - e ** 2) / (2 * np.pi * np.sin(np.arccos(b / aR))) / 6.957e8
    fm = 1.0361e-7 * P * K1 ** 3 * (1 - e ** 2) ** 1.5
    P_(f'   Gaia K1 {K1} km/s: a1 = {a1:.1f} Rsun, f(M) = {fm:.3f} Msun')
    for R1 in (14.0, 18.09, 22.0):
        a = aR * R1
        # a = a1 (M1 + M2) / M2 ; Kepler: a^3 = G (M1 + M2) P^2
        Mt = (a * 6.957e8) ** 3 * 4 * np.pi ** 2 / (6.674e-11 * (P * 86400) ** 2) / 1.989e30
        M2 = Mt * a1 / a; M1 = Mt - M2
        P_(f'   R1 {R1:.1f} Rsun (photometric 18.09 at DR3 parallax, no extinction): a {a:.0f} Rsun, M1 + M2 {Mt:.2f}, M1 {M1:.2f}, M2 {M2:.2f} Msun, R2 {k * R1:.2f} Rsun')
    nxt = [c[0] + n * P for n in range(int(np.ceil((4382 - c[0]) / P)), int((4800 - c[0]) / P) + 1)]
    P_('   coming occultations (BTJD): ' + ', '.join(f'{x:.2f}' for x in nxt) + '; transits half a period after each')
    open(HERE + 'tic399188408-events-output.txt', 'w').write('\n'.join(OUT) + '\n')


if __name__ == '__main__':
    main()
