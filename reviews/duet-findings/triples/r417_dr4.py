"""R417 (TIC 131731452, Gaia DR3/DR4 5406501915941740928): Gaia DR4's 338-d astrometric orbit as the third body that
tilts the 13.03-d eclipsing pair.

1. Light travel: the eclipse times (r417-times.csv; both eclipses, linear apsidal drift as in r417_ltte.py) fitted with
   DR4's orbit (P, t_periastron from J2017.5 = BTJD 936.875, e, omega) held fixed and only a signed amplitude free.
   Positive = the pair moves with the photocentre (the convention reproduces R1850's +462 s).
2. Dynamics: REBOUND N-body runs of the pair (m1 1.07 + m2 0.80 Msun from Gaia's mass function and the 28.7 Rsun
   orbit; also 2.05 and 1.67 Msun) with DR4's outer orbit (P, e, i, Omega, omega of the pair + 180 for the tertiary,
   phase from t_periastron), the pair starting at i = 88.86 deg (2019) with e 0.102, omega 77 deg (DR4 SB1), and its
   sky node scanned in 4-deg steps on both sides of 90 deg. Each run spans 2019.3-2027.0; kept where the slope of
   |i - 90| is 0.153 +- 0.032 deg/yr and the slope of e cos(omega) is -0.00136 +- 0.00014 per yr (the fading and the
   P_A - P_B = 34.8 s apsidal drift, r417_model.py and r417_fading.py).
3. Photocentre: DR4 a_phot 0.1552 mas at parallax 2.151 mas = 0.0722 au; the pair's barycentric orbit must be at
   least this big unless the tertiary is brighter per unit mass than the pair.
4. Forecast: the kept prograde and retrograde solutions run 400 yr; an eclipse is seen while
   |cos i| < (r1 + r2)(1 +- e sin omega)/(1 - e^2), r1 + r2 = 0.0843.
Needs NumPy and REBOUND.  Run from the repository root:  python3 reviews/duet-findings/triples/r417_dr4.py
"""
import numpy as np, csv, rebound

D = np.radians
F = 'reviews/duet-findings/triples/r417-times.csv'
J2017_5 = 936.875
DR4 = dict(P=338.0385, Pe=2.7599, tp=151.236, tpe=35.844, e=0.1669, ee=0.1089, i=85.690, ie=4.236,
           w=200.568, we=39.147, O=71.114, aph=0.155227, aphe=0.010969, plx=2.150982)
PIN = 13.03346 / 365.25; EIN = 0.102; WIN = 77.0; I0 = 88.86; T0 = 1560.0
R12 = 0.0538 + 0.0305


def kepler(M, e):
    E = M.copy()
    for _ in range(50):
        E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    return E


def shape(t, P, tp, e, w):
    M = np.mod(2 * np.pi * (t - (J2017_5 + tp)) / P, 2 * np.pi)
    E = kepler(M, e)
    nu = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))
    return (1 - e**2) / (1 + e * np.cos(nu)) * np.sin(nu + D(w))


def light_travel():
    R = list(csv.DictReader(open(F)))
    k = np.array([1 if r['eclipse'] == 'A' else -1 for r in R]); n = np.array([float(r['cycle']) for r in R])
    t = np.array([float(r['btjd']) for r in R]); e = np.array([float(r['err_min']) for r in R]) / 1440
    tm = (t - 3000) / 365.25

    def fit(S, es):
        X = np.vstack([(k == 1) * 1., (k == -1) * 1., n, k * tm] + ([S] if S is not None else [])).T
        W = 1 / es**2; C = np.linalg.inv(X.T @ (X * W[:, None])); c = C @ (X.T @ (W * t)); r = t - X @ c
        return c, C, float((W * r * r).sum())
    _, _, x0 = fit(None, e)
    S = shape(t, DR4['P'], DR4['tp'], DR4['e'], DR4['w'])
    c1, C1, x1 = fit(S, e)
    sc = np.sqrt(x0 / (len(t) - 4)); c2, C2, _ = fit(S, e * sc)
    print(f'{len(t)} eclipse times. Apsidal drift only: chi2 {x0:.1f}; plus DR4 light-travel shape: chi2 {x1:.1f}')
    print(f'  amplitude {c1[-1]*86400:+.0f} +- {np.sqrt(C1[-1,-1])*86400:.0f} s (formal), '
          f'{c2[-1]*86400:+.0f} +- {np.sqrt(C2[-1,-1])*86400:.0f} s with errors scaled by {sc:.2f}')
    rng = np.random.default_rng(2); A = []
    for _ in range(2000):
        S2 = shape(t, rng.normal(DR4['P'], DR4['Pe']), rng.normal(DR4['tp'], DR4['tpe']),
                   abs(rng.normal(DR4['e'], DR4['ee'])), rng.normal(DR4['w'], DR4['we']))
        A.append(fit(S2, e * sc)[0][-1] * 86400)
    p = np.percentile(A, [2.5, 50, 97.5])
    print(f'  over DR4 orbit errors (scaled errors): median {p[1]:+.0f} s, 95% range {p[0]:+.0f} to {p[2]:+.0f} s')
    aph = DR4['aph'] / DR4['plx']
    print(f'  DR4 photocentre orbit {aph:.4f} au: light-travel semi-amplitude at least {aph*np.sin(D(DR4["i"]))*499.005:.0f} s')


