"""Q080 (TIC 99243741): eclipses at both of Gaia's conjunctions in the 2026 full-frame images.

Light: FFI-cube aperture photometry with the cube's systematics regressed out (ffi_decorrelated.py: five principal
components of the cutout's pixels 5 px or more from the star, fitted jointly with a quadratic and harmonics 1-2 of
Gaia's period), with every eclipse masked (+-1.5 d of its centre) in that fit. Each event: a symmetric trapezoid on a
linear baseline over +-3 d. Pixels: per event, each pixel's 30-min light (background-subtracted) is fitted over +-(T14/2 + 2 d) with a quadratic, the
same five components and a box over the flat bottom; the depth map is compared with a scaled out-of-eclipse image over the
9 x 9 core and its flux-weighted centroid with the out-of-eclipse one (21"/px), as tic1535458_ffi.py does.
Ephemeris: the 2026 times of each kind, joined to the period-free review's sector 7 and 34
trough centres (1501.440, 2235.630; adjudication/Q080.md, approximate, given 0.05 d here).

Run from the repository root: python3 reviews/duet-findings/yield/q080_ffi.py
Needs numpy, scipy, pandas, astropy, tess-point; network (FFI cube byte ranges). Writes q080-ffi-output.txt."""
import importlib.util, sys
import numpy as np, pandas as pd
from scipy.optimize import least_squares
from tess_stars2px import tess_stars2px_function_entry as s2p
HERE = 'reviews/duet-findings/yield/'
spec = importlib.util.spec_from_file_location('fd', HERE + 'ffi_decorrelated.py')
fd = importlib.util.module_from_spec(spec); a_ = sys.argv; sys.argv = a_[:1]; spec.loader.exec_module(fd); sys.argv = a_
TIC = 99243741
OUT = []
def P_(s): print(s, flush=True); OUT.append(s)
EV = [4304.75, 4321.35, 4338.05, 4354.75]      # dips read by eye in ffi-decorrelated light, refitted below


def trap(x, tc, d, T14, Ti):
    a = np.abs(x - tc); f = np.zeros_like(x); f[a <= T14/2 - Ti] = d
    g = (a > T14/2 - Ti) & (a < T14/2); f[g] = d*(T14/2 - a[g])/Ti
    return -f


def pixels(tic, s, cam, ccd, col, row, tb, pcs, t0, T14, tin):
    d = fd.TC.cached_cutout(s, cam, ccd, int(round(row)) - 8, int(round(col)) - 8, 15, f'tic{tic}')
    f = d['flux']; yc, xc = 7 + (row - round(row)), 7 + (col - round(col))
    yy, xx = np.mgrid[:15, :15]; bk = np.hypot(yy - yc, xx - xc) >= 5
    t = (d['TSTART'] + d['TSTOP'])/2; q = d.get('DQUALITY', d.get('QUALITY'))
    ok = (q == 0) & np.all(np.isfinite(f.reshape(225, -1)), axis=0)
    im = f[:, :, ok] - np.nanmedian(f[bk][:, ok], axis=0); t = t[ok]
    b = np.floor((t - t[0])/(30/1440)).astype(int); nb = np.bincount(b); k = nb > 0
    tbin = np.bincount(b, t)[k]/nb[k]
    cube = np.array([np.bincount(b, x)[k]/nb[k] for x in im.reshape(225, -1)])          # 225 x nbins
    keep = np.isin(np.round(tbin, 5), np.round(tb, 5)); cube, tbin = cube[:, keep], tbin[keep]
    P_ = pcs[:, np.isin(np.round(tb, 5), np.round(tbin, 5))]
    flat = max(T14/2 - tin, 0.1); w = np.abs(tbin - t0) < T14/2 + 2; tp = tbin[w] - t0
    core = np.abs(tp) < flat; use = core | (np.abs(tp) > T14/2 + 0.05)
    A = np.vstack([np.ones(use.sum()), tp[use], tp[use]**2, core[use].astype(float)] + list(P_[:, w][:, use])).T
    cf = np.linalg.lstsq(A, cube[:, w][:, use].T, rcond=None)[0]; dm = -cf[3].reshape(15, 15)
    oot = np.median(cube[:, w][:, np.abs(tp) > T14/2 + 0.05], axis=1).reshape(15, 15)
    sl = slice(3, 12); a, bb = oot[sl, sl].ravel(), dm[sl, sl].ravel()
    sc = np.dot(a, bb)/np.dot(a, a); chi = np.sum((bb - sc*a)**2)/np.sum(bb**2)
    sl7 = slice(4, 11); Y7, X7 = np.mgrid[4:11, 4:11]
    pos = np.clip(dm[sl7, sl7], 0, None); oo = np.clip(oot[sl7, sl7], 0, None)
    dcx = 21*((pos*X7).sum()/pos.sum() - (oo*X7).sum()/oo.sum()); dcy = 21*((pos*Y7).sum()/pos.sum() - (oo*Y7).sum()/oo.sum())
    return f'pixels: scaled out-of-eclipse image {1e3*sc:.1f} ppt ({100*chi:.0f}% of the depth map unexplained), depth-map centroid {np.hypot(dcx, dcy):.1f}" from the star'


