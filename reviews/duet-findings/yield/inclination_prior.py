"""Eclipse chances conditioned on the measured mass function, against the isotropic yield model.

fresh_band_yield.py gives every Gaia SB1 orbit an isotropic inclination with the companion fixed at its
minimum mass. But the mass function f = (M2 sin i)^3/(M1+M2)^2 ties M2 to i: a small f is more often a
heavier companion seen at low inclination, and an f near the primary's mass can only be met near edge-on.
Here each orbit gets the posterior over cos i given f, with a companion mass-ratio prior (flat in
q = M2/M1 on 0.05-qmax; log-flat; or Moe & Di Stefano's short-period distribution), the primary's mass uncertain (dwarfs x exp(N(0, 0.15)), giants uniform 1.0-2.0
Msun, or 1.0-3.0), and the same windows, depth floor and radii as the yield model. The found rate is then compared with
the companion's minimum mass under both models, with the search's measured recovery per group
(deep 0.99, shallow 0.85, long 0.46; injection-recovery entry).

Run from the repository root: python3 reviews/duet-findings/yield/inclination_prior.py
Needs numpy, pandas, SciPy. Reads fresh-band-yield.csv; writes inclination-prior.csv and
inclination-prior-output.txt here.
"""
import os, numpy as np, pandas as pd
from scipy.optimize import minimize

HERE = os.path.dirname(os.path.abspath(__file__))
G = 6.674e-11; MSUN = 1.989e30; RSUN = 6.957e8; DAY = 86400.
EFF = {'deep (>=60 ppt)': 0.99, 'shallow (<60 ppt)': 0.85, 'long (>30 h)': 0.46}

def r2(M): return np.where(M < 1.2, M**0.8, 1.11*M**0.57)

QG = np.linspace(0.1, 1.0, 9001)
def mds(q, qmax=1.0, f_twin=0.1):
    """Moe & Di Stefano 2017 for solar-type primaries at P < 100 d: q^0.3 on 0.1-0.3, q^-0.5 above,
    and a twin excess holding f_twin of the pairs at q > 0.95."""
    shape = lambda x: np.where(x < 0.3, (x/0.3)**0.3, (x/0.3)**-0.5)
    norm = shape(QG).mean()*0.9; twin = f_twin/(1 - f_twin)*norm/0.05
    return ((q >= 0.1) & (q <= qmax))*(shape(q) + np.where(q > 0.95, twin, 0.))

def chance(r, rng, prior='flat', qmax=1.0, giants=(1.0, 2.0), n_i=2000, n_m=24, dmin=2.0):
    f = r.M2**3/(r.M1 + r.M2)**2
    ci = (np.arange(n_i) + 0.5)/n_i; si = np.sqrt(1 - ci*ci)
    M1s = rng.uniform(*giants, n_m) if r.giant else r.M1*np.exp(rng.normal(0, 0.15, n_m))
    num = den = 0.
    for M1 in M1s:
        R1 = r.R1   # from luminosity and Teff, independent of the mass draw
        M2 = np.full(n_i, max(r.M2, 1e-3))
        for _ in range(120): M2 = (f*(M1 + M2)**2)**(1/3)/si
        q = M2/M1
        dfdm = si**3*(3*M2**2*(M1 + M2) - 2*M2**3)/(M1 + M2)**3
        if prior == 'flat': phi = ((q >= 0.05) & (q <= qmax)).astype(float)
        elif prior == 'logflat': phi = ((q >= 0.05) & (q <= qmax))/q
        elif prior == 'mds': phi = mds(q, qmax)
        else: raise ValueError(prior)
        w = phi/dfdm
        if w.sum() == 0: continue
        R2 = r2(M2); a = ((G*(M1 + M2)*MSUN*(r.P*DAY)**2)/(4*np.pi**2))**(1/3)/RSUN
        om = np.radians(r.omega); e = r.e; miss = np.ones(n_i)
        for s in (1, -1):
            rc = a*(1 - e*e)/(1 + s*e*np.sin(om)); b = rc*ci/(R1 + R2)
            ok = (b < 1) & (1e3*np.minimum(R2/R1, 1)**2 >= dmin)
            miss *= np.where(ok, 1 - r.coverage, 1.)
        num += (w*(1 - miss)).sum(); den += w.sum()
    return num/den if den > 0 else 0.

def poisson(d, E, cols):
    X = np.column_stack([np.ones(len(d))] + [d[c].values for c in cols]); y = d.found.values.astype(float)
    m = E > 0; X, y, E = X[m], y[m], E[m]
    nll = lambda b: (E*np.exp(X@b) - y*(X@b)).sum()
    r = minimize(nll, np.zeros(X.shape[1]), method='BFGS'); return r.x, np.sqrt(np.diag(r.hess_inv))

