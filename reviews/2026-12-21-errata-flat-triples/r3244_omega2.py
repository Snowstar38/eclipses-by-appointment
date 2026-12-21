"""R3244 with Gaia DR4's periastron angle held as well: does a 142-d solution survive it?

r3244_dr4orbit.py holds P2, e2, |cos i2|, the periastron time and a1 at DR4's values and leaves
omega2 free, because omega2 is where the 180-degree branch ambiguity sits. outerphase.py shows the
flat solutions using that freedom: they reach omega2 127 deg, 11.4 sigma from DR4's 1.43 +- 11.03
and 54 deg from its twin, while keeping the periastron time within 1.2 sigma. The epoch velocities
meanwhile put the third body at the twin, 181.4 deg (nbodyrv.py, k3 -1.01 against the solutions that
do sit near DR4's omega).

So the ambiguity is a choice between two values, not a licence for any value. This adds a sixth
astrometric term, omega2 against **one named branch**, and runs r3244_dr4orbit.py's own --t14 grid
under it: same residuals, same starts, same evaluation counts. Run it once per branch. What the
eclipse times then cost is the measurement.

    python r3244_omega2.py --twin        omega2 held at 181.43 +- 11.03 deg (what the velocities want)
    python r3244_omega2.py --published   omega2 held at 1.43 +- 11.03 deg
"""
import os, sys, math, json, multiprocessing as mp
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TRIPLES = os.environ.get('DUET_TRIPLES', os.path.join(HERE, '..', 'duet-findings', 'triples'))
sys.path.insert(0, TRIPLES)
SAVED = list(sys.argv)
sys.argv = [sys.argv[0], '--dr4', '--t14']        # r3244_dr4orbit.job reads argv for the start grid
import r3244_dr4orbit as D                         # noqa: E402
sys.argv = SAVED

W2E = 11.029254
W2 = (1.433307 + 180.0) % 360 if '--published' not in sys.argv else 1.433307
BRANCH = 'published' if '--published' in sys.argv else 'twin'
D.use_t14()                                        # durations instead of |cos i|, as --t14 does
_astro = D.astro_terms


def astro_terms(p):
    """Duet's five terms, plus omega2 against the named branch"""
    w2 = math.degrees(math.atan2(p[7], p[6])) % 360
    dw = (w2 - W2 + 180.0) % 360.0 - 180.0
    return np.r_[_astro(p), dw / W2E]


D.astro_terms = astro_terms
GRID = [((w2, inc2, om2), True) for w2 in range(0, 360, 60) for inc2 in (88.5, 91.5)
        for om2 in (-12, -8, -4, 0, 4, 8, 12)]


def omega(x):
    return math.degrees(math.atan2(x[7], x[6])) % 360


if __name__ == '__main__':
    print(f'R3244, DR4 elements as Gaussian terms with omega2 held at the {BRANCH} branch, '
          f'{W2:.2f} +- {W2E:.2f} deg; durations fitted, {len(D.N.TOB)} times; {len(GRID)} flat starts')
    print('  for comparison, omega2 free: chi2 324.2 at omega2 127.2 deg (r3244-dr4orbit-fits-dr4-t14.json)')
    with mp.Pool(os.cpu_count()) as pool: res = pool.map(D.job, GRID)
    res = [r for r in res if r[1] is not None and r[2] < 1e7]; res.sort(key=lambda r: r[2])
    print(f'{len(res)} of {len(GRID)} starts converged; best ten after 150 evaluations:')
    for s, x, c in res[:10]:
        print('  start w2 {} i2 {} node {}: '.format(*s) + D.summary(x, c, True) + f'  omega2 {omega(x):.1f}', flush=True)
    top, seen = [], []
    for s, x, c in res:
        key = (round(x[5] / 5), round(x[11] / 20), x[10] > 90)
        if key not in seen: seen.append(key); top.append(x)
        if len(top) == 8: break
    with mp.Pool(os.cpu_count()) as pool: out = pool.map(D.refine, [(x, True) for x in top])
    out.sort(key=lambda o: o[1])
    print('Refined (500 evaluations, eight best distinct starts):')
    for x, c in out:
        print('  ' + D.summary(x, c, True) + f'  omega2 {omega(x):.1f} ({(omega(x) - W2 + 180) % 360 - 180:+.1f} deg '
              f'= {((omega(x) - W2 + 180) % 360 - 180) / W2E:+.1f} sigma)', flush=True)
    json.dump([dict(x=x, chi2=c) for x, c in out],
              open(os.path.join(HERE, f'r3244-omega2-{BRANCH}.json'), 'w'), indent=1)
