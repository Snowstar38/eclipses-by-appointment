"""Equal-dip host rows that Earthshine's parity test could not reach ('too few events'): does every predicted eclipse
at the tabled period appear where the light curve covers it?  A tabled period that is half the true one leaves every
other predicted eclipse missing; a true one leaves none missing.
Run from the repository root:  python3 reviews/duet-findings/host-table/half_period_check.py
Print goes to half-period-check-output.txt and per-epoch results to half-period-epochs.csv next to this script.

Rows: host rows whose period_resolution says 'alternate dips equal', outside the 121-row parity test
(equal-dips-2P-test.csv), with no even/odd counts in earthshine-pop-results-855.csv. Light curves: every SPOC,
TESS-SPOC and QLP light curve on MAST's public AWS bucket (timing/ruwe_all_sectors.py). Each light curve is divided by
a 1.5-d running median. At each predicted time the depth is the mean in a box of half the tabled duration, at the best
offset within +-0.02 d of the ephemeris refitted on the clear eclipses (or the tabled one), minus the median within 1.5 tabled durations outside; an epoch counts only if both halves of
the box have data. Present: depth above half the row's median measured depth. Absent: below a fifth of it and below
3 sigma of the ring scatter, with that sigma below a fifteenth of the reference depth. Needs numpy, pandas, astropy."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, 'reviews/duet-findings/timing')
from ruwe_all_sectors import keys, load, sector
HERE = os.path.dirname(os.path.abspath(__file__))
H = pd.read_csv('reviews/2026-11-23-pipeline-and-survey-review/host-stars.csv').set_index('review_id')
E = pd.read_csv(os.path.join(HERE, 'earthshine-pop-results-855.csv')).drop_duplicates('review_id').set_index('review_id')
T = pd.read_csv(os.path.join(HERE, 'equal-dips-2P-test.csv')).set_index('review_id')
rows = H[H.period_resolution.astype(str).str.contains('alternate dips equal') & ~H.index.isin(T.index)]
rows = rows[E.reindex(rows.index).n_even.isna()]
print(f"Rows: {len(rows)} ({', '.join(rows.index)})\n")

def scan(curves, P, t0, dur, span):
    out = []
    for s, pr, t, y in curves:
        n0, n1 = int(np.ceil((t.min() - t0) / P)), int(np.floor((t.max() - t0) / P))
        for n in range(n0, n1 + 1):
            tc0 = t0 + n * P
            bestd = None
            for off in np.arange(-span, span + 1e-4, 0.005):
                tc = tc0 + off
                a = (t > tc - dur / 4) & (t <= tc); b = (t > tc) & (t < tc + dur / 4)
                ring = (np.abs(t - tc) > dur * 0.75) & (np.abs(t - tc) < 1.5 * dur + 0.1)
                if a.sum() < 2 or b.sum() < 2 or ring.sum() < 6: continue
                dd = np.median(y[ring]) - np.mean(y[a | b])
                if bestd is None or dd > bestd[0]:
                    bestd = (dd, off, np.std(y[ring]) / np.sqrt((a | b).sum()), (a | b).sum())
            if bestd is None: continue
            out.append(dict(sector=s, product=['spoc', 'tess-spoc', 'qlp'][pr], n=n, t_pred=round(tc0, 4),
                            offset_d=round(bestd[1], 3), depth_ppt=round(bestd[0] * 1e3, 2),
                            err_ppt=round(bestd[2] * 1e3, 2), n_core=bestd[3]))
    return pd.DataFrame(out)


recs = []
for rid, r in rows.iterrows():
    P, t0, dur = float(r.adopted_period_days), float(r.adopted_epoch_btjd), float(r.duration_h) / 24
    best = {}
    for k in keys(int(r.tic)):                     # one light curve per sector: SPOC > TESS-SPOC > QLP
        pr = 0 if k.startswith('tess/') else (1 if 'tess-spoc' in k else 2)
        s = sector(k)
        if s not in best or pr < best[s][0]: best[s] = (pr, k)
    curves = []
    for s, (pr, k) in sorted(best.items()):
        d = load(k, raw=True)
        if d is None: continue
        t, f = d
        curves.append((s, pr, t, f / np.array([np.median(f[np.abs(t - x) < 0.75]) for x in t]) - 1))
    if not curves:
        print(f"{rid}: no light curve listed"); continue
    # pass 1: find the eclipses within +-0.1 d of the tabled ephemeris, refit the ephemeris on the clear ones;
    # pass 2: every epoch within +-0.02 d of the refitted ephemeris
    g1 = scan(curves, P, t0, dur, 0.1)
    if len(g1):
        ok = g1[g1.depth_ppt > 0.5 * g1.depth_ppt.max()]
        if ok.n.nunique() >= 2:
            c = np.polyfit(ok.n, ok.t_pred + ok.offset_d, 1); P, t0 = c[0], c[1]
    g = scan(curves, P, t0, dur, 0.02)
    for rec in g.to_dict('records'):
        recs.append(dict(review_id=rid, tic=int(r.tic), P=round(P, 6), **rec))
ep = pd.DataFrame(recs)
out = []
for rid, g in ep.groupby('review_id', sort=False):
    ref = np.median(g.depth_ppt[g.depth_ppt > 0.5 * g.depth_ppt.max()])
    g = g.assign(status=np.where(g.depth_ppt > 0.5 * ref, 'present',
                                 np.where((g.depth_ppt < 0.2 * ref) & (g.depth_ppt < 3 * g.err_ppt) & (g.err_ppt < ref / 15), 'absent', 'unclear')))
    ep.loc[g.index, 'status'] = g.status
    pres, abse = g[g.status == 'present'], g[g.status == 'absent']
    par_p, par_a = set(pres.n % 2), set(abse.n % 2)
    if len(abse) == 0:
        verdict = 'no missing eclipse' + (': alternate eclipses both seen' if len(par_p) == 2 else ': one parity only, untested')
    elif len(par_p) == 1 and par_a and not (par_a & par_p):
        verdict = 'tabled period is half the true one (every other eclipse missing)'
    else:
        verdict = 'missing eclipses at both parities: check'
    out.append(dict(review_id=rid, P_tab=float(rows.loc[rid, 'adopted_period_days']), P_used=g.P.iloc[0], epochs=len(g), present=len(pres), absent=len(abse),
                    unclear=int((g.status == 'unclear').sum()), ref_depth_ppt=round(ref, 1),
                    present_parities=''.join(map(str, sorted(par_p))), absent_parities=''.join(map(str, sorted(par_a))),
                    verdict=verdict))
O = pd.DataFrame(out)
ep.to_csv(os.path.join(HERE, 'half-period-epochs.csv'), index=False)
print(O.to_string(index=False))
print()
for rid in O[O.absent > 0].review_id:
    print(ep[ep.review_id == rid].to_string(index=False)); print()
