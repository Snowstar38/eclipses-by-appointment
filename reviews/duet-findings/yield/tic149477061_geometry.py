"""TIC 149477061 (E007): what inclination its nine 3.3-ppt eclipses need, and why Gaia DR4's astrometric orbit for the
same source cannot eclipse. Inputs are the DR4 SB1 values (P 56.95512 d, e 0.0860, omega 52.28 deg, K1 22.909 km/s) and the
astrometric Orbital inclination 69.96 deg as errata pulled them (house folder Opus 5/made/tic149477061), the primary's
6.72-7.05 Rsun (Gaia FLAME / GSP-Phot) and Teff 5,356 K; companion on a main-sequence relation R = M^0.8.
Run from the repository root: python3 reviews/duet-findings/yield/tic149477061_geometry.py
Needs numpy, scipy, batman. Writes tic149477061-geometry-output.txt here."""
import os, numpy as np, batman
from scipy.optimize import brentq
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = []
def P_(*a): s = ' '.join(str(x) for x in a); print(s); OUT.append(s)
P, e, w, K1 = 56.95512, 0.0860, np.radians(52.28), 22.909
f = 1.0361e-7*(1 - e*e)**1.5*K1**3*P
P_(f'mass function {f:.5f} Msun')
for M1 in (1.2, 1.4, 1.6):
    M2 = brentq(lambda m: m**3/(M1 + m)**2 - f, 0.01, 5)       # sin i = 1 (sin i 0.996 at 85 deg changes it by 0.4%)
    R2 = M2**0.8
    a = (M1 + M2)**(1/3)*(P/365.25)**(2/3)*215.032             # Rsun
    rA = a*(1 - e*e)/(1 + e*np.sin(w))                          # separation at conjunction A (companion in front, omega of the primary)
    for R1 in (6.72, 7.05):
        def depth(inc):
            p = batman.TransitParams(); p.t0 = 0; p.per = P; p.rp = R2/R1; p.a = a/R1; p.inc = inc; p.ecc = e
            p.limb_dark = 'quadratic'; p.u = [0.45, 0.20]
            # batman's w is the planet's argument of periastron; the companion's is the primary's + 180
            p.w = (np.degrees(w) + 180) % 360
            tt = np.linspace(-1.5, 1.5, 3001); mm = batman.TransitModel(p, tt); return 1 - mm.light_curve(p).min()
        d0 = depth(90.0); i33 = brentq(lambda i: depth(i) - 3.3e-3, 80, 89.99)
        imin = np.degrees(np.arccos((R1 + R2)/rA))
        b70 = rA*np.cos(np.radians(69.96))
        P_(f'M1 {M1}: M2 {M2:.3f} Msun, R2 {R2:.2f} Rsun, a {a:.1f} Rsun, conjunction-A separation {rA:.1f} Rsun; R1 {R1}: '
           f'central transit {1e3*d0:.1f} ppt, 3.3 ppt at i {i33:.2f} deg, any eclipse needs i >= {imin:.2f} deg; '
           f'at the astrometric i 69.96 deg the companion passes {b70:.1f} Rsun from the primary\'s centre (R1 + R2 = {R1 + R2:.1f})')
open(os.path.join(HERE, 'tic149477061-geometry-output.txt'), 'w').write('\n'.join(OUT) + '\n')
