"""Eclipse timing of the systems every depth-band sweep left out because the table gives no primary depth: accepted
systems with a tabled period, TESS magnitude < 12.5 and no primary_depth_ppt, observed in three or more TESS sectors
(tess-point, up to sector 110; all of them have four or more spanning 40 or more), and not in etv-summary.csv or any
etv-sweep-*.csv. Same method
as etv_sweep_band10.py (ruwe_all_sectors.run per target; per-sector primary O - C means; sector-level reduced
chi-square about a line and a parabola with a 0.5 min floor; secondary sector means against primary ones, where light
travel gives a slope of +1).
Needs numpy, pandas, astropy, tess-point. Network. Run from the repository root (eight workers):
  python3 reviews/duet-findings/timing/etv_sweep_nodepth.py
Writes timing/etv-sweep-nodepth-sectors.csv, etv-sweep-nodepth.csv and prints the summary kept in etv-sweep-nodepth-output.txt.
"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import etv_sweep_band10 as B
import concurrent.futures as cf
from tess_stars2px import tess_stars2px_function_entry as T2P

OUT = B.OUT; TMAG = 12.5
DONE = ('untimed', 'shallow', 'band30', 'band20', 'band10', 'band05', 'short')


def targets():
    s = pd.read_csv(OUT + 'etv-summary.csv', dtype=str)
    u = pd.concat([pd.read_csv(OUT + f'etv-sweep-{k}.csv', dtype=str) for k in DONE])
    t = pd.read_csv('catalogue/systems-table.csv', dtype=str)
    t = t[~t.tic.isin(set(s.tic)) & ~t.row_id.isin(set(s.tic)) & ~t.row_id.isin(set(u.review_id))]
    for c in ('eclipse_period_d', 'primary_depth_ppt', 'tess_mag', 'ra_deg', 'dec_deg'):
        t[c] = pd.to_numeric(t[c], errors='coerce')
    t = t[t.eclipse_period_d.notna() & (t.tess_mag < TMAG)].copy()
    o = T2P(t.tic.astype(int).values, t.ra_deg.values, t.dec_deg.values)
    sec = pd.DataFrame({'tic': o[0], 's': o[3]}); sec = sec[sec.s <= 110]
    g = sec.groupby('tic').s.agg(lambda x: sorted(set(int(v) for v in x)))
    t['sectors'] = t.tic.astype(int).map(g)
    t = t[t.sectors.notna()]
    n = t.sectors.map(len); sp = t.sectors.map(lambda x: x[-1] - x[0])
    return t[(n >= 3) & t.primary_depth_ppt.isna()]


def main(workers=8):
    t = targets()
    print(f'{len(t)} targets: accepted, not timed before, period tabled, no tabled depth, Tmag < {TMAG}, '
          f'3+ sectors')
    rows, secs = [], []
    with cf.ProcessPoolExecutor(workers) as ex:
        for rid, res, note in ex.map(B.one, [r for _, r in t.iterrows()]):
            if res is None:
                rows.append(dict(review_id=rid, note=note)); print(f'  {rid}: {note}', flush=True); continue
            small, eph, nev = res; secs.append(small)
            sm = small[small.kind == 'pri']; n = len(sm)
            if n < 3:
                rows.append(dict(review_id=rid, n_sectors=n, n_events=nev, P_fit=eph['P'], note='fewer than 3 sectors timed'))
                print(f'  {rid}: {n} sectors timed', flush=True); continue
            c1, d1, _ = B.U.chi_fit(sm, 1); c2, d2, cq = B.U.chi_fit(sm, 2) if n >= 4 else (np.nan, 0, [0, 0, 0])
            oc = sm.oc_min.values; med = np.median(oc)
            lone = n >= 4 and any(abs(oc[i] - med) > 10 and abs(oc[i - 1] - med) < 3 and abs(oc[i + 1] - med) < 3 for i in range(1, n - 1))
            sl, nb = B.slope(small)
            rows.append(dict(review_id=rid, n_sectors=n, n_events=nev, P_fit=eph['P'], span_yr=(sm.btjd.max() - sm.btjd.min()) / 365.25,
                             range_min=float(oc.max() - oc.min()), median_err_min=float(np.median(sm.err_min)),
                             chi2r_lin=c1 / max(d1, 1), chi2r_quad=c2 / max(d2, 1) if d2 else np.nan,
                             quad_coef_min=float(cq[2]) if n >= 4 else np.nan, lone_jump=bool(lone),
                             sec_vs_pri_slope=sl, n_both=nb, note=''))
            print(f'  {rid}: {n} sectors, O-C range {oc.max()-oc.min():.1f} min, reduced chi2 line {c1/max(d1,1):.1f}'
                  + (f', parabola {c2/max(d2,1):.1f}' if d2 else '') + (f', sec/pri slope {sl:+.2f} ({nb})' if nb >= 3 else ''), flush=True)
    S = pd.concat(secs); S.to_csv(OUT + 'etv-sweep-nodepth-sectors.csv', index=False, float_format='%.6g')
    D = pd.DataFrame(rows); D.to_csv(OUT + 'etv-sweep-nodepth.csv', index=False, float_format='%.6g')
    ok = D[D.chi2r_lin.notna()]
    print(f'\ntimed in 3+ sectors: {len(ok)}; sector-level reduced chi2 (0.5 min floor) about a line > 5: '
          f'{(ok.chi2r_lin > 5).sum()}, > 20: {(ok.chi2r_lin > 20).sum()}')
    cand = ok[(ok.chi2r_lin > 5)].sort_values('chi2r_lin', ascending=False)
    print('\nreduced chi2 > 5 about a line:')
    print(cand[['review_id', 'n_sectors', 'span_yr', 'range_min', 'median_err_min', 'chi2r_lin', 'chi2r_quad', 'lone_jump',
                'sec_vs_pri_slope', 'n_both']].round(2).to_string(index=False))


if __name__ == '__main__':
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 8)
