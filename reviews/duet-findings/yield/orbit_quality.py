"""Do Gaia's own fit-quality numbers flag the SB1 orbits whose predicted eclipses are missing?

For the fresh-band science targets (fresh-band-yield.csv), with the expected counts conditioned on the
mass function (inclination-prior.csv, flat q <= 1) and the search's on-sheet recovery per group:
1. Poisson fits of found/expected on log M2, log significance, goodness_of_fit, log RUWE and log K1.
2. Whether RUWE carries the orbit at all: the SB1 orbit predicts the primary's photocentre motion,
   alpha = a1 sin i x parallax x (1 - beta/B) (B = M2/(M1+M2), beta = the companion's G-band light share
   from a main-sequence Teff at M2), mas. Median regressions of log RUWE on log(a1 sin i x dilution) and log
   parallax separately, so the orbit's size is tested at fixed distance.

Run from the repository root: python3 reviews/duet-findings/yield/orbit_quality.py
Needs numpy, pandas, SciPy. Writes orbit-quality-output.txt here.
"""
import glob, json, os, numpy as np, pandas as pd
from scipy.optimize import minimize

HERE = os.path.dirname(os.path.abspath(__file__))
EFF = {'deep (>=60 ppt)': 0.99, 'shallow (<60 ppt)': 0.85, 'long (>30 h)': 0.46}
MS_T = np.array([(0.10, 2800), (0.20, 3200), (0.39, 3410), (0.50, 3680), (0.63, 4050), (0.76, 4830), (0.90, 5490),
                 (1.00, 5770), (1.18, 6100), (1.40, 6510), (1.70, 7220), (2.20, 9700), (3.0, 12000)])

def gaia_rows():
    g = {}
    for f in sorted(glob.glob('reviews/2026-11-05-*/fresh-band*/population.json')):
        if 'stage1' in f: continue
        for tic, v in json.load(open(f))['targets'].items():
            if not v.get('control') and v.get('files'): g[tic] = v['gaia']
    return g

def poisson(d, E, cols):
    X = np.column_stack([np.ones(len(d))] + [d[c].values for c in cols]); y = d.found.values.astype(float)
    nll = lambda b: (E*np.exp(X@b) - y*(X@b)).sum()
    r = minimize(nll, np.zeros(X.shape[1]), method='BFGS'); return r.x, np.sqrt(np.diag(r.hess_inv)), r.fun

def qreg(df, cols, nboot=200):
    X = np.column_stack([np.ones(len(df))] + [df[c].values for c in cols]); y = df.lr.values
    def fit(X, y, x0):
        L = lambda b: np.abs(y - X@b).sum()
        return minimize(L, x0, method='Nelder-Mead', options=dict(maxiter=20000, xatol=1e-7, fatol=1e-9)).x
    b = fit(X, y, np.zeros(X.shape[1])); rng = np.random.default_rng(7)
    bs = [fit(X[i], y[i], b) for i in (rng.integers(0, len(y), len(y)) for _ in range(nboot))]
    return b, np.std(bs, 0)

def main():
    d = pd.read_csv(os.path.join(HERE, 'fresh-band-yield.csv'), dtype={'tic': str})
    p = pd.read_csv(os.path.join(HERE, 'inclination-prior.csv'), dtype={'tic': str})[['tic', 'p_post flat q, q <= 1']]
    d = d.merge(p, on='tic'); g = gaia_rows()
    for k in ['goodness_of_fit', 'ruwe', 'semi_amplitude_primary', 'parallax']:
        d[k] = pd.to_numeric([g[t].get(k) for t in d.tic], errors='coerce')
    d['found'] = d.accepted.notna() & ~d.off_gaia_period
    d['E'] = d['p_post flat q, q <= 1']*d.group.map(EFF)
    out = open(os.path.join(HERE, 'orbit-quality-output.txt'), 'w')
    f = d[(d.E > 0) & np.isfinite(d.significance)].copy()
    f['lM2'] = np.log(f.M2/0.5); f['lsig'] = np.log(f.significance/30); f['gof'] = f.goodness_of_fit
    f['lruwe'] = np.log(f.ruwe); f['lK'] = np.log(f.semi_amplitude_primary/20)
    print(f'1. Poisson fits, found = expected (conditioned on f) x exp(...), {len(f)} targets, {int(f.found.sum())} found', file=out)
    for cols in [['lM2'], ['lM2', 'lsig'], ['lM2', 'lsig', 'gof', 'lruwe'], ['lK', 'lsig'], ['lM2', 'lK', 'lsig']]:
        b, se, nll = poisson(f, f.E.values, cols)
        print(f'  {"+".join(cols):22s} ' + '  '.join(f'{c} {x:+.2f}+-{s:.2f}' for c, x, s in zip(cols, b[1:], se[1:])) + f'   2NLL {2*nll:.1f}', file=out)
    lo = f[f.M2 < 0.4]
    print(f'\n  M2 < 0.4 by goodness_of_fit (expected, found): ' + ', '.join(
        f'{k} {v.E.sum():.1f}/{int(v.found.sum())}' for k, v in lo.groupby(pd.cut(lo.gof, [-9, 0, 1, 2, 40]), observed=True)), file=out)
    print(f'  M2 < 0.4 by RUWE: ' + ', '.join(
        f'{k} {v.E.sum():.1f}/{int(v.found.sum())}' for k, v in lo.groupby(pd.cut(lo.ruwe, [0, 1.1, 1.4, 2, 50]), observed=True)), file=out)
    # 2. RUWE against the orbit's predicted photocentre motion
    AU = 1.496e8
    d['a1sini'] = d.semi_amplitude_primary*d.P*86400*np.sqrt(1 - d.e**2)/(2*np.pi)/AU
    T2 = np.interp(d.M2, MS_T[:, 0], MS_T[:, 1]); lam = 0.65e-6
    fr = (d.R2/d.R1)**2*np.expm1(0.014388/(lam*d.teff))/np.expm1(0.014388/(lam*T2)); beta = fr/(1 + fr)
    dil = np.clip(1 - beta/(d.M2/(d.M1 + d.M2)), 0.01, None)
    d['alpha'] = d.a1sini*d.parallax*dil
    d = d[(d.alpha > 0) & np.isfinite(d.ruwe) & (d.parallax > 0)].copy()
    d['lr'] = np.log10(d.ruwe); d['lalpha'] = np.log10(d.alpha/0.1); d['lorb'] = np.log10(d.a1sini*dil); d['lplx'] = np.log10(d.parallax)
    print(f'\n2. log10 RUWE, median regressions (bootstrap errors); predicted photocentre alpha: median {d.alpha.median():.3f} mas, '
          f'90% below {d.alpha.quantile(.9):.3f}', file=out)
    for lab, s in [('all targets', d), ('found', d[d.found]), ('not found, M2 < 0.4', d[~d.found & (d.M2 < 0.4)]),
                   ('not found, M2 >= 0.4', d[~d.found & (d.M2 >= 0.4)])]:
        b1, e1 = qreg(s, ['lalpha']); b2, e2 = qreg(s, ['lorb', 'lplx', 'bp_rp'])
        print(f'  {lab:22s} n {len(s):4d}: on log alpha {b1[1]:+.3f}+-{e1[1]:.3f};  split: orbit size {b2[1]:+.3f}+-{e2[1]:.3f}, '
              f'parallax {b2[2]:+.3f}+-{e2[2]:.3f}, BP-RP {b2[3]:+.3f}+-{e2[3]:.3f}', file=out)

if __name__ == '__main__':
    main()
