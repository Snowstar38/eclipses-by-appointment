"""R3241 (TIC 198181362, 11.14 d): what third body tilts the pair into eclipse between 2020 and 2021 and moves its eclipses by
+-35 min within months?  Three-body fits with the machinery of r2347_nbody.py (rebound IAS15, observer on +z, light travel of
the pair's centre of mass included) to
  - the 67 free QLP mid-times of r3241_model.py (fit errors with a 0.5-min floor; 1.5 min more in sector 85's second
    orbit, timing/time_offsets.py), primaries 2021.6-2025.1 and secondaries 2024.1-2025.1;
  - |cos i| of the pair at the model's twelve epochs (0.001 error floor; 0.003 for sector 41's single grazing eclipse),
    the sign of cos i free;
  - no eclipse in sectors 14-25 (2019.4-2020.2): r3241_model.py --early puts |cos i| >= 0.089 there; a one-sided penalty
    (0.001 per unit) at BTJD 1700, 1850 and 2000.
Pair: 1.0 + 0.8 Msun (assumed; Gaia DR4 SB1 K1 51.3 km/s gives f(m) 0.156 Msun, which 1.0 + 0.8 at i 86 deg matches;
the smaller star 2, r2 0.0354, in front at primary). Free: inner P1, sqrt(e1) cos/sin w1, conjunction time near
BTJD 2800, i1; outer P2, sqrt(e2) cos/sin w2, periastron time, log m3, outer inclination and node.
Starts: a grid of P2 (40-900 d), three outer phases and four tilts (about 41 and 14 deg from the pair's plane), 150
evaluations each; the six best distinct starts
are then refined with 500 evaluations, and each refined solution's 180-deg twin (w2 + 180 deg at the same periastron
time) is refined too, because timing hardly tells the two apart.
Run from the repository root:  python3 reviews/duet-findings/triples/r3241_nbody.py > reviews/duet-findings/triples/r3241-nbody-output.txt
Writes r3241-nbody-fits.json and r3241-nbody-refined.json next to this script."""
import os, sys, math, json, multiprocessing as mp
import numpy as np, pandas as pd
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import r2347_nbody as N

ev = pd.read_csv(os.path.join(HERE, 'r3241-model-events.csv'))
ev = ev[ev.free == 1].sort_values('t_mid').reset_index(drop=True)
extra = np.where((ev.sector == 85) & (ev.t_mid > 3623.4), 1.5, 0.0)
N.TOB = ev.t_mid.values; N.KIND = ev.kind.values; N.ERR = np.sqrt(ev.t_err_min.values**2 + 0.5**2 + extra**2)/1440
ep = pd.read_csv(os.path.join(HERE, 'r3241-model-epochs.csv'))
N.EPT = np.r_[ep.btjd.values, [1700.0, 1850.0, 2000.0]]
N.ECI = np.r_[np.abs(ep.cos_i.values), [0.089]*3]
N.ECE = np.r_[np.where(ep.sectors.astype(str) == '41', 0.003, np.hypot(ep.cos_i_err.values, 0.001)), [0.001]*3]
NEP = len(ep)
N.M1, N.M2, N.R12 = 1.0, 0.8, 0.0870
N.P0, N.T00 = 11.141743, 3473.66479
N.LO = [11.10, -0.6, -0.6, 2790, 80, 25, -0.9, -0.9, 0, -2.5, 0, -180]
N.HI = [11.18, 0.6, 0.6, 2810, 100, 1500, 0.9, 0.9, 6000, 0.6, 180, 180]
E1, W1 = 0.10, 50.0


def F(p):
    """N.F with the three no-eclipse epochs as one-sided limits"""
    r = N.F(p); n = len(N.TOB) + NEP
    r[n:] = np.maximum(r[n:], 0.0)       # residual (0.089 - |cos i|)/0.001 counts only when |cos i| < 0.089
    return r


def start_inner():
    tc = 2800 + ((N.T00 - 2800) % N.P0); w = math.radians(W1)
    return [N.P0, math.sqrt(E1)*math.cos(w), math.sqrt(E1)*math.sin(w), tc, 90.0]


def job(start):
    P2, ph, inc2, om2 = start
    p0 = start_inner() + [P2, 0.3, 0.3, 2800 + ph*P2, math.log10(0.4), inc2, om2]
    try:
        r = least_squares(F, np.clip(p0, np.array(N.LO) + 1e-9, np.array(N.HI) - 1e-9), bounds=(N.LO, N.HI), x_scale=N.XS, max_nfev=150)
    except Exception:
        return start, None, 1e12
    return start, list(r.x), float(np.sum(r.fun**2))


