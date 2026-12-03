"""A119 (TIC 280129511, Gaia 545570900834203776): the systemic velocity of the eclipsing twins, epoch by epoch from
Gaia DR4's double-lined component velocities, against DR4's 596-d astrometric orbit.

Input: triples/dr4-epoch-rv/A119-components.csv (the DR4 RvsEpochParametersDouble rows, columns kept: time, both
component velocities and errors, is_reordered, the single-template velocity; BTJD = obs_time_rv - 1802.5).
1. The delivered component order is not reliable. The difference v1 - v2 carries no systemic velocity, so
   |v1 - v2| = (K1 + K2) |sin 2 pi (t - T) / P| fixes the inner period, phase and K1 + K2; each epoch's components are
   then assigned by the sign of sin.
2. Each epoch's systemic velocity is the weighted mean of v_a - K_a s and v_b + K_b s, with K_a / K_b from DR4's SB2
   (82.93 / 80.47); its error adds half the rms of the two estimates' difference in quadrature.
3. The systemic velocities are fitted on DR4's astrometric outer orbit (P, e, omega, periastron fixed) and on DR4's own
   SB1 outer orbit with K and gamma free, and with a free Keplerian.
4. m3 from the mass function with the pair's masses (1.41 + 1.46 Msun from the SB2, edge-on) and sin i_out from astrometry.
Needs numpy, pandas, scipy. Run from the repository root:
  python3 reviews/duet-findings/triples/a119_gamma.py > reviews/duet-findings/triples/a119-gamma-output.txt"""
import numpy as np, pandas as pd
from scipy.optimize import least_squares
D = 'reviews/duet-findings/'
REF = 936.875
a = pd.read_csv(D + 'triples/dr4-epoch-rv/A119-components.csv')
t = a.obs_time_rv.values - 1802.5
v1, e1 = a.radial_velocity_primary.values, a.radial_velocity_primary_error.values
v2, e2 = a.radial_velocity_secondary.values, a.radial_velocity_secondary_error.values
AST = dict(P=596.017, e=0.3495, w=145.429, tp=-176.130, i=102.925)      # DR4 Orbital (a119_dr4.py)
RVO = dict(P=602.45, e=0.4737, w=149.624, tp=-174.870)                   # DR4 SB2+SB1 outer orbit


def kep(t, P, e, tp):
    M = 2 * np.pi * (t - tp) / P; E = M.copy()
    for _ in range(80):
        E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    return E, 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))


def vel(t, P, e, w, tp):
    E, nu = kep(t, P, e, tp); return np.cos(nu + w) + e * np.cos(w)


d, ed = v1 - v2, np.hypot(e1, e2)
best = None
for P in np.linspace(6.3480, 6.3496, 401):
    for T in np.linspace(0, P, 200, endpoint=False):
        c = np.sum(((np.abs(d) - 163.6 * np.abs(np.sin(2 * np.pi * (t - T) / P))) / ed) ** 2)
        if best is None or c < best[0]:
            best = (c, P, T)
r = least_squares(lambda p: (np.abs(d) - p[2] * np.abs(np.sin(2 * np.pi * (t - p[1]) / p[0]))) / ed, [best[1], best[2], 163.6])
P, T, KK = r.x
s = np.sin(2 * np.pi * (t - T) / P); sw = d * s < 0
print(f'Inner orbit from |v1 - v2| ({len(t)} epochs, BTJD {t.min():.0f}-{t.max():.0f}): P {P:.6f} d (DR4 SB2 6.348827), K1 + K2 {KK:.1f} km/s, '
      f'chi2 {np.sum(r.fun ** 2):.1f} for {len(t) - 3}; components swapped against the delivered order at {sw.sum()} epochs')
va, ea = np.where(sw, v2, v1), np.where(sw, e2, e1); vb, eb = np.where(sw, v1, v2), np.where(sw, e1, e2)
Ka, Kb = KK * 82.93 / 163.40, KK * 80.47 / 163.40
ga, gb = va - Ka * s, vb + Kb * s
wa, wb = ea ** -2, eb ** -2
g = (ga * wa + gb * wb) / (wa + wb); eg = np.hypot((wa + wb) ** -0.5, np.std(ga - gb) / 2)
print(f'Systemic velocity per epoch: rms {g.std():.2f} km/s, error {np.median(eg):.2f} (the two components\' estimates differ by {np.std(ga - gb):.2f} rms)')
W = 1 / eg; chi0 = np.sum(((g - np.average(g, weights=W ** 2)) / eg) ** 2)
print(f'  constant: chi2 {chi0:.1f} for {len(t) - 1}')
for lab, o in [('DR4 astrometric orbit', AST), ('DR4 SB1 outer orbit', RVO)]:
    A = np.vstack([np.ones_like(t), vel(t, o['P'], o['e'], np.radians(o['w']), REF + o['tp'])]).T
    c, *_ = np.linalg.lstsq(A * W[:, None], g * W, rcond=None); ch = np.sum(((g - A @ c) / eg) ** 2)
    sK = np.sqrt(np.linalg.inv((A * W[:, None]).T @ (A * W[:, None]))[1, 1] * max(1, ch / (len(t) - 2)))
    print(f'  {lab} (P {o["P"]:.1f} d, e {o["e"]:.3f}), K and gamma free: K {c[1]:+.2f} +- {sK:.2f} km/s, gamma {c[0]:.2f}, chi2 {ch:.1f} for {len(t) - 2}')
    if lab.startswith('DR4 astro'):
        Kast, sKast = c[1], sK
bf = None
for P0 in (450, 600, 750):
    for tp in np.linspace(0, P0, 6, endpoint=False):
        rr = least_squares(lambda p: (g - (p[5] + p[4] * vel(t, *p[:4]))) / eg, [P0, 0.35, 2.5, tp, 10, 0],
                           bounds=([300, 0, -10, -3000, -50, -50], [1500, 0.9, 20, 3000, 50, 50]))
        if bf is None or rr.cost < bf.cost:
            bf = rr
x = bf.x
print(f'  free Keplerian: P {x[0]:.1f} d, e {x[1]:.2f}, omega {np.degrees(x[2]) % 360:.0f} deg, K {x[4]:.2f} km/s, chi2 {2 * bf.cost:.1f} for {len(t) - 6}; '
      f'periastron {((x[3] - (REF + AST["tp"]) + x[0] / 2) % x[0]) - x[0] / 2:+.1f} d from the astrometric one')
si = np.sin(np.radians(AST['i']))
rng = np.random.default_rng(2); Ks = rng.normal(Kast, sKast, 100000)
a12 = Ks * AST['P'] * 86400 * np.sqrt(1 - AST['e'] ** 2) / (2 * np.pi) / 1.495978707e8
fm = a12 ** 3 / (AST['P'] / 365.25) ** 2
m12 = 1.41 + 1.46; m3 = np.full_like(Ks, 0.8)
for _ in range(200):
    m3 = (fm / si ** 3 * (m12 + m3) ** 2) ** (1 / 3)
print(f'  on the astrometric orbit: a12 sin i {np.median(a12):.3f} au, f(m3) {np.median(fm):.4f} Msun, m3 {np.median(m3):.2f} '
      f'(+{np.percentile(m3, 84) - np.median(m3):.2f} / -{np.median(m3) - np.percentile(m3, 16):.2f}) Msun beside the 2.87 Msun pair')
print(f'  light-travel semi-amplitude of that orbit: {np.median(a12) * 499.0:.0f} s')
