"""A third, separate set of stars for the link between eclipse-timing departures and Gaia's proper-motion walk: the deep
(>= 100 ppt) accepted systems that no earlier sweep had timed (timing/etv_sweep_deep_untimed.py). Departure as in the
older per-band sweeps: >= 4 timed sectors, sector-level reduced chi2 about a line > 4 (0.5-min floor), not a lone sector.
Walk: the house's frame-corrected DR3->DR4 change (pm-walk-corrected.csv), loud at chi2 >= 23; also by DR4 epoch
acceleration where the house tested the star (epoch-acceleration-82.csv). Prints the 2x2 table and the departures."""
import os, numpy as np, pandas as pd
from scipy.stats import fisher_exact
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
D = pd.read_csv(os.path.join(ROOT, 'reviews/duet-findings/timing/etv-sweep-deep-untimed.csv'))
D = D[D.n_sectors >= 4].copy()
D['depart'] = (D.chi2r_lin > 4) & ~D.lone_jump.astype(str).str.lower().eq('true')
cat = pd.read_csv(os.path.join(ROOT, 'catalogue/systems-table.csv'))[['row_id', 'gaia_dr3_source_id', 'confidence', 'eclipse_period_d']]
w = pd.read_csv(os.path.join(HERE, 'pm-walk-corrected.csv'))
J = D.merge(cat, left_on='review_id', right_on='row_id').merge(w, on='gaia_dr3_source_id', how='left')
J['loud'] = J.chi2_corrected >= 23
J = J[J.chi2_corrected.notna()]
a = (J.depart & J.loud).sum(); b = J.depart.sum(); c = (~J.depart & J.loud).sum(); d = (~J.depart).sum()
OR, p = fisher_exact([[a, b - a], [c, d - c]], alternative='greater')
print(f'deep untimed rows timed in >= 4 sectors with a walk: {len(J)}; timing departures {b}')
print(f'walk chi2 >= 23: departures {a}/{b} ({a/max(b,1):.0%}), steady {c}/{d} ({c/max(d,1):.0%}); odds ratio {OR:.1f}, one-sided Fisher p {p:.1e}')
pd.set_option('display.width', 200)
print(J[J.depart].sort_values('chi2r_lin', ascending=False)[['review_id', 'confidence', 'eclipse_period_d', 'n_sectors', 'span_yr', 'range_min', 'chi2r_lin', 'chi2r_quad', 'chi2_corrected', 'dr4_ruwe', 'has_dr4_acceleration_solution']].round(2).to_string(index=False))
