"""Two things the blurred-resample null cannot settle, and one it points at.

1. The null in giant_spins.bunches() adds 0.15 of noise in the log to a
   resample of the same ratios. That widens it: sd goes from s to
   hypot(s, 0.15), and close pairs fall as 1/sd whatever the cause. Shrinking
   each draw toward the mean by hypot(s, h)/s before the jitter keeps the width
   and leaves only the smoothing, which is what the test means to vary.

2. The answer depends on h, and h was fixed at one value. A concentration real
   on every scale from a tenth of the spread upward is a different claim from
   one that appears only when the null is smoothed as broadly as the
   distribution itself.

3. The five bands are not scattered. Their centres sit on a ladder evenly
   spaced in the logarithm, so the hand-drawn comb has one free spacing rather
   than ten free edges, and a scan over that spacing tests it with its own
   look-elsewhere cost paid in the open.
"""
import numpy as np, pandas as pd

HERE = __file__.rsplit('\\', 1)[0].rsplit('/', 1)[0] + '/../duet-findings/faint-giants'
BANDS = ((.30, .322), (.44, .47), (.52, .546), (.615, .66), (.86, .915))
LO, HI, WIN, GAP = .28, 1.2, .025, .03


def gaps_ok(r):
    return np.minimum.reduce([abs(r - 1), abs(2 * r - 1), abs(3 * r - 1)]) >= GAP


def keep(r):
    return (r > LO) & (r < HI) & gaps_ok(r)


def close_pairs(x, win=WIN):
    d = abs(np.subtract.outer(x, x))[np.triu_indices(len(x), 1)]
    return int((d < win).sum())


def in_bands(r):
    return int(sum(((r > a) & (r < b)).sum() for a, b in BANDS))


def draw(x, h, rng, n=None, shrink=True):
    """a smoothed resample of x, in the log, with the table's gaps re-applied.

    With shrink the width of the draw matches the width of x; without it the
    draw is wider by hypot(sd, h)/sd, which is the bias in bunches()."""
    n = len(x) if n is None else n
    m, s = x.mean(), x.std(ddof=1)
    c = np.hypot(s, h) / s if shrink else 1.0
    o = []
    while len(o) < n:
        need = n - len(o)
        v = m + (rng.choice(x, 2 * need + 8) - m) / c + rng.normal(0, h, 2 * need + 8)
        q = np.exp(v)
        v = v[keep(q)]
        o.extend(v[:need].tolist())
    return np.array(o)


def rayleigh(x, spacings):
    """power of a comb of given spacing in the logarithm, over the given stars"""
    return np.array([abs(np.exp(2j * np.pi * x / d).sum()) ** 2 / len(x) for d in spacings])


def main():
    u = pd.read_csv(HERE + '/giant-spins.csv')
    v = u[keep(u.ratio.values)]
    x = np.log(v.ratio.values)
    s = x.std(ddof=1)
    obs_p, obs_b = close_pairs(x), in_bands(v.ratio.values)
    later = v.later.values
    rng = np.random.default_rng(5)

    print(f'{len(v)} stars, sd of ln(ratio) {s:.3f}')
    print(f'observed: {obs_p} close pairs, {obs_b} of {len(v)} in the five bands'
          f'  ({int(in_bands(v.ratio.values[~later]))} of {int((~later).sum())} first, {int(in_bands(v.ratio.values[later]))} of {int(later.sum())} later)\n')

    print('close pairs under the smoothed null, as published and with the width kept:')
    print('    h     as published        width kept        p(published)  p(width kept)')
    for h in (.04, .07, .10, .15, .22, .30, .40):
        a = np.array([close_pairs(draw(x, h, rng, shrink=False)) for _ in range(800)])
        b = np.array([close_pairs(draw(x, h, rng, shrink=True)) for _ in range(800)])
        print(f'  {h:.2f}   {a.mean():6.0f} +- {a.std():<4.0f}   {b.mean():6.0f} +- {b.std():<4.0f}'
              f'       {(a >= obs_p).mean():.4f}        {(b >= obs_p).mean():.4f}')

    print('\nthe hold-out: bands drawn on the first stars, counted on the later ones')
    n_later = int(later.sum())
    c = in_bands(v.ratio.values[later])
    for h in (.07, .10, .15, .22, .30):
        for sh in (False, True):
            z = np.array([in_bands(np.exp(draw(x, h, rng, n=n_later, shrink=sh))) for _ in range(800)])
            print(f'  h {h:.2f} {"width kept  " if sh else "as published"}: {z.mean():.1f} +- {z.std():.1f} of {n_later}'
                  f'   observed {c}, as many in {(z >= c).mean():.4f}')

    print('\nare the band centres a ladder?')
    ctr = np.array([(a + b) / 2 for a, b in BANDS])
    lc = np.log(ctr)
    print('  centres', ctr.round(4), '\n  in the log', lc.round(4))
    for d in (0.176,):
        print(f'  on a spacing of {d}: rung numbers', (lc / d).round(2), ' fractional parts', (lc / d % 1).round(2))

    print('\na comb in ln(ratio): power against spacing, all 92 stars')
    sp = np.linspace(.06, .60, 2701)
    P = rayleigh(x, sp)
    j = P.argmax()
    print(f'  strongest at spacing {sp[j]:.4f} (a factor of {np.exp(sp[j]):.4f}), power {P[j]:.2f}')
    for h, sh in ((.15, True), (.30, True)):
        z = np.array([rayleigh(draw(x, h, rng, shrink=sh), sp).max() for _ in range(600)])
        print(f'  best power anywhere in 0.06-0.60 under the smoothed null (h {h}): {z.mean():.2f} +- {z.std():.2f}'
              f'   as high in {(z >= P[j]).mean():.4f}')
    print('  the five strongest spacings:', [f'{sp[k]:.3f}/{P[k]:.1f}' for k in np.argsort(-P)[:40:8]])

    print('\nthe same comb in the two periods on their own')
    for c_ in ('wave', 'period'):
        y = np.log(u[c_].values)
        Q = rayleigh(y, sp)
        k = Q.argmax()
        print(f'  ln({c_}): strongest at {sp[k]:.4f}, power {Q[k]:.2f}; at the ratio\'s best spacing {Q[j]:.2f}')


if __name__ == '__main__':
    main()
