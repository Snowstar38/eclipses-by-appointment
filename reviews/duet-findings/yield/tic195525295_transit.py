"""TIC 195525295: a transit model of the conjunction-A dips on Gaia's orbit.
The companion (k = R2/R1) crosses a quadratically limb-darkened giant (u1 = 0.55, u2 = 0.15, a 4,400 K giant in the TESS
band; small-planet approximation with the exact overlap area at the limb) on Gaia's Keplerian orbit: e = 0.352 +- 0.020,
omega = 251.4 +- 4.7 deg, a from Kepler's law at M1 = 1.4 Msun (scaled as M^(1/3)) and M2 from Gaia's mass function.
Free: t0 (one conjunction), P, R1, b, k; each event gets its own quadratic baseline over +-3 d (solved linearly).
SAP_FLUX on 30-min bins (yield/tic195525295_events.py loads them); sector 82's event is dropped (scattered light: its
background and centroids move with the dip, see the events table). A grid in b gives the R1 that each impact parameter needs,
and the b = 0 and b = 0.7 fits are repeated over 60 draws of e, omega and M1 (1.0-1.8 Msun).
Needs numpy, scipy, astropy. Run from the repository root; prints to yield/tic195525295-transit-output.txt."""
import sys, numpy as np
from scipy.optimize import least_squares
sys.path.insert(0, 'reviews/duet-findings/yield')
import tic195525295_events as E

G = 6.674e-11; MSUN = 1.989e30; RSUN = 6.957e8; DAY = 86400.0
K1 = 10.8127; PG, PGE = 26.014886, 0.007286; EG, EGE = 0.35169, 0.02046; WG, WGE = 251.439, 4.739
U1, U2 = 0.55, 0.15


def m2_of(M1, P, e):
    f = P * DAY * (K1 * 1e3) ** 3 * (1 - e * e) ** 1.5 / (2 * np.pi * G) / MSUN
    M2 = 0.1
    for _ in range(80): M2 = (f * (M1 + M2) ** 2) ** (1 / 3)
    return M2


def a_of(M1, M2, P):
    return ((G * (M1 + M2) * MSUN * (P * DAY) ** 2) / (4 * np.pi ** 2)) ** (1 / 3) / RSUN


def sky(t, t0, P, e, w, inc):
    """projected separation (units of a) and whether the companion is in front, t0 = time of conjunction A"""
    nu0 = np.pi / 2 - w
    E0 = 2 * np.arctan(np.sqrt((1 - e) / (1 + e)) * np.tan(nu0 / 2)); M0 = E0 - e * np.sin(E0)
    M = M0 + 2 * np.pi * (t - t0) / P
    Ea = M.copy()
    for _ in range(30): Ea = Ea - (Ea - e * np.sin(Ea) - M) / (1 - e * np.cos(Ea))
    nu = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(Ea / 2), np.sqrt(1 - e) * np.cos(Ea / 2))
    r = (1 - e * e) / (1 + e * np.cos(nu))
    X = -r * np.cos(nu + w); Y = -r * np.sin(nu + w) * np.cos(inc); Z = r * np.sin(nu + w) * np.sin(inc)
    return np.hypot(X, Y), Z > 0


def deficit(z, k):
    """fractional flux lost, z = centre separation in units of R1"""
    I = lambda r: 1 - U1 * (1 - np.sqrt(np.clip(1 - r * r, 0, 1))) - U2 * (1 - np.sqrt(np.clip(1 - r * r, 0, 1))) ** 2
    norm = 1 - U1 / 3 - U2 / 6
    out = np.zeros_like(z)
    full = z <= 1 - k; part = (z > 1 - k) & (z < 1 + k)
    out[full] = k * k * I(z[full]) / norm
    zp = z[part]
    k0 = np.arccos(np.clip((k * k + zp * zp - 1) / (2 * k * zp), -1, 1)); k1 = np.arccos(np.clip((1 - k * k + zp * zp) / (2 * zp), -1, 1))
    area = (k * k * k0 + k1 - 0.5 * np.sqrt(np.clip(4 * zp * zp - (1 + zp * zp - k * k) ** 2, 0, None))) / np.pi
    out[part] = area * I(np.clip(zp, 0, 1 - k / 2)) / norm      # limb intensity taken at the overlap
    return out


def data():
    lcs = [E.load(s) for s in E.SECT if s != 82]
    ev = []
    for L in lcs:
        t = L['t']
        for n in range(-1, 80):
            tc = E.TA + n * E.P
            m = np.abs(t - tc) < 3.0
            if m.sum() > 100 and np.sum(np.abs(t - tc) < 0.7) > 20:
                ev.append((n, t[m], L['SAP_FLUX'][m]))
    return ev


