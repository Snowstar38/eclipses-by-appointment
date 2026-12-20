"""R2347 (TIC 234527336): the eclipse mid-times of r2347_model.py checked on TESS-SPOC (PDCSAP flux, sectors 28, 29 at 10 min,
68, 69 at 200 s), an independent pipeline and aperture. Each eclipse is fitted with the physical model of
r2347-model-best.json (geometry of its epoch held), free in mid-time, a depth scale and a linear baseline.
Run from the repository root after r2347_model.py:  python3 reviews/duet-findings/triples/r2347_spoc_times.py > reviews/duet-findings/triples/r2347-spoc-times-output.txt"""
import os, sys, json
import numpy as np, pandas as pd
from astropy.io import fits
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'timing'))
import r2347_model as M, ruwe_all_sectors as ra
b = json.load(open(os.path.join(HERE, 'r2347-model-best.json'))); epo = np.array(b['epochs'])
q = pd.read_csv(os.path.join(HERE, 'r2347-model-events.csv'))
ks = {ra.sector(k): k for k in ra.keys(M.TIC) if ra.product(k) == 'tess-spoc'}
rows = []
for s in (28, 29, 68, 69):
    ra.load(ks[s]); d = fits.open(os.path.join(ra.CACHE, ks[s].split('/')[-1]))[1].data
    t, f = np.array(d['TIME'], float), np.array(d['PDCSAP_FLUX'], float)
    m = np.isfinite(t) & np.isfinite(f) & (np.array(d['QUALITY']) == 0); t, f = t[m], f[m]/np.nanmedian(f[m]); cad = float(np.median(np.diff(t)))
    for _, r in q[q.sector == s].iterrows():
        k = M.EPOCH.index(str(r.epoch)); ci, ecw, esw = epo[k]
        w = np.abs(t - r.t_mid) < 0.40
        if w.sum() < 20 or (t[w] - r.t_mid < -0.21).sum() < 5 or (t[w] - r.t_mid > 0.21).sum() < 5: continue
        tt, ff = t[w], f[w]
        R = lambda p: ff - (p[2] + p[3]*(tt - r.t_mid))*(1 - p[1]*(1 - M.flux(tt - r.t_mid - p[0], r.kind, ci, ecw, esw, b['r1'], b['r2'], b['J'], b['L3'], cad)))
        z = least_squares(R, [0, 1, 1, 0], x_scale=[1e-3, 0.01, 1e-3, 1e-3])
        s2 = np.sum(z.fun**2)/(len(tt) - 4); e = np.sqrt(np.linalg.pinv(z.jac.T @ z.jac)[0, 0]*s2)
        rows.append(dict(sector=s, kind=r.kind, cycle=r.cycle, qlp_t=r.t_mid, spoc_t=round(r.t_mid + z.x[0], 6), spoc_minus_qlp_min=round(z.x[0]*1440, 2),
                         spoc_err_min=round(e*1440, 2), qlp_err_min=r.t_err_min, depth_scale=round(z.x[1], 3)))
d = pd.DataFrame(rows); print(d.to_string(index=False))
print(f'TESS-SPOC minus QLP: median {d.spoc_minus_qlp_min.median():+.2f} min, rms {d.spoc_minus_qlp_min.std():.2f} min over {len(d)} eclipses')
