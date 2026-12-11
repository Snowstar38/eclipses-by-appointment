"""R1033: is the period 2.6378 d or half of it? Alternate eclipse depths in sector 87 and sector 111.

Sector 87 (QLP SAP, quality 0): every eclipse is fitted on its own, a trapezoid of free centre, depth, duration and
ingress fraction on a linear baseline, using the points within 0.35 d of the eclipse. The eclipses are split by
parity on the 2.637843-d clock (one_sector_periods.py's sector period), and the depths of the two sets are compared;
one linear ephemeris with a free secondary offset is fitted to all the times. Sector 111 (camera 1, BTJD 4370.88-4377.57
public): timing/ffi_times.py's range-read 15 x 15 cutouts of every 200-s frame, 1.5-px aperture minus the median of
pixels 5 px or more away, barycentric times; each eclipse fitted the same way, assigned a parity by the sector-87
ephemeris, its time compared with it (sector-87 errors carried) and its depth compared with that parity's sector-87
depth scaled by the two sectors' median depth ratio (the FFI aperture dilutes differently from QLP's).

Run from the repository root (network; numpy, scipy, pandas, astropy, tess-point).
Writes r1033-parity.csv and r1033-parity-output.txt here."""
import os, sys, numpy as np, pandas as pd
from scipy.optimize import least_squares
sys.argv = sys.argv[:1]; sys.path.insert(0, 'reviews/duet-findings/timing'); sys.path.insert(0, 'reviews/duet-findings/ffi-pixels')
import ffi_times as F, qlp_lc as Q
from tess_stars2px import tess_stars2px_function_entry as t2p
HERE = 'reviews/duet-findings/timing/'; OUT = []
def P_(s=''): print(s, flush=True); OUT.append(str(s))
TIC, RA, DEC, P0, T00 = 281236256, 98.943, 5.1230833, 2.6378434, 3682.7352987


def trapz(x, tc, d, T, f):
    ax = np.abs(x - tc); tau = f * T / 2; y = np.zeros_like(x); y[ax <= T / 2 - tau] = -d
    g = (ax > T / 2 - tau) & (ax < T / 2); y[g] = -d * (T / 2 - ax[g]) / tau; return y


def fit(t, y, c):
    s = np.abs(t - c) < 0.35; t, y = t[s], y[s]
    if len(t) < 30 or (t < c - 0.15).sum() < 5 or (t > c + 0.15).sum() < 5 or (np.abs(t - c) < 0.05).sum() < 3: return None
    fn = lambda p: y - (p[4] + p[5] * (t - c)) - trapz(t, p[0], p[1], p[2], p[3])
    r = least_squares(fn, [c, 0.05, 0.2, 0.5, 0, 0], bounds=([c - 0.1, 0, 0.05, 0.05, -1, -1], [c + 0.1, 1, 0.5, 1, 1, 1]))
    res = fn(r.x); J = r.jac; cov = np.linalg.pinv(J.T @ J) * np.sum(res ** 2) / (len(t) - 6)
    return dict(t=r.x[0], et=np.sqrt(cov[0, 0]), depth=r.x[1], edepth=np.sqrt(cov[1, 1]), dur_h=24 * r.x[2], n=len(t))


def events(t, y, P, T0):
    rows = []
    for n2 in range(int(np.floor((t.min() - T0) / (P / 2))) - 1, int(np.ceil((t.max() - T0) / (P / 2))) + 2):
        c = T0 + n2 * P / 2
        if t.min() < c < t.max():
            e = fit(t, y, c)
            if e: rows.append(dict(half_cycle=n2, parity='A' if n2 % 2 == 0 else 'B', **e))
    return pd.DataFrame(rows)


# sector 87
d = Q.read(dict(Q.sectors(TIC))[87])
ok = (d['QUALITY'] == 0) & np.isfinite(d['SAP_FLUX']); t, f = d['TIME'][ok], d['SAP_FLUX'][ok]; f = f / np.median(f) - 1
E = events(t, f, P0, T00); E['sector'] = 87
for p in 'AB':
    g = E[E.parity == p]; w = 1 / g.edepth ** 2
    P_(f'sector 87, eclipses {p} (on {T00:.4f} + n x {P0}): {len(g)}, depth {1e3 * np.sum(w * g.depth) / w.sum():.1f} ppt '
       f'(each {", ".join(f"{1e3 * v:.1f}" for v in g.depth)}), scatter {1e3 * g.depth.std(ddof=1):.1f} ppt, duration {g.dur_h.median():.2f} h')
a, b = E[E.parity == 'A'].depth, E[E.parity == 'B'].depth
dd = a.mean() - b.mean(); ed = np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
P_(f'  A minus B: {1e3 * dd:+.1f} +- {1e3 * ed:.1f} ppt ({dd / ed:.1f} sigma from the eclipse-to-eclipse scatter); A deeper in '
   f'{int((np.sort(a.values)[:, None] > b.values[None, :]).mean() * 100)}% of A-B pairs')
