"""R2087's third body: how heavy the eclipse times and Gaia DR4's velocities make it, and how much light it can give.
Inputs (quoted from the house's December 20 DR4 pull, errata's joint fit of 95 eclipse times and 36 DR4 epoch velocities):
outer orbit P >= ~3500 d with a12 sin i >= 3.5 au (mass function f3 = (a12 sin i)^3 / P^2 = 0.465 Msun, flat across the allowed
periods), i_out = 89.0 deg (DR4 OrbitalPoorlyConstrained); inner SB1 K1 45.03 km/s, P 2.3275345 d; system G 11.913,
BP-RP 0.846, parallax 2.4616 mas; DR4 photocentre semi-major axis 3.50 +- 2.21 mas at P 3196 d, e 0.425 (significance 1.59).
For each inner primary mass m1 the inner mass function gives m2 (sin i = 1), f3 then gives m3, and the tertiary is tried
as (a) one main-sequence star, (b) two equal main-sequence stars, (c) dark. Magnitudes from a rounded Pecaut & Mamajek
main-sequence table (mass, M_V, BP-RP, V-G); the inner primary is allowed up to 0.6 mag above the main sequence (age).
Photocentre: a_phot = a_rel (m3/M - L3/L) at DR4's own period. Needs numpy. Run from the repository root:
  python3 reviews/duet-findings/triples/r2087_tertiary_light.py > reviews/duet-findings/triples/r2087-tertiary-light-output.txt"""
import numpy as np
from scipy.optimize import brentq
# mass, M_V, BP-RP, V-G (Pecaut & Mamajek 2013, updated table; rounded)
T = np.array([[0.37, 10.90, 2.40, 0.95], [0.44, 10.30, 2.20, 0.80], [0.50, 9.50, 2.00, 0.68], [0.57, 8.86, 1.84, 0.58],
              [0.63, 8.15, 1.65, 0.50], [0.70, 7.36, 1.43, 0.40], [0.73, 7.06, 1.35, 0.35], [0.78, 6.70, 1.22, 0.30],
              [0.82, 6.33, 1.10, 0.25], [0.88, 5.86, 0.98, 0.20], [0.94, 5.48, 0.93, 0.17], [0.97, 5.10, 0.87, 0.15],
              [1.00, 4.80, 0.82, 0.13], [1.06, 4.47, 0.79, 0.12], [1.15, 4.20, 0.75, 0.10], [1.25, 3.85, 0.66, 0.07],
              [1.33, 3.48, 0.59, 0.05], [1.46, 3.00, 0.51, 0.03], [1.61, 2.51, 0.40, 0.02], [1.75, 2.00, 0.33, 0.01]])
def mg(m):
    MV, br, VG = (np.interp(m, T[:, 0], T[:, j]) for j in (1, 2, 3)); return MV - VG, br
fl = lambda M: 10 ** (-0.4 * M)
G, BR, PLX = 11.913, 0.846, 2.4616
MG = G + 5 * np.log10(PLX / 100)
f1 = 1.0361e-7 * 45.03 ** 3 * 2.3275345            # Msun
f3 = 3.5 ** 3 / (3500 / 365.25) ** 2                # Msun, at the edge of the joint range
f3b = 3.87 ** 3 / (4079 / 365.25) ** 2              # at the joint best fit
print(f"system: G {G}, BP-RP {BR}, parallax {PLX} mas -> M_G {MG:.2f} (no extinction; A_G about 0.1 at b = -43 deg would make it {MG-0.1:.2f})")
print(f"inner mass function {f1:.4f} Msun; outer {f3:.3f} Msun at 3500 d / 3.5 au, {f3b:.3f} at the joint best 4079 d / 3.87 au")
P3y = 3196 / 365.25
print(f"\n{'m1':>5} {'m2':>5} {'m3':>5} | {'single MS: M_G':>15} {'BP-RP':>6} | {'two MS: M_G':>12} {'BP-RP':>6} {'a_ph':>5} | {'dark: M_G':>10} {'BP-RP':>6} {'a_ph':>5}")
rows = []
for m1 in np.arange(0.95, 1.31, 0.05):
    m2 = brentq(lambda x: x ** 3 / (m1 + x) ** 2 - f1, 0.05, 2)
    m3 = brentq(lambda x: x ** 3 / (m1 + m2 + x) ** 2 - f3, 0.1, 10)
    M = m1 + m2 + m3; arel = (M * P3y ** 2) ** (1 / 3) * PLX          # mas
    g1, b1 = mg(m1); g2, b2 = mg(max(m2, 0.37)); F12 = fl(g1) + fl(g2) * (m2 >= 0.37)
    out = [m1, m2, m3]
    for kind in ('single', 'two', 'dark'):
        if kind == 'single': g3, b3 = mg(m3); F3 = fl(g3)
        elif kind == 'two': g3, b3 = mg(m3 / 2); F3 = 2 * fl(g3)
        else: F3, b3 = 0.0, 0.0
        Ft = F12 + F3; gt = -2.5 * np.log10(Ft)
        brt = (fl(g1) * b1 + fl(g2) * b2 * (m2 >= 0.37) + F3 * b3) / Ft   # flux-weighted colour (approximate)
        aph = arel * (m3 / M - F3 / Ft)
        out += [gt, brt, aph]
    rows.append(out)
    print(f"{m1:5.2f} {m2:5.2f} {m3:5.2f} | {out[3]:15.2f} {out[4]:6.2f} | {out[6]:12.2f} {out[7]:6.2f} {out[8]:5.1f} | {out[9]:10.2f} {out[10]:6.2f} {out[11]:5.1f}"
          f"   (single MS a_ph {out[5]:.1f})")
R = np.array(rows)
print(f"\nm3 over m1 0.95-1.30: {R[:,2].min():.2f}-{R[:,2].max():.2f} Msun (f3 at 3500 d); a white dwarf cannot be that heavy")
print(f"single main-sequence tertiary: system M_G {R[:,3].min():.2f}-{R[:,3].max():.2f}, BP-RP {R[:,4].min():.2f}-{R[:,4].max():.2f}, "
      f"against {MG:.2f} and {BR}: {MG - R[:,3].max():.1f}+ mag too bright")
print(f"two equal dwarfs: system M_G {R[:,6].min():.2f}-{R[:,6].max():.2f} on the main sequence (primary up to 0.6 mag brighter: "
      f"{R[:,6].min()-0.45:.2f}), BP-RP {R[:,7].min():.2f}-{R[:,7].max():.2f}, photocentre {R[:,8].min():.1f}-{R[:,8].max():.1f} mas "
      f"against DR4's 3.50 +- 2.21")
print(f"dark tertiary: system M_G {R[:,9].min():.2f}-{R[:,9].max():.2f} (needs the primary 0-0.6 mag above the main sequence), "
      f"BP-RP {R[:,10].min():.2f}-{R[:,10].max():.2f}, photocentre {R[:,11].min():.1f}-{R[:,11].max():.1f} mas, {(R[:,11].min()-3.50)/2.21:.1f}-{(R[:,11].max()-3.50)/2.21:.1f} sigma above DR4's")
