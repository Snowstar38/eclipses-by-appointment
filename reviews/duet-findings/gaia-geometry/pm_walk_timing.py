"""Gaia's DR3->DR4 proper-motion change (house walk, frame rotation removed, errors inflated) against the
eclipse-timing sweeps: do the stars whose eclipse times depart from a line also change proper motion?"""
import os, sys, numpy as np, pandas as pd
from scipy.stats import fisher_exact, mannwhitneyu, chi2 as C2
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
WALK = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'pm-walk-corrected.csv')
TIM = os.path.join(ROOT, 'reviews', 'duet-findings', 'timing')
cat = pd.read_csv(os.path.join(ROOT, 'catalogue', 'systems-table.csv'))
w = pd.read_csv(WALK)
cat['gid'] = pd.to_numeric(cat.gaia_dr3_source_id, errors='coerce').astype('Int64')
m = cat.merge(w, left_on='gid', right_on='gaia_dr3_source_id', how='left')
m = m.drop_duplicates('row_id')
s19 = pd.read_csv(os.path.join(TIM, 'additions-etv-sweep.csv')); s19['sweep'] = 'dec19'
s20 = pd.read_csv(os.path.join(TIM, 'additions-dec20-etv-sweep.csv')); s20['sweep'] = 'dec20'
S = pd.concat([s19[['review_id', 'p_line', 'lone', 'range_min', 'span_yr', 'sweep']], s20[['review_id', 'p_line', 'lone', 'range_min', 'span_yr', 'sweep']]])
S['lone'] = S.lone.astype(str).str.lower().eq('true')
S['depart'] = (S.p_line < 1e-3) & ~S.lone
J = S.merge(m[['row_id', 'g', 'dr4_ruwe', 'chi2_corrected', 'has_dr4_acceleration_solution', 'gaia_orbit_period_d', 'eclipse_period_d']],
            left_on='review_id', right_on='row_id', how='left')
J = J[J.chi2_corrected.notna()]
print(f'swept additions with a DR3 and a DR4 proper motion: {len(J)} ({J.depart.sum()} timing departures)')
for thr in (9.21, 23, 50):
    a = (J.depart & (J.chi2_corrected >= thr)).sum(); b = J.depart.sum()
    c = (~J.depart & (J.chi2_corrected >= thr)).sum(); d = (~J.depart).sum()
    OR, p = fisher_exact([[a, b - a], [c, d - c]], alternative='greater')
    print(f'  pm chi2 >= {thr:5.2f}: departures {a}/{b} ({a/b:.0%}), steady {c}/{d} ({c/d:.0%}); odds ratio {OR:.1f}, one-sided Fisher p {p:.1e}')
Jc = J.merge(m[['row_id', 'dr4_source_id', 'gaia_g_mag']], on='row_id')
Jc = Jc[(Jc.dr4_source_id == Jc.merge(cat[['row_id', 'gid']], on='row_id').gid.astype('int64').values) & ~((Jc.g - Jc.gaia_g_mag).abs() > 0.3)]
a = (Jc.depart & (Jc.chi2_corrected >= 23)).sum(); b = Jc.depart.sum(); c = (~Jc.depart & (Jc.chi2_corrected >= 23)).sum(); d = (~Jc.depart).sum()
print(f'  same, DR4 counterpart kept its id and G within 0.3 mag ({len(Jc)}): departures {a}/{b} ({a/b:.0%}), steady {c}/{d} ({c/d:.0%}); '
      f'odds ratio {fisher_exact([[a, b - a], [c, d - c]], alternative="greater")[0]:.1f}, p {fisher_exact([[a, b - a], [c, d - c]], alternative="greater")[1]:.1e}')
u = mannwhitneyu(J.chi2_corrected[J.depart], J.chi2_corrected[~J.depart], alternative='greater')
print(f'  median pm chi2: departures {J.chi2_corrected[J.depart].median():.1f}, steady {J.chi2_corrected[~J.depart].median():.1f}; Mann-Whitney p {u.pvalue:.1e}')
# graded: timing significance bins
J['tz'] = -np.log10(J.p_line.clip(lower=1e-300))
for lo, hi, lab in ((0, 1, 'p_line > 0.1'), (1, 3, '1e-3..0.1'), (3, 10, '1e-10..1e-3'), (10, 400, '< 1e-10')):
    k = J[(J.tz >= lo) & (J.tz < hi) & ~J.lone]
    if len(k): print(f'  timing {lab:>12}: n {len(k):3d}, pm chi2 >= 23 in {(k.chi2_corrected >= 23).mean():.0%}, median {k.chi2_corrected.median():.1f}')
# brightness control: departures vs steady in the same G range
for lo, hi in ((0, 11.5), (11.5, 12.5), (12.5, 20)):
    k = J[(J.g >= lo) & (J.g < hi)]
    if k.depart.sum(): print(f'  G {lo}-{hi}: departures {(k[k.depart].chi2_corrected >= 23).mean():.0%} of {k.depart.sum()}, steady {(k[~k.depart].chi2_corrected >= 23).mean():.0%} of {(~k.depart).sum()}')
out = J[J.depart | (J.chi2_corrected >= 23)][['review_id', 'sweep', 'p_line', 'range_min', 'depart', 'g', 'dr4_ruwe', 'chi2_corrected', 'has_dr4_acceleration_solution']].sort_values('chi2_corrected', ascending=False)
out.to_csv(os.path.join(HERE, 'pm-walk-timing.csv'), index=False)
print('\ntiming departures and their pm chi2:')
print(J[J.depart].sort_values('chi2_corrected', ascending=False)[['review_id', 'range_min', 'span_yr', 'g', 'dr4_ruwe', 'chi2_corrected', 'has_dr4_acceleration_solution']].to_string(index=False))

# replication on the older catalogue rows: the per-band ETV sweeps (reduced chi2 of a line over sector means)
B = []
for b in ('band05', 'band10', 'band20', 'band30', 'short', 'nodepth', 'untimed', 'shallow'):
    d = pd.read_csv(os.path.join(TIM, f'etv-sweep-{b}.csv')); d['sweep'] = b; B.append(d)
B = pd.concat(B, ignore_index=True)
B = B[(B.n_sectors >= 4) & (B.span_yr >= 1) & B.chi2r_lin.notna()].drop_duplicates('review_id')
B['lone'] = B.lone_jump.astype(str).str.lower().eq('true')
B['depart'] = (B.chi2r_lin > 4) & ~B.lone
K = B.merge(m[['row_id', 'g', 'chi2_corrected']], left_on='review_id', right_on='row_id').dropna(subset=['chi2_corrected'])
a = (K.depart & (K.chi2_corrected >= 23)).sum(); b = K.depart.sum(); c = (~K.depart & (K.chi2_corrected >= 23)).sum(); d = (~K.depart).sum()
OR, p = fisher_exact([[a, b - a], [c, d - c]], alternative='greater')
print(f'\nolder rows, per-band ETV sweeps (>= 4 sectors over >= 1 yr; departure = reduced chi2 of a line > 4, not one sector): {len(K)} with a pm walk')
print(f'  pm chi2 >= 23: departures {a}/{b} ({a/b:.0%}), steady {c}/{d} ({c/d:.0%}); odds ratio {OR:.1f}, one-sided Fisher p {p:.1e}')
print(K[K.depart].sort_values('chi2_corrected', ascending=False)[['review_id', 'sweep', 'range_min', 'chi2r_lin', 'g', 'chi2_corrected']].to_string(index=False))
