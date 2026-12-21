"""The three giants eclipsed at both of Gaia's conjunctions whose conjunction-A transits fall in sector 111's single
full-frame images public so far (2026 November 26 to December 3): TIC 142761762 (whole transit but the end of egress),
TIC 283695353 (ingress and bottom; the frames end before egress) and TIC 126448292 (the frames start inside the
transit and hold its egress).
Prediction: each star's joint-fit ephemeris from giants_both_conjunctions_ffi.py (giants-both-conjunctions-ffi-output.txt:
P, T0 of conjunction A and their errors; T14 and ingress, held here).
Light: a 15 x 15 cutout of every 200-s calibrated frame of the star's CCD (timing/ffi_times.py's range reads; tess-point
position refined by a centroid held within 1.2 px of it), 1.5-pixel aperture minus the median of pixels 5 px or more
away, barycentric times, 30-min bins.
Model: the 2018-2026 trapezoid with free centre and depth, times a polynomial baseline of degree 1-3, plus 0, 2 or 5
principal components of the outer pixels' light (as yield/q080_s111.py). Printed per choice and as the median and
range over the 9 choices, against the prediction and the joint fit's depth.
Run from the repository root: python3 reviews/duet-findings/yield/giants_s111.py (network; numpy, scipy, astropy,
tess-point). Writes giants-s111-output.txt."""
import sys, numpy as np, pandas as pd
from scipy.optimize import least_squares
sys.argv = sys.argv[:1]; sys.path.insert(0, 'reviews/duet-findings/timing')
import ffi_times as F
OUT = []
def P_(s): print(s, flush=True); OUT.append(s)
co = pd.read_csv('reviews/duet-findings/paper-text/s111-s112-coords.csv').set_index('tic')
# P, eP, T0 (A), eT0, T14 (d), ingress (d), D_A (ppt) from giants-both-conjunctions-ffi-output.txt
EPH = {142761762: (38.8820, 0.0001, 2238.3213, 0.0033, 1.925, 0.305, 7.34),
       283695353: (27.2381, 0.0001, 4322.8027, 0.0047, 1.473, 0.101, 5.18),
       126448292: (58.2702, 0.0002, 4312.1167, 0.0104, 3.330, 0.244, 2.58)}
