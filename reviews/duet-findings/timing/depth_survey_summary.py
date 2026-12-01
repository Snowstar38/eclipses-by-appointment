"""Summary of the depth survey: the per-sector depth error floor, the calendar of QLP depth offsets, and the
duration control. Run from the repository root after depth_survey.py and the shapes pass:
  python3 reviews/duet-findings/timing/depth_survey_summary.py > reviews/duet-findings/timing/depth-survey-output.txt
"""
import numpy as np, pandas as pd

D = 'reviews/duet-findings/timing/'
S = pd.read_csv(D + 'depth-survey-sectors.csv', dtype={'tic': str})
X = pd.read_csv(D + 'depth-survey-shapes.csv', dtype={'tic': str}); X = X[(X.depth > 0) & (X.T14_err_h > 0)]


def chis(sig):
    out = []
    for t, g in S.groupby('tic'):
        if len(g) < 2: continue
        mu0 = np.average(g.depth, weights=1 / g.err**2); e = np.sqrt(g.err**2 + (sig * mu0)**2)
        W = 1 / e**2; mu = np.sum(W * g.depth) / W.sum(); out.append((np.sum(W * (g.depth - mu)**2), len(g) - 1))
    return np.array(out)


print(f'{S.tic.nunique()} targets, {len(S)} sector depths ({(S.groupby("tic").size() >= 2).sum()} targets with two or more sectors)')
for sig in (0, 0.01, 0.02, 0.03, 0.04):
    c = chis(sig)
    print(f'  added per-sector error {sig*100:.0f}% of depth: median reduced chi2 {np.median(c[:, 0] / c[:, 1]):.2f}')
rows = []
for t, g in X.groupby('tic'):
    if len(g) < 2: continue
    W = 1 / g.depth_err**2; mu = np.sum(W * g.depth) / W.sum()
    rows.append(g.assign(rel=g.depth / mu))
Y = pd.concat(rows)
print('\nSector depth over the target mean (stacked depth and T14 fit), median by sector range:')
for lo, hi in ((1, 13), (14, 26), (27, 39), (40, 55), (56, 69), (70, 83), (84, 93), (94, 104)):
    m = Y.sector.between(lo, hi)
    print(f'  s{lo:3d}-{hi:3d}: n {m.sum():4d}, median {Y.rel[m].median():.3f}, below 0.9: {(Y.rel[m] < 0.9).mean()*100:.1f}%')
print('  by sector, 93-104: ' + ', '.join(f's{s} {v:.3f}' for s, v in Y[Y.sector.between(93, 104)].groupby('sector').rel.median().items()))
print('  by cadence: ' + ', '.join(f'{c:g} min {v:.3f} (n {n})' for c, (v, n) in Y.groupby('cadence_min').rel.agg(['median', 'count']).iterrows() if n >= 20))
