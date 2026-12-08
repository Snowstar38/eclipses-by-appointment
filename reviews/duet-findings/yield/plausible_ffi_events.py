"""Two period-free leads whose 2026 full-frame eclipses (plausible_ffi_2026.py) fix their clocks: T097 (TIC 29510249) and
T093 (TIC 411613581), and Q051 (TIC 373314632).

Each 2026 event is fitted with a trapezoid on a quadratic baseline (FFI-cube aperture photometry as in plausible_ffi_2026.py,
30-min bins, +-4 d), and the same pixel test as tic1535458_ffi.py (depth map over the flat bottom fitted as a scaled
out-of-eclipse image; depth-map centroid against the star's). The earlier event times are the period-free review's own
fitted centres (its REPORT.md tables, quoted): T097 sectors 9, 35 (deep) and 89 (shallow, partly gapped); T093 sectors 37
and 64 (deep, flat) and 38 (shallow); Q051 the middle of its sector-98 trough's core (4028.67-4029.63, so +-0.1 d). The cycle counts between them are those that Gaia's period allows; the period is then
the least-squares line through the deep events, and the shallow event's phase is reported.

Run from the repository root: python3 reviews/duet-findings/yield/plausible_ffi_events.py
Needs numpy, scipy, pandas, astropy, tess-point; network (FFI cube byte ranges). Writes plausible-ffi-events-output.txt."""
import os, sys, warnings
import numpy as np, pandas as pd
from scipy.optimize import least_squares
from tess_stars2px import tess_stars2px_function_entry as s2p
warnings.filterwarnings('ignore')
HERE = 'reviews/duet-findings/yield/'
sys.path.insert(0, os.path.join(HERE, '..', 'novelty')); import tess_cube as TC
OUT = []
def P_(s): print(s, flush=True); OUT.append(s)
ROWS = 'reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv'
LEADS = {  # sample id: tic, 2026 events (sector, guess), review's deep events, review's shallow events
    'T097': (29510249, [(110, 4364.0)], [1559.4177, 2275.4556], [3737.7306]),
    'T093': (411613581, [(101, 4113.4)], [2312.9773, 3044.2421], [2341.1071]),
    'Q051': (373314632, [(110, 4363.1)], [4029.15], []),   # S98 trough: middle of the review's 4028.67-4029.63 core
}


def trap(p, t):
    t0, dep, T14, tin = p; x = np.abs(t - t0); tin = min(tin, T14/2)
    return -dep*np.clip((T14/2 - x)/tin, 0, 1)


def t_of_nu(r, nu):
    e = r.eccentricity; E = 2*np.arctan(np.sqrt((1 - e)/(1 + e))*np.tan(nu/2))
    return r.t_periastron + 389.0 + (E - e*np.sin(E))/(2*np.pi)*r.period


