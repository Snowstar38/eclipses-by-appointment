"""How much of TIC's radius comes from its Gaia DR2 distance: TIC distance against DR3 parallax.
Run from the repository root:
  python3 reviews/duet-findings/gaia-geometry/tic_dr2_radius.py
TIC 8 radii scale with the TIC distance (Bailer-Jones DR2). At fixed flux and temperature the radius
from DR3 would be R_TIC / f with f = d_TIC * (parallax_DR3 + 0.02 mas) / 1000. TIC rows are those in
masses/tic-records.csv; DR3 parallaxes from the main-search Gaia rows and timing/gaia-ruwe-r-systems.csv.
"""
import numpy as np, pandas as pd
D = 'reviews/duet-findings/'
t = pd.read_csv(D + 'masses/tic-records.csv')
cols = ['tic', 'parallax']
g = pd.concat([pd.read_csv('reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv')[cols],
               pd.read_csv(D + 'timing/gaia-ruwe-r-systems.csv')[cols]]).drop_duplicates('tic')
m = t.merge(g, left_on='ID', right_on='tic').dropna(subset=['d', 'parallax'])
m = m[m.parallax > 0]
m['f'] = m.d * (m.parallax + 0.02) / 1000
q = lambda x: f'{np.median(x):.3f} (16-84%: {np.percentile(x, 16):.3f}-{np.percentile(x, 84):.3f}; n {len(x)})'
print('R_TIC / R_DR3, all:', q(m.f))
for lc, s in m.groupby('lumclass'):
    print(f'  {lc}:', q(s.f))
for lo, hi in [(0, 3.5), (3.5, 4.0), (4.0, 4.3), (4.3, 5.5)]:
    s = m[(m.logg > lo) & (m.logg <= hi)]
    print(f'  TIC log g {lo}-{hi}:', q(s.f), f'-> density factor {np.median(s.f) ** 3:.3f}')
print('without the zero point:', f'{np.median(m.d * m.parallax / 1000):.3f}')
