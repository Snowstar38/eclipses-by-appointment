"""Tabled primary depths against SPOC's crowding-corrected depths: the difference is TIC's contamination ratio.
Run from the repository root:
  python3 reviews/duet-findings/host-table/depth_dilution.py
Host-table rows also in Fable's SPOC candidate list at the same period (within 0.1%) are compared:
table depth / SPOC depth against 1/(1 + contratio), the share of aperture light SPOC's crowding
correction attributes to the target (TIC contamination ratio from the candidate list).
"""
import numpy as np, pandas as pd
from scipy.stats import spearmanr
h = pd.read_csv('reviews/2026-11-23-pipeline-and-survey-review/host-stars.csv')
c = pd.read_csv('reviews/2026-11-24-fable-paired-review/fable-inputs/candidates.csv')
m = h.merge(c, on='tic', suffixes=('_h', '_c'))
m = m[abs(m.adopted_period_days / m.period_d - 1) < 1e-3]
m['ratio'] = m.depth_ppt_h / m.depth_ppt_c
k = m.dropna(subset=['contratio']).copy()
k['expected'] = 1 / (1 + k.contratio)
k['over'] = k.ratio / k.expected
q = lambda x: f'{np.median(x):.3f} (16-84%: {np.percentile(x, 16):.3f}-{np.percentile(x, 84):.3f})'
print(f'{len(m)} rows at the same period; {len(k)} with a TIC contamination ratio')
print('table / SPOC primary depth:', q(k.ratio))
print('spearman against contratio:', spearmanr(k.contratio, k.ratio))
for lo, hi in [(0, .02), (.02, .05), (.05, .1), (.1, .2), (.2, .5), (.5, 9)]:
    s = k[(k.contratio > lo) & (k.contratio <= hi)] if lo else k[k.contratio <= hi]
    print(f'  contratio {lo:.2f}-{hi:.2f}: n {len(s):3d}, ratio {np.median(s.ratio):.3f}, expected {np.median(s.expected):.3f}, ratio/expected {np.median(s.over):.3f}')
print('ratio / (1/(1+contratio)):', q(k.over))
X = np.vstack([np.ones(len(k)), k.expected]).T
b = np.linalg.lstsq(X, k.ratio, rcond=None)[0]
print(f'least squares ratio = {b[0]:.3f} + {b[1]:.3f} x 1/(1+contratio)')
f = c[(c.tmag >= 11.5) & (c.tmag < 12.5)].contratio.dropna()
print(f'candidate-list stars at T 11.5-12.5 (proxy for the fresh band): n {len(f)}, contratio median {f.median():.3f}, '
      f'75% {f.quantile(.75):.3f}, 90% {f.quantile(.9):.3f}; depth shortfall median {1 - 1/(1 + f.median()):.1%}')
k[['review_id', 'tic', 'depth_ppt_h', 'depth_ppt_c', 'contratio', 'ratio', 'expected', 'over']].round(4).to_csv(
    'reviews/duet-findings/host-table/depth-dilution.csv', index=False)

# what that dilution does to the fresh-band yield model, which predicts undiluted central depths
y = pd.read_csv('reviews/duet-findings/yield/fresh-band-yield.csv')
cs = f.values
keep = np.array([np.mean(d / (1 + cs) >= 2.0) for d in y.depth_ppt])   # chance the diluted depth stays >= 2 ppt
y['found'] = y.accepted.fillna(False).astype(bool) & ~y.off_gaia_period.fillna(False).astype(bool)
y['band'] = pd.cut(y.depth_ppt, [0, 20, 60, 1001], labels=['<20', '20-60', '>=60'])
print(f'\nfresh-band yield model, diluting each predicted depth by the proxy contamination distribution:')
print(f'  expected deeper than 2 ppt: {y.p_det.sum():.1f} undiluted, {(y.p_det * keep).sum():.1f} diluted')
for b, s in y.groupby('band', observed=True):
    kk = keep[s.index]
    print(f'  predicted {b} ppt: found {int(s.found.sum())}, expected {s.p_det.sum():.1f} -> {(s.p_det * kk).sum():.1f}; '
          f'found/expected {s.found.sum() / s.p_det.sum():.2f} -> {s.found.sum() / (s.p_det * kk).sum():.2f}')
