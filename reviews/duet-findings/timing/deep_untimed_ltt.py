"""Circular light-travel orbits for the deep untimed sweep's curves with five or more timed sectors (R1677, R1975, R1973,
R1831 and the rest that pass): line plus A sin + B cos of 2 pi t/P3 on a grid of P3 from 1 to 40 yr (as
additions_dec20_etv_sweep.ltt_grid), sector errors with the sweep's 0.5-min floor. Prints the best P3, the half-amplitude,
chi2 against the line's and parabola's, the P3 range within chi2 4 of the best, and the smallest third-body mass a
circular orbit at that half-amplitude needs for a 2-Msun pair (a12 sin i = A c). With the argument band30, the same for
the 30-100 ppt sweep (etv-sweep-band30-untimed*.csv)."""
import os, sys, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from additions_dec20_etv_sweep import ltt_grid, fitpoly
HERE = os.path.dirname(os.path.abspath(__file__))
TAG = f'etv-sweep-{sys.argv[1]}-untimed' if len(sys.argv) > 1 and sys.argv[1] in ('band30', 'band10') else 'etv-sweep-deep-untimed'
D = pd.read_csv(os.path.join(HERE, TAG + '.csv')); S = pd.read_csv(os.path.join(HERE, TAG + '-sectors.csv'))
D = D[(D.chi2r_lin > 4) & (D.n_sectors >= 5) & ~D.lone_jump.astype(bool)]
AU_MIN = 0.120242
def m3min(a, P, M12=2.0):
    f = a**3/P**2; m = 0.3
    for _ in range(200): m = (f*(M12 + m)**2)**(1/3)
    return m
for _, r in D.sort_values('chi2r_lin', ascending=False).iterrows():
    g = S[S.review_id == r.review_id].sort_values('btjd')
    t = (g.btjd.values - 3000)/365.25; y = g.oc_min.values; e = np.hypot(g.err_min.values, 0.5)
    c1, d1, _ = fitpoly(t, y, e, 1); c2, d2, _ = fitpoly(t, y, e, 2)
    (P3, chi, A), (lo, hi) = ltt_grid(t, y, e)
    print(f'{r.review_id}: {len(g)} sectors over {np.ptp(t):.1f} yr; line chi2 {c1:.1f}/{d1}, parabola {c2:.1f}/{d2}, '
          f'light travel best P3 {P3:.1f} yr (chi2 {chi:.1f}/{len(t) - 4}, range {lo:.1f}-{hi:.1f}), half-amplitude {A:.1f} min, '
          f'm3 >= {m3min(A*AU_MIN, P3):.2f} Msun at the best P3')
