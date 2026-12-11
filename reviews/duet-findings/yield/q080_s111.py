"""Q080 (TIC 99243741): the deeper eclipse (B) that its 33.37161-d clock puts at BTJD 4371.40 (2026 November 26),
in sector 111's single full-frame images (camera 2, public from 4370.88: the frames start inside the
eclipse, so they hold its flat bottom and egress).
Light: a 15 x 15 cutout of every 200-s calibrated frame (timing/ffi_times.py's range reads; tess-point position,
refined by a centroid), 2-pixel aperture minus the median of pixels 5 px or more from the star, barycentric times.
Model: the 2026 B eclipses' trapezoid (T14 38.8 h, ingress 4.0 h, from q080-ffi-output.txt) with free centre and
depth, times a polynomial baseline, plus 0-5 principal components of the outer pixels' light (the cube-style
systematics regression of ffi_decorrelated.py), over two spans: the frames to BTJD 4374.86 (2026 November 30) and all
frames public (to 4377.69, December 3); a polynomial over the longer span follows the slow light less well. Printed for each choice: centre, depth and the prediction's offset.
Run from the repository root: python3 reviews/duet-findings/yield/q080_s111.py (network; numpy, scipy, astropy,
tess-point). Writes q080-s111-output.txt."""
import sys, numpy as np
from scipy.optimize import least_squares
sys.argv = sys.argv[:1]; sys.path.insert(0, 'reviews/duet-findings/timing')
import ffi_times as F
OUT = []
def P_(s): print(s, flush=True); OUT.append(s)
RA, DEC = None, None
import pandas as pd
c = pd.read_csv('reviews/duet-findings/paper-text/s111-s112-coords.csv').set_index('tic').loc[99243741]
RA, DEC = float(c.ra), float(c.dec)
PER, TB = 33.37161, 1501.440   # the line of q080_ffi.py, B troughs as T0; its residuals are within 0.012 d
pred = TB + round((4371.4 - TB) / PER) * PER
tp = F.t2p([0], [RA], [DEC], trySector=111); cam, ccd, col, row = int(tp[4][0]), int(tp[5][0]), tp[6][0], tp[7][0]
L = F.listing(111, cam, ccd); lo, hi = F.ftime(L[0]), F.ftime(L[-1])
P_(f'Q080 sector 111 camera {cam} CCD {ccd}: frames BTJD {lo:.3f}-{hi:.3f}; predicted B centre {pred:.3f} '
   f'(egress ends {pred + 38.8 / 48:.3f})')
d = F.cutout('Q080', 111, cam, ccd, col, row, [(lo - 0.01, hi + 0.01)], ra=RA, dec=DEC, tag='all')
t, bc, im = d['t'], d['bc'], d['im']; o = np.argsort(t); t, bc, im = t[o], bc[o], im[o]
tb = t - bc + F.bary(t - bc, RA, DEC)
yy, xx = np.mgrid[:im.shape[1], :im.shape[2]]; med = np.nanmedian(im, 0); x, y = float(d['x']), float(d['y'])
for _ in range(3):
    w = np.clip(med - np.median(med), 0, None) * (np.hypot(xx - x, yy - y) < 2.5); x, y = (w * xx).sum() / w.sum(), (w * yy).sum() / w.sum()
r = np.hypot(xx - x, yy - y); bk = np.median(im[:, r > 5], axis=1)
fl = (im[:, r <= 2.0] - bk[:, None]).sum(1); ok = np.isfinite(fl) & np.all(np.isfinite(im[:, r > 5]), axis=1)
tb, fl, outer = tb[ok], fl[ok] / np.median(fl[ok]), (im[ok][:, r > 5] - bk[ok, None])
# 30-min bins
b = np.floor((tb - tb[0]) / (30 / 1440)).astype(int); k = np.bincount(b) > 0
tt = (np.bincount(b, tb) / np.maximum(np.bincount(b), 1))[k]; ff = (np.bincount(b, fl) / np.maximum(np.bincount(b), 1))[k]
ob = np.array([np.bincount(b, outer[:, j])[k] / np.bincount(b)[k] for j in range(outer.shape[1])]).T
ob = (ob - ob.mean(0)) / (ob.std(0) + 1e-9); U, S, Vt = np.linalg.svd(ob, full_matrices=False)
P_(f'{len(tb)} frames, {len(tt)} 30-min bins; star at cutout pixel ({x:.2f}, {y:.2f}); flux centred at {tt.mean():.2f}')
T14, TI = 38.8 / 24, 4.0 / 24
TT, FF, UU = tt, ff, U
def trap(x, tc, dep):
    a = np.abs(x - tc); f = np.zeros_like(x); f[a <= T14 / 2 - TI] = dep
    g = (a > T14 / 2 - TI) & (a < T14 / 2); f[g] = dep * (T14 / 2 - a[g]) / TI
    return f
