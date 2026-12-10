"""Best periods for the single-sector host rows whose tabled period disagrees with their own TESS sector (|z| > 3 in
timing/one-sector-periods.csv), with every independent check side by side:
- fold scatter: the in-eclipse scatter about a 60-bin fold (+-3 half-widths) of the sector at each period; a wrong
  period smears the eclipse and raises it;
- Gaia DR4 velocity orbits (reviews/2026-12-10-earthshine-dr4-p-or-2p/dr4-p-or-2p.csv);
- ZTF 2018-2025 anchored on the TESS epoch (timing/one-sector-ztf-periods.csv, one_sector_ztf.py).
The best period is ZTF's where it exists (six-year baseline), else TESS and DR4 weighted, else the sector's own.
Hours: how far the tabled period puts the primary from the best period's prediction on 2026-12-10 (BTJD 4384.5),
against the eclipse's duration and the best period's own carried error.
Run from the repository root:  python3 reviews/duet-findings/timing/one_sector_summary.py
Writes timing/one-sector-best-periods.csv, prints to timing/one-sector-summary-output.txt. Needs numpy, pandas, astropy."""
import os, sys, io
import numpy as np, pandas as pd
sys.path.insert(0, 'reviews/duet-findings/timing')
from two_eclipse_tools import load_all
H = 'reviews/duet-findings/timing/'
a = pd.read_csv(H + 'one-sector-periods.csv')
okrows = a[a.P.notna()]
a = okrows[okrows.z_tab.abs() > 3].copy()
d4 = pd.read_csv('reviews/2026-12-10-earthshine-dr4-p-or-2p/dr4-p-or-2p.csv').set_index('review_id')
zt = pd.read_csv(H + 'one-sector-ztf-periods.csv').set_index('review_id')


def scatter(t, f, P, T0, h):
    ph = ((t - T0) / P + 0.5) % 1 - 0.5; m = np.abs(ph) < 3 * h
    i = np.digitize(ph[m], np.linspace(-3 * h, 3 * h, 61)); x = f[m]; s = n = 0
    for j in np.unique(i):
        y = x[i == j]
        if len(y) > 1: s += np.sum((y - y.mean()) ** 2); n += len(y) - 1
    return np.sqrt(s / n) * 1e3


R = []
for r in a.itertuples():
    D = load_all(int(r.tic)); t, f = D[[k for k in D if k[1] == r.product][0]]; g = np.isfinite(f); t, f = t[g], f[g]
    row = dict(review_id=r.review_id, sector=int(r.sector), n_primaries=int(r.n), P_tab=r.P_tab, P_sector=r.P, eP_sector=r.eP,
               z_tab=r.z_tab, scatter_tab_ppt=scatter(t, f, r.P_tab, r.T0, r.half), scatter_sector_ppt=scatter(t, f, r.P, r.T0, r.half))
    if r.review_id in d4.index and abs(d4.loc[r.review_id, 'period'] / r.P - 1) < 0.01:
        row.update(P_dr4=d4.loc[r.review_id, 'period'], eP_dr4=d4.loc[r.review_id, 'period_error'])
    if r.review_id in zt.index:
        row.update(P_ztf=zt.loc[r.review_id, 'P_ztf'], eP_ztf=zt.loc[r.review_id, 'eP_ztf'])
    if 'P_ztf' in row:
        row.update(P_best=row['P_ztf'], eP_best=row['eP_ztf'], best_from='ZTF')
    elif 'P_dr4' in row:
        w = np.array([r.eP ** -2, row['eP_dr4'] ** -2])
        row.update(P_best=(w[0] * r.P + w[1] * row['P_dr4']) / w.sum(), eP_best=w.sum() ** -0.5, best_from='TESS + DR4')
    else:
        row.update(P_best=r.P, eP_best=r.eP, best_from='TESS sector')
    n = round((4384.5 - r.T0) / row['P_best'])
    row.update(T0_btjd=r.T0, dur_h=r.dur_h, miss_h_2026=(r.P_tab - row['P_best']) * n * 24, best_err_h_2026=row['eP_best'] * n * 24)
    R.append(row)
R = pd.DataFrame(R).sort_values('miss_h_2026', key=abs, ascending=False)
R.round(7).to_csv(H + 'one-sector-best-periods.csv', index=False)
out = io.StringIO()
def pr(*x):
    print(*x); print(*x, file=out)
sm = R.scatter_sector_ppt < 0.97 * R.scatter_tab_ppt
pr(f"{len(okrows)} single-sector rows timed; {len(R)} with the tabled period beyond 3 sigma of the sector's own")
pr(f"fold scatter lower at the sector's period in {sm.sum()} of {len(R)}; equal within 3% in {(~sm).sum()}: {list(R[~sm].review_id)}")
both = R[R.P_dr4.notna()] if 'P_dr4' in R else R.iloc[:0]
pr(f"DR4 velocity period on the same scale: {len(both)}; sector minus DR4: "
   + ', '.join(f"{x.review_id} {(x.P_sector - x.P_dr4) / np.hypot(x.eP_sector, x.eP_dr4):+.1f} sigma" for x in both.itertuples()))
