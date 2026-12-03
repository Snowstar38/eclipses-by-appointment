"""Eccentric light-travel orbits for the four 10-20 ppt systems whose two eclipses move together on a smooth curve
(timing/band10-ltt-output.txt): R1188, R1382, R1552 and R1238.
Data: timing/etv-sweep-band10-sectors.csv (sector means, primaries and secondaries together, each kind with its own
offset, errors with a 0.5-min floor). Model: line + light travel on an eccentric outer orbit (P, e, omega, periastron,
amplitude), started from a grid, and a profile of the best chi-square at fixed outer period; with the timed span
shorter than most allowed orbits, the best fit itself is often unbounded (e and P at their limits), and what the
epochs fix is the range of outer periods within delta chi2 9 with f(m3) <= 2 Msun. Gaia DR3's RUWE, parallax and
robust RV amplitude are from reviews/2026-12-01-opus-dr3-rv-census/dr3-rv-all.csv.
Needs numpy, pandas, scipy. Run from the repository root; prints what is kept in timing/band10-ecc-output.txt."""
import numpy as np, pandas as pd
from scipy.optimize import least_squares

OUT = 'reviews/duet-findings/timing/'
S = pd.read_csv(OUT + 'etv-sweep-band10-sectors.csv')
G = pd.read_csv('reviews/2026-12-01-opus-dr3-rv-census/dr3-rv-all.csv').drop_duplicates('review_id').set_index('review_id')
IDS = ['R1188', 'R1382', 'R1552', 'R1238']
AU_MIN = 499.004784 / 60


def kep(t, P, e, w, tp):
    M = 2 * np.pi * (t - tp) / P; E = M.copy()
    for _ in range(60): E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    nu = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))
    return (1 - e * e) / (1 + e * np.cos(nu)) * np.sin(nu + w) + e * np.sin(w)


for rid in IDS:
    d = S[S.review_id == rid].sort_values('btjd').reset_index(drop=True)
    t = d.btjd.values; y = d.oc_min.values; er = np.hypot(d.err_min.values, 0.5); g = (d.kind == 'sec').values.astype(float)
    n = len(d); span = t.max() - t.min()

    def res(p):
        P, e, w, tp, A = p[3], np.clip(p[4], 0, 0.95), p[5], p[6], p[7]
        return (y - (p[0] + p[1] * g + p[2] * (t - 3000) / 1000 + A * kep(t, P, e, w, tp))) / er
    best = None
    for P0 in np.exp(np.linspace(np.log(500), np.log(9000), 8)):
        for e0 in (0.1, 0.5):
            for w0 in (0.5, 2.6, 4.7):
                for tp0 in t.min() + P0 * np.array([0.0, 0.5]):
                    r = least_squares(res, [0, 0, 0, P0, e0, w0, tp0, 10.0], x_scale=[1, 1, 1, P0 / 20, 0.1, 0.5, P0 / 10, 5],
                                      bounds=([-np.inf] * 3 + [150, 0, -20, -1e5, -200], [np.inf] * 3 + [20000, 0.95, 20, 1e5, 200]))
                    if best is None or r.cost < best[0].cost: best = (r, P0)
    r = best[0]; p = r.x; c2 = 2 * r.cost; dof = n - 8
    J = r.jac; cov = np.linalg.pinv(J.T @ J) * max(c2 / max(dof, 1), 1); err = np.sqrt(np.diag(cov))
    P, e, A = p[3], p[4], abs(p[7]); a = A / AU_MIN; fm = a**3 / (P / 365.25)**2
    K = 2 * np.pi * a * 1.495978707e8 / (P * 86400) / np.sqrt(1 - e * e)
    # profile in P: best chi2 at fixed outer period
    prof = []
    for Pf in np.exp(np.linspace(np.log(400), np.log(20000), 30)):
        bb = None
        for e0 in (0.1, 0.6):
            for w0 in (0.5, 3.5):
                for tp0 in t.min() + Pf * np.array([0.0, 0.5]):
                    def rf(q): return res(np.r_[q[:3], Pf, q[3:]])
                    rr = least_squares(rf, [p[0], p[1], p[2], e0, w0, tp0, 10.0], x_scale=[1, 1, 1, 0.1, 0.5, Pf / 10, 5],
                                       bounds=([-np.inf] * 3 + [0, -20, -1e5, -200], [np.inf] * 3 + [0.95, 20, 1e5, 200]))
                    if bb is None or rr.cost < bb.cost: bb = rr
        q = bb.x; aa = abs(q[6]) / AU_MIN
        prof.append((Pf, 2 * bb.cost, aa**3 / (Pf / 365.25)**2))
    prof = np.array(prof); okp = prof[(prof[:, 1] <= c2 + 9) & (prof[:, 2] <= 2.0)]
    gg = G.loc[rid]
    print(f"{rid} (TIC {int(gg.tic)}, P {gg.eclipse_period_d} d): {n} sector means over {span / 365.25:.1f} yr")
    print(f"  eccentric light travel: chi2 {c2:.1f} for {dof}; P_out {P:.0f} +- {err[3]:.0f} d ({P / 365.25:.1f} yr), e {e:.2f} +- {err[4]:.2f}, "
          f"periastron BTJD {p[6]:.0f} +- {err[6]:.0f}, semi-amplitude {A:.1f} +- {err[7]:.1f} min")
    print(f"  a12 sin i {a:.2f} au, f(m3) {fm:.3f} M_sun" + (" (best fit at a bound: not a measurement)" if P > 19000 or e > 0.94 else f", systemic K {K:.1f} km/s"))
    if len(okp):
        print(f"  outer periods within delta chi2 9 and f(m3) <= 2 M_sun: {okp[:, 0].min():.0f}-{okp[:, 0].max():.0f} d "
              f"({okp[:, 0].min() / 365.25:.1f}-{okp[:, 0].max() / 365.25:.1f} yr), f(m3) {okp[:, 2].min():.3f}-{okp[:, 2].max():.3f}"
              + (" (unbounded above: the timed span is shorter than the orbit)" if okp[:, 0].max() > 15000 else ""))
    print(f"  Gaia DR3: RUWE {gg.ruwe:.2f}, parallax {gg.parallax:.3f} mas, robust RV amplitude {gg.rv_amplitude_robust:.1f} km/s "
          f"over {gg.rv_nb_transits:.0f} transits")
    print(flush=True)
