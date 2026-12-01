"""Eclipse timing of the next band of accepted systems the timing survey never timed: primaries of 40-100 ppt at TESS
magnitude < 12.5, and primaries of 100 ppt or more at 12.5-13.5 (the band below etv_sweep_untimed.py's cut), with a
tabled period and four or more TESS sectors (tess-point, up to sector 110) spanning 40 sectors or more, whose TIC is
not in etv-summary.csv. Method, products, clock rules and statistics are etv_sweep_untimed.py's (it is imported).
Needs numpy, pandas, astropy, tess-point. Network. Run from the repository root (about an hour, eight workers):
  python3 reviews/duet-findings/timing/etv_sweep_shallow.py
Writes timing/etv-sweep-shallow-sectors.csv, etv-sweep-shallow.csv and etv-sweep-shallow-output.txt."""
import os, sys, io, contextlib, concurrent.futures as cf
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import etv_sweep_untimed as U
from tess_stars2px import tess_stars2px_function_entry as T2P
OUT = U.OUT


def targets():
    s = pd.read_csv(OUT + 'etv-summary.csv', dtype=str); timed = set(s.tic)
    t = pd.read_csv('catalogue/systems-table.csv', dtype=str)
    t = t[~t.tic.isin(timed) & ~t.row_id.isin(timed)]
    for c in ('eclipse_period_d', 'primary_depth_ppt', 'tess_mag', 'ra_deg', 'dec_deg'):
        t[c] = pd.to_numeric(t[c], errors='coerce')
    t = t[t.eclipse_period_d.notna()].copy()
    o = T2P(t.tic.astype(int).values, t.ra_deg.values, t.dec_deg.values)
    sec = pd.DataFrame({'tic': o[0], 's': o[3]}); sec = sec[sec.s <= 110]
    g = sec.groupby('tic').s.agg(lambda x: sorted(set(int(v) for v in x)))
    t['sectors'] = t.tic.astype(int).map(g); t = t[t.sectors.notna()]
    t = t[(t.sectors.map(len) >= 4) & (t.sectors.map(lambda x: x[-1] - x[0]) >= 40)]
    band = ((t.primary_depth_ppt >= 40) & (t.primary_depth_ppt < 100) & (t.tess_mag < 12.5)) | \
           ((t.primary_depth_ppt >= 100) & (t.tess_mag >= 12.5) & (t.tess_mag < 13.5))
    return t[band]


def main():
    t = targets(); log = io.StringIO()
    def pr(s):
        print(s, flush=True); print(s, file=log)
    pr(f'{len(t)} targets: accepted, not in etv-summary.csv, period tabled, >= 4 sectors spanning >= 40; '
       f'depth 40-100 ppt at Tmag < 12.5, or >= 100 ppt at Tmag 12.5-13.5')
    rows, secs = [], []
    with cf.ProcessPoolExecutor(8) as ex:
        for rid, res, note in ex.map(U.one, [r for _, r in t.iterrows()]):
            if res is None:
                rows.append(dict(review_id=rid, note=note)); pr(f'  {rid}: {note}'); continue
            sm, eph, nev = res; secs.append(sm); n = len(sm)
            if n < 3:
                rows.append(dict(review_id=rid, n_sectors=n, n_events=nev, P_fit=eph['P'], note='fewer than 3 sectors timed'))
                pr(f'  {rid}: {n} sectors timed'); continue
            c1, d1, _ = U.chi_fit(sm, 1); c2, d2, cq = U.chi_fit(sm, 2) if n >= 4 else (np.nan, 0, [0, 0, 0])
            oc = sm.oc_min.values; med = np.median(oc)
            lone = n >= 4 and any(abs(oc[i] - med) > 10 and abs(oc[i - 1] - med) < 3 and abs(oc[i + 1] - med) < 3 for i in range(1, n - 1))
            rows.append(dict(review_id=rid, n_sectors=n, n_events=nev, P_fit=eph['P'], span_yr=(sm.btjd.max() - sm.btjd.min()) / 365.25,
                             range_min=float(oc.max() - oc.min()), chi2r_lin=c1 / max(d1, 1), chi2r_quad=c2 / max(d2, 1) if d2 else np.nan,
                             lone_jump=bool(lone), sec_snr=eph['sec_snr'], note=''))
            pr(f'  {rid}: {n} sectors, O-C range {oc.max()-oc.min():.1f} min, reduced chi2 line {c1/max(d1,1):.1f}'
               + (f', parabola {c2/max(d2,1):.1f}' if d2 else ''))
    S = pd.concat(secs); S.to_csv(OUT + 'etv-sweep-shallow-sectors.csv', index=False, float_format='%.6g')
    D = pd.DataFrame(rows); D.to_csv(OUT + 'etv-sweep-shallow.csv', index=False, float_format='%.6g')
    ok = D[D.chi2r_lin.notna()]
    pr(f'\ntimed in 3+ sectors: {len(ok)}; sector-level reduced chi2 (0.5 min floor) about a line > 5: {(ok.chi2r_lin > 5).sum()}, > 20: {(ok.chi2r_lin > 20).sum()}')
    pr('\nreduced chi2 > 5 about a line:')
    pr(ok[ok.chi2r_lin > 5].sort_values('chi2r_lin', ascending=False)[['review_id', 'n_sectors', 'span_yr', 'range_min', 'chi2r_lin', 'chi2r_quad', 'lone_jump']].round(2).to_string(index=False))
    open(OUT + 'etv-sweep-shallow-output.txt', 'w').write(log.getvalue())


if __name__ == '__main__':
    main()
