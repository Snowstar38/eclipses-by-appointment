"""R630: the eclipse times and Gaia DR4's epoch velocities fitted together for one circular light-travel orbit.

For each outer period P3 on a grid of 1,000-8,000 d the eclipse times are fitted as in timing/ruwe_wobble.py's
circ_fits (etv4-times.csv with sector 15 on TESS-SPOC, 45 s jitter: a line plus the delay amp sin 2 pi (t - tp)/P3),
and that orbit's systemic curve v = c d(delay)/dt, with nothing free, is put into DR4's 41 valid epoch velocities
(triples/dr4-epoch-rv/R630.csv) with the 9.19855-d inner orbit refitted (K, e, w, periastron) and a constant
(triples/dr4_epoch_rv_gamma.py's fit, the jitter that brings the constant-gamma fit to chi2/dof = 1: 2.57 km/s).
Printed: timing chi2, velocity chi2 and their sum per period, the joint best and its delta-chi2 < 4 range, and the
orbit's semi-amplitude, a12 sin i and mass function there; then the quadratic ephemeris (a steady period change) read
as light travel, a constant acceleration, against the velocities' straight-line slope. Needs numpy, scipy. Run from the repository root;
prints what is kept in triples/r630-rv-timing-joint-output.txt.
"""
import os, sys
import numpy as np

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'timing')); sys.path.insert(0, HERE)
from ruwe_wobble import circ_fits
from dr4_epoch_rv_gamma import load, fit, C_KMS

P_IN, JIT_RV = 9.19855, 2.57
t, v, s0 = load('R630'); s = np.hypot(s0, JIT_RV); one = np.ones((len(t), 1))
c_const, p0 = fit(t, v, s, P_IN, one)
grid = np.geomspace(1000, 8000, 90)
fits, _ = circ_fits('R630', window=1e9, grid=grid)
rows = []
for P3, chi_t, amp, tp in fits:
    K3 = 2 * np.pi * amp / (P3 * 86400) * C_KMS
    g = K3 * np.cos(2 * np.pi * (t - tp) / P3)
    chi_v = fit(t, v, s, P_IN, one, fixed=g, start=p0)[0]
    rows.append((P3, chi_t, chi_v, chi_t + chi_v, amp, K3))
R = np.array(rows)
kt, kv, kj = np.argmin(R[:, 1]), np.argmin(R[:, 2]), np.argmin(R[:, 3])
print(f"Velocities alone, constant gamma: chi2 {c_const:.1f} for {len(t) - 5} dof (jitter {JIT_RV} km/s)")
print(" P3_d  timing_chi2  rv_chi2  joint_chi2  amp_s  K3_kms")
for r in R[::5]:
    print(f"{r[0]:6.0f} {r[1]:10.1f} {r[2]:9.1f} {r[3]:10.1f} {r[4]:6.0f} {r[5]:6.2f}")
for lab, k, col in (('timing alone', kt, 1), ('velocities on the timing orbits', kv, 2), ('joint', kj, 3)):
    ok = R[R[:, col] < R[k, col] + 4, 0]
    print(f"{lab}: best P3 {R[k, 0]:.0f} d (chi2 {R[k, col]:.1f}); delta chi2 < 4: {ok.min():.0f}-{ok.max():.0f} d")
P3, amp = R[kj, 0], R[kj, 4]
a12 = amp / 499.005; fm = a12 ** 3 / (P3 / 365.25) ** 2
print(f"joint best: P3 {P3:.0f} d ({P3 / 365.25:.2f} yr), delay semi-amplitude {amp:.0f} s, a12 sin i {a12:.2f} au, "
      f"f(m3) {fm:.3f} M_sun, K3 {R[kj, 5]:.1f} km/s; timing chi2 {R[kj, 1]:.1f} (best {R[kt, 1]:.1f}), velocity chi2 "
      f"{R[kj, 2]:.1f} (constant gamma {c_const:.1f})")
lo, hi = 0.0, 5.0
for _ in range(60):
    m = (lo + hi) / 2
    lo, hi = (m, hi) if m ** 3 / (1.06 * 1.6 + m) ** 2 < fm else (lo, m)
print(f"minimum tertiary mass (sin i = 1; pair 1.6 x the 1.06 M_sun primary, as timing/etv_orbits.py): {m:.2f} M_sun")

# The quadratic alternative (a steady period change) read as light travel is a constant line-of-sight acceleration,
# so a straight-line systemic velocity; set against the velocities' own slope.
import csv
HERE_T = os.path.join(HERE, '..', 'timing')
rows_t = [r for r in csv.DictReader(open(os.path.join(HERE_T, 'etv4-times.csv'))) if r['rid'] == 'R630']
sp = [r for r in csv.DictReader(open(os.path.join(HERE_T, 's1415-tspoc-times.csv')))
      if r['flag'] == 'ok' and r['sector'] == '15' and r['tic'] == rows_t[0]['tic']]
for r in rows_t:
    if r['sector'] == '15':
        m_ = [x for x in sp if abs(float(x['t_mid_listed']) - float(r['t_mid_btjd'])) < 0.01][0]
        r['t_mid_btjd'], r['err_s'] = m_['t_mid_tspoc'], m_['err_s']
tq = np.array([float(r['t_mid_btjd']) for r in rows_t]); Eq = np.array([float(r['cycle']) for r in rows_t])
sq = np.hypot(np.array([float(r['err_s']) for r in rows_t]), 45.0) / 86400
X = np.column_stack([np.ones_like(tq), Eq, Eq ** 2]) / sq[:, None]
cq = np.linalg.lstsq(X, tq / sq, rcond=None)[0]; covq = np.linalg.inv(X.T @ X)
P_lin = cq[1]
acc = C_KMS * 2 * cq[2] / P_lin ** 2 * 365.25      # km/s per yr: delay (d) = c2 (t/P)^2, so delay'' = 2 c2 / P^2 per day
acc_e = acc * np.sqrt(covq[2, 2]) / abs(cq[2])
ty = (t - t.mean()) / 365.25
B = np.column_stack([one, ty])
c1, p1 = fit(t, v, s, P_IN, B, start=p0)
from dr4_epoch_rv_gamma import inner
Xb = B / s[:, None]; sl = np.linalg.lstsq(Xb, (v - inner(p1, t, P_IN)) / s, rcond=None)[0][1]
sle = np.sqrt(np.linalg.inv(Xb.T @ Xb)[1, 1])
c_q = fit(t, v, s, P_IN, one, fixed=acc * ty, start=p0)[0]
print(f"quadratic ephemeris (45 s jitter) as light travel: acceleration {acc:+.2f} +- {acc_e:.2f} km/s per yr; the "
      f"velocities' slope {sl:+.2f} +- {sle:.2f} km/s per yr; that line put in with nothing free: chi2 {c_q:.1f} "
      f"(constant {c_const:.1f})")
