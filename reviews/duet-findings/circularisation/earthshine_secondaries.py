"""The circularisation envelope from Earthshine's own secondary-eclipse fits (earthshine-pop-results-855.csv),
which measure the secondary phase independently of the host table's secondary_phase column.
Run from the repository root:  python3 reviews/duet-findings/circularisation/earthshine_secondaries.py"""
import numpy as np
import pandas as pd

E = pd.read_csv('reviews/duet-findings/host-table/earthshine-pop-results-855.csv').drop_duplicates('review_id')
h = pd.read_csv('reviews/2026-11-23-pipeline-and-survey-review/host-stars.csv').set_index('review_id')
s = E[E.sec_real == True].copy()
s['tab'] = s.review_id.map(h.secondary_phase)
both = s[s.tab.notna()]
d = (both.sec_phase - both.tab).abs()
d = np.minimum(d, 1 - d)
print(f"real secondaries fitted: {len(s)}; with a tabled phase: {len(both)} (phase difference median {d.median():.4f}, "
      f"above 0.01 for {(d > 0.01).sum()}); not tabled: {len(s) - len(both)}")
print("\nperiod (d)   n   |e cos w| > 0.031   largest |e cos w|   |e sin w| from durations, 84th percentile")
for lo, hi in [(0, 2), (2, 3), (3, 5), (5, 8), (8, 12), (12, 60)]:
    x = s[(s.P_d >= lo) & (s.P_d < hi)]
    k = (x.ecosw.abs() > 0.031)
    print(f"  {lo:>2}-{hi:<3} {len(x):4d}   {k.sum():3d} ({k.mean():.2f})          {x.ecosw.abs().max():.3f}              {x.esinw.abs().quantile(.84):.3f}")
x = s[(s.P_d < 2) & (s.ecosw.abs() > 0.031)]
print("\nbelow 2 d with |e cos w| > 0.031:")
print(x[['review_id', 'P_d', 'sec_phase', 'ecosw', 'esinw', 'depth_fit_ppt', 'sec_depth_ppt', 'T14_fit_h', 'sec_T14_h', 'sec_snr']].to_string(index=False))
