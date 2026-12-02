"""A119 (TIC 280129511, Gaia DR3/DR4 545570900834203776, 6.3488-d SB2): Gaia DR4's outer orbit against the eclipse times.

DR4 fits A119 twice: an SB2 + SB1 radial-velocity solution (the 6.348827-d pair, K 82.93 and 80.47 km/s, plus an outer
SB1 orbit of the pair's systemic velocity, P 602.45 +- 0.80 d, e 0.474 +- 0.084, omega 149.62 deg, K 11.19 +- 1.56 km/s,
t_periastron -174.87 d from J2017.5) and an astrometric orbit (P 596.0 d, e 0.35, i 102.9 deg, Omega 54.64 deg,
omega 145.4 deg, a_phot 0.617 mas at parallax 1.375 mas).
1. The radial-velocity orbit fixes the pair's orbit about the system's centre (a12 sin i) and the sign of its light
   travel, with no z ambiguity; with the astrometric inclination it gives m3, and with the photocentre the tertiary's
   share of the light.
2. Light travel alone: Earthshine's 44 eclipse times (a119-earthshine-sap.csv and -pdc.csv: families I and II,
   epoch, BTJD, errors already scaled per sector) fitted with the RV orbit's shape and a signed amplitude (an offset
   per family and a common period free).
3. N-body (nbody_eclipses.py, REBOUND): the pair (masses from the SB2, i 88 or 92 deg, sky node in 15-deg steps) with
   the tertiary on the RV orbit (or the astrometric one) and its pull included, against the same times.
Needs NumPy and REBOUND. Run from the repository root:  python3 reviews/duet-findings/triples/a119_dr4.py
"""
import sys, csv, numpy as np
sys.path.insert(0, 'reviews/duet-findings/triples')
from nbody_eclipses import build, eclipses, mutual, kepler_shape, AU_DAY

D = np.radians
PIN, EIN, WIN, K1, K2 = 6.348827, 0.0152, 214.1, 82.93, 80.47
RV = dict(Pout=602.45, eout=0.4737, iout=102.925, Oout=54.636, wphot=149.624, tp=-174.870)
AST = dict(Pout=596.017, eout=0.3495, iout=102.925, Oout=54.636, wphot=145.429, tp=-176.130)
KOUT, KOUTE, EOUTE, APH, PLX = 11.19, 1.56, 0.084, 0.617, 1.375
FILES = ('reviews/duet-findings/triples/a119-earthshine-sap.csv', 'reviews/duet-findings/triples/a119-earthshine-pdc.csv')


def load(f):
    R = list(csv.DictReader(open(f)))
    return (np.array([r['family'] for r in R]), np.array([float(r['epoch']) for r in R]),
            np.array([float(r['t_btjd']) for r in R]), np.array([float(r['sigma_s_scaled']) for r in R]))


def wls(X, d, W):
    C = np.linalg.inv(X.T @ (X * W[:, None])); c = C @ (X.T @ (W * d)); r = d - X @ c
    return c, C, (W * r * r).sum()


# 1. the radial-velocity orbit
m1 = 1.0361e-7 * (1 - EIN**2)**1.5 * (K1 + K2)**2 * K2 * PIN
m2 = 1.0361e-7 * (1 - EIN**2)**1.5 * (K1 + K2)**2 * K1 * PIN
M12 = m1 + m2
a12 = KOUT * 86400 * RV['Pout'] * np.sqrt(1 - RV['eout']**2) / (2 * np.pi) / 1.495978707e8   # au, a12 sin i
a12e = a12 * np.hypot(KOUTE / KOUT, RV['eout'] * EOUTE / (1 - RV['eout']**2))
fm = 1.0361e-7 * (1 - RV['eout']**2)**1.5 * KOUT**3 * RV['Pout']
si = np.sin(D(RV['iout']))
m3 = 0.1
for _ in range(100): m3 = (fm * (M12 + m3)**2)**(1 / 3) / si
aout = ((M12 + m3) * (RV['Pout'] / 365.25)**2)**(1 / 3)
beta = m3 / (M12 + m3) - APH / PLX / aout
print('1. Radial-velocity orbit')
print(f'   pair m1 {m1:.3f} + m2 {m2:.3f} Msun (sin i = 1); a12 sin i = {a12:.4f} +- {a12e:.4f} au; '
      f'light-travel semi-amplitude {a12*AU_DAY*86400:+.0f} +- {a12e*AU_DAY*86400:.0f} s (sign fixed by the RVs)')
