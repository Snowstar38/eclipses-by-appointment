"""Q005 (TIC 1535458, Gaia DR3 4875254662302883712; SB1, P = 46.1375 +- 0.0079 d, e = 0.010, significance 128) in the 2026
TESS full-frame images (sectors 106-108), where Gaia's orbit puts both conjunctions inside the data.

Light: the FFI-cube cutouts of leads_ffi_test.py (15 x 15 px; novelty/tess_cube.py), aperture photometry of radius 1.6 px at
tess-point's position, background the median of pixels 5 px or more away, quality 0, 30-min bins. Each event inside +-4 d
of a conjunction is fitted with a trapezoid (centre, depth, total duration T14, ingress) on a quadratic baseline, least
squares with errors scaled to the residual rms. Pixels: per event, each pixel's depth from a box over the flat bottom
(|t - t0| < (T14/2 - ingress)) on a quadratic baseline over +-(T14/2 + 2 d); the depth map is fitted as a scaled copy of the
out-of-eclipse image over the 9 x 9 core (the scale is the fractional depth of the star the pixels see), and its
flux-weighted centroid (positive depths, 7 x 7 core) is compared with the out-of-eclipse centroid (21"/px).
Gaia's conjunctions: main-search rows (t_periastron + 389.0), conj_check.py's convention (A at nu = pi/2 - omega).

Run from the repository root: python3 reviews/duet-findings/yield/tic1535458_ffi.py
Needs numpy, scipy, pandas, astropy, tess-point; network (FFI cube byte ranges). Writes tic1535458-ffi-output.txt."""
import sys, os, warnings
import numpy as np, pandas as pd
from scipy.optimize import least_squares
from tess_stars2px import tess_stars2px_function_entry as s2p
warnings.filterwarnings('ignore')
HERE = 'reviews/duet-findings/yield/'
sys.path.insert(0, os.path.join(HERE, '..', 'novelty')); import tess_cube as TC
TIC = 1535458; OUT = []
def P_(s): print(s, flush=True); OUT.append(s)

r = pd.read_csv('reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv').set_index('tic').loc[TIC]
P, e, w = r.period, r.eccentricity, np.radians(r.arg_periastron)
def t_of_nu(nu):
    E = 2*np.arctan(np.sqrt((1 - e)/(1 + e))*np.tan(nu/2)); return r.t_periastron + 389.0 + (E - e*np.sin(E))/(2*np.pi)*P
cen = {'A': t_of_nu(np.pi/2 - w), 'B': t_of_nu(3*np.pi/2 - w)}
P_(f'TIC {TIC}: P {P:.5f} +- {r.period_error:.5f} d, e {e:.3f}, omega {np.degrees(w):.1f}, significance {r.significance:.0f}; '
   f'conjunction A {cen["A"]:.3f}, B {cen["B"]:.3f} (B - A {(cen["B"] - cen["A"]) % P:.3f} d)')


def trap(p, t):
    t0, dep, T14, tin = p; x = np.abs(t - t0); tin = min(tin, T14/2)
    return -dep*np.clip((T14/2 - x)/tin, 0, 1)