def main():
    g = pd.read_csv(fd.slt.ROWS).set_index('tic'); r = g.loc[TIC]; P = r.period
    P_(f'Gaia DR3 SB1: P {P:.4f} +- {r.period_error:.4f} d, e {r.eccentricity:.3f}, significance {r.significance:.0f}')
    o = s2p(TIC, r.ra, r.dec); fits_ = []
    for s, cam, ccd, col, row in zip(o[3], o[4], o[5], o[6], o[7]):
        if not 98 < s <= 110: continue
        z = fd.lc(TIC, int(s), int(cam), int(ccd), float(col), float(row), None)
        if z is None: continue
        t, y, pcs = z; ph = 2*np.pi*t/P
        m = np.ones(len(t), bool)
        for c in EV: m &= np.abs(t - c) > 1.5
        H = np.vstack([np.ones_like(t), t - t.mean(), (t - t.mean())**2] + [f(j*ph) for j in (1, 2) for f in (np.cos, np.sin)] + list(pcs)).T
        cf, *_ = np.linalg.lstsq(H[m], y[m], rcond=None); R = y - H @ cf
        P_(f'sector {s}: out-of-eclipse rms {1e3*np.std(R[m]):.2f} ppt per 30 min')
        for c in EV:
            k = np.abs(t - c) < 3
            if k.sum() < 100 or not (t[k].min() < c - 1 and t[k].max() > c + 1): continue
            tt, yy = t[k], R[k]
            fun = lambda p: trap(tt, *p[:4]) + p[4] + p[5]*(tt - c) - yy
            sol = least_squares(fun, [c, 0.006, 1.5, 0.15, 0, 0], bounds=([c - 1, 0, 0.5, 0.02, -.01, -.01], [c + 1, .05, 3, 0.7, .01, .01]))
            s2 = np.sum(sol.fun**2)/(len(tt) - 6); C = np.linalg.pinv(sol.jac.T @ sol.jac)*s2; e = np.sqrt(np.diag(C))
            fits_.append((s, sol.x[0], e[0], sol.x[1], sol.x[2], sol.x[3]))
            pix = pixels(TIC, int(s), int(cam), int(ccd), float(col), float(row), t, pcs, sol.x[0], sol.x[2], sol.x[3])
            P_(f'  event at {sol.x[0]:.3f} +- {e[0]:.3f}: depth {1e3*sol.x[1]:.2f} +- {1e3*e[1]:.2f} ppt, T14 {24*sol.x[2]:.1f} h, ingress {24*sol.x[3]:.1f} h; {pix}')
    T = np.array([f[1] for f in fits_]); E = np.array([f[2] for f in fits_]); dep = np.array([f[3] for f in fits_])
    t0 = T[0]; n = np.round((T - t0)/(P/2)).astype(int)
    P_(f'half-period counts from the first: {list(n)}')
    kind = n % 2
    for kk in (0, 1):
        sel = kind == kk
        P_(f'kind {"B" if kk == 0 else "A"} (2026): times {" ".join(f"{x:.3f}" for x in T[sel])}, depths {" ".join(f"{1e3*x:.1f}" for x in dep[sel])} ppt')
    # joint ephemeris: same period, kind offset free, with the review's sector 7 and 34 troughs as kind?
    best = None
    for lab, extra in (('troughs as B', 0), ('troughs as A', 1)):
        TT = np.r_[T, 1501.440, 2235.630]; EE = np.r_[E, 0.05, 0.05]; KK = np.r_[kind, extra, extra]
        NN = np.round((TT - t0 - KK*P/2)/P)
        A = np.vstack([np.ones_like(TT), NN, KK]).T/EE[:, None]; b = TT/EE
        x, *_ = np.linalg.lstsq(A, b, rcond=None); res = b - A @ x; chi2 = res @ res
        C = np.linalg.inv(A.T @ A)*max(1, chi2/(len(TT) - 3))
        P_(f'{lab}: P {x[1]:.5f} +- {np.sqrt(C[1,1]):.5f} d, A follows B by {x[2]:.4f} +- {np.sqrt(C[2,2]):.4f} d (phase {x[2]/x[1]:.4f}), '
           f'chi2 {chi2:.1f} for {len(TT) - 3} dof; residuals (d) {" ".join(f"{z:+.3f}" for z in res*EE)}; sector 7 to the first 2026 event {int(-NN.min())} cycles')
    import datetime
    TT = np.r_[T, 1501.440, 2235.630]; EE = np.r_[E, 0.05, 0.05]; KK = np.r_[kind, 0, 0]; NN = np.round((TT - t0 - KK*P/2)/P)
    A = np.vstack([np.ones_like(TT), NN, KK]).T/EE[:, None]; x, *_ = np.linalg.lstsq(A, TT/EE, rcond=None)
    for k in range(1, 5):
        for lab, o in (('deeper (B)', 0), ('shallower (A)', x[2])):
            tt = x[0] + o + k*x[1]
            if tt > 4380: P_(f'next {lab}: BTJD {tt:.3f} = {(datetime.datetime(2000, 1, 1, 12) + datetime.timedelta(days=tt + 2457000 - 2451545.0)).strftime("%Y-%m-%d %H:%M")} UTC')
    P_(f'2026 alone: B pair {T[kind == 0][1] - T[kind == 0][0]:.3f} d, A pair {T[kind == 1][1] - T[kind == 1][0]:.3f} d apart; Gaia {P:.4f}')
    open(HERE + 'q080-ffi-output.txt', 'w').write('\n'.join(OUT) + '\n')


if __name__ == '__main__':
    main()