def resid(p, ev, e, w, M1, ret=False):
    t0, P, R1, b, k = p
    M2 = m2_of(M1, P, e); a = a_of(M1, M2, P)
    rc = (1 - e * e) / (1 + e * np.sin(w))             # separation at conjunction A in units of a
    inc = np.arccos(np.clip(b * R1 / (a * rc), 0, 1))
    out, models = [], []
    for n, t, y in ev:
        d, front = sky(t, t0 + n * P, P, e, w, inc)
        mod = -deficit(d * a / R1, k) * front
        x = t - (t0 + n * P); A = np.vstack([np.ones_like(x), x, x * x]).T
        c, *_ = np.linalg.lstsq(A, y - mod, rcond=None)
        r = y - mod - A @ c
        out.append(r); models.append((t, y - A @ c, mod))
    return (np.concatenate(out), models, a, M2, inc) if ret else np.concatenate(out)


def fit(ev, e, w, M1, b=None, p0=None):
    p0 = p0 if p0 is not None else [E.TA, PG, 4.6, 0.4, 0.05]
    if b is None:
        best = None
        for b0, R0 in ((0.1, 4.6), (0.4, 5.0), (0.65, 6.0)):      # several starts: b and R1 trade off
            q = list(p0); q[2], q[3] = R0, b0
            f = least_squares(resid, q, args=(ev, e, w, M1), bounds=([E.TA - 1, PG - 0.1, 1.0, 0.0, 0.01], [E.TA + 1, PG + 0.1, 15, 1.1, 0.2]))
            if best is None or f.cost < best.cost: best = f
        return best
    g = lambda q: resid([q[0], q[1], q[2], b, q[3]], ev, e, w, M1)
    f = least_squares(g, [p0[0], p0[1], p0[2], p0[4]], bounds=([E.TA - 1, PG - 0.1, 1.0, 0.01], [E.TA + 1, PG + 0.1, 15, 0.2]))
    return f


def main():
    ev = data()
    print('events used:', [n for n, _, _ in ev])
    w = np.radians(WG)
    f = fit(ev, EG, w, 1.4)
    r, models, a, M2, inc = resid(f.x, ev, EG, w, 1.4, ret=True)
    s = np.std(r); J = f.jac; cov = np.linalg.inv(J.T @ J) * s * s; err = np.sqrt(np.diag(cov))
    names = ['t0 (BTJD)', 'P (d)', 'R1 (Rsun)', 'b', 'k']
    print('best fit at Gaia e, omega and M1 = 1.4 Msun (M2 = %.3f Msun, a = %.2f Rsun, i = %.2f deg), rms %.3f ppt per 30 min:' % (M2, a, np.degrees(inc), s * 1e3))
    for nm, v, er in zip(names, f.x, err): print(f'  {nm:10s} {v:.5f} +- {er:.5f}')
    print('  R2 = k R1 = %.3f Rsun' % (f.x[4] * f.x[2]))
    chi_null = sum(np.sum((y - np.polyval(np.polyfit(t - t.mean(), y, 2), t - t.mean())) ** 2) for _, t, y in ev) / s ** 2
    print('  chi2 gain over baselines alone: %.0f' % (chi_null - np.sum(r ** 2) / s ** 2))
    print('  Gaia P = %.5f +- %.5f; TESS - Gaia = %.1f sigma' % (PG, PGE, (f.x[1] - PG) / PGE))
    # depth of the model at mid-transit and total duration
    tt = np.linspace(f.x[0] - 1.5, f.x[0] + 1.5, 6001)
    d, fr = sky(tt, f.x[0], f.x[1], EG, w, inc); mod = deficit(d * a / f.x[2], f.x[4]) * fr
    inn = tt[mod > 0]
    print('  model depth %.2f ppt, T14 %.1f h; Gaia conjunction A predicted at %.3f, fitted %.3f' % (mod.max() * 1e3, (inn.max() - inn.min()) * 24, E.TA, f.x[0]))
    print('\nR1 needed at fixed b (Gaia e, omega, M1 = 1.4):')
    for b in [0.0, 0.2, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]:
        g = fit(ev, EG, w, 1.4, b=b, p0=f.x)
        print('  b = %.1f: R1 = %.2f Rsun, k = %.4f, chi2 - best = %.1f' % (b, g.x[2], g.x[3], (np.sum(g.fun ** 2) - np.sum(f.fun ** 2)) / s ** 2))
    rng = np.random.default_rng(3)
    # minimum radius: b = 0, over the draws
    print('\nover 60 draws of e, omega (Gaia errors) and M1 (1.0-1.8 Msun):')
    for bb, lab in ((0.0, 'smallest the duration allows'), (0.7, 'largest within chi2 + 9')):
        v = []
        for _ in range(60):
            e = np.clip(rng.normal(EG, EGE), 0, 0.9); ww = np.radians(rng.normal(WG, WGE)); M1 = rng.uniform(1.0, 1.8)
            v.append(fit(ev, e, ww, M1, b=bb, p0=f.x).x[2])
        print('  R1 at b = %.1f (%s): median %.2f, 5-95%%: %.2f-%.2f Rsun' % (bb, lab, np.median(v), *np.percentile(v, [5, 95])))
    print('  TIC radius 4.42 Rsun; from Gaia G, parallax and BP-RP (yield/fresh_band_yield.py) 4.80 Rsun')


if __name__ == '__main__':
    main()
