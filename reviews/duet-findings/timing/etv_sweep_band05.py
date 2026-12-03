"""Eclipse timing of the band below etv_sweep_band10.py: accepted systems with a primary shallower than 10 ppt at TESS magnitude
< 12.5, a tabled period and four or more TESS sectors (tess-point, up to sector 110) spanning 40 sectors or more, not
in etv-summary.csv, etv-sweep-untimed.csv, etv-sweep-shallow.csv, etv-sweep-band30.csv, etv-sweep-band20.csv or etv-sweep-band10.csv. Same method as etv_sweep_untimed.py (ruwe_all_sectors.run per target; per-sector primary
O - C means; sector-level reduced chi-square about a line and a parabola with a 0.5 min floor; lone-sector jumps
flagged), and also the secondary sector means where the template has a secondary, so that a candidate can be checked
for both eclipses moving together (light travel) or apart (apsidal motion, spots).
Needs numpy, pandas, astropy, tess-point. Network. Run from the repository root (one to two hours, eight workers):
  python3 reviews/duet-findings/timing/etv_sweep_band05.py
Writes timing/etv-sweep-band05-sectors.csv (sector means, both kinds), etv-sweep-band05.csv (one row per target)
and prints the summary kept in etv-sweep-band05-output.txt.
"""
import os, sys, io, contextlib, concurrent.futures as cf
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ruwe_all_sectors as R
import etv_sweep_untimed as U
from tess_stars2px import tess_stars2px_function_entry as T2P

OUT = 'reviews/duet-findings/timing/'
LO, HI, TMAG = 0.0, 10.0, 12.5


def targets():
    s = pd.read_csv(OUT + 'etv-summary.csv', dtype=str); u = pd.concat([pd.read_csv(OUT + f, dtype=str) for f in ('etv-sweep-untimed.csv', 'etv-sweep-shallow.csv', 'etv-sweep-band30.csv', 'etv-sweep-band20.csv', 'etv-sweep-band10.csv')])
    t = pd.read_csv('catalogue/systems-table.csv', dtype=str)
    t = t[~t.tic.isin(set(s.tic)) & ~t.row_id.isin(set(s.tic)) & ~t.row_id.isin(set(u.review_id))]
    for c in ('eclipse_period_d', 'primary_depth_ppt', 'tess_mag', 'ra_deg', 'dec_deg'):
        t[c] = pd.to_numeric(t[c], errors='coerce')
    t = t[t.eclipse_period_d.notna()].copy()
    o = T2P(t.tic.astype(int).values, t.ra_deg.values, t.dec_deg.values)
    sec = pd.DataFrame({'tic': o[0], 's': o[3]}); sec = sec[sec.s <= 110]
    g = sec.groupby('tic').s.agg(lambda x: sorted(set(int(v) for v in x)))
    t['sectors'] = t.tic.astype(int).map(g)
    t = t[t.sectors.notna()]
    t = t[(t.sectors.map(len) >= 4) & (t.sectors.map(lambda x: x[-1] - x[0]) >= 40)
          & (t.primary_depth_ppt >= LO) & (t.primary_depth_ppt < HI) & (t.tess_mag < TMAG)]
    return t


def one(row):
    rid, tic, P = row.row_id, int(row.tic), float(row.eclipse_period_d)
    try:
        ks = U.keys_in(tic, row.sectors)
        R.keys = lambda _t, _k=ks: _k
        with contextlib.redirect_stdout(io.StringIO()):
            ev, eph = R.run(rid, tic, P)
        if ev is None:
            return rid, None, 'no light curves or no events'
        sm = R.sector_means(ev).sort_values('btjd')
        sm.insert(0, 'review_id', rid)
        return rid, (sm, eph, len(ev)), ''
    except Exception as x:
        return rid, None, f'error: {x}'


