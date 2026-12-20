"""R3244 (TIC 234331676, 8.419 d): three-body search with the machinery of r2347_nbody.py and r3241_nbody.py, on
  - the 19 QLP primary mid-times of r3244_model.py (fit errors with a 0.5-min floor);
  - |cos i| at its four epochs from the same model (2018.6, 2020.7, 2023.6, 2025.6; 0.002 error floor), sign free.
Pair: 1.2 + 0.27 Msun (assumed: Gaia DR4 SB1 K1 24.5 km/s gives f(m) 0.0128 Msun, so a 0.27-Msun companion next to a
1.2-Msun primary; r1 0.0841 and r2 0.0152 then give R1 1.7 and R2 0.30 Rsun, the small star in front at primary).
Starts: P2 25-700 d, three outer phases, four tilts (about 41 and 14 deg from the pair's plane), 150 evaluations; the
six best distinct starts and their 180-deg twins refined with 500.
Run from the repository root:  python3 reviews/duet-findings/triples/r3244_nbody.py > reviews/duet-findings/triples/r3244-nbody-output.txt
(--refine reruns only the refinement from r3244-nbody-fits.json; --report prints r3244-nbody-refined.json)
Writes r3244-nbody-fits.json and r3244-nbody-refined.json next to this script."""
import os, sys, math, json, multiprocessing as mp
import numpy as np, pandas as pd
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import r2347_nbody as N

ev = pd.read_csv(os.path.join(HERE, 'r3244-model-events.csv')); ev = ev[ev.free == 1].sort_values('t_mid').reset_index(drop=True)
N.TOB = ev.t_mid.values; N.KIND = ev.kind.values; N.ERR = np.hypot(ev.t_err_min.values, 0.5)/1440
ep = pd.read_csv(os.path.join(HERE, 'r3244-model-epochs.csv'))
N.EPT = ep.btjd.values; N.ECI = np.abs(ep.cos_i.values); N.ECE = np.hypot(ep.cos_i_err.values, 0.002)
N.M1, N.M2, N.R12 = 1.2, 0.27, 0.0993
N.P0, N.T00 = 8.419011, 2865.00728
N.LO = [8.38, -0.6, -0.6, 2790, 80, 20, -0.9, -0.9, 0, -2.5, 0, -180]
N.HI = [8.46, 0.6, 0.6, 2810, 100, 1500, 0.9, 0.9, 6000, 0.6, 180, 180]
E1, W1 = 0.072, 101.0


def start_inner():
    tc = 2800 + ((N.T00 - 2800) % N.P0); w = math.radians(W1)
    return [N.P0, math.sqrt(E1)*math.cos(w), math.sqrt(E1)*math.sin(w), tc, 90.0]


def job(start):
    P2, ph, inc2, om2 = start
    p0 = start_inner() + [P2, 0.3, 0.3, 2800 + ph*P2, math.log10(0.4), inc2, om2]
    try:
        r = least_squares(N.F, np.clip(p0, np.array(N.LO) + 1e-9, np.array(N.HI) - 1e-9), bounds=(N.LO, N.HI), x_scale=N.XS, max_nfev=150)
    except Exception:
        return start, None, 1e12
    return start, list(r.x), float(np.sum(r.fun**2))


def refine(x):
    r = least_squares(N.F, np.clip(x, np.array(N.LO) + 1e-9, np.array(N.HI) - 1e-9), bounds=(N.LO, N.HI), x_scale=N.XS, max_nfev=500)
    return list(r.x), float(np.sum(r.fun**2))


