"""Host rows with few eclipses (n_events_prim <= 8): does every predicted eclipse at the tabled ephemeris appear where
a TESS light curve covers it?  A missing one means the period (or its cycle count across gaps) is wrong.
Run from the repository root:  python3 reviews/duet-findings/host-table/sparse_rows_check.py
Print goes to sparse-rows-check-output.txt, per-epoch results to sparse-rows-epochs.csv next to this script.

Same test as half_period_check.py (box of half the tabled duration; ephemeris refitted on the clear eclipses found
within +-0.1 d, then every epoch within +-0.02 d; present above half the row's reference depth, absent below a fifth of
it and 3 sigma, with sigma below a fifteenth of it), on one light curve per sector (SPOC > TESS-SPOC > QLP), QUALITY = 0,
divided by a 1.5-d running median computed on a 0.05-d grid. Rows whose eclipses are all absent or unclear are listed
as 'no reference' (eclipse too shallow for one light curve, or ephemeris off by more than 0.1 d). Needs numpy, pandas,
astropy."""
import os, sys, concurrent.futures as cf
import numpy as np, pandas as pd
sys.path.insert(0, 'reviews/duet-findings/timing')
from ruwe_all_sectors import keys, load, sector
HERE = os.path.dirname(os.path.abspath(__file__))
H = pd.read_csv('reviews/2026-11-23-pipeline-and-survey-review/host-stars.csv').set_index('review_id')
rows = H[H.n_events_prim <= 8]


def flat(t, f):
    g = np.arange(t.min(), t.max() + 0.05, 0.05)
    med = np.array([np.median(f[np.abs(t - x) < 0.75]) if np.any(np.abs(t - x) < 0.75) else np.nan for x in g])
    ok = np.isfinite(med)
    return f / np.interp(t, g[ok], med[ok]) - 1


def scan(curves, P, t0, dur, span):
    out = []
    for s, pr, t, y in curves:
        for n in range(int(np.ceil((t.min() - t0) / P)), int(np.floor((t.max() - t0) / P)) + 1):
            tc0 = t0 + n * P; bestd = None
            for off in np.arange(-span, span + 1e-4, 0.005):
                tc = tc0 + off
                a = (t > tc - dur / 4) & (t <= tc); b = (t > tc) & (t < tc + dur / 4)
                ring = (np.abs(t - tc) > dur * 0.75) & (np.abs(t - tc) < 1.5 * dur + 0.1)
                if a.sum() < 2 or b.sum() < 2 or ring.sum() < 6: continue
                dd = np.median(y[ring]) - np.mean(y[a | b])
                if bestd is None or dd > bestd[0]:
                    bestd = (dd, off, np.std(y[ring]) / np.sqrt((a | b).sum()), int((a | b).sum()))
            if bestd is not None:
                out.append(dict(sector=s, product=['spoc', 'tess-spoc', 'qlp'][pr], n=n, t_pred=round(tc0, 4),
                                offset_d=round(bestd[1], 3), depth_ppt=round(bestd[0] * 1e3, 2),
                                err_ppt=round(bestd[2] * 1e3, 2), n_core=bestd[3]))
    return pd.DataFrame(out)


def one(rid):
    r = H.loc[rid]
    P, t0, dur = float(r.adopted_period_days), float(r.adopted_epoch_btjd), max(float(r.duration_h), 1.0) / 24
    best = {}
    for k in keys(int(r.tic)):
        pr = 0 if k.startswith('tess/') else (1 if 'tess-spoc' in k else 2)
        s = sector(k)
        if s not in best or pr < best[s][0]: best[s] = (pr, k)
    curves = []
    for s, (pr, k) in sorted(best.items()):
        d = load(k, raw=True)
        if d is not None: curves.append((s, pr, d[0], flat(*d)))
    if not curves: return rid, None
    g1 = scan(curves, P, t0, dur, 0.1)
    if len(g1):
        ok = g1[g1.depth_ppt > 0.5 * g1.depth_ppt.max()]
        if ok.n.nunique() >= 2:
            c = np.polyfit(ok.n, ok.t_pred + ok.offset_d, 1); P, t0 = c[0], c[1]
    g = scan(curves, P, t0, dur, 0.02)
    g.insert(0, 'review_id', rid); g.insert(1, 'P_used', round(P, 6))
    return rid, g


with cf.ThreadPoolExecutor(4) as ex:
    res = dict(ex.map(one, rows.index))
ep = pd.concat([g for g in res.values() if g is not None and len(g)], ignore_index=True)
out = []
for rid in rows.index:
    g = ep[ep.review_id == rid]
    if not len(g):
        out.append(dict(review_id=rid, verdict='no light curve or no covered epoch')); continue
    pos = g.depth_ppt[g.depth_ppt > 0.5 * g.depth_ppt.max()]
    ref = np.median(pos)
    st = np.where(g.depth_ppt > 0.5 * ref, 'present',
                  np.where((g.depth_ppt < 0.2 * ref) & (g.depth_ppt < 3 * g.err_ppt) & (g.err_ppt < ref / 15), 'absent', 'unclear'))
    ep.loc[g.index, 'status'] = st
    pres, abse = g[st == 'present'], g[st == 'absent']
    if ref < 3 * np.median(g.err_ppt) or len(pres) == 0:
        v = 'no reference'
    elif len(abse) == 0:
        v = 'no missing eclipse'
    elif set(pres.n % 2) and set(abse.n % 2) and not (set(pres.n % 2) & set(abse.n % 2)) and len(set(pres.n % 2)) == 1:
        v = 'every other eclipse missing'
    else:
        v = 'missing eclipses: check'
    out.append(dict(review_id=rid, P_tab=float(H.loc[rid, 'adopted_period_days']), P_used=g.P_used.iloc[0], epochs=len(g),
                    present=len(pres), absent=len(abse), unclear=int((st == 'unclear').sum()), ref_depth_ppt=round(ref, 1), verdict=v))
O = pd.DataFrame(out)
ep.to_csv(os.path.join(HERE, 'sparse-rows-epochs.csv'), index=False)
print(f"Rows with n_events_prim <= 8: {len(rows)}\n")
print(O.verdict.value_counts().to_string()); print()
print(O[O.verdict.isin(['every other eclipse missing', 'missing eclipses: check'])].to_string(index=False)); print()
for rid in O[O.verdict.isin(['every other eclipse missing', 'missing eclipses: check'])].review_id:
    print(ep[ep.review_id == rid].to_string(index=False)); print()
print("no reference:", ", ".join(O[O.verdict == 'no reference'].review_id))
