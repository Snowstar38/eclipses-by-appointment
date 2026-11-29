"""Summary of the eclipse-shape dilution test (eclipse_shape.py) and its robustness runs.

Reads eclipse-shape.csv (linear baseline per window), eclipse-shape-quadbase.csv (quadratic
baseline, BASE_DEG=2) and eclipse-shape-ldplus.csv (u1 + 0.1, LD_SHIFT=0.1), all beside
this script. A fit is clean when its reduced chi^2 is below 3 and constrained when the
95% range of D is narrower than 0.3. D_ms is the most the visible star can supply with a
main-sequence companion as the only other light.

usage: python3 shape_summary.py    (pandas)
"""
import os
import numpy as np, pandas as pd

here = os.path.dirname(os.path.abspath(__file__))
a = pd.read_csv(os.path.join(here, 'eclipse-shape.csv')).set_index('review_id')
q = pd.read_csv(os.path.join(here, 'eclipse-shape-quadbase.csv')).set_index('review_id')
l = pd.read_csv(os.path.join(here, 'eclipse-shape-ldplus.csv')).set_index('review_id')
a = a.join(q[['red_chi2', 'D', 'D_lo95', 'D_hi95']], rsuffix='_quad').join(l[['D', 'D_lo95', 'D_hi95']], rsuffix='_ld')
print(f'kind-0 systems fitted: {len(a)} ({(a.tier == "confirmed").sum()} confirmed, {(a.tier == "probable").sum()} probable)')
clean = a[a.red_chi2 < 3]
con = clean[(clean.D_hi95 - clean.D_lo95) < 0.3]
r = con.D / con.D_ms
print(f'clean fits {len(clean)}; clean and constrained {len(con)} ({(con.tier == "probable").sum()} probable)')
print('D / D_ms, 10/25/50/75/90%:', ' '.join(f'{v:.2f}' for v in r.quantile([.1, .25, .5, .75, .9])))
low = a[a.D_hi95 < 0.7 * a.D_ms]
cols = ['tier', 'red_chi2', 'k', 'b', 'D', 'D_lo95', 'D_hi95', 'D_ms', 'red_chi2_quad', 'D_quad', 'D_lo95_quad', 'D_hi95_quad', 'D_ld', 'D_hi95_ld']
print('\nfits whose 95% upper D is below 0.7 D_ms (linear baseline):')
print(low[cols].sort_values('D_hi95').to_string())
both = low[low.D_hi95_quad < 0.7 * low.D_ms]
print('\nstill below with a quadratic baseline:', ', '.join(both.index))
print('\ncompanion radius from the shape (k R1) against Gaia minimum mass, clean constrained fits with m2 < 0.9:')
c2 = con[con.m2 < 0.9]
x = c2.k * c2.r1 / c2.v_over_host / c2.m2
print(f'  R2 / M2 (R1 rescaled by the fitted speed): median {x.median():.2f} (16-84%: {x.quantile(.16):.2f}-{x.quantile(.84):.2f}), n={len(c2)}')
