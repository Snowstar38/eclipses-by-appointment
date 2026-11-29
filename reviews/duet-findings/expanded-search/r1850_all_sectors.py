"""R1850 (TIC 360951739, 1.313 d): eclipse times in every TESS sector on MAST's public bucket (timing machinery of
timing/ruwe_all_sectors.py: sectors 11-12, 38-39, 65-66 TESS-SPOC and 93 QLP), and a scan of the outer period of a
circular light-travel orbit over 150-8,000 d with primaries and secondaries sharing one delay (linear ephemeris,
a fixed secondary offset, sine and cosine at each trial period). Gaia DR3 has an astrometric 'Orbital' solution
at 910.1 d on the same source, found independently of the timing. Needs numpy, pandas, astropy. Run from the
repository root; prints to expanded-search/r1850-all-sectors-output.txt and writes r1850-all-sectors-times.csv."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'timing'))
import ruwe_all_sectors as R

GAIA_P3 = 910.147
OUT = 'reviews/duet-findings/expanded-search/'
ev, eph = R.run('R1850', 360951739, 1.31259733, sec_min=15, durs=(0.04, 0.06, 0.08, 0.1))
b = ev[ev.best].copy()
b[['sector', 'product', 'kind', 'cycle', 'btjd', 'err_d', 'oc_min', 'err_min']].round(7).to_csv(OUT + 'r1850-all-sectors-times.csv', index=False)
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
for P3 in np.geomspace(150, 8000, 4000):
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
txt = '\n'.join(L); print(txt); open(OUT + 'r1850-all-sectors-output.txt', 'w').write(txt + '\n')
