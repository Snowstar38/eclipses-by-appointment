"""R2347 (TIC 234527336): sector 104's four eclipse times (full-frame cubes, 2026.4) as an out-of-sample test of the
three-body solutions, then refits with them added.
The cube times come from r2347_band.py (trapezoids; r2347-band.csv). In sectors 95-96 the same trapezoids sit 0.83 min
before (primaries) and 0.88 min after (secondaries) the physical model's QLP times of r2347_model.py, with 0.1-0.2 min
scatter, so sector 104's times are moved by those offsets and given 1.0-min errors.
Solutions tested: the six refined timing-only solutions of r2347_nbody.py (r2347-nbody-refined.json) and Earthshine's
two joint timing + Gaia DR4 epoch-velocity solutions (r2347-nbody-earthshine.json: the 234.5-d and 240.3-d basins, each
the 180-deg twin of a timing-only start, chosen by the velocities). None used sector 104's times; all used its |cos i|.
Then the 234.5-d solution and three of the six are refitted (timing + |cos i|, no velocities, 400 evaluations) with the
four times added.
Run from the repository root:  python3 reviews/duet-findings/triples/r2347_s104.py > reviews/duet-findings/triples/r2347-s104-output.txt
Writes r2347-nbody-s104.json."""
import os, sys, json, multiprocessing as mp
import numpy as np, pandas as pd
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import r2347_nbody as N

b = pd.read_csv(os.path.join(HERE, 'r2347-band.csv')); b = b[b.sector == 104]
SHIFT = {'P': 0.83, 'S': -0.88}
T104 = np.array([t + SHIFT[k]/1440 for t, k in zip(b.t_fit, b.kind)]); K104 = b.kind.values
REF = json.load(open(os.path.join(HERE, 'r2347-nbody-refined.json')))
ES = json.load(open(os.path.join(HERE, 'r2347-nbody-earthshine.json')))
SOLS = [(f'timing-only {x["x"][5]:.1f} d', x['x']) for x in REF] + [(f'joint {x["x"][5]:.1f} d', x['x']) for x in ES]


def predict(x):
    keep = (N.TOB, N.KIND, N.ERR, N.EPT)
    N.TOB, N.KIND, N.ERR, N.EPT = T104, K104, np.ones(len(T104)), np.array([4182.0])
    try: mt = N.model(x)[0]
    finally: N.TOB, N.KIND, N.ERR, N.EPT = keep
    return (T104 - mt)*1440


def job(x):
    c0 = float(np.sum(N.F(x)**2))
    r = least_squares(N.F, np.clip(x, np.array(N.LO) + 1e-9, np.array(N.HI) - 1e-9), bounds=(N.LO, N.HI), x_scale=N.XS, max_nfev=400)
    return c0, list(r.x), float(np.sum(r.fun**2))


if __name__ == '__main__':
    print('Sector 104 eclipse times, observed minus predicted (min), by solution (none fitted to them):')
    for name, x in SOLS:
        oc = predict(x)
        print(f'  {name:22s} m3 {10**x[9]:.2f}: ' + ' '.join(f'{k}{c:+6.1f}' for k, c in zip(K104, oc)) + f'   rms {np.sqrt(np.mean(oc**2)):5.1f}')
    o = np.argsort(np.r_[N.TOB, T104])
    N.TOB = np.r_[N.TOB, T104][o]; N.KIND = np.r_[N.KIND, K104][o]; N.ERR = np.r_[N.ERR, np.ones(len(T104))/1440][o]
    starts = [ES[0]['x'], REF[4]['x'], REF[1]['x'], REF[0]['x']]
    with mp.Pool(4) as pool: out = pool.map(job, starts)
    print(f'Refits with the four times added ({len(N.TOB)} times, {len(N.EPT)} |cos i|; 400 evaluations):')
    res = []
    for c0, x, c in sorted(out, key=lambda o: o[2]):
        mc, oc = N.forecast(x)
        print(f'  from chi2 {c0:7.1f}: ' + N.summary(x, c))
        print('     forecast 2026.9-2028.9: |cos i| ' + ' '.join(f'{abs(v):.3f}' for v in mc) + ' (eclipses stop above 0.090); primary O - C ' + ' '.join(f'{v:+.0f}' for v in oc) + ' min')
        res.append(dict(x=x, chi2=c))
    json.dump(res, open(os.path.join(HERE, 'r2347-nbody-s104.json'), 'w'))
