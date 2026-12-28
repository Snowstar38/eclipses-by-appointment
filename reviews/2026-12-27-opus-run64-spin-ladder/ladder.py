"""The comb found in comb.py, put under every test that could break it.

A ladder evenly spaced in the logarithm of the spin-to-orbit period ratio is
a strange thing to find, so the point here is to try to make it go away: split
the sample the way the data were gathered, cut on how well each wave was
measured, cut on where the stars are on the sky, and look for a plain
arithmetic cause in the numbers the ratio is built from.
"""
import numpy as np, pandas as pd

HERE = __file__.rsplit('\\', 1)[0].rsplit('/', 1)[0] + '/../duet-findings/faint-giants'
LO, HI, GAP = .28, 1.2, .03
SP = np.linspace(.06, .60, 2701)


def keep(r):
    return (r > LO) & (r < HI) & (np.minimum.reduce([abs(r - 1), abs(2 * r - 1), abs(3 * r - 1)]) >= GAP)


def power(x, sp=SP):
    return np.array([abs(np.exp(2j * np.pi * x / d).sum()) ** 2 / len(x) for d in sp])


def draw(x, h, rng, n=None):
    n = len(x) if n is None else n
    m, s = x.mean(), x.std(ddof=1)
    c = np.hypot(s, h) / s
    o = []
    while len(o) < n:
        need = n - len(o)
        v = m + (rng.choice(x, 2 * need + 8) - m) / c + rng.normal(0, h, 2 * need + 8)
        v = v[keep(np.exp(v))]
        o.extend(v[:need].tolist())
    return np.array(o)


def best(x, rng, h=.15, n=600, label=''):
    P = power(x)
    j = P.argmax()
    z = np.array([power(draw(x, h, rng)).max() for _ in range(n)])
    print(f'  {label:<34} n {len(x):3d}   best spacing {SP[j]:.4f}  power {P[j]:5.2f}'
          f'   null {z.mean():.2f} +- {z.std():.2f}   as high in {(z >= P[j]).mean():.4f}')
    return SP[j], P[j]


def main():
    u = pd.read_csv(HERE + '/giant-spins.csv')
    v = u[keep(u.ratio.values)].copy()
    x = np.log(v.ratio.values)
    rng = np.random.default_rng(11)
    d0 = .1770

    print('the comb, and the sample split the way the data arrived')
    best(x, rng, label='all')
    best(np.log(v.ratio.values[~v.later.values]), rng, label='first stars (bands drawn here)')
    best(np.log(v.ratio.values[v.later.values]), rng, label='later stars (independent)')

    print('\npower at the full sample\'s spacing, in each half, and where each half peaks')
    for lbl, m in (('first', ~v.later.values), ('later', v.later.values)):
        y = np.log(v.ratio.values[m])
        P = power(y)
        print(f'  {lbl}: at 0.1770 {power(y, [d0])[0]:.2f}; own peak at {SP[P.argmax()]:.4f}, power {P.max():.2f}')

    print('\nthe rungs: where the stars fall on a ladder of spacing 0.1770')
    ph = (x / d0) % 1
    mu = np.angle(np.exp(2j * np.pi * ph).mean()) / 2 / np.pi % 1
    print(f'  the ladder sits at fractional part {mu:.3f}; stars within 0.2 of it: {int((abs((ph - mu + .5) % 1 - .5) < .2).sum())} of {len(x)}')
    rung = np.round(x / d0 - mu)
    for r in sorted(set(rung)):
        m = rung == r
        print(f'    rung {int(r):3d}  ratio {np.exp(d0 * (r + mu)):.4f}   {int(m.sum()):2d} stars'
              f'   spread {np.std(x[m] / d0 - mu - r):.3f}' if m.sum() > 1 else
              f'    rung {int(r):3d}  ratio {np.exp(d0 * (r + mu)):.4f}    1 star')

    print('\ncuts that should not matter if the comb is in the stars')
    for lbl, m in (('share > 0.25', v.share > .25),
                   ('peak over runner-up < 0.4', v.next_share < .4 * v.share),
                   ('red half-swing > 0.03 mag', v.amp_r > .03),
                   ('radius under 25 Rsun', v.R < 25),
                   ('orbit under 110 d', v.period < 110),
                   ('orbit over 110 d', v.period >= 110),
                   ('wave under 60 d', v.wave < 60),
                   ('wave over 60 d', v.wave >= 60),
                   ('e under 0.4', v.eccentricity < .4),
                   ('e over 0.4', v.eccentricity >= .4)):
        y = np.log(v.ratio.values[m.values])
        if len(y) < 15:
            continue
        print(f'  {lbl:<28} n {len(y):3d}  at 0.1770 {power(y, [d0])[0]:5.2f}   own peak {SP[power(y).argmax()]:.4f}')

    print('\nis it in the sky rather than the stars? (same ZTF field shares systematics)')
    from itertools import combinations
    ph2 = (np.log(v.ratio.values) / d0) % 1
    near = 0
    for i, k in combinations(range(len(v)), 2):
        dd = np.hypot((v.ra.values[i] - v.ra.values[k]) * np.cos(np.radians(v.dec.values[i])), v.dec.values[i] - v.dec.values[k])
        if dd < 3.5:
            near += 1
    print(f'  pairs within 3.5 deg of each other: {near} of {len(v) * (len(v) - 1) // 2}')

    print('\na plain arithmetic cause? power of the same comb in the pieces')
    for c in ('ratio', 'wave', 'period', 'pseudo', 'lag'):
        y = np.log(v[c].values)
        print(f'  ln({c:<7}) at 0.1770 {power(y, [d0])[0]:5.2f}   own peak {SP[power(y).argmax()]:.4f} power {power(y).max():5.2f}')

    print('\nand in the round-orbit comparison sample, which should have no ladder')
    w = pd.read_csv(HERE + '/giant-spins-round.csv')
    w = w[keep(w.ratio.values)]
    y = np.log(w.ratio.values)
    print(f'  round orbits n {len(y)}: at 0.1770 {power(y, [d0])[0]:.2f}, own peak {SP[power(y).argmax()]:.4f} power {power(y).max():.2f}')
    best(y, rng, label='round orbits')


if __name__ == '__main__':
    main()
