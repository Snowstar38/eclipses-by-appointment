"""R729 (TIC 236223193): eclipse mid-times from every TESS light curve on MAST's public AWS bucket.

Fits a trapezoid (centre, depth, total duration, ingress) on a linear local baseline to each eclipse in
TESS-SPOC PDCSAP (s15, s41, s55, s75) and QLP (s82, the only product there), with errors from the residual
scatter and a bootstrap over residual blocks. Writes r729-events.csv here, then the joint ephemeris of
both eclipse families and the phase between them.

Run from the repository root: python3 reviews/duet-findings/gaia-errors/r729_times.py
Needs numpy, scipy, astropy; downloads ~10 MB to ~/.cache/eba-tess/.
"""
import os, sys, csv, urllib.request
import numpy as np
from astropy.io import fits
from scipy.optimize import least_squares

HERE = os.path.dirname(os.path.abspath(__file__))
S3 = 'https://stpubdata.s3.amazonaws.com/'
CACHE = os.path.expanduser('~/.cache/eba-tess/')
KEYS = ['mast/hlsp/tess-spoc/s0015/target/0000/0002/3622/3193/hlsp_tess-spoc_tess_phot_0000000236223193-s0015_tess_v1_lc.fits',
        'mast/hlsp/tess-spoc/s0041/target/0000/0002/3622/3193/hlsp_tess-spoc_tess_phot_0000000236223193-s0041_tess_v1_lc.fits',
        'mast/hlsp/tess-spoc/s0055/target/0000/0002/3622/3193/hlsp_tess-spoc_tess_phot_0000000236223193-s0055_tess_v1_lc.fits',
        'mast/hlsp/tess-spoc/s0075/target/0000/0002/3622/3193/hlsp_tess-spoc_tess_phot_0000000236223193-s0075_tess_v1_lc.fits',
        'mast/hlsp/qlp/s0082/0000/0002/3622/3193/hlsp_qlp_tess_ffi_s0082-0000000236223193_tess_v01_llc.fits']
P0, TA, SEP = 35.2356, 2431.26, 0.8091         # Fable 5.1's joint fit: deep at TA, other at TA + 0.8091 P


def load(k):
    f = os.path.join(CACHE, os.path.basename(k))
    if not os.path.exists(f):
        os.makedirs(CACHE, exist_ok=True); urllib.request.urlretrieve(S3 + k, f)
    d = fits.open(f)[1].data
    c = 'PDCSAP_FLUX' if 'PDCSAP_FLUX' in d.names else ('KSPSAP_FLUX' if 'KSPSAP_FLUX' in d.names else 'DET_FLUX')
    t, y, q = d['TIME'], d[c], d['QUALITY']
    m = np.isfinite(t) & np.isfinite(y) & (q == 0)
    return t[m], y[m]/np.nanmedian(y[m]), int(k.split('/s00')[1][:2]), 'tess-spoc' if 'spoc' in k else 'qlp'


def trap(p, t):
    c, d, D, g, a, b = p
    x = np.abs(t - c); g = np.clip(g, 1e-3, D/2)
    f = np.where(x <= D/2 - g, 1.0, np.where(x >= D/2, 0.0, (D/2 - x)/g))
    return (a + b*(t - c))*(1 - d*f)


def fit(t, y, tc):
    w = np.abs(t - tc) < 0.6; t, y = t[w], y[w]
    if np.sum(np.abs(t - tc) < 0.05) < 3 or np.sum(np.abs(t - tc) > 0.15) < 10: return None
    best = None
    for c0 in np.arange(tc - 0.08, tc + 0.081, 0.02):
        r = least_squares(lambda p: trap(p, t) - y, [c0, 0.014, 0.12, 0.03, 1, 0],
                          bounds=([tc - 0.3, 0, 0.03, 0.002, 0.9, -1], [tc + 0.3, 0.1, 0.4, 0.2, 1.1, 1]))
        if best is None or r.cost < best.cost: best = r
    res = y - trap(best.x, t); s = np.std(res)
    J = best.jac; cov = np.linalg.pinv(J.T @ J)*s**2; ec = np.sqrt(cov[0, 0])
    # residual-block bootstrap for red noise
    rng = np.random.default_rng(3); cs = []; blk = max(3, int(0.02/np.median(np.diff(t))))
    for _ in range(100):
        nb = len(res)//blk + 1; idx = rng.integers(0, nb, nb)
        rr = np.concatenate([res[i*blk:(i + 1)*blk] for i in idx])[:len(res)]
        if len(rr) < len(res): rr = np.r_[rr, rng.choice(res, len(res) - len(rr))]
        cs.append(least_squares(lambda p: trap(p, t) - (trap(best.x, t) + rr), best.x, bounds=([tc - 0.3, 0, 0.03, 0.002, 0.9, -1], [tc + 0.3, 0.1, 0.4, 0.2, 1.1, 1])).x[0])
    return best.x, max(ec, np.std(cs)), s, len(t)


