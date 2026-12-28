"""The ways a ladder of this kind is usually not a ladder.

One narrow clump in the ratios would give the same power at every spacing,
because the comb's phase is free: a sharp peak in spacing needs two rungs at
least. Three holes are cut out of the sample at ratios of 1, 1/2 and 1/3, and
holes alone make lumps, so the null re-applies them -- but the ladder's phase
puts all three holes near the middle of a gap between rungs, which is what a
hole-made ladder would also look like. Both are tested here, along with the
harmonics a real comb must have and the sub-ranges it must survive.
"""
import numpy as np, pandas as pd

HERE = __file__.rsplit('\\', 1)[0].rsplit('/', 1)[0] + '/../duet-findings/faint-giants'
LO, HI, GAP, D0 = .28, 1.2, .03, .1770
SP = np.linspace(.06, .60, 2701)


def gaps_ok(r):
    return np.minimum.reduce([abs(r - 1), abs(2 * r - 1), abs(3 * r - 1)]) >= GAP


def keep(r, gaps=True, lo=LO, hi=HI):
    m = (r > lo) & (r < hi)
    return m & gaps_ok(r) if gaps else m


def power(x, sp=SP):
    return np.array([abs(np.exp(2j * np.pi * x / d).sum()) ** 2 / len(x) for d in np.atleast_1d(sp)])


def draw(x, h, rng, n=None, gaps=True, lo=LO, hi=HI):
    n = len(x) if n is None else n
    m, s = x.mean(), x.std(ddof=1)
    c = np.hypot(s, h) / s
    o = []
    while len(o) < n:
        need = n - len(o)
        v = m + (rng.choice(x, 2 * need + 8) - m) / c + rng.normal(0, h, 2 * need + 8)
        v = v[keep(np.exp(v), gaps, lo, hi)]
        o.extend(v[:need].tolist())
    return np.array(o)


def scan_p(x, rng, h, n=600, gaps=True, lo=LO, hi=HI):
    P = power(x)
    z = np.array([power(draw(x, h, rng, gaps=gaps, lo=lo, hi=hi)).max() for _ in range(n)])
    return SP[P.argmax()], P.max(), z.mean(), z.std(), (z >= P.max()).mean()


def main():
    u = pd.read_csv(HERE + '/giant-spins.csv')
    v = u[keep(u.ratio.values)]
    x = np.log(v.ratio.values)
    rng = np.random.default_rng(17)

    print('1. is the peak in spacing sharp, or flat as one clump would give?')
    P = power(x)
    print(f'   power at 0.1770 {P[np.abs(SP - D0).argmin()]:.2f}; median over the whole scan {np.median(P):.2f};'
          f' over 0.25-0.60 {np.median(P[SP > .25]):.2f}')
    half = P.max() / 2
    j = P.argmax()
    a = j - np.argmax(P[j::-1] < half)
    b = j + np.argmax(P[j:] < half)
    print(f'   half-power width of the peak: {SP[a]:.4f} to {SP[b]:.4f} ({SP[b] - SP[a]:.4f} wide)')
    print(f'   a single clump of {int((np.abs(x + .457) < .09).sum())} stars would give a flat'
          f' {(np.abs(x + .457) < .09).sum() ** 2 / len(x):.1f} at every spacing')

    print('\n2. harmonics: a comb of spacing d also fits at d/k')
    for k in (1, 2, 3, 4):
        print(f'   d/{k} = {D0 / k:.4f}: power {power(x, D0 / k)[0]:5.2f}')
    for k in (2, 3):
        print(f'   {k}d  = {D0 * k:.4f}: power {power(x, D0 * k)[0]:5.2f}')

    print('\n3. drop the rung that holds the most stars, and the ladder should survive')
    mu = np.angle(np.exp(2j * np.pi * x / D0).mean()) / 2 / np.pi % 1
    rung = np.round(x / D0 - mu)
    for r in sorted(set(rung), key=lambda r: -(rung == r).sum())[:3]:
        y = x[rung != r]
        s, p, zm, zs, pv = scan_p(y, rng, .15)
        print(f'   without rung {int(r):3d} ({int((rung == r).sum())} stars): n {len(y)},'
              f' best {s:.4f}, power {p:.2f}, null {zm:.2f} +- {zs:.2f}, as high in {pv:.4f}')

    print('\n4. the three holes sit near the middle of a gap between rungs. where exactly?')
    for lbl, r in (('1/3', 1 / 3), ('1/2', .5), ('1', 1.)):
        f = (np.log(r) / D0 - mu) % 1
        print(f'   ratio {lbl}: fractional part {f:.3f} of a rung spacing from a rung'
              f' ({"mid-gap" if .3 < f < .7 else "on a rung"})')

    print('\n5. put the holes back: the 32 stars at the orbit, half it or a third')
    w = u[keep(u.ratio.values, gaps=False)]
    y = np.log(w.ratio.values)
    s, p, zm, zs, pv = scan_p(y, rng, .15, gaps=False)
    print(f'   n {len(y)} (up from {len(x)}): best {s:.4f}, power {p:.2f}, null {zm:.2f} +- {zs:.2f}, as high in {pv:.4f}')
    print(f'   power at 0.1770 {power(y, D0)[0]:.2f}')

    print('\n6. sub-ranges, each with its own holes')
    for lo, hi in ((.28, .56), (.45, 1.2), (.55, 1.2), (.28, .70)):
        m = keep(v.ratio.values, lo=lo, hi=hi)
        y = x[m]
        if len(y) < 15:
            print(f'   {lo}-{hi}: n {len(y)}, too few')
            continue
        s, p, zm, zs, pv = scan_p(y, rng, .15, n=400, lo=lo, hi=hi)
        print(f'   {lo}-{hi}: n {len(y):3d}, best {s:.4f}, power {p:5.2f}, at 0.1770 {power(y, D0)[0]:5.2f},'
              f' null {zm:.2f} +- {zs:.2f}, as high in {pv:.4f}')

    print('\n7. how fine a null still leaves it standing')
    for h in (.05, .06, .08, .10, .12):
        s, p, zm, zs, pv = scan_p(x, rng, h, n=500)
        print(f'   h {h:.2f}: null {zm:.2f} +- {zs:.2f}, observed {p:.2f}, as high in {pv:.4f}')


if __name__ == '__main__':
    main()
