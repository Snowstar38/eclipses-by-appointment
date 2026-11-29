"""The release's two fitted heartbeat amplitudes against the equilibrium tide, and TIC 438089101's Gaia RVs.

(1) Expected Kumar et al. (1995) amplitude S = alpha q (R1/a)^3 / 1.5 (alpha 1.06, Morris 1985; the form of
    reviews/2026-11-05-heartbeat-438089101/lib.py and s4_eclipse.py), m2 from Gaia's mass function at the
    fitted inclination, against the fitted S, for HD 193389 (fit in s3a_out.txt) and TIC 438089101 (s3_fit).
    TIC 438089101's radius is recomputed from its DR3 parallax over the paper's temperature interval.
(2) TIC 438089101's Gaia robust RV amplitude against what 23 epochs of Gaia's own orbit plus noise give;
    the per-epoch scatter follows from radial_velocity_error = sqrt(pi/2N) sigma + 0.11 km/s (DR3, Grvs <= 12).
(3) Robust amplitude / 2 K1 for the 585 SB1 targets with a gaia_source row anywhere in the release.
Run from the repository root: python3 reviews/duet-findings/heartbeats/tide_scale.py
Needs numpy and pandas. Writes tide-scale-output.txt here.
"""
import glob, json, os
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
out = open(os.path.join(HERE, 'tide-scale-output.txt'), 'w')
say = lambda *a: (print(*a), print(*a, file=out))
GF = 1.0361e-7
ALPHA = 0.15*(15 + 0.30)*(1 + 0.25)/(3 - 0.30)

def m2_of(f, m1, s3):
    lo, hi = 0.0, 30.0
    for _ in range(100):
        mid = 0.5*(lo + hi); lo, hi = (mid, hi) if mid**3/(m1 + mid)**2*s3 < f else (lo, mid)
    return lo

def S_exp(P, e, K, i, m1, r1):
    m2 = m2_of(GF*(1 - e*e)**1.5*K**3*P, m1, np.sin(np.radians(i))**3)
    a = 215.032*((m1 + m2)*(P/365.25)**2)**(1/3)
    return ALPHA*(m2/m1)*(r1/a)**3/1.5, m2, a

def bc_g(t):  # Andrae et al. 2018, 4000-8000 K
    d = t - 5772.0
    return 6.000e-02 + 6.731e-05*d - 6.647e-08*d**2 + 2.859e-11*d**3 - 7.197e-15*d**4

def kep_nu(M, e):
    E = M.copy()
    for _ in range(60): E = E - (E - e*np.sin(E) - M)/(1 - e*np.cos(E))
    return 2*np.arctan2(np.sqrt(1 + e)*np.sin(E/2), np.sqrt(1 - e)*np.cos(E/2))

say('(1) fitted against expected equilibrium-tide amplitude')
say('  HD 193389 (TIC 51223058): Gaia P 20.79663, e 0.3555, K1 33.39; fitted S 4.39e-3 at i 37.7 (s3a_out.txt); '
    'yield-model radius 11.4 Rsun (heartbeat-yield.csv)')
for m1 in (2.5, 3.5, 4.5):
    for r1 in (9.5, 11.4, 13.0):
        s, m2, a = S_exp(20.79663, 0.3555, 33.385, 37.7, m1, r1)
        say(f'    M1 {m1} R1 {r1:5.2f}: m2 {m2:.2f}, a {a:5.1f}, expected {s:.2e}, fitted/expected {4.39e-3/s:4.2f}')
g = json.load(open('reviews/2026-11-05-heartbeat-438089101/gaia.json'))
G, plx = float(g['src']['phot_g_mean_mag']), float(g['src']['parallax'])
say(f'  TIC 438089101: Gaia P 4.800815, e 0.2742, K1 31.90 +- 4.28; fitted S 2.53e-3 at i 60.7, diluted by 1/1.369 (s4_out.txt); '
    f'TIC radius 3.25 Rsun rests on DR2 parallax 0.622 mas and 11,991 K; DR3 parallax {plx:.3f} mas')