g = pd.read_csv(ROWS).set_index('tic')
for sid, (tic, ev26, deep, shallow) in LEADS.items():
    r = g.loc[tic]; r = r.iloc[0] if isinstance(r, pd.DataFrame) else r
    P = r.period; w = np.radians(r.arg_periastron)
    cen = {'A': t_of_nu(r, np.pi/2 - w), 'B': t_of_nu(r, 3*np.pi/2 - w)}
    P_(f'{sid} TIC {tic}: Gaia P {P:.4f} +- {r.period_error:.4f} d, e {r.eccentricity:.3f}, significance {r.significance:.0f}')
    o = s2p(tic, r.ra, r.dec); pos = {int(s): (int(c), int(k), float(cl), float(rw)) for s, c, k, cl, rw in zip(o[3], o[4], o[5], o[6], o[7])}
    new = []
    for s, guess in ev26:
        cam, ccd, col, row = pos[s]
        d = TC.cached_cutout(s, cam, ccd, int(round(row)) - 8, int(round(col)) - 8, 15, f'tic{tic}')
        f = d['flux']; yc, xc = 7 + (row - round(row)), 7 + (col - round(col))
        yy, xx = np.mgrid[:15, :15]; rr = np.hypot(yy - yc, xx - xc); ap = rr <= 1.6; bk = rr >= 5
        bkg = np.nanmedian(f[bk], axis=0); fl = np.nansum(f[ap] - bkg[None], axis=0)
        t = (d['TSTART'] + d['TSTOP'])/2; q = d['DQUALITY'] if 'DQUALITY' in d else d['QUALITY']
        ok = (q == 0) & np.isfinite(fl) & (fl > 0); t, fl, im = t[ok], fl[ok], (f - bkg[None, None])[:, :, ok]
        y = fl/np.median(fl) - 1
        m = np.abs(t - guess) < 4; tt, yy_ = t[m], y[m]
        def resid(p): x = tt - p[0]; return yy_ - trap(p[:4], tt) - (p[4] + p[5]*x + p[6]*x*x)
        best = None
        for dt in (-0.5, 0, 0.5):
            for T14 in (1.0, 1.5, 2.2):
                z = least_squares(resid, [guess + dt, 0.1, T14, 0.2, 0, 0, 0], bounds=([guess - 2, 0, 0.2, 0.02, -1, -1, -1], [guess + 2, 0.8, 4, 1.5, 1, 1, 1]))
                if best is None or z.cost < best.cost: best = z
        s2 = 2*best.cost/(len(tt) - 7); er = np.sqrt(np.diag(np.linalg.pinv(best.jac.T @ best.jac)*s2))
        t0, dep, T14, tin = best.x[:4]
        # timing error from the residual scatter is optimistic for red noise: also refit on each half of the baseline window
        alt = []
        for lo_, hi_ in ((-4, 2.5), (-2.5, 4), (-3, 3)):
            mm = (t - guess > lo_) & (t - guess < hi_); t2, y2 = t[mm], y[mm]
            def r2(p): x = t2 - p[0]; return y2 - trap(p[:4], t2) - (p[4] + p[5]*x + p[6]*x*x)
            alt.append(least_squares(r2, best.x, bounds=([guess - 2, 0, 0.2, 0.02, -1, -1, -1], [guess + 2, 0.8, 4, 1.5, 1, 1, 1])).x[0])
        terr = max(er[0], 0.5*(max(alt) - min(alt)), 0.01)
        flat = max(T14/2 - tin, 0.1); mp = np.abs(t - t0) < T14/2 + 2; tp = t[mp] - t0
        core = np.abs(tp) < flat; use = core | (np.abs(tp) > T14/2 + 0.05)
        A = np.vstack([np.ones(use.sum()), tp[use], tp[use]**2, core[use].astype(float)]).T
        Y = im[:, :, mp][:, :, use].reshape(225, -1).T
        dm = -np.linalg.lstsq(A, Y, rcond=None)[0][3].reshape(15, 15)
        oot = np.nanmedian(im[:, :, mp][:, :, np.abs(tp) > T14/2 + 0.05], axis=2)
        sl = slice(3, 12); a, b = oot[sl, sl].ravel(), dm[sl, sl].ravel(); sc = np.dot(a, b)/np.dot(a, a)
        chi = np.sum((b - sc*a)**2)/np.sum(b**2)
        sl7 = slice(4, 11); Y7, X7 = np.mgrid[4:11, 4:11]; pp = np.clip(dm[sl7, sl7], 0, None); oo = np.clip(oot[sl7, sl7], 0, None)
        dc = 21*np.hypot((pp*X7).sum()/pp.sum() - (oo*X7).sum()/oo.sum(), (pp*Y7).sum()/pp.sum() - (oo*Y7).sum()/oo.sum())
        near = min(cen.items(), key=lambda kv: abs(((t0 - kv[1])/P + 0.5) % 1 - 0.5))
        off = (((t0 - near[1])/P + 0.5) % 1 - 0.5)*P
        P_(f'  s{s}: centre BTJD {t0:.3f} +- {terr:.3f}, depth {1e3*dep:.1f} ppt, T14 {24*T14:.1f} h, ingress {24*tin:.1f} h; '
           f'{off:+.2f} d from Gaia\'s conjunction {near[0]}; pixels: scaled out-of-eclipse image {1e3*sc:.1f} ppt '
           f'(unexplained {100*chi:.0f}%), depth-map centroid {dc:.1f}" from the star')
        new.append((t0, terr))
    # cycle counts: Gaia's period from the first deep event
    T = np.array(deep + [x[0] for x in new])
    sig = np.array([0.02 if sid != 'Q051' else 0.1]*len(deep) + [x[1] for x in new])
    n = np.round((T - T[0])/P); E = n
    span = []
    for i in range(1, len(T)):
        alts = [k for k in (n[i] - 1, n[i], n[i] + 1)]
        span.append(' / '.join(f'{int(k)}: {(T[i] - T[0])/k:.4f} d ({((T[i] - T[0])/k - P)/r.period_error:+.0f} sigma)' for k in alts if k > 0))
    P_('  cycles from the first deep event (count: period, against Gaia): ' + '; '.join(span))
    A_ = np.vstack([np.ones_like(E), E]).T; W = 1/sig**2
    c = np.linalg.solve(A_.T @ (A_*W[:, None]), A_.T @ (W*T)); cov = np.linalg.inv(A_.T @ (A_*W[:, None]))
    res = T - A_ @ c
    P_(f'  deep-event ephemeris: T = BTJD {c[0]:.4f} + {c[1]:.5f} +- {np.sqrt(cov[1, 1]):.5f} E ({(c[1] - P)/np.hypot(np.sqrt(cov[1, 1]), r.period_error):+.1f} sigma from Gaia); '
       f'residuals ' + ' '.join(f'{x:+.3f}' for x in res) + ' d')
    for ts in shallow:
        ph = ((ts - c[0])/c[1]) % 1
        P_(f'  shallow event {ts:.3f}: phase {ph:.4f} on that ephemeris; Gaia conjunction separation (B - A) / P = {((cen["B"] - cen["A"]) % P)/P:.4f}')
    nxt = c[0] + c[1]*np.ceil((4383 - c[0])/c[1])
    P_(f'  next deep eclipse BTJD {nxt:.2f}')
open(HERE + 'plausible-ffi-events-output.txt', 'w').write('\n'.join(OUT) + '\n')
