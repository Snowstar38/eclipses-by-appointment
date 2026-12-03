"""R1286 (TIC 257869041, 0.8235 d): the eclipse rate changes between TESS's 2021 and 2023 seasons, both eclipses
together, and Gaia DR3's Acceleration9 solution (43 sigma, with a large jerk) is tested as the same tertiary.

1. Per-season slopes. Every primary and secondary event time (triples/gaia-accel-sweep/R1286-events.csv, best product,
   TESS-SPOC sectors 42-44 and 70-71) is fitted per season with a line (one offset for the secondaries) and with a
   parabola. A slope in O - C is the pair's line-of-sight velocity relative to the mean ephemeris (v = c dO-C/dt), so the
   change in slope between seasons is a change in velocity that does not depend on the ephemeris.
2. Circular outer orbits matched exactly to Gaia (method of triples/gaia_accel9_timing.py: at each trial period one
   circular photocentre orbit reproduces Gaia's acceleration and jerk in RA and Dec; uniform sampling of the DR3 span
   stands in for Gaia's scan times). Its delay for a dark tertiary is fitted to every event time with an offset, a
   period, a secondary offset and either no scale (dark tertiary) or a free scale s; for a luminous tertiary the pair
   moves 1 / (1 - beta / B) times the photocentre (beta its light fraction, B = m3 / M), so s >= 1 means a tertiary
   lighter in light than in mass and s < 0 one that outshines its mass share. Errors per season are scaled to a
   reduced chi-square of 1 about the season's parabola.
3. Free circular light-travel fits to the times alone, for comparison.
Run from the repository root (NumPy, pandas):
  python3 reviews/duet-findings/triples/r1286_accel_timing.py > reviews/duet-findings/triples/r1286-accel-timing-output.txt
"""
import csv, math
import numpy as np, pandas as pd

D = 'reviews/duet-findings/triples/'
NSS = 'reviews/2026-12-01-opus-dr3-rv-census/dr3-nss_acceleration_astro.csv'
C_KMS = 299792.458; C_MIN_AU = 499.005 / 60
TAU = np.linspace(-136.1, 901.5, 600); TY = (TAU - 389.0) / 365.25
Q = np.vstack([np.ones_like(TY), TY, TY ** 2 / 2, TY ** 3 / 6]).T
QP = np.linalg.pinv(Q)[2:4]


def elements(A, B, F, G):
    u = (A * A + B * B + F * F + G * G) / 2; v = A * G - B * F
    a0 = math.sqrt(u + math.sqrt(max((u + v) * (u - v), 0.0)))
    i = math.acos(max(-1.0, min(1.0, v / a0 ** 2)))
    return a0, i, (math.atan2(B - F, A + G) + math.atan2(-B - F, A - G)) / 2


def m3_needed(a_au, Py, M12):
    m = np.exp(np.linspace(np.log(1e-3), np.log(1e4), 6000)); f = m ** 3 / (M12 + m) ** 2
    return float(np.interp(a_au ** 3 / Py ** 2, f, m, right=np.inf))


