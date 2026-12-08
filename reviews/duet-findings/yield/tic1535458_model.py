"""Q005 (TIC 1535458): a physical eclipse model of its four 2026 full-frame events (transits at A in sectors 107 and 108,
occultations at B in sectors 106 and 108), from the light curves of tic1535458_ffi.py.

Model: batman, circular orbit at Gaia's period with the occultation's time free (dt_B from half a period after the transit,
2 e cos omega P/pi to first order), quadratic limb darkening (0.55, 0.15) for the giant held; free: transit time, a/R1,
R2/R1, b, the companion's share of the light, dt_B, and a quadratic baseline per event over +-3.5 d. Sector 108's
occultation, which starts 1.9 d into the sector on its opening ramp, is fitted with and without. Least squares with errors
scaled to the residual rms. Masses: a = a/R1 x R1 at the photometric R1 (9.30 Rsun) and 10-12 Rsun, with Gaia's
a1 sin i (i from b).

Run from the repository root: python3 reviews/duet-findings/yield/tic1535458_model.py
Needs numpy, scipy, pandas, astropy, tess-point, batman-package; network. Writes tic1535458-model-output.txt."""
import sys, os, warnings
import numpy as np, pandas as pd, batman
from scipy.optimize import least_squares
from tess_stars2px import tess_stars2px_function_entry as s2p
warnings.filterwarnings('ignore')
HERE = 'reviews/duet-findings/yield/'
sys.path.insert(0, os.path.join(HERE, '..', 'novelty')); import tess_cube as TC
TIC = 1535458; OUT = []
def P_(s): print(s, flush=True); OUT.append(s)
r = pd.read_csv('reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv').set_index('tic').loc[TIC]
P, e, K1 = r.period, r.eccentricity, r.semi_amplitude_primary
a1 = 1.9758e-2*np.sqrt(1 - e**2)*K1*P
EVENTS = [(106, 'B', 4247.40), (107, 'A', 4270.39), (108, 'A', 4316.53), (108, 'B', 4293.63)]
o = s2p(TIC, r.ra, r.dec); LC = {}
for s, cam, ccd, col, row in zip(o[3], o[4], o[5], o[6], o[7]):
    if s < 99: continue
    d = TC.cached_cutout(int(s), int(cam), int(ccd), int(round(row)) - 8, int(round(col)) - 8, 15, f'tic{TIC}')
    f = d['flux']; yc, xc = 7 + (row - round(row)), 7 + (col - round(col))
    yy, xx = np.mgrid[:15, :15]; rr = np.hypot(yy - yc, xx - xc); ap = rr <= 1.6; bk = rr >= 5
    bkg = np.nanmedian(f[bk], axis=0); fl = np.nansum(f[ap] - bkg[None], axis=0)
    t = (d['TSTART'] + d['TSTOP'])/2; q = d['DQUALITY'] if 'DQUALITY' in d else d['QUALITY']
    ok = (q == 0) & np.isfinite(fl) & (fl > 0); t, fl = t[ok], fl[ok]
    b = np.floor((t - t[0])/(30/1440)).astype(int); nb = np.bincount(b); k = nb > 0
    LC[int(s)] = (np.bincount(b, t)[k]/nb[k], (np.bincount(b, fl)[k]/nb[k])/np.median(fl) - 1)


def run(evs, label):
    ev = []
    for s, kind, c in evs:
        t, y = LC[s]; m = np.abs(t - c) < 3.5; ev.append((kind, t[m], y[m]))
    def model(p):
        t0, aR, k, bb, fp, dtB = p[:6]
        inc = np.degrees(np.arccos(min(0.999, bb/aR)))
        bp = batman.TransitParams(); bp.t0 = t0; bp.per = P; bp.rp = k; bp.a = aR; bp.inc = inc; bp.ecc = 0.; bp.w = 90.
        bp.u = [0.55, 0.15]; bp.limb_dark = 'quadratic'; bp.fp = fp; bp.t_secondary = t0 + P/2 + dtB
        res = []
        for i, (kind, t, y) in enumerate(ev):
            x = t - t.mean(); base = p[6 + 3*i] + p[7 + 3*i]*x + p[8 + 3*i]*x*x
            if kind == 'A': f = batman.TransitModel(bp, t, supersample_factor=3, exp_time=0.0208).light_curve(bp) - 1
            else: f = batman.TransitModel(bp, t, transittype='secondary', supersample_factor=3, exp_time=0.0208).light_curve(bp) - 1 - fp
            res.append(y - base - f)
        return np.concatenate(res)
    nb = 3*len(ev); best = None
    for b0 in (0.1, 0.5, 0.8):
        for a0 in (6.0, 8.0):
            p0 = [4270.39, a0, 0.13, b0, 0.06, 0.1] + [0.0]*nb
            lo = [4269.9, 2.0, 0.03, 0.0, 0.0, -2.0] + [-1]*nb; hi = [4270.9, 20., 0.4, 1.2, 0.3, 2.0] + [1]*nb
            rr_ = least_squares(model, p0, bounds=(lo, hi))
            if best is None or rr_.cost < best.cost: best = rr_
    n = sum(len(x[1]) for x in ev); s2 = 2*best.cost/(n - len(best.x))
    er = np.sqrt(np.diag(np.linalg.pinv(best.jac.T @ best.jac)*s2))
    t0, aR, k, bb, fp, dtB = best.x[:6]
    P_(f'{label}: transit BTJD {t0:.3f} +- {er[0]:.3f}, a/R1 {aR:.2f} +- {er[1]:.2f}, R2/R1 {k:.4f} +- {er[2]:.4f}, b {bb:.2f} +- {er[3]:.2f}, '
       f'companion share {1e3*fp:.1f} +- {1e3*er[4]:.1f} ppt, occultation {dtB:+.3f} +- {er[5]:.3f} d from half a period '
       f'(e cos omega {np.pi*dtB/(2*P):+.4f}); surface brightness ratio {fp/k**2:.2f}; rms {1e3*np.sqrt(s2):.1f} ppt')
    inc = np.arccos(min(0.999, bb/aR))
    for R1 in (9.30, 10.0, 11.0, 12.0):
        a = aR*R1; Mt = (a*6.957e8/1.496e11)**3/(P/365.25)**2; q = a1/np.sin(inc)/a
        P_(f'   R1 {R1:.2f}: a {a:.1f} Rsun, R2 {k*R1:.2f} Rsun, M1 {(1 - q)*Mt:.2f} and M2 {q*Mt:.2f} Msun')
    return best


run(EVENTS, 'all four events')
run(EVENTS[:3], 'without sector 108 occultation')
open(HERE + 'tic1535458-model-output.txt', 'w').write('\n'.join(OUT) + '\n')
