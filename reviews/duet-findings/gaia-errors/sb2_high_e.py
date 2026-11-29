"""Are Gaia DR3's highly eccentric SB2 orbits real?

(1) Eclipsing SB2s (masses/sb2-masses.csv; the eclipse puts sin^3 i near 1, so M1 sin^3 i + M2 sin^3 i is
    nearly the mass): mass sums and agreement with the eclipse period, split at Gaia e = 0.6.
(2) The 6,357 main-search targets (reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv):
    eccentricity of SB1 and SB2 solutions over the same periods, and how the SB2 share at e >= 0.7 rises with
    the solution's goodness of fit.
(3) The same SB2s: total M sin^3 i from K1 + K2 against a photometric mass (yield-model host mass from
    heartbeats/heartbeat-yield.csv, the light split between the two stars as L ~ M^4), by Gaia e.
Run from the repository root: python3 reviews/duet-findings/gaia-errors/sb2_high_e.py
Needs numpy, pandas, SciPy; run heartbeats/heartbeat_yield.py first. Writes sb2-high-e-output.txt here.
"""
import os
import numpy as np, pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
out = open(os.path.join(HERE, 'sb2-high-e-output.txt'), 'w')
say = lambda *a: (print(*a), print(*a, file=out))

s = pd.read_csv('reviews/duet-findings/masses/sb2-masses.csv')
s['Mtot_sin3i'] = s.M1sin3i + s.M2sin3i
sp = s[s.same_period]
say('(1) eclipsing SB2s at the eclipse period:')
for lab, x in (('e >= 0.6', sp[sp.e >= 0.6]), ('e < 0.6', sp[sp.e < 0.6])):
    say(f'  {lab}: {len(x)} systems, M sin^3 i total {x.Mtot_sin3i.min():.2f}-{x.Mtot_sin3i.max():.2f} Msun (median {x.Mtot_sin3i.median():.2f})')
say('  ' + ', '.join(f'{r.review_id} e {r.e:.3f} M {r.Mtot_sin3i:.2f}' for r in sp[sp.e >= 0.6].itertuples()) +
    '; both are wrong orbits in this catalogue (masses, gaia-errors)')
bad_hi, n_hi = 2, int((sp.e >= 0.6).sum()); bad_lo = int(((sp.e < 0.6) & (sp.Mtot_sin3i < 1.0)).sum()); n_lo = int((sp.e < 0.6).sum())
say(f'  mass sum below 1 Msun: {bad_hi} of {n_hi} at e >= 0.6, {bad_lo} of {n_lo} below (Fisher p = {stats.fisher_exact([[bad_hi, n_hi-bad_hi], [bad_lo, n_lo-bad_lo]])[1]:.4f})')
o = s[~s.same_period]
say('  at other periods: ' + ', '.join(f'{r.review_id} e {r.e:.3f}' for r in o.itertuples()))

m = pd.read_csv('reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv', dtype={'tic': str})
say('(2) main-search Gaia solutions (periods 20-80 d):')
for lo, hi in ((20, 40), (40, 80)):
    x = m[(m.period >= lo) & (m.period < hi)]
    for t in ('SB1', 'SB2'):
        y = x[x.nss_solution_type == t]
        say(f'  P {lo}-{hi} d {t}: {len(y):4d}, median e {y.eccentricity.median():.3f}, e >= 0.5 {100*(y.eccentricity >= 0.5).mean():4.1f}%, '
            f'e >= 0.7 {100*(y.eccentricity >= 0.7).mean():4.1f}%')
b = m[m.nss_solution_type == 'SB2']
for lo, hi in ((-1e9, 8), (8, 15), (15, 25), (25, 1e9)):
    y = b[(b.goodness_of_fit >= lo) & (b.goodness_of_fit < hi)]
    say(f'  SB2 goodness of fit {max(lo, -99):g} to {min(hi, 999):g}: {len(y)} solutions, e >= 0.7 {100*(y.eccentricity >= 0.7).mean():4.1f}%')
rho, p = stats.spearmanr(b.goodness_of_fit, b.eccentricity)
say(f'  SB2 e against goodness of fit: Spearman {rho:.2f} (p = {p:.1g})')

if not os.path.exists('reviews/duet-findings/heartbeats/heartbeat-yield.csv'):  # regenerated, not committed
    import importlib.util
    _s = importlib.util.spec_from_file_location('hb', 'reviews/duet-findings/heartbeats/heartbeat_yield.py'); _m = importlib.util.module_from_spec(_s); _s.loader.exec_module(_m); _m.main()
h = pd.read_csv('reviews/duet-findings/heartbeats/heartbeat-yield.csv', dtype={'tic': str})
b = b.merge(h[['tic', 'M1']], on='tic')
b = b[b.semi_amplitude_secondary > 0]
q = b.semi_amplitude_primary/b.semi_amplitude_secondary
Ms = 1.0361e-7*(1 - b.eccentricity**2)**1.5*(b.semi_amplitude_primary + b.semi_amplitude_secondary)**3*b.period
b['X'] = Ms/(b.M1*(1 + q)/(1 + q**4)**0.25)
ci = np.random.default_rng(0).uniform(0, 1, 10**6); s3 = (1 - ci**2)**1.5
say(f'(3) SB2 M sin^3 i / photometric mass; isotropic orientations give < 0.2 for {100*(s3 < 0.2).mean():.0f}%:')
for lo, hi in ((0, 0.2), (0.2, 0.4), (0.4, 0.6), (0.6, 0.7), (0.7, 1.0)):
    y = b[(b.eccentricity >= lo) & (b.eccentricity < hi)]
    say(f'  e {lo:.1f}-{hi:.1f}: {len(y):3d} solutions, median {y.X.median():.2f}, below 0.2 {100*(y.X < 0.2).mean():4.1f}%, median goodness of fit {y.goodness_of_fit.median():.1f}')
lo_, hi_ = b[b.eccentricity < 0.4].X, b[b.eccentricity >= 0.7].X
say(f'  e >= 0.7 against e < 0.4: Mann-Whitney p = {stats.mannwhitneyu(hi_, lo_, alternative="less")[1]:.1g}')
say(f'  main-search SB2 solutions with e >= 0.6: {int((m[m.nss_solution_type == "SB2"].eccentricity >= 0.6).sum())}')
