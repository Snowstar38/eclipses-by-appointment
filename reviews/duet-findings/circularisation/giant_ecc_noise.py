"""Gaia DR3's eccentricities on circularised giant orbits are noise, and test its error scale on a large circular sample.

Beyond the circularisation edge (circularisation/giant_edge.py) tides have made the giants' orbits circular, and
the eclipsing giants there show it directly (yield/giant_ecc_timing.py and the long-box entries: |e cos w| <= 0.003).
A free-eccentricity fit to a circular orbit returns e/sigma_e distributed as a Rayleigh law of scale k, with k = 1
when the quoted sigma_e is right. For the main-search giants at Roche filling 0.4-1 (and 0.265-0.4 for comparison),
k is measured three ways: from the median of e/sigma_e (k = median/1.1774), from its lower quartile
(k = q25/0.7585), and by maximum likelihood on a mixture of a Rayleigh law with a flat tail to e/sigma_e = 50
(the few genuinely eccentric orbits). The same is done in terciles of Gaia's goodness_of_fit (F2), before and after
scaling sigma_e by the F2 law fitted on conjunction pulls, 1.24 exp(0.18 F2) (gaia-errors/fit_quality_scaling.py). Last, Gaia DR4's orbits of the fresh-band giants (G 11.5-12) are tested
the same way.
Run from the repository root: python3 reviews/duet-findings/circularisation/giant_ecc_noise.py
Needs numpy, pandas, scipy. Writes giant-ecc-noise-output.txt.
"""
import numpy as np, pandas as pd
from scipy.optimize import minimize

D = 'reviews/duet-findings/circularisation/'
ROWS = 'reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv'
OUT = []
def P_(*a): s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)

ZMAX = 50.0


def mix_fit(z):
    z = z[z < ZMAX]
    def nll(p):
        k, f = np.exp(p[0]), 1 / (1 + np.exp(-p[1]))
        ray = z / k ** 2 * np.exp(-z ** 2 / (2 * k ** 2))
        return -np.sum(np.log((1 - f) * ray + f / ZMAX))
    r = minimize(nll, [np.log(1.4), -2], method='Nelder-Mead')
    k, f = np.exp(r.x[0]), 1 / (1 + np.exp(-r.x[1]))
    # curvature error on k
    h = 1e-3; f0 = nll(r.x); fp = nll(r.x + [h, 0]); fm = nll(r.x - [h, 0])
    sk = k / np.sqrt(max((fp - 2 * f0 + fm) / h ** 2, 1e-9))
    return k, sk, f


def summary(label, z):
    km, kq = np.median(z) / 1.1774, np.percentile(z, 25) / 0.7585
    k, sk, f = mix_fit(z)
    P_(f'   {label:34s} n {len(z):4d}: median z {np.median(z):.2f} -> k {km:.2f}; q25 -> k {kq:.2f}; '
       f'mixture k {k:.2f} +- {sk:.2f} with {100 * f:.0f}% eccentric tail')
    return k


def main():
    d = pd.read_csv(D + 'giant-edge.csv')
    r = pd.read_csv(ROWS)[['tic', 'goodness_of_fit']].drop_duplicates('tic')
    d = d.merge(r, on='tic', how='left')
    d = d[(d.eccentricity_error > 0) & d.goodness_of_fit.notna()].copy()
    d['z'] = d.e / d.eccentricity_error
    d['zs'] = d.e / (d.eccentricity_error * 1.24 * np.exp(0.18 * d.goodness_of_fit))
    P_('Rayleigh scale k of Gaia e/sigma_e (k = 1: quoted errors right) for main-search giants by Roche filling')
    for lo, hi in [(0.265, 0.4), (0.4, 0.6), (0.6, 1.0), (0.4, 1.0)]:
        summary(f'fill {lo}-{hi}', d[(d.fill >= lo) & (d.fill < hi)].z.values)
    s = d[(d.fill >= 0.4) & (d.fill < 1.0)]
    P_('')
    P_('fill 0.4-1 in terciles of goodness_of_fit F2, quoted sigma_e and sigma_e x 1.24 exp(0.18 F2):')
    edges = np.percentile(s.goodness_of_fit, [0, 100 / 3, 200 / 3, 100])
    for i in range(3):
        g = s[(s.goodness_of_fit >= edges[i]) & (s.goodness_of_fit <= edges[i + 1])]
        P_(f'  F2 {edges[i]:+.2f} to {edges[i + 1]:+.2f} (median {g.goodness_of_fit.median():+.2f}):')
        summary('quoted', g.z.values); summary('F2-scaled', g.zs.values)
    P_('  all:'); summary('F2-scaled', s.zs.values)
    # what the edge rule calls eccentric among them, before and after
    P_('')
    for col, lab in (('z', 'quoted'), ('zs', 'F2-scaled')):
        k = s[(s.e > 0.05) & (s[col] > 5)]
        P_(f'fill 0.4-1, e > 0.05 at 5 sigma ({lab} errors): {len(k)} of {len(s)} ({100 * len(k) / len(s):.1f}%); '
           f'a Rayleigh law of scale 1 puts {len(s) * np.exp(-12.5):.4f} above 5 sigma')
    # Gaia's e for the eclipsing giants beyond the edge, where the eclipses give e cos w
    P_('')
    P_('Gaia DR3 e for eclipsing giants beyond the edge, against |e cos w| from the eclipse spacing:')
    ecl = {399188408: '0.0001 +- 0.0004', 331825104: '-0.0004 +- 0.0014', 196915110: '+0.0003 +- 0.0022', 369760020: '+0.006 +- 0.003'}
    for tic, v in ecl.items():
        x = d[d.tic == tic]
        if len(x): x = x.iloc[0]; P_(f'   TIC {tic}: fill {x.fill:.2f}, Gaia e {x.e:.3f} +- {x.eccentricity_error:.3f} (z {x.z:.1f}, F2 {x.goodness_of_fit:+.2f}); eclipse e cos w {v}')


