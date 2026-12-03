"""R012 (TIC 339787086, 3.779 d): can an eccentric light-travel orbit fit its 48 eclipse times with a modest mass
function? A circular one needs 1.8-2.3 Msun (timing/r012-insector-output.txt); an eccentric orbit raises the
velocity near periastron for the same mass function, so a 67 km/s change might come cheaper. Fitted to
timing/r012-events.csv (errors with a 0.3-min floor): linear ephemeris, one secondary offset, and an Irwin (1952)
light-travel term with P3, e, omega, periastron time and amplitude, from a grid of starts over P3 = 100-3000 d and
e = 0-0.9. Reports the best chi2 and the mass function it needs. Needs numpy, pandas, scipy. Run from the repository root:
  python3 reviews/duet-findings/timing/r012_ecc_ltt.py > reviews/duet-findings/timing/r012-ecc-ltt-output.txt"""
import numpy as np, pandas as pd
from scipy.optimize import least_squares

e = pd.read_csv('reviews/duet-findings/timing/r012-events.csv')
t = e.btjd.values; y = e.oc_min.values; s = np.hypot(e.err_min.values, 0.3); sec = (e.kind == 'sec').values * 1.0
AU = 499.005 / 60


def ltt(p, t):
    P3, ec, w, Tp, A = p  # A = a12 sin i in AU
    M = 2 * np.pi * (t - Tp) / P3; E = M.copy()
    for _ in range(40):
        E = E - (E - ec * np.sin(E) - M) / (1 - ec * np.cos(E))
    nu = 2 * np.arctan2(np.sqrt(1 + ec) * np.sin(E / 2), np.sqrt(1 - ec) * np.cos(E / 2))
    return A * AU * ((1 - ec ** 2) / (1 + ec * np.cos(nu)) * np.sin(nu + w) + ec * np.sin(w))


def lin(r):
    B = np.column_stack([np.ones_like(t), (t - 2600) / 1000, sec])
    c, *_ = np.linalg.lstsq(B / s[:, None], r / s, rcond=None); return B @ c


def res(p):
    m = ltt(p, t); r = y - m; return (r - lin(r)) / s


def fm(p):
    return p[4] ** 3 / (p[0] / 365.25) ** 2


rows = []
for P3 in np.exp(np.linspace(np.log(100), np.log(3000), 22)):
    for ec in (0.0, 0.3, 0.6, 0.8, 0.9):
        for w in np.radians((0, 90, 180, 270)):
            for f in (0.0, 0.25, 0.5, 0.75):
                p0 = [P3, ec, w, 2600 + f * P3, 0.5]
                try:
                    r = least_squares(res, p0, bounds=([0.7 * P3, 0, -7, 1000, 0], [1.4 * P3, 0.95, 14, 6000, 30]), max_nfev=400)
                    rows.append((2 * r.cost, *r.x))
                except Exception:
                    pass
R = pd.DataFrame(rows, columns=['chi2', 'P3', 'e', 'w', 'Tp', 'A']); R['fm'] = R.A ** 3 / (R.P3 / 365.25) ** 2
print(f'R012: {len(t)} times; eccentric light travel, {len(R)} fits from a grid of starts; {len(t) - 8} degrees of freedom')
print('best fits:')
for _, q in R.assign(k=R.P3.round(0).astype(str) + R.e.round(2).astype(str)).sort_values('chi2').drop_duplicates(subset=['k']).head(8).iterrows():
    print(f'  chi2 {q.chi2:6.1f}: P3 {q.P3:7.1f} d, e {q.e:.2f}, a12 sin i {q.A:.2f} AU, mass function {q.fm:.2f} Msun')
print('lowest chi2 with mass function under a given value:')
for lim in (0.05, 0.1, 0.3, 0.5, 1.0, 2.0):
    q = R[R.fm < lim].sort_values('chi2').head(1)
    if len(q):
        q = q.iloc[0]; print(f'  f(m) < {lim}: chi2 {q.chi2:6.1f} (P3 {q.P3:.0f} d, e {q.e:.2f}, f(m) {q.fm:.3f})')
