"""The same in-sector period test as one_sector_periods.py for the catalogue rows outside the host table
(catalogue/systems-table.csv, not in host-table/earthshine-pop-results-855.csv) that tess-point puts in exactly one
sector through 98 (2018-2025), with the tabled primary duration for the timing window. Same two-pass timing and
straight ephemeris; the tabled period's offset in sigma and its misplacement of the 2026-12-10 primary (BTJD 4384.5).
Run from the repository root:  python3 reviews/duet-findings/timing/one_sector_catalogue.py
Writes timing/one-sector-catalogue.csv, prints to timing/one-sector-catalogue-output.txt. Needs numpy, pandas, astropy,
tess-point. Network on first run."""
import os, sys, io
import numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
from tess_stars2px import tess_stars2px_function_entry as t2p
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from one_sector_periods import one
HERE = os.path.dirname(os.path.abspath(__file__))

if __name__ == '__main__':
    c = pd.read_csv('catalogue/systems-table.csv')
    h = pd.read_csv('reviews/duet-findings/host-table/earthshine-pop-results-855.csv')
    c = c[~c.row_id.isin(h.review_id) & c.eclipse_period_d.notna() & c.ra_deg.notna()].reset_index(drop=True)
    r = t2p(np.arange(len(c)), c.ra_deg.values, c.dec_deg.values)
    s = pd.DataFrame({'i': r[0], 's': r[3]}); s = s[(s.s > 0) & (s.s <= 98)]
    c = c.loc[s.groupby('i').s.nunique().pipe(lambda x: x[x == 1]).index]
    dur = pd.to_numeric(c.primary_duration_h.astype(str).str.replace('~', '').str.split('–').str[0], errors='coerce')
    rows = list(zip(c.row_id, c.tic, c.eclipse_period_d.astype(float), dur))
    with ProcessPoolExecutor(8) as ex:
        R = pd.DataFrame(list(ex.map(one, rows)))
    R['tier'] = c.set_index('row_id').confidence.reindex(R.review_id).values
    R['z_tab'] = (R.P_tab - R.P) / R.eP
    n = np.round((4384.5 - R.T0) / R.P)
    R['drift_h_2026'] = (R.P_tab - R.P) * n * 24; R['own_err_h_2026'] = R.eP * n * 24; R['dur_h'] = R.half * 2 * R.P_tab * 24
    R.round(7).to_csv(os.path.join(HERE, 'one-sector-catalogue.csv'), index=False)
    out = io.StringIO()
    def pr(*a):
        print(*a); print(*a, file=out)
    ok = R[R.P.notna()]
    far = ok[(ok.drift_h_2026.abs() > ok.dur_h) & (ok.drift_h_2026.abs() > 3 * ok.own_err_h_2026)]
    pr(f"{len(R)} catalogue rows outside the host table in one sector through 98 ({R.tier.value_counts().to_dict()}); {len(ok)} timed")
    pr(f"tabled period beyond 3 sigma: {(ok.z_tab.abs() > 3).sum()}, beyond 5: {(ok.z_tab.abs() > 5).sum()}; misplaces the 2026-12-10 primary "
       f"by more than its duration and 3x the sector period's carried error: {len(far)}")
    pr(ok.sort_values('z_tab', key=abs, ascending=False)[['review_id', 'tier', 'sector', 'product', 'n', 'P_tab', 'P', 'eP', 'z_tab',
       'drift_h_2026', 'own_err_h_2026', 'dur_h']].round(6).to_string(index=False))
    pr("\nnot timed:", R[R.P.isna()][['review_id', 'n', 'note']].to_dict('records'))
    open(os.path.join(HERE, 'one-sector-catalogue-output.txt'), 'w').write(out.getvalue())
