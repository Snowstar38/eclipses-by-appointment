"""R3170 (TIC 380624623, Gaia DR3/DR4 2054196962637337856, 2.789-d pair, 12-ppt eclipses lasting 4.9 h): Gaia DR4's
astrometric (Orbital) outer orbit against the TESS eclipse times, and what the fit says about the third star's light.
DR4 Orbital row (house census, Earthshine Dec 22): P 1497.6 +- 32.6 d, e 0.208, omega 262.4 deg, periastron BTJD 666.8,
i 103.3 deg, a0 0.5604 mas, parallax 0.8405 mas, significance 39.6.
A photocentre orbit is a0 = a2 |f - beta| (f = m3/M, beta = the third star's share of G light); the pair's own orbit is
a2 f. If the third star gives more light than its share of mass (beta > f), the photocentre follows the third star and
the pair moves the other way: the light-travel delay is k L(t) with L the delay of an orbit of size a0/plx at DR4's
omega and k = -f/(beta - f), negative. Data: per-sector O-C of the primaries (timing/additions-dec20-etv-sectors.csv;
QLP; sectors 14-15 carry the house's clock correction, QLP minus full-frame cube offsets of -627 to +451 s fitted
per product (reviews/2026-12-20-orbit-recheck/timing/README.md), so the fit is also run without them).
Then masses: the pair from DR4's SB1 mass function (K1 38.33 km/s, e 0.311, P 2.78931 d) at a primary mass M1, the
third star from a_pair = |k| a0/plx = a2 m3/M, and beta from |k|; compared with the light ratio a main-sequence third
star would give (L ~ M^4 for each star; a rough G-band guide).
python3 r3170_luminous.py   (numpy only; < 1 min)"""
import os, csv, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
P, ECC, OM, TP, INC, A0, PLX, PE = 1497.6255, 0.20817, 262.380, 666.801, 103.308, 0.56035, 0.84048, 32.57
rows = [r for r in csv.DictReader(open(os.path.join(HERE, '..', 'timing', 'additions-dec20-etv-sectors.csv'))) if r['review_id'] == 'R3170']

def delay(t, P=P, tp=TP):
    M = 2*np.pi*(t - tp)/P; E = M.copy()
    for _ in range(60): E = E - (E - ECC*np.sin(E) - M)/(1 - ECC*np.cos(E))
    nu = 2*np.arctan2(np.sqrt(1 + ECC)*np.sin(E/2), np.sqrt(1 - ECC)*np.cos(E/2)); r = A0/PLX*(1 - ECC*np.cos(E))
    return r*np.sin(nu + math.radians(OM))*abs(math.sin(math.radians(INC)))*8.3167   # min, positive = later

def wls(X, y, s):
    A = X/s[:, None]; c, *_ = np.linalg.lstsq(A, y/s, rcond=None); r = (y - X @ c)/s
    return c, float(r @ r), np.sqrt(np.diag(np.linalg.inv(A.T @ A)))

def fit(sel, lab):
    t = np.array([float(r['btjd']) for r in sel]); y = np.array([float(r['oc_min']) for r in sel])
    s = np.array([float(r['err_min']) for r in sel]); n = len(t); tm = t - t.mean()
    c0, ch0, _ = wls(np.c_[np.ones(n), tm], y, s)
    c, ch, se = wls(np.c_[np.ones(n), tm, delay(t)], y, s); sc = max(1.0, math.sqrt(ch/(n - 3)))
    null = np.array([wls(np.c_[np.ones(n), tm, delay(t + f*P)], y, s)[1] for f in (np.arange(1000) + 0.5)/1000])
    # DR4 period and periastron within their errors
    alt = []
    for dP in (-PE, 0, PE):
        for dT in (-30, 0, 30):
            alt.append(wls(np.c_[np.ones(n), tm, delay(t, P + dP, TP + dT)], y, s)[0][2])
    print(f'{lab}: {n} sectors {[int(r["sector"]) for r in sel]}; line chi2 {ch0:.1f} ({n - 2} dof) -> with DR4 light travel {ch:.1f} '
          f'({n - 3} dof); k = {c[2]:+.2f} +- {se[2]*sc:.2f} (x{sc:.2f}); {(null <= ch).mean()*100:.1f}% of shifted outer phases fit as well; '
          f'k over DR4 P +-1 sigma and periastron +-30 d: {min(alt):+.2f} to {max(alt):+.2f}')
    print('   residuals (min): ' + ' '.join(f's{r["sector"]} {v:+.1f}' for r, v in zip(sel, y - np.c_[np.ones(n), tm, delay(t)] @ c)))
    return c[2], se[2]*sc

print(f'R3170 / TIC 380624623: DR4 Orbital P {P:.1f} d e {ECC:.3f} omega {OM:.1f} i {INC:.1f} a0 {A0:.3f} mas plx {PLX:.3f}: '
      f'photocentre orbit {A0/PLX:.3f} au, light travel at k = 1 {np.ptp(delay(np.linspace(0, P, 400))):.1f} min peak to peak')
k, ke = fit(rows, 'all sectors')
k2, ke2 = fit([r for r in rows if int(r['sector']) not in (14, 15)], 'without sectors 14-15')

def fm(K=38.33, Pd=2.78931, e=0.311): return 1.0361e-7*K**3*Pd*(1 - e*e)**1.5
print(f'\nPair: DR4 SB1 mass function {fm():.4f} Msun. Third star from a_pair = |k| a0/plx = a2 m3/M at DR4\'s period (k from the fit without sectors 14-15); beta = f (1 + 1/|k|):')
for M1 in (1.1, 1.3, 1.5):
    M2 = 0.3
    for _ in range(200): M2 = (fm()*(M1 + M2)**2)**(1/3)
    for kk in (abs(k2) - ke2, abs(k2), abs(k2) + ke2):
        ap = kk*A0/PLX; m3 = 1.0
        for _ in range(300):
            M = M1 + M2 + m3; a2 = (M*(P/365.25)**2)**(1/3); m3 = ap/a2*M
        f = m3/M; beta = f*(1 + 1/kk); lm = m3**4/(m3**4 + M1**4 + M2**4)
        print(f'  M1 {M1:.1f} M2 {M2:.2f}, |k| {kk:.2f}: m3 {m3:.2f} Msun (f {f:.2f}), beta needed {beta:.2f}; main-sequence light share (L ~ M^4) {lm:.2f}; '
              f'eclipses diluted x{1/(1 - min(beta, 0.99)):.1f}')
