"""The single-sector rows' periods tested on TESS sector 111, the first frames after them: where is the primary?
For every host row that one_sector_periods.py timed (T0, the sector's own epoch, and its period), the period is the
best one in one-sector-best-periods.csv where that file has the row, else the sector's own. Both clocks start from the
same T0: the corrected one (that period) and the tabled one (the tabled period), so their difference at a cycle is
drift_h_2026's. Every predicted primary of the corrected clock that falls in sector 111's public frames (cameras
2-4 to BTJD 4377.69, camera 1 to 4377.57; at least D/2 + 0.1 d inside) is measured: timing/ffi_times.py's
range-read 15 x 15 cutouts of every 200-s frame within the window, 1.5-px aperture minus the median of pixels 5 px
or more away, barycentric times, 30-min bins; a box 0.8 D wide (D the tabled duration) on a linear baseline from
D/2 + 0.05 to D/2 + 0.5 d each side, stepped in 6-min steps over the corrected time +-(|drift| + D) (+-D at least
1 h). The event's time is the deepest box's (by depth over its own noise, z); seen at z >= 5. A trapezoid of free
centre, depth, duration and ingress on a quadratic then refines the time near the box. Offsets are given from both
clocks, with the corrected clock's own error carried to the cycle.
Run from the repository root (network; numpy, scipy, pandas, astropy, tess-point). Writes one-sector-s111.csv and
one-sector-s111-output.txt here."""
import sys, numpy as np, pandas as pd
from scipy.optimize import least_squares
sys.argv = sys.argv[:1]; sys.path.insert(0, 'reviews/duet-findings/timing')
import ffi_times as F
from tess_stars2px import tess_stars2px_function_entry as t2p
HERE = 'reviews/duet-findings/timing/'
OUT = []
def P_(s=''): print(s, flush=True); OUT.append(str(s))

S = pd.read_csv(HERE + 'one-sector-periods.csv'); S = S[np.isfinite(S.P) & np.isfinite(S.T0)]
Bst = pd.read_csv(HERE + 'one-sector-best-periods.csv').set_index('review_id')
acc = pd.read_csv('accepted-systems.csv').set_index('review_id')
lists = {}
def frames(cam, ccd):
    if (cam, ccd) not in lists:
        L = F.listing(111, cam, ccd); lists[(cam, ccd)] = (F.ftime(L[0]), F.ftime(L[-1])) if len(L) else (np.nan, np.nan)
    return lists[(cam, ccd)]


def trapz(x, tc, d, T, f):
    ax = np.abs(x - tc); tau = f * T / 2; y = np.zeros_like(x); y[ax <= T / 2 - tau] = -d
    g = (ax > T / 2 - tau) & (ax < T / 2); y[g] = -d * (T / 2 - ax[g]) / tau; return y


