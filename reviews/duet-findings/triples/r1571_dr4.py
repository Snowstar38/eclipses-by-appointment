"""R1571 (TIC 459969365, Gaia DR3/DR4 1631633890791016064): Gaia DR4's outer orbit from its two-component epoch
velocities and its astrometric orbit, against the eclipse-timing three-body fit.

Velocities: triples/dr4-epoch-rv/R1571-components.csv, DR4's RvsEpochParametersDouble rows (22 transits, all valid;
BTJD = obs_time_rv - 1802.5). Gaia's 'primary' component is fitted as the tertiary on a Keplerian outer orbit;
its 'secondary' as one star of the 9.0066-d pair: the pair's centre of mass on the same outer orbit in antiphase
(K12), plus the star's own circular orbit at the eclipse period (phase free; ephemeris from
timing/r1571-events.csv's primaries), plus a free offset between the two components' zero points. A small inner
term is allowed in the tertiary's velocities (line blending). Outer P, e, omega, periastron, K3 and K12 are free.
A jitter added to both components brings reduced chi2 to 1; errors from the Jacobian, masses by Monte Carlo.
Astrometry: triples/dr4-batch3-orbits.csv (DR4 NssTwoBodyOrbit 'Orbital', t_periastron from J2017.5 = BTJD 936.875)
and triples/dr4-batch3-masses.csv. With i_out from the astrometric orbit, the velocities give the masses; with
those, DR4's photocentre semi-major axis gives the tertiary's share of the G light.
Needs numpy, pandas, scipy. Run from the repository root; prints what is kept in triples/r1571-dr4-output.txt."""
import numpy as np, pandas as pd
from scipy.optimize import least_squares, brentq

D = 'reviews/duet-findings/'
t = pd.read_csv(D + 'triples/dr4-epoch-rv/R1571-components.csv')
T = t.obs_time_rv.values - 1802.5
vp, ep = t.radial_velocity_primary.values, t.radial_velocity_primary_error.values
vs, es = t.radial_velocity_secondary.values, t.radial_velocity_secondary_error.values
ev = pd.read_csv(D + 'timing/r1571-events.csv'); pr = ev[ev.kind == 'pri']
Pin, T0 = np.polyfit(pr.cycle, pr.btjd, 1)
o = pd.read_csv(D + 'triples/dr4-batch3-orbits.csv').set_index('label').loc['R1571']
m = pd.read_csv(D + 'triples/dr4-batch3-masses.csv').set_index('label').loc['R1571']
REF = 936.875


def nu_of(t, P, e, tp):
    M = 2 * np.pi * (t - tp) / P; E = M.copy()
    for _ in range(80):
        E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    return 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))


def model(p):
    g, K3, K12, w, e, tp, P, Ks, phi, bl, dg = p
    f = np.cos(nu_of(T, P, e, tp) + w) + e * np.cos(w)
    inner = np.sin(2 * np.pi * (T - T0) / Pin + phi)
    return g + K3 * f + bl * inner, g + dg - K12 * f + Ks * inner


def res(p, jit=0.0):
    a, b = model(p)
    return np.r_[(vp - a) / np.hypot(ep, jit), (vs - b) / np.hypot(es, jit)]


lo = [-50, 0, -10, -10, 0, 2000, 440, 0, -10, -20, -20]; hi = [50, 80, 80, 10, 0.95, 2300, 510, 150, 10, 20, 20]
best = None
for w0 in np.radians(np.arange(0, 360, 30)):
    for ph0 in np.linspace(-3, 3, 7):
        r = least_squares(res, [-13, 30, 20, w0, 0.5, 2145, 472, 55, ph0, 0, 0], bounds=(lo, hi))
        if best is None or r.cost < best.cost: best = r
dof = 2 * len(T) - 11
print(f'R1571 DR4 epoch velocities: {len(T)} transits, BTJD {T.min():.0f} to {T.max():.0f}; '
      f'templates {t.template_teff_primary.iloc[0]:.0f} K (primary) and {t.template_teff_secondary.iloc[0]:.0f} K (secondary)')
print(f'  constant velocities: chi2 {np.sum(((vp - np.average(vp, weights=ep**-2)) / ep)**2):.0f} (primary) and '
      f'{np.sum(((vs - np.average(vs, weights=es**-2)) / es)**2):.0f} (secondary) for {len(T) - 1} each')
print(f'  full model: chi2 {2 * best.cost:.1f} for {dof} with the formal errors')
jit = brentq(lambda j: np.sum(res(best.x, j)**2) - dof, 0, 20)
r = least_squares(lambda p: res(p, jit), best.x, bounds=(lo, hi)); C = np.linalg.inv(r.jac.T @ r.jac); s = np.sqrt(np.diag(C))
print(f'  with {jit:.2f} km/s jitter on both components:')
lab = {'g': 'gamma (km/s)', 'K3': 'K3, tertiary (km/s)', 'K12': 'K12, pair centre of mass (km/s)', 'w': 'omega of the tertiary (deg)',
       'e': 'e_out', 'tp': 'outer periastron (BTJD)', 'P': 'P_out (d)', 'Ks': 'K of the pair star seen (km/s)',
       'phi': 'inner phase', 'bl': 'inner term in the tertiary (km/s)', 'dg': 'zero-point offset, secondary - primary (km/s)'}
