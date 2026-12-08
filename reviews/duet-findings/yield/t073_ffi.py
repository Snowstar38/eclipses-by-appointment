"""T073 (TIC 102069549; catalogued eclipsing binary, Gaia DR3 4933562966514402176, SB2, P = 24.60049 +- 0.00075 d,
e = 0.1896 +- 0.0020, omega = 291.43 +- 0.82 deg, significance 286): does its eclipse geometry match Gaia's eccentric orbit,
given that its eclipse period (24.592168 d, the period-free review) is 11 sigma shorter than Gaia's?

The 2026 full-frame images (sectors 104-106; FFI-cube aperture photometry as in plausible_ffi_2026.py, 30-min bins) hold
three eclipses of each kind. Each is fitted with a trapezoid on a quadratic baseline over +-2 d. The spacing from each
eclipse to the next of the other kind is compared with the spacing Gaia's e and omega give between its conjunctions
(conj_check.py's convention; error from e and omega by Monte Carlo, uncorrelated), and both kinds' offsets from Gaia's
predicted conjunctions are listed.

Run from the repository root: python3 reviews/duet-findings/yield/t073_ffi.py
Needs numpy, scipy, pandas, astropy, tess-point; network (FFI cube byte ranges). Writes t073-ffi-output.txt."""
import os, sys, warnings
import numpy as np, pandas as pd
from scipy.optimize import least_squares
from tess_stars2px import tess_stars2px_function_entry as s2p
warnings.filterwarnings('ignore')
HERE = 'reviews/duet-findings/yield/'
sys.path.insert(0, os.path.join(HERE, '..', 'novelty')); import tess_cube as TC
OUT = []
def P_(s): print(s, flush=True); OUT.append(s)
TIC = 102069549
r = pd.read_csv('reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv').set_index('tic').loc[TIC]
r = r.iloc[0] if isinstance(r, pd.DataFrame) else r
P, e, w = r.period, r.eccentricity, np.radians(r.arg_periastron)
def tnu(nu, e, P, Tp):
    E = 2*np.arctan2(np.sqrt(1 - e)*np.sin(nu/2), np.sqrt(1 + e)*np.cos(nu/2)); return Tp + (E - e*np.sin(E))/(2*np.pi)*P
Tp = r.t_periastron + 389.0
cA, cB = tnu(np.pi/2 - w, e, P, Tp), tnu(3*np.pi/2 - w, e, P, Tp)
sepBA = (cB - cA) % P
rng = np.random.default_rng(3); ee = rng.normal(e, r.eccentricity_error, 20000); ww = np.radians(rng.normal(r.arg_periastron, r.arg_periastron_error, 20000))
mc = (tnu(3*np.pi/2 - ww, ee, P, 0) - tnu(np.pi/2 - ww, ee, P, 0)) % P
P_(f'T073 TIC {TIC}: Gaia SB2 P {P:.5f}, e {e:.4f}, omega {r.arg_periastron:.2f}; Gaia B - A {sepBA:.3f} +- {mc.std():.3f} d, A - B {P - sepBA:.3f} d')
o = s2p(TIC, r.ra, r.dec); ev = []
def trap(p, t):
    t0, dep, T14, tin = p; x = np.abs(t - t0); tin = min(tin, T14/2); return -dep*np.clip((T14/2 - x)/tin, 0, 1)
for s, cam, ccd, col, row in zip(o[3], o[4], o[5], o[6], o[7]):
    if not 103 < s <= 106: continue
    d = TC.cached_cutout(int(s), int(cam), int(ccd), int(round(row)) - 8, int(round(col)) - 8, 15, f'tic{TIC}')
    f = d['flux']; yc, xc = 7 + (row - round(row)), 7 + (col - round(col))
    yy, xx = np.mgrid[:15, :15]; rr = np.hypot(yy - yc, xx - xc); ap = rr <= 1.6; bk = rr >= 5
    bkg = np.nanmedian(f[bk], axis=0); fl = np.nansum(f[ap] - bkg[None], axis=0)
    t = (d['TSTART'] + d['TSTOP'])/2; q = d['DQUALITY'] if 'DQUALITY' in d else d['QUALITY']
    ok = (q == 0) & np.isfinite(fl) & (fl > 0); t, y = t[ok], fl[ok]/np.median(fl[ok]) - 1
    for kind, c0 in (('A', cA), ('B', cB)):
        for n in range(int((t.min() - c0)//P) - 1, int((t.max() - c0)//P) + 2):
            c = c0 + n*P - 1.25                          # the eclipses run about 1.25 d before Gaia's conjunctions
            m = np.abs(t - c) < 2
            if m.sum() < 150 or (np.abs(t - c) < 0.3).sum() < 15: continue
            tt, yy_ = t[m], y[m]
            def res(p): x = tt - p[0]; return yy_ - trap(p[:4], tt) - (p[4] + p[5]*x + p[6]*x*x)
            best = min((least_squares(res, [c + dt, 0.2, 0.5, 0.15, 0, 0, 0], bounds=([c - 1, 0, 0.1, 0.01, -1, -1, -1], [c + 1, 0.9, 1.5, 0.75, 1, 1, 1]))
                        for dt in (-0.3, 0, 0.3)), key=lambda z: z.cost)
            s2 = 2*best.cost/(len(tt) - 7); er = np.sqrt(np.diag(np.linalg.pinv(best.jac.T @ best.jac)*s2))
            ev.append((best.x[0], max(er[0], 0.002), kind, int(s), 1e3*best.x[1], 24*best.x[2]))
            P_(f'  s{s} {kind}: BTJD {best.x[0]:.4f} +- {max(er[0], 0.002):.4f}, depth {1e3*best.x[1]:.0f} ppt, T14 {24*best.x[2]:.1f} h; '
               f'{best.x[0] - (c + 1.25):+.3f} d from Gaia\'s conjunction {kind}')
ev.sort()
for a, b in zip(ev[:-1], ev[1:]):
    if a[2] != b[2]:
        gap = b[0] - a[0]; exp = sepBA if (a[2], b[2]) == ('A', 'B') else P - sepBA
        P_(f'  {a[2]} s{a[3]} -> {b[2]} s{b[3]}: {gap:.3f} +- {np.hypot(a[1], b[1]):.3f} d against Gaia {exp:.3f} +- {mc.std():.3f} '
           f'({(gap - exp)/np.hypot(mc.std(), np.hypot(a[1], b[1])):+.1f} sigma)')
for k in ('A', 'B'):
    ts = np.array([x[0] for x in ev if x[2] == k])
    if len(ts) > 1:
        n = np.round((ts - ts[0])/P); c = np.polyfit(n, ts, 1)
        P_(f'  {k}: period over {int(n[-1])} cycles {c[0]:.4f} d')
open(HERE + 't073-ffi-output.txt', 'w').write('\n'.join(OUT) + '\n')
