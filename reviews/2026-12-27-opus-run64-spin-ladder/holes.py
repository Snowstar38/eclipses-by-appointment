"""Put back the 32 stars the spin table cuts out.

giant_spins.table() drops every wave within 3% of the orbit, half it or a
third, as the tide rather than a spin. Those cuts make three holes in the
ratios, and a ladder whose rungs all sit mid-way between the holes is what a
hole-made ladder would look like too. The 32 stars are not in giant-spins.csv,
so they are rebuilt here from giant-waves.csv.gz and the DR4 orbit table and
the ladder is measured with them in.
"""
import numpy as np, pandas as pd

HERE = __file__.rsplit('\\', 1)[0].rsplit('/', 1)[0] + '/../duet-findings/faint-giants'
CLONE = HERE + '/../..'
D0 = .1770
SP = np.linspace(.06, .60, 2701)


def power(x, sp=SP):
    return np.array([abs(np.exp(2j * np.pi * x / d).sum()) ** 2 / len(x) for d in np.atleast_1d(sp)])


def rebuild():
    w = pd.read_csv(CLONE + '/duet-findings/faint-giants/giant-waves.csv.gz')
    d = pd.read_csv(CLONE + '/2026-12-10-fable51-run107-giants/giants_dr4.csv')
    o = w.merge(d[['source_id', 'period', 'eccentricity', 'eccentricity_error', 'solution_type', 'significance']],
                on='source_id', how='inner')
    o = o[o.solution_type.astype(str).str.contains('SB1')]
    k = o[(o.share > .15) & (o.next_share < .6 * o.share)
          & ((o.peak_g / o.wave - 1).abs() < .05) & ((o.peak_r / o.wave - 1).abs() < .05)
          & ~o.wave.between(28.6, 30.6) & (o.wave < 300)
          & (o.eccentricity > .2) & (o.eccentricity > 4 * o.eccentricity_error)].copy()
    k['ratio'] = k.wave / k.period
    return k


def main():
    u = pd.read_csv(HERE + '/giant-spins.csv')
    k = rebuild()
    got = set(k.source_id) & set(u.source_id)
    print(f'rebuilt {len(k)} steady waves on stretched orbits (their count was 137);'
          f' {len(got)} of the {len(u)} in giant-spins.csv are among them')

    r = k.ratio.values
    tide = np.minimum.reduce([abs(2 * r - 1), abs(3 * r - 1)]) < .03
    orb = abs(r - 1) < .03
    print(f'  of those, {int(tide.sum())} at half or a third of the orbit and {int(orb.sum())} at the orbit'
          f' (their counts were 25 and 7)')

    band = (r > .28) & (r < 1.2)
    print(f'\nthe ladder with the holes filled, ratios 0.28-1.2:')
    for lbl, m in (('as the table has it (holes cut)', band & ~tide & ~orb),
                   ('with the half and third stars back', band & ~orb),
                   ('with every cut star back', band)):
        x = np.log(r[m])
        P = power(x)
        print(f'  {lbl:<36} n {len(x):3d}   best {SP[P.argmax()]:.4f}  power {P.max():5.2f}'
              f'   at 0.1770 {power(x, D0)[0]:5.2f}')

    x = np.log(r[band & ~tide & ~orb])
    mu = np.angle(np.exp(2j * np.pi * x / D0).mean()) / 2 / np.pi % 1
    for lbl, m in (('at half or a third', band & tide), ('at the orbit', band & orb)):
        y = np.log(r[m])
        if not len(y):
            continue
        ph = (y / D0 - mu + .5) % 1 - .5
        print(f'\n  the {int(m.sum())} stars {lbl}: distance from the nearest rung, in rungs')
        print('   ', np.sort(np.round(ph, 2)))
        print(f'    {int((abs(ph) < .25).sum())} of {len(y)} within a quarter rung;'
              f' the kept stars manage {int((abs((x / D0 - mu + .5) % 1 - .5) < .25).sum())} of {len(x)}')


if __name__ == '__main__':
    main()
