"""TIC 331825104: eclipses at both of Gaia's conjunctions of a 30.94-d giant orbit, from giant_long_box.py.

QLP SAP flux (30-min bins; sectors 7, 34, 61, 88, all that tess-point lists at or below sector 98). Each sector's
ellipsoidal light (a P/2 harmonic at Gaia's period) is fitted against a cubic away from both conjunctions
(+-1.5 d) and taken out. Each event is then fitted with a trapezoid (centre, depth, T14, ingress) on a quadratic
baseline over +-(T14/2 + 2.5 d), least squares with errors scaled by the residual rms; a contact counts as covered
when data lie within 3.6 h of it. Each kind's centres give a linear ephemeris (cycle counts from Gaia's period); the
other kind's phase on it, and the alias cycle counts, are reported. The durations are compared with a circular
orbit's for Gaia's minimum companion mass and the photometric radius.

Run from the repository root: python3 reviews/duet-findings/yield/tic331825104_events.py
Needs numpy, scipy, pandas, astropy. Writes tic331825104-events.csv and tic331825104-events-output.txt.
"""
import os, urllib.request
import numpy as np, pandas as pd
from astropy.io import fits
from scipy.optimize import least_squares

HERE = 'reviews/duet-findings/yield/'
TIC = 331825104
P_G, SP_G, E_G, K1 = 30.944595, 0.00858, 0.0244, 34.961
R1_PHOT, M2_MIN = 9.4, 0.90          # giant-long-box.csv
TMAX = 3.0                            # longest trapezoid allowed, d
DMAX, TAUMAX = 0.1, 0.7               # deepest (fraction) and longest ingress (d) allowed
BUCKET = 'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/'
CACHE = os.path.expanduser('~/.cache/eba-tess/tic331825104'); os.makedirs(CACHE, exist_ok=True)
OUT = []
def P_(*a): s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)

# conjunction centres per sector from giant-long-box-events.csv ('tc'), and the boxes' dips
SECT = {7: [('A', 1495.71), ('B', 1511.21)], 34: [('A', 2238.51), ('B', 2253.47)], 61: [('A', 2981.30), ('B', 2965.82)],
        88: [('A', 3693.12), ('B', 3708.62)]}


def load(s):
    t = f'{TIC:016d}'
    k = f'{BUCKET}s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_v01_llc.fits'
    f = os.path.join(CACHE, k.split('/')[-1])
    if not os.path.exists(f): urllib.request.urlretrieve(k, f)
    d = fits.open(f)[1].data
    m = np.isfinite(d['TIME']) & np.isfinite(d['SAP_FLUX']) & (d['QUALITY'] == 0) & (d['SAP_FLUX'] > 0)
    t, y = (np.array(d[c][m], float) for c in ('TIME', 'SAP_FLUX'))
    b = np.floor((t - t[0]) / (30 / 1440)).astype(int); nb = np.bincount(b); ok = nb > 0
    t, y = (np.bincount(b, v)[ok] / nb[ok] for v in (t, y))
    return t, y / np.median(y) - 1


def deharm(t, y, conj):
    x = (t - t.mean()) / (t.max() - t.min()); ph = 4 * np.pi * (t - conj[0]) / P_G
    away = np.all([np.abs(t - c) > 1.5 for c in conj], axis=0)
    A = np.vstack([np.ones_like(t), x, x ** 2, x ** 3, np.cos(ph), np.sin(ph)]).T
    c, *_ = np.linalg.lstsq(A[away], y[away], rcond=None)
    return y - A[:, 4:] @ c[4:], np.hypot(c[4], c[5])


def trap(x, tc, d, T, tau):
    ax = np.abs(x - tc); y = np.zeros_like(x)
    y[ax <= T / 2 - tau] = -d
    ing = (ax > T / 2 - tau) & (ax < T / 2); y[ing] = -d * (T / 2 - ax[ing]) / tau
    return y


def fit(t, y, t0):
    sel = np.abs(t - t0) < max(3.5, TMAX / 2 + 2.0); tt, yy = t[sel], y[sel]
    if len(tt) < 60: return None
    def res(p):
        tc, d, T, tau, a0, a1, a2 = p; x = tt - tc
        return yy - (a0 + a1 * x + a2 * x * x + trap(tt, tc, d, T, tau))
    best = None
    for T0 in (1.0, 1.5, 2.0):
        for tc0 in t0 + np.arange(-0.8, 0.81, 0.2):
            r = least_squares(res, [tc0, 0.008, T0, 0.15, 0, 0, 0],
                              bounds=([t0 - 1.5, 0, 0.4, 0.02, -1, -1, -1], [t0 + 1.5, DMAX, TMAX, TAUMAX, 1, 1, 1]))
            if best is None or r.cost < best.cost: best = r
    n = len(tt); s2 = 2 * best.cost / (n - 7)
    cov = np.linalg.pinv(best.jac.T @ best.jac) * s2
    tc, d, T, tau = best.x[:4]
    cover = [np.any(np.abs(tt - c) < 0.15) for c in (tc - T / 2, tc - T / 2 + tau, tc + T / 2 - tau, tc + T / 2)]
    # depth significance: the same fit without the trapezoid
    A = np.vstack([np.ones_like(tt), tt - tc, (tt - tc) ** 2]).T
    c0, *_ = np.linalg.lstsq(A, yy, rcond=None); dchi = (np.sum((yy - A @ c0) ** 2) - 2 * best.cost) / s2
    return best.x, np.sqrt(np.diag(cov)), np.sqrt(s2), n, cover, dchi


