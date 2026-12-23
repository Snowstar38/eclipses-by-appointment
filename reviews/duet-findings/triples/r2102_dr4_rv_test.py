"""R2102: the sealed prediction against Gaia DR4's epoch velocities.  r2102_gamma_prediction.py wrote the pair's
centre-of-mass velocity over DR4's span from the coplanar three-body solution (r2102-dr4-gamma-prediction.csv) before
the star's epoch velocities were looked at. The house fetched them (r2102-dr4-epoch-rv.csv: DR3 5510875531095835776, 14
valid epochs, BTJD = obs_time_rv - 1802.5). Fits, by weighted least squares with each epoch's error:
  constant      a systemic velocity alone
  prediction    the predicted curve plus a systemic velocity (no other free parameter)
  scaled        k times the predicted curve plus a systemic velocity (k 1 = the prediction's amplitude)
  shifted       the predicted curve moved in time by s days plus a systemic velocity (grid, s -180..180)
Gaia measures one velocity per epoch for this near-twin pair (rv_assumed_sb2 true), so the 13.34-d inner orbit largely
blends away; whatever is left of it is noise here. Printed: chi2 for each, k with its error, the best shift.
Run from the repository root:  python3 reviews/duet-findings/triples/r2102_dr4_rv_test.py > reviews/duet-findings/triples/r2102-dr4-rv-test-output.txt"""
import os, csv, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
rv = [r for r in csv.DictReader(open(os.path.join(HERE, 'r2102-dr4-epoch-rv.csv')))
      if r['rv_validity_flag'].lower() in ('true', '1') or r['rv_invalid_reason'] == '8']
t = np.array([float(r['obs_time_rv']) - 1802.5 for r in rv]); v = np.array([float(r['radial_velocity']) for r in rv])
e = np.array([float(r['radial_velocity_error']) for r in rv]); w = 1/e**2
P = np.array([[float(x) for x in r.values()] for r in csv.DictReader(open(os.path.join(HERE, 'r2102-dr4-gamma-prediction.csv')))])
curve = lambda tt: np.interp(tt, P[:, 0], P[:, 1])
def lsq(A):
    c = np.linalg.solve(A.T @ (A*w[:, None]), A.T @ (w*v)); r = v - A @ c
    return c, float(np.sum(w*r*r)), np.linalg.inv(A.T @ (A*w[:, None]))
one = np.ones_like(t); n = len(t)
c0, x0, _ = lsq(one[:, None])
c1, x1, _ = lsq(np.c_[one]); x1 = float(np.sum(w*(v - curve(t) - np.sum(w*(v - curve(t)))/w.sum())**2))
c2, x2, cv2 = lsq(np.c_[one, curve(t)])
print(f"R2102: {n} DR4 epoch velocities, BTJD {t.min():.0f}-{t.max():.0f}, median error {np.median(e):.2f} km/s")
print(f"  constant:   chi2 {x0:6.1f} for {n - 1} (systemic {c0[0]:+.2f} km/s)")
print(f"  prediction: chi2 {x1:6.1f} for {n - 1} (systemic {np.sum(w*(v - curve(t)))/w.sum():+.2f} km/s; nothing else free)")
print(f"  scaled:     chi2 {x2:6.1f} for {n - 2}, k {c2[1]:.2f} +- {math.sqrt(cv2[1, 1]):.2f}")
best = None
for s in np.arange(-180, 181, 2.0):
    cc = curve(t - s); g = np.sum(w*(v - cc))/w.sum(); x = float(np.sum(w*(v - cc - g)**2))
    if best is None or x < best[1]: best = (s, x)
print(f"  shifted:    best shift {best[0]:+.0f} d, chi2 {best[1]:.1f} (the 363.7-d curve repeats, so +-182 d is its opposite phase)")
print("  per epoch: BTJD, velocity, error, prediction + systemic, residual/error")
g = np.sum(w*(v - curve(t)))/w.sum()
for i in np.argsort(t):
    print(f"    {t[i]:8.1f} {v[i]:7.2f} {e[i]:5.2f} {curve(t[i]) + g:7.2f} {(v[i] - curve(t[i]) - g)/e[i]:+5.1f}")