def main():
    d = pd.read_csv(os.path.join(HERE, 'fresh-band-yield.csv'), dtype={'tic': str})
    d['found'] = d.accepted.notna() & ~d.off_gaia_period
    d = d[d.p_det > 0].copy()
    d['E_iso'] = d.p_det*d.group.map(EFF)
    out = open(os.path.join(HERE, 'inclination-prior-output.txt'), 'w')
    print(f'{len(d)} fresh-band SB1 targets with a nonzero isotropic chance; {int(d.found.sum())} found at Gaia\'s period', file=out)
    print('isotropic, by group: ' + ', '.join(f'{k} {v:.1f} (found {int(d[d.group == k].found.sum())})'
          for k, v in d.groupby('group').E_iso.sum().items()), file=out)
    bins = [0, 0.25, 0.4, 0.6, 0.9, 10]; d['M2 bin'] = pd.cut(d.M2, bins)
    d['lM2'] = np.log(d.M2/0.5); d['lsig'] = np.log(d.significance/30)
    for lab, kw in [('flat q, q <= 1', {}), ('flat q, q <= 0.85 (near-twins would be SB2)', dict(qmax=0.85)),
                    ('log-flat q, q <= 1', dict(prior='logflat')),
                    ('Moe & Di Stefano 2017 short-period q, q <= 1', dict(prior='mds')),
                    ('flat q, q <= 1, giants 1.0-3.0 Msun', dict(giants=(1.0, 3.0)))]:
        rng = np.random.default_rng(20261204)
        d['p_post'] = [chance(r, rng, **kw) for r in d.itertuples()]
        d['E_post'] = d.p_post*d.group.map(EFF)
        t = d.groupby('M2 bin', observed=True).agg(targets=('tic', 'size'), E_iso=('E_iso', 'sum'), E_post=('E_post', 'sum'), found=('found', 'sum'))
        t['found/E_iso'] = t.found/t.E_iso; t['found/E_post'] = t.found/t.E_post
        print(f'\n[{lab}] expected {d.E_iso.sum():.1f} isotropic, {d.E_post.sum():.1f} conditioned on f; found {int(d.found.sum())}', file=out)
        print(t.round(2).to_string(), file=out)
        dd = d[np.isfinite(d.significance)]
        for nm, E in [('isotropic', dd.E_iso.values), ('conditioned', dd.E_post.values)]:
            b, se = poisson(dd, E, ['lM2']); b2, se2 = poisson(dd, E, ['lM2', 'lsig'])
            print(f'  Poisson, {nm:11s}: found/expected ~ M2^{b[1]:.2f}+-{se[1]:.2f}; with significance beside it M2^{b2[1]:.2f}+-{se2[1]:.2f}, '
                  f'sig^{b2[2]:.2f}+-{se2[2]:.2f}', file=out)
        d['p_post ' + lab.split(' (')[0]] = d.p_post.round(4)
        print('  by group, expected x on-sheet recovery: ' + ', '.join(f'{k} {v:.1f} (found {int(d[d.group == k].found.sum())})'
              for k, v in d.groupby('group').E_post.sum().items()), file=out)
    # where the remaining low-mass shortfall sits (flat q, q <= 1)
    c = 'p_post flat q, q <= 1'; d['E'] = d[c]*d.group.map(EFF)
    d['class'] = np.where(d.giant, 'giant/subgiant', np.where(d.bp_rp > 1.0, 'dwarf, BP-RP > 1', 'dwarf, BP-RP <= 1'))
    d['companion'] = pd.cut(d.M2, [0, 0.4, 0.9, 10], labels=['M2 < 0.4', '0.4-0.9', '> 0.9'])
    t = d.groupby(['class', 'companion'], observed=True).agg(targets=('tic', 'size'), expected=('E', 'sum'), found=('found', 'sum'),
        R1=('R1', 'median'), depth_ppt=('depth_ppt', 'median'), dur_h=('dur_h', 'median'))
    t['found/expected'] = t.found/t.expected
    print('\nflat q, q <= 1, by primary class and companion minimum mass (medians of the isotropic depth and duration):', file=out)
    print(t.round(2).to_string(), file=out)
    keep = ['tic', 'M1', 'M2', 'giant', 'bp_rp', 'group', 'p_det', 'found'] + [c for c in d.columns if c.startswith('p_post ')]
    d[keep].to_csv(os.path.join(HERE, 'inclination-prior.csv'), index=False, lineterminator='\n')

if __name__ == '__main__':
    main()
