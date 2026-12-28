"""Is the bunching of spin-to-orbit period ratios a property of the pairs,
or a product of the two period distributions on their own?

giant_spins.bunches() counts pairs of stars whose ln(P_wave/P_orb) differ by
less than 0.025 and compares that count against draws from the same ratios
blurred by 0.15 in the log. A blurred resample of a sample is wider than the
sample, so it holds fewer close pairs whatever the cause of the concentration,
and it cannot separate a relation between a star's spin and its own orbit from
the shape of the two period distributions taken apart.

The test here pairs each wave period with another star's orbital period, keeps
the same selection the real table applies, and asks whether the same
concentration appears. A statistic that survives random pairing says nothing
about spin and orbit together.
"""
import sys, numpy as np, pandas as pd

HERE = __file__.rsplit('\\', 1)[0].rsplit('/', 1)[0] + '/../duet-findings/faint-giants'
BANDS = ((.30, .322), (.44, .47), (.52, .546), (.615, .66), (.86, .915))
LO, HI, WIN, GAP = .28, 1.2, .025, .03


def gaps_ok(r):
    """the table's own cuts: not within 3% of the orbit, nor of half or a third of it"""
    return np.minimum.reduce([abs(r - 1), abs(2 * r - 1), abs(3 * r - 1)]) >= GAP


def keep(r):
    return (r > LO) & (r < HI) & gaps_ok(r)


def close_pairs(x, win=WIN):
    d = abs(np.subtract.outer(x, x))[np.triu_indices(len(x), 1)]
    return int((d < win).sum())


def in_bands(r):
    return int(sum(((r > a) & (r < b)).sum() for a, b in BANDS))


def load():
    u = pd.read_csv(HERE + '/giant-spins.csv')
    return u


def repair(u, n=4000, seed=3):
    """pair every wave period with a randomly chosen star's orbital period"""
    r = np.random.default_rng(seed)
    w, p = u.wave.values, u.period.values
    obs = u.ratio.values[keep(u.ratio.values)]
    out_pairs, out_bands, out_n = [], [], []
    for _ in range(n):
        q = w / r.permutation(p)
        q = q[keep(q)]
        out_n.append(len(q))
        out_pairs.append(close_pairs(np.log(q)))
        out_bands.append(in_bands(q))
    return obs, np.array(out_pairs), np.array(out_bands), np.array(out_n)


def per_star_scaled(obs, pairs, ns):
    """close pairs scale as N^2, so compare at matched N"""
    return pairs * (len(obs) * (len(obs) - 1) / 2) / (ns * (ns - 1) / 2)


def marginals(u):
    """is either period distribution itself bunched, on the same 2.5% scale?"""
    out = {}
    for c in ('wave', 'period'):
        x = np.log(u[c].values)
        out[c] = (len(x), close_pairs(x), float(x.std(ddof=1)))
    return out


def main():
    u = load()
    v = u[keep(u.ratio.values)]
    x = np.log(v.ratio.values)
    print(f'{len(u)} stars in giant-spins.csv; {len(v)} with ratio in {LO}-{HI} and clear of the cut gaps')
    print(f'observed close pairs (|dln| < {WIN}): {close_pairs(x)}   in the five bands: {in_bands(v.ratio.values)} of {len(v)}')
    print(f'sd of ln(ratio) {x.std(ddof=1):.3f}; sd of a 0.15-blurred copy {np.hypot(x.std(ddof=1), .15):.3f}'
          f'  -> a blurred null loses {100 * (1 - x.std(ddof=1) / np.hypot(x.std(ddof=1), .15)):.0f}% of its close pairs by width alone')

    m = marginals(u)
    print('\nthe two period distributions on their own, same 2.5% window:')
    for c, (n, p, s) in m.items():
        print(f'  ln({c}): n {n}, close pairs {p}, sd {s:.3f}')

    obs, pairs, bands, ns = repair(u)
    sc = per_star_scaled(obs, pairs, ns)
    print(f'\nrandom re-pairing of wave with orbit, 4000 draws:')
    print(f'  stars kept {ns.mean():.1f} +- {ns.std():.1f} (real {len(obs)})')
    print(f'  close pairs {pairs.mean():.0f} +- {pairs.std():.0f};  rescaled to {len(obs)} stars {sc.mean():.0f} +- {sc.std():.0f}'
          f'   observed {close_pairs(np.log(obs))}, as many in {(sc >= close_pairs(np.log(obs))).mean():.4f}')
    bs = bands * len(obs) / ns
    print(f'  in the five bands {bands.mean():.1f} +- {bands.std():.1f} of {ns.mean():.1f}; rescaled {bs.mean():.1f} +- {bs.std():.1f}'
          f'   observed {in_bands(obs)}, as many in {(bs >= in_bands(obs)).mean():.4f}')


if __name__ == '__main__':
    main()
