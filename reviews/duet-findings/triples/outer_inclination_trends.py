"""Which tertiaries line up with their eclipsing pairs: Gaia DR4 outer-orbit inclinations against solution quality,
inner period and outer period.

Sample: catalogue rows whose Gaia DR4 astrometric orbit (Orbital, OrbitalAlternative, OrbitalPoorlyConstrained,
AstroSpectroSB1) has P > 10 x the eclipse period, one row per system (the most significant solution), from errata's
join reviews/2026-12-08-errata-run98-asks/dr4-orbits.csv. Inclinations folded to 0-90 deg; an isotropic orbit has
P(i >= x) = cos x (17% at >= 80, 50% below 60).
Trends: shares by solution type, significance and inclination error; by inner period and by outer period; a logistic
fit of P(i >= 80) on log P_in and log P_out with 500 bootstrap resamples.
Run from the repository root. Writes triples/outer-inclination-trends-output.txt."""
import numpy as np, pandas as pd
from scipy import stats
from scipy.optimize import minimize
OUT = []
def P_(s): print(s); OUT.append(s)

d = pd.read_csv('reviews/2026-12-08-errata-run98-asks/dr4-orbits.csv')
a = d[d.inclination.notna() & (d.nss_solution_type != 'EclipsingBinary')].copy()
a['ifold'] = np.where(a.inclination > 90, 180 - a.inclination, a.inclination)
t = a[a.period / a.eclipse_period_d > 10].sort_values('significance', ascending=False).drop_duplicates('row_id').copy()
t['ratio'] = t.period / t.eclipse_period_d


def line(name, g):
    x = g.ifold.values
    if len(x) == 0: return
    p = stats.kstest(1 - np.cos(np.radians(x)), 'uniform').pvalue
    P_(f'{name:34s} n {len(x):3d}  median {np.median(x):5.1f}  >=80 {np.mean(x >= 80)*100:3.0f}%  <60 {np.mean(x < 60)*100:3.0f}%  KS vs isotropic p {p:.1e}')


P_(f'tertiaries (P_out > 10 P_in, one per system): {len(t)}   isotropic: >=80 17%, <60 50%\n')
P_('by solution quality')
for k, g in t.groupby('nss_solution_type'): line(k, g)
for lo, hi in [(0, 10), (10, 20), (20, 1e9)]: line(f'significance {lo}-{hi:g}', t[(t.significance >= lo) & (t.significance < hi)])
for lo, hi in [(0, 3), (3, 8), (8, 1e9)]: line(f'inclination error {lo}-{hi:g} deg', t[(t.inclination_error >= lo) & (t.inclination_error < hi)])
P_('\nby inner (eclipse) period, d')
for lo, hi in [(0, 1.5), (1.5, 3), (3, 7), (7, 1e9)]: line(f'P_in {lo}-{hi:g}', t[(t.eclipse_period_d >= lo) & (t.eclipse_period_d < hi)])
P_('\nby outer period, d')
for lo, hi in [(0, 300), (300, 1000), (1000, 1e9)]: line(f'P_out {lo}-{hi:g}', t[(t.period >= lo) & (t.period < hi)])
P_('\nby period ratio P_out / P_in')
for lo, hi in [(10, 100), (100, 300), (300, 1e9)]: line(f'ratio {lo}-{hi:g}', t[(t.ratio >= lo) & (t.ratio < hi)])

P_('\nwithin significance >= 20 (P_out > 1000 d solutions are weaker: median significance 10.5 against 34.2)')
s20 = t[t.significance >= 20]
for lo, hi in [(0, 3), (3, 1e9)]: line(f'sig>=20, P_in {lo}-{hi:g}', s20[(s20.eclipse_period_d >= lo) & (s20.eclipse_period_d < hi)])
for lo, hi in [(0, 1000), (1000, 1e9)]: line(f'sig>=20, P_out {lo}-{hi:g}', s20[(s20.period >= lo) & (s20.period < hi)])
y = (t.ifold >= 80).astype(float).values
X = np.vstack([np.ones(len(t)), np.log10(t.eclipse_period_d) - 0.6, np.log10(t.period) - 2.7]).T
def nll(b, X=X, y=y):
    p = np.clip(1 / (1 + np.exp(-X @ b)), 1e-9, 1 - 1e-9); return -np.sum(y * np.log(p) + (1 - y) * np.log(1 - p))
r = minimize(nll, np.zeros(3)); se = np.sqrt(np.diag(r.hess_inv))
rng = np.random.default_rng(1); B = []
for _ in range(500):
    i = rng.integers(0, len(t), len(t)); B.append(minimize(nll, r.x, args=(X[i], y[i])).x)
lo, hi = np.percentile(np.array(B), [2.5, 97.5], axis=0)
P_(f'\nlogistic P(i >= 80) = 1/(1+exp(-(b0 + b1 (log P_in - 0.6) + b2 (log P_out - 2.7))))')
for k, n in enumerate(['b0', 'b1 per dex of P_in', 'b2 per dex of P_out']):
    P_(f'  {n:22s} {r.x[k]:+.2f} +- {se[k]:.2f}   bootstrap 95% {lo[k]:+.2f} .. {hi[k]:+.2f}')
P_(f'  correlation of log P_in with log P_out: {np.corrcoef(np.log10(t.eclipse_period_d), np.log10(t.period))[0, 1]:+.2f}')
open('reviews/duet-findings/triples/outer-inclination-trends-output.txt', 'w').write('\n'.join(OUT) + '\n')
