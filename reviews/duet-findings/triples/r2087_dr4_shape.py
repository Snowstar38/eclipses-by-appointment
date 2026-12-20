"""R2087: do Gaia DR4's own outer-orbit elements fit its eclipse times, and what amplitude do the times want for them?
Times: errata's 95 per-event primaries (QLP sectors 2-96, each event's baseline from its own flanks; house, December 20),
triples/r2087-dr4/ecltimes.csv. DR4 OrbitalPoorlyConstrained on 4643689232795528064 (house pull, December 20): P 3195.9 +-
1069.2 d, T_p 861.33 +- 70.43 d after J2017.5, e 0.4245 +- 0.0216, omega 45.42 +- 18.08 deg, i 89.00 deg, photocentre
3.496 +- 2.205 mas at parallax 2.4616 mas (1.420 au), significance 1.59. The delay of the photocentre orbit's shape is
fitted with a free signed amplitude (astrometry leaves omega ambiguous by 180 deg), a linear ephemeris, and DR4's P, T_p,
e, omega held to their errors as priors; then with the shape free (no priors). The amplitude in units of the photocentre's
own, s = a12 / a_phot = B / (B - beta) for a tertiary of mass fraction B and G-light fraction beta (1 for a dark one).
Needs numpy, scipy. Run from the repository root:
  python3 reviews/duet-findings/triples/r2087_dr4_shape.py > reviews/duet-findings/triples/r2087-dr4-shape-output.txt"""
import csv, numpy as np
from scipy.optimize import least_squares
R = list(csv.DictReader(open('reviews/duet-findings/triples/r2087-dr4/ecltimes.csv')))
t = np.array([float(r['t_mid_btjd']) for r in R]); e = np.array([float(r['err_min']) for r in R]); n = np.array([float(r['cycle']) for r in R])
sec = np.array([int(r['sector']) for r in R])
G = dict(P=3195.948929, eP=1069.2252, Tp=861.3266495 + 936.875, eTp=70.42945, e=0.4245195, ee=0.0215602, w=np.radians(45.41743), ew=np.radians(18.077854))
A0 = 3.496422 / 2.461609 * 499.004784 / 60 * np.sin(np.radians(89.0048))   # photocentre light-travel scale, min
y = (t - t[0]) * 1440


def shape(tt, P, Tp, ec, w):
    M = 2 * np.pi * (tt - Tp) / P; E = M.copy()
    for _ in range(60): E = E - (E - ec * np.sin(E) - M) / (1 - ec * np.cos(E))
    nu = 2 * np.arctan2(np.sqrt(1 + ec) * np.sin(E / 2), np.sqrt(1 - ec) * np.cos(E / 2))
    return (1 - ec * ec) / (1 + ec * np.cos(nu)) * np.sin(nu + w)


def res(p, prior=True):
    c0, c1, s, P, Tp, ec, w = p; ec = min(abs(ec), 0.95)
    r = (y - c0 - c1 * n - s * A0 * shape(t, P, Tp, ec, w)) / e
    if prior: r = np.r_[r, (P - G['P']) / G['eP'], (Tp - G['Tp']) / G['eTp'], (ec - G['e']) / G['ee'], (w - G['w']) / G['ew']]
    return r


c = np.polyfit(n, y, 1, w=1 / e); print(f'95 times, photocentre light-travel scale {A0:.2f} min; line only: chi2 {np.sum(((y - np.polyval(c, n)) / e) ** 2):.1f} for 93')
for label, prior in (('DR4 elements as priors', True), ('shape free', False)):
    best = None
    for s0 in (-4, -2, -1, 1, 2, 4):
        for P0 in ((G['P'],) if prior else (2500, 3200, 4000, 5000, 7000)):
            p0 = [c[1], c[0], s0, P0, G['Tp'], G['e'], G['w']]
            f = least_squares(res, p0, args=(prior,), max_nfev=4000)
            if best is None or f.cost < best.cost: best = f
    p = best.x; chi = np.sum(res(p, False) ** 2); J = best.jac; cov = np.linalg.pinv(J.T @ J) * max(1, chi / (len(y) - 7)); er = np.sqrt(np.diag(cov))
    print(f'{label}: chi2 times {chi:.1f} for {len(y) - 7}; s {p[2]:+.2f} +- {er[2]:.2f} (a12 sin i {abs(p[2]) * A0 * 60 / 499.004784:.2f} au); '
          f'P {p[3]:.0f} +- {er[3]:.0f} d, T_p {p[4]:.0f}, e {min(abs(p[5]), 0.95):.3f}, omega {np.degrees(p[6]) % 360:.0f} deg')
    rr = res(p, False) * e
    print('   sector means (min): ' + '; '.join(f's{k} {np.average(rr[sec == k], weights=1 / e[sec == k] ** 2):+.1f}' for k in sorted(set(sec))))
print('dark tertiary: s = 1 at the photocentre; DR4 amplitude error 63%, so s = 1 at a_phot 1.3 sigma higher is within reach')
for B, beta, lab in ((0.53, 0.0, 'dark 1.66 Msun'), (0.53, 0.27, 'two 0.83 Msun K dwarfs (27% of G light)')):
    print(f'  {lab}: s = {B / (B - beta):.2f}')
