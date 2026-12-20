"""R692: formal errors of the three-body fit from the eclipse times and durations alone (Gaia DR4's priors off), started from
r692-nbody-best.json (r692_nbody.py's coplanar fit). Errors are from the Jacobian at the refitted minimum, unscaled
(chi2 4.3 for 18 data and 11 parameters), so they are a floor.
Run from the repository root:  python3 reviews/duet-findings/triples/r692_nbody_errors.py > reviews/duet-findings/triples/r692-nbody-errors-output.txt"""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, r692_nbody as N
from scipy.optimize import least_squares
p = json.load(open(N.D + 'r692-nbody-best.json'))['coplanar']
M = N.Model()
# covariance from times + durations alone (no DR4 priors on the outer orbit), K prior kept off too
def F(q): return M.F(list(q))[:18]
r = least_squares(F, p, bounds=(N.LO, N.HI), x_scale=N.XS, max_nfev=60)
J = r.jac; C = np.linalg.pinv(J.T @ J)
names = ['P1','a1','b1','Tc','i1','P2','a2','b2','T2','lm3','S']
print('times+durations only: chi2', round(float(np.sum(r.fun**2)),2))
for k in (4, 5, 8, 9, 10): print(names[k], round(r.x[k], 4), '+-', round(math.sqrt(C[k,k]), 4))
e2 = r.x[6]**2 + r.x[7]**2; print('e2', round(e2, 3), 'w2', round(math.degrees(math.atan2(r.x[7], r.x[6])) % 360, 1), 'm3', round(10**r.x[9], 3))
# the coplanar fit's inner orbit at J2017.5 (BTJD 936.875, DR4's reference epoch) against DR4's inner SB2 elements
# (e 0.177 +- 0.030, omega 146.5 +- 11.4 deg for the star whose velocity is K1; the eclipse convention here is that + 180)
e1, w1, i1, P1 = N.elements(M, p, 936.875)
print(f'coplanar fit at J2017.5: inner e {e1:.3f}, w {w1:.1f} deg (DR4 e 0.177 +- 0.030, w 146.5 + 180 = 326.5 +- 11.4 deg: {(w1 - 326.5)/11.4:+.1f} sigma)')