def slope(sm):
    """Slope of secondary against primary sector means, over sectors with both (light travel gives +1)."""
    p = sm[sm.kind == 'pri'].set_index('sector'); s = sm[sm.kind == 'sec'].set_index('sector')
    j = p.index.intersection(s.index)
    if len(j) < 3:
        return np.nan, len(j)
    x, y = p.loc[j, 'oc_min'].values, s.loc[j, 'oc_min'].values
    if np.ptp(x) < 1e-6:
        return np.nan, len(j)
    return float(np.polyfit(x, y, 1)[0]), len(j)


def main(workers=8):
    t = targets()
    print(f'{len(t)} targets: accepted, not timed before, period tabled, depth {LO:.0f}-{HI:.0f} ppt, Tmag < {TMAG}, '
          f'>= 4 sectors spanning >= 40')
    rows, secs = [], []
    with cf.ProcessPoolExecutor(workers) as ex:
        for rid, res, note in ex.map(one, [r for _, r in t.iterrows()]):
            if res is None:
                rows.append(dict(review_id=rid, note=note)); print(f'  {rid}: {note}', flush=True); continue
            small, eph, nev = res; secs.append(small)
            sm = small[small.kind == 'pri']; n = len(sm)
            if n < 3:
                rows.append(dict(review_id=rid, n_sectors=n, n_events=nev, P_fit=eph['P'], note='fewer than 3 sectors timed'))
                print(f'  {rid}: {n} sectors timed', flush=True); continue
            c1, d1, _ = U.chi_fit(sm, 1); c2, d2, cq = U.chi_fit(sm, 2) if n >= 4 else (np.nan, 0, [0, 0, 0])
            oc = sm.oc_min.values; med = np.median(oc)
            lone = n >= 4 and any(abs(oc[i] - med) > 10 and abs(oc[i - 1] - med) < 3 and abs(oc[i + 1] - med) < 3 for i in range(1, n - 1))
            sl, nb = slope(small)
            rows.append(dict(review_id=rid, n_sectors=n, n_events=nev, P_fit=eph['P'], span_yr=(sm.btjd.max() - sm.btjd.min()) / 365.25,
                             range_min=float(oc.max() - oc.min()), median_err_min=float(np.median(sm.err_min)),
                             chi2r_lin=c1 / max(d1, 1), chi2r_quad=c2 / max(d2, 1) if d2 else np.nan,
                             quad_coef_min=float(cq[2]) if n >= 4 else np.nan, lone_jump=bool(lone),
                             sec_vs_pri_slope=sl, n_both=nb, note=''))
            print(f'  {rid}: {n} sectors, O-C range {oc.max()-oc.min():.1f} min, reduced chi2 line {c1/max(d1,1):.1f}'
                  + (f', parabola {c2/max(d2,1):.1f}' if d2 else '') + (f', sec/pri slope {sl:+.2f} ({nb})' if nb >= 3 else ''), flush=True)
    S = pd.concat(secs); S.to_csv(OUT + 'etv-sweep-band05-sectors.csv', index=False, float_format='%.6g')
    D = pd.DataFrame(rows); D.to_csv(OUT + 'etv-sweep-band05.csv', index=False, float_format='%.6g')
    ok = D[D.chi2r_lin.notna()]
    print(f'\ntimed in 3+ sectors: {len(ok)}; sector-level reduced chi2 (0.5 min floor) about a line > 5: '
          f'{(ok.chi2r_lin > 5).sum()}, > 20: {(ok.chi2r_lin > 20).sum()}')
    cand = ok[(ok.chi2r_lin > 5)].sort_values('chi2r_lin', ascending=False)
    print('\nreduced chi2 > 5 about a line:')
    print(cand[['review_id', 'n_sectors', 'span_yr', 'range_min', 'median_err_min', 'chi2r_lin', 'chi2r_quad', 'lone_jump',
                'sec_vs_pri_slope', 'n_both']].round(2).to_string(index=False))


if __name__ == '__main__':
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 8)
