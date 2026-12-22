"""R1337 (Gaia DR3 = DR4 599405640126271744): what DR4's acceleration solution (r1337-acceleration.csv, house export of
nss_acceleration_astro, JerkColour) says about the body pulling the eclipsing pair. Sky acceleration |a| at parallax plx is
|a|/plx au/yr^2 of photocentre acceleration, so m/r^2 >= |a|/plx/(4 pi^2) Msun/au^2 (a dark body; a luminous one needs more).
The jerk's size against the acceleration's, |j|/|a|, is 2 pi/P for a circular orbit seen anywhere; the script checks whether
a circular orbit of that period can pull as hard as measured for a 0.3-2 Msun body around a pair of M12 (1.5 Msun)."""
import os, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
r = pd.read_csv(os.path.join(HERE, 'r1337-acceleration.csv')).iloc[0]
a = np.array([r.acceleration_ra, r.acceleration_dec]); j = np.array([r.derivative_acceleration_ra, r.derivative_acceleration_dec])
A = np.hypot(*a); J = np.hypot(*j); plx = r.parallax
print(f'solution {r.solution_type}, significance {r.significance:.1f}; |a| {A:.3f} mas/yr^2, |j| {J:.3f} mas/yr^3, parallax {plx:.4f} mas')
acc_au = A/plx; mr2 = acc_au/(4*np.pi**2)
print(f'photocentre acceleration {acc_au:.3f} au/yr^2 -> m/r^2 >= {mr2:.4f} Msun/au^2: ' + ', '.join(f'{m} Msun within {np.sqrt(m/mr2):.1f} au' for m in (0.3, 0.5, 1.0)))
ang = np.degrees(np.arccos(np.dot(a, j)/(A*J)))
P = 2*np.pi*A/J
print(f'jerk {ang:.0f} deg from the acceleration; |j|/|a| = {J/A:.3f} /yr -> circular period {P:.0f} yr')
M12 = 1.5
for m in (0.3, 0.5, 1.0, 2.0):
    aau = ((M12 + m)*P**2)**(1/3); pull = 4*np.pi**2*m/aau**2
    print(f'  circular {P:.0f}-yr orbit, m {m} Msun: separation {aau:.1f} au, pull on the pair {pull:.3f} au/yr^2 (measured >= {acc_au:.3f})')
# the 95-230-d tertiary of the turning-point fit, averaged over the epoch span, against the measured pull
for Pd in (95, 230):
    Py = Pd/365.25
    print(f'  a {Pd}-d tertiary completes {5.5/Py:.0f} orbits in DR4\'s 5.5 yr, so its pull averages out of a quadratic')
