"""R752 (TIC 64829183, 43.143 d): eclipse times from a fixed empirical eclipse shape, so that an eclipse with one side
missing or flagged cannot trade its mid-time against its duration.
The shapes are the 200-s QLP primary of sector 77 (BTJD 3398.85) and secondary of sector 84 (BTJD 3600.36), on SAP flux, each
divided by a line fitted outside 0.6 d of the eclipse, binned to 0.01 d and centred by symmetry. Every other eclipse in QLP
(SAP flux) and TESS-SPOC (PDCSAP flux) within 1.3 d is fitted for a time shift, a depth scale and a linear baseline, the shape
smeared over the cadence. Two passes: QUALITY == 0 only, and all cadences (QLP flags the scattered-light stretches that
hold the egresses of the sector 16 and 17 secondaries and part of the sector 57 secondary). Coverage counts are the points
in -0.47..-0.15 d, -0.15..0.15 d and 0.15..0.47 d of the eclipse centre (T14 22.0-24.4 h).
Run from the repository root:  python3 reviews/duet-findings/triples/r752_template_times.py > reviews/duet-findings/triples/r752-template-times-output.txt
Writes r752-template-times.csv next to this script. Needs numpy, scipy, astropy; network (MAST's public bucket)."""
import os, sys
import numpy as np, pandas as pd
from astropy.io import fits
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'timing'))
import ruwe_all_sectors as ra

TIC = 64829183
# (sector, cycle, kind, starting mid-time); cycle 0 primary BTJD 1759.4456, secondaries 14.20 d before a primary
EV = [(16, -1, 'S', 1745.2686), (16, 0, 'P', 1759.4456), (17, 0, 'S', 1788.4058), (24, 4, 'S', 1960.9722), (24, 5, 'P', 1975.1692),
      (57, 25, 'S', 2866.95), (57, 26, 'P', 2881.1586), (77, 38, 'P', 3398.8525), (84, 42, 'S', 3600.3635)]
HW = 0.47
KEYS = {}


def lc(s, prod, allq):
    k = [k for k in KEYS if ra.sector(k) == s and ra.product(k) == prod]
    if not k: return None
    ra.load(k[0])   # caches the file
    d = fits.open(os.path.join(ra.CACHE, k[0].split('/')[-1]))[1].data
    col = 'SAP_FLUX' if prod == 'qlp' else 'PDCSAP_FLUX'
    t, f, q = np.array(d['TIME'], float), np.array(d[col], float), np.array(d['QUALITY'])
    m = np.isfinite(t) & np.isfinite(f) & ((q == 0) | allq)
    return t[m], f[m] / np.nanmedian(f[m])


def shape(kind):
    s, tc = (77, 3398.8525) if kind == 'P' else (84, 3600.3635)
    t, f = lc(s, 'qlp', False); m = np.abs(t - tc) < 1.5; t, f = t[m] - tc, f[m]
    oot = np.abs(t) > 0.6; y = f / np.polyval(np.polyfit(t[oot], f[oot], 1), t)
    edges = np.arange(-1.5, 1.5001, 0.01); i = np.digitize(t, edges); ok = [j for j in range(1, len(edges)) if (i == j).any()]
    x = np.array([t[i == j].mean() for j in ok]); yy = np.array([np.median(y[i == j]) for j in ok])
    inn = x[np.abs(x) < HW]
    sh = min(np.arange(-0.01, 0.01, 0.0002), key=lambda c: np.sum((np.interp(inn + c, x, yy) - np.interp(-inn + c, x, yy))**2))
    return x - sh, yy


def model(T, dt, cad):
    x, yy = T
    if cad < 0.003: return np.interp(dt, x, yy, left=1, right=1)
    return np.mean([np.interp(dt + o, x, yy, left=1, right=1) for o in np.linspace(-cad/2, cad/2, 9)], axis=0)


def fit(t, f, tc, T):
    cad = float(np.median(np.diff(t))); m = np.abs(t - tc) < 1.3; t, f = t[m], f[m]
    cov = (int(((t-tc > -HW) & (t-tc < -0.15)).sum()), int((np.abs(t-tc) < 0.15).sum()), int(((t-tc > 0.15) & (t-tc < HW)).sum()))
    R = lambda p: f - (p[2] + p[3]*(t - tc)) * (1 - p[1]*(1 - model(T, t - tc - p[0], cad)))
    r = least_squares(R, [0, 1, 1, 0], x_scale=[1e-3, 0.01, 1e-3, 1e-3])
    s2 = np.sum(r.fun**2)/(len(t) - 4); C = np.linalg.inv(r.jac.T @ r.jac)*s2
    return tc + r.x[0], np.sqrt(C[0, 0]), r.x[1], cov, len(t), np.sqrt(s2), cad


def main():
    KEYS.update({k: 1 for k in ra.keys(TIC)})
    T = {'P': shape('P'), 'S': shape('S')}; rows = []
    for allq in (False, True):
        for s, cy, kind, tc in EV:
            for prod in ('qlp', 'tess-spoc'):
                x = lc(s, prod, allq)
                if x is None or (np.abs(x[0] - tc) < 1.3).sum() < 20: continue
                tm, e, D, cov, n, rms, cad = fit(x[0], x[1], tc, T[kind])
                rows.append(dict(sector=s, product=prod, flagged_kept=int(allq), kind=kind, cycle=cy, t_mid=round(tm, 6), t_err_min=round(e*1440, 3),
                                 depth_scale=round(D, 4), n_ingress=cov[0], n_core=cov[1], n_egress=cov[2], n=n, rms_ppt=round(rms*1e3, 3), cadence_min=round(cad*1440, 2)))
    d = pd.DataFrame(rows); d.to_csv(os.path.join(HERE, 'r752-template-times.csv'), index=False)
    print(d.to_string(index=False))


if __name__ == '__main__':
    main()
