"""Do Gaia DR4's spectroscopic phases put the fresh-band conjunctions inside the windows the search used?
Windows: every window the frozen appoint.py saved for the five fresh-band cohorts (appointment-results/*.json).
DR4: each target's highest-significance spectroscopic solution (SB1, AstroSpectroSB1, SB1ScanAngleK1(2),
EclipsingSpectroSB1, SB2) within 2% of DR3's period, from dr4-freshband-spectroscopic.csv (errata's DR4 pull);
astrometric rows are left out because their omega carries a 180 deg ambiguity (Gaia errors). DR4 T_p is
converted to BTJD with +936.875 (J2017.5).
1. Positive control: for accepted eclipsers, the eclipse time (the window's best box, SNR > 8, conjunction kind
   with the most such boxes) against DR3's window centre and DR4's conjunction.
2. For every window, whether DR4's conjunction falls within its half-width; by DR3 significance and found.
3. The yield of dr4_confirmed_yield.py with each target's expectation cut by the share of its windows that hold
   DR4's conjunction.
Run from the repository root: python3 reviews/duet-findings/yield/dr4_window_phases.py
Needs numpy, pandas, scipy. Writes dr4-window-phases.csv and dr4-window-phases-output.txt here."""
import glob, json, os, numpy as np, pandas as pd
from scipy.stats import poisson
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = []
def P_(*a): s = ' '.join(str(x) for x in a); print(s); OUT.append(s)
SPEC = ['SB1', 'AstroSpectroSB1', 'SB1ScanAngleK1', 'SB1ScanAngleK12', 'EclipsingSpectroSB1', 'SB2']
LATER = [195525295, 398571726, 409052032, 273812442, 403114300, 220635855]

def mean_anom(nu, e):
    E = 2*np.arctan2(np.sqrt(1 - e)*np.sin(nu/2), np.sqrt(1 + e)*np.cos(nu/2)); return (E - e*np.sin(E)) % (2*np.pi)

rows, seen = [], set()
for pop in sorted(glob.glob('reviews/**/fresh-band*/population.json', recursive=True)):
    if 'stage1' in pop: continue
    T = json.load(open(pop))['targets']; rd = os.path.join(os.path.dirname(pop), 'appointment-results')
    for tic, v in T.items():
        f = os.path.join(rd, f'{tic}.json')
        if tic in seen or not os.path.exists(f): continue
        seen.add(tic); d = json.load(open(f))
        for x in d.get('windows') or []:
            b = x.get('best') or {}
            rows.append(dict(tic=int(tic), kind=x['kind'], sector=x['sector'], tc=x['tc'], hw=x['hw'], sig=x['sig'], bt=b.get('t'), bsnr=b.get('snr')))
W = pd.DataFrame(rows)
S = pd.read_csv(os.path.join(HERE, 'dr4-freshband-spectroscopic.csv'))
S = S[S.solution_type.isin(SPEC) & ((S.period - S.period_dr3).abs()/S.period_dr3 < 0.02)]
S = S.sort_values('significance', ascending=False).drop_duplicates('tic')
M = W.merge(S, on='tic')
e = M.eccentricity.fillna(0).values; w = M.arg_periastron.fillna(0).values
c0 = M.t_periastron + 936.875 + mean_anom(np.where(M.kind == 'A', np.pi/2, 1.5*np.pi) - np.radians(w), e)/(2*np.pi)*M.period
M['n4'] = np.round((M.tc - c0)/M.period); M['tc4'] = c0 + M.n4*M.period; M['d4'] = M.tc4 - M.tc
M['in4'] = M.d4.abs() <= M.hw
M['s4'] = np.sqrt(M.t_periastron_error.fillna(0)**2 + (M.n4*M.period_error.fillna(0))**2)
y = pd.read_csv(os.path.join(HERE, 'fresh-band-yield.csv'))[['tic', 'accepted']]
M = M.merge(y, on='tic', how='left')
P_(f'{W.tic.nunique()} targets with saved windows ({len(W)} windows); {M.tic.nunique()} with a DR4 spectroscopic solution at DR3\'s period ({len(M)} windows)')
P_(f'DR4 conjunction error (T_p and period, at the window): median {M.s4.median():.2f} d; DR3 window spread sig: median {M.sig.median():.2f} d')

P_('\n1. Accepted eclipsers: eclipse time against DR3\'s window centre and DR4\'s conjunction')
F = M[M.accepted.notna() & (M.bsnr > 8)].copy()
k = F.groupby(['tic', 'kind']).size().rename('n').reset_index().sort_values('n', ascending=False).drop_duplicates('tic')
F = F.merge(k[['tic', 'kind']], on=['tic', 'kind'])
g = F.assign(e3=F.bt - F.tc, e4=F.bt - F.tc4).groupby('tic').agg(e3=('e3', 'median'), e4=('e4', 'median'), st=('solution_type', 'first'), sig4=('significance', 'first'), P=('period', 'first'))
g['a3'] = g.e3.abs(); g['a4'] = g.e4.abs()
P_(f'   {len(g)} eclipsers: median |eclipse - DR3 centre| {g.a3.median():.2f} d, |eclipse - DR4 conjunction| {g.a4.median():.2f} d; DR4 closer for {int((g.a4 < g.a3).sum())}')
for st, s in g.groupby('st'): P_(f'   {st:16} {len(s):3}: DR3 {s.a3.median():.2f} d, DR4 {s.a4.median():.2f} d')
bad = g[g.a4 > 5]
P_(f'   DR4 off by more than 5 d: {len(bad)}: ' + ', '.join(f'TIC {t} ({r.st}, significance {r.sig4:.1f}, {r.e4:+.1f} d)' for t, r in bad.iterrows()))
g.round(3).to_csv(os.path.join(HERE, 'dr4-window-phases.csv'))

