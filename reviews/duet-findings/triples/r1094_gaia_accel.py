"""R1094 (TIC 220481009): Gaia DR3's acceleration solution against the third star its eclipse times need.

Gaia DR3 fits R1094 with an Acceleration7 solution (reviews/2026-12-01-opus-dr3-rv-census/dr3-nss_acceleration_astro.csv):
a photocentre acceleration over the 34-month DR3 span, which Gaia uses for orbits longer than that span. The eclipse
times (compact_triple_etv.py) swing by 141 min, too fast for light travel, and a coplanar third body's dynamical delay
of semi-amplitude (3 / 8 pi) (m3 / M123) (P1^2 / P2) (1 - e2^2)^(-3/2) gives m3 / M123 for each outer period P2.
For each P2 the third star's mass follows (inner pair 2.0 Msun, two solar-type stars), then the outer orbit
(Kepler), the inner pair's orbit about the triple's centre of mass a12 = a (m3 / M123), its largest acceleration
4 pi^2 a12 / P2^2 (circular), and the photocentre acceleration if the third star is dark or gives 10% of the light
(photocentre a12 (1 - beta / (m3 / M123))), against Gaia's 0.64 au/yr^2 (1.34 mas/yr^2 at a parallax of 2.10 mas), which
is the projection on the sky at one epoch and so a lower bound on the largest acceleration. The light-travel
semi-amplitude a12 / c is printed too. Needs numpy, pandas. Run from the repository root; prints to
triples/r1094-gaia-accel-output.txt."""
import numpy as np, pandas as pd

OUT = 'reviews/duet-findings/triples/'
A = pd.read_csv('reviews/2026-12-01-opus-dr3-rv-census/dr3-nss_acceleration_astro.csv')
r = A[A.review_id == 'R1094'].iloc[0]
g = np.hypot(r.accel_ra, r.accel_dec); eg = np.hypot(r.accel_ra * r.accel_ra_error, r.accel_dec * r.accel_dec_error) / g
g_au = g / r.parallax
L = [f"R1094 Gaia DR3 {r.nss_solution_type}: acceleration ({r.accel_ra:+.3f} ± {r.accel_ra_error:.3f}, {r.accel_dec:+.3f} ± {r.accel_dec_error:.3f}) mas/yr^2, "
     f"|g| {g:.2f} ± {eg:.2f} mas/yr^2, significance {r.significance:.1f}, goodness of fit {r.goodness_of_fit:.1f}; parallax {r.parallax:.3f} mas, "
     f"so {g_au:.2f} au/yr^2 on the sky",
     '', 'P2 (yr)  m3/M  m3 (Msun)  a (au)  a12 (au)  max accel dark / 10% light (au/yr^2)  light-travel a12/c (min)']
P1, M12, half = 52.145711, 2.0, 141 / 2 / 1440
for P2 in (2, 3, 5, 8, 14):
    q = half / (3 / (8 * np.pi) * P1 ** 2 / (P2 * 365.25))
    if q >= 1:
        L.append(f"{P2:6.0f}   m3/M {q:.2f}: no physical third star"); continue
    m3 = q * M12 / (1 - q); M = M12 + m3; a = (M * P2 ** 2) ** (1 / 3); a12 = a * q
    acc = 4 * np.pi ** 2 * a12 / P2 ** 2
    beta = 0.1
    acc_l = 4 * np.pi ** 2 * a * abs(q - beta) / P2 ** 2
    L.append(f"{P2:6.0f}  {q:5.2f}  {m3:8.2f}  {a:6.2f}  {a12:7.2f}  {acc:8.2f} / {acc_l:5.2f}  {a12 * 8.317:8.1f}")
L.append(f"\nGaia's {g_au:.2f} au/yr^2 is a sky projection at one epoch, a lower bound on the largest acceleration.")
print('\n'.join(L)); open(OUT + 'r1094-gaia-accel-output.txt', 'w').write('\n'.join(L) + '\n')
