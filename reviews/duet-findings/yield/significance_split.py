"""The fresh-band yield with every channel counted: what is left of the shortfall, and does it follow the companion's
mass or the orbit's significance?

Expected eclipsing systems per target are the mass-function-conditioned chance
(inclination-prior.csv, flat q unless stated) times the target's own on-sheet recovery from its injections
(injection-display.csv, on_sheet_flagged; the group mean where a target has none). Finds are the 61 accepted at
Gaia's period plus the six eclipsers that later passes found on these targets at Gaia's period (TIC 195525295,
398571726, 409052032, 273812442, 403114300, 220635855). Counts by primary class, minimum companion mass and orbit
significance, and Poisson fits of found/expected against M2 and significance.

Run from the repository root: python3 reviews/duet-findings/yield/significance_split.py
Needs numpy, pandas, scipy. Reads repository files only. Writes significance-split-output.txt.
"""
import os
import numpy as np, pandas as pd
from scipy.optimize import minimize
from scipy.stats import poisson
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = []
def P(*a): s = ' '.join(str(x) for x in a); print(s); OUT.append(s)
LATER = [195525295, 398571726, 409052032, 273812442, 403114300, 220635855]
FLAT = 'p_post flat q, q <= 1'

ip = pd.read_csv(os.path.join(HERE, 'inclination-prior.csv'))
dsp = pd.read_csv(os.path.join(HERE, 'injection-display.csv'))
y = pd.read_csv(os.path.join(HERE, 'fresh-band-yield.csv'))[['tic', 'significance', 'P']]
d = ip.merge(y, on='tic', how='left')
d = d.merge(dsp.groupby('tic').on_sheet_flagged.mean().rename('sheet'), left_on='tic', right_index=True, how='left')
d['eff'] = d.sheet.fillna(d.groupby('group').sheet.transform('mean'))
d['cls'] = np.where(d.giant, 'giant/subgiant', np.where(d.bp_rp > 1, 'dwarf, BP-RP > 1', 'dwarf, BP-RP <= 1'))
d['m2b'] = pd.cut(d.M2, [0, 0.4, 0.9, 99], labels=['< 0.4', '0.4-0.9', '> 0.9'])
d['sigb'] = pd.cut(d.significance, [0, 15, 30, 1e5], right=False, labels=['< 15', '15-30', '>= 30'])
d['all_found'] = d.found | d.tic.isin(LATER)

P('Expected (conditioned chance x own on-sheet recovery) against every channel\'s finds at Gaia\'s period')
for pc in [c for c in d.columns if c.startswith('p_post')]:
    d['ex'] = d[pc]*d.eff
    P(f'  {pc[7:]:45s} expected {d.ex.sum():6.1f}; accepted 61 ({61/d.ex.sum():.2f}); all channels {int(d.all_found.sum())} ({d.all_found.sum()/d.ex.sum():.2f})')
d['ex'] = d[FLAT]*d.eff

def table(keys):
    g = d.groupby(keys, observed=True).agg(targets=('tic', 'size'), expected=('ex', 'sum'), accepted=('found', 'sum'), all_channels=('all_found', 'sum'))
    g['all/expected'] = g.all_channels/g.expected
    g['P(<= all)'] = [poisson.cdf(a, e) for a, e in zip(g.all_channels, g.expected)]
    return g.round(3).to_string()
P('\nflat q, by primary class and minimum companion mass:'); P(table(['cls', 'm2b']))
P('\nby orbit significance:'); P(table(['sigb']))
P('\nby significance and primary class:'); P(table(['sigb', 'cls']))
P('\nby significance and minimum companion mass:'); P(table(['sigb', 'm2b']))

def pfit(z, fcol, ex):
    X = {'M2': np.log(z.M2/0.5), 'significance': np.log(z.significance/20)}
    res = {}
    for keys in [(), ('M2',), ('significance',), ('M2', 'significance')]:
        f = lambda p: -(z[fcol]*(p[0] + sum(p[i+1]*X[k] for i, k in enumerate(keys))) - z[ex]*np.exp(p[0] + sum(p[i+1]*X[k] for i, k in enumerate(keys)))).sum()
        r = minimize(f, np.zeros(1 + len(keys)), method='BFGS'); res[keys] = (r.fun, r.x[1:], np.sqrt(np.diag(r.hess_inv))[1:])
    s = []
    for k in [('M2',), ('significance',), ('M2', 'significance')]:
        f_, x, e = res[k]
        s.append(' and '.join(f'{n}^{v:.2f} ± {w:.2f}' for n, v, w in zip(k, x, e)) + f' (-2 ln L down {2*(res[()][0] - f_):.1f})')
    return '; '.join(s)
P('\nPoisson fits of found/expected (power laws in minimum companion mass and significance):')
for pc in [FLAT, 'p_post Moe & Di Stefano 2017 short-period q, q <= 1', 'p_post log-flat q, q <= 1']:
    for lab, cls in [('all', None), ('dwarfs', ['dwarf, BP-RP <= 1', 'dwarf, BP-RP > 1']), ('giants', ['giant/subgiant'])]:
        z = d[(d[pc]*d.eff > 0) & d.significance.notna()].copy(); z['e_'] = z[pc]*z.eff
        if cls: z = z[z.cls.isin(cls)]
        for fcol, fl in [('found', 'accepted'), ('all_found', 'all channels')] if lab == 'all' else [('all_found', 'all channels')]:
            P(f'  {pc[7:]:40s} {lab:6s} {fl:12s} ' + pfit(z, fcol, 'e_'))

open(os.path.join(HERE, 'significance-split-output.txt'), 'w').write('\n'.join(OUT) + '\n')
