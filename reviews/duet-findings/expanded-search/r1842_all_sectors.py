"""R1842 (TIC 240075581, 0.366 d): eclipse times in every TESS sector on MAST's public bucket (timing machinery of
timing/ruwe_all_sectors.py: every sector with a usable product), and a scan of the outer period of a
circular light-travel orbit over 40-3,000 d with primaries and secondaries sharing one delay (linear ephemeris,
a fixed secondary offset, sine and cosine at each trial period). Gaia DR3 has an astrometric 'Orbital' solution
at 281.1 d on the same source, found independently of the timing. Needs numpy, pandas, astropy, scipy. Run from the
repository root; prints to expanded-search/r1842-all-sectors-output.txt and writes r1842-all-sectors-times.csv."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'timing'))
import ruwe_all_sectors as R

GAIA_P3 = 281.108
OUT = 'reviews/duet-findings/expanded-search/'
ev, eph = R.run('R1842', 240075581, 0.36586113, sec_min=15, durs=(0.02, 0.03, 0.04, 0.06))
b = ev[ev.best].copy()
b[['sector', 'product', 'kind', 'cycle', 'btjd', 'err_d', 'oc_min', 'err_min']].round(7).to_csv(OUT + 'r1842-all-sectors-times.csv', index=False)
t = b.btjd.values; n = b.cycle.values + np.where(b.kind == 'sec', 0.5, 0); s = b.err_d.values * 86400
g = (b.kind == 'sec').values.astype(float)


def fit(cols):
    A = np.vstack([np.ones_like(t), n, g] + cols).T; W = 1 / s ** 2
    C = np.linalg.inv(A.T @ (A * W[:, None])); c = C @ (A.T @ (W * t * 86400)); r = t * 86400 - A @ c
    return float(np.sum(W * r ** 2)), c, C, r


L = []
sm = R.sector_means(ev)
L.append(f"{len(t)} eclipse times ({int((b.kind == 'pri').sum())} primaries) in sectors {sorted(b.sector.unique())}; "
         f"sector-mean O-C from the linear ephemeris (min): " +
         ', '.join(f"s{int(r.sector)} {r.kind} {r.oc_min:+.2f}±{r.err_min:.2f}" for r in sm.itertuples()))
c_lin = fit([])[0]; c_q = fit([n ** 2])[0]
L.append(f"linear ephemeris chi2 {c_lin:.0f} for {len(t) - 3}; quadratic {c_q:.0f}")
res = []
for P3 in np.geomspace(40, 3000, 6000):
    w = 2 * np.pi * t / P3; c2, c, _, _ = fit([np.sin(w), np.cos(w)]); res.append((c2, P3, np.hypot(c[3], c[4])))
res = np.array(res); i = int(np.argmin(res[:, 0])); chib, P3b, Ab = res[i]
scale = chib / (len(t) - 5)
ok = res[res[:, 0] < chib + 4 * scale]
far = res[np.abs(np.log(res[:, 1] / P3b)) > 0.15]; j = int(np.argmin(far[:, 0]))
L.append(f"light-travel scan: best outer period {P3b:.1f} d (chi2 {chib:.0f} for {len(t) - 5}, reduced {scale:.2f}); within "
         f"delta chi2 < 4 after scaling by the reduced chi2: {ok[:, 1].min():.0f}-{ok[:, 1].max():.0f} d; next-best minimum {far[j, 1]:.0f} d "
         f"(delta chi2 {far[j, 0] - chib:.1f}, {(far[j, 0] - chib) / scale:.1f} scaled)")
w = 2 * np.pi * t / GAIA_P3; c2, c, C, r = fit([np.sin(w), np.cos(w)])
A = np.hypot(c[3], c[4]); eA = np.sqrt(C[3, 3] * scale)
a = A / 499.005; f = a ** 3 / (GAIA_P3 / 365.25) ** 2
m = np.linspace(0.01, 5, 50000)
mins = {M: m[np.argmin(np.abs(m ** 3 / (M + m) ** 2 - f))] for M in (1.0, 1.5, 2.0)}
L.append(f"at Gaia's {GAIA_P3:.1f} d: chi2 {c2:.0f}; semi-amplitude {A:.0f} ± {eA:.0f} s, a12 sin i {a:.2f} au, f(m3) {f:.3f} Msun; "
         f"m3 >= " + ', '.join(f"{v:.2f} Msun for a {M:.1f} Msun pair" for M, v in mins.items()))
b['res'] = r
L.append("residuals from the Gaia-period fit, sector medians (s): " + ', '.join(
    f"s{int(k[0])} {k[1]} {v:+.0f}" for k, v in b.groupby(['sector', 'kind']).res.median().items()))
txt = '\n'.join(L); print(txt); open(OUT + 'r1842-all-sectors-output.txt', 'w').write(txt + '\n')

# eccentric light-travel orbit (SciPy): outer period free, and fixed at Gaia's
from scipy.optimize import least_squares


def kep(M, e):
    E = M.copy()
    for _ in range(30): E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    return E


def ltte(P3, e, w, tp, A):
    E = kep(np.mod(2 * np.pi * (t - tp) / P3, 2 * np.pi), e)
    nu = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))
    return A * ((1 - e ** 2) / (1 + e * np.cos(nu)) * np.sin(nu + w) + e * np.sin(w))


def chi_ecc(p):
    y = t * 86400 - ltte(*p); X = np.vstack([np.ones_like(t), n, g]).T; W = 1 / s ** 2
    c = np.linalg.solve(X.T @ (X * W[:, None]), X.T @ (W * y)); return (y - X @ c) / s


E = []
for e0 in (0.05, 0.2, 0.4):
    for w0 in np.linspace(0, 2 * np.pi, 6, endpoint=False):
        for k in range(4):
            r = least_squares(lambda q: chi_ecc(q), [P3b, e0, w0, 2000 + k * P3b / 4, Ab], bounds=([200, 0, -10, 1000, 0], [400, 0.9, 10, 4000, 3000]))
            E.append((False, 2 * r.cost, r.x))
            r = least_squares(lambda q: chi_ecc([GAIA_P3, *q]), [e0, w0, 2000 + k * GAIA_P3 / 4, Ab], bounds=([0, -10, 1000, 0], [0.9, 10, 4000, 3000]))
            E.append((True, 2 * r.cost, np.r_[GAIA_P3, r.x]))
fr = min((x for x in E if not x[0]), key=lambda x: x[1]); fx = min((x for x in E if x[0]), key=lambda x: x[1])
L2 = [f"eccentric light-travel orbit, period free: P3 {fr[2][0]:.2f} d, e {fr[2][1]:.2f}, semi-amplitude {fr[2][4]:.0f} s, chi2 {fr[1]:.0f} for {len(t) - 8}",
      f"eccentric, period fixed at Gaia's {GAIA_P3:.1f} d: e {fx[2][1]:.2f}, semi-amplitude {fx[2][4]:.0f} s, chi2 {fx[1]:.0f} "
      f"(delta chi2 {fx[1] - fr[1]:.0f}, {(fx[1] - fr[1]) / (fr[1] / (len(t) - 8)):.0f} scaled)"]
print('\n'.join(L2)); open(OUT + 'r1842-all-sectors-output.txt', 'a').write('\n'.join(L2) + '\n')
