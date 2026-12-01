"""R968 (TIC 288407480, 4.082 d): an eccentric light-travel orbit for its eclipse times.
Sector means of primaries and secondaries from etv-sweep-candidates.csv (37 TESS sectors, 2019.6-2024.9; errors with a
0.2 min floor), fitted with a linear ephemeris, a secondary offset and a Keplerian light-travel term (outer period
P_out, e, omega, periastron time, semi-amplitude), profiled over P_out; also a circular orbit and a parabola for
comparison. Needs numpy, pandas, scipy. Run from the repository root:
  python3 reviews/duet-findings/timing/r968_ltt.py > reviews/duet-findings/timing/r968-ltt-output.txt
"""
import numpy as np, pandas as pd
from scipy.optimize import least_squares

d = pd.read_csv('reviews/duet-findings/timing/etv-sweep-candidates.csv'); d = d[d.review_id == 'R968']
t0 = (d.year.values - 2022) * 365.25
y = np.concatenate([d.pri_oc_min.values, d.sec_oc_min.values]); tt = np.concatenate([t0, t0])
e = np.hypot(np.concatenate([d.pri_err_min.values, d.sec_err_min.values]), 0.2)
sec = np.r_[np.zeros(len(t0)), np.ones(len(t0))]


def kep(M, ec):
    E = M.copy()
    for _ in range(40):
        E = E - (E - ec * np.sin(E) - M) / (1 - ec * np.cos(E))
    return E


def ltt(x, P, ec, w, tp, A):
    E = kep(np.mod(2 * np.pi * (x - tp) / P, 2 * np.pi), ec)
    nu = 2 * np.arctan2(np.sqrt(1 + ec) * np.sin(E / 2), np.sqrt(1 - ec) * np.cos(E / 2))
    return A * ((1 - ec ** 2) / (1 + ec * np.cos(nu)) * np.sin(nu + w) + ec * np.sin(w))


def fit(P, circ=False):
    best = None
    for ec in ((0.0,) if circ else (0.2, 0.5, 0.8)):
        for w in (0.0, 1.6, 3.1, 4.7):
            for tp in np.linspace(-P / 2, P / 2, 4, endpoint=False):
                def f(p):
                    ee = 0.0 if circ else p[3]
                    return (y - (p[0] + p[1] * tt / 365.25 + p[2] * sec + ltt(tt, P, ee, p[4], p[5], p[6]))) / e
                r = least_squares(f, [0, 0, 0, ec, w, tp, 8], bounds=([-1e3, -1e3, -10, 0, -10, -1e5, 0], [1e3, 1e3, 10, 0.95, 20, 1e5, 300]))
                c = np.sum(r.fun ** 2)
                if best is None or c < best[0]:
                    best = (c, r.x)
    return best


x = tt / 365.25
A = np.vstack([np.ones_like(x), x, x ** 2, sec]).T / e[:, None]
c, *_ = np.linalg.lstsq(A, y / e, rcond=None)
print(f'{len(y)} sector means (37 primary, 37 secondary). Parabola: chi2 {np.sum((y/e - A@c)**2):.1f} for {len(y)-4}')
dof = len(y) - 7
prof = []
for P in np.exp(np.linspace(np.log(1000), np.log(12000), 14)):
    cc, p = fit(P)
    ci, _ = fit(P, circ=True)
    prof.append((P, cc, p, ci))
    print(f'  P_out {P:7.0f} d ({P/365.25:4.1f} yr): eccentric chi2 {cc:7.1f} (e {p[3]:.2f}, semi-amplitude {p[6]:.1f} min); circular {ci:7.1f}', flush=True)
m = min(q[1] for q in prof); s = max(1, m / dof)
ok = [q for q in prof if q[1] < m + 4 * s]
b = min(prof, key=lambda q: q[1])
print(f'\neccentric light-travel orbit: best chi2 {m:.1f} for {dof} (reduced {m/dof:.2f}) at P_out {b[0]:.0f} d, e {b[2][3]:.2f}, '
      f'semi-amplitude {b[2][6]:.1f} min; P_out within scaled delta chi2 4: {min(q[0] for q in ok):.0f}-{max(q[0] for q in ok):.0f} d, '
      f'e {min(q[2][3] for q in ok):.2f}-{max(q[2][3] for q in ok):.2f}, semi-amplitude {min(q[2][6] for q in ok):.1f}-{max(q[2][6] for q in ok):.1f} min')
for P, cc, p, ci in ok:
    a12 = p[6] * 60 / 499.0                               # au (a12 sin i)
    fm = a12 ** 3 / (P / 365.25) ** 2                     # Msun
    print(f'   P_out {P:6.0f} d: a12 sin i {a12:.2f} au, mass function {fm:.3f} Msun')

# forecast for TESS's return (tess-point: sectors 117-121, about 2027.3-2027.6), against the line through 2019-2024
xl = np.vstack([np.ones_like(x), x, sec]).T / e[:, None]
cl, *_ = np.linalg.lstsq(xl, y / e, rcond=None)
print('\nforecast O - C (min) against the 2019-2024 linear ephemeris, primaries, at 2027.3 and 2027.6:')
for P, cc, p, ci in ok[::3] + [ok[-1]]:
    f = lambda yr: p[0] + p[1] * (yr - 2022) + ltt(np.array([(yr - 2022) * 365.25]), P, p[3], p[4], p[5], p[6])[0] - (cl[0] + cl[1] * (yr - 2022))
    print(f'   P_out {P:6.0f} d (e {p[3]:.2f}): {f(2027.3):+6.1f}, {f(2027.6):+6.1f}')
