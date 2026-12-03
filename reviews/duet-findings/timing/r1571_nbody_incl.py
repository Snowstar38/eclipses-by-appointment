"""R1571: chi-square of the three-body fit (timing/r1571_nbody.py, pair 2.0 Msun) against the outer orbit's inclination
to the line of sight, every other element refitted from the best fit at each step (the inner orbit at i = 90 deg,
both nodes at 0, so |i_out - 90| is the mutual inclination).
Needs numpy, pandas, scipy, rebound. Run from the repository root (about 30 min, one process per inclination):
  python3 reviews/duet-findings/timing/r1571_nbody_incl.py > reviews/duet-findings/timing/r1571-nbody-incl-output.txt"""
import sys, numpy as np, concurrent.futures as cf
from scipy.optimize import least_squares
sys.argv = [sys.argv[0], '2.0']
sys.path.insert(0, 'reviews/duet-findings/timing'); import r1571_nbody as N

BEST = np.array([0.81379755, 474.1366, 0.55141199, 0.2260164, -5.8812067, -0.0018350068, 0.0041609275, 9.0066175, 4.2656527, 99.942874])
LB = [0.05, 460, 0.0, -10, -10, -0.2, -0.2, 9.0065, -1.0]; UB = [6, 490, 0.9, 10, 10, 0.2, 0.2, 9.0067, 7.5]


def at(i):
    def r(q): return N.resid(np.r_[q, i])
    rr = least_squares(r, BEST[:9], bounds=(LB, UB), x_scale='jac', diff_step=1e-6, max_nfev=200)
    return i, 2 * rr.cost, rr.x


if __name__ == '__main__':
    grid = [90.0, 95.0, 100.0, 105.0, 110.0, 120.0, 135.0]
    with cf.ProcessPoolExecutor(4) as ex:
        out = list(ex.map(at, grid))
    print(f'{len(N.t)} eclipses; pair 2.0 Msun; errors with a 1.0-min floor; 168 dof at the free fit')
    print('i_out  mutual  chi2     m3     e2     e_in')
    for i, c2, q in out:
        print(f'{i:5.0f}  {abs(i - 90):5.0f}  {c2:7.1f}  {q[0]:.2f}  {q[2]:.3f}  {np.hypot(q[5], q[6]):.4f}')
