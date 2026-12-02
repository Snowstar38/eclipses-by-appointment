"""R1549: is the timing's outer eccentricity (0.61) really in tension with Gaia's (0.41)?

Times: R1549's eclipses in triples/orbital-timing-events.csv (best product, clipped as there), with a linear ephemeris
and a per-sector secondary offset as in triples/orbital_timing.py. Every model is fitted with Gaia DR3's P2, T_p, e2
as priors, and the printed 'moved' values are each element's shift in Gaia's sigmas.
Models of the eclipse-time delay (Borkovits et al. 2016, inner orbit circular):
  D      A (nu - M + e sin nu)                                      leading coplanar dynamical term
  D|e    D with e2 held at Gaia's value
  D+LT   D plus light travel on Gaia's photocentre orbit (shape from A, B, F, G), free scale s
  D+Q    D plus the mutual-inclination (quadrupole) term B [sin(2nu + 2g) + e sin(nu + 2g) + e/3 sin(3nu + 2g)], free B, g
  D+LT+Q both
Needs numpy, scipy. Run from the repository root:
  python3 reviews/duet-findings/triples/r1549_eccentricity.py > reviews/duet-findings/triples/r1549-eccentricity-output.txt"""
import csv
import numpy as np, pandas as pd
from scipy.optimize import least_squares

NSS = 'reviews/2026-12-01-opus-dr3-rv-census/dr3-nss_two_body_orbit.csv'
AU_D = 499.004784 / 86400
e = pd.read_csv('reviews/duet-findings/triples/orbital-timing-events.csv'); e = e[e.review_id == 'R1549'].reset_index(drop=True)
t = e.btjd.values; y = e.oc_min.values; s = e.err_min.values; w = 1 / s**2
cols = [np.ones_like(t), e.cycle.values.astype(float)]
sgn = np.where(e.kind == 'sec', 0.5, -0.5)
cols += [sgn * (e.sector.values == k) for k in sorted(e.sector.unique()) if ((e.sector == k) & (e.kind == 'sec')).any() and ((e.sector == k) & (e.kind == 'pri')).any()]
X = np.array(cols).T

x = next(r for r in csv.DictReader(open(NSS)) if r['review_id'] == 'R1549' and r['nss_solution_type'] == 'Orbital')
g_ = lambda k: float(x[k])
A_, B_, F_, G_ = (g_(k + '_thiele_innes') for k in 'abfg')
u = (A_ * A_ + B_ * B_ + F_ * F_ + G_ * G_) / 2; v = A_ * G_ - B_ * F_; a0 = np.sqrt(u + np.sqrt((u + v) * (u - v)))
inc = np.arccos(np.clip(v / a0**2, -1, 1)); om = (np.arctan2(B_ - F_, A_ + G_) + np.arctan2(-B_ - F_, A_ - G_)) / 2
amp = a0 / g_('parallax') * np.sin(inc) * AU_D * 1440
pri = np.array([g_('period'), 389.0 + g_('t_periastron'), g_('eccentricity')]); sig = np.array([g_('period_error'), g_('t_periastron_error'), g_('eccentricity_error')])


def anom(P, Tp, ee):
    M = 2 * np.pi * (t - Tp) / P; M = (M + np.pi) % (2 * np.pi) - np.pi; E = M.copy()
    for _ in range(80): E = E - (E - ee * np.sin(E) - M) / (1 - ee * np.cos(E))
    return M, 2 * np.arctan2(np.sqrt(1 + ee) * np.sin(E / 2), np.sqrt(1 - ee) * np.cos(E / 2))


def delay(q, kind):
    P, Tp, ee = q[0], q[1], np.clip(q[2], 0, 0.95); M, nu = anom(P, Tp, ee); k = 4
    d = q[3] * (nu - M + ee * np.sin(nu))
    if 'LT' in kind:
        d = d + q[k] * amp * (1 - ee * ee) / (1 + ee * np.cos(nu)) * np.sin(nu + om); k += 1
    if '+Q' in kind:
        B, gg = q[k], q[k + 1]
        d = d + B * (np.sin(2 * nu + 2 * gg) + ee * np.sin(nu + 2 * gg) + ee / 3 * np.sin(3 * nu + 2 * gg))
    return d


def resid(q, kind):
    yy = y - delay(q, kind); c, *_ = np.linalg.lstsq(X * np.sqrt(w)[:, None], yy * np.sqrt(w), rcond=None); return yy - X @ c


def fit(kind):
    best = None
    extra = [[]]
    if 'LT' in kind: extra = [[s0] for s0 in (-3, 0, 3)]
    if '+Q' in kind: extra = [ex + [b, gg] for ex in extra for b in (-5, 5) for gg in np.linspace(0, np.pi, 4, endpoint=False)]
    for ex in extra:
        for A0 in (20, -20):
            q0 = np.r_[pri, A0, ex]
            def f(q):
                qq = q.copy()
                if kind == 'D|e': qq[2] = pri[2]
                return np.r_[resid(qq, kind) * np.sqrt(w), (qq[:3] - pri) / sig]
            L = least_squares(f, q0, x_scale='jac')
            if best is None or L.cost < best.cost: best = L
    q = best.x.copy()
    if kind == 'D|e': q[2] = pri[2]
    chi = np.sum(resid(q, kind)**2 * w); dof = len(y) - X.shape[1] - len(q)
    cov = np.linalg.pinv(best.jac.T @ best.jac) * max(chi / dof, 1)
    return q, cov, chi, dof


print(f"R1549: {len(y)} eclipses; Gaia DR3 Orbital P2 {pri[0]:.2f} +- {sig[0]:.2f} d, T_p {pri[1]:.1f} +- {sig[1]:.1f} BTJD, e2 {pri[2]:.3f} +- {sig[2]:.3f}; "
      f"photocentre light-travel semi-amplitude {amp:.2f} min")
res = {}
for kind in ('D', 'D|e', 'D+LT', 'D+Q', 'D+LT+Q'):
    q, cov, chi, dof = fit(kind); res[kind] = (q, chi, dof)
    err = np.sqrt(np.diag(cov)); mv = (q[:3] - pri) / sig
    line = (f"  {kind:7s} chi2 {chi:8.1f} ({dof} dof, reduced {chi / dof:5.2f}): P2 {q[0]:.2f} +- {err[0]:.2f}, e2 {q[2]:.3f} +- {err[2]:.3f}, "
            f"A {q[3]:+.1f} +- {err[3]:.1f} min; Gaia elements moved P {mv[0]:+.1f}, T_p {mv[1]:+.1f}, e {mv[2]:+.1f} sigma")
    k = 4
    if 'LT' in kind: line += f"; LT scale s {q[k]:+.2f} +- {err[k]:.2f}"; k += 1
    if '+Q' in kind: line += f"; B {q[k]:+.2f} +- {err[k]:.2f} min, g {np.degrees(q[k + 1]) % 180:.0f} deg"
    print(line)
    if kind != 'D|e':
        e2, se = q[2], err[2]
        print(f"          e2 timing - Gaia: {(e2 - pri[2]) / np.hypot(se, sig[2]):+.1f} sigma (combined errors)")
c0 = res['D'][1]
for kind in ('D|e', 'D+LT', 'D+Q', 'D+LT+Q'):
    print(f"  delta chi2 {kind} vs D: {res[kind][1] - c0:+.1f} for {res[kind][2] - res['D'][2]:+d} dof")