zz = R[R.P_ztf.notna()]
pr(f"ZTF period: {len(zz)}; sector minus ZTF: " + ', '.join(f"{x.review_id} {(x.P_sector - x.P_ztf) / np.hypot(x.eP_sector, x.eP_ztf):+.1f}" for x in zz.itertuples())
   + f"; tabled minus ZTF: " + ', '.join(f"{x.review_id} {(x.P_tab - x.P_ztf) / x.eP_ztf:+.0f}" for x in zz.itertuples()))
far = R[(R.miss_h_2026.abs() > R.dur_h) & (R.miss_h_2026.abs() > 3 * R.best_err_h_2026)]
pr(f"tabled period misplaces the 2026-12-10 primary by more than its duration (and 3x the best period's carried error): {len(far)}")
pr(R[['review_id', 'sector', 'n_primaries', 'P_tab', 'P_best', 'eP_best', 'best_from', 'z_tab', 'scatter_tab_ppt', 'scatter_sector_ppt',
      'miss_h_2026', 'best_err_h_2026', 'dur_h']].round({'P_best': 6, 'eP_best': 6, 'z_tab': 1, 'scatter_tab_ppt': 2, 'scatter_sector_ppt': 2,
      'miss_h_2026': 1, 'best_err_h_2026': 1, 'dur_h': 1}).to_string(index=False))
open(H + 'one-sector-summary-output.txt', 'w').write(out.getvalue())

# Control: host rows with more sectors, whose period the timing sweeps fitted (timing/etv-sweep-*.csv, P_fit within 1%
# of the tabled period); drift of the tabled ephemeris (host-stars.csv epoch) against that fit by 2026-12-10.
import glob
S = pd.concat([pd.read_csv(f)[['review_id', 'P_fit', 'n_sectors']] for f in sorted(glob.glob(H + 'etv-sweep-*.csv'))
               if not f.endswith('-sectors.csv') and 'P_fit' in pd.read_csv(f, nrows=0).columns]).drop_duplicates('review_id')
hs = pd.read_csv('reviews/2026-11-23-pipeline-and-survey-review/host-stars.csv').set_index('review_id')
ep = pd.read_csv('reviews/duet-findings/host-table/earthshine-pop-results-855.csv').set_index('review_id')
S = S[S.review_id.isin(hs.index)].set_index('review_id')
S['P_tab'] = hs.adopted_period_days; S['T0'] = hs.adopted_epoch_btjd; S['T14'] = ep.T14_fit_h
S = S[(S.P_fit / S.P_tab - 1).abs() < 0.01]
S['drift_h'] = (S.P_tab - S.P_fit) * (4384.5 - S.T0) / S.P_tab * 24
x = S[S.drift_h.abs() > S.T14 / 2]
pr(f"\ncontrol: {len(S)} host rows with a sweep-fitted period; the tabled ephemeris strays by more than half the eclipse's "
   f"duration by 2026-12-10 for {len(x)}: " + ', '.join(f"{i} ({r.drift_h:+.1f} h, T14 {r.T14} h, {int(r.n_sectors)} sectors)" for i, r in x.iterrows()))
open(H + 'one-sector-summary-output.txt', 'w').write(out.getvalue())

# Inside the sector: how far the tabled period moves the eclipse across the cycles actually timed.
okrows = okrows.assign(sector_drift_min=(okrows.P_tab - okrows.P).abs() * okrows.span_cycles * 1440)
fl = okrows[okrows.z_tab.abs() > 3]
pr(f"\ninside the sector, the tabled period moves the eclipse across the timed cycles by {fl.sector_drift_min.min():.0f}-"
   f"{fl.sector_drift_min.max():.0f} min (median {fl.sector_drift_min.median():.0f}) for the {len(fl)} rows beyond 3 sigma, "
   f"against eclipses of {fl.dur_h.min():.1f}-{fl.dur_h.max():.1f} h; " + ', '.join(f"{r.review_id} {r.sector_drift_min:.0f}" for r in fl.sort_values('sector_drift_min').itertuples()))
cc = pd.read_csv(H + 'one-sector-catalogue.csv'); cc = cc[cc.P.notna()]
pr(f"catalogue rows outside the host table in one sector (one_sector_catalogue.py): {len(cc)} timed, {(cc.z_tab.abs() > 3).sum()} beyond 3 sigma "
   + ', '.join(f"({r.review_id} {r.z_tab:+.1f} sigma, {r.drift_h_2026:+.1f} h by 2026-12-10)" for r in cc[cc.z_tab.abs() > 3].itertuples()))
open(H + 'one-sector-summary-output.txt', 'w').write(out.getvalue())
