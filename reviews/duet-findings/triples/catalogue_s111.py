"""The catalogue's eclipses in the first TESS frames taken after the paper: every row of the QLP switch search with a
sector at depth/err >= 8 (switch-search-sectors.csv: the row's refined P_fit, T0 and T14 from QLP) whose predicted
primaries fall in sector 111's single full-frame images public so far (MAST's bucket; cameras 2-4, BTJD 4370.88 to
4374.86 on camera 2 and to 4377.69 on cameras 3-4, 2026 November 26 to December 3).
Light: timing/ffi_times.py's range reads of a 15 x 15 cutout per frame within +-(2.5 T14 + 0.1 d) of each predicted
primary (clipped to the frames), tess-point position refined by a centroid, 1.6-px aperture minus the median of pixels
5 px or more away, barycentric times (BJD TDB). Per event: depth = a line fitted to the light 0.75-2.5 T14 from the
prediction minus the mean of its central half T14 (error from the line's residual rms), and a time from
ffi_times.py's symmetric profile, kept when at least 4 frames lie within 2 profile widths on each side of it.
Each depth is compared with the row's median QLP depth over the search's sectors with depth/err >= 8.
Printed: per event the offset from T0 + nP in minutes and the depth ratio; then the counts.
Run from the repository root (network; numpy, scipy, pandas, astropy, tess-point). Writes catalogue-s111.csv and
catalogue-s111-output.txt."""
import sys, numpy as np, pandas as pd
sys.argv = sys.argv[:1]; sys.path.insert(0, 'reviews/duet-findings/timing')
import ffi_times as F
D = 'reviews/duet-findings/triples/'
OUT = []
def P_(s): print(s, flush=True); OUT.append(s)
s = pd.read_csv(D + 'switch-search-sectors.csv'); s['snr'] = s.depth_ppt / s.err_ppt
good = s[s.snr >= 8]
g = good.groupby('row_id').agg(tic=('tic', 'first'), P=('P_fit', 'first'), T0=('T0', 'first'), T14=('T14_h', 'first'),
                                dep=('depth_ppt', 'median'), nsec=('sector', 'size')).reset_index()
sysc = pd.read_csv('overview/systems.csv').drop_duplicates('review_id').set_index('review_id')
g['ra'] = g.row_id.map(sysc.ra_deg); g['dec'] = g.row_id.map(sysc.dec_deg); g = g.dropna(subset=['ra']).reset_index(drop=True)
tp = F.t2p(np.arange(len(g)), g.ra.values, g.dec.values, trySector=111)
def phot(d, pred, T, R=1.6, fixed=False):
    t, bc, im = d['t'], d['bc'], d['im']; o = np.argsort(t); t, bc, im = t[o], bc[o], im[o]
    yy, xx = np.mgrid[:im.shape[1], :im.shape[2]]; med = np.nanmedian(im, 0); x0, y0 = float(d['x']), float(d['y'])
    w = np.clip(med - np.median(med), 0, None) * (np.hypot(xx - x0, yy - y0) < 1.5)
    x, y = (w * xx).sum() / w.sum(), (w * yy).sum() / w.sum()
    if fixed or np.hypot(x - x0, y - y0) > 1.2: x, y = x0, y0
    r = np.hypot(xx - x, yy - y); sub = im - np.median(im[:, r > 5], axis=1)[:, None, None]
    fl = sub[:, r <= R].sum(1); ok = np.isfinite(fl)
    dt = np.min(np.abs(t[:, None] - pred[None, :]), 1)       # spacecraft time is close enough for a map
    core, ring = dt < T / 4, (dt > 0.75 * T) & (dt < 2.5 * T + 0.1)
    dm = (np.nanmean(sub[ring], 0) - np.nanmean(sub[core], 0)) if core.sum() and ring.sum() else np.zeros(med.shape)
    pk = np.unravel_index(np.nanargmax(dm), dm.shape)
    return t[ok], bc[ok], fl[ok] / np.median(fl[ok]), float(np.hypot(x - x0, y - y0)), float(np.hypot(pk[1] - x, pk[0] - y))

