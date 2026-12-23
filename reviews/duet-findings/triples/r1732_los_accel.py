"""R1732 (TIC 47056924): how much line-of-sight acceleration do the eleven TESS eclipse times allow on top of the
398-d three-body fit, against the sky-plane acceleration Gaia DR4 sees (epoch astrometry: (-0.010 +- 0.043, -0.132 +- 0.030)
mas/yr^2, 4.4 sigma; parallax 0.841 mas; gaia-geometry/epoch-acceleration-82.csv)?
A body on an orbit of years accelerates the triple's centre of mass steadily over 2018-2026, which adds
q (t - TREF)^2 to every eclipse time with q = a_los / (2c) (q in min/yr^2 = 0.877 * a_los in km/s/yr). At DR4's
parallax the sky acceleration is 0.157 au/yr^2 = 0.74 km/s/yr, so a fourth body at a random orientation gives
|a_los| of the same order: |q| about 0.65 min/yr^2 for a 45-deg tilt of the acceleration out of the sky.
The three-body model of r1732_nbody.py is refitted (all nine parameters free, from its best fit) with q held on a grid
and with q free. Output: chi2 against q, and the |a_los| allowed at delta chi2 < 4, compared with the sky value.
--forecast  from r1732-los-accel.json: 2026 December to 2027 March primaries and secondaries for each held-q fit within
            delta chi2 4, against the q 0 fit (r1732-los-accel-forecast-output.txt).
Run from the repository root:  python3 reviews/duet-findings/triples/r1732_los_accel.py > reviews/duet-findings/triples/r1732-los-accel-output.txt
Needs numpy, scipy, rebound."""
import os, sys, json, multiprocessing as mp
import numpy as np
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
FORECAST = '--forecast' in sys.argv
sys.argv = sys.argv[:1]
import r1732_nbody as N

TREF = float(np.mean(N.TOB))
_model = N.model
Q = [0.0]


def model_q(p, tob):
    m = _model(p, tob)
    if m is None: return None
    return [(x[0] + Q[0]*((x[0] - TREF)/365.25)**2/1440,) + tuple(x[1:]) for x in m]


N.model = model_q
BEST = json.load(open(os.path.join(HERE, 'r1732-nbody-best.json')))
P0 = list(BEST['p'])
PLX = 0.8409; ACC = np.hypot(-0.0102, -0.132)          # mas, mas/yr^2
A_SKY = ACC*1e-3/(PLX*1e-3)*4.74047                    # km/s/yr
QPER = 0.5/299792.458*525960.0                          # min/yr^2 per km/s/yr


def fit_q(qfix, p0=P0, nfev=200):
    if qfix is None:
        lo, hi, xs = list(N.LO) + [-6.0], list(N.HI) + [6.0], list(N.XS) + [0.05]
        def f(z): Q[0] = z[-1]; return N.resid(list(z[:-1]))
        z0 = list(p0) + [0.0]
    else:
        lo, hi, xs = list(N.LO), list(N.HI), list(N.XS)
        def f(z): Q[0] = qfix; return N.resid(list(z))
        z0 = list(p0)
    z0 = np.clip(z0, np.array(lo) + 1e-9, np.array(hi) - 1e-9)
    r = least_squares(f, z0, bounds=(lo, hi), x_scale=xs, max_nfev=nfev)
    return qfix, float(np.sum(r.fun**2)), list(map(float, r.x))


if __name__ == '__main__' and FORECAST:
    from astropy.time import Time
    out = json.load(open(os.path.join(HERE, 'r1732-los-accel.json')))
    cmin = min(o['chi2'] for o in out)
    ok = sorted([o for o in out if not o['qfree'] and o['chi2'] < cmin + 4], key=lambda o: o['q'])
    ref = [o for o in ok if o['q'] == 0.0][0]
    def times(o):
        Q[0] = o['q']
        return [(t + o['q']*((t - TREF)/365.25)**2/1440, k) for t, k, _ in N.conj(N.build(o['p']), 4390.0, 4480.0)]
    t0 = times(ref)
    print('R1732 forecast against the q 0 fit, for each held-q fit within delta chi2 4 (' + ', '.join(f'q {o["q"]:+.2f}' for o in ok) + '):')
    other = [times(o) for o in ok]
    for t, k in t0:
        d = []
        for tt in other:
            c = [x for x, kk in tt if kk == k]; d.append((min(c, key=lambda x: abs(x - t)) - t)*1440)
        print(f'  {k} {Time(t + 2457000, format="jd").iso[:16]} UTC: ' + ' '.join(f'{v:+.0f}' for v in d) + ' min')
    sys.exit()

if __name__ == '__main__':
    grid = [-3.0, -2.0, -1.5, -1.0, -0.65, -0.3, 0.0, 0.3, 0.65, 1.0, 1.5, 2.0, 3.0]
    with mp.Pool(4) as pool: res = pool.map(fit_q, grid + [None])
    print(f'R1732: sky-plane acceleration from DR4 epoch astrometry {ACC:.3f} mas/yr^2 = {A_SKY:.2f} km/s/yr at parallax {PLX} mas; '
          f'q = {QPER:.3f} min/yr^2 per km/s/yr of line-of-sight acceleration (TREF BTJD {TREF:.1f})')
    print(f'three-body best without q: chi2 {BEST["chi2"]:.2f} for 11 times + width ratio')
    out = []
    for q, c, x in res:
        qq = x[-1] if q is None else q
        p = x[:-1] if q is None else x
        print(f'  q {"free" if q is None else "held"} {qq:+6.2f} min/yr^2 (a_los {qq/QPER:+5.2f} km/s/yr): chi2 {c:6.2f}  '
              f'{N.describe(p)}')
        out.append(dict(q=qq, qfree=q is None, chi2=c, p=p))
    held = sorted([o for o in out if not o['qfree']], key=lambda o: o['q'])
    cmin = min(o['chi2'] for o in out)
    qs = np.array([o['q'] for o in held]); cs = np.array([o['chi2'] for o in held])
    fine = np.linspace(qs[0], qs[-1], 601); cf = np.interp(fine, qs, cs)
    ok = fine[cf < cmin + 4]
    if len(ok):
        print(f'  delta chi2 < 4 (interpolated on the grid): q {ok.min():+.2f} to {ok.max():+.2f} min/yr^2, '
              f'a_los {ok.min()/QPER:+.2f} to {ok.max()/QPER:+.2f} km/s/yr against |a_sky| {A_SKY:.2f}; '
              f'tilt of the acceleration out of the sky plane at most {np.degrees(np.arctan(max(abs(ok.min()), abs(ok.max()))/QPER/A_SKY)):.0f} deg')
    json.dump(out, open(os.path.join(HERE, 'r1732-los-accel.json'), 'w'))
