"""Per-eclipse depth, duration and mid-time for a switch candidate's 'on' sectors (QLP SAP, 30-min bins as in
switch_search.py; the baseline a line fitted 1-2.5 T14 either side of each eclipse; a symmetric trapezoid of free
depth, T14, ingress fraction and mid-time, every model point averaged over its 30-min bin).
TAG=name adds -name to the CSV's name. With TCWIN=x (default 0.5) each eclipse is first re-centred on the lowest point within x T14 of the ephemeris.
With SRC=ffi in the environment the light comes from the FFI-cube cutouts of switch_pixels.py (target aperture,
background-subtracted), a check on QLP's clock and aperture.
Run from the repository root:  [SRC=ffi] python3 reviews/duet-findings/triples/switch_events.py ROW_ID SECTOR [SECTOR ...]
Appends to switch-events-output.txt and writes switch-events-ROW_ID.csv next to this script.
"""
import importlib.util, os, sys
import numpy as np, pandas as pd
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__))
sp = importlib.util.spec_from_file_location('ss', os.path.join(HERE, 'switch_search.py'))
ss = importlib.util.module_from_spec(sp); sp.loader.exec_module(ss)


def trap(dt, D, T, f):
    a = np.abs(dt); t12 = f * T; fl = T / 2 - t12
    return D * np.where(a <= fl, 1, np.where(a < T / 2, (T / 2 - a) / max(t12, 1e-6), 0))


def model(p, t):
    D, T, f, tc, c0, c1 = p; off = (np.arange(15) + 0.5) / 15 - 0.5
    return c0 + c1 * (t - tc) - trap(t[:, None] - tc + off[None] * 30 / 1440, D, T, f).mean(1)


rid = sys.argv[1]; secs = [int(x) for x in sys.argv[2:]]
d = pd.read_csv(os.path.join(HERE, 'switch-search-sectors.csv')); g = d[d.row_id == rid]
r = ss.rows().set_index('row_id').loc[rid]
tic, P, T0, W = int(r.tic), g.P_fit.iloc[0], g.T0.iloc[0], g.T14_h.iloc[0] / 24
L = [f'{rid} TIC {tic}: per-eclipse trapezoids, P {P:.6f} d, T0 {T0:.4f}']; rows = []
SRC = os.environ.get('SRC', 'qlp')
TCW = float(os.environ.get('TCWIN', '0.5'))       # mid-time search half-width, in T14
if SRC == 'ffi':
    sp2 = importlib.util.spec_from_file_location('px', os.path.join(HERE, 'switch_pixels.py'))
    px = importlib.util.module_from_spec(sp2); sp2.loader.exec_module(px)


def ffi_lc(s):
    o = px.s2p(tic, r.ra_deg, r.dec_deg)
    cam, ccd, col, row = [(c, k, x, y_) for q, c, k, x, y_ in zip(o[3], o[4], o[5], o[6], o[7]) if q == s][0]
    dd = px.TC.cached_cutout(s, cam, ccd, int(round(row)) - 8, int(round(col)) - 8, 15, f'sw{tic}')
    f = dd['flux']; t = (dd['TSTART'] + dd['TSTOP']) / 2; q = dd.get('DQUALITY', dd.get('QUALITY'))
    yc, xc = 7 + (row - round(row)), 7 + (col - round(col)); yy, xx = np.mgrid[:15, :15]; rr = np.hypot(yy - yc, xx - xc)
    bkg = np.nanmedian(f[rr >= 5], axis=0); A = np.nansum((f - bkg)[rr <= 1.6], axis=0)
    ok = (q == 0) & np.isfinite(A) & (A > 0); t, A = t[ok], A[ok]
    tb, Ab = px.bin30(t, A[None]); return tb, Ab[0] / np.median(Ab[0]) - 1


L[0] += f' ({SRC})'
for s in secs:
    t, y = ffi_lc(s) if SRC == 'ffi' else ss.load(ss.fetch(tic, s), False)
    for n in np.arange(np.ceil((t.min() - T0) / P), np.floor((t.max() - T0) / P) + 1):
        tc0 = T0 + n * P
        if TCW > 0.5:                                   # re-centre on the deepest point within the wider window
            k = np.abs(t - tc0) < TCW * W
            if k.sum() < 5: continue
            tt_, yy_ = t[k], y[k]; sm = np.convolve(yy_, np.ones(3) / 3, 'same'); tc0 = tt_[np.argmin(sm)]
        m = np.abs(t - tc0) < 2.5 * W
        if np.sum(np.abs(t - tc0) < 0.5 * W) < 0.7 * W / (30 / 1440) or np.sum(m & (np.abs(t - tc0) > W)) < 10: continue
        tt, yy = t[m], y[m]
        oot = np.abs(tt - tc0) > W; c = np.polyfit(tt[oot] - tc0, yy[oot], 1)
        sd = np.std(yy[oot] - np.polyval(c, tt[oot] - tc0))
        p0 = [max(-(yy.min() - c[1]), 1e-3), W, 0.3, tc0, c[1], c[0]]
        try:
            f = least_squares(lambda p: (model(p, tt) - yy) / sd, p0,
                              bounds=([0, 0.2 * W, 0.02, tc0 - W / 2, -1, -1], [1, 2 * W, 0.5, tc0 + W / 2, 1, 1]))
            J = f.jac; cov = np.linalg.pinv(J.T @ J); e = np.sqrt(np.diag(cov))
        except Exception: continue
        rows.append(dict(sector=s, cycle=int(n), tc=f.x[3], tc_err=e[3], depth_ppt=f.x[0] * 1e3, depth_err=e[0] * 1e3,
                         T14_h=f.x[1] * 24, T14_err=e[1] * 24, ingress_frac=f.x[2], rms_ppt=sd * 1e3))
o = pd.DataFrame(rows)
o = o[(o.depth_ppt > 3 * o.depth_err) & (o.ingress_frac > 0.1)].reset_index(drop=True)   # a window with no eclipse gives no time
if len(o) > 2:
    w = 1 / o.tc_err**2; A = np.vstack([np.ones(len(o)), o.cycle]).T
    c = np.linalg.lstsq(A * np.sqrt(w.values)[:, None], o.tc * np.sqrt(w), rcond=None)[0]
    o['oc_min'] = (o.tc - A @ c) * 1440
    L.append(f'local linear ephemeris: P {c[1]:.6f} d, chi2 {np.sum(((o.tc - A @ c) / o.tc_err)**2):.1f} for {len(o) - 2}')
for x in o.itertuples():
    L.append(f'  s{x.sector} cycle {x.cycle}: BTJD {x.tc:.4f} ± {x.tc_err:.4f} (O-C {getattr(x, "oc_min", np.nan):+.1f} min), depth {x.depth_ppt:.1f} ± {x.depth_err:.1f} ppt, T14 {x.T14_h:.2f} ± {x.T14_err:.2f} h, ingress {x.ingress_frac:.2f}')
print('\n'.join(L))
o.to_csv(os.path.join(HERE, f'switch-events-{rid}' + ('-ffi' if SRC == 'ffi' else '') + (('-' + os.environ['TAG']) if os.environ.get('TAG') else '') + '.csv'), index=False, float_format='%.6f')
open(os.path.join(HERE, 'switch-events-output.txt'), 'a').write('\n'.join(L) + '\n')
