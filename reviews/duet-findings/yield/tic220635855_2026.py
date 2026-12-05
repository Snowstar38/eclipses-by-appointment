"""TIC 220635855 in TESS sector 99 (2026), which has no QLP light curve: the transit the eclipse model predicts.
Aperture photometry on a 15 x 15 pixel cutout read by byte range from the sector's FFI cube on MAST's public AWS
bucket (novelty/tess_cube.py and the aperture rule of novelty/toi2008_ffi.py: pixels within 2.6 px of the star's peak
and above 5% of it, background the median of pixels 5 px or more away; 200-s cadences with DQUALITY 0, binned to
30 min). The posterior median of tic220635855_model.py fixes the transit's shape; its centre, a depth scale and a
linear or quadratic baseline over the sector's first 5.5-10 d are fitted, and the centre is compared with the model's ephemeris
(T_B = BTJD 1579.76108 + 55.5034236 E, transit at half a period; spread over the posterior draws).
Run from the repository root: python3 reviews/duet-findings/yield/tic220635855_2026.py
Needs numpy, pandas, batman, tess-point. Writes tic220635855-2026-output.txt here."""
import sys, os, numpy as np, pandas as pd, batman
sys.path.insert(0, 'reviews/duet-findings/novelty'); sys.path.insert(0, 'reviews/duet-findings/yield')
import tess_cube as C
from toi2008_ffi import phot
HERE = 'reviews/duet-findings/yield'
ch = pd.read_csv(os.path.join(HERE, 'tic220635855-model-chain.csv')); m = ch.median()
OUT = []
def pr(*a): s = ' '.join(str(x) for x in a); print(s); OUT.append(s)
d = C.cached_cutout(99, 3, 2, 1114 - 8, 986 - 8, 15, 'tic220635855')
t, y, nap, pk = phot(d)
b = np.floor((t - t[0])/(30/1440)).astype(int); nb = np.bincount(b); ok = nb > 0
t, y = np.bincount(b, t)[ok]/nb[ok], np.bincount(b, y)[ok]/nb[ok]
pr(f's99: {len(t)} 30-min bins, BTJD {t.min():.2f}-{t.max():.2f}, aperture {nap} px, peak at {pk}')
E = 44.5; tp = ch.T0 + E*ch.P
pr(f'predicted transit centre {np.median(tp):.4f} +- {np.std(tp):.4f} BTJD')
def shape(tt, tc):
    p = batman.TransitParams(); p.t0 = tc; p.per = m.P; p.rp = m.k; p.a = m.aR; p.inc = np.degrees(np.arccos(m.b/m.aR))
    p.ecc = 0.; p.w = 90.; p.u = [m.u1, m.u2]; p.limb_dark = 'quadratic'
    f = batman.TransitModel(p, tt, supersample_factor=5, exp_time=1/48.).light_curve(p)
    return (f - 1)/(1 + m.L2)      # fractional dip in total light
def chi2(tt, yy, tc, order, sig=1.):
    x = tt - tt.mean(); A = np.vstack([x**k for k in range(order + 1)] + ([shape(tt, tc)] if tc is not None else [])).T
    c, *_ = np.linalg.lstsq(A, yy, rcond=None); return np.sum((yy - A@c)**2)/sig**2, c
pr('baseline window (d from sector start), order: centre (BTJD), O - C (min), depth / model (model 6.29 ppt), rms, chi2 gain over no transit')
res = []
for W in (5.5, 6.5, 8, 10):
    for order in (1, 2):
        sel = t < t.min() + W; tt, yy = t[sel], y[sel] + 1
        grid = np.arange(np.median(tp) - 1.0, np.median(tp) + 1.0, 0.002)
        cs = np.array([chi2(tt, yy, g, order)[0] for g in grid]); tc = grid[np.argmin(cs)]
        x2, c = chi2(tt, yy, tc, order); sig = np.sqrt(x2/len(tt))
        fine = np.arange(tc - 0.1, tc + 0.1, 0.001); cf = np.array([chi2(tt, yy, g, order, sig)[0] for g in fine])
        ins = fine[cf <= cf.min() + 1]; e = (ins.max() - ins.min())/2
        gain = chi2(tt, yy, None, order, sig)[0] - cf.min()
        res.append((tc, e))
        pr(f'  {W:4.1f} d, {"linear" if order == 1 else "quadratic":9s}: {tc:.4f} +- {e:.4f}, {(tc - np.median(tp))*1440:+6.1f} min, {c[-1]:.2f}, '
           f'{sig*1e3:.2f} ppt, {gain:.0f}')
r = np.array(res)
pr(f'centres span {(r[:, 0].min() - np.median(tp))*1440:+.0f} to {(r[:, 0].max() - np.median(tp))*1440:+.0f} min of the prediction; median {(np.median(r[:, 0]) - np.median(tp))*1440:+.0f} min')
open(os.path.join(HERE, 'tic220635855-2026-output.txt'), 'w').write('\n'.join(OUT) + '\n')
