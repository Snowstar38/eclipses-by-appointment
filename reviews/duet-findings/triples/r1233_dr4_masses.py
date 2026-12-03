"""R1233 (TIC 141247648, 4.476 d): Gaia DR4's 1,462-d astrometric orbit in the eclipse times and in the epoch
radial velocities, and the three masses that follow.

Timing: the TESS-SPOC sector means of timing/etv-sweep-band30-sectors.csv (primaries and secondaries, 2019-2024).
The DR4 Orbital solution (triples/dr4-batch2-orbits.csv) fixes P, e, omega and the periastron time; a linear
ephemeris, a secondary offset and the light-travel amplitude A (signed) are free:
    delay(t) = A (1 - e cos E) sin(nu + omega).
A > 0: the eclipsing pair moves as the body whose omega DR4 gives; A < 0: the pair is that body's companion.
RVs: the DR4 epoch velocities (triples/dr4-epoch-rv/R1233.csv, BTJD = obs_time_rv - 1802.5), fitted on the same
orbit with K and gamma free. DR4's SB1 solution of the same source has omega within 22 deg of the astrometric one,
so omega here is the measured star's, and the sign of A says whether that star is the eclipsing pair.
Masses: a12 sin i = |A| c from the timing, a3 sin i = K P sqrt(1 - e^2) / 2 pi from the RVs, i from DR4, then
Kepler's third law; the photocentre's semi-major axis then gives the light fraction of the measured star.
Errors by Monte Carlo over A, K (both scaled by their fits' reduced chi2 when above 1), P, e and i.
Needs numpy, pandas. Run from the repository root:
  python3 reviews/duet-findings/triples/r1233_dr4_masses.py > reviews/duet-findings/triples/r1233-dr4-masses-output.txt"""
import numpy as np, pandas as pd
D = 'reviews/duet-findings/'
REF = 936.875          # DR4 t_periastron counts from J2017.5 = BTJD 936.875
AU_S = 499.004784
AU_KM = 1.495978707e8


def kep(t, P, e, tp):
    M = 2 * np.pi * (t - tp) / P; E = M.copy()
    for _ in range(80):
        E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    nu = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))
    return E, nu


def delay(t, P, e, w, tp):
    E, nu = kep(t, P, e, tp); return (1 - e * np.cos(E)) * np.sin(nu + w)


def vel(t, P, e, w, tp):
    E, nu = kep(t, P, e, tp); return np.cos(nu + w) + e * np.cos(w)


def lsq(cols, y, er):
    A = np.vstack(cols).T; W = 1 / er
    c, *_ = np.linalg.lstsq(A * W[:, None], y * W, rcond=None)
    chi = np.sum(((y - A @ c) / er) ** 2); C = np.linalg.inv((A * W[:, None]).T @ (A * W[:, None]))
    return c, chi, C


orb = pd.read_csv(D + 'triples/dr4-batch2-orbits.csv')
o = orb[(orb.review_id == 'R1233') & (orb.solution_type == 'Orbital')].iloc[0]
sb = orb[(orb.review_id == 'R1233') & (orb.solution_type == 'SB1')].iloc[0]
ms = pd.read_csv(D + 'triples/dr4-batch2-masses.csv').set_index('review_id').loc['R1233']
P, e, w, tp, inc = o.period_d, o.eccentricity, np.radians(o.arg_periastron_deg), REF + o.t_periastron_gaia_d, np.radians(o.inclination_deg)
phot = o.semi_major_axis_mas / o.parallax_mas
print(f'R1233: DR4 Orbital P {P:.1f} +- {o.period_err_d:.1f} d, e {e:.3f} +- {o.eccentricity_err:.3f}, omega {o.arg_periastron_deg:.1f} deg, '
      f'periastron BTJD {tp:.1f} +- {o.t_periastron_err_d:.1f}, i {o.inclination_deg:.2f} deg, significance {o.significance:.0f}; '
      f'photocentre {o.semi_major_axis_mas:.3f} mas at parallax {o.parallax_mas:.3f} mas = {phot:.3f} au')