rows = []
for x in S.itertuples():
    rid = x.review_id; ra, dec = acc.loc[rid, 'ra_deg'], acc.loc[rid, 'dec_deg']
    if rid in Bst.index: P, eP, src = Bst.loc[rid, 'P_best'], Bst.loc[rid, 'eP_best'], Bst.loc[rid, 'best_from']
    else: P, eP, src = x.P, x.eP, 'TESS sector'
    D = x.dur_h / 24
    o = t2p([0], [ra], [dec], trySector=111)
    if len(o[3]) == 0: continue
    for cam, ccd, col, row in zip(o[4], o[5], o[6], o[7]):
        lo, hi = frames(int(cam), int(ccd))
        if not np.isfinite(lo): continue
        n0 = np.ceil((lo + D / 2 + 0.1 - x.T0) / P); n1 = np.floor((hi - D / 2 - 0.1 - x.T0) / P)
        if n1 < n0: continue
        preds = [(n, x.T0 + n * P, x.T0 + n * x.P_tab) for n in np.arange(n0, n1 + 1)]
        half = [max(abs(tt - tc) + D, D, 1 / 24) for n, tc, tt in preds]
        wins = [(tc - h - D / 2 - 0.6, tc + h + D / 2 + 0.6) for (n, tc, tt), h in zip(preds, half)]
        d = F.cutout(rid, 111, int(cam), int(ccd), col, row, wins, ra=ra, dec=dec, tag='onesec')
        t, bc, im = d['t'], d['bc'], d['im']; k = np.argsort(t); t, bc, im = t[k], bc[k], im[k]
        tb = t - bc + F.bary(t - bc, ra, dec)
        yy, xg = np.mgrid[:im.shape[1], :im.shape[2]]; rr = np.hypot(xg - float(d['x']), yy - float(d['y']))
        bk = np.median(im[:, rr > 5], axis=1); fl = (im[:, rr <= 1.5] - bk[:, None]).sum(1); ok = np.isfinite(fl) & (fl > 0)
        tb, fl = tb[ok], fl[ok] / np.median(fl[ok]) - 1
        bi = np.floor((tb - tb[0]) / (30 / 1440)).astype(int); cnt = np.bincount(bi); kk = cnt > 0
        ts, ys = np.bincount(bi, tb)[kk] / cnt[kk], np.bincount(bi, fl)[kk] / cnt[kk]
        for (n, tc, tt), h in zip(preds, half):
            best = None
            for off in np.arange(-h, h + 1e-9, 0.1 / 24):
                c = tc + off; a = np.abs(ts - c); inb = a < 0.4 * D; out = (a > D / 2 + 0.05) & (a < max(min(D / 2 + 0.5, 0.25 * P), D / 2 + 0.1))
                if inb.sum() < 2 or (out & (ts < c)).sum() < 3 or (out & (ts > c)).sum() < 3: continue
                q = np.polyfit(ts[out] - c, ys[out], 1); dep = np.polyval(q, 0) - ys[inb].mean()
                sig = np.std(ys[out] - np.polyval(q, ts[out] - c)) / np.sqrt(inb.sum())
                if best is None or dep / sig > best[2]: best = (c, dep, dep / sig)
            if best is None: P_(f'{rid}: primary at {tc:.3f} not covered'); continue
            c0 = best[0]; sel = np.abs(ts - c0) < D / 2 + 0.6; t2, y2 = ts[sel], ys[sel]; tfit = np.nan
            if best[2] >= 5 and len(t2) > 15:
                r = least_squares(lambda p: y2 - np.polyval(p[4:], t2 - c0) - trapz(t2, p[0], p[1], p[2], p[3]), [c0, max(best[1], 1e-3), D, 0.5, 0, 0, 0],
                                  bounds=([c0 - 0.4 * D, 0, 0.3 * D, 0.05, -1, -1, -1], [c0 + 0.4 * D, 1, 2 * D, 1, 1, 1, 1]))
                tfit = r.x[0]
            tm = tfit if np.isfinite(tfit) else c0
            err_h = 24 * abs(n) * eP
            rows.append(dict(review_id=rid, cam=int(cam), ccd=int(ccd), cycle=int(n), P_corrected=P, P_from=src, P_tab=x.P_tab, t_corrected=tc, t_tabled=tt,
                             corrected_err_h=err_h, dur_h=x.dur_h, t_box=c0, t_trap=tfit, z=best[2], depth_ppt=1e3 * best[1],
                             off_corrected_h=24 * (tm - tc), off_tabled_h=24 * (tm - tt), seen=best[2] >= 5))
            P_(f'{rid} (camera {int(cam)}; P {P:.6f} from {src}, tabled {x.P_tab:.6f}; D {x.dur_h:.1f} h): cycle {int(n)}, corrected {tc:.3f} +- {err_h:.1f} h, tabled {tt:.3f} '
               f'({24 * (tt - tc):+.1f} h); eclipse {"seen" if best[2] >= 5 else "not seen"} at {tm:.3f} (z {best[2]:.1f}, {1e3 * best[1]:.1f} ppt): '
               f'{24 * (tm - tc):+.2f} h from the corrected clock, {24 * (tm - tt):+.2f} h from the tabled one')
r = pd.DataFrame(rows); r.to_csv(HERE + 'one-sector-s111.csv', index=False, float_format='%.5f')
g = r[r.seen].groupby('review_id').agg(off_c=('off_corrected_h', 'median'), off_t=('off_tabled_h', 'median'), err=('corrected_err_h', 'median'), dur=('dur_h', 'first'))
g['drift'] = (g.off_c - g.off_t)
big = g[g.drift.abs() > g.dur]
P_(); P_(f'{r.review_id.nunique()} rows with sector-111 primaries, {len(r)} events; eclipse seen in {g.shape[0]} rows.')
P_(f'Where the two clocks differ by more than the eclipse ({len(big)} rows), the eclipse is nearer the corrected clock in {int((big.off_c.abs() < big.off_t.abs()).sum())}: '
   + '; '.join(f'{i} {v.off_c:+.1f} h (tabled {v.off_t:+.1f} h, eclipse {v.dur:.1f} h)' for i, v in big.iterrows()))
P_(f'All seen rows: |offset from the corrected clock| median {np.median(np.abs(g.off_c)):.2f} h; within the eclipse duration in {int((g.off_c.abs() < g.dur / 2).sum())} of {len(g)} '
   f'(half-duration), within half-duration plus 3 x the carried error in {int((g.off_c.abs() < g.dur / 2 + 3 * g.err).sum())}')
open(HERE + 'one-sector-s111-output.txt', 'w').write('\n'.join(OUT) + '\n')
