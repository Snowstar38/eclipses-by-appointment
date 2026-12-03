"""R1576: the outer period's aliases. Sectors 43-45 fix the periastron passage (BTJD about 2534) and the orbit's shape;
sector 71, 700 days later, is the only other season, so several outer periods fit. This holds P2 fixed on a grid
(110-330 d, 4-d steps) and refits m3, e2, omega2, the outer phase (periastron started at BTJD 2534) and the inner period
and phase with timing/r1576_nbody.py's model, from the best solution's shape. Run from the repository root (four
processes):
  python3 reviews/duet-findings/timing/r1576_p2_scan.py > reviews/duet-findings/timing/r1576-p2-scan-output.txt
"""
import os, sys, concurrent.futures as cf
import numpy as np, pandas as pd
from scipy.optimize import least_squares
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r1576_nbody as N

BEST = np.array([2.4050891, 148.45949, 0.55754406, 2.4619746, 3.5696129, 4.5608277, -0.27385916])
TP = 2534.1


def one(P2):
    out = (np.inf, None)
    for w2 in (BEST[3], BEST[3] + np.pi):
        M2 = (2 * np.pi * (N.T0 - TP) / P2) % (2 * np.pi)
        p0 = np.r_[BEST[0], BEST[2], w2, M2, BEST[5], BEST[6]]
        f = lambda q: N.resid(np.r_[q[0], P2, q[1:]])
        try:
            r = least_squares(f, p0, bounds=([0.05, 0, -10, -10, BEST[5] - 0.01, -1.5], [8, 0.95, 10, 10, BEST[5] + 0.01, 7.5]),
                              x_scale='jac', diff_step=1e-6, max_nfev=30)
        except Exception:
            continue
        if 2 * r.cost < out[0]:
            out = (2 * r.cost, r.x)
    return P2, out


if __name__ == '__main__':
    grid = np.arange(110, 331, 4.0)
    with cf.ProcessPoolExecutor(4) as ex:
        R = list(ex.map(one, grid))
    rows = []
    for P2, (c2, q) in R:
        if q is None:
            continue
        rows.append(dict(P2_d=P2, chi2=c2, m3=q[0], e2=q[1], w2_deg=np.degrees(q[2]) % 360))
    D = pd.DataFrame(rows); D.to_csv('reviews/duet-findings/timing/r1576-p2-scan.csv', index=False, float_format='%.4g')
    print(f'{len(N.t)} eclipses; pair {N.M12} Msun; chi2 at fixed outer period (28 dof at the free best of 63.8):')
    print(D.round(2).to_string(index=False))
    ok = D[D.chi2 < D.chi2.min() + 25]
    print(f'\nwithin chi2 + 25 of the best ({D.chi2.min():.1f}): P2 ' + ', '.join(f'{p:.0f}' for p in ok.P2_d) + ' d')