e = pd.read_csv(D + 'gaia-accel-sweep/R1286-events.csv'); e = e[e.best].sort_values('btjd')
t = e.btjd.values; y = e.oc_min.values; s0 = e.err_min.values; sec = (e.kind == 'sec').values * 1.0
seasons = [(2400, 2600, '2021 (sectors 42-44)'), (3150, 3300, '2023 (sectors 70-71)')]
s = s0.copy(); vel = []
print(f'R1286: {int((sec == 0).sum())} primary and {int(sec.sum())} secondary event times, BTJD {t.min():.0f}-{t.max():.0f}')
print('1. Per-season fits (slope in min per 100 d; velocity = c x slope, relative to the mean ephemeris):')
for lo, hi, name in seasons:
    m = (t > lo) & (t < hi); tm = t[m].mean(); u = (t[m] - tm) / 100
    out = []
    for d in (1, 2):
        A = np.column_stack([u ** k for k in range(d + 1)] + [sec[m]]); W = 1 / s0[m]
        c, *_ = np.linalg.lstsq(A * W[:, None], y[m] * W, rcond=None); r = (y[m] - A @ c) * W
        cov = np.linalg.inv((A * W[:, None]).T @ (A * W[:, None])); out.append((float(r @ r), m.sum() - A.shape[1], c, np.sqrt(np.diag(cov))))
    k = max(out[1][0] / out[1][1], 1.0); s[m] = s0[m] * math.sqrt(k)
    c1, e1 = out[0][2], out[0][3] * math.sqrt(k); c2, e2 = out[1][2], out[1][3] * math.sqrt(k)
    v = c1[1] * 60 / (100 * 86400) * C_KMS; ve = e1[1] * 60 / (100 * 86400) * C_KMS; vel.append((tm, v, ve))
    # pri-only and sec-only slopes
    ps = []
    for kk in (0, 1):
        mm = m & (sec == kk); A = np.column_stack([np.ones(mm.sum()), (t[mm] - tm) / 100]); W = 1 / s[mm]
        cc, *_ = np.linalg.lstsq(A * W[:, None], y[mm] * W, rcond=None); cv = np.linalg.inv((A * W[:, None]).T @ (A * W[:, None]))
        ps.append((cc[1], math.sqrt(cv[1, 1])))
    print(f'   {name}: {m.sum()} events, mean BTJD {tm:.0f}; line chi2 {out[0][0]:.1f} / {out[0][1]}, parabola {out[1][0]:.1f} / {out[1][1]} '
          f'(errors x {math.sqrt(k):.2f} after this); slope {c1[1]:+.2f} +- {e1[1]:.2f} (primaries {ps[0][0]:+.2f} +- {ps[0][1]:.2f}, '
          f'secondaries {ps[1][0]:+.2f} +- {ps[1][1]:.2f}); v = {v:+.1f} +- {ve:.1f} km/s; curvature {2 * c2[2]:+.1f} +- {2 * e2[2]:.1f} min per (100 d)^2 '
          f'= {2 * c2[2] * 60 / (1e4 * 86400) * C_KMS * 365.25:+.0f} +- {2 * e2[2] * 60 / (1e4 * 86400) * C_KMS * 365.25:.0f} km/s/yr')
dv = vel[1][1] - vel[0][1]; dve = math.hypot(vel[0][2], vel[1][2]); dt = (vel[1][0] - vel[0][0]) / 365.25
print(f'   change in line-of-sight velocity: {dv:+.1f} +- {dve:.1f} km/s over {dt:.2f} yr, a mean acceleration of {dv / dt:+.1f} km/s/yr')

r = {q['review_id']: q for q in csv.DictReader(open(NSS))}['R1286']; plx = float(r['parallax'])
g = np.array([float(r[k]) for k in ('accel_ra', 'deriv_accel_ra', 'accel_dec', 'deriv_accel_dec')])
gn, jn = np.hypot(g[0], g[2]), np.hypot(g[1], g[3])
print(f"\nGaia DR3 Acceleration9: g = ({g[0]:+.2f}, {g[2]:+.2f}) mas/yr^2, gdot = ({g[1]:+.2f}, {g[3]:+.2f}) mas/yr^3, significance "
      f"{float(r['significance']):.1f}, goodness of fit {float(r['goodness_of_fit']):.1f}; parallax {plx:.3f} mas")
print(f'   |g| = {gn:.2f} mas/yr^2 = {gn / plx:.2f} au/yr^2 = {gn / plx * 4.7405:.1f} km/s/yr on the sky; |gdot|/|g| = {jn / gn:.2f} /yr '
      f'(2 pi over that = {2 * math.pi / (jn / gn):.1f} yr); angle between g and gdot '
      f'{math.degrees(math.acos(np.dot(g[[0, 2]], g[[1, 3]]) / gn / jn)):.0f} deg')
print(f'   total acceleration with the TESS line-of-sight mean: about {math.hypot(gn / plx * 4.7405, dv / dt):.1f} km/s/yr '
      f'(different epochs: Gaia 2014.6-2017.4, TESS 2021-2023)')

x = (t - 2850) / 1000
Bm = np.column_stack([np.ones_like(x), x, sec]); W = 1 / s


def fit(model, scale=False):
    A = np.column_stack([Bm, model]) if scale else Bm
    c, *_ = np.linalg.lstsq(A * W[:, None], (y - (0 if scale else model)) * W, rcond=None)
    rr = (y - (0 if scale else model) - A @ c) * W
    return float(rr @ rr), (c[-1] if scale else 1.0)