for k, x, e_ in zip(lab, r.x, s):
    if k == 'w': x, e_ = np.degrees(x) % 360, np.degrees(e_)
    print(f'    {lab[k]:46s} {x:9.3f} +- {e_:.3f}')
g, K3, K12, w, e, tp, P, Ks, phi, bl, dg = r.x
print(f'  the pair star seen is receding fastest at inner phase {((np.pi / 2 - phi) / (2 * np.pi)) % 1:.3f} after primary eclipse, '
      f'so it is the star eclipsed at primary minimum')
X = np.random.default_rng(1).multivariate_normal(r.x, C, 40000)
q = X[:, 2] / X[:, 1]
print(f'  m3/M12 = K12/K3 = {np.median(q):.3f} +- {np.std(q):.3f}; m3/M123 = {np.median(q / (1 + q)):.3f} +- {np.std(q / (1 + q)):.3f}')

tpa = REF + o.t_periastron
k = np.round((tp - tpa) / o.period)
print(f'\nDR4 astrometric orbit ({o.solution_type}, significance {o.significance:.0f}): P {o.period:.2f} +- {o.period_error:.2f} d, '
      f'e {o.eccentricity:.3f} +- {o.eccentricity_error:.3f}, omega {o.arg_periastron:.1f} +- {o.arg_periastron_error:.1f} deg, '
      f'periastron BTJD {tpa:.1f} +- {o.t_periastron_error:.1f} (+ {k:.0f} x P = {tpa + k * o.period:.1f} +- {np.hypot(o.t_periastron_error, k * o.period_error):.1f}), '
      f'i {o.inclination:.2f} +- {o.inclination_error:.2f} deg, photocentre a {o.semi_major_axis:.3f} +- {o.semi_major_axis_error:.3f} mas at parallax {o.parallax:.3f} mas')
print(f'  velocities against astrometry: P {(P - o.period) / np.hypot(s[6], o.period_error):+.1f} sigma, e {(e - o.eccentricity) / np.hypot(s[4], o.eccentricity_error):+.1f}, '
      f'omega (tertiary vs photocentre) {((np.degrees(w) - o.arg_periastron + 180) % 360 - 180) / np.hypot(np.degrees(s[3]), o.arg_periastron_error):+.1f}, '
      f'periastron {(tp - tpa - k * o.period) / np.hypot(s[5], np.hypot(o.t_periastron_error, k * o.period_error)):+.1f}')
inc = np.radians(o.inclination + np.random.default_rng(2).normal(0, o.inclination_error, len(X)))
fm = 1.0361e-7 * (1 - X[:, 4]**2)**1.5 * (X[:, 1] + X[:, 2])**3 * X[:, 6]
Mt = fm / np.sin(inc)**3; m3 = Mt * X[:, 2] / (X[:, 1] + X[:, 2]); M12 = Mt - m3
a = (Mt * (X[:, 6] / 365.25)**2)**(1 / 3)
aph = (o.semi_major_axis + np.random.default_rng(3).normal(0, o.semi_major_axis_error, len(X))) / o.parallax
beta = aph / a + m3 / Mt
pc = lambda v: f'{np.median(v):.2f} +- {np.std(v):.2f}'
print(f'\nmasses at the astrometric inclination: M123 {pc(Mt)}, M12 {pc(M12)}, m3 {pc(m3)} Msun; a_out {pc(a)} au')
print(f'  DR4 photocentre {np.median(aph):.3f} au -> tertiary share of the G light {pc(beta)} with the photocentre on the tertiary\'s side, '
      f'or {pc(m3 / Mt - aph / a)} on the pair\'s side')
print(f'  DR4 NssMasses (isochrone mass of the luminous star, {m.combination_method}): m1 {m.m1:.2f} ({m.m1_lower:.2f}-{m.m1_upper:.2f}); '
      f'the tertiary is that star')
# the pair: total K of the inner orbit from M12 with i_in = 90 deg
Ktot = 2 * np.pi * (M12 * (Pin / 365.25)**2)**(1 / 3) * 1.495978707e8 / (Pin * 86400)
ms = M12 * (Ktot - Ks) / Ktot
print(f'  inner pair: K_total {pc(Ktot)} km/s for M12 at i = 90 deg; with the seen star at K {Ks:.1f} km/s, its mass {pc(ms)} and its companion\'s {pc(M12 - ms)} Msun '
      f'(a lower limit on the seen star\'s K if its lines blend with the companion\'s)')
Lm = lambda M: M**4
bl4 = Lm(m3) / (Lm(m3) + Lm(ms) + Lm(M12 - ms))
print(f'  main-sequence L ~ M^4 for these three masses puts the tertiary at {pc(bl4)} of the light: the tertiary\'s side, as Gaia\'s '
      f'brighter RVS component being the tertiary also says')
print(f'  pair centre of mass: light-travel semi-amplitude a12 sin i / c = {np.median(a * m3 / Mt * np.sin(inc)) * 499.005 / 60:.1f} min')