# ephemeris: t = T0 + P n + s [B]
n = E.half_cycle.values / 2; isB = (E.parity == 'B').values.astype(float); X = np.vstack([np.ones_like(n), np.floor(n), isB]).T
Wt = 1 / E.et.values ** 2; A_ = X * np.sqrt(Wt)[:, None]; coef, *_ = np.linalg.lstsq(A_, E.t.values * np.sqrt(Wt), rcond=None)
res = E.t.values - X @ coef; chi = np.sum(res ** 2 * Wt) / (len(res) - 3); cov = np.linalg.inv(A_.T @ A_) * max(chi, 1)
T0A, P, sB = coef; eT0, eP, esB = np.sqrt(np.diag(cov))
P_(f'  ephemeris: A at {T0A:.5f} + {P:.6f} x n (+- {eT0:.5f}, {eP:.6f}); B at A + {sB:.5f} +- {esB:.5f} d = phase {sB / P:.4f} '
   f'(rms {24 * 60 * np.std(res):.1f} min, reduced chi2 {chi:.1f})')

# sector 111, camera 1
o = t2p([0], [RA], [DEC], trySector=111); rows = []
for cam, ccd, col, row in zip(o[4], o[5], o[6], o[7]):
    if int(cam) != 1: continue
    dd_ = F.cutout('R1033', 111, int(cam), int(ccd), col, row, [(4370.8, 4377.7)], ra=RA, dec=DEC, tag='parity2')
    tt, bc, im = dd_['t'], dd_['bc'], dd_['im']; k = np.argsort(tt); tt, bc, im = tt[k], bc[k], im[k]
    tb = tt - bc + F.bary(tt - bc, RA, DEC)
    yy, xg = np.mgrid[:im.shape[1], :im.shape[2]]; rr = np.hypot(xg - float(dd_['x']), yy - float(dd_['y']))
    bk = np.median(im[:, rr > 5], axis=1); fl = (im[:, rr <= 1.5] - bk[:, None]).sum(1); okk = np.isfinite(fl) & (fl > 0)
    tb, fl = tb[okk], fl[okk] / np.median(fl[okk]) - 1
    P_(f'sector 111 camera {int(cam)} CCD {int(ccd)}: {len(tb)} frames, BTJD {tb.min():.3f}-{tb.max():.3f}')
    E2 = events(tb, fl, P, T0A)
    for x in E2.itertuples():
        ncyc = np.floor(x.half_cycle / 2); pred = T0A + P * ncyc + (sB if x.parity == 'B' else 0)
        ep = np.sqrt(eT0 ** 2 + (ncyc * eP) ** 2 + (esB ** 2 if x.parity == 'B' else 0))
        P_(f'  {x.parity} at {x.t:.4f} +- {x.et:.4f} (cycle {int(ncyc)}): {24 * 60 * (x.t - pred):+.1f} +- {24 * 60 * np.hypot(ep, x.et):.1f} min '
           f'from the sector-87 ephemeris; depth {1e3 * x.depth:.1f} +- {1e3 * x.edepth:.1f} ppt, duration {x.dur_h:.2f} h')
    E2['sector'] = 111; rows.append(E2)
    if len(E2):
        ratio = E2.depth.median() / E.depth.median()
        for p in 'AB':
            g, g87 = E2[E2.parity == p], E[E.parity == p]
            if len(g): P_(f'  {p}: sector-111 depth {1e3 * g.depth.mean():.1f} ppt; sector-87 {p} depth x {ratio:.3f} (median ratio) = {1e3 * g87.depth.mean() * ratio:.1f} ppt')
pd.concat([E] + rows).to_csv(HERE + 'r1033-parity.csv', index=False, float_format='%.6f')
open(HERE + 'r1033-parity-output.txt', 'w').write('\n'.join(OUT) + '\n')

# one ephemeris through sector 87 and sector 111's clean eclipses (timing error under 0.005 d; camera 1's first half day,
# swamped by scattered light, gives the first one an error twenty times the others')
J = pd.concat([E] + [r[r.et < 0.005] for r in rows]); n = np.floor(J.half_cycle.values / 2); isB = (J.parity == 'B').values.astype(float)
X = np.vstack([np.ones_like(n), n, isB]).T; Wt = 1 / J.et.values ** 2; A_ = X * np.sqrt(Wt)[:, None]
coef, *_ = np.linalg.lstsq(A_, J.t.values * np.sqrt(Wt), rcond=None); res = J.t.values - X @ coef
chi = np.sum(res ** 2 * Wt) / (len(res) - 3); cov = np.linalg.inv(A_.T @ A_) * max(chi, 1); e_ = np.sqrt(np.diag(cov))
P_(f'sectors 87 + 111 ({len(J)} eclipses): A at {coef[0]:.5f} +- {e_[0]:.5f} + {coef[1]:.6f} +- {e_[1]:.6f} x n; B at phase {coef[2] / coef[1]:.4f}; '
   f'sector-111 residuals {", ".join(f"{24 * 60 * v:+.1f}" for v in res[-(len(J) - len(E)):])} min; reduced chi2 {chi:.2f}')
P_(f'  tabled 2.635855 d is {(2.635855 - coef[1]) / e_[1]:.0f} sigma off; the one-sector best 2.6378434 +- 0.0001093 is {(2.6378434 - coef[1]) / 0.0001093:+.1f} of its own sigma off')
open(HERE + 'r1033-parity-output.txt', 'w').write('\n'.join(OUT) + '\n')
