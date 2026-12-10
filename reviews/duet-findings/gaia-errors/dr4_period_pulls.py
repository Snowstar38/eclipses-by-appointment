"""Gaia DR4 velocity-orbit periods against TESS eclipse periods: are DR4's period errors right?
DR4 two-body orbits with a K1 for the host rows (reviews/2026-12-10-earthshine-run115-asks/host-dr4-spectro-orbits.csv,
113 rows). The TESS period for each row is the best available without DR4 in it: the timing sweeps' fitted period
(timing/etv-sweep-*.csv), else the period timed through the row's primaries (timing/few-sector-periods.csv, and for
single-sector rows timing/one-sector-periods.csv or ZTF's in one-sector-ztf-periods.csv), else the tabled period for
rows with four or more sectors. Rows whose DR4 period is within 1% of P, 2P or P/2 are kept, and the pull is
(P_DR4 - m P_TESS) / sqrt(sigma_DR4^2 + (m sigma_TESS)^2). Reported: the robust width (1.4826 MAD), the share beyond
3 sigma (0.0027 if the errors are right), and the pulls by DR4 goodness of fit (terciles), as for DR3 in gaia_pulls.py.
Run from the repository root:  python3 reviews/duet-findings/gaia-errors/dr4_period_pulls.py
Prints to gaia-errors/dr4-period-pulls-output.txt; rows to gaia-errors/dr4-period-pulls.csv. Needs numpy, pandas, scipy."""
import glob, io
import numpy as np, pandas as pd
from scipy import stats
T = 'reviews/duet-findings/timing/'
o = pd.read_csv('reviews/2026-12-10-earthshine-run115-asks/host-dr4-spectro-orbits.csv').set_index('review_id')
pop = pd.read_csv('reviews/duet-findings/host-table/earthshine-pop-results-855.csv').set_index('review_id')
ref = {}
for f in sorted(glob.glob(T + 'etv-sweep-*.csv')):
    if f.endswith('-sectors.csv') or 'P_fit' not in pd.read_csv(f, nrows=0).columns: continue
    for r in pd.read_csv(f).itertuples():
        if r.review_id not in ref and np.isfinite(r.P_fit): ref[r.review_id] = (r.P_fit, np.nan, 'sweep')
for f, lab in ((T + 'few-sector-periods.csv', 'timed'), (T + 'one-sector-periods.csv', 'one sector')):
    for r in pd.read_csv(f).itertuples():
        if r.review_id not in ref and np.isfinite(r.P): ref[r.review_id] = (r.P, r.eP, lab)
for r in pd.read_csv(T + 'one-sector-ztf-periods.csv').itertuples():
    ref[r.review_id] = (r.P_ztf, r.eP_ztf, 'ZTF')
for rid, r in pop.iterrows():
    if rid not in ref and r.sectors >= 4: ref[rid] = (r.P_d, np.nan, 'tabled, 4+ sectors')
rows = []
for rid, g in o.iterrows():
    if rid not in ref: continue
    Pt, eT, src = ref[rid]; eT = 0 if not np.isfinite(eT) else eT
    for m in (1, 2, 0.5):
        if abs(g.period / (m * Pt) - 1) < 0.01:
            rows.append(dict(review_id=rid, solution_type=g.solution_type, P_tess=Pt, eP_tess=eT, tess_source=src, mult=m,
                             P_dr4=g.period, eP_dr4=g.period_error, gof=g.gof, significance=g.significance,
                             pull=(g.period - m * Pt) / np.hypot(g.period_error, m * eT))); break
d = pd.DataFrame(rows); nerr = d.pull.isna().sum(); d = d[d.pull.notna()]; d.round(8).to_csv('reviews/duet-findings/gaia-errors/dr4-period-pulls.csv', index=False)
out = io.StringIO()
def pr(*a):
    print(*a); print(*a, file=out)
def width(x):
    return 1.4826 * np.median(np.abs(x - np.median(x)))
pr(f"{len(o)} host rows with a DR4 velocity orbit; {len(d)} at P, 2P or P/2 of a TESS period ({d.mult.value_counts().to_dict()}); "
   f"TESS sources {d.tess_source.value_counts().to_dict()}; {nerr} more have no DR4 period error")
for lab, x in (('all', d), ('SB1', d[d.solution_type == 'SB1']), ('other types', d[d.solution_type != 'SB1'])):
    if len(x) < 3: continue
    pr(f"{lab}: n {len(x)}, median pull {x.pull.median():+.2f}, robust width {width(x.pull):.2f}, |pull| > 3: {(x.pull.abs() > 3).sum()} "
       f"({(x.pull.abs() > 3).mean():.3f}), > 5: {(x.pull.abs() > 5).sum()}")
q = pd.qcut(d.gof, 3, labels=['low', 'mid', 'high'])
for k in ['low', 'mid', 'high']:
    x = d[q == k]; pr(f"  goodness of fit {k} ({x.gof.min():.1f} to {x.gof.max():.1f}): n {len(x)}, robust width {width(x.pull):.2f}, |pull| > 3: {(x.pull.abs() > 3).sum()}")
rho = stats.spearmanr(d.gof, d.pull.abs())
pr(f"Spearman |pull| against goodness of fit: rho {rho.correlation:+.2f}, p {rho.pvalue:.3f}")
pr("\nrows beyond 3 sigma:")
pr(d[d.pull.abs() > 3].sort_values('pull', key=abs, ascending=False)[['review_id', 'solution_type', 'mult', 'P_tess', 'tess_source', 'P_dr4', 'eP_dr4', 'gof', 'pull']].round(6).to_string(index=False))
open('reviews/duet-findings/gaia-errors/dr4-period-pulls-output.txt', 'w').write(out.getvalue())