res_all = []
for wend in (4374.86, hi):
  sel = TT <= wend + 0.01; tt, ff = TT[sel], FF[sel]
  U = np.linalg.svd(ob[sel] - ob[sel].mean(0), full_matrices=False)[0]
  P_(f'frames to BTJD {wend:.2f} ({sel.sum()} bins):')
  for deg in (1, 2, 3):
      for npc in (0, 2, 5):
          X0 = np.vstack([(tt - tt.mean()) ** j for j in range(deg + 1)] + [U[:, j] for j in range(npc)]).T
          def res(q):
              m = 1 - trap(tt, q[0], q[1])
              A = X0 * m[:, None]; c = np.linalg.lstsq(A, ff, rcond=None)[0]
              return A @ c - ff
          best = None
          for tc0 in np.arange(pred - 0.3, pred + 0.31, 0.05):
              rr = least_squares(res, [tc0, 0.007], bounds=([pred - 0.6, -0.05], [pred + 0.6, 0.05]))
              if best is None or rr.cost < best.cost: best = rr
          s2 = 2 * best.cost / (len(tt) - 2 - X0.shape[1]); e = np.sqrt(np.diag(np.linalg.pinv(best.jac.T @ best.jac)) * s2)
          res_all.append((deg, npc, best.x[0], e[0], best.x[1], e[1], np.sqrt(s2)))
          P_(f'baseline degree {deg}, {npc} PCs: centre {best.x[0]:.4f} +- {e[0]:.4f} ({(best.x[0] - pred) * 24:+.2f} h from the line), '
             f'depth {best.x[1] * 1e3:.2f} +- {e[1] * 1e3:.2f} ppt, rms {np.sqrt(s2) * 1e3:.2f} ppt per 30 min')
cs = np.array([r_[2] for r_ in res_all]); ds = np.array([r_[4] for r_ in res_all])
P_(f'across the {len(cs)} choices: centre {np.median(cs):.4f} (range {cs.min():.4f}-{cs.max():.4f}, {(np.median(cs) - pred) * 24:+.2f} h from the line), '
   f'depth {np.median(ds) * 1e3:.2f} ppt (range {ds.min() * 1e3:.2f}-{ds.max() * 1e3:.2f}); 2026 B eclipses 6.54 and 7.53 ppt')
# the clock with this eclipse: q080_ffi.py's events (B: sectors 7 and 34 troughs, 4304.672, 4338.029; A: 4321.386,
# 4354.738) and this one, its error half the range of the 18 choices (two baseline spans, 3 degrees, 3 PC counts)
eS = (cs.max() - cs.min()) / 2
tB = np.array([1501.44, 2235.63, 4304.672, 4338.029, np.median(cs)]); eB = np.array([.05, .05, .005, .009, eS])
P_(f'error of this eclipse: half the range of the {len(cs)} choices, {eS:.4f} d ({eS * 1440:.0f} min)')
tA = np.array([4321.386, 4354.738]); eA = np.array([.007, .006])
nB = np.round((tB - TB) / PER); nA = np.round((tA - TB - PER / 2) / PER)
T = np.r_[tB, tA]; E = np.r_[eB, eA]; N = np.r_[nB, nA]; IA = np.r_[0 * nB, 1 + 0 * nA]
X = np.vstack([np.ones_like(T), N, IA]).T; W = 1 / E ** 2
def lin(m):
    C = np.linalg.inv(X[m].T @ (X[m] * W[m][:, None])); return C @ (X[m].T @ (W[m] * T[m])), C
m = np.arange(len(T)) != 4; cm, Cm = lin(m); pr = X[4] @ cm
P_(f'the line without this eclipse predicts {pr:.4f} +- {np.sqrt(X[4] @ Cm @ X[4]):.4f}; observed minus predicted {(tB[4] - pr) * 1440:+.0f} min')
c, C = lin(np.ones(len(T), bool)); rr = T - X @ c
P_(f'with it: P {c[1]:.5f} +- {np.sqrt(C[1, 1]):.5f} d, A follows B by {c[2]:.4f} +- {np.sqrt(C[2, 2]):.4f} d, chi2 {np.sum(rr ** 2 * W):.1f} for {len(T) - 3} dof')
for lab, tt0 in (('A', 4388.1), ('B', 4404.8), ('A', 4421.5)):
    n_ = np.round((tt0 - TB - (PER / 2 if lab == 'A' else 0)) / PER); xx_ = np.array([1, n_, lab == 'A'], float)
    P_(f'next {lab}: BTJD {xx_ @ c:.4f} +- {np.sqrt(xx_ @ C @ xx_):.4f}')
open('reviews/duet-findings/yield/q080-s111-output.txt', 'w').write('\n'.join(OUT) + '\n')
