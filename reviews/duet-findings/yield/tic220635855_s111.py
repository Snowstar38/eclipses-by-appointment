"""TIC 220635855's transit in TESS sector 111 (conjunction A, 2026-12-08), against the eclipse model's ephemeris.
Aperture photometry on a 15 x 15 cutout read by byte range from the s0111 camera 4 CCD 2 FFI cube (column 849, row 1238
from tess-point at the position its sector-110 pixel gives), the aperture rule of novelty/toi2008_ffi.py, 200-s cadences
with DQUALITY 0, binned to 30 min. The cube's frames end at BTJD 4383.75, about a day after the predicted centre, so
they hold the ingress and the floor but not the egress. Shape: the posterior median of tic220635855_model.py (batman,
quadratic limb darkening, diluted by the companion's light), ephemeris T_B = BTJD 1579.76108 + 55.5034236 E with the
transit at E = 50.5; the fit frees the centre and a depth scale. Baselines: polynomials of order 1-3 over the frames
within 2.5-3.5 d of the prediction, and a Gaussian process (celerite2 SHO, Q = 1/sqrt 2) whose hyperparameters are fitted
on the frames more than 1.8 d before the prediction and then held; profile-likelihood intervals (delta lnL = 0.5).
Run from the repository root: python3 reviews/duet-findings/yield/tic220635855_s111.py
Needs numpy, pandas, scipy, batman, celerite2, astropy. Writes tic220635855-s111-output.txt here."""
import sys, os, numpy as np, pandas as pd, batman, celerite2
from celerite2 import terms
from scipy.optimize import least_squares, minimize
sys.path.insert(0, 'reviews/duet-findings/novelty')
import tess_cube as C
from toi2008_ffi import phot
HERE = 'reviews/duet-findings/yield'; OUT = []
def pr(*a): s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)
ch = pd.read_csv(os.path.join(HERE, 'tic220635855-model-chain.csv')); m = ch.median()
d = C.cached_cutout(111, 4, 2, 1238 - 8, 849 - 8, 15, 'tic220635855')
t, y, nap, pk = phot(d)
pr(f's111 camera 4 CCD 2 (col 849, row 1238): {len(t)} cadences, BTJD {t.min():.2f}-{t.max():.2f}, aperture {nap} px, peak at {tuple(int(v) for v in pk)}')
b = np.floor((t - t[0])/(30/1440)).astype(int); nb = np.bincount(b); ok = nb > 0
t, y = np.bincount(b, t)[ok]/nb[ok], np.bincount(b, y)[ok]/nb[ok]
tA = ch.T0 + 50.5*ch.P; tp = np.median(tA)
def shape(tt, tc):
    p = batman.TransitParams(); p.t0 = tc; p.per = m.P; p.rp = m.k; p.a = m.aR; p.inc = np.degrees(np.arccos(m.b/m.aR))
    p.ecc = 0.; p.w = 90.; p.u = [m.u1, m.u2]; p.limb_dark = 'quadratic'
    f = batman.TransitModel(p, tt, supersample_factor=5, exp_time=1/48.).light_curve(p)
    return (f - 1)/(1 + m.L2)
fine = np.linspace(tp - 2, tp + 2, 4001); s0 = shape(fine, tp); inn = fine[s0 < 0]
pr(f'predicted transit centre {tp:.4f} +- {np.std(tA)*1440:.0f} min BTJD; model depth {-s0.min()*1e3:.2f} ppt, first to last contact {inn.min():.3f}-{inn.max():.3f} '
   f'({(inn.max() - inn.min())*24:.1f} h); frames end {t.max():.3f}, {(t.max() - tp)*24:.1f} h after the predicted centre')