def main():
    rows = []
    for k in KEYS:
        t, y, sec, prod = load(k)
        for fam, t0 in (('deep', TA), ('other', TA + SEP*P0)):
            for n in range(-30, 40):
                tc = t0 + n*P0
                if not (t.min() + 0.2 < tc < t.max() - 0.2): continue
                r = fit(t, y, tc)
                if r is None: continue
                p, e, s, npt = r
                if p[1]/ (s/np.sqrt(max(1, np.sum(np.abs(t - p[0]) < p[2]/2)))) < 5: continue
                rows.append(dict(family=fam, sector=sec, product=prod, btjd=round(p[0], 5), err_d=round(e, 5), depth_ppt=round(1e3*p[1], 2),
                                 duration_d=round(p[2], 4), ingress_d=round(p[3], 4), rms_ppt=round(1e3*s, 2), n=npt))
    md = np.median([r['depth_ppt'] for r in rows])
    drop = [r for r in rows if r['depth_ppt'] < 0.4*md]      # partial events at a gap edge (s82's lone QLP dip)
    for r in drop: print('dropped (depth under 0.4 x median, partial at a gap edge):', r)
    rows = [r for r in rows if r['depth_ppt'] >= 0.4*md]
    with open(os.path.join(HERE, 'r729-events.csv'), 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    for r in rows: print(r)
    # joint ephemeris: t = T0 + n P (+ dphi P for 'other')
    t = np.array([r['btjd'] for r in rows]); e = np.array([r['err_d'] for r in rows]); o = np.array([r['family'] == 'other' for r in rows], float)
    n = np.round((t - TA - o*SEP*P0)/P0)
    A = np.vstack([np.ones_like(n), n, o]).T/e[:, None]; b = t/e
    x, *_ = np.linalg.lstsq(A, b, rcond=None); C = np.linalg.inv(A.T @ A)
    chi = np.sum((A @ x - b)**2); dof = len(t) - 3; sc = max(1, np.sqrt(chi/dof))
    res = t - (x[0] + x[1]*n + x[2]*o)
    print(f'\njoint fit of {len(t)} eclipses: T0 {x[0]:.5f} +- {np.sqrt(C[0,0])*sc:.5f}, P {x[1]:.6f} +- {np.sqrt(C[1,1])*sc:.6f} d, '
          f'other - deep {x[2]:.5f} d = {x[2]/x[1]:.6f} +- {np.sqrt(C[2,2])*sc/x[1]:.6f} in phase; chi2/dof {chi:.1f}/{dof}; residuals (min) {np.round(res*1440, 1).tolist()}')
    # per sector: the other eclipse precedes the deep one within the sector; its lead and the mean time of the pair
    print('\nper sector: lead of the other eclipse (d), mean of the pair against the linear ephemeris (min)')
    sep = []
    for sec in sorted({r['sector'] for r in rows}):
        q = {r['family']: r for r in rows if r['sector'] == sec}
        if len(q) < 2: continue
        L = q['deep']['btjd'] - q['other']['btjd']; eL = np.hypot(q['deep']['err_d'], q['other']['err_d'])
        nd = np.round((q['deep']['btjd'] - x[0])/x[1]); mid = (q['deep']['btjd'] + q['other']['btjd'])/2 - (x[0] + x[1]*nd - (x[1] - x[2])/2)
        sep.append((q['deep']['btjd'], L, eL)); print(f'  s{sec}: lead {L:.4f} +- {eL:.4f} d; pair mean {mid*1440:+.1f} min')
    sep = np.array(sep); w = 1/sep[:, 2]**2
    Lm = np.sum(w*sep[:, 1])/np.sum(w); chiL = np.sum(w*(sep[:, 1] - Lm)**2)
    print(f'  lead constant: {Lm:.4f} d, chi2 {chiL:.0f} for {len(sep) - 1} dof; range {np.ptp(sep[:, 1])*1440:.0f} min')
    for fam in ('deep', 'other'):
        q = [r for r in rows if r['family'] == fam]
        print(f'{fam}: depth {np.mean([r["depth_ppt"] for r in q]):.1f} ppt, duration {np.mean([r["duration_d"] for r in q]):.4f} d (n = {len(q)})')


if __name__ == '__main__':
    main()
