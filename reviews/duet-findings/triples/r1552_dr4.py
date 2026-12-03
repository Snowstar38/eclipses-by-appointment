"""R1552 (TIC 270575126, 4.997 d; Gaia 4795210078361151232): Gaia DR4's outer orbit against the eclipse times.

DR4 fits an AstroSpectroSB1 to R1552 (triples/dr4-batch3-orbits.csv; t_periastron from J2017.5 = BTJD 936.875) with
masses in triples/dr4-batch3-masses.csv. Times: the sector means of timing/etv-sweep-band10-sectors.csv (8 primary,
8 secondary). The light-travel delay A (1 - e cos E) sin(nu + omega) is fitted with a linear trend and a secondary
offset; A > 0 means the eclipsing pair is the star whose velocities Gaia measured, A < 0 its companion.
Fits: (1) DR4's elements fixed, A free; (2) DR4's elements as Gaussian priors with their errors, A free;
(3) a joint fit of the times and DR4's epoch velocities (triples/dr4-epoch-rv/R1552.csv, valid rows,
BTJD = obs_time_rv - 1802.5) with P, e, omega, periastron shared, K1, gamma and A free, errors on the velocities
with the jitter that brings their fit to reduced chi2 1. Needs numpy, pandas, scipy. Run from the repository root;
prints what is kept in triples/r1552-dr4-output.txt."""
import numpy as np, pandas as pd
from scipy.optimize import least_squares, brentq

D = 'reviews/duet-findings/'
a = pd.read_csv(D + 'timing/etv-sweep-band10-sectors.csv'); a = a[a.review_id == 'R1552']
t, oc, s, sec = a.btjd.values, a.oc_min.values, a.err_min.values, (a.kind == 'sec').values.astype(float)
o = pd.read_csv(D + 'triples/dr4-batch3-orbits.csv'); o = o[(o.label == 'R1552') & (o.solution_type == 'AstroSpectroSB1')].iloc[0]
m = pd.read_csv(D + 'triples/dr4-batch3-masses.csv').set_index('label').loc['R1552']
v = pd.read_csv(D + 'triples/dr4-epoch-rv/R1552.csv'); v = v[v.rv_validity_flag == True]
T, vr, ev = v.obs_time_rv.values - 1802.5, v.radial_velocity.values, v.radial_velocity_error.values
REF = 936.875; AU_MIN = 499.004784 / 60
P0, e0, w0, tp0, K0 = o.period, o.eccentricity, np.radians(o.arg_periastron), REF + o.t_periastron, o.semi_amplitude_primary
pri = np.array([P0, e0, w0, tp0]); sig = np.array([o.period_error, o.eccentricity_error, np.radians(o.arg_periastron_error), o.t_periastron_error])


def nu_E(t, P, e, tp):
    M = 2 * np.pi * (t - tp) / P; E = M.copy()
    for _ in range(80):
        E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    return 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2)), E


def shape(t, P, e, w, tp):
    nu, E = nu_E(t, P, e, tp); return (1 - e * np.cos(E)) * np.sin(nu + w)


def lin(q):
    A = np.vstack([np.ones_like(t), t - 2500, sec, shape(t, *q)]).T / s[:, None]
    c, *_ = np.linalg.lstsq(A, oc / s, rcond=None); return oc / s - A @ c, c, A


a1 = K0 * P0 * 86400 * np.sqrt(1 - e0**2) / (2 * np.pi) / 1.495978707e8
print(f'R1552 DR4 {o.solution_type}: P {P0:.0f} +- {o.period_error:.0f} d, e {e0:.3f} +- {o.eccentricity_error:.3f}, omega {o.arg_periastron:.1f} +- {o.arg_periastron_error:.1f} deg, '
      f'periastron BTJD {tp0:.1f} +- {o.t_periastron_error:.1f}, i {o.inclination:.1f} deg, K1 {K0:.2f} km/s (a1 sin i {a1:.2f} au, {a1 * AU_MIN:.1f} min); '
      f'masses m1 {m.m1:.2f}, m2 {m.m2:.2f} Msun, flux ratio {m.fluxratio:.2f}')
A0 = np.vstack([np.ones_like(t), t - 2500, sec]).T / s[:, None]; c0, *_ = np.linalg.lstsq(A0, oc / s, rcond=None)
print(f'  {len(t)} sector-mean times over {(t.max() - t.min()) / 365.25:.1f} yr; line + secondary offset chi2 {np.sum((oc / s - A0 @ c0)**2):.1f} for {len(t) - 3}')
r_, c, _ = lin(pri)
print(f'(1) DR4 elements fixed, amplitude free: chi2 {np.sum(r_**2):.1f} for {len(t) - 4}, amplitude {c[3]:+.1f} min')


