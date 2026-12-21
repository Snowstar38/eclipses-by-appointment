"""R3244 three-body fits on the 22 cube primary times (r3244-cube-times.csv, 0.5-min floor) and the four |cos i| of
r3244_model.py, with the machinery of r3244_nbody.py (pair 1.2 + 0.27 Msun) and one addition: before each fit the
osculating inner period and conjunction time are calibrated so that the model's mean eclipse period and phase match
TESS's (8.419012 d, BTJD 2865.0062). A close third star makes the osculating and mean periods differ by up to 0.03 d,
and an uncalibrated start then misses the 2018 eclipses by days and returns no gradient.
  --free    outer period 100-600 d; starts at P2 275, 284, 293 d, three outer phases, eight tilts (35 and 60 deg
            either side of the pair's plane, in inclination and in node); the inner eccentricity free, as in
            r3244_nbody.py                                               -> r3244-wide-free.json
  --eprior  starts at P2 142 and 283 d, three phases, four tilts; the inner eccentricity held by its measurements as
            two more terms: e1 cos w1 = -0.0115 +- 0.003 (secondary at phase 0.4853) and e1 = 0.17 +- 0.08 (DR4 SB1)
                                                                          -> r3244-wide-eprior.json
Each start: 150 evaluations. Run from the repository root (numpy, pandas, scipy, rebound; about 25 and 10 min on four cores):
  python3 reviews/duet-findings/triples/r3244_wide.py --free > reviews/duet-findings/triples/r3244-wide-output.txt
  python3 reviews/duet-findings/triples/r3244_wide.py --eprior >> reviews/duet-findings/triples/r3244-wide-output.txt
Velocity test of the results (Gaia DR4 epoch RVs; the house's script):
  DUET_TRIPLES=reviews/duet-findings/triples python3 reviews/2026-12-21-errata-flat-triples/nbodyrv.py R3244 r3244-wide-free.json"""
import os, sys, math, json, multiprocessing as mp
import numpy as np, pandas as pd
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
_a = sys.argv; sys.argv = ['x', '--report']
import r3244_nbody as R
sys.argv = _a
N = R.N
c = pd.read_csv(os.path.join(HERE, 'r3244-cube-times.csv')); c = c[c.used == 1].sort_values('t_cube')
N.TOB = c.t_cube.values; N.KIND = np.array(['P']*len(c)); N.ERR = np.hypot(c.err_min.values, 0.5)/1440; N.TPRED = N.TOB.copy()
N.LO[5], N.HI[5] = 100, 600
EPRIOR = '--eprior' in sys.argv


def crossings(p, t1, step=0.05):
    sim = N.build(p)
    if sim is None: return None
    ts = []; x0, _, _ = N.rel(sim); t = sim.t
    while t < t1:
        t += step; sim.integrate(t, exact_finish_time=1); x, vx, z = N.rel(sim)
        if (x0 > 0 >= x or x0 < 0 <= x) and z > 0: ts.append(t - step*x/(x - x0) if x != x0 else t)
        x0 = x
    return np.array(ts)


def calibrate(p, Pobs=8.419012, Tobs=2865.0062, span=300):
    p = list(p)
    for _ in range(4):
        ts = crossings(p, N.EP + span)
        if ts is None or len(ts) < 5: return None
        n = np.round((ts - ts[0])/p[0]); a = np.polyfit(n, ts, 1); p[0] *= Pobs/a[0]
        k = round((Tobs - a[1])/a[0]); dt = Tobs - (a[1] + k*a[0]); p[3] += (dt + a[0]/2) % a[0] - a[0]/2
    return p


def F(p):
    r = N.F(p)
    if not EPRIOR: return r
    e1 = p[1]**2 + p[2]**2; w1 = math.atan2(p[2], p[1])
    return np.concatenate([r, [(e1*math.cos(w1) + 0.0115)/0.003, (e1 - 0.17)/0.08]])


def job(st):
    P2, ph, i2, om2 = st
    if EPRIOR:
        w = math.radians(94.0); p0 = [8.419011, math.sqrt(0.12)*math.cos(w), math.sqrt(0.12)*math.sin(w), 2806.07, 93.8]
    else:
        p0 = R.start_inner(); p0[4] = 93.8
    p0 = calibrate(p0 + [P2, math.sqrt(0.1), 0.0, 2800 + ph*P2, math.log10(0.3), i2, om2])
    if p0 is None: return st, None, 1e12
    try:
        r = least_squares(F, np.clip(p0, np.array(N.LO) + 1e-9, np.array(N.HI) - 1e-9), bounds=(N.LO, N.HI), x_scale=N.XS, max_nfev=150)
    except Exception: return st, None, 1e12
    return st, list(r.x), float(np.sum(r.fun**2))


def summ(x, c):
    e1 = x[1]**2 + x[2]**2; w1 = math.degrees(math.atan2(x[2], x[1]))
    return R.summary(x, c) + f'  e1 {e1:.3f} w1 {w1:.0f} (e1 cos w1 {e1*math.cos(math.radians(w1)):+.4f})'


if __name__ == '__main__':
    if EPRIOR:
        tilts = [(94.5, 1), (97, 6), (133.8, 0), (93.8, 40)]
        grid = [(P2, ph, i2, om) for P2 in (142.0, 283.0) for ph in (0, 1/3, 2/3) for i2, om in tilts]
    else:
        tilts = [(93.8 + j, 0) for j in (35, 60)] + [(93.8 - j, 0) for j in (35, 60)] + [(93.8, j) for j in (35, 60)] + [(93.8, -j) for j in (35, 60)]
        grid = [(P2, ph, i2, om) for P2 in (275.0, 284.0, 293.0) for ph in (0, 1/3, 2/3) for i2, om in tilts]
    with mp.Pool(4) as pool: res = pool.map(job, grid, chunksize=1)
    res = [r for r in res if r[1] is not None]; res.sort(key=lambda r: r[2])
    tag = 'eprior' if EPRIOR else 'free'
    json.dump([dict(start=s, x=x, chi2=cc) for s, x, cc in res], open(os.path.join(HERE, f'r3244-wide-{tag}.json'), 'w'))
    print(f'R3244 calibrated three-body fits, {tag}: {len(N.TOB)} cube times, {len(N.EPT)} |cos i|' + (', inner-eccentricity terms' if EPRIOR else '') + f'; {len(res)} of {len(grid)} starts converged')
    for s, x, cc in res[:14]: print(f'  start P2 {s[0]:.0f} phase {s[1]:.2f} i2/node {s[2]:.1f}/{s[3]:.0f}: ' + summ(x, cc), flush=True)
