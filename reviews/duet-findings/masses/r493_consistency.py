"""R493 (TIC 57047535, TOI-7584.01): is the transit's 1 R_Jup companion consistent with Gaia's SB1 mass?
Run from the repository root:  python3 reviews/duet-findings/masses/r493_consistency.py
Inputs: TIC record (masses/tic-records.csv), Gaia SB1 K1/e/omega (triples/sb1-fit-quality.csv,
gaia-geometry/conjunction-kind.csv), the review's median duration (4.22 h, bright-followup report),
and the house's pixel-level measurements (errata, Nov 28): depth on the target's own light
13.1 +- 0.6 ppt, Rp/R* = 0.109 after limb darkening, T23/T14 = 0.70.
Old-star mass-radius points are from Baraffe et al. (2015), 10 Gyr isochrone, typed in below.
"""
import numpy as np
rng = np.random.default_rng(493)
G, Msun, Rsun, Rjup, Mjup, day = 6.674e-11, 1.989e30, 6.957e8, 7.1492e7, 1.898e27, 86400.
P = 18.688288 * day
T14 = 4.22 * 3600; f23 = 0.70; k = 0.109
K1, eK1 = 5.948, 0.99; e0, ee = 0.422, 0.108; esinw0 = -0.1557
M1_tic, R1_tic = 0.98, 0.939
# Baraffe+2015 10 Gyr: (M/Msun, R/Rsun)
bhac = np.array([[0.072, 0.0836], [0.075, 0.0893], [0.08, 0.0971], [0.09, 0.1093], [0.10, 0.1206], [0.11, 0.1311]])

# impact parameter from T23/T14 (trapezoid geometry)
b2 = ((1 - k) ** 2 - f23 ** 2 * (1 + k) ** 2) / (1 - f23 ** 2); b = np.sqrt(b2)
print(f'b from T23/T14 = {f23}: {b:.2f}')

def a_over_R(T, ecc_fac):
    # T14 = P/pi * (R/a) * sqrt((1+k)^2 - b^2) * ecc_fac   (sin i ~ 1)
    return P / np.pi / T * np.sqrt((1 + k) ** 2 - b2) * ecc_fac

for lab, ef in [('circular', 1.0), ('Gaia e, omega', np.sqrt(1 - e0 ** 2) / (1 + esinw0)),
                ('Gaia e, opposite omega', np.sqrt(1 - e0 ** 2) / (1 - esinw0))]:
    aR = a_over_R(T14, ef)
    rho = 3 * np.pi * aR ** 3 / (G * P ** 2) / 1408.  # in solar densities
    R1 = (G * M1_tic * Msun * P ** 2 / (4 * np.pi ** 2)) ** (1 / 3) / aR / Rsun
    print(f'{lab:24s} a/R* {aR:5.1f}  rho* {rho:4.2f} rho_sun (TIC {M1_tic / R1_tic ** 3:4.2f})  '
          f'R1 at M1={M1_tic}: {R1:4.2f} Rsun -> R2 {k * R1 * Rsun / Rjup:4.2f} R_Jup')

# companion mass from the SB1 orbit, drawn over Gaia's errors, i ~ 90 (b/aR tiny)
n = 200000
K = rng.normal(K1, eK1, n) * 1e3; e = np.clip(rng.normal(e0, ee, n), 0, 0.9)
M1 = rng.normal(0.93, 0.07, n) * Msun
fm = P * K ** 3 * (1 - e ** 2) ** 1.5 / (2 * np.pi * G)
M2 = np.full(n, 0.07 * Msun)
for _ in range(30):
    M2 = (fm * (M1 + M2) ** 2) ** (1 / 3)
m2 = M2 / Msun
print(f'\nM2 from Gaia SB1: median {np.median(m2) / (Mjup / Msun):.0f} M_Jup '
      f'(16-84% {np.percentile(m2, 16) / (Mjup / Msun):.0f}-{np.percentile(m2, 84) / (Mjup / Msun):.0f}); '
      f'P(M2 > 0.075 Msun) = {(m2 > 0.075).mean():.2f}')
R2 = 1.02 * Rjup / Rsun; eR2 = 0.10 * Rjup / Rsun
for r in [R2 - eR2, R2, R2 + eR2]:
    m = np.interp(r, bhac[:, 1], bhac[:, 0])
    print(f'R2 {r * Rsun / Rjup:4.2f} R_Jup -> old-star mass {m:.3f} Msun = {m * Msun / Mjup:3.0f} M_Jup; '
          f'K1 needed ~ {K1 * m / np.median(m2):.1f} km/s ({(K1 * m / np.median(m2) - K1) / eK1:+.1f} sigma)')
# consistency: fraction of Gaia draws whose mass gives a model radius within 1 sigma of 1.02 R_Jup
Rmod = np.interp(m2, bhac[:, 0], bhac[:, 1], left=np.nan)
ok = np.abs(Rmod - R2) < eR2
print(f'draws with M2 >= 0.072 Msun and model radius within 1 sigma of the transit: {np.nanmean(ok):.2f}')
