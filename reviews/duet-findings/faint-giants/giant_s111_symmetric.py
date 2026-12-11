"""Sector 111's faint-giant occultations against B lines through QLP's B events alone (as giant_tess_spacing.py).
TIC 755375 and 78820133 (conjunction B, camera 2, whole events) are timed by the same symmetric model as
giant_tess_spacing.py. TIC 61504066 (camera 1, 3-d occultation) is timed
two ways: by a trapezoid of QLP's shape (T14 and ingress fraction the medians of its QLP B events' free fits), free
centre and depth, on baselines of degree 1-3 over 1.0, 1.5 or 2.1 d before first contact (median and half range over
the nine; this uses ingress and the flat bottom, all that camera 1 held to BTJD 4374.91), and, once the frames run
0.3 d past last contact, by the symmetric model as the other two.
Light: as giant_s111.py, a 15 x 15 cutout of every 200-s frame of the CCD (timing/ffi_times.py's range reads,
tess-point position, centroid held within 1.2 px), 1.5-px aperture minus the median of pixels 5 px or more away,
barycentric times, 30-min bins, BTJD 4370.88 onwards. Times: giant_tess_spacing.sym_time over half-windows of
0.75, 0.9 and 1.1 T14 (giant-tess-spacing.csv's T14) with 6 or 10 knots and an odd term of order 1 or 3; median
and half the 16-84% spread. The line is giant-tess-spacing.csv's (QLP B times only), carried to cycle 97 / 181,
its error from the B times' own errors and scatter.
Run from the repository root (network; numpy, scipy, pandas, astropy, tess-point). Writes giant-s111-symmetric-output.txt."""
import sys, math, numpy as np, pandas as pd
from scipy.optimize import least_squares
sys.argv = sys.argv[:1]; sys.path.insert(0, 'reviews/duet-findings/timing'); sys.path.insert(0, 'reviews/duet-findings/faint-giants')
import ffi_times as F
import giant_tess_spacing as G
H = 'reviews/duet-findings/faint-giants/'
OUT = []
def P_(s): print(s, flush=True); OUT.append(s)
ecl = pd.read_csv(H + 'giant-eclipsers.csv').set_index('source_id')
SP = pd.read_csv(H + 'giant-tess-spacing.csv').set_index('source_id')
EV = pd.read_csv(H + 'giant-tess-events.csv')


def cutout_lc(sid, ra, dec):
    """giant_s111.py's photometry: camera, 30-min bin times (BTJD) and relative flux"""
    tp = F.t2p([0], [ra], [dec], trySector=111); cam, ccd, col, row = int(tp[4][0]), int(tp[5][0]), tp[6][0], tp[7][0]
    L = F.listing(111, cam, ccd); lo, hi = F.ftime(L[0]), F.ftime(L[-1])
    d = F.cutout(f'FG{sid}', 111, cam, ccd, col, row, [(lo - 0.01, hi + 0.01)], ra=ra, dec=dec, tag='all')
    t, bc, im = d['t'], d['bc'], d['im']; o = np.argsort(t); t, bc, im = t[o], bc[o], im[o]
    tbar = t - bc + F.bary(t - bc, ra, dec)
    yy, xg = np.mgrid[:im.shape[1], :im.shape[2]]; med = np.nanmedian(im, 0); x0, y0 = float(d['x']), float(d['y'])
    wt = np.clip(med - np.median(med), 0, None) * (np.hypot(xg - x0, yy - y0) < 1.5)
    x, y = (wt * xg).sum() / wt.sum(), (wt * yy).sum() / wt.sum()
    if np.hypot(x - x0, y - y0) > 1.2: x, y = x0, y0
    rr = np.hypot(xg - x, yy - y); bk = np.median(im[:, rr > 5], axis=1)
    fl = (im[:, rr <= 1.5] - bk[:, None]).sum(1); ok = np.isfinite(fl)
    tbar, fl = tbar[ok], fl[ok] / np.median(fl[ok])
    bi = np.floor((tbar - tbar[0]) / (30 / 1440)).astype(int); cnt = np.bincount(bi); kk = cnt > 0
    ts = np.bincount(bi, tbar)[kk] / cnt[kk]; ys = np.bincount(bi, fl)[kk] / cnt[kk] - 1
    return cam, ts, ys


