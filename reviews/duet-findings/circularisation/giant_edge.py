"""Tidal circularisation of the main search's giant Gaia orbits (20-60 d), and what it does to omega.

Run from the repository root:
    python3 reviews/duet-findings/circularisation/giant_edge.py
Needs numpy and pandas. Writes giant-edge.csv and giant-edge-output.txt here.

Inputs: the yield model's per-target table (yield/main-search-yield.csv: primary radius R1 from
parallax, G and BP-RP with no extinction; companion minimum mass M2 from Gaia's K1; giant flag
M_G < 3 and BP-RP > 0.85; giants at M1 = 1.4 Msun as in the yield model) joined to the Gaia rows of
the 6,357 main-search targets (reviews/2026-11-26-fable51-main-search-gaia/). For each giant the
Roche-lobe filling R1/R_L uses the mean separation a and Eggleton's (1983) lobe for q = M1/M2.
'Significantly eccentric' means e > 0.05 and e > 5 sigma_e (Gaia's quoted sigma_e), so the
Lucy-Sweeney bias of near-circular fits does not count as eccentricity.
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
Y = 'reviews/duet-findings/yield/main-search-yield.csv'
ROWS = 'reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv'
G, MSUN, RSUN, DAY = 6.674e-11, 1.989e30, 6.957e8, 86400.0


def eggleton(q1):  # R_L / a for the star of mass ratio q1 = M_star / M_other
    x = q1 ** (2 / 3)
    return 0.49 * x / (0.6 * x + np.log(1 + q1 ** (1 / 3)))


def build(m_giant=1.4):
    y = pd.read_csv(Y)
    r = pd.read_csv(ROWS)[['tic', 'nss_solution_type', 'eccentricity_error', 'arg_periastron_error',
                           'semi_amplitude_primary', 'significance']].rename(columns={'significance': 'gaia_sig'})
    d = y.merge(r, on='tic', how='left')
    d = d[d.giant & d.M2.notna() & d.e.notna()].copy()
    a = ((G * (m_giant + d.M2) * MSUN * (d.P * DAY) ** 2) / (4 * np.pi ** 2)) ** (1 / 3) / RSUN
    d['a_Rsun'] = a
    d['R1_over_a'] = d.R1 / a
    d['fill'] = d.R1 / (a * eggleton(m_giant / d.M2))
    d['ecc_sig'] = (d.e > 0.05) & (d.e > 5 * d.eccentricity_error)
    return d


def edge(d, n_boot=2000, seed=1):
    """Filling where the significantly eccentric fraction falls through half, from a step-down scan
    on fill <= 1 (largest drop in a running 2x2 split), with a bootstrap range."""
    rng = np.random.default_rng(seed)
    s = d[d.fill <= 1.0]
    grid = np.arange(0.12, 0.6, 0.005)

    def best(x, e):
        ll = []
        for g in grid:
            lo, hi = e[x < g], e[x >= g]
            if len(lo) < 20 or len(hi) < 20: ll.append(-np.inf); continue
            p1, p2 = np.clip(lo.mean(), 1e-6, 1 - 1e-6), np.clip(hi.mean(), 1e-6, 1 - 1e-6)
            ll.append((lo * np.log(p1) + (1 - lo) * np.log(1 - p1)).sum() + (hi * np.log(p2) + (1 - hi) * np.log(1 - p2)).sum())
        return grid[int(np.argmax(ll))]
    x, e = s.fill.values, s.ecc_sig.values.astype(float)
    b0 = best(x, e)
    bs = [best(x[i], e[i]) for i in (rng.integers(0, len(x), len(x)) for _ in range(n_boot))]
    return b0, np.percentile(bs, [16, 84])


def main():
    out = open(os.path.join(HERE, 'giant-edge-output.txt'), 'w')
    def p(*a): print(*a); print(*a, file=out)
    d = build()
    p('giants with a usable Gaia orbit: %d (M1 = 1.4 Msun)' % len(d))
    bins = [0, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.6, 1.0, 1e3]
    d['bin'] = pd.cut(d.fill, bins)
    t = d.groupby('bin', observed=True).agg(n=('tic', 'size'), median_e=('e', 'median'), e_90pct=('e', lambda v: v.quantile(.9)),
                                            frac_ecc_sig=('ecc_sig', 'mean'), median_omega_err=('arg_periastron_error', 'median'),
                                            median_K1=('semi_amplitude_primary', 'median'), median_gaia_sig=('gaia_sig', 'median'),
                                            median_R1_over_a=('R1_over_a', 'median'))
    p('\nRoche filling R1/R_L (mean separation) against Gaia eccentricity')
    p(t.round(3).to_string())
    b0, (lo, hi) = edge(d)
    p('\nedge (step in the significantly eccentric fraction, fill <= 1): R1/R_L = %.3f (68%%: %.3f-%.3f)' % (b0, lo, hi))
    below, above = d[d.fill < b0], d[(d.fill >= b0) & (d.fill <= 1)]
    p('  below: %d, %.0f%% significantly eccentric; above (to 1): %d, %.0f%%' % (len(below), 100 * below.ecc_sig.mean(), len(above), 100 * above.ecc_sig.mean()))
    s = d[(d.fill >= 0.4) & (d.fill <= 1)]
    p('  fill 0.4-1: %d orbits, %d significantly eccentric: %s' % (len(s), s.ecc_sig.sum(), ', '.join(
        'TIC %d (e %.2f, fill %.2f)' % (r.tic, r.e, r.fill) for r in s[s.ecc_sig].sort_values('fill').itertuples())))
    for m in (1.0, 2.0):
        dm = build(m); bm, (lm, hm) = edge(dm, n_boot=300)
        p('  edge with giants at %.1f Msun: %.3f (%.3f-%.3f)' % (m, bm, lm, hm))
    over = d[d.fill > 1]
    p('\noverfilling at mean separation: %d giants, median Gaia significance %.1f, median K1 %.2f km/s (circularised giants above: %.1f, %.1f)' % (
        len(over), over.gaia_sig.median(), over.semi_amplitude_primary.median(),
        above.gaia_sig.median(), above.semi_amplitude_primary.median()))
    # omega
    r = pd.read_csv(ROWS)
    big = r.arg_periastron_error > 60
    circ = d[(d.fill >= b0) & (d.fill <= 1)]
    p('\nmain-search targets with omega error > 60 deg: %d; giants beyond the edge (fill %.2f-1) among them: %d' % (
        big.sum(), b0, (circ.arg_periastron_error > 60).sum()))
    p('  giants beyond the edge: %d, median e %.3f, omega error > 60 deg for %d (%.0f%%); giants below it: %.0f%%; dwarfs: %.0f%%' % (
        len(circ), circ.e.median(), (circ.arg_periastron_error > 60).sum(), 100 * (circ.arg_periastron_error > 60).mean(),
        100 * (below.arg_periastron_error > 60).mean(),
        100 * (r[~r.tic.isin(pd.read_csv(Y).query('giant').tic)].arg_periastron_error > 60).mean()))
    yy = pd.read_csv(Y).set_index('tic')
    for lab, s in (('below the edge', below), ('beyond the edge (to fill 1)', circ), ('overfilling', over)):
        f = yy.loc[s.tic]
        p('  %-28s expected %.1f, appointment finds %d, period-free %d, catalogued %d' % (
            lab, f.p_det.sum(), f.found.sum(), f.periodfree.sum(), f.catalogued.sum()))
    # the fresh-band cohorts (G 11.5-12): an independent sample, same model, no eccentricity errors saved
    fb = pd.read_csv('reviews/duet-findings/yield/fresh-band-yield.csv')
    fg = fb[fb.giant & fb.M2.notna() & fb.e.notna()].copy()
    af = ((G * (fg.M1 + fg.M2) * MSUN * (fg.P * DAY) ** 2) / (4 * np.pi ** 2)) ** (1 / 3) / RSUN
    fg['fill'] = fg.R1 / (af * eggleton(fg.M1 / fg.M2))
    fg['acc'] = fg.accepted.notna() & (fg.off_gaia_period == False)
    d['e_gt_0.1'] = d.e > 0.1; fg['e_gt_0.1'] = fg.e > 0.1
    fbins = [0, 0.2, 0.265, 0.4, 0.6, 1.0, 1e3]
    p('\nfraction with e > 0.1 by R1/R_L: main search (n) against the fresh-band cohorts (n)')
    for lo, hi in zip(fbins, fbins[1:]):
        a1 = d[(d.fill >= lo) & (d.fill < hi)]; a2 = fg[(fg.fill >= lo) & (fg.fill < hi)]
        p('  %5.3f-%-6g  %.2f (%4d)   %.2f (%4d)' % (lo, hi, a1['e_gt_0.1'].mean(), len(a1), a2['e_gt_0.1'].mean(), len(a2)))
    for lab, s in (('below the edge', fg[fg.fill < b0]), ('beyond the edge (to fill 1)', fg[(fg.fill >= b0) & (fg.fill <= 1)])):
        p('  fresh band %-28s expected %.1f, accepted at Gaia period %d' % (lab, s.p_det.sum(), s.acc.sum()))
    cols = ['tic', 'band', 'P', 'e', 'eccentricity_error', 'arg_periastron_error', 'R1', 'M2', 'a_Rsun', 'R1_over_a', 'fill',
            'ecc_sig', 'semi_amplitude_primary', 'gaia_sig', 'found', 'periodfree', 'catalogued']
    d[cols].sort_values('fill').round(4).to_csv(os.path.join(HERE, 'giant-edge.csv'), index=False)


if __name__ == '__main__':
    main()