P_('\n2. Windows holding DR4\'s conjunction, by DR3 significance (share of windows; targets)')
t = M.groupby('tic').agg(in4=('in4', 'mean'), sig3=('significance_dr3', 'first'), found=('accepted', lambda x: x.notna().any()), r=('d4', lambda x: np.median(np.abs(x))), hw=('hw', 'median'))
t['sigb'] = pd.cut(t.sig3, [0, 15, 30, 1e5], right=False, labels=['< 15', '15-30', '>= 30'])
P_(t.groupby(['sigb', 'found'], observed=True).agg(targets=('in4', 'size'), share_in=('in4', 'mean'), median_offset_over_hw=('r', lambda x: 0)).drop(columns='median_offset_over_hw').round(3).to_string())

P_('\n3. Yield with each target\'s expectation cut by its share of windows that hold DR4\'s conjunction')
FLAT = 'p_post flat q, q <= 1'
ip = pd.read_csv(os.path.join(HERE, 'inclination-prior.csv'))
dsp = pd.read_csv(os.path.join(HERE, 'injection-display.csv'))
yy = pd.read_csv(os.path.join(HERE, 'fresh-band-yield.csv'))[['tic', 'significance']]
d = ip.merge(yy, on='tic', how='left')
d = d.merge(dsp.groupby('tic').on_sheet_flagged.mean().rename('sheet'), left_on='tic', right_index=True, how='left')
d['eff'] = d.sheet.fillna(d.groupby('group').sheet.transform('mean')); d['ex'] = d[FLAT]*d.eff
d['all_found'] = d.found | d.tic.isin(LATER)
d = d.merge(t[['in4']], left_on='tic', right_index=True, how='left')
d['has4'] = d.in4.notna(); d['ex4'] = d.ex*d.in4.fillna(1)
d['sigb'] = pd.cut(d.significance, [0, 15, 30, 1e5], right=False, labels=['< 15', '15-30', '>= 30'])
G = d[d.has4].groupby('sigb', observed=True).agg(targets=('tic', 'size'), expected=('ex', 'sum'), in_DR4_windows=('ex4', 'sum'), found=('all_found', 'sum'))
G['found/in'] = G.found/G.in_DR4_windows; G['P(<= found)'] = [poisson.cdf(a, b) for a, b in zip(G.found, G.in_DR4_windows)]
P_('   targets with a DR4 spectroscopic solution at DR3\'s period:'); P_(G.round(3).to_string())

P_('\n4. Does DR4\'s own significance predict which orbits yield eclipses? (same targets; finds as above, then with the')
P_('   catalogued eclipsers on Gaia\'s orbit and the DR4-timed leads, catalogued_fresh_finds.py)')
from scipy.optimize import minimize
cat = pd.read_csv(os.path.join(HERE, 'fresh-band-catalogued.csv')); CAT = cat[cat.verdict == 'Gaia orbit'].tic.tolist()
LEADS = [34308477, 313271160, 372172730, 398556213, 1511057635, 437230472, 149477061]
x = d[d.has4 & (d.ex > 0)].merge(S[['tic', 'significance']].rename(columns={'significance': 'sig4'}), on='tic')
P_(f'   {len(x)} targets; DR4/DR3 significance ratio median {np.median((x.sig4/x.significance)[x.significance < 15]):.2f} below DR3 significance 15, '
   f'{np.median((x.sig4/x.significance)[x.significance >= 30]):.2f} at 30 or more')
x['f2'] = x.all_found | x.tic.isin(CAT) | x.tic.isin(LEADS)
for col in ('all_found', 'f2'):
    for cols in (['significance'], ['sig4'], ['significance', 'sig4']):
        X = np.log(x[cols].values.astype(float)); n = x[col].values.astype(float)
        nll = lambda p: np.sum(x.ex.values*np.exp(p[0] + X@p[1:]) - n*(p[0] + X@p[1:]))
        r = minimize(nll, np.zeros(1 + len(cols)), method='BFGS'); r0 = minimize(lambda p: nll(np.r_[p[0], np.zeros(len(cols))]), [0.], method='BFGS')
        mu = x.ex.values*np.exp(r.x[0] + X@r.x[1:]); A = np.c_[np.ones(len(x)), X]; F = (A*mu[:, None]).T@A; e = np.sqrt(np.diag(np.linalg.inv(F)))[1:]
        P_(f'   finds {"accepted + later" if col == "all_found" else "+ catalogued + leads"}: rate ~ ' + ' * '.join(f'{c}^({a:.2f} +- {b:.2f})' for c, a, b in zip(cols, r.x[1:], e))
           + f'; -2 ln L down {2*(r0.fun - r.fun):.1f}')
open(os.path.join(HERE, 'dr4-window-phases-output.txt'), 'w').write('\n'.join(OUT) + '\n')
