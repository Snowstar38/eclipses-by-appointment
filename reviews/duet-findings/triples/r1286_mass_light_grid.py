"""R1286: which pair masses and tertiary light fractions let one eccentric outer orbit fit both the TESS eclipse times
and Gaia DR3's acceleration and jerk. Same model and data as r1286_joint_orbit.py; a grid over the pair's mass M12
(0.55-1.7 Msun) and the tertiary's share of the light beta (0-0.9), with m3 and the orbit free (multistart over P3 and
e, eight processes). For each grid point the best joint chi2, its timing and Gaia parts and m3 are printed, with the
total absolute G magnitude main-sequence stars of those masses would give (a rough dwarf M_G(M) table; the system's
observed M_G is 5.44 from G = 12.16 and the 4.53 mas parallax), and the light share such a tertiary would have.
Run from the repository root (NumPy, SciPy, pandas):
  python3 reviews/duet-findings/triples/r1286_mass_light_grid.py > reviews/duet-findings/triples/r1286-mass-light-grid-output.txt
"""
import math, sys, os, concurrent.futures as cf
import numpy as np, pandas as pd
from scipy.optimize import least_squares
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r1286_joint_orbit as J

MT = np.array([[0.2, 12.3], [0.3, 10.9], [0.4, 9.9], [0.5, 9.0], [0.6, 8.0], [0.7, 7.2], [0.8, 6.4], [0.9, 5.8], [1.0, 4.8],
               [1.1, 4.3], [1.2, 3.9], [1.4, 3.1], [1.6, 2.5], [2.0, 1.5], [3.0, 0.0], [5.0, -1.5]])


def MG(m):
    return float(np.interp(m, MT[:, 0], MT[:, 1]))


def fit(args):
    M12, beta = args; rng = np.random.default_rng(int(M12 * 100 + beta * 10))
    best = (np.inf, None)
    for P0 in np.exp(np.linspace(np.log(250), np.log(3500), 10)):
        for e0 in (0.2, 0.6, 0.85):
            for _ in range(2):
                p0 = [math.log(P0), e0, rng.uniform(0, 2 * np.pi), rng.uniform(2000, 2000 + P0), math.radians(rng.uniform(30, 150)),
                      rng.uniform(0, 2 * np.pi), math.log(rng.uniform(0.2, 2.0))]
                lo = [math.log(150), 0, -10, 0, 0.01, -10, math.log(0.02)]; hi = [math.log(6000), 0.95, 20, 8000, math.pi - 0.01, 20, math.log(20)]
                try:
                    f = least_squares(J.resid, p0, args=(M12, beta), bounds=(lo, hi), max_nfev=300)
                except Exception:
                    continue
                if 2 * f.cost < best[0]:
                    best = (2 * f.cost, f.x)
    c2, p = best
    rt = J.resid(p, M12, beta, gaia=False); rg = J.resid(p, M12, beta)[len(J.t):]
    return dict(M12=M12, beta=beta, chi2=c2, chi2_timing=float(rt @ rt), chi2_gaia=float(rg @ rg), P3_d=math.exp(p[0]), e=p[1],
                i_deg=math.degrees(p[4]), m3=math.exp(p[6]))


if __name__ == '__main__':
    grid = [(m, b) for m in (0.55, 0.9, 1.3, 1.7) for b in (0.0, 0.3, 0.5, 0.7, 0.9)]
    with cf.ProcessPoolExecutor(8) as ex:
        R = pd.DataFrame(list(ex.map(fit, grid)))
    for i, r in R.iterrows():
        m3 = r.m3; Lp = 2 * 10 ** (-0.4 * MG(r.M12 / 2)); L3 = 10 ** (-0.4 * MG(m3))
        R.loc[i, 'MG_ms_total'] = -2.5 * math.log10(Lp + L3); R.loc[i, 'beta_ms'] = L3 / (Lp + L3)
    R.to_csv(J.D + 'r1286-mass-light-grid.csv', index=False, float_format='%.4g')
    print('pair mass M12 (two equal dwarfs for the light check), tertiary light share beta; best joint fit (Gaia errors x 4.0):')
    print(R.round(2).to_string(index=False))
    print('observed system M_G 5.44; a beta that main-sequence stars of those masses would give is beta_ms')
