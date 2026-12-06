"""TIC 220635855's occultation in TESS sector 110 (2026-11-10, no QLP light curve yet), against the eclipse model.
Aperture photometry on a 15 x 15 cutout read by byte range from the s0110 camera 4 CCD 3 FFI cube (as
tic220635855_2026.py: novelty/tess_cube.py, the aperture rule of novelty/toi2008_ffi.py; 200-s cadences with DQUALITY 0,
binned to 30 min). The occultation's shape is the posterior median of tic220635855_model.py (total, uniform disc,
ephemeris T_B = BTJD 1579.76108 + 55.5034236 E, E = 50); the fit frees the centre, the depth and a duration scale.
Baselines: polynomials of order 1-4 over +-2.5 to 3.5 d, and a Gaussian process (celerite2 SHO, Q = 1/sqrt 2) whose
hyperparameters are fitted on the data more than 1.8 d from the prediction and then held. Errors on the GP fit are
profile-likelihood intervals (delta lnL = 0.5).
Run from the repository root: python3 reviews/duet-findings/yield/tic220635855_s110.py
Needs numpy, pandas, scipy, batman, celerite2. Writes tic220635855-s110-output.txt here."""
import sys, os, numpy as np, pandas as pd, batman, celerite2
from celerite2 import terms
from scipy.optimize import least_squares, minimize
sys.path.insert(0, 'reviews/duet-findings/novelty')
import tess_cube as C
from toi2008_ffi import phot
HERE = 'reviews/duet-findings/yield'; OUT = []
def pr(*a): s = ' '.join(str(x) for x in a); print(s); OUT.append(s)
ch = pd.read_csv(os.path.join(HERE, 'tic220635855-model-chain.csv')); m = ch.median()
d = C.cached_cutout(110, 4, 3, 516 - 8, 154 - 8, 15, 'tic220635855')
t, y, nap, pk = phot(d)
pr(f's110 camera 4 CCD 3 (col 154, row 516): {len(t)} cadences, BTJD {t.min():.2f}-{t.max():.2f}, aperture {nap} px, peak at {pk}')
b = np.floor((t - t[0])/(30/1440)).astype(int); nb = np.bincount(b); ok = nb > 0
t, y = np.bincount(b, t)[ok]/nb[ok], np.bincount(b, y)[ok]/nb[ok]
tB = ch.T0 + 50*ch.P; tp = np.median(tB)
pr(f'predicted occultation centre {tp:.4f} +- {np.std(tB)*1440:.0f} min BTJD; model depth {m.L2/(1 + m.L2)*1e3:.2f} ppt, duration 70.07 h')
def occ(tt, tc, s):
    p = batman.TransitParams(); p.t0 = tc - m.P/2; p.per = m.P; p.rp = m.k; p.a = m.aR/s; p.inc = np.degrees(np.arccos(m.b/m.aR))
    p.ecc = 0.; p.w = 90.; p.u = []; p.limb_dark = 'uniform'; p.fp = 1.0; p.t_secondary = tc
    f = batman.TransitModel(p, tt, transittype='secondary', supersample_factor=5, exp_time=1/48.).light_curve(p)
    return (f - f.max())/(f.max() - f.min())
pr('\npolynomial baselines: window, order: centre - prediction (min), depth (ppt), duration (h), rms (ppt)')
for W in (2.5, 3.0, 3.5):
    sel = np.abs(t - tp) < W; tt, yy = t[sel], y[sel]
    for order in (1, 2, 3, 4):
        def res(q):
            sh = occ(tt, q[0], q[2]); x = tt - tt.mean(); A = np.vstack([x**k for k in range(order + 1)]).T
            r0 = yy - q[1]*sh; c, *_ = np.linalg.lstsq(A, r0, rcond=None); return r0 - A@c
        best = min((least_squares(res, [tp + dt, 0.0158, 1.0], x_scale=[0.01, 0.001, 0.01]) for dt in np.arange(-0.15, 0.16, 0.05)), key=lambda r: r.cost)
        J = best.jac; cov = np.linalg.inv(J.T@J)*np.sum(best.fun**2)/(len(tt) - 3 - order - 1); e = np.sqrt(np.diag(cov))
        pr(f'  +-{W} d, order {order}: {(best.x[0] - tp)*1440:+6.1f} +- {e[0]*1440:4.1f}, {best.x[1]*1e3:5.2f} +- {e[1]*1e3:.2f}, '
           f'{70.07/best.x[2]:.2f} +- {70.07*e[2]/best.x[2]**2:.2f}, {np.std(best.fun)*1e3:.2f}')
out = np.abs(t - tp) > 1.8
def nllh(h, tt, rr):
    gp = celerite2.GaussianProcess(terms.SHOTerm(S0=np.exp(h[0]), w0=np.exp(h[1]), Q=1/np.sqrt(2)), mean=0.); gp.compute(tt, diag=np.exp(2*h[2]))
    return -gp.log_likelihood(rr)
H = min((minimize(nllh, [np.log(1e-8), lw, np.log(1e-3)], args=(t[out], y[out] - np.mean(y[out])), method='Nelder-Mead', options=dict(maxiter=4000))
         for lw in (0., 1., 2., 3.)), key=lambda r: r.fun)
lS, lw, lj = H.x
pr(f'\nGP baseline, hyperparameters from the data more than 1.8 d away: timescale {2*np.pi/np.exp(lw):.2f} d, amplitude {np.sqrt(np.exp(lS + lw))*1e3:.1f} ppt, white {np.exp(lj)*1e3:.2f} ppt')
gp = celerite2.GaussianProcess(terms.SHOTerm(S0=np.exp(lS), w0=np.exp(lw), Q=1/np.sqrt(2)), mean=0.); gp.compute(t, diag=np.exp(2*lj))
def nll(q): return -gp.log_likelihood(y - q[3] - q[1]*occ(t, q[0], q[2]))
q = min((minimize(nll, [tp + dt, 0.0158, 1.0, 0.], method='Nelder-Mead', options=dict(maxiter=4000, xatol=1e-7, fatol=1e-5)) for dt in np.arange(-0.1, 0.11, 0.02)),
        key=lambda r: r.fun).x
def prof(i, grid):
    o = np.array([minimize(lambda qq: nll(np.insert(qq, i, v)), np.delete(q, i), method='Nelder-Mead', options=dict(maxiter=3000)).fun for v in grid])
    g = grid[o <= o.min() + 0.5]; return g.min(), g.max()
lo, hi = prof(0, q[0] + np.linspace(-0.04, 0.04, 17)); slo, shi = prof(2, q[2] + np.linspace(-0.03, 0.03, 13)); dlo, dhi = prof(1, q[1] + np.linspace(-0.004, 0.004, 17))
pr(f'  whole sector: centre {(q[0] - tp)*1440:+.0f} min [{(lo - tp)*1440:+.0f}, {(hi - tp)*1440:+.0f}], depth {q[1]*1e3:.2f} ppt [{dlo*1e3:.2f}, {dhi*1e3:.2f}], '
   f'duration {70.07/q[2]:.2f} h [{70.07/shi:.2f}, {70.07/slo:.2f}]')
open(os.path.join(HERE, 'tic220635855-s110-output.txt'), 'w').write('\n'.join(OUT) + '\n')
