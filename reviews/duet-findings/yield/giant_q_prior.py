"""The fresh-band giants' low-mass shortfall under the mass-ratio prior that the circularised giants' ellipsoidal light
favours (q^2 to q^3; giant_long_box_injection.py).

inclination_prior.py conditions each orbit's eclipse chance on its mass function with a flat (or log-flat, or Moe &
Di Stefano) q prior and finds the fresh-band giants and subgiants short of eclipsing systems with small companions
(0 of 8.7 expected below 0.4 Msun, 8 of 20.9 at 0.4-0.9). This reruns its chance() for the giants and subgiants with
a prior rising as q^gamma (gamma = 0, 1, 2, 3; q 0.05-1, giants 1.0-2.0 Msun, same windows, radii, coverage and
2 ppt floor), times the same on-sheet recovery per group, by companion minimum mass.
Then the full account of catalogued_fresh_finds.py (each target's own on-sheet recovery; finds with the later
eclipsers, the ten catalogued eclipsers on Gaia's orbit and the seven DR4-timed leads) is redone with the giants'
chances from the q^gamma prior and the dwarfs' left at flat q, by DR3 significance. Last, the main search's giants
(main-search-yield.csv, M1 1.4 Msun, Gaia's omega) on either side of the circularisation edge (giant-edge.csv fill
0.265), against the main search's finds and the period-free finds there.
Run from the repository root: python3 reviews/duet-findings/yield/giant_q_prior.py
Needs numpy, pandas, SciPy. Writes giant-q-prior-output.txt.
"""
import sys
import numpy as np, pandas as pd
from scipy.stats import poisson
sys.path.insert(0, 'reviews/duet-findings/yield')
import inclination_prior as ip

HERE = 'reviews/duet-findings/yield/'
OUT = []
def P_(*a): s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)


def chance(r, rng, gam, giants=(1.0, 2.0), n_i=2000, n_m=24, dmin=2.0):
    """inclination_prior.chance() with phi = q^gam on 0.05-1"""
    f = r.M2 ** 3 / (r.M1 + r.M2) ** 2
    ci = (np.arange(n_i) + 0.5) / n_i; si = np.sqrt(1 - ci * ci)
    num = den = 0.
    for M1 in rng.uniform(*giants, n_m):
        M2 = np.full(n_i, max(r.M2, 1e-3))
        for _ in range(120): M2 = (f * (M1 + M2) ** 2) ** (1 / 3) / si
        q = M2 / M1
        dfdm = si ** 3 * (3 * M2 ** 2 * (M1 + M2) - 2 * M2 ** 3) / (M1 + M2) ** 3
        w = ((q >= 0.05) & (q <= 1)) * q ** gam / dfdm
        if w.sum() == 0: continue
        R2 = ip.r2(M2); a = ((ip.G * (M1 + M2) * ip.MSUN * (r.P * ip.DAY) ** 2) / (4 * np.pi ** 2)) ** (1 / 3) / ip.RSUN
        om = np.radians(r.omega); e = r.e; miss = np.ones(n_i)
        for s in (1, -1):
            rc = a * (1 - e * e) / (1 + s * e * np.sin(om)); b = rc * ci / (r.R1 + R2)
            ok = (b < 1) & (1e3 * np.minimum(R2 / r.R1, 1) ** 2 >= dmin)
            miss *= np.where(ok, 1 - r.coverage, 1.)
        num += (w * (1 - miss)).sum(); den += w.sum()
    return num / den if den > 0 else 0.