def sim(m1, m2, m3, iin, Oin):
    s = rebound.Simulation(); s.G = 4 * np.pi**2
    s.add(m=m1); s.add(m=m2, P=PIN, e=EIN, inc=D(iin), Omega=D(Oin), omega=D(WIN), M=0.)
    Po = DR4['P'] / 365.25
    s.add(m=m3, P=Po, e=DR4['e'], inc=D(DR4['i']), Omega=D(DR4['O']), omega=D(DR4['w'] + 180),
          M=2 * np.pi * ((T0 - J2017_5 - DR4['tp']) / 365.25) / Po)
    s.move_to_com(); s.integrator = 'whfast'; s.dt = PIN / 50
    return s


def mutual(iin, Oin):
    n1 = np.array([np.sin(D(iin)) * np.sin(D(Oin)), -np.sin(D(iin)) * np.cos(D(Oin)), np.cos(D(iin))])
    n2 = np.array([np.sin(D(DR4['i'])) * np.sin(D(DR4['O'])), -np.sin(D(DR4['i'])) * np.cos(D(DR4['O'])), np.cos(D(DR4['i']))])
    return np.degrees(np.arccos(np.clip(n1 @ n2, -1, 1)))


def rates(m1, m2, m3, iin, Oin):
    s = sim(m1, m2, m3, iin, Oin); ts = np.linspace(0, 7.7, 240); I = []; EC = []
    for tt in ts:
        s.integrate(tt); o = s.particles[1].orbit(primary=s.particles[0])
        I.append(np.degrees(o.inc)); EC.append(o.e * np.cos(o.omega))
    return np.polyfit(ts, np.abs(np.array(I) - 90), 1)[0], np.polyfit(ts, EC, 1)[0]


def a12(M12, m3):
    aout = ((M12 + m3) * (DR4['P'] / 365.25)**2)**(1 / 3)
    return aout, aout * m3 / (M12 + m3)


def windows(y, ok):
    out = []; s0 = None
    for yy, o in zip(y, ok):
        if o and s0 is None: s0 = yy
        if not o and s0 is not None: out.append(f'{s0:.0f}-{yy:.0f}'); s0 = None
    if s0 is not None: out.append(f'{s0:.0f}-')
    return ', '.join(out) if out else 'none'


if __name__ == '__main__':
    print('1. Light travel on the DR4 orbit')
    light_travel()
    print('\n2. N-body: tertiary masses and orientations that give both the tilt and the apsidal drift')
    keep = []
    for m1, m2 in ((1.07, 0.80), (1.20, 0.85), (0.95, 0.72)):
        for m3 in (0.05, 0.07, 0.09, 0.11, 0.13, 0.15, 0.18, 0.22):
            ok = []
            for iin in (I0, 180 - I0):
                for Oin in range(0, 360, 4):
                    di, dec = rates(m1, m2, m3, iin, Oin)
                    if abs(di - 0.153) < 0.032 and abs(dec + 0.00136) < 0.00014:
                        ok.append(mutual(iin, Oin)); keep.append((m1, m2, m3, iin, Oin))
            ao, a = a12(m1 + m2, m3)
            js = ', '.join(f'{j:.0f}' for j in sorted(ok)) if ok else '-'
            print(f'  pair {m1+m2:.2f}, m3 {m3:.2f}: pair orbit {a:.4f} au ({a*np.sin(D(DR4["i"]))*499.005:3.0f} s, '
                  f'K {2*np.pi*a*1.496e8*np.sin(D(DR4["i"]))/(DR4["P"]*86400*np.sqrt(1-DR4["e"]**2)):.1f} km/s); '
                  f'{len(ok):2d} orientations kept, mutual inclinations {js} deg')
    print('\n3. Photocentre: the pair orbit must be >= 0.0722 au (0.0671 at 1 sigma down), which needs m3 >= ',
          end='')
    for M12 in (1.67, 1.87, 2.05):
        m = next(m3 for m3 in np.arange(0.05, 0.4, 0.001) if a12(M12, m3)[1] >= DR4['aph'] / DR4['plx'])
        m1s = next(m3 for m3 in np.arange(0.05, 0.4, 0.001) if a12(M12, m3)[1] >= (DR4['aph'] - DR4['aphe']) / DR4['plx'])
        print(f'{m:.3f} ({m1s:.3f}) for a {M12} Msun pair; ', end='')
    print('\n   tertiary light fraction beta = q3 - a_phot / a_out for the kept prograde solutions:')
    for M12, m3 in ((1.87, 0.13), (2.05, 0.15), (1.67, 0.11)):
        ao, a = a12(M12, m3); print(f'   pair {M12}, m3 {m3}: beta = {(a - DR4["aph"]/DR4["plx"])/ao:+.3f} '
                                     f'(+- {DR4["aphe"]/DR4["plx"]/ao:.3f})')
    print('\n4. Forecast for the kept solutions at the nominal pair (1.87 Msun), 400 yr from 2019.3')
    for (m1, m2, m3, iin, Oin) in [x for x in keep if abs(x[0] - 1.07) < 1e-6 and x[2] >= 0.11]:
        s = sim(m1, m2, m3, iin, Oin); ts = np.linspace(0, 400, 4000); I = []; E = []; W = []
        for tt in ts:
            s.integrate(tt); o = s.particles[1].orbit(primary=s.particles[0]); I.append(np.degrees(o.inc)); E.append(o.e); W.append(o.omega)
        I = np.array(I); E = np.array(E); W = np.array(W); y = ts + 2019.3; c = np.abs(np.cos(D(I)))
        la = R12 * (1 + E * np.sin(W)) / (1 - E**2); lb = R12 * (1 - E * np.sin(W)) / (1 - E**2)
        print(f'  m3 {m3:.2f}, mutual inclination {mutual(iin, Oin):.0f} deg: inner i {I.min():.0f}-{I.max():.0f} deg; '
              f'wider-separation eclipse (B) seen {windows(y, c < lb)}; other (A) {windows(y, c < la)}')