print(f'        DR4 SB1 of the same source: P {sb.period_d:.0f} +- {sb.period_err_d:.0f} d, e {sb.eccentricity:.2f}, omega {sb.arg_periastron_deg:.0f} deg, K {sb.k1_kms:.1f} +- {sb.k1_err_kms:.1f} km/s')

tm = pd.read_csv(D + 'timing/etv-sweep-band30-sectors.csv'); tm = tm[tm.review_id == 'R1233']
t, y, er, sec = tm.btjd.values, tm.oc_min.values, tm.err_min.values, (tm.kind == 'sec').values.astype(float)
base = [np.ones_like(t), (t - t.mean()) / 365.25, sec]
_, chi_lin, _ = lsq(base, y, er)
c, chi, C = lsq(base + [delay(t, P, e, w, tp) / 60], y, er); dof = len(t) - 4
sA = np.sqrt(C[3, 3] * max(1, chi / dof)); A = c[3]
print(f'\nTiming ({len(t)} sector means, {int(sec.sum())} of them secondaries, BTJD {t.min():.0f}-{t.max():.0f}): line chi2 {chi_lin:.0f} for {len(t) - 3}')
print(f'  DR4 orbit, amplitude free: chi2 {chi:.1f} for {dof}, A {A:+.0f} +- {sA:.0f} s, a12 sin i {abs(A) / AU_S:.3f} +- {sA / AU_S:.3f} au')
for lab, kw in [('periastron free', 'tp'), ('period free', 'P')]:
    best = None
    for d in (np.arange(-200, 201, 1.0) if kw == 'tp' else np.arange(-150, 151, 1.0)):
        sh = delay(t, P, e, w, tp + d) if kw == 'tp' else delay(t, P + d, e, w, tp)
        cc, ch, _ = lsq(base + [sh / 60], y, er)
        if best is None or ch < best[0]:
            best = (ch, d, cc[3])
    print(f'  {lab}: best shift {best[1]:+.0f} d (DR4 error {o.t_periastron_err_d if kw == "tp" else o.period_err_d:.0f} d), chi2 {best[0]:.1f}, A {best[2]:+.0f} s')
res = y - lsq(base + [delay(t, P, e, w, tp) / 60], y, er)[0] @ np.vstack(base + [delay(t, P, e, w, tp) / 60])
for k in range(len(t)):
    print(f'    {tm.kind.values[k]} s{tm.sector.values[k]:>3} BTJD {t[k]:7.1f}  O-C {y[k]:+6.2f} +- {er[k]:.2f} min  residual {res[k]:+5.2f}')

rv = pd.read_csv(D + 'triples/dr4-epoch-rv/R1233.csv'); rv = rv[rv.rv_validity_flag.astype(str).str.lower() == 'true']
tr, v, ev = rv.obs_time_rv.values - 1802.5, rv.radial_velocity.values, rv.radial_velocity_error.values
cr, chr_, Cr = lsq([np.ones_like(tr), vel(tr, P, e, w, tp)], v, ev); dofr = len(v) - 2
K, sK = cr[1], np.sqrt(Cr[1, 1] * max(1, chr_ / dofr))
chi_const = np.sum(((v - np.average(v, weights=ev ** -2)) / ev) ** 2)
print(f'\nEpoch RVs ({len(v)} valid, BTJD {tr.min():.0f}-{tr.max():.0f}, median error {np.median(ev):.1f} km/s): constant chi2 {chi_const:.0f} for {len(v) - 1}')
print(f'  DR4 orbit, K free: K {K:+.2f} +- {sK:.2f} km/s, gamma {cr[0]:.2f} km/s, chi2 {chr_:.1f} for {dofr} (residual rms '
      f'{np.std(v - cr[0] - K * vel(tr, P, e, w, tp)):.1f} km/s)')