o = s2p(TIC, r.ra, r.dec); res = []
for s, cam, ccd, col, row in zip(o[3], o[4], o[5], o[6], o[7]):
    if s < 99: continue
    d = TC.cached_cutout(int(s), int(cam), int(ccd), int(round(row)) - 8, int(round(col)) - 8, 15, f'tic{TIC}')
    f = d['flux']; yc, xc = 7 + (row - round(row)), 7 + (col - round(col))
    yy, xx = np.mgrid[:15, :15]; rr = np.hypot(yy - yc, xx - xc); ap = rr <= 1.6; bk = rr >= 5
    bkg = np.nanmedian(f[bk], axis=0); fl = np.nansum(f[ap] - bkg[None], axis=0)
    t = (d['TSTART'] + d['TSTOP'])/2; q = d['DQUALITY'] if 'DQUALITY' in d else d['QUALITY']
    ok = (q == 0) & np.isfinite(fl) & (fl > 0); t, fl, im = t[ok], fl[ok], (f - bkg[None, None])[:, :, ok]
    y = fl/np.median(fl) - 1
    for k, c0 in cen.items():
        for n in range(int((t.min() - c0)//P) - 1, int((t.max() - c0)//P) + 2):
            c = c0 + n*P
            m = np.abs(t - c) < 4.0
            if m.sum() < 500 or (np.abs(t - c) < 1).sum() < 100: continue
            tt, yy_ = t[m], y[m]
            def resid(p): x = tt - p[0]; return yy_ - trap(p[:4], tt) - (p[4] + p[5]*x + p[6]*x*x)
            best = None
            for dt in (-1.0, -0.5, 0, 0.5, 1.0):
                for T14 in (1.0, 1.6):
                    rr_ = least_squares(resid, [c + dt, 0.03, T14, 0.2, 0, 0, 0], bounds=([c - 3, -0.5, 0.2, 0.02, -1, -1, -1], [c + 3, 0.5, 3.5, 1.5, 1, 1, 1]))
                    if best is None or rr_.cost < best.cost: best = rr_
            s2 = 2*best.cost/(len(tt) - 7); cov = np.linalg.pinv(best.jac.T @ best.jac)*s2; er = np.sqrt(np.diag(cov))
            t0, dep, T14, tin = best.x[:4]
            # pixels over the flat bottom
            flat = max(T14/2 - tin, 0.1); mp = np.abs(t - t0) < T14/2 + 2
            tp = t[mp] - t0; core = np.abs(tp) < flat; use = core | (np.abs(tp) > T14/2 + 0.05)
            A = np.vstack([np.ones(use.sum()), tp[use], tp[use]**2, core[use].astype(float)]).T
            Y = im[:, :, mp][:, :, use].reshape(225, -1).T
            cf = np.linalg.lstsq(A, Y, rcond=None)[0]; dm = -cf[3].reshape(15, 15)
            oot = np.nanmedian(im[:, :, mp][:, :, np.abs(tp) > T14/2 + 0.05], axis=2)
            sl = slice(3, 12); a, b = oot[sl, sl].ravel(), dm[sl, sl].ravel()
            sc = np.dot(a, b)/np.dot(a, a); chi = np.sum((b - sc*a)**2)/np.sum(b**2)
            sl7 = slice(4, 11); Y7, X7 = np.mgrid[4:11, 4:11]
            pos = np.clip(dm[sl7, sl7], 0, None); oo = np.clip(oot[sl7, sl7], 0, None)
            dcx = 21*((pos*X7).sum()/pos.sum() - (oo*X7).sum()/oo.sum()); dcy = 21*((pos*Y7).sum()/pos.sum() - (oo*Y7).sum()/oo.sum())
            res.append(dict(sector=int(s), kind=k, t_pred=c, t0=t0, t0_err=er[0], depth=1e3*dep, depth_err=1e3*er[1], T14_h=24*T14,
                            ingress_h=24*tin, pix_scale=1e3*sc, pix_frac_resid=chi, dcen=np.hypot(dcx, dcy)))
            P_(f's{s} {k}: t0 BTJD {t0:.3f} +- {er[0]:.3f} ({24*(t0 - c):+.1f} h from Gaia), depth {1e3*dep:.1f} +- {1e3*er[1]:.1f} ppt, '
               f'T14 {24*T14:.1f} h, ingress {24*tin:.1f} h; pixels: scaled out-of-eclipse image {1e3*sc:.1f} ppt (unexplained '
               f'{100*chi:.0f}% of the depth map), depth-map centroid {np.hypot(dcx, dcy):.1f}" from the star')
df = pd.DataFrame(res)
for k, g_ in df.groupby('kind'):
    if len(g_) > 1:
        g_ = g_.sort_values('t0'); n = np.round((g_.t0.iloc[-1] - g_.t0.iloc[0])/P)
        Pk = (g_.t0.iloc[-1] - g_.t0.iloc[0])/n; ePk = np.hypot(g_.t0_err.iloc[-1], g_.t0_err.iloc[0])/n
        P_(f'{k}: {int(n)} cycle(s) between events, {Pk:.3f} +- {ePk:.3f} d ({(Pk - P)/np.hypot(ePk, r.period_error):+.1f} sigma from Gaia)')
if set(df.kind) == {'A', 'B'}:
    ta = df[df.kind == 'A'].t0.values; tb = df[df.kind == 'B'].t0.values
    sep = [((b - a) % P) for a in ta for b in tb]
    P_(f'B - A (mod P): ' + ', '.join(f'{x:.3f}' for x in sep) + f' d, against {(cen["B"] - cen["A"]) % P:.3f} from Gaia (P/2 = {P/2:.3f})')
open(HERE + 'tic1535458-ffi-output.txt', 'w').write('\n'.join(OUT) + '\n')