def qlp_b_times(sid, r):
    """the B times giant_tess_spacing.py fits (recomputed, with their errors)"""
    g = EV[EV.source_id == sid]; Lt = [G.load(int(r.tic), int(s)) for s in sorted(set(g.sector))]
    out = []
    for t, y in Lt:
        for k in G.cycles(t, r.T0_B, r.P_tess, 0):
            x = G.timed(t, y, r.T0_B + k * r.P_tess, r.T14_d, (1,), 0.15 * r.T14_d)
            if x: out.append((k, x[0], max(x[1], 0.002)))
    return np.array(out)


for sid in (3036097916092569856, 2932145933577505408):
    r = SP.loc[sid]; e = ecl.loc[sid]; ra, dec = float(e.ra), float(e.dec)
    B = qlp_b_times(sid, r); k, tb, eb = B.T
    X = np.c_[np.ones(len(k)), k]; W = 1 / eb ** 2; C = np.linalg.inv(X.T @ (X * W[:, None])); c = C @ X.T @ (W * tb)
    chi = float(np.sum(W * (tb - X @ c) ** 2)); n = round((4374.3 - c[0]) / c[1]); pred = c[0] + n * c[1]
    xx = np.array([1, n]); ep = math.sqrt(xx @ C @ xx) * max(1, math.sqrt(chi / max(1, len(k) - 2)))
    P_(f'TIC {int(r.tic)}: QLP B line through {len(k)} events (cycles {", ".join(str(int(v)) for v in k)}; residuals '
       f'{", ".join(f"{v:+.1f}" for v in (tb - X @ c) * 1440)} min, chi2 {chi:.1f}); P {c[1]:.6f}; predicted B {pred:.4f} +- {ep:.4f} (cycle {n})')
    cam, ts, ys = cutout_lc(sid, ra, dec)
    res = [G.sym_time(ts, ys, pred, Wd, nk, o, 0.3) for Wd in (0.75 * r.T14_d, 0.9 * r.T14_d, 1.1 * r.T14_d) for nk in (6, 10) for o in (1, 3)]
    tcs = np.array([a for a, cov in res]); covs = [cov for a, cov in res]
    q16, q50, q84 = np.percentile(tcs, [16, 50, 84]); er = max((q84 - q16) / 2, 0.002)
    P_(f'   sector 111: {len(ts)} bins, BTJD {ts[0]:.2f}-{ts[-1]:.2f}; B at {q50:.4f} +- {er:.4f} (fewest points in a window quarter {min(covs)}), '
       f'{(q50 - pred) * 1440:+.1f} min from the line (z {(q50 - pred) / math.hypot(er, ep):+.2f})')
    k2 = np.r_[k, n]; t2 = np.r_[tb, q50]; e2 = np.r_[eb, er]; X2 = np.c_[np.ones(len(k2)), k2]; W2 = 1 / e2 ** 2
    c2 = np.linalg.solve(X2.T @ (X2 * W2[:, None]), X2.T @ (W2 * t2)); chi2 = float(np.sum(W2 * (t2 - X2 @ c2) ** 2))
    P_(f'   all B times: P {c2[1]:.6f} d, chi2 {chi2:.1f} for {len(k2) - 2} dof, residuals {", ".join(f"{v:+.1f}" for v in (t2 - X2 @ c2) * 1440)} min')

sid = 2949272716964862720
r = SP.loc[sid]; e = ecl.loc[sid]; ra, dec = float(e.ra), float(e.dec)
B = qlp_b_times(sid, r); k, tb, eb = B.T
X = np.c_[np.ones(len(k)), k]; W = 1 / eb ** 2; C = np.linalg.inv(X.T @ (X * W[:, None])); c = C @ X.T @ (W * tb)
chi = float(np.sum(W * (tb - X @ c) ** 2)); n = round((4374.3 - c[0]) / c[1]); pred = c[0] + n * c[1]
xx = np.array([1, n]); ep = math.sqrt(xx @ C @ xx) * max(1, math.sqrt(chi / max(1, len(k) - 2)))
shp = []
for s_ in sorted(set(EV[EV.source_id == sid].sector)):
    t, y = G.load(int(r.tic), int(s_))
    for kq in G.cycles(t, c[0], c[1], 0):
        t0 = c[0] + kq * c[1]; sel = np.abs(t - t0) < r.T14_d / 2 + 1.0; tt, yq = t[sel], y[sel]
        if len(tt) < 60: continue
        b = least_squares(lambda p: yq - np.polyval(p[4:], tt - t0) - G.trap(tt, p[0], p[1], p[2], p[3] * p[2] / 2), [t0, 0.15, r.T14_d, 0.3, 0, 0, 0],
                          bounds=([t0 - 0.2, 0, 1, 0.02, -5, -5, -5], [t0 + 0.2, 0.5, 5, 1, 5, 5, 5]))
        shp.append(b.x[:4])
