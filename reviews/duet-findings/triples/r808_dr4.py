"""R808 (TIC 357128110, 58.24 d, one eclipse per orbit): Gaia DR4's AstroSpectroSB1 orbit of the eclipsing pair
itself against the eclipses.

DR4 elements and masses from triples/dr4-batch2-orbits.csv and dr4-batch2-masses.csv (t_periastron counts from
J2017.5 = BTJD 936.875). The two conjunctions fall where nu + omega = 90 deg (the measured star behind) and 270 deg
(in front); omega belongs to the measured, brighter star. Their times, separations r = a (1 - e^2) / (1 + e cos nu)
and projected separations r cos i are compared with the TESS eclipses: the linear ephemeris of the TESS-SPOC primary
times in timing/ltt-candidates-events.csv (best product per sector), carried to DR4's periastron epoch.
Uncertainties by Monte Carlo over DR4's P, T_p, e, omega and i (independent; DR4's correlations not used).
Needs numpy, pandas. Run from the repository root:
  python3 reviews/duet-findings/triples/r808_dr4.py > reviews/duet-findings/triples/r808-dr4-output.txt"""
import numpy as np, pandas as pd
D = 'reviews/duet-findings/'
REF = 936.875
RSUN_AU = 0.00465047
o = pd.read_csv(D + 'triples/dr4-batch2-orbits.csv').query("review_id == 'R808'").iloc[0]
m = pd.read_csv(D + 'triples/dr4-batch2-masses.csv').set_index('review_id').loc['R808']
ev = pd.read_csv(D + 'timing/ltt-candidates-events.csv').query("review_id == 'R808' and best and kind == 'pri'")
c = np.polyfit(ev.cycle.values, ev.btjd.values, 1, w=1 / ev.err_d.values)
Pe, T0 = c
print(f'R808 DR4 AstroSpectroSB1: P {o.period_d:.4f} +- {o.period_err_d:.4f} d, e {o.eccentricity:.3f} +- {o.eccentricity_err:.3f}, '
      f'omega {o.arg_periastron_deg:.1f} +- {o.arg_periastron_err_deg:.1f} deg, periastron BTJD {REF + o.t_periastron_gaia_d:.2f} +- {o.t_periastron_err_d:.2f}, '
      f'i {o.inclination_deg:.2f} deg, K1 {o.k1_kms:.1f} km/s; masses {m.m1:.2f} + {m.m2:.2f} Msun, G flux ratio {m.fluxratio:.3f}')
print(f'TESS primaries: {len(ev)} sectors, BTJD {ev.btjd.min():.0f}-{ev.btjd.max():.0f}, linear P {Pe:.5f} d '
      f'(DR4 differs by {(o.period_d - Pe) / o.period_err_d:+.1f} sigma); DR3 SB1 had e 0.425 +- 0.092')

rng = np.random.default_rng(3); n = 100000
P = rng.normal(o.period_d, o.period_err_d, n); tp = REF + rng.normal(o.t_periastron_gaia_d, o.t_periastron_err_d, n)
e = rng.normal(o.eccentricity, o.eccentricity_err, n); w = np.radians(rng.normal(o.arg_periastron_deg, o.arg_periastron_err_deg, n))
inc = np.radians(rng.normal(o.inclination_deg, 1.0, n))
a = ((m.m1 + m.m2) * (o.period_d / 365.25) ** 2) ** (1 / 3)


def t_of_nu(nu, P, e, tp):
    E = 2 * np.arctan2(np.sqrt(1 - e) * np.sin(nu / 2), np.sqrt(1 + e) * np.cos(nu / 2))
    return tp + P / (2 * np.pi) * (E - e * np.sin(E))


q = lambda x: f'{np.median(x):.3f} (+{np.percentile(x, 84) - np.median(x):.3f} / -{np.median(x) - np.percentile(x, 16):.3f})'
for lab, ang in [('measured star behind (nu + omega = 90)', np.pi / 2), ('measured star in front (nu + omega = 270)', 3 * np.pi / 2)]:
    nu = ang - w
    tc = t_of_nu(nu, P, e, tp)
    k = np.round((np.median(tc) - T0) / Pe)
    dt = (tc - (T0 + k * Pe)) % Pe
    dt = np.where(dt > Pe / 2, dt - Pe, dt)
    r = (1 - e ** 2) / (1 + e * np.cos(nu))
    print(f'  {lab}: BTJD {np.median(tc):.2f}, {q(dt)} d from the TESS eclipse ephemeris carried back {int(k)} cycles; '
          f'separation {q(r * a / RSUN_AU)} Rsun, projected {q(r * a * np.abs(np.cos(inc)) / RSUN_AU)} Rsun (a {a / RSUN_AU:.1f} Rsun)')
ph = (t_of_nu(3 * np.pi / 2 - w, P, e, tp) - t_of_nu(np.pi / 2 - w, P, e, tp)) / P % 1
print(f'  phase of the second conjunction after the eclipse: {q(ph)}')
