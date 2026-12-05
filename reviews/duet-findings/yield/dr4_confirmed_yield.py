"""The fresh-band yield restricted to orbits that Gaia DR4 confirms.
Expected and found as in significance_split.py (mass-function-conditioned chance, flat q, times each target's own
on-sheet recovery; finds are the accepted plus the six later eclipsers at Gaia's period). A DR3 orbit counts as
confirmed when DR4's non-single-star table carries an SB-type solution (SB1, SB2, AstroSpectroSB1, and their
variants) at DR3's period, as tabulated for every yield target in reviews/2026-12-04-fable51-dec4-asks/lowm2_dr4.csv
(column dr4_P_match). Splits by confirmation, significance, primary class and minimum companion mass.
Run from the repository root: python3 reviews/duet-findings/yield/dr4_confirmed_yield.py
Needs numpy, pandas, scipy. Reads repository files only. Writes dr4-confirmed-yield-output.txt here."""
import os, numpy as np, pandas as pd
from scipy.stats import poisson
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = []
def P(*a): s = ' '.join(str(x) for x in a); print(s); OUT.append(s)
LATER = [195525295, 398571726, 409052032, 273812442, 403114300, 220635855]
FLAT = 'p_post flat q, q <= 1'
ip = pd.read_csv(os.path.join(HERE, 'inclination-prior.csv'))
dsp = pd.read_csv(os.path.join(HERE, 'injection-display.csv'))
y = pd.read_csv(os.path.join(HERE, 'fresh-band-yield.csv'))[['tic', 'significance', 'P']]
g4 = pd.read_csv('reviews/2026-12-04-fable51-dec4-asks/lowm2_dr4.csv')[['tic', 'dr4_types', 'dr4_P_match', 'dr4_K1', 'dr3_K1']]
d = ip.merge(y, on='tic', how='left').merge(g4, on='tic', how='left')
d = d.merge(dsp.groupby('tic').on_sheet_flagged.mean().rename('sheet'), left_on='tic', right_index=True, how='left')
d['eff'] = d.sheet.fillna(d.groupby('group').sheet.transform('mean'))
d['ex'] = d[FLAT]*d.eff
d['cls'] = np.where(d.giant, 'giant/subgiant', np.where(d.bp_rp > 1, 'dwarf, BP-RP > 1', 'dwarf, BP-RP <= 1'))
d['m2b'] = pd.cut(d.M2, [0, 0.4, 0.9, 99], labels=['< 0.4', '0.4-0.9', '> 0.9'])
d['sigb'] = pd.cut(d.significance, [0, 15, 30, 1e5], right=False, labels=['< 15', '15-30', '>= 30'])
d['all_found'] = d.found | d.tic.isin(LATER)
d['conf'] = np.where(d.dr4_P_match.isna(), 'not in DR4 table', np.where(d.dr4_P_match.astype(str) == 'True', 'confirmed', 'not confirmed'))
P(f'{len(d)} yield targets; {int(d.dr4_types.notna().sum())} matched to a DR4 row list; expected {d.ex.sum():.1f}, found {int(d.all_found.sum())}')

def table(keys):
    g = d.groupby(keys, observed=True).agg(targets=('tic', 'size'), expected=('ex', 'sum'), found=('all_found', 'sum'))
    g['found/expected'] = g.found/g.expected
    g['P(<= found)'] = [poisson.cdf(a, e) for a, e in zip(g.found, g.expected)]
    return g.round(3).to_string()
P('\nby DR4 confirmation:'); P(table(['conf']))
P('\nby significance and DR4 confirmation:'); P(table(['sigb', 'conf']))
c = d[d.conf == 'confirmed']
P('\nconfirmed orbits only:')
for keys in (['sigb'], ['cls'], ['m2b'], ['sigb', 'cls'], ['cls', 'm2b']):
    g = c.groupby(keys, observed=True).agg(targets=('tic', 'size'), expected=('ex', 'sum'), found=('all_found', 'sum'))
    g['found/expected'] = g.found/g.expected; g['P(<= found)'] = [poisson.cdf(a, e) for a, e in zip(g.found, g.expected)]
    P(g.round(3).to_string()); P('')
wc = pd.read_csv(os.path.join(HERE, '..', 'gaia-errors', 'window-centring.csv'))
w = wc.groupby('tic').agg(miss=('miss', 'mean'), w_err=('w_err', 'first'))
d = d.merge(w, left_on='tic', right_index=True, how='left')
d['ex_in'] = d.ex*(1 - d.miss.fillna(0))
d['werr'] = pd.cut(d.w_err, [0, 30, 60, 90, 1e4], right=False, labels=['< 30', '30-60', '60-90', '>= 90'])
P('With the windows where appoint.py put them: each target\'s expectation times the share of its A and B windows that')
P('hold Gaia\'s nominal conjunction (gaia-errors/window-centring.csv, miss); targets without saved windows keep theirs.')
P(f'  {int(d.miss.notna().sum())} targets with saved windows; expected {d.ex.sum():.1f} -> {d.ex_in.sum():.1f} inside the windows')
c = d[d.conf == 'confirmed']
for keys in (['sigb'], ['werr'], ['sigb', 'werr'], ['sigb', 'cls']):
    g = c.groupby(keys, observed=True).agg(targets=('tic', 'size'), expected=('ex', 'sum'), in_windows=('ex_in', 'sum'), found=('all_found', 'sum'))
    g['found/in_windows'] = g.found/g.in_windows; g['P(<= found)'] = [poisson.cdf(a, e) for a, e in zip(g.found, g.in_windows)]
    P('confirmed orbits, by ' + ' and '.join(keys) + ':'); P(g.round(3).to_string()); P('')
LEADS = {34308477: 'Z003', 313271160: 'E013', 372172730: 'E018', 398556213: 'E020', 1511057635: 'E026', 437230472: 'Z125', 149477061: 'E007'}
d['with_leads'] = d.all_found | d.tic.isin(LEADS)
P("with the G 11.5-12 leads whose events DR4 times (dr4_lead_cycles.py; E007 recurring in dr4_lead_predictions.py) counted as finds:")
P(d[d.tic.isin(LEADS)][['tic', 'significance', 'cls', 'M2', 'conf', 'ex']].assign(lead=lambda z: z.tic.map(LEADS)).round(3).to_string(index=False))
g = d.groupby('sigb', observed=True).agg(targets=('tic', 'size'), expected=('ex', 'sum'), found=('all_found', 'sum'), with_leads=('with_leads', 'sum'))
g['ratio'] = g.with_leads/g.expected; g['P(<= with_leads)'] = [poisson.cdf(a, e) for a, e in zip(g.with_leads, g.expected)]
P(g.round(3).to_string()); P(f'all: {int(d.with_leads.sum())} of {d.ex.sum():.1f} ({d.with_leads.sum()/d.ex.sum():.2f})'); P('')
f = d[d.all_found]
P('found systems whose DR3 orbit DR4 does not confirm:')
P(f[f.conf != 'confirmed'][['tic', 'significance', 'cls', 'M2', 'dr4_types', 'dr4_P_match']].to_string(index=False))
open(os.path.join(HERE, 'dr4-confirmed-yield-output.txt'), 'w').write('\n'.join(OUT) + '\n')