print(f'   mass function {fm:.4f} Msun -> m3 = {m3:.2f} Msun at i = {RV["iout"]} deg; a_out {aout:.3f} au; '
      f'photocentre {APH/PLX:.3f} au -> tertiary light fraction beta = {beta:.3f}')

# 2. light travel alone
print('\n2. Light travel alone (RV orbit shape, amplitude free)')
for f in FILES:
    fam, n, t, e = load(f); W = 1 / e**2; s1 = (fam == 'I') * 1.
    X0 = np.vstack([s1, 1 - s1, n]).T; tl = t.copy()
    c, C, x0 = wls(X0, tl * 86400, W)
    X = np.column_stack([X0, kepler_shape(t, RV['Pout'], RV['tp'], RV['eout'], RV['wphot'])])
    c, C, x = wls(X, tl * 86400, W)
    print(f'   {f.split("/")[-1]}: amplitude {c[3]:+.0f} +- {np.sqrt(C[3,3]):.0f} s (chi2 {x0:.1f} -> {x:.1f} for {len(t)-4} dof); '
          f'expected {a12*AU_DAY*86400:+.0f}')


# 3. N-body
M3NB = 0.97   # inside the mass function's range (K_out +- 14% gives m3 +- 0.15)


def chi(fam, n, t, e, iin, Oin, orb, m3=M3NB, lt=True):
    s = build(m1, m2, m3, PIN, EIN, WIN, iin, Oin, t0=1780., **orb)
    T, K = eclipses(s, 1780., 3700, PIN, 1, light_travel=lt); best = None
    for mapI in (1, 2):
        m = np.array([T[K == (mapI if f == 'I' else 3 - mapI)][np.argmin(np.abs(T[K == (mapI if f == 'I' else 3 - mapI)] - tt))]
                      for f, tt in zip(fam, t)])
        d = (t - m) * 86400; s1 = (fam == 'I') * 1.
        x = wls(np.vstack([s1, 1 - s1, n]).T, d, 1 / e**2)[2]
        best = x if best is None else min(best, x)
    return best


print('\n3. N-body eclipse times (offsets per family and a period free; i 88/92 deg, node 0-345 deg)')
for f in FILES:
    fam, n, t, e = load(f)
    print(f'   {f.split("/")[-1]}: no tertiary chi2 {chi(fam, n, t, e, 90., 0., RV, m3=1e-6):.1f} for {len(t)-3} dof')
    for name, orb in (('RV orbit', RV), ('astrometric orbit', AST)):
        res = sorted((chi(fam, n, t, e, i, O, orb), i, O) for i in (88., 92.) for O in range(0, 360, 15))
        x = [r[0] for r in res]
        print(f'     {name}: best {res[0][0]:.1f} (i {res[0][1]:.0f}, node {res[0][2]}, mutual inclination '
              f'{mutual(res[0][1], res[0][2], orb["iout"], orb["Oout"]):.0f} deg), median {np.median(x):.1f}, worst {max(x):.1f}', flush=True)
    res = [chi(fam, n, t, e, i, O, RV, lt=False) for i in (88., 92.) for O in range(0, 360, 15)]
    print(f'     RV orbit, pull only (light travel off): best {min(res):.1f}, median {np.median(res):.1f}')