def refine(x):
    r = least_squares(F, np.clip(x, np.array(N.LO) + 1e-9, np.array(N.HI) - 1e-9), bounds=(N.LO, N.HI), x_scale=N.XS, max_nfev=500)
    return list(r.x), float(np.sum(r.fun**2))


def twin(x):
    y = list(x); y[6], y[7] = -x[6], -x[7]; return y


def summary(x, c):
    r = F(x); n = len(N.TOB); ct = float(np.sum(r[:n]**2)); cc = float(np.sum(r[n:n + NEP]**2)); ce = float(np.sum(r[n + NEP:]**2))
    m = N.model(x); mc = m[1]
    e2 = x[6]**2 + x[7]**2
    ci1, ci2 = math.cos(math.radians(x[4])), math.cos(math.radians(x[10]))
    mu = math.degrees(math.acos(max(-1, min(1, ci1*ci2 + math.sqrt(1 - ci1**2)*math.sqrt(1 - ci2**2)*math.cos(math.radians(x[11]))))))
    return (f'chi2 {c:8.1f} (times {ct:.1f} for {n}, |cos i| {cc:.1f} for {NEP}, 2019-20 limit {ce:.1f})  P2 {x[5]:6.1f}  e2 {e2:.2f}  '
            f'm3 {10**x[9]:.2f}  i2 {x[10]:.1f}  node {x[11]:+.1f}  mutual {mu:.1f}  cos i 2019.6 {mc[NEP + 1]:+.4f} 2021.6 {mc[0]:+.4f} 2024.9 {mc[NEP - 1]:+.4f}')


def forecast(x, years=(2026.0, 2026.5, 2027.0, 2027.5, 2028.0, 2029.0, 2030.0)):
    keep = (N.TOB, N.KIND, N.ERR, N.EPT)
    ts = np.array([(y - 2014.94)*365.25 for y in years]); n = np.round((ts - N.T00)/N.P0); tp = N.T00 + n*N.P0
    N.TOB, N.KIND, N.ERR, N.EPT = tp, np.array(['P']*len(tp)), np.ones(len(tp)), tp
    try: mt, mc, _ = N.model(x)
    finally: N.TOB, N.KIND, N.ERR, N.EPT = keep
    return mc, (mt - tp)*1440


if __name__ == '__main__':
    def Fi(z): return F(list(z) + [300.0, 0.0, 0.0, 2800.0, -4.0, 90.0, 0.0])
    z = least_squares(Fi, start_inner(), bounds=(N.LO[:5], N.HI[:5]), x_scale=N.XS[:5], max_nfev=200)
    n = len(N.TOB)
    print(f'R3241 pair alone: chi2 {np.sum(z.fun**2):.1f} (times {np.sum(z.fun[:n]**2):.1f} for {n}, |cos i| {np.sum(z.fun[n:]**2):.1f})', flush=True)
    grid = [(P2, ph, inc2, om2) for P2 in (40, 60, 90, 130, 180, 250, 350, 500, 700, 900) for ph in (0.0, 0.33, 0.67) for inc2, om2 in ((60, 30), (120, -30), (80, 10), (100, -10))]
    with mp.Pool(4) as pool: res = pool.map(job, grid)
    res = [r for r in res if r[1] is not None]; res.sort(key=lambda r: r[2])
    print(f'R3241 three-body starts: {n} eclipse times, {NEP} |cos i|, 3 limits; {len(res)} starts converged (150 evaluations)')
    for start, x, c in res[:10]:
        print(f'  start P2 {start[0]:4d} phase {start[1]:.2f} tilt {start[2]}/{start[3]}: ' + summary(x, c), flush=True)
    json.dump([dict(start=s, x=x, chi2=c) for s, x, c in res], open(os.path.join(HERE, 'r3241-nbody-fits.json'), 'w'))
    seen, top = [], []
    for s, x, c in res:
        if all(abs(x[5] - a)/a > 0.05 for a in seen):
            seen.append(x[5]); top.append(x)
        if len(top) == 6: break
    with mp.Pool(4) as pool: out = pool.map(refine, top)
    with mp.Pool(4) as pool: out += pool.map(refine, [twin(x) for x, c in out])
    out.sort(key=lambda o: o[1])
    print('Refined (500 evaluations from the six best distinct starts and their 180-deg twins):')
    for x, c in out:
        print('  ' + summary(x, c))
        mc, oc = forecast(x)
        print('     forecast 2026.0-2030.0: |cos i| ' + ' '.join(f'{abs(v):.3f}' for v in mc) + '; primary O - C ' + ' '.join(f'{v:+.0f}' for v in oc) + ' min')
    json.dump([dict(x=x, chi2=c) for x, c in out], open(os.path.join(HERE, 'r3241-nbody-refined.json'), 'w'))