rows = []
for k, cam, ccd, col, row in zip(tp[0], tp[4], tp[5], tp[6], tp[7]):
    r = g.iloc[k]; L = F.listing(111, int(cam), int(ccd))
    if not L: continue
    lo, hi = F.ftime(L[0]), F.ftime(L[-1]); T = r.T14 / 24; w = 2.5 * T + 0.1
    n = np.arange(np.ceil((lo + 0.75 * T + 0.1 - r.T0) / r.P), np.floor((hi - 0.75 * T - 0.1 - r.T0) / r.P) + 1)
    if not len(n): continue
    pred = r.T0 + n * r.P
    try:
        d = F.cutout(r.row_id, 111, int(cam), int(ccd), col, row, [(max(lo, x - w), min(hi, x + w)) for x in pred], ra=r.ra, dec=r.dec, tag='cat')
        tt, bc, fl, mv, dmap = phot(d, pred, T)
        tf, bf, ff, _, _ = phot(d, pred, T, fixed=True); tbf = tf - bf + F.bary(tf - bf, r.ra, r.dec)
    except Exception as e:
        P_(f'{r.row_id}: read failed ({e})'); continue
    tb = tt - bc + F.bary(tt - bc, r.ra, r.dec)
    for m, x in zip(n, pred):
        dt = tb - x; ring = (np.abs(dt) > 0.75 * T) & (np.abs(dt) < 2.5 * T + 0.1); core = np.abs(dt) < T / 4
        nb, na = np.sum(ring & (dt < 0)), np.sum(ring & (dt > 0))
        if core.sum() < 3 or ring.sum() < 10:
            continue
        c = np.polyfit(dt[ring], fl[ring], 1 if min(nb, na) >= 5 else 0); res = fl[ring] - np.polyval(c, dt[ring]); sd = np.std(res)
        dep = (np.polyval(c, dt[core]) - fl[core]).mean(); ed = sd * np.sqrt(1 / core.sum() + 1 / ring.sum())
        dtf = tbf - x; rf = (np.abs(dtf) > 0.75 * T) & (np.abs(dtf) < 2.5 * T + 0.1); cf_ = np.abs(dtf) < T / 4
        cc = np.polyfit(dtf[rf], ff[rf], 1 if min(nb, na) >= 5 else 0); dep_tp = (np.polyval(cc, dtf[cf_]) - ff[cf_]).mean()
        t0 = e0 = np.nan
        win = np.abs(dt) < 2.5 * T + 0.1
        if dep > 5 * ed and nb >= 5 and na >= 5:
            try:
                p, pe, rms = F.fit_events([(tb[win], fl[win])])
                if np.sum((tb > p[2] - 2 * p[0]) & (tb < p[2])) >= 4 and np.sum((tb < p[2] + 2 * p[0]) & (tb > p[2])) >= 4 and abs(p[2] - x) < T:
                    t0, e0 = p[2], pe[2]
            except Exception:
                pass
        rows.append(dict(row_id=r.row_id, tic=int(r.tic), cam=int(cam), ccd=int(ccd), cycle=int(m), pred_btjd=round(x, 5), P=r.P, T14_h=r.T14,
                         qlp_depth_ppt=round(r.dep, 2), centroid_shift_px=round(mv, 2), dip_peak_dist_px=round(dmap, 1), depth_ppt=round(dep * 1e3, 2), err_ppt=round(ed * 1e3, 2), depth_tp_ppt=round(dep_tp * 1e3, 2),
                         ratio=round(dep * 1e3 / r.dep, 3), both_sides=bool(nb >= 5 and na >= 5),
                         t_btjd=round(t0, 5) if t0 == t0 else '', err_min=round(e0 * 1440, 2) if e0 == e0 else '',
                         offset_min=round((t0 - x) * 1440, 1) if t0 == t0 else ''))
o = pd.DataFrame(rows); o.to_csv(D + 'catalogue-s111.csv', index=False)
P_(o.to_string(index=False))
P_(f'{len(o)} events of {o.row_id.nunique()} rows measured')
q = o[o.both_sides]
det = q[q.depth_ppt > 5 * q.err_ppt]
P_(f'both sides covered: {len(q)} events of {q.row_id.nunique()} rows; eclipse at > 5 sigma in {len(det)} of {q.row_id.nunique() and len(q)}')
P_(f'depth ratio (FFI / QLP median), detected events: median {det.ratio.median():.3f}, 10-90% {det.ratio.quantile(.1):.2f}-{det.ratio.quantile(.9):.2f}')
ref = pd.read_csv(D + 'switch-ffi-2026.csv'); ref = ref[ref.kind == 'new'].groupby('row_id').depth.median()
o['ffi2026_depth_ppt'] = o.row_id.map(ref).round(2); o['ratio_2026'] = (o.depth_ppt / o.ffi2026_depth_ppt).round(3)
o['ratio_2026_tp'] = (o.depth_tp_ppt / o.ffi2026_depth_ppt).round(3); o.to_csv(D + 'catalogue-s111.csv', index=False)
gr = o[o.row_id != 'R755'].groupby('row_id')[['ratio_2026', 'ratio_2026_tp']].median().dropna()
P_(f'against the same rows' + "'" + f' 2025-26 FFI-cube depths (switch-ffi-2026.csv), {len(gr)} rows besides R755: median ratio {gr.ratio_2026.median():.3f} '
   f'(10-90% {gr.ratio_2026.quantile(.1):.2f}-{gr.ratio_2026.quantile(.9):.2f}); below 0.8: ' +
   ', '.join(f'{i} {a:.2f} (aperture at tess-point {b:.2f})' for i, a, b in zip(gr.index, gr.ratio_2026, gr.ratio_2026_tp) if a < 0.8))
low = q[q.ratio < 0.25]
P_('below a quarter of the QLP depth: ' + (', '.join(f'{a.row_id} {a.depth_ppt:.1f}+-{a.err_ppt:.1f} (QLP {a.qlp_depth_ppt:.1f})' for a in low.itertuples()) or 'none'))
tq = pd.to_numeric(o.offset_min, errors='coerce'); te = pd.to_numeric(o.err_min, errors='coerce')
P_(f'timed: {tq.notna().sum()}; |offset| median {tq.abs().median():.1f} min; beyond 30 min: ' +
   ', '.join(f'{a} {b:+.0f}+-{c:.0f}' for a, b, c in zip(o.row_id[tq.abs() > 30], tq[tq.abs() > 30], te[tq.abs() > 30])))
open(D + 'catalogue-s111-output.txt', 'w').write('\n'.join(OUT) + '\n')