def res2(q):
    return np.r_[lin(q)[0], (q - pri) / sig]


b = min((least_squares(res2, [P, e0, w0, tp0]) for P in np.arange(2000, 3700, 100)), key=lambda r: r.cost)
q = b.x; se = np.sqrt(np.diag(np.linalg.pinv(b.jac.T @ b.jac))); rr, c, A = lin(q)
ea = np.sqrt(np.linalg.inv(A.T @ A)[3, 3] * max(1, np.sum(rr**2) / (len(t) - 4)))
print(f'(2) DR4 elements as priors: times chi2 {np.sum(rr**2):.1f} for {len(t) - 4} (priors {2 * b.cost - np.sum(rr**2):.1f}); P {q[0]:.0f} +- {se[0]:.0f} d '
      f'({(q[0] - P0) / o.period_error:+.1f} sigma), e {q[1]:.3f}, omega {np.degrees(q[2]):.1f}, periastron BTJD {q[3]:.1f}; amplitude {c[3]:+.2f} +- {ea:.2f} min')
print('    residuals (min): ' + ' '.join(f'{x:+.1f}' for x in rr * s))
for P in (2264, 2514, 2764, 3000, 3250, 3500):
    print(f'    P fixed at {P} d (other elements at DR4): times chi2 {np.sum(lin([P, e0, w0, tp0])[0]**2):.1f}')


def rvmodel(q, K, g):
    nu, _ = nu_E(T, q[0], q[1], q[3]); return g + K * (np.cos(nu + q[2]) + q[1] * np.cos(q[2]))


def rres(p, jit):
    q, K, g = p[:4], p[4], p[5]
    return np.r_[lin(q)[0], (vr - rvmodel(q, K, g)) / np.hypot(ev, jit)]


jit = 0.0
for _ in range(4):
    b3 = min((least_squares(rres, [P, e0, w0, tp0, K0, o.center_of_mass_velocity], args=(jit,)) for P in np.arange(2000, 3700, 100)), key=lambda r: r.cost)
    rv_r = (vr - rvmodel(b3.x[:4], *b3.x[4:])) / ev
    jit = brentq(lambda j: np.sum((rv_r * ev / np.hypot(ev, j))**2) - (len(T) - 2), 0, 30) if np.sum(rv_r**2) > len(T) - 2 else 0.0
p = b3.x; C = np.linalg.pinv(b3.jac.T @ b3.jac); sp = np.sqrt(np.diag(C)); rr, c, A = lin(p[:4])
ea = np.sqrt(np.linalg.inv(A.T @ A)[3, 3] * max(1, np.sum(rr**2) / (len(t) - 4)))
nv = np.sum(((vr - rvmodel(p[:4], *p[4:])) / np.hypot(ev, jit))**2)
print(f'(3) times + {len(T)} DR4 epoch velocities (jitter {jit:.2f} km/s), no priors: times chi2 {np.sum(rr**2):.1f}, velocities {nv:.1f}; '
      f'P {p[0]:.0f} +- {sp[0]:.0f} d, e {p[1]:.3f} +- {sp[1]:.3f}, omega {np.degrees(p[2]):.1f} +- {np.degrees(sp[2]):.1f}, periastron BTJD {p[3]:.1f} +- {sp[3]:.1f}, '
      f'K1 {p[4]:.2f} +- {sp[4]:.2f} km/s, gamma {p[5]:.2f}; amplitude {c[3]:+.2f} +- {ea:.2f} min')
P, e, K = p[0], p[1], p[4]
a1 = K * P * 86400 * np.sqrt(1 - e**2) / (2 * np.pi) / 1.495978707e8; a12 = -c[3] / AU_MIN
ratio = a12 / a1
print(f'    the eclipsing pair moves opposite the RVS star: a12 sin i {a12:.2f} au against a1 sin i {a1:.2f} au, so m1/M12 = {ratio:.2f} +- {ratio * np.hypot(ea / c[3], sp[4] / K):.2f}')
inc = np.radians(o.inclination); at = (a1 + a12) / np.sin(inc); Mt = at**3 / (P / 365.25)**2
print(f'    at DR4 i {o.inclination:.1f} deg: a_out {at:.2f} au, M123 {Mt:.2f} Msun, RVS star {Mt * ratio / (1 + ratio):.2f}, eclipsing pair {Mt / (1 + ratio):.2f} '
      f'(DR4 NssMasses at its own period: m1 {m.m1:.2f}, m2 {m.m2:.2f})')
print(f'    with DR4\'s isochrone m1 {m.m1:.2f}: pair {m.m1 / ratio:.2f} Msun')