fr = np.linspace(1 / 60, 1 / 0.4, 40000); r0 = v - cr[0] - K * vel(tr, P, e, w, tp)
pk = min((lsq([np.ones_like(tr), np.sin(2 * np.pi * f * tr), np.cos(2 * np.pi * f * tr)], r0, ev)[1], f) for f in fr)
ph = 2 * np.pi * tr / 4.476072; ci, chi_in, Ci = lsq([np.ones_like(tr), np.sin(ph), np.cos(ph)], r0, ev)
print(f'  residuals at the 4.476-d eclipse period: semi-amplitude {np.hypot(ci[1], ci[2]):.1f} km/s, chi2 {chi_in:.1f} '
      f'(from {np.sum((r0 / ev) ** 2):.1f}); the best of 40,000 trial periods in 0.4-60 d reaches {pk[0]:.1f} at {1 / pk[1]:.3f} d, '
      f'so no inner orbit is seen')

print(f'\nSign: A is {"negative" if A < 0 else "positive"} and K {"positive" if K > 0 else "negative"}, so the eclipsing pair moves '
      f'{"opposite to" if A * K < 0 else "with"} the star whose spectrum Gaia measured.')
rng = np.random.default_rng(1)
n = 200000
As = np.abs(rng.normal(A, sA, n)); Ks = np.abs(rng.normal(K, sK, n)); Ps = rng.normal(P, o.period_err_d, n)
es = rng.normal(e, o.eccentricity_err, n); ii = np.radians(rng.normal(o.inclination_deg, 0.30, n))
a12 = As / AU_S / np.sin(ii); a3 = Ks * Ps * 86400 * np.sqrt(1 - es ** 2) / (2 * np.pi) / AU_KM / np.sin(ii)
Mt = (a12 + a3) ** 3 / (Ps / 365.25) ** 2; m12 = Mt * a3 / (a12 + a3); m3 = Mt * a12 / (a12 + a3)
f3 = (phot + a12) / (a12 + a3)            # photocentre = f3 a3 - (1 - f3) a12, measured star's light fraction f3
q = lambda x: f'{np.median(x):.3f} (+{np.percentile(x, 84) - np.median(x):.3f} / -{np.median(x) - np.percentile(x, 16):.3f})'
print(f'  a12 = {q(a12)} au (timing), a3 = {q(a3)} au (RVs), a = {q(a12 + a3)} au')
print(f'  total mass {q(Mt)} Msun: eclipsing pair m12 {q(m12)}, measured star m3 {q(m3)}; mass ratio m3/m12 {q(m3 / m12)}')
print(f'  photocentre {phot:.3f} au -> measured star\'s G-band light fraction {q(f3)}, pair/measured-star flux ratio {q((1 - f3) / f3)}')
print(f'  Gaia DR4 NssMasses ({ms.combination_method}): m1 {ms.m1:.3f} ({ms.m1_lower:.3f}-{ms.m1_upper:.3f}), '
      f'm2 {ms.m2:.3f} ({ms.m2_lower:.3f}-{ms.m2_upper:.3f}), flux ratio {ms.fluxratio:.3f} ({ms.fluxratio_lower:.3f}-{ms.fluxratio_upper:.3f})')
print(f'  undiluted depths of the 38.3 and 8.2 ppt eclipses with the pair at {np.median(1 - f3):.2f} of the light: '
      f'{38.34 / np.median(1 - f3):.0f} and {8.19 / np.median(1 - f3):.0f} ppt')

print('\nForecast on the DR4 orbit with the fitted amplitude (minutes, on the fit\'s linear ephemeris):')
cfull = lsq(base + [delay(t, P, e, w, tp) / 60], y, er)[0]
for yr, btjd in [('late 2026 (sector 110)', 4340.0), ('mid 2027 (about sector 121)', 4640.0), ('early 2028 (about sector 127)', 4805.0)]:
    print(f'  BTJD {btjd:.0f} {yr}: {cfull[0] + cfull[1] * (btjd - t.mean()) / 365.25 + cfull[3] * delay(np.array([btjd]), P, e, w, tp)[0] / 60:+.1f} min')
