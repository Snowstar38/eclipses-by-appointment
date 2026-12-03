"""R1571 (TIC 459969365, 9.0066 d): is its 473.8-d timing sawtooth the dynamical delay of a close eccentric tertiary?

Times: timing/r1571-events.csv (from timing/r1571_ltt_test.py), without the two sector-26 QLP events whose errors
exceed 10 min (they alone make the 12-min rms quoted by r1571_ltt_test.py's template). Each model has a
linear ephemeris for the primaries and its own offset and slope for the secondaries (the eclipse interval drifts,
timing/r1571-interval-output.txt). Delay models (Borkovits et al. 2016, inner orbit circular):
  LT     light travel on an eccentric outer orbit (amplitude, omega free)
  D      A (nu - M + e sin nu)                                         leading coplanar dynamical term
  D+Q    D plus the mutual-inclination term B [sin(2nu + 2g) + e sin(nu + 2g) + e/3 sin(3nu + 2g)]
  D+Q+LT both, light travel with the outer omega tied to g's frame left free
m3/M123 >= A 2 pi P2 / P1^2 (1 - e2^2)^1.5 (coplanar; larger for inclined orbits). chi2 is quoted with the formal
errors and with a floor that brings the best model's reduced chi2 to 1.
Needs numpy, pandas, scipy. Run from the repository root:
  python3 reviews/duet-findings/timing/r1571_dynamical.py > reviews/duet-findings/timing/r1571-dynamical-output.txt"""
import numpy as np, pandas as pd
from scipy.optimize import least_squares

e = pd.read_csv('reviews/duet-findings/timing/r1571-events.csv')
print(f'dropped: {(e.err_min >= 10).sum()} events with errors of 10 min or more (sector 26 QLP, {e.err_min[e.err_min >= 10].round(1).tolist()} min)')
e = e[e.err_min < 10].reset_index(drop=True)
t = e.btjd.values; y = e.oc_min.values; s0 = e.err_min.values; P1 = 9.006620
sec = (e.kind == 'sec').values.astype(float)
X = np.array([np.ones_like(t), (t - 2700) / 365.25, sec, sec * (t - 2700) / 365.25]).T


def anom(P, Tp, ee):
    M = 2 * np.pi * (t - Tp) / P; M = (M + np.pi) % (2 * np.pi) - np.pi; E = M.copy()
    for _ in range(100): E = E - (E - ee * np.sin(E) - M) / (1 - ee * np.cos(E))
    return M, 2 * np.arctan2(np.sqrt(1 + ee) * np.sin(E / 2), np.sqrt(1 - ee) * np.cos(E / 2))


NPAR = {'LT': 5, 'D': 4, 'D+Q': 6, 'D+Q+LT': 8}


def delay(q, kind):
    P, Tp, ee = q[0], q[1], np.clip(q[2], 0, 0.97); M, nu = anom(P, Tp, ee)
    if kind == 'LT':
        return q[3] * (1 - ee * ee) / (1 + ee * np.cos(nu)) * np.sin(nu + q[4])
    d = q[3] * (nu - M + ee * np.sin(nu))
    if 'Q' in kind:
        B, g = q[4], q[5]
        d = d + B * (np.sin(2 * nu + 2 * g) + ee * np.sin(nu + 2 * g) + ee / 3 * np.sin(3 * nu + 2 * g))
    if 'LT' in kind and kind != 'LT':
        d = d + q[6] * (1 - ee * ee) / (1 + ee * np.cos(nu)) * np.sin(nu + q[7])
    return d


def resid(q, kind, s):
    w = 1 / s; yy = y - delay(q, kind)
    c, *_ = np.linalg.lstsq(X * w[:, None], yy * w, rcond=None)
    return (yy - X @ c) * w


def fit(kind, s):
    best = None
    for P in (473.0, 473.8, 474.6):
        for ee in (0.5, 0.7, 0.8):
            for A in (-30, 30):
                for g in (0, 1.5, 3, 4.5):
                    q0 = [P, 2148.0, ee, A] + {'LT': [g], 'D': [], 'D+Q': [5, g], 'D+Q+LT': [5, g, 3, g]}[kind]
                    q0 = q0[:NPAR[kind]]
                    r = least_squares(resid, q0, args=(kind, s), x_scale='jac', max_nfev=4000)
                    if best is None or r.cost < best.cost: best = r
                    if kind == 'D': break
    J = best.jac; cov = np.linalg.pinv(J.T @ J)
    return best.x, np.sqrt(np.diag(cov)), 2 * best.cost


def mfrac(q):
    ee = np.clip(q[2], 0, 0.97); return abs(q[3]) / 1440 * 2 * np.pi * q[0] / P1**2 * (1 - ee**2)**1.5


