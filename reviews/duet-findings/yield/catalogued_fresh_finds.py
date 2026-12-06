"""The fresh-band yield with the catalogued eclipsers that sit on Gaia's orbit counted as finds.
The cohorts set aside targets with an exact prior eclipsing-binary identity (IJspeert et al. 2024, Prsa et al. 2022)
before review, and a few more carry a VSX EA entry, so none of them is among the accepted finds, while the yield
model expects eclipses on them like any other target. fresh-band-catalogued.csv lists every fresh-band yield target
with such an identity (the cohorts' exact-prior lists, queue flags and VSX cones within 10 arcsec) and what the light
curves show at Gaia DR4's conjunctions (dr4_conjunction_search.py; plots by eye). Expectations and finds are those
of significance_split.py (flat q, each target's own on-sheet recovery; finds the accepted plus the six later
eclipsers), then with the ten catalogued eclipsers on Gaia's orbit, then also with the seven G 11.5-12 leads whose
events DR4 times (dr4_lead_cycles.py, dr4_lead_predictions.py).
Run from the repository root: python3 reviews/duet-findings/yield/catalogued_fresh_finds.py
Needs numpy, pandas, scipy. Writes catalogued-fresh-finds-output.txt here."""
import os, numpy as np, pandas as pd
from scipy.stats import poisson
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = []
def P_(*a): s = ' '.join(str(x) for x in a); print(s); OUT.append(s)
LATER = [195525295, 398571726, 409052032, 273812442, 403114300, 220635855]
LEADS = [34308477, 313271160, 372172730, 398556213, 1511057635, 437230472, 149477061]
ip = pd.read_csv(os.path.join(HERE, 'inclination-prior.csv')); dsp = pd.read_csv(os.path.join(HERE, 'injection-display.csv'))
y = pd.read_csv(os.path.join(HERE, 'fresh-band-yield.csv'))[['tic', 'significance']]
d = ip.merge(y, on='tic', how='left').merge(dsp.groupby('tic').on_sheet_flagged.mean().rename('sheet'), left_on='tic', right_index=True, how='left')
d['eff'] = d.sheet.fillna(d.groupby('group').sheet.transform('mean')); d['ex'] = d['p_post flat q, q <= 1']*d.eff
cat = pd.read_csv(os.path.join(HERE, 'fresh-band-catalogued.csv'))
CAT = cat[cat.verdict == 'Gaia orbit'].tic.tolist()
s = pd.read_csv(os.path.join(HERE, 'dr4-conjunction-search.csv'))
P_(f'{len(cat)} fresh-band yield targets with a catalogued eclipsing-binary identity; {len(CAT)} show eclipses on Gaia\'s orbit:')
for _, r in cat.iterrows():
    z = s[s.tic == r.tic].sort_values('Z', ascending=False).head(1)
    zz = f'best DR4-conjunction box: kind {z.kind.iloc[0]}, Z {z.Z.iloc[0]:.0f}, {z.depth_ppt.iloc[0]:.1f} ppt, {int(z.nev.iloc[0])} events' if len(z) else 'no DR4 spectroscopic row'
    sig = d.loc[d.tic == r.tic, 'significance']
    P_(f'  TIC {r.tic} (significance {sig.iloc[0]:.1f}; {r.catalogue}): {r.verdict}. {zz}')
d['f0'] = d.found | d.tic.isin(LATER); d['f1'] = d.f0 | d.tic.isin(CAT); d['f2'] = d.f1 | d.tic.isin(LEADS)
d['sigb'] = pd.cut(d.significance, [0, 15, 30, 1e5], right=False, labels=['< 15', '15-30', '>= 30'])
g = d.groupby('sigb', observed=True).agg(targets=('tic', 'size'), expected=('ex', 'sum'), found=('f0', 'sum'), with_catalogued=('f1', 'sum'), with_leads=('f2', 'sum'))
tot = pd.DataFrame([g.sum()], index=['all']); g = pd.concat([g, tot])
for c in ('found', 'with_catalogued', 'with_leads'): g[c + '/exp'] = g[c]/g.expected
g['P(<= with_leads)'] = [poisson.cdf(a, b) for a, b in zip(g.with_leads, g.expected)]
P_('\nby DR3 significance:'); P_(g.round(3).to_string())
from scipy.optimize import minimize
for col in ('f0', 'f1', 'f2'):
    x = d[d.ex > 0]; X = np.log(x.significance.values)
    nll = lambda p: np.sum(x.ex*np.exp(p[0] + p[1]*X) - x[col]*(p[0] + p[1]*X))
    r = minimize(nll, [0., 0.], method='BFGS'); r0 = minimize(lambda p: nll([p[0], 0.]), [0.], method='BFGS')
    mu = x.ex.values*np.exp(r.x[0] + r.x[1]*X); F = np.array([[mu.sum(), (mu*X).sum()], [(mu*X).sum(), (mu*X*X).sum()]])
    P_(f'found/expected as significance^a ({col}): a = {r.x[1]:.2f} +- {np.sqrt(np.linalg.inv(F)[1, 1]):.2f}, -2 ln L down {2*(r0.fun - r.fun):.1f}')
open(os.path.join(HERE, 'catalogued-fresh-finds-output.txt'), 'w').write('\n'.join(OUT) + '\n')