def main():
    d = pd.read_csv(HERE + 'fresh-band-yield.csv', dtype={'tic': str})
    d['found'] = d.accepted.notna() & ~d.off_gaia_period
    d = d[(d.p_det > 0) & d.giant].copy()
    d['eff'] = d.group.map(ip.EFF)
    d['companion'] = pd.cut(d.M2, [0, 0.4, 0.9, 10], labels=['M2 < 0.4', '0.4-0.9', '> 0.9'])
    P_(f'{len(d)} fresh-band giants and subgiants with a nonzero isotropic chance; {int(d.found.sum())} found at Gaia\'s period')
    P_('expected (chance conditioned on f x on-sheet recovery) and found, by companion minimum mass:')
    for gam in (0, 1, 2, 3):
        rng = np.random.default_rng(20261207)
        d['E'] = [chance(r, rng, gam) for r in d.itertuples()]; d['E'] *= d.eff
        t = d.groupby('companion', observed=True).agg(n=('tic', 'size'), E=('E', 'sum'), found=('found', 'sum'))
        P_(f'   q^{gam}: ' + '; '.join(f'{k}: {r.E:.1f} expected, {int(r.found)} found (P {poisson.cdf(r.found, r.E):.2g})' for k, r in t.iterrows())
           + f'; all {d.E.sum():.1f} against {int(d.found.sum())}')
    full_account()
    main_edge()
    open(HERE + 'giant-q-prior-output.txt', 'w').write('\n'.join(OUT) + '\n')


def full_account():
    import catalogued_fresh_finds as cff      # runs that script's account (prints it) and leaves its table d
    d = cff.d.copy()
    fb = pd.read_csv(HERE + 'fresh-band-yield.csv')
    d = d.merge(fb[['tic', 'R1', 'P', 'e', 'omega', 'coverage']], on='tic', how='left')
    P_('')
    P_('Full account (catalogued_fresh_finds.py, finds with the catalogued eclipsers and the DR4-timed leads), giants at q^gamma, dwarfs at flat q:')
    for gam in (0, 2, 3):
        rng = np.random.default_rng(20261207)
        p = d['p_post flat q, q <= 1'].values.copy()
        gi = d.giant.values.astype(bool)
        if gam:
            p[gi] = [chance(r, rng, gam) for r in d[gi].itertuples()]
        ex = p * d.eff.values
        parts = []
        for lab, lo, hi in (('< 15', 0, 15), ('15-30', 15, 30), ('>= 30', 30, 1e5), ('all', 0, 1e5)):
            mk = ((d.significance >= lo) & (d.significance < hi)).values
            E, F = ex[mk].sum(), int(d.f2.values[mk].sum())
            parts.append(f'{lab}: {F} of {E:.1f} ({F / E:.2f}, P {poisson.cdf(F, E):.2g})')
        gmk = gi & (d.significance < 15).values
        P_(f'   q^{gam}: ' + '; '.join(parts) + f'; giants below significance 15: {int(d.f2.values[gmk].sum())} of {ex[gmk].sum():.1f}')


def main_edge():
    y = pd.read_csv(HERE + 'main-search-yield.csv')
    ge = pd.read_csv('reviews/duet-findings/circularisation/giant-edge.csv')[['tic', 'fill']]
    g = pd.read_csv('reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv')[['tic', 'arg_periastron']].drop_duplicates('tic')
    d = y.merge(ge, on='tic').merge(g, on='tic', how='left')
    d = d[d.giant & (d.p_det > 0)].copy(); d['M1'] = 1.4; d['omega'] = d.arg_periastron.fillna(90)
    d['f'] = d.found | d.periodfree
    P_('')
    P_(f'Main-search giants ({len(d)} with a nonzero chance), expected eclipsing systems (chance x coverage, no recovery factor) and finds:')
    for gam in (None, 0, 2, 3):
        rng = np.random.default_rng(1)
        p = d.p_det.values if gam is None else np.array([chance(r, rng, gam) for r in d.itertuples()])
        parts = []
        for k, lo, hi in (('below the edge', 0, 0.265), ('beyond it (to fill 1)', 0.265, 1.0)):
            mk = ((d.fill >= lo) & (d.fill < hi)).values
            parts.append(f'{k}: {p[mk].sum():.1f} expected, {int(d.found.values[mk].sum())} found, {int(d.f.values[mk].sum())} with period-free')
        P_(f'   {"isotropic" if gam is None else f"q^{gam}"}: ' + '; '.join(parts))


if __name__ == '__main__':
    main()
