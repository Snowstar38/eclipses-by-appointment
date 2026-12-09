"""Gaia DR4 astrometric outer orbits of the catalogue's eclipsing pairs: are the tertiaries' orbits edge-on like the
pairs they carry?

Input: errata's join of Gaia DR4 NssTwoBodyOrbit onto the catalogue (reviews/2026-12-08-errata-run98-asks/dr4-orbits.csv)
and errata's control of DR4 orbits at P < 100 d (dr4-inclination-control.csv, same folder); catalogue/systems-table.csv
for each row's discovery method.
Outer orbits: astrometric solutions (Orbital, OrbitalAlternative, OrbitalPoorlyConstrained, AstroSpectroSB1) with a
period more than 10 times the eclipse period; one per row (AstroSpectroSB1 first, then Orbital, Alternative, Poorly
Constrained). Inclinations are folded to 0-90 deg (i and 180 - i are the same tilt). Isotropic orbits have cos i
uniform. The eclipsing pair is edge-on, so a tertiary at mutual inclination phi has cos i_out = sin(phi) sin(psi), psi
uniform (the node about the pair's pole is unknown). Model: a fraction f of tertiaries with phi drawn from a half-normal
of width sigma, the rest isotropic; maximum likelihood on cos i_out over a grid, the aligned component's density from
2e6 draws. Inclination errors (median 1.4 deg) are ignored.
Run from the repository root: python3 reviews/duet-findings/triples/outer_inclinations.py
(writes outer-inclinations-output.txt and dr4-outer-inclinations.csv next to this script)."""
import numpy as np, pandas as pd
D = 'reviews/2026-12-08-errata-run98-asks/'; HERE = 'reviews/duet-findings/triples/'
OUT = []
def P_(s): print(s); OUT.append(s)
AST = ['AstroSpectroSB1', 'Orbital', 'OrbitalAlternative', 'OrbitalPoorlyConstrained']
d = pd.read_csv(D + 'dr4-orbits.csv'); d['ratio'] = d.period/d.eclipse_period_d
a = d[d.nss_solution_type.isin(AST) & d.inclination.notna()].copy()
P_(f'catalogue rows with a DR4 astrometric inclination: {a.row_id.nunique()} rows, {len(a)} solutions; period / eclipse period: '
   + ', '.join(f'{lab} {n}' for lab, n in zip(['< 0.9', '0.9-1.1', '1.1-10', '> 10'],
                                             pd.cut(a.ratio, [0, 0.9, 1.1, 10, 1e12]).value_counts(sort=False).values)))
o = a[a.ratio > 10].assign(r=lambda x: x.nss_solution_type.map({k: i for i, k in enumerate(AST)}))
o = o.sort_values('r').drop_duplicates('row_id').drop(columns='r')
o['i_fold'] = np.where(o.inclination > 90, 180 - o.inclination, o.inclination)
cat = pd.read_csv('catalogue/systems-table.csv')[['row_id', 'confidence', 'method_category']]
o = o.merge(cat, on='row_id', how='left')
inner = a[(a.ratio > 0.9) & (a.ratio < 1.1)]; fi_in = np.where(inner.inclination > 90, 180 - inner.inclination, inner.inclination)
c = pd.read_csv(D + 'dr4-inclination-control.csv'); c = c[c.nss_solution_type.isin(AST) & c.inclination.notna()]
fc = np.where(c.inclination > 90, 180 - c.inclination, c.inclination)

def line(lab, x):
    x = np.asarray(x); return (f'  {lab:44s} n {len(x):4d}  median {np.median(x):5.1f}  >= 80: {np.mean(x >= 80):.2f}  '
                              f'>= 70: {np.mean(x >= 70):.2f}  >= 60: {np.mean(x >= 60):.2f}  < 30: {np.mean(x < 30):.2f}')