shp = np.array(shp); T14, fr = np.median(shp[:, 2]), np.median(shp[:, 3])
cam, ts, ys = cutout_lc(sid, ra, dec)
P_(f'TIC {int(r.tic)}: QLP B line through {len(k)} events (chi2 {chi:.1f}); P {c[1]:.6f}; predicted B {pred:.4f} +- {ep:.4f} (cycle {n}); '
   f'QLP shape T14 {T14 * 24:.1f} h, ingress {fr * T14 / 2 * 24:.1f} h, depth {shp[:, 1].min() * 100:.1f}-{shp[:, 1].max() * 100:.1f}%; camera {cam}, frames to BTJD {ts[-1]:.2f}')
R = []
for deg in (1, 2, 3):
    for span in (1.0, 1.5, 2.1):
        m = ts > pred - T14 / 2 - span; tt, yv = ts[m], ys[m]
        best = None
        for tc0 in pred + np.array([-0.2, 0, 0.2]):
            b = least_squares(lambda p: yv - np.polyval(p[2:], tt - pred) - G.trap(tt, p[0], p[1], T14, fr * T14 / 2), [tc0, 0.13] + [0] * (deg + 1),
                              bounds=([pred - 0.6, 0] + [-5] * (deg + 1), [pred + 0.6, 0.5] + [5] * (deg + 1)))
            if best is None or b.cost < best.cost: best = b
        R.append(best.x[:2])
R = np.array(R); hr = (R[:, 0].max() - R[:, 0].min()) / 2
P_(f'   sector 111: B at {np.median(R[:, 0]):.4f} +- {hr:.4f} (half range of 9), {(np.median(R[:, 0]) - pred) * 1440:+.1f} min from the line '
   f'(z {(np.median(R[:, 0]) - pred) / math.hypot(hr, ep):+.2f}); depth {np.median(R[:, 1]) * 100:.1f}%')
if ts[-1] > pred + r.T14_d / 2 + 0.3:
    res = [G.sym_time(ts, ys, pred, Wd, nk, o, 0.3) for Wd in (0.75 * r.T14_d, 0.9 * r.T14_d, 1.1 * r.T14_d) for nk in (6, 10) for o in (1, 3)]
    tcs = np.array([a for a, cov in res]); q16, q50, q84 = np.percentile(tcs, [16, 50, 84]); er = max((q84 - q16) / 2, 0.002)
    P_(f'   symmetric model (frames to {ts[-1]:.2f}, the whole event): B at {q50:.4f} +- {er:.4f}, {(q50 - pred) * 1440:+.1f} min from the line '
       f'(z {(q50 - pred) / math.hypot(er, ep):+.2f})')
    k2 = np.r_[k, n]; t2 = np.r_[tb, q50]; e2 = np.r_[eb, er]; X2 = np.c_[np.ones(len(k2)), k2]; W2 = 1 / e2 ** 2
    c2 = np.linalg.solve(X2.T @ (X2 * W2[:, None]), X2.T @ (W2 * t2)); chi2 = float(np.sum(W2 * (t2 - X2 @ c2) ** 2))
    P_(f'   all B times: P {c2[1]:.6f} d, chi2 {chi2:.1f} for {len(k2) - 2} dof, residuals {", ".join(f"{v:+.1f}" for v in (t2 - X2 @ c2) * 1440)} min')
open(H + 'giant-s111-symmetric-output.txt', 'w').write('\n'.join(OUT) + '\n')
