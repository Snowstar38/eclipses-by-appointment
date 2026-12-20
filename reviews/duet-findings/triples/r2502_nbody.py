"""R2502 (TIC 334486349, 13.80 d): three-body search with the machinery of r2347_nbody.py, on
  - the 30 QLP mid-times of r2502_model.py (fit errors with a 0.5-min floor);
  - |cos i| at its five epochs from the same model (0.0879, 0.0808, 0.0672, 0.0634, 0.0525 at 2019.8, 2020.3, 2022.8,
    2024.3, 2024.8; 0.002 error floor), the sign of cos i free.
Pair: 1.4 + 0.9 Msun (assumed: r1 0.0846, r2 0.0436, the larger star 1 eclipsed at primary). Starts on a grid of P2
(45-800 d), three outer phases and two tilts; the pair alone as reference.
Run from the repository root:  python3 reviews/duet-findings/triples/r2502_nbody.py > reviews/duet-findings/triples/r2502-nbody-output.txt"""
import os, sys, math, json, multiprocessing as mp
import numpy as np, pandas as pd
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import r2347_nbody as N

ev = pd.read_csv(os.path.join(HERE, 'r2502-model-events.csv')).sort_values('t_mid').reset_index(drop=True)
ep = pd.read_csv(os.path.join(HERE, 'r2502-model-epochs.csv'))
N.TOB = ev.t_mid.values; N.KIND = ev.kind.values; N.ERR = np.hypot(ev.t_err_min.values, 0.5)/1440
EPOCH_BTJD = {'2019.8': 1770.0, '2020.3': 1967.0, '2022.8': 2870.0, '2024.3': 3420.0, '2024.8': 3600.0}
N.EPT = np.array([EPOCH_BTJD[str(e)] for e in ep.epoch]); N.ECI = ep.cos_i.values; N.ECE = np.hypot(ep.cos_i_err.values, 0.002)
N.M1, N.M2, N.R12 = 1.4, 0.9, 0.1282
N.P0, N.T00 = 13.801384, 3137.4152398
N.LO = [13.75, -0.6, -0.6, 2790, 80, 30, -0.9, -0.9, 0, -2.0, 0, -180]
N.HI = [13.85, 0.6, 0.6, 2810, 100, 1200, 0.9, 0.9, 6000, 0.6, 180, 180]


def job(start):
    P2, ph, inc2, om2 = start
    tc = 2800 + ((N.T00 - 2800) % N.P0); w = math.radians(124.0); e = 0.146
    p0 = [N.P0, math.sqrt(e)*math.cos(w), math.sqrt(e)*math.sin(w), tc, 90.0, P2, 0.3, 0.3, 2800 + ph*P2, math.log10(0.5), inc2, om2]
    try:
        r = least_squares(N.F, np.clip(p0, np.array(N.LO) + 1e-9, np.array(N.HI) - 1e-9), bounds=(N.LO, N.HI), x_scale=N.XS, max_nfev=80)
    except Exception as ex:
        return start, None, 1e12
    return start, list(r.x), float(np.sum(r.fun**2))


if __name__ == '__main__':
    def Fi(z): return N.F(list(z) + [300.0, 0.0, 0.0, 2800.0, -4.0, 90.0, 0.0])
    tc = 2800 + ((N.T00 - 2800) % N.P0); w = math.radians(124.0); e = 0.146
    z = least_squares(Fi, [N.P0, math.sqrt(e)*math.cos(w), math.sqrt(e)*math.sin(w), tc, 90.0], bounds=(N.LO[:5], N.HI[:5]), x_scale=N.XS[:5], max_nfev=200)
    print(f'R2502 pair alone: chi2 {np.sum(z.fun**2):.1f} (times {np.sum(z.fun[:len(N.TOB)]**2):.1f} for {len(N.TOB)}, |cos i| {np.sum(z.fun[len(N.TOB):]**2):.1f} for {len(N.EPT)})', flush=True)
    grid = [(P2, ph, inc2, om2) for P2 in (45, 70, 100, 140, 200, 280, 400, 560, 800) for ph in (0.0, 0.33, 0.67) for inc2, om2 in ((60, 30), (120, -30))]
    with mp.Pool(4) as pool: res = pool.map(job, grid)
    res = [r for r in res if r[1] is not None]; res.sort(key=lambda r: r[2])
    print(f'R2502 three-body fits: {len(N.TOB)} eclipse times, {len(N.EPT)} |cos i|; {len(res)} starts converged')
    for start, x, c in res[:10]:
        print(f'  start P2 {start[0]:4d} phase {start[1]:.2f} tilt {start[2]}/{start[3]}: ' + N.summary(x, c), flush=True)
    json.dump([dict(start=s, x=x, chi2=c) for s, x, c in res], open(os.path.join(HERE, 'r2502-nbody-fits.json'), 'w'))
