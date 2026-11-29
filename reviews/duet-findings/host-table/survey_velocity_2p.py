"""Single-epoch survey velocity separations against the circular-twin ceiling at 2P, calibrated on rows whose own
secondary already fixes P and a near-circular orbit.
Run from the repository root:  python3 reviews/duet-findings/host-table/survey_velocity_2p.py

Data: survey-velocity-population.csv and survey-velocity-equal-dip-bounds.csv (errata, from the house's cached
VizieR tables: GALAH, Traven et al. 2020; APOGEE, Kounkel et al. 2021; LAMOST, Guo et al. 2025 and Kovalev et al. 2024).
dv_max is the component separation in one spectrum; vcirc is the largest separation a circular orbit allows,
with a deliberately generous mass (1.3 x TIC mass x (1 + q)). Twins at 2P with equal dips must be circular, so
dv_max / vcirc_2P > 1 argues against 2P; the controls show how often one epoch exceeds its own ceiling anyway.
"""
import numpy as np
import pandas as pd

D = 'reviews/duet-findings/host-table/'
p = pd.read_csv(D + 'survey-velocity-population.csv').set_index('row')
ctrl = p[p.group == 'control-circular'].ratio_P
print(f"controls (own secondary at phase 0.5, ratio at their own P): n = {len(ctrl)}, median {ctrl.median():.2f}, "
      f"max {ctrl.max():.2f} ({ctrl.idxmax()}); above 1: {int((ctrl > 1).sum())}")
sc = pd.read_csv(D + 'sb2-rule-scope.csv').set_index('review_id').evidence
td = pd.read_csv(D + 'twin-duration-2p.csv').set_index('review_id').reading
eq = p[p.group.isin(['equal-dip-other', 'short-at-2P', 'open'])].copy()
eq['controls_above'] = [int((ctrl >= r).sum()) for r in eq.ratio_2P]
eq['duration'] = td.reindex(eq.index)
eq['rule_scope'] = sc.reindex(eq.index)
eq = eq.sort_values('ratio_2P', ascending=False)
pd.set_option('display.width', 200)
print("\nequal-dip rows with one survey epoch, highest ratio to the 2P ceiling first:")
print(eq[['P_d', 'dv_max', 'vcirc_2P', 'ratio_2P', 'controls_above', 'duration', 'rule_scope']].head(12).to_string())
top = eq[eq.ratio_2P > ctrl.max()]
print(f"\nabove every control: {', '.join(top.index)}")
print("R1775: 142.3 km/s in one GALAH spectrum against a 2P ceiling of 89.3 km/s (1.59) and 112.5 at P (1.26):")
print("  at P the separation needs only a mildly eccentric orbit; twins at 2P cannot reach it.")

against = {'own secondary at P', 'own secondary at P (weak)', 'duration: 2P disfavoured',
           'duration: 2P excluded: eccentric at P', 'parity: alternate eclipses differ'}
ev = np.where(eq.rule_scope.isin(against) | eq.duration.isin(['2P disfavoured', '2P excluded: eccentric at P']), 'against twins at 2P',
              np.where(eq.rule_scope.eq('duration: consistent with 2P') | eq.duration.eq('consistent with 2P'), 'consistent with twins at 2P', 'untested'))
eq['photometry'] = ev
print("\nthe velocity ceiling against the photometric tests (equal-dip rows with a survey epoch):")
print(pd.crosstab(eq.photometry, pd.cut(eq.ratio_2P, [0, 0.5, 1.0, 1.1, 3], labels=['<0.5', '0.5-1.0', '1.0-1.1', '>1.1'])).to_string())
from math import comb
t = eq[eq.photometry != 'untested']
n_hi, n_ag, N = int((t.ratio_2P > 1.1).sum()), int((t.photometry == 'against twins at 2P').sum()), len(t)
k = int(((t.ratio_2P > 1.1) & (t.photometry == 'against twins at 2P')).sum())
if k == n_hi:
    print(f"\nall {n_hi} tested rows above 1.1 have photometry against twins at 2P ({n_ag} of {N} tested rows do); "
          f"chance by shuffling: {comb(n_ag, n_hi) / comb(N, n_hi):.3f}")
