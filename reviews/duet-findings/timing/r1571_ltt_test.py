"""R1571 (TIC 459969365, 9.0066-d, 21 ppt): its eclipse times read as light travel to a third star, and why they
cannot be.

Data: timing/r1571-events.csv, one row per timed eclipse (primary and secondary, QLP and SPOC light curves of sectors
17-86, the best product per eclipse; the per-eclipse times of ruwe_all_sectors.run, the fit timing/etv_sweep_band20.py
averages by sector). A linear ephemeris with a free
secondary offset, plus an eccentric light-travel orbit (delay linear in A cos w and A sin w for fixed P3, e and
periastron), is fitted on a grid. The light-travel amplitude A fixes a12 sin i = c A and the mass function
f(m3) = (a12 sin i)^3 / P3^2 (au, yr, M_sun). The best curve is then refined as an empirical template and
carried forward to the next TESS sectors. Needs numpy, pandas, scipy, astropy. Run from the repository root; prints what is
kept in timing/r1571-ltt-test-output.txt.
"""
import numpy as np, pandas as pd

d = pd.read_csv('reviews/duet-findings/timing/r1571-events.csv')
t = d.btjd.values; s = np.hypot(d.err_min.values, 0.5) / 1440   # 0.5 min floor
E = d.cycle.values.astype(float); sec = (d.kind.values == 'sec').astype(float)
P0 = 9.00658
AU_LIGHT_D = 499.004784 / 86400


def kepE(M, e):
    x = M.copy()
    for _ in range(50):
        x = x - (x - e * np.sin(x) - M) / (1 - e * np.cos(x))
    return x


def solve(B):
    X = B / s[:, None]
    c = np.linalg.lstsq(X, t / s, rcond=None)[0]
    return float(np.sum((t / s - X @ c) ** 2)), c


base = np.column_stack([np.ones_like(t), E, sec])
c_lin, _ = solve(base)
print(f"{len(t)} eclipses ({int(sec.sum())} secondaries), BTJD {t.min():.0f}-{t.max():.0f}; linear ephemeris chi2 {c_lin:.0f}")
best = []
for P3 in np.geomspace(150, 3000, 160):
    rb = None
    for e in (0.0, 0.2, 0.4, 0.5, 0.6, 0.7, 0.8, 0.85):
        for tp in np.linspace(t.min(), t.min() + P3, 24, endpoint=False):
            Ea = kepE(2 * np.pi * (t - tp) / P3, e)
            nu = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(Ea / 2), np.sqrt(1 - e) * np.cos(Ea / 2))
            r = (1 - e * e) / (1 + e * np.cos(nu))
            c2, c = solve(np.column_stack([base, r * np.sin(nu), r * np.cos(nu) + e]))
            if rb is None or c2 < rb[0]:
                rb = (c2, P3, e, tp, np.hypot(c[3], c[4]))
    best.append(rb)
B = np.array(best); k = np.argmin(B[:, 0])
c2, P3, e, tp, A = B[k]
a = A / AU_LIGHT_D; fm = a ** 3 / (P3 / 365.25) ** 2
print(f"best light-travel orbit: P3 {P3:.0f} d, e {e:.2f}, periastron BTJD {tp:.0f}, A {A * 1440:.1f} min, chi2 {c2:.0f}")
print(f"  a12 sin i = {a:.2f} au, f(m3) = {fm:.0f} M_sun (a 9-d pair of ~2 M_sun allows f(m3) of order 1 at most)")
print("best chi2 against outer period:")
for P in (200, 300, 400, 450, 475, 500, 550, 700, 950, 1500, 2500):
    j = np.argmin(abs(B[:, 1] - P))
    print(f"  P3 {B[j, 1]:6.0f} d: chi2 {B[j, 0]:8.0f}, e {B[j, 2]:.2f}, A {B[j, 4] * 1440:5.1f} min, "
          f"f(m3) {(B[j, 4] / AU_LIGHT_D) ** 3 / (B[j, 1] / 365.25) ** 2:7.1f}")
ok = B[B[:, 0] < c2 + 0.1 * c2]
print(f"every orbit within 10% of the best chi2 has f(m3) >= "
      f"{np.min((ok[:, 4] / AU_LIGHT_D) ** 3 / (ok[:, 1] / 365.25) ** 2):.0f} M_sun")

# the eccentric curve as an empirical template (whatever its cause): refined, then carried forward
from scipy.optimize import least_squares


def model(q, tt, EE, ss):
    T0, P, dsec, P3_, e_, tp_, A_, w_ = q
    e_ = min(abs(e_), 0.95)
    Ea = kepE(2 * np.pi * (tt - tp_) / P3_, e_)
    nu = 2 * np.arctan2(np.sqrt(1 + e_) * np.sin(Ea / 2), np.sqrt(1 - e_) * np.cos(Ea / 2))
    r = (1 - e_ * e_) / (1 + e_ * np.cos(nu))
    return T0 + P * EE + dsec * ss + A_ * (r * np.sin(nu + w_) + e_ * np.sin(w_))


Ea = kepE(2 * np.pi * (t - tp) / P3, e)
nu = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(Ea / 2), np.sqrt(1 - e) * np.cos(Ea / 2))
r = (1 - e * e) / (1 + e * np.cos(nu))
_, c = solve(np.column_stack([base, r * np.sin(nu), r * np.cos(nu) + e]))
q0 = [c[0], c[1], c[2], P3, e, tp, np.hypot(c[3], c[4]), np.arctan2(c[4], c[3])]
f = least_squares(lambda q: (t - model(q, t, E, sec)) / s, q0, x_scale=[1e-3, 1e-6, 1e-3, 1, 0.01, 1, 1e-3, 0.05])
q = f.x; chi = float(np.sum(f.fun ** 2)); dof = len(t) - 8
cov = np.linalg.pinv(f.jac.T @ f.jac) * chi / dof; qe = np.sqrt(np.diag(cov))
res = (t - model(q, t, E, sec)) * 1440
print(f"\nrefined template: P_in {q[1]:.6f} d, P3 {q[3]:.1f} +- {qe[3]:.1f} d, e {min(abs(q[4]), .95):.3f}, periastron BTJD "
      f"{q[5]:.1f} +- {qe[5]:.1f}, A {q[6] * 1440:.1f} min; chi2 {chi:.0f} for {dof}, residual rms {res.std():.1f} min "
      f"(median timing error {d.err_min.median():.1f} min)")
TJD0 = 2457000.0
from astropy.time import Time
for n in range(0, 7):
    tpn = q[5] + n * q[3]
    print(f"  periastron {n}: BTJD {tpn:7.1f} +- {np.hypot(qe[5], n * qe[3]):4.1f} ({Time(tpn + TJD0, format='jd').decimalyear:.2f})"
          + ("  <- inside the timed span" if t.min() < tpn < t.max() else ""))
fut = np.arange(4300, 5000, 10.0)
En = np.round((fut - q[0]) / q[1]); oc = (model(q, fut, En, 0 * fut) - (q[0] + q[1] * En)) * 1440
print("template O-C (min, against the template's own linear ephemeris) through TESS sectors 117-132 (2027):")
for x, y in zip(fut[::5], oc[::5]):
    print(f"  BTJD {x:.0f} ({Time(x + TJD0, format='jd').decimalyear:.2f}): {y:+6.1f}")
