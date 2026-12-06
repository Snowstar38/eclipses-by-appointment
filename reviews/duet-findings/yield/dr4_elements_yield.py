"""The fresh-band yield recomputed on Gaia DR4's spectroscopic elements.
The yield model's eclipse chances use DR3's period, eccentricity, argument of periastron and mass function.
Low-significance DR3 orbits carry larger errors in all four, and a spurious eccentricity or a mass function set too
high both raise the chance of an eclipse. Here every fresh-band target with a DR4 spectroscopic row
(dr4-freshband-spectroscopic.csv) gets the same conditioned chance (inclination_prior.chance, flat q, q <= 1)
twice, once on DR3's elements and once on DR4's: DR4's P, e and omega, and the companion's minimum mass from
DR4's semi-amplitude, with the primary's mass, radius and window coverage unchanged. Each target's on-sheet
recovery and the finds are those of catalogued_fresh_finds.py (accepted, the six later eclipsers, the ten
catalogued eclipsers on Gaia's orbit and the seven DR4-timed leads).
Run from the repository root: python3 reviews/duet-findings/yield/dr4_elements_yield.py
Needs numpy, pandas, scipy. Writes dr4-elements-yield.csv and dr4-elements-yield-output.txt here."""
import os, sys, numpy as np, pandas as pd
from scipy.stats import poisson
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from inclination_prior import chance
OUT = []
def P_(*a): s = ' '.join(str(x) for x in a); print(s); OUT.append(s)
LATER = [195525295, 398571726, 409052032, 273812442, 403114300, 220635855]
LEADS = [34308477, 313271160, 372172730, 398556213, 1511057635, 437230472, 149477061]
G = 6.674e-11; MSUN = 1.989e30; DAY = 86400.

def m2min(P, K, e, M1):
    f = P*DAY*(K*1e3)**3*(1 - e*e)**1.5/(2*np.pi*G)/MSUN
    m = max(f, 1e-4)
    for _ in range(200): m = (f*(M1 + m)**2)**(1/3)
    return m, f

y = pd.read_csv(os.path.join(HERE, 'fresh-band-yield.csv'))
ip = pd.read_csv(os.path.join(HERE, 'inclination-prior.csv'))[['tic', 'p_post flat q, q <= 1']]
dsp = pd.read_csv(os.path.join(HERE, 'injection-display.csv'))
cat = pd.read_csv(os.path.join(HERE, 'fresh-band-catalogued.csv'))
dr4 = pd.read_csv(os.path.join(HERE, 'dr4-freshband-spectroscopic.csv'))
dr4 = dr4[dr4.solution_type != 'SB2'].drop_duplicates('tic')
d = y.merge(ip, on='tic').merge(dsp.groupby('tic').on_sheet_flagged.mean().rename('sheet'), left_on='tic', right_index=True, how='left')
d['eff'] = d.sheet.fillna(d.groupby('group').sheet.transform('mean'))
d['found'] = (d.accepted.notna() & ~d.off_gaia_period) | d.tic.isin(LATER) | d.tic.isin(cat[cat.verdict == 'Gaia orbit'].tic) | d.tic.isin(LEADS)
d = d.merge(dr4[['tic', 'solution_type', 'period', 'eccentricity', 'arg_periastron', 'semi_amplitude_primary', 'significance']]
            .rename(columns={'significance': 'sig4'}), on='tic', how='inner')
d = d[np.isfinite(d.semi_amplitude_primary) & np.isfinite(d.eccentricity) & (d.p_det > 0)].copy()
p3, p4, m4 = [], [], []
for r in d.itertuples():
    rng = np.random.default_rng(int(r.tic) % 2**32); p3.append(chance(r, rng))
    M2, _ = m2min(r.period, r.semi_amplitude_primary, r.eccentricity, r.M1)
    r4 = r._replace(P=r.period, e=r.eccentricity, omega=r.arg_periastron, M2=M2)
    rng = np.random.default_rng(int(r.tic) % 2**32); p4.append(chance(r4, rng)); m4.append(M2)
d['p3'] = p3; d['p4'] = p4; d['M2_dr4'] = m4
d['E3'] = d.p3*d.eff; d['E4'] = d.p4*d.eff
d['sigb'] = pd.cut(d.significance, [0, 15, 30, 1e5], right=False, labels=['< 15', '15-30', '>= 30'])
P_(f'{len(d)} fresh-band targets with a DR4 spectroscopic orbit and a nonzero DR3 chance; {int(d.found.sum())} found')
P_('medians by DR3 significance: |e4 - e3|, e3, e4, M2 DR4/DR3')
for b, g in d.groupby('sigb', observed=True):
    P_(f'  {b:6s}: {np.median(abs(g.eccentricity - g.e)):.3f}, {g.e.median():.3f}, {g.eccentricity.median():.3f}, {np.median(g.M2_dr4/g.M2):.3f}')
t = d.groupby('sigb', observed=True).agg(targets=('tic', 'size'), E_dr3=('E3', 'sum'), E_dr4=('E4', 'sum'), found=('found', 'sum'))
t = pd.concat([t, pd.DataFrame([t.sum()], index=['all'])])
t['found/E_dr3'] = t.found/t.E_dr3; t['found/E_dr4'] = t.found/t.E_dr4
t['P(<= found | dr4)'] = [poisson.cdf(a, b) for a, b in zip(t.found, t.E_dr4)]
P_('\nexpected finds (conditioned chance x on-sheet recovery) on DR3 and on DR4 elements:'); P_(t.round(3).to_string())
from scipy.optimize import minimize
x = d[(d.E3 > 0) & (d.E4 > 0)]; X = np.log(x.significance.values/30); yv = x.found.values.astype(float)
for nm, E in (('DR3 elements', x.E3.values), ('DR4 elements', x.E4.values)):
    nll = lambda b: (E*np.exp(b[0] + b[1]*X) - yv*(b[0] + b[1]*X)).sum()
    r = minimize(nll, [0, 0]); mu = E*np.exp(r.x[0] + r.x[1]*X)
    F = np.array([[mu.sum(), (mu*X).sum()], [(mu*X).sum(), (mu*X*X).sum()]]); se = np.sqrt(np.diag(np.linalg.inv(F)))
    P_(f'found/expected as significance^a, {nm}: a = {r.x[1]:.2f} +- {se[1]:.2f}')
d[['tic', 'significance', 'sig4', 'solution_type', 'P', 'period', 'e', 'eccentricity', 'omega', 'arg_periastron', 'M2', 'M2_dr4',
   'p3', 'p4', 'eff', 'found']].round(5).to_csv(os.path.join(HERE, 'dr4-elements-yield.csv'), index=False, lineterminator='\n')
open(os.path.join(HERE, 'dr4-elements-yield-output.txt'), 'w').write('\n'.join(OUT) + '\n')
