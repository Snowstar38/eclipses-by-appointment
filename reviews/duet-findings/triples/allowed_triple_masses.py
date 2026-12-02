"""Minimum tertiary masses for the 'allowed triples' whose Gaia DR3 SB1/SB2 orbit is not the eclipse period:
if the Gaia orbit is the eclipsing pair moving around a third body, the mass function fixes m3 sin i.

f(M) = P K^3 (1 - e^2)^(3/2) / (2 pi G) = (m3 sin i)^3 / (M_pair + m3)^2, solved for m3 at i = 90 deg (the minimum
tertiary) for pair masses 1.5, 2.0, 2.5 Msun, and the inclination a 1 Msun tertiary would need. The light-travel
amplitude a1 sin i / c shows whether TESS timing can test the orbit at all. SB2 (R739) has both stars' K, so it is a
binary of two near-equal stars, not a pair-plus-tertiary signal. Gaia elements: the census table.

Needs numpy, scipy. Run from the repository root (no network):
  python3 reviews/duet-findings/triples/allowed_triple_masses.py > reviews/duet-findings/triples/allowed-triple-masses-output.txt"""
import csv, numpy as np
from scipy.optimize import brentq
NSS = 'reviews/2026-12-01-opus-dr3-rv-census/dr3-nss_two_body_orbit.csv'
IDS = ['R731', 'R739', 'R778', 'R785', 'R790']
GM = 1.32712440018e20; AU = 1.495978707e11
rows = {x['review_id']: x for x in csv.DictReader(open(NSS)) if x['nss_solution_type'] in ('SB1', 'SB2')}
print('Gaia SB orbit read as the eclipsing pair (mass M_pair) orbiting a tertiary m3')
print('rid   type  P_d      e      K1_kms  f(M)_Msun  a1sini_au  LTTE_min  m3min(1.5/2.0/2.5)   i_for_m3=1 (pair 2.0)')
for r in IDS:
    x = rows.get(r)
    if x is None: print(r, 'no SB solution'); continue
    P = float(x['period']); e = float(x['eccentricity']); K = float(x['semi_amplitude_primary'])
    f = P * 86400 * (K * 1e3) ** 3 * (1 - e * e) ** 1.5 / (2 * np.pi * GM)
    a1 = K * 1e3 * P * 86400 * np.sqrt(1 - e * e) / (2 * np.pi) / AU
    m3 = [brentq(lambda m: m ** 3 - f * (Mp + m) ** 2, 1e-6, 50) for Mp in (1.5, 2.0, 2.5)]
    s3 = f * (2.0 + 1.0) ** 2; inc = np.degrees(np.arcsin(s3 ** (1 / 3))) if s3 < 1 else float('nan')
    print(f"{r:5s} {x['nss_solution_type']:4s} {P:8.2f} {e:6.3f} {K:7.2f}  {f:9.2e}  {a1:9.4f}  {a1*499.004784/60:8.3f}  "
          + '/'.join(f'{m:.3f}' for m in m3) + f"   {inc:5.1f} deg")