c2lin = fit(np.zeros_like(y))[0]
A3 = np.column_stack([Bm, x ** 2, x ** 3]); c3, *_ = np.linalg.lstsq(A3 * W[:, None], y * W, rcond=None)
print(f'\n2. Linear ephemeris chi2 {c2lin:.1f} for {len(y) - 3} dof; cubic {float(np.sum(((y - A3 @ c3) * W) ** 2)):.1f}')
rows = []
for P in np.exp(np.linspace(np.log(150), np.log(12000), 500)):
    n = 2 * math.pi / (P / 365.25); cb = np.vstack([np.cos(n * TY), np.sin(n * TY)]); Mk = QP @ cb.T
    try:
        ra = np.linalg.solve(Mk, g[[0, 1]]); de = np.linalg.solve(Mk, g[[2, 3]])
    except np.linalg.LinAlgError:
        continue
    a0, inc, w = elements(de[0], ra[0], de[1], ra[1])
    a_au = a0 / plx; z = a_au * math.sin(inc) * np.sin(n * (t - 389.0) / 365.25 + w) * C_MIN_AU
    cd = min(fit(z)[0], fit(-z)[0]); cs, sc = fit(z, True)
    rows.append(dict(P_d=P, a_ph_mas=a0, i_deg=math.degrees(inc), ltt_semiamp_min=a_au * math.sin(inc) * C_MIN_AU,
                     m3_dark_1p6=m3_needed(a_au, P / 365.25, 1.6), chi2_dark=cd, chi2_scaled=cs, scale=sc))
R = pd.DataFrame(rows); R.to_csv(D + 'r1286-accel-timing.csv', index=False, float_format='%.4g')
b = R.loc[R.chi2_dark.idxmin()]
print(f'   dark tertiary (no free scale): best P {b.P_d:.0f} d, a_ph {b.a_ph_mas:.2f} mas, i {b.i_deg:.0f} deg, semi-amplitude '
      f'{b.ltt_semiamp_min:.2f} min, chi2 {b.chi2_dark:.1f}, dark m3 {b.m3_dark_1p6:.2f} Msun (1.6 Msun pair)')
ok = R[R.chi2_dark < b.chi2_dark + 25]
print(f'   within chi2 + 25 of that: P {ok.P_d.min():.0f}-{ok.P_d.max():.0f} d, dark m3 {ok.m3_dark_1p6.min():.2f}-{ok.m3_dark_1p6.max():.2f} Msun')
b2 = R.loc[R.chi2_scaled.idxmin()]
print(f'   free scale: best P {b2.P_d:.0f} d, scale {b2.scale:+.2f}, chi2 {b2.chi2_scaled:.1f} (Gaia semi-amplitude {b2.ltt_semiamp_min:.2f} min, '
      f'pair {abs(b2.scale) * b2.ltt_semiamp_min:.2f} min)')
for P0 in (200, 300, 400, 500, 600, 800, 1000, 1200, 1500, 2000, 3000, 5000):
    v = R.iloc[(R.P_d - P0).abs().idxmin()]
    print(f'      P {v.P_d:6.0f} d: a_ph {v.a_ph_mas:6.2f} mas, i {v.i_deg:3.0f}, semi-amp {v.ltt_semiamp_min:6.2f} min, dark m3 {v.m3_dark_1p6:6.2f}, '
          f'chi2 dark {v.chi2_dark:8.1f}, scaled {v.chi2_scaled:7.1f} (s {v.scale:+.2f})')

print('\n3. Free circular light travel (period, amplitude, phase free), lowest local minima:')
P = np.exp(np.linspace(np.log(60), np.log(6000), 5000)); ch = []
for p in P:
    nn = 2 * math.pi / p; A = np.column_stack([Bm, np.cos(nn * t), np.sin(nn * t)])
    c, *_ = np.linalg.lstsq(A * W[:, None], y * W, rcond=None); ch.append((float(np.sum(((y - A @ c) * W) ** 2)), math.hypot(c[3], c[4])))
ch = np.array(ch); mins = sorted([i for i in range(1, len(P) - 1) if ch[i, 0] < ch[i - 1, 0] and ch[i, 0] < ch[i + 1, 0]], key=lambda i: ch[i, 0])[:8]
for i in mins:
    Py = P[i] / 365.25; a = ch[i, 1] / C_MIN_AU; fm = a ** 3 / Py ** 2
    print(f'   P3 {P[i]:7.1f} d: chi2 {ch[i, 0]:7.1f}, semi-amplitude {ch[i, 1]:5.2f} min (a12 sin i {a:.2f} au, mass function {fm:.3f} Msun)')