def summary(x, c):
    r = N.F(x); n = len(N.TOB); ct = float(np.sum(r[:n]**2)); cc = float(np.sum(r[n:]**2)); m = N.model(x)
    if m is None: return f'chi2 {c:8.1f} (the model fails at this solution)  P2 {x[5]:6.1f}'
    mc = m[1]
    ci1, ci2 = math.cos(math.radians(x[4])), math.cos(math.radians(x[10]))
    mu = math.degrees(math.acos(max(-1, min(1, ci1*ci2 + math.sqrt(1 - ci1**2)*math.sqrt(1 - ci2**2)*math.cos(math.radians(x[11]))))))
    return (f'chi2 {c:8.1f} (times {ct:.1f} for {n}, |cos i| {cc:.1f} for {len(N.EPT)})  P2 {x[5]:6.1f}  e2 {x[6]**2 + x[7]**2:.2f}  m3 {10**x[9]:.2f}  '
            f'i2 {x[10]:.1f}  node {x[11]:+.1f}  mutual {mu:.1f}  cos i ' + ' '.join(f'{v:+.4f}' for v in mc))


def grid_search():
    def Fi(z): return N.F(list(z) + [300.0, 0.0, 0.0, 2800.0, -4.0, 90.0, 0.0])
    z = least_squares(Fi, start_inner(), bounds=(N.LO[:5], N.HI[:5]), x_scale=N.XS[:5], max_nfev=200)
    n = len(N.TOB)
    print(f'R3244 pair alone: chi2 {np.sum(z.fun**2):.1f} (times {np.sum(z.fun[:n]**2):.1f} for {n}, |cos i| {np.sum(z.fun[n:]**2):.1f} for {len(N.EPT)})', flush=True)
    grid = [(P2, ph, inc2, om2) for P2 in (25, 40, 60, 90, 130, 180, 250, 350, 500, 700) for ph in (0.0, 0.33, 0.67) for inc2, om2 in ((60, 30), (120, -30), (80, 10), (100, -10))]
    with mp.Pool(4) as pool: res = pool.map(job, grid)
    res = [r for r in res if r[1] is not None and r[2] < 1e7]; res.sort(key=lambda r: r[2])
    print(f'R3244 three-body starts: {n} times, {len(N.EPT)} |cos i|; {len(res)} starts converged (150 evaluations)')
    for start, x, c in res[:10]:
        print(f'  start P2 {start[0]:4d} phase {start[1]:.2f} tilt {start[2]}/{start[3]}: ' + summary(x, c), flush=True)
    json.dump([dict(start=s, x=x, chi2=c) for s, x, c in res], open(os.path.join(HERE, 'r3244-nbody-fits.json'), 'w'))


def refine_all():
    res = [(f['start'], f['x'], f['chi2']) for f in json.load(open(os.path.join(HERE, 'r3244-nbody-fits.json')))]
    seen, top = [], []
    for s, x, c in res:
        if all(abs(x[5] - a)/a > 0.05 for a in seen):
            seen.append(x[5]); top.append(x)
        if len(top) == 6: break
    with mp.Pool(4) as pool: out = pool.map(refine, top)
    tw = [list(x[:6]) + [-x[6], -x[7]] + list(x[8:]) for x, c in out]
    with mp.Pool(4) as pool: out += pool.map(refine, tw)
    out.sort(key=lambda o: o[1])
    json.dump([dict(x=x, chi2=c) for x, c in out], open(os.path.join(HERE, 'r3244-nbody-refined.json'), 'w'))
    report(out)


def report(out):
    print('Refined (500 evaluations from the six best distinct starts and their 180-deg twins):')
    for x, c in out:
        print('  ' + summary(x, c))
        try:
            mc, oc = N.forecast(x, years=(2026.9, 2027.9, 2028.9, 2029.9))
            print('     forecast 2026.9-2029.9: |cos i| ' + ' '.join(f'{abs(v):.3f}' for v in mc) + '; primary O - C ' + ' '.join(f'{v:+.0f}' for v in oc) + ' min')
        except TypeError:
            print('     forecast 2026.9-2029.9: the pair leaves the conjunction geometry the model times (no eclipse ordering), not forecast')


if __name__ == '__main__':
    if '--report' in sys.argv:
        report([(f['x'], f['chi2']) for f in json.load(open(os.path.join(HERE, 'r3244-nbody-refined.json')))])
    else:
        if '--refine' not in sys.argv: grid_search()
        refine_all()