def ephem(d):
    n = np.round((d.tc - d.tc.iloc[0]) / P_G).values; w = 1 / d.tc_err.values ** 2
    A = np.vstack([np.ones_like(n), n]).T; cov = np.linalg.inv(A.T @ (A * w[:, None])); c = cov @ A.T @ (w * d.tc.values)
    return n, c, cov, np.sum(w * (d.tc.values - A @ c) ** 2)


def main():
    rows = []
    for s, ev in SECT.items():
        try: t, y = load(s)
        except Exception as e: P_(f's{s}: no QLP file ({e})'); continue
        y, amp = deharm(t, y, [c for _, c in ev])
        P_(f's{s}: {len(t)} 30-min points, BTJD {t.min():.2f}-{t.max():.2f}; P/2 harmonic {1e3 * amp:.1f} ppt removed')
        for k, t0 in ev:
            if not (t.min() - 1 < t0 < t.max() + 1): P_(f'   {k} at {t0:.2f}: outside the sector'); continue
            r = fit(t, y, t0)
            if r is None: P_(f'   {k} at {t0:.2f}: too few points (gap)'); continue
            x, e, rms, n, cover, dchi = r
            rows.append(dict(sector=s, kind=k, tc=x[0], tc_err=e[0], depth_ppt=1e3 * x[1], depth_err=1e3 * e[1], T14_h=24 * x[2],
                             T14_err=24 * e[2], tau_h=24 * x[3], tau_err=24 * e[3], rms_ppt=1e3 * rms, n=n, dchi2=dchi,
                             contacts=''.join('1234'[i] for i in range(4) if cover[i])))
    d = pd.DataFrame(rows); d.to_csv(HERE + 'tic331825104-events.csv', index=False, float_format='%.5f')
    P_('\nEvents (trapezoid on a quadratic baseline, QLP SAP flux less the ellipsoidal harmonic):')
    for r in d.itertuples():
        P_(f'   s{r.sector} {r.kind}: BTJD {r.tc:.4f} +- {r.tc_err:.4f}, depth {r.depth_ppt:.1f} +- {r.depth_err:.1f} ppt, T14 {r.T14_h:.1f} +- {r.T14_err:.1f} h, '
           f'ingress {r.tau_h:.1f} +- {r.tau_err:.1f} h, rms {r.rms_ppt:.2f} ppt, Delta chi2 {r.dchi2:.0f}, contacts with data {r.contacts}')
    good = d[(d.dchi2 > 25) & (d.contacts.str.len() >= 3)]
    eph = {}
    for k in ('A', 'B'):
        g = good[good.kind == k]
        if len(g) < 2: P_(f'\n{k}: fewer than two well-covered events'); continue
        n, c, cov, chi = ephem(g); eph[k] = c
        span = n.max() - n.min()
        P_(f'\n{k} ephemeris ({len(g)} events, cycles {n.astype(int).tolist()}): T = BTJD {c[0]:.4f} +- {np.sqrt(cov[0, 0]):.4f} + '
           f'{c[1]:.5f} +- {np.sqrt(cov[1, 1]):.5f} E (chi2 {chi:.1f} for {len(g) - 2}); Gaia P {P_G:.5f} +- {SP_G:.5f} '
           f'({(c[1] - P_G) / SP_G:+.1f} sigma)')
        for dn in (-1, 1):
            Pa = (g.tc.max() - g.tc.min()) / (span + dn)
            P_(f'   alias {int(span + dn)} cycles over the span: P {Pa:.4f} d, {(Pa - P_G) / SP_G:+.1f} sigma from Gaia')
    if 'A' in eph and 'B' in eph:
        cA, cB = eph['A'], eph['B']; Pm = 0.5 * (cA[1] + cB[1])
        ph = ((cB[0] - cA[0]) / Pm) % 1
        P_(f'\nB at phase {ph:.4f} of A ({(ph - 0.5) * Pm * 24:+.1f} h from half a period): e cos w ~ {np.pi / 2 * (ph - 0.5):+.4f}; '
           f'Gaia e {E_G} +- 0.0166, omega 335.8 +- 32.0 deg (e cos w {E_G * np.cos(np.radians(335.8)):+.4f})')
    # durations against a circular orbit with Gaia's minimum companion mass
    for M1 in (1.0, 1.5, 2.5):
        Mt = M1 + M2_MIN
        a = (6.674e-11 * Mt * 1.989e30 * (P_G * 86400) ** 2 / (4 * np.pi ** 2)) ** (1 / 3) / 6.957e8
        R2 = M2_MIN ** 0.8
        Tc = P_G / np.pi * np.arcsin(min((R1_PHOT + R2) / a, 1)) * 24
        P_(f'   M1 {M1} + M2 {M2_MIN} Msun: a {a:.1f} Rsun, central T14 {Tc:.1f} h for R1 {R1_PHOT} + R2 {R2:.2f} Rsun')
    fm = 1.0361e-7 * P_G * K1 ** 3 * (1 - E_G ** 2) ** 1.5
    P_(f'   f(M) = {fm:.3f} Msun')
    open(HERE + 'tic331825104-events-output.txt', 'w').write('\n'.join(OUT) + '\n')


if __name__ == '__main__':
    main()
