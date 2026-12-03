"""R1842: Gaia DR4's epoch velocities against the fourth body that could cause the slow term in the eclipse times.

Data: triples/dr4-epoch-rv/R1842.csv (Gaia DR4 per-transit velocities of the bright tertiary, the star Gaia measures;
18 valid of 19). BTJD = obs_time_rv - 1802.5 (TCB days from J2010.0). The single-lined 280-d orbit is fitted with
P, K, sqrt(e) cos w, sqrt(e) sin w, periastron and a systemic velocity, then with the systemic velocity
  slope    a straight line in time,
  quad     a quadratic,
  P4 row   the systemic curve c d(delay4)/dt of each circular fourth-body orbit fitted to the eclipse times
           (expanded-search/r1842-fourth-body-rv.csv, delay4 = a4 sin 2 pi t/P4 + b4 cos 2 pi t/P4), at its own size
           and with its scale free.
A fourth body moves the whole triple, so its curve is in the tertiary's velocities; a magnetic cycle in the
contact pair moves none. Needs numpy, scipy, pandas. Run from the repository root; prints what is kept in
expanded-search/r1842-epoch-rv-output.txt.
"""
import numpy as np, pandas as pd
from scipy.optimize import least_squares

C_KMS = 299792.458
d = pd.read_csv('reviews/duet-findings/triples/dr4-epoch-rv/R1842.csv')
d = d[d.rv_validity_flag.astype(str).str.lower() == 'true']
t = d.obs_time_rv.values - 1802.5; v = d.radial_velocity.values; s = d.radial_velocity_error.values
F = pd.read_csv('reviews/duet-findings/expanded-search/r1842-fourth-body-rv.csv')
n = len(t)


def kepE(M, e):
    E = M.copy()
    for _ in range(40):
        E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    return E


def orbit(p, tt):
    P, K, sq, cq, tp = p
    e = min(sq * sq + cq * cq, 0.9); w = np.arctan2(sq, cq)
    E = kepE(2 * np.pi * (tt - tp) / P, e)
    nu = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))
    return K * (np.cos(nu + w) + e * np.cos(w))


def fit(B, fixed=0.0):
    best = None
    for tp0 in np.linspace(900, 1180, 8):
        def res(p):
            r = (v - fixed - orbit(p, t)) / s
            X = B / s[:, None]
            return r - X @ np.linalg.lstsq(X, r, rcond=None)[0]
        f = least_squares(res, [280.14, 22.3, 0.3 * np.sin(1.565), 0.3 * np.cos(1.565), tp0])
        c = float(np.sum(f.fun ** 2))
        if best is None or c < best[0]:
            best = (c, f.x)
    c, p = best
    r = v - fixed - orbit(p, t); X = B / s[:, None]
    coef = np.linalg.lstsq(X, r / s, rcond=None)[0]
    cov = np.linalg.inv(X.T @ X)
    return c, p, coef, np.sqrt(np.diag(cov))


one = np.ones((n, 1)); ty = (t - t.mean()) / 365.25
c0, p0, g0, _ = fit(one)
e0 = p0[2] ** 2 + p0[3] ** 2
print(f"{n} valid epochs, BTJD {t.min():.0f} to {t.max():.0f} (2014.9-2019.8), median error {np.median(s):.2f} km/s")
print(f"constant gamma: chi2 {c0:.2f} for {n - 6} dof; P {p0[0]:.2f} d, K {p0[1]:.2f} km/s, e {e0:.3f}, "
      f"w {np.degrees(np.arctan2(p0[2], p0[3])) % 360:.1f} deg, periastron BTJD {p0[4]:.1f}, gamma {g0[0]:.2f} km/s "
      f"(DR4: 280.14 d, 22.33 km/s, e 0.098, w 89.7 deg, periastron BTJD 1033.8)")
c1, _, g1, e1 = fit(np.column_stack([one, ty]))
print(f"linear gamma:   chi2 {c1:.2f} for {n - 7} dof; slope {g1[1]:+.2f} +- {e1[1]:.2f} km/s/yr "
      f"(2 sigma: {g1[1] - 2 * e1[1]:+.2f} to {g1[1] + 2 * e1[1]:+.2f})")
c2, _, g2, e2 = fit(np.column_stack([one, ty, ty ** 2]))
print(f"quadratic:      chi2 {c2:.2f} for {n - 8} dof; curvature {g2[2]:+.2f} +- {e2[2]:.2f} km/s/yr^2")
print("\nFourth-body systemic curves from the eclipse-time fits (fixed: no outer parameter free; scaled: size free):")
rows = []
for _, r in F.iterrows():
    w4 = 2 * np.pi / (r.P4_yr * 365.25)
    g = C_KMS * w4 * (r.a4_s * np.cos(w4 * t) - r.b4_s * np.sin(w4 * t)) / 86400
    cf = fit(one, fixed=g)[0]
    cs, _, gs, es = fit(np.column_stack([one, g]))
    rows.append(dict(P4_yr=r.P4_yr, timing_dchi2=r.dchi2_vs_cubic, m4_min=r.m4_min, gamma_range_obs=np.ptp(g),
                     chi2_fixed=cf, dchi2_fixed=cf - c0, chi2_scaled=cs, scale=gs[1], scale_err=es[1]))
R = pd.DataFrame(rows)
print(R.round(2).to_string(index=False))
ok = R[(R.timing_dchi2 <= 4) & (R.m4_min <= 1.0)]
print(f"\nFor the fourth bodies the eclipse times allow (delta chi2 <= 4, m4 <= 1 M_sun: P4 {ok.P4_yr.min():g}-{ok.P4_yr.max():g} yr) "
      f"the velocities give delta chi2 {ok.dchi2_fixed.min():+.1f} to {ok.dchi2_fixed.max():+.1f} against a constant gamma; "
      f"scale {ok.scale.min():+.2f} to {ok.scale.max():+.2f} (errors {ok.scale_err.min():.2f}-{ok.scale_err.max():.2f}); "
      f"rejected at delta chi2 > 9: {', '.join(f'{x:g}' for x in ok.P4_yr[ok.dchi2_fixed > 9]) or 'none'} yr.")
R.to_csv('reviews/duet-findings/expanded-search/r1842-epoch-rv.csv', index=False, float_format='%.4g')