for ebv in (0.10, 0.15, 0.20):
    for teff in (6800, 7100, 7700):
        L = 10**((4.74 - (G + 5*np.log10(plx/100) - 2.74*ebv + bc_g(teff)))/2.5); R = np.sqrt(L)*(5772/teff)**2
        s, m2, a = S_exp(4.800815, 0.2742, 31.905, 60.7, 2.0, R)
        say(f'    E(B-V) {ebv:.2f} Teff {teff}: L {L:5.1f}, R1 {R:4.2f} Rsun; at M1 2.0 fitted/expected {2.53e-3/(s/1.369):4.2f}')

say('(2) TIC 438089101 Gaia RVs')
P, e, w = float(g['period']), float(g['eccentricity']), np.radians(float(g['arg_periastron']))
K, Ke = float(g['semi_amplitude_primary']), float(g['semi_amplitude_primary_error'])
N, eps, amp = int(g['src']['rv_nb_transits']), float(g['src']['radial_velocity_error']), float(g['src']['rv_amplitude_robust'])
sig_tot = (eps - 0.11)/np.sqrt(np.pi/(2*N))
v = K*(np.cos(kep_nu(np.linspace(0, 2*np.pi, 200001)[:-1], e) + w) + e*np.cos(w)); sorb = v.std()
sn = np.sqrt(max(sig_tot**2 - sorb**2, 0))
say(f'  {N} epochs; epoch scatter {sig_tot:.1f} km/s from radial_velocity_error; the orbit alone gives {sorb:.1f}, so noise {sn:.1f}; '
    f'K1 error x sqrt(N/2) gives {Ke*np.sqrt(N/2):.1f}')
say(f'  the scatter caps K1 at {sig_tot/(sorb/K):.1f} km/s with no noise at all; 2 K1 = {2*K:.1f}; robust amplitude {amp:.1f}')
rng = np.random.default_rng(1)
for s_ in (0.0, sn, Ke*np.sqrt(N/2)):
    R = np.array([np.ptp(K*(np.cos(kep_nu(rng.uniform(0, 2*np.pi, N), e) + w) + e*np.cos(w)) + rng.normal(0, s_, N)) for _ in range(20000)])
    say(f'  noise {s_:4.1f} km/s: simulated robust amplitude median {np.median(R):5.1f} (16-84% {np.percentile(R, 16):.1f}-{np.percentile(R, 84):.1f}); '
        f'P(>= {amp:.1f}) {np.mean(R >= amp):.3f}')

say('(3) robust amplitude / 2 K1 across the release\'s SB1 targets')
src = {}
def walk(o):
    if isinstance(o, dict):
        if 'rv_amplitude_robust' in o and 'source_id' in o: yield o
        for x in o.values(): yield from walk(x)
    elif isinstance(o, list):
        for x in o: yield from walk(x)
for f in sorted(glob.glob('reviews/**/*.json', recursive=True)):
    try: d = json.load(open(f))
    except Exception: continue
    for r in walk(d):
        if r.get('rv_amplitude_robust') not in (None, ''): src.setdefault(str(r['source_id']), float(r['rv_amplitude_robust']))
m = pd.read_csv('reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv', dtype={'source_id': str})
frames = [m]
for f in glob.glob('reviews/**/*nss*.csv', recursive=True):
    try:
        x = pd.read_csv(f, dtype={'source_id': str}, low_memory=False)
        if {'source_id', 'nss_solution_type', 'semi_amplitude_primary'} <= set(x.columns): frames.append(x)
    except Exception: pass
n = pd.concat([x[['source_id', 'nss_solution_type', 'semi_amplitude_primary']] for x in frames]).drop_duplicates('source_id')
n = n[(n.nss_solution_type == 'SB1') & n.source_id.isin(src)].copy()
n['ratio'] = n.source_id.map(src)/(2*n.semi_amplitude_primary)
say(f'  {len(n)} SB1 targets: median {n.ratio.median():.2f}, 16-84% {n.ratio.quantile(.16):.2f}-{n.ratio.quantile(.84):.2f}, max {n.ratio.max():.2f}; '
    f'TIC 438089101 {amp/(2*K):.2f}')