pr('\npolynomial baselines: frames from prediction - W to the end, order: centre - prediction (min), depth / model, rms (ppt)')
for W in (2.5, 3.0, 3.5):
    sel = t > tp - W; tt, yy = t[sel], y[sel]
    for order in (1, 2, 3):
        def res(q):
            sh = shape(tt, q[0]); x = tt - tt.mean(); A = np.vstack([x**k for k in range(order + 1)]).T
            r0 = yy - q[1]*sh; c, *_ = np.linalg.lstsq(A, r0, rcond=None); return r0 - A@c
        best = min((least_squares(res, [tp + dt, 1.0], x_scale=[0.01, 0.05]) for dt in np.arange(-0.15, 0.16, 0.05)), key=lambda r: r.cost)
        J = best.jac; cov = np.linalg.inv(J.T@J)*np.sum(best.fun**2)/(len(tt) - 2 - order - 1); e = np.sqrt(np.diag(cov))
        pr(f'  {W} d, order {order}: {(best.x[0] - tp)*1440:+6.1f} +- {e[0]*1440:5.1f}, {best.x[1]:.2f} +- {e[1]:.2f}, {np.std(best.fun)*1e3:.2f}')
out = t < tp - 1.8
def nllh(h, tt, rr):
    gp = celerite2.GaussianProcess(terms.SHOTerm(S0=np.exp(h[0]), w0=np.exp(h[1]), Q=1/np.sqrt(2)), mean=0.); gp.compute(tt, diag=np.exp(2*h[2]))
    return -gp.log_likelihood(rr)
H = min((minimize(nllh, [np.log(1e-8), lw, np.log(1e-3)], args=(t[out], y[out] - np.mean(y[out])), method='Nelder-Mead', options=dict(maxiter=4000))
         for lw in (0., 1., 2., 3.)), key=lambda r: r.fun)
lS, lw, lj = H.x
pr(f'\nGP baseline, hyperparameters from the frames more than 1.8 d before the prediction: timescale {2*np.pi/np.exp(lw):.2f} d, amplitude '
   f'{np.sqrt(np.exp(lS + lw))*1e3:.1f} ppt, white {np.exp(lj)*1e3:.2f} ppt')
gp = celerite2.GaussianProcess(terms.SHOTerm(S0=np.exp(lS), w0=np.exp(lw), Q=1/np.sqrt(2)), mean=0.); gp.compute(t, diag=np.exp(2*lj))
def nll(q): return -gp.log_likelihood(y - q[2] - q[1]*shape(t, q[0]))
q = min((minimize(nll, [tp + dt, 1.0, 0.], method='Nelder-Mead', options=dict(maxiter=4000, xatol=1e-7, fatol=1e-5)) for dt in np.arange(-0.1, 0.11, 0.02)),
        key=lambda r: r.fun).x
def prof(i, grid):
    o = np.array([minimize(lambda qq: nll(np.insert(qq, i, v)), np.delete(q, i), method='Nelder-Mead', options=dict(maxiter=3000)).fun for v in grid])
    g = grid[o <= o.min() + 0.5]; return g.min(), g.max(), o
lo, hi, o = prof(0, q[0] + np.linspace(-0.06, 0.06, 25)); dlo, dhi, _ = prof(1, q[1] + np.linspace(-0.4, 0.4, 17))
null = minimize(lambda z: -gp.log_likelihood(y - z[0]), [0.], method='Nelder-Mead').fun
pr(f'  whole sector: centre {(q[0] - tp)*1440:+.0f} min [{(lo - tp)*1440:+.0f}, {(hi - tp)*1440:+.0f}], depth / model {q[1]:.2f} [{dlo:.2f}, {dhi:.2f}]; '
   f'-2 delta lnL against no transit {2*(null - nll(q)):.1f}')
for k, dt in ((0, -60), (0, 60)):
    qq = minimize(lambda z: nll([tp + dt/1440, z[0], z[1]]), q[1:], method='Nelder-Mead').fun
    pr(f'  centre held at the prediction {dt:+d} min: -2 delta lnL {2*(qq - nll(q)):+.1f} against the best')
qq = minimize(lambda z: nll([tp, z[0], z[1]]), q[1:], method='Nelder-Mead').fun
pr(f'  centre held at the prediction: -2 delta lnL {2*(qq - nll(q)):+.1f} against the best')
open(os.path.join(HERE, 'tic220635855-s111-output.txt'), 'w').write('\n'.join(OUT) + '\n')
