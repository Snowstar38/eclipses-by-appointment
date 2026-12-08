"""TIC 236899970: is the gap between Gaia DR4's spectroscopic period (2014-2020) and the eclipse period (2019-2024)
a real change of period?

Run from the repository root: python3 reviews/duet-findings/yield/tic236899970_period_gap.py
(SciPy; writes tic236899970-period-gap-output.txt).

Inputs: Gaia DR4's 37 epoch velocities of the giant (tic236899970-dr4-epoch-rv.csv; DR4 source 2244570219794054144,
fetched by Fable 5.1; obs_time_rv is days from J2010.0, so BTJD = obs_time_rv - 1802.5) and the occultation times of
tic236899970-eclipse-times.csv. A circular orbit (DR4 e 0.003) is fitted to the velocities with the period free, then
held at the eclipse period; the period's error comes from the formal fit, the fit scaled by its reduced chi2, a
jackknife and added jitter. A quadratic ephemeris through the occultation times measures any steady period change
in 2019-2024."""
import csv, os, numpy as np
from scipy.optimize import least_squares
HERE = 'reviews/duet-findings/yield'; OUT = []
def P_(s): print(s, flush=True); OUT.append(s)
R = list(csv.DictReader(open(os.path.join(HERE, 'tic236899970-dr4-epoch-rv.csv'))))
t = np.array([float(r['obs_time_rv']) for r in R]) - 1802.5
v = np.array([float(r['radial_velocity']) for r in R]); e = np.array([float(r['radial_velocity_error']) for r in R])
TB, PE, ePE = 1807.99434, 42.79092, 0.00013          # occultation epoch and the ellc fit's period
def model(p, t): return p[0] + p[1]*np.sin(2*np.pi*(t - p[3])/p[2])
best = min((least_squares(lambda q: (v - model(q, t))/e, [v.mean(), 36, 42.78, T0]) for T0 in np.linspace(TB - 20, TB + 20, 41)),
           key=lambda s: s.cost)
p = best.x; chi = 2*best.cost; dof = len(t) - 4; cov = np.linalg.inv(best.jac.T @ best.jac)
P_(f'{len(t)} DR4 epochs, BTJD {t.min():.0f} to {t.max():.0f}; free period {p[2]:.5f} +- {np.sqrt(cov[2, 2]):.5f} d, K {abs(p[1]):.2f} km/s, '
   f'chi2 {chi:.1f} on {dof} (reduced {chi/dof:.2f}; residual rms {np.std(v - model(p, t)):.2f} km/s on median errors {np.median(e):.2f})')
Ps = []
for i in range(len(t)):
    k = np.arange(len(t)) != i; Ps.append(least_squares(lambda q: ((v - model(q, t))/e)[k], p).x[2])
Ps = np.array(Ps); jk = np.sqrt((len(t) - 1)/len(t)*np.sum((Ps - Ps.mean())**2))
gap = PE - p[2]
P_(f'eclipse period {PE} +- {ePE} (scaled by the occultation times\' scatter: see below); gap {gap:.5f} d = {gap/np.sqrt(cov[2, 2]):.1f} sigma formal, '
   f'{gap/np.sqrt(cov[2, 2]*chi/dof):.1f} scaled, {gap/jk:.1f} jackknife ({jk:.5f})')
s2 = least_squares(lambda q: (v - model([q[0], q[1], PE, q[2]], t))/e, [p[0], p[1], p[3]])
m = np.round((s2.x[2] - TB)/PE*2)/2
P_(f'period held at the eclipse value: chi2 +{2*s2.cost - chi:.1f} (+{(2*s2.cost - chi)/(chi/dof):.1f} scaled); conjunction {(s2.x[2] - TB) - m*PE:+.3f} d from the occultation ephemeris')
for jit in (0.3, 0.5, 1.0):
    ee = np.hypot(e, jit); f1 = least_squares(lambda q: (v - model(q, t))/ee, p); c1 = np.linalg.inv(f1.jac.T @ f1.jac)
    P_(f'  jitter {jit} km/s: period {f1.x[2]:.5f} +- {np.sqrt(c1[2, 2]):.5f} ({(PE - f1.x[2])/np.sqrt(c1[2, 2]):.1f} sigma), reduced chi2 {2*f1.cost/dof:.2f}')
P_(f'a Doppler cause (a third body) would need the systemic velocity to change by {gap/PE*299792.458:.1f} km/s between the two spans')
ec = [r for r in csv.DictReader(open(os.path.join(HERE, 'tic236899970-eclipse-times.csv'))) if r['kind'] == 'B']
tb = np.array([float(r['t_btjd']) for r in ec]); eb = np.array([float(r['err_d']) for r in ec]); E = np.round((tb - tb[0])/PE)
for deg in (1, 2):
    w = 1/eb**2; X = np.vstack([E**k for k in range(deg + 1)]).T; A = (X*w[:, None]).T @ X
    c = np.linalg.solve(A, (X*w[:, None]).T @ tb); r = tb - X @ c; ch = np.sum(r**2*w); dd = len(tb) - deg - 1
    ce = np.sqrt(np.diag(np.linalg.inv(A))*max(1, ch/dd))
    if deg == 1: P_(f'occultations (cycles {E.astype(int).tolist()}): linear period {c[1]:.5f} +- {ce[1]:.5f} (scatter-scaled), chi2 {ch:.1f} on {dd}')
    else: P_(f'  quadratic: dP/dE {2*c[2]:+.2e} +- {2*ce[2]:.2e} d per cycle, chi2 {ch:.1f} on {dd}; the gap spread over the {(tb.mean() - t.mean())/PE:.0f} cycles between the spans\' midpoints needs {gap/((tb.mean() - t.mean())/PE):+.2e}')
open(os.path.join(HERE, 'tic236899970-period-gap-output.txt'), 'w').write('\n'.join(OUT) + '\n')