def dr4():
    """The same test on Gaia DR4's orbits for the fresh-band giants (G 11.5-12; fill as in giant_edge.py), where DR4
    keeps the DR3 period within 2%."""
    import sys; sys.path.insert(0, D)
    from giant_edge import eggleton, G, MSUN, RSUN, DAY
    fb = pd.read_csv('reviews/duet-findings/yield/fresh-band-yield.csv')
    fg = fb[fb.giant & fb.M2.notna() & fb.e.notna()].copy()
    af = ((G * (fg.M1 + fg.M2) * MSUN * (fg.P * DAY) ** 2) / (4 * np.pi ** 2)) ** (1 / 3) / RSUN
    fg['fill'] = fg.R1 / (af * eggleton(fg.M1 / fg.M2))
    d4 = pd.read_csv('reviews/duet-findings/yield/dr4-freshband-spectroscopic.csv')
    m = fg.merge(d4, on='tic', suffixes=('', '_dr4'))
    m = m[(m.eccentricity_error > 0) & ((m.period - m.P).abs() / m.P < 0.02)].copy()
    m['z'] = m.eccentricity / m.eccentricity_error
    P_('')
    P_(f'Gaia DR4 orbits of the fresh-band giants ({len(m)} of {len(fg)} with a DR4 spectroscopic orbit at the DR3 period):')
    for lo, hi in [(0.265, 0.4), (0.4, 1.0)]:
        s = m[(m.fill >= lo) & (m.fill < hi)]
        summary(f'DR4 fill {lo}-{hi}', s.z.values)
        for st in ('SB1', 'AstroSpectroSB1'):
            t = s[s.solution_type == st]
            if len(t) > 10: summary(f'   {st}', t.z.values)
    s = m[(m.fill >= 0.4) & (m.fill < 1)]
    P_(f'   fill 0.4-1: median e {s.e.median():.3f} in DR3, {s.eccentricity.median():.3f} in DR4 for the same {len(s)} orbits')


if __name__ == '__main__':
    main()


def fit_law():
    """The F2 dependence on the circular giants alone: the mixture scale k in sixths of F2, and a weighted fit of
    log k = log a + b F2 at each sixth's median F2."""
    d = pd.read_csv(D + 'giant-edge.csv').merge(pd.read_csv(ROWS)[['tic', 'goodness_of_fit']].drop_duplicates('tic'), on='tic')
    s = d[(d.fill >= 0.4) & (d.fill < 1) & (d.eccentricity_error > 0) & d.goodness_of_fit.notna()].copy()
    s['z'] = s.e / s.eccentricity_error
    edges = np.percentile(s.goodness_of_fit, np.linspace(0, 100, 7))
    xs, ks, sks = [], [], []
    P_('')
    P_('fill 0.4-1, mixture k in sixths of F2:')
    for i in range(6):
        g = s[(s.goodness_of_fit >= edges[i]) & (s.goodness_of_fit <= edges[i + 1])]
        k, sk, f = mix_fit(g.z.values); x = g.goodness_of_fit.median()
        xs.append(x); ks.append(k); sks.append(sk)
        P_(f'   F2 median {x:+.2f} (n {len(g)}): k {k:.2f} +- {sk:.2f}, scaled by 1.24 exp(0.18 F2) -> {k / (1.24 * np.exp(0.18 * x)):.2f}')
    xs, ks, sks = map(np.array, (xs, ks, sks))
    w = (ks / sks) ** 2; X = np.c_[np.ones(6), xs]
    C = np.linalg.inv(X.T @ (X * w[:, None])); p = C @ X.T @ (w * np.log(ks))
    chi2 = np.sum(w * (np.log(ks) - X @ p) ** 2); sc = max(1, np.sqrt(chi2 / 4))
    P_(f'   fit: k = {np.exp(p[0]):.2f} exp(({p[1]:.3f} +- {sc * np.sqrt(C[1, 1]):.3f}) F2) (chi2 {chi2:.1f} for 4 dof); '
       f'the conjunction-pull law is 1.24 exp(0.18 F2), slope 0.10-0.22 at 68%')


if __name__ == '__main__':
    fit_law()
    dr4()
    open(D + 'giant-ecc-noise-output.txt', 'w').write('\n'.join(OUT) + '\n')
