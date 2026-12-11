"""The faint giants' eclipses in sector 111's single full-frame images public so far (cameras 2-4, BTJD 4370.88-4377.69,
2026 November 26 to December 3): every conjunction that giant-eclipsers.csv detects in ZTF, carried on giant-tess.csv's
period, that falls inside the frames on a camera with data. Two do, both conjunction B on camera 2:
Gaia DR3 3036097916092569856 (TIC 755375; P 29.5 d) and 2932145933577505408 (TIC 78820133; P 15.95 d).
Prediction: a weighted line through the ZTF fit's B mid-time (giant-eclipse-fits.csv tB, tB_err) and the QLP B events
of giant-tess-events.csv (t_pred + shift_d, shift_err), carried to the sector-111 cycle.
Light: a 15 x 15 cutout of every 200-s frame of the CCD (timing/ffi_times.py's range reads; tess-point position,
centroid held within 1.2 px), 1.5-px aperture minus the median of pixels 5 px or more away, barycentric times, 30-min
bins, within +-(T14 + 1 d) of the prediction (clipped to the frames). Model: a trapezoid with free centre, depth, T14
and ingress (the ZTF fit's T14 to start), times a polynomial baseline of degree 1-3 with 0, 2 or 5 principal
components of the outer pixels' light. Printed per choice and as the median and half-range over the 9 choices.
Run from the repository root (network; numpy, scipy, pandas, astropy, tess-point). Writes giant-s111-output.txt."""
import sys, math, numpy as np, pandas as pd
from scipy.optimize import least_squares
sys.argv = sys.argv[:1]; sys.path.insert(0, 'reviews/duet-findings/timing')
import ffi_times as F
H = 'reviews/duet-findings/faint-giants/'
OUT = []
def P_(s): print(s, flush=True); OUT.append(s)
ecl = pd.read_csv(H + 'giant-eclipsers.csv').set_index('source_id')
fits = pd.read_csv(H + 'giant-eclipse-fits.csv').drop_duplicates('source_id').set_index('source_id')
gt = pd.read_csv(H + 'giant-tess.csv').set_index('source_id')
ev = pd.read_csv(H + 'giant-tess-events.csv')
tic = pd.read_csv(H + 'giant-tess-tic.csv').drop_duplicates('source_id').set_index('source_id')
for sid in (3036097916092569856, 2932145933577505408):
    e, f = ecl.loc[sid], fits.loc[sid]; P = float(gt.loc[sid, 'P_tess'])
    ra, dec = float(e.ra), float(e.dec)
    b = ev[(ev.source_id == sid) & (ev.kind == 'B')]
    T = np.r_[float(f.tB), (b.t_pred + b.shift_d).values]; S = np.r_[float(f.tB_err), b.shift_err.values]
    N = np.round((T - T[0]) / P)
    X = np.vstack([np.ones_like(N), N]).T; W = 1 / S ** 2
    C = np.linalg.inv(X.T @ (X * W[:, None])); c = C @ (X.T @ (W * T)); chi = np.sum((T - X @ c) ** 2 * W)
    n = round((4374.3 - c[0]) / c[1]); pred = c[0] + n * c[1]; xx = np.array([1, n]); ep = math.sqrt(xx @ C @ xx)
    ep *= max(1, math.sqrt(chi / max(1, len(T) - 2)))
    aR, k, b0, inc = float(f.aR), float(f.k), float(f.b0), math.radians(float(f.inc))
    T14 = P / math.pi * math.asin(min(1, math.sqrt(max((1 + k) ** 2 - b0 ** 2, 1e-6)) / (aR * math.sin(inc))))
    tp = F.t2p([0], [ra], [dec], trySector=111); cam, ccd, col, row = int(tp[4][0]), int(tp[5][0]), tp[6][0], tp[7][0]
    L = F.listing(111, cam, ccd); lo, hi = F.ftime(L[0]), F.ftime(L[-1])
    w0, w1 = max(lo, pred - T14 / 2 - 1.0), min(hi, pred + T14 / 2 + 1.0)
    P_(f'Gaia DR3 {sid} (TIC {int(tic.loc[sid, "tic"]) if sid in tic.index else "?"}; G {float(e.g):.2f}, R1 {float(e.R1):.1f} Rsun, P {P:.5f} d): '
       f'B line through {len(T)} times (ZTF + {len(b)} QLP), chi2 {chi:.1f}; predicted B {pred:.4f} +- {ep:.4f} (cycle {n}); '
       f'ZTF-fit T14 {T14 * 24:.1f} h; camera {cam} CCD {ccd}, frames {lo:.2f}-{hi:.2f}, window {w0:.2f}-{w1:.2f}')
    d = F.cutout(f'FG{sid}', 111, cam, ccd, col, row, [(w0 - 0.01, w1 + 0.01)], ra=ra, dec=dec, tag='all')
    t, bc, im = d['t'], d['bc'], d['im']; o = np.argsort(t); t, bc, im = t[o], bc[o], im[o]
    tb = t - bc + F.bary(t - bc, ra, dec)
    yy, xg = np.mgrid[:im.shape[1], :im.shape[2]]; med = np.nanmedian(im, 0); x0, y0 = float(d['x']), float(d['y'])
    wt = np.clip(med - np.median(med), 0, None) * (np.hypot(xg - x0, yy - y0) < 1.5)
    x, y = (wt * xg).sum() / wt.sum(), (wt * yy).sum() / wt.sum()
    if np.hypot(x - x0, y - y0) > 1.2: x, y = x0, y0
    r = np.hypot(xg - x, yy - y); bk = np.median(im[:, r > 5], axis=1)
    fl = (im[:, r <= 1.5] - bk[:, None]).sum(1); ok = np.isfinite(fl) & np.all(np.isfinite(im[:, r > 5]), axis=1)
    tb, fl, outer = tb[ok], fl[ok] / np.median(fl[ok]), (im[ok][:, r > 5] - bk[ok, None])
    bi = np.floor((tb - tb[0]) / (30 / 1440)).astype(int); cnt = np.bincount(bi); kk = cnt > 0
    tt = np.bincount(bi, tb)[kk] / cnt[kk]; ff = np.bincount(bi, fl)[kk] / cnt[kk]
    ob = np.array([np.bincount(bi, outer[:, j])[kk] / cnt[kk] for j in range(outer.shape[1])]).T
    ob = (ob - ob.mean(0)) / (ob.std(0) + 1e-9); U = np.linalg.svd(ob, full_matrices=False)[0]
    P_(f'   {len(tb)} frames, {len(tt)} bins; {np.sum(tt < pred - T14 / 2)} bins before the predicted first contact, {np.sum(tt > pred + T14 / 2)} after the last')
    def trap(z, tc, dep, d14, fin):
        a = np.abs(z - tc); ti = fin * d14 / 2; g = np.zeros_like(z); g[a <= d14 / 2 - ti] = dep
        m = (a > d14 / 2 - ti) & (a < d14 / 2); g[m] = dep * (d14 / 2 - a[m]) / ti
        return g
    res_all = []
    for deg in (1, 2, 3):
        for npc in (0, 2, 5):
            X0 = np.vstack([((tt - tt.mean()) / (tt.max() - tt.min())) ** j for j in range(deg + 1)] + [U[:, j] for j in range(npc)]).T
            def res(q):
                m = 1 - trap(tt, *q); A = X0 * m[:, None]; cc = np.linalg.lstsq(A, ff, rcond=None)[0]
                return A @ cc - ff
            best = None
            for tc0 in (pred - 0.1, pred, pred + 0.1):
                for fin in (0.2, 0.5):
                    rr = least_squares(res, [tc0, 0.1, T14, fin], bounds=([pred - 0.5, 0, 0.3 * T14, 0.05], [pred + 0.5, 0.6, 1.8 * T14, 1.0]))
                    if best is None or rr.cost < best.cost: best = rr
            s2 = 2 * best.cost / (len(tt) - 4 - X0.shape[1]); er = np.sqrt(np.diag(np.linalg.pinv(best.jac.T @ best.jac)) * s2)
            res_all.append(best.x)
            P_(f'   degree {deg}, {npc} PCs: centre {best.x[0]:.4f} +- {er[0]:.4f} ({(best.x[0] - pred) * 1440:+.0f} min), depth {best.x[1] * 100:.2f}%, '
               f'T14 {best.x[2] * 24:.1f} h, ingress fraction {best.x[3]:.2f}, rms {math.sqrt(s2) * 1e3:.2f} ppt')
    R = np.array(res_all); cs = R[:, 0]; hr = (cs.max() - cs.min()) / 2
    P_(f'   over the 9 choices: centre {np.median(cs):.4f} +- {hr:.4f} (half range), {(np.median(cs) - pred) * 1440:+.0f} min from the line '
       f'(z {(np.median(cs) - pred) / math.hypot(hr, ep):+.2f}); depth {np.median(R[:, 1]) * 100:.2f}% ({R[:, 1].min() * 100:.2f}-{R[:, 1].max() * 100:.2f}), '
       f'T14 {np.median(R[:, 2]) * 24:.1f} h ({R[:, 2].min() * 24:.1f}-{R[:, 2].max() * 24:.1f}); QLP B depth {float(gt.loc[sid, "B_scale"]) * float(gt.loc[sid, "B_pred_depth"]) * 100:.1f}%')
open(H + 'giant-s111-output.txt', 'w').write('\n'.join(OUT) + '\n')
