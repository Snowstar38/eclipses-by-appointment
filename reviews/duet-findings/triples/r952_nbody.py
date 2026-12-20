"""R952 (TIC 143021460, 6.359 d): a tilted three-body fit of its 22 timed primaries (triples/r952-events.csv, best product
per eclipse: sector 31 SPOC, 97 QLP, 105-107 cubes), times and durations together, with Gaia DR4's spectroscopic
tertiary (SB1SB1: P2 667.2 +- 8.3 d, e2 0.581 +- 0.079, omega2 211.2 +- 6.7 deg, periastron BTJD 1,121 +- 7, K 10.85 +- 1.77
km/s) as priors on the outer orbit, and DR4's astrometric inclination of the same outer orbit (80.6 +- 1.0 deg, or 99.4 deg
for the other sense of motion on the sky) as the start of the outer inclination. The pair's masses are held at
1.2 + 1.0 Msun (no double-lined orbit; the duration-survey entry's assumption). Model: r692_nbody.Model (rebound IAS15,
light travel, T14 from first to last contact at a fitted R1 + R2), tilted: outer inclination and node on the sky free.
The fit asks whether one tertiary on DR4's orbit gives both the 1.03-h drop in T14 between 2020 and 2025 and the pause
in 2025-26 without spoiling the times, and what mutual inclination and m3 that needs; then forecasts T14 across the
next periastron (DR4 astrometric: BTJD 4,409 +- 12, 2027 January 3).
Run from the repository root:  python3 reviews/duet-findings/triples/r952_nbody.py > reviews/duet-findings/triples/r952-nbody-output.txt"""
import math, sys, os, multiprocessing as mp
import numpy as np, pandas as pd
from scipy.optimize import least_squares
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r692_nbody as N

D = N.D
ev = pd.read_csv(D + 'r952-events.csv')
ev = ev.sort_values('t_err').groupby('cycle').head(1).sort_values('t_mid').reset_index(drop=True)
N.TOB = ev.t_mid.values; N.KIND = np.array(['P']*len(ev)); N.SEC = ev.sector.values
N.ERR = np.hypot(ev.t_err.values, 0.3/1440); N.T14 = ev.T14_h.values/24; N.ET14 = np.hypot(ev.T14_err_h.values, 0.02)/24
N.Model.masses = lambda self, i1: (1.2, 1.0)
o = pd.read_csv(D + 'dr4-sb-tertiary-orbits.csv').set_index('row_id').loc['R952']
N.DR4 = DR4 = dict(P=o.period2, eP=o.period2_error, e=o.eccentricity2, ee=o.eccentricity2_error, w=math.radians(o.arg_periastron2),
                   ew=math.radians(o.arg_periastron2_error), T=o.t_periastron2 + 936.875, eT=o.t_periastron2_error,
                   K=o.semi_amplitude_primary2, eK=o.semi_amplitude_primary2_error)
TOB, n = N.TOB, len(N.TOB)
LO = [6.350, -0.4, -0.4, 2795, 80.0, 600, -0.95, -0.95, 900, -1.3, 1.0, 20, -90]
HI = [6.368, 0.4, 0.4, 2810, 90.0, 730, 0.95, 0.95, 1400, 0.5, 4.0, 160, 90]
XS = [1e-5, 0.01, 0.01, 0.002, 0.05, 0.5, 0.02, 0.02, 2.0, 0.02, 0.01, 0.3, 0.3]

def start(inc2, node2):
    tc0 = 2800.0 + ((2147.386867 - 2800.0) % 6.35912)
    return [6.35912, 0.05, 0.05, tc0, 88.5, DR4['P'], math.sqrt(DR4['e'])*math.cos(DR4['w']), math.sqrt(DR4['e'])*math.sin(DR4['w']),
            DR4['T'], math.log10(0.75), 2.4, inc2, node2]

def job(a):
    inc2, node2 = a; M = N.Model(tilt=True); p0 = start(inc2, node2)
    r = least_squares(M.F, np.clip(p0, np.array(LO)+1e-9, np.array(HI)-1e-9), bounds=(LO, HI), x_scale=XS, max_nfev=80)
    return inc2, node2, float(np.sum(r.fun**2)), float(np.sum(r.fun[:n]**2)), float(np.sum(r.fun[n:2*n]**2)), [float(v) for v in r.fun[2*n:]], list(map(float, r.x))

def mutual(i1, i2, dn):
    r = math.radians
    return math.degrees(math.acos(math.cos(r(i1))*math.cos(r(i2)) + math.sin(r(i1))*math.sin(r(i2))*math.cos(r(dn))))

if __name__ == '__main__':
    print(f'R952 / TIC 143021460: {n} primaries, sectors {sorted(set(int(s) for s in N.SEC))}; pair held at 1.2 + 1.0 Msun')
    grid = [(i2, nd) for i2 in (80.6, 99.4) for nd in (-30.0, -15.0, 0.0, 15.0, 30.0)]
    with mp.Pool(4) as pool: res = pool.map(job, grid)
    print('Starts (outer inclination, node on the sky relative to the pair): chi2 total / times / durations; DR4 pulls P2 e2 w2 T2 K; fitted outer inc, node, mutual, m3, i1')
    for i2, nd, c, ct, cd, pr, x in sorted(res, key=lambda z: z[2]):
        print(f'  start {i2:5.1f} {nd:+5.1f}: {c:9.1f} / {ct:8.1f} / {cd:7.1f}; pulls ' + ' '.join(f'{v:+.1f}' for v in pr)
              + f'; inc2 {x[11]:.1f} node {x[12]:+.1f} mutual {mutual(x[4], x[11], x[12]):.1f} deg, m3 {10**x[9]:.2f}, i1 {x[4]:.2f}, R1 + R2 {x[10]:.2f}', flush=True)
    i2, nd, c, ct, cd, pr, x = min(res, key=lambda z: z[2]); M = N.Model(tilt=True)
    mt, md = M.events(x)
    print('Best: O - model (min) and T14 obs / model (h) per eclipse')
    for j in range(n):
        print(f'   s{N.SEC[j]:3d} BTJD {TOB[j]:.4f}: {(TOB[j]-mt[j])*1440:+6.2f} +- {N.ERR[j]*1440:.2f}; T14 {N.T14[j]*24:.3f} / {md[j]*24:.3f}')
    print('Best: the pair inclination, BTJD: ' + '; '.join(f'{t:.0f} {N.elements(M, x, t)[2]:.3f} deg' for t in (2150, 2439, 3096, 3752, 3960, 4250, 4409, 4500, 5066, 5200)))
    fc = [f for f in N.forecast(M, x, 4300.0, 4700.0) if f[1] == 'P'][::4]
    print('Best: forecast primary T14 (contacts on a 7.2-min grid), every fourth primary: ' + '; '.join(f'{t:.1f} {d:.2f} h' for t, k, d in fc))