print(f'{len(t)} eclipses ({int(sec.sum())} secondaries), BTJD {t.min():.0f}-{t.max():.0f}; median error {np.median(s0):.2f} min')
res = {}
for kind in ('LT', 'D', 'D+Q', 'D+Q+LT'):
    res[kind] = fit(kind, s0)
fl = 0.0
qb = res['D+Q'][0]
for _ in range(30):
    r = resid(qb, 'D+Q', np.hypot(s0, fl)); dof = len(t) - 4 - NPAR['D+Q']
    fl = fl * np.sqrt(max(np.sum(r**2) / dof, 1e-6)) if fl > 0 else 1.0
print(f'floor that brings D+Q to reduced chi2 1 with its formal-error solution: {fl:.2f} min\n')
sf = np.hypot(s0, fl)
for kind in ('LT', 'D', 'D+Q', 'D+Q+LT'):
    q, err, c2 = res[kind]; qf, ef, c2f = fit(kind, sf)
    dof = len(t) - 4 - NPAR[kind]
    line = f'{kind:7s} formal chi2 {c2:9.0f} for {dof}; with floor chi2 {c2f:7.1f}, BIC {c2f + (NPAR[kind] + 4) * np.log(len(t)):7.1f}'
    line += f'\n        P2 {qf[0]:.2f} +- {ef[0]:.2f} d, periastron BTJD {qf[1]:.1f} +- {ef[1]:.1f}, e2 {qf[2]:.3f} +- {ef[2]:.3f}'
    if kind == 'LT':
        line += f', A_LT {qf[3]:+.1f} +- {ef[3]:.1f} min'
    else:
        line += f', A {qf[3]:+.1f} +- {ef[3]:.1f} min -> m3/M123 >= {mfrac(qf):.2f}'
    if 'Q' in kind: line += f', B {qf[4]:+.1f} +- {ef[4]:.1f} min (|B|/A {abs(qf[4] / qf[3]):.2f}), g {np.degrees(qf[5]) % 180:.0f} deg'
    if kind == 'D+Q+LT': line += f', light travel {qf[6]:+.1f} +- {ef[6]:.1f} min'
    rm = resid(qf, kind, sf) * sf
    line += f'\n        residuals: rms {np.std(rm):.2f} min, robust rms {1.4826 * np.median(np.abs(rm - np.median(rm))):.2f} min'
    print(line)
    res[kind + 'f'] = (qf, ef, c2f)
q = res['D+Qf'][0]
r = resid(q, 'D+Q', sf) * sf
M, nu = anom(q[0], q[1], np.clip(q[2], 0, 0.97)); ph = ((t - q[1]) / q[0]) % 1
print(f'\nD+Q residual rms {np.std(r):.2f} min; within 0.05 of periastron {np.std(r[(ph < 0.05) | (ph > 0.95)]):.2f} min, elsewhere {np.std(r[(ph >= 0.05) & (ph <= 0.95)]):.2f} min')
# what the masses mean: tertiary and outer separation for a pair of 1.0-2.5 Msun
for M12 in (1.0, 1.5, 2.0, 2.5):
    f = mfrac(q); m3 = f / (1 - f) * M12; a2 = ((M12 + m3) * (q[0] / 365.25)**2)**(1 / 3)
    lt = a2 * m3 / (M12 + m3) * 499.0 / 60 * np.sqrt(1 - q[2]**2 * 0)  # a12 (au) x light minutes per au
    print(f'  pair {M12:.1f} Msun: m3 >= {m3:.2f} Msun, a2 {a2:.2f} au, periastron {a2 * (1 - q[2]):.2f} au, pair a1 {(M12 * (P1 / 365.25)**2)**(1/3):.3f} au; '
          f'light-travel semi-amplitude of the pair at most {lt:.1f} min')
# stability (Mardling & Aarseth 2001) for coplanar prograde
for M12 in (1.0, 2.0):
    f = mfrac(q); qo = f / (1 - f)
    rc = 2.8 * ((1 + qo) * (1 + q[2]) / np.sqrt(1 - q[2]))**0.4 * (1 - 0.3 * 0 / 180)
    aout_ain = (q[0] / P1)**(2 / 3) * ((1 + f / (1 - f)))**(1 / 3)
    print(f'  Mardling-Aarseth: a2(1 - e2)/a1 = {aout_ain * (1 - q[2]):.2f} against a critical {rc:.2f} (pair {M12:.1f} Msun, q_out {qo:.2f})')
fc = np.linspace(4000, 4800, 9)
tt = t
t = fc; M_, nu_ = anom(q[0], q[1], np.clip(q[2], 0, 0.97))
d = delay(q, 'D+Q'); t = tt
print('\nD+Q forecast (delay term only, min; the linear ephemeris is the fit\'s own):')
for a, b in zip(fc, d): print(f'  BTJD {a:.0f}: {b:+.1f}')