for tic, (PER, eP, T0, eT0, T14, TI, DA) in EPH.items():
    ra, dec = float(co.loc[tic].ra), float(co.loc[tic].dec)
    tp = F.t2p([0], [ra], [dec], trySector=111); cam, ccd, col, row = int(tp[4][0]), int(tp[5][0]), tp[6][0], tp[7][0]
    L = F.listing(111, cam, ccd); lo, hi = F.ftime(L[0]), F.ftime(L[-1])
    n = round((4374 - T0) / PER); pred = T0 + n * PER; ep = np.hypot(eT0, n * eP)
    P_(f'TIC {tic}: sector 111 camera {cam} CCD {ccd}, frames BTJD {lo:.3f}-{hi:.3f}; predicted A centre {pred:.4f} +- {ep:.4f} '
       f'(cycle {n}; transit {pred - T14 / 2:.3f}-{pred + T14 / 2:.3f}, T14 {T14 * 24:.1f} h, ingress {TI * 24:.1f} h, 2018-26 depth {DA} ppt)')
    d = F.cutout(f'G{tic}', 111, cam, ccd, col, row, [(lo - 0.01, hi + 0.01)], ra=ra, dec=dec, tag='all')
    t, bc, im = d['t'], d['bc'], d['im']; o = np.argsort(t); t, bc, im = t[o], bc[o], im[o]
    tb = t - bc + F.bary(t - bc, ra, dec)
    yy, xx = np.mgrid[:im.shape[1], :im.shape[2]]; med = np.nanmedian(im, 0); x0, y0 = float(d['x']), float(d['y'])
    w = np.clip(med - np.median(med), 0, None) * (np.hypot(xx - x0, yy - y0) < 1.5)
    x, y = (w * xx).sum() / w.sum(), (w * yy).sum() / w.sum()
    if np.hypot(x - x0, y - y0) > 1.2: x, y = x0, y0
    r = np.hypot(xx - x, yy - y); bk = np.median(im[:, r > 5], axis=1)
    fl = (im[:, r <= 1.5] - bk[:, None]).sum(1); ok = np.isfinite(fl) & np.all(np.isfinite(im[:, r > 5]), axis=1)
    tb, fl, outer = tb[ok], fl[ok] / np.median(fl[ok]), (im[ok][:, r > 5] - bk[ok, None])
    b = np.floor((tb - tb[0]) / (30 / 1440)).astype(int); cnt = np.bincount(b); k = cnt > 0
    tt = (np.bincount(b, tb)[k] / cnt[k]); ff = (np.bincount(b, fl)[k] / cnt[k])
    ob = np.array([np.bincount(b, outer[:, j])[k] / cnt[k] for j in range(outer.shape[1])]).T
    ob = (ob - ob.mean(0)) / (ob.std(0) + 1e-9); U, S, Vt = np.linalg.svd(ob, full_matrices=False)
    inside = np.abs(tt - pred) < T14 / 2
    P_(f'  {len(tb)} frames, {len(tt)} 30-min bins ({inside.sum()} inside the predicted transit); centroid {np.hypot(x - x0, y - y0):.2f} px from tess-point')
    def trap(z, tc, dep):
        a = np.abs(z - tc); f = np.zeros_like(z); f[a <= T14 / 2 - TI] = dep
        g = (a > T14 / 2 - TI) & (a < T14 / 2); f[g] = dep * (T14 / 2 - a[g]) / TI
        return f
    rows = []
    for deg in (1, 2, 3):
        for npc in (0, 2, 5):
            X0 = np.vstack([((tt - tt.mean()) / (tt.max() - tt.min())) ** j for j in range(deg + 1)] + [U[:, j] for j in range(npc)]).T
            def res(q):
                m = 1 - trap(tt, q[0], q[1]); A = X0 * m[:, None]; c = np.linalg.lstsq(A, ff, rcond=None)[0]
                return A @ c - ff
            best = None
            for tc0 in np.arange(pred - 0.3, pred + 0.31, 0.05):
                rr = least_squares(res, [tc0, DA / 1e3], bounds=([pred - 0.6, -0.05], [pred + 0.6, 0.05]))
                if best is None or rr.cost < best.cost: best = rr
            s2 = 2 * best.cost / (len(tt) - 2 - X0.shape[1]); e = np.sqrt(np.diag(np.linalg.pinv(best.jac.T @ best.jac)) * s2)
            # no-transit comparison
            c0 = np.linalg.lstsq(X0, ff, rcond=None)[0]; chi0 = np.sum((X0 @ c0 - ff) ** 2) / s2
            rows.append((deg, npc, best.x[0], e[0], best.x[1], e[1], np.sqrt(s2), chi0 - 2 * best.cost / s2))
            P_(f'  degree {deg}, {npc} PCs: centre {best.x[0]:.4f} +- {e[0]:.4f} ({(best.x[0] - pred) * 1440:+.0f} min), depth {best.x[1] * 1e3:.2f} +- {e[1] * 1e3:.2f} ppt, '
               f'rms {np.sqrt(s2) * 1e3:.2f} ppt, dchi2 vs no transit {rows[-1][-1]:.0f}')
    cs = np.array([q[2] for q in rows]); ds = np.array([q[4] for q in rows]); es = np.array([q[3] for q in rows])
    sc = np.hypot(np.median(es), (cs.max() - cs.min()) / 2)
    P_(f'  over the 9 choices: centre {np.median(cs):.4f} (range {cs.min():.4f}-{cs.max():.4f}), {(np.median(cs) - pred) * 1440:+.0f} min from the prediction '
       f'(error {sc * 1440:.0f} min from the fits and half the range, prediction {ep * 1440:.0f} min; z {(np.median(cs) - pred) / np.hypot(sc, ep):+.2f}); '
       f'depth {np.median(ds) * 1e3:.2f} ppt (range {ds.min() * 1e3:.2f}-{ds.max() * 1e3:.2f}) against {DA}')
    gp = np.diff(tt); gi = np.where(gp > 0.1)[0]
    P_('  gaps in the frames: ' + (', '.join(f'{tt[j]:.3f}-{tt[j + 1]:.3f} ({(tt[j] - pred) * 24:+.1f} to {(tt[j + 1] - pred) * 24:+.1f} h from the predicted centre)' for j in gi) or 'none'))
    loc = []
    for W in (1.0, 1.5, 2.0):          # local baselines: the bins within T14/2 + W of the prediction, a line or a parabola in time
        sel = np.abs(tt - pred) < T14 / 2 + W
        if np.sum(sel & inside) < 10 or np.sum(sel & ~inside) < 20: continue
        z, yv = tt[sel], ff[sel]
        for deg in (1, 2):
            X = np.vstack([(z - pred) ** j for j in range(deg + 1)]).T
            def resl(q):
                m = 1 - trap(z, q[0], q[1]); A = X * m[:, None]; return A @ np.linalg.lstsq(A, yv, rcond=None)[0] - yv
            bl = min((least_squares(resl, [pred + dt, DA / 1e3]) for dt in np.arange(-0.2, 0.21, 0.05)), key=lambda r: r.cost)
            s2 = 2 * bl.cost / (len(z) - 3 - deg); e = np.sqrt(np.diag(np.linalg.pinv(bl.jac.T @ bl.jac)) * s2)
            loc.append(f'+-{W:.1f} d deg {deg}: {(bl.x[0] - pred) * 1440:+.0f} +- {e[0] * 1440:.0f} min, {bl.x[1] * 1e3:.1f} ppt, rms {np.sqrt(s2) * 1e3:.1f}')
    P_('  local baselines (T14/2 + W around the prediction): ' + ('; '.join(loc) if loc else 'too few frames on one side'))
open('reviews/duet-findings/yield/giants-s111-output.txt', 'w').write('\n'.join(OUT) + '\n')