P_('\nfolded inclination (isotropic: >= 80 0.17, >= 70 0.34, >= 60 0.50, < 30 0.13)')
P_(line('outer orbits (P > 10 x eclipse period), all', o.i_fold))
P_(line('  outer P < 1000 d', o.i_fold[o.period < 1000]))
P_(line('  outer P >= 1000 d', o.i_fold[o.period >= 1000]))
P_(line('  significance >= 10', o.i_fold[o.significance >= 10]))
P_(line('  confirmed rows', o.i_fold[o.confidence == 'confirmed']))
for m in o.method_category.value_counts().index[:3]:
    P_(line('  found by: ' + m, o.i_fold[o.method_category == m]))
P_(line('inner orbits (astrometry at the eclipse period)', fi_in))
P_(line('control: DR4 astrometric orbits at P < 100 d', fc))
P_(line('  control P 20-100 d', fc[(c.period > 20).values]))

from scipy.stats import kstest, ks_2samp
u = np.cos(np.radians(o.i_fold.values))
P_(f'\nKS of cos i_out against uniform (isotropic): D {kstest(u, "uniform").statistic:.3f}, p {kstest(u, "uniform").pvalue:.1e}; '
   f'against the control: D {ks_2samp(u, np.cos(np.radians(fc))).statistic:.3f}, p {ks_2samp(u, np.cos(np.radians(fc))).pvalue:.1e}; '
   f'control against uniform: p {kstest(np.cos(np.radians(fc)), "uniform").pvalue:.2f}')

rng = np.random.default_rng(1)
z = np.abs(rng.standard_normal(2_000_000)); psi = rng.uniform(0, 2*np.pi, 2_000_000)
edges = np.linspace(0, 1, 201); mid = (edges[:-1] + edges[1:])/2
def aligned_pdf(sig):
    phi = np.radians(sig)*z; uu = np.abs(np.sin(np.clip(phi, 0, np.pi/2))*np.sin(psi))
    h, _ = np.histogram(uu, edges, density=True); return h
def fitmix(uu, label):
    sigs = np.arange(1, 61, 1.0); fs = np.linspace(0, 1, 101); best = (-np.inf, None, None); L = np.zeros((len(sigs), len(fs)))
    k = np.clip(np.digitize(uu, edges) - 1, 0, 199)
    for i, s in enumerate(sigs):
        h = aligned_pdf(s)[k] + 1e-9
        for j, f in enumerate(fs):
            L[i, j] = np.sum(np.log(f*h + (1 - f)))
    i, j = np.unravel_index(np.argmax(L), L.shape)
    prof_f = L.max(axis=0); ok = fs[prof_f >= L.max() - 0.5]; prof_s = L.max(axis=1); oks = sigs[prof_s >= L.max() - 0.5]
    P_(f'  {label}: aligned fraction f {fs[j]:.2f} ({ok.min():.2f}-{ok.max():.2f}), mutual-inclination width sigma {sigs[i]:.0f} deg '
       f'({oks.min():.0f}-{oks.max():.0f}); 2 dlnL against isotropic {2*(L.max() - L[:, 0].max()):.1f}')
P_('\nmixture: a fraction f of tertiaries with mutual inclination ~ half-normal(sigma), the rest isotropic (1-sigma ranges)')
fitmix(u, 'all outer orbits')
fitmix(np.cos(np.radians(o.i_fold[o.period < 1000].values)), 'outer P < 1000 d')
fitmix(np.cos(np.radians(o.i_fold[o.period >= 1000].values)), 'outer P >= 1000 d')
fitmix(np.cos(np.radians(fc)), 'control (field orbits at P < 100 d)')
o.sort_values('row_id')[['row_id', 'tic', 'eclipse_period_d', 'nss_solution_type', 'period', 'eccentricity', 'inclination',
                         'inclination_error', 'i_fold', 'significance', 'confidence', 'method_category']].round(4).to_csv(
    HERE + 'dr4-outer-inclinations.csv', index=False)
open(HERE + 'outer-inclinations-output.txt', 'w').write('\n'.join(OUT) + '\n')
