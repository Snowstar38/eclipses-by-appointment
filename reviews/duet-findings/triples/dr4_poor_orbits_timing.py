"""R371 and R1386: Gaia DR4's poorly constrained outer orbits (solution type OrbitalPoorlyConstrained) against the
eclipse times.

DR4 elements from triples/dr4-batch2-orbits.csv (t_periastron counts from J2017.5 = BTJD 936.875). The light-travel
delay A (1 - e cos E) sin(nu + omega) on DR4's shape, with a linear ephemeris (and a secondary offset for R1386) and
the signed amplitude A free; then the periastron and the period are scanned over DR4's errors, and a free eccentric
orbit is fitted for comparison.
R371 (4.77 d): the clean QLP times of timing/etv4-times.csv and the sector-110 FFI times of timing/ffi-times.csv
(sectors > 100), with the 61-s jitter of timing/etv_2026.py. R1386 (1.365 d): the sector means of
timing/etv-sweep-band30-sectors.csv, primaries and secondaries.
Needs numpy, pandas, scipy. Run from the repository root:
  python3 reviews/duet-findings/triples/dr4_poor_orbits_timing.py > reviews/duet-findings/triples/dr4-poor-orbits-timing-output.txt"""
import numpy as np, pandas as pd
from scipy.optimize import least_squares
D = 'reviews/duet-findings/'
REF = 936.875
AU_S = 499.004784
orb = pd.read_csv(D + 'triples/dr4-batch2-orbits.csv')


def kep(t, P, e, tp):
    M = 2 * np.pi * (t - tp) / P; E = M.copy()
    for _ in range(80):
        E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    return E, 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))


def delay(t, P, e, w, tp):
    E, nu = kep(t, P, e, tp); return (1 - e * np.cos(E)) * np.sin(nu + w)


def lsq(cols, y, er):
    A = np.vstack(cols).T; W = 1 / er
    c, *_ = np.linalg.lstsq(A * W[:, None], y * W, rcond=None)
    return c, np.sum(((y - A @ c) / er) ** 2), np.linalg.inv((A * W[:, None]).T @ (A * W[:, None]))


def data(rid):
    if rid == 'R371':
        a = pd.read_csv(D + 'timing/etv4-times.csv'); a = a[(a.rid == 'R371') & (a.clock == 'clean')]
        f = pd.read_csv(D + 'timing/ffi-times.csv'); f = f[(f.rid == 'R371') & (f.sector > 100)]
        t = np.r_[a.t_mid_btjd.values, f.t_mid_btjd.values]; n = np.r_[a.cycle.values, f.cycle.values].astype(float)
        er = np.hypot(np.r_[a.err_s.values, f.err_s.values], 61.0) / 60
        P0 = np.polyfit(n, t, 1)[0]
        return t, (t - np.polyval(np.polyfit(n, t, 1), n)) * 1440, er, np.zeros(len(t)), n
    a = pd.read_csv(D + 'timing/etv-sweep-band30-sectors.csv'); a = a[a.review_id == rid]
    return a.btjd.values, a.oc_min.values, a.err_min.values, (a.kind == 'sec').values.astype(float), None


for rid in ['R371', 'R1386']:
    o = orb[(orb.review_id == rid) & (orb.solution_type == 'OrbitalPoorlyConstrained')].iloc[0]
    P, e, w, tp = o.period_d, o.eccentricity, np.radians(o.arg_periastron_deg), REF + o.t_periastron_gaia_d
    phot = o.semi_major_axis_mas / o.parallax_mas
    t, y, er, sec, _ = data(rid)
    base = [np.ones_like(t), (t - t.mean()) / 365.25] + ([sec] if sec.any() else [])
    k = len(base)
    print(f'{rid}: DR4 OrbitalPoorlyConstrained P {P:.0f} +- {o.period_err_d:.0f} d, e {e:.2f} +- {o.eccentricity_err:.2f}, '
          f'omega {o.arg_periastron_deg:.0f} deg, periastron BTJD {tp:.0f} +- {o.t_periastron_err_d:.0f}, i {o.inclination_deg:.1f} deg, '
          f'significance {o.significance:.1f}; photocentre {phot:.2f} au')
    _, c0, _ = lsq(base, y, er)
    _, cq, _ = lsq(base + [((t - t.mean()) / 365.25) ** 2], y, er)
    c, ch, C = lsq(base + [delay(t, P, e, w, tp) / 60], y, er); dof = len(t) - k - 1
    sA = np.sqrt(C[k, k] * max(1, ch / dof))
    print(f'   {len(t)} times ({int(sec.sum())} secondaries), BTJD {t.min():.0f}-{t.max():.0f}: line chi2 {c0:.1f} for {len(t) - k}, '
          f'parabola {cq:.1f}; DR4 orbit, amplitude free: chi2 {ch:.1f} for {dof}, A {c[k]:+.0f} +- {sA:.0f} s '
          f'(a12 sin i {abs(c[k]) / AU_S:.2f} au)')
    best = None
    for dP in np.linspace(-o.period_err_d, o.period_err_d, 41):
        for dt in np.linspace(-2 * o.t_periastron_err_d, 2 * o.t_periastron_err_d, 41):
            cc, h, _ = lsq(base + [delay(t, P + dP, e, w, tp + dt) / 60], y, er)
            if best is None or h < best[0]:
                best = (h, dP, dt, cc[k])
    print(f'   period within 1 sigma and periastron within 2 sigma: best chi2 {best[0]:.1f} at P {P + best[1]:.0f} d, '
          f'periastron {best[2]:+.0f} d, A {best[3]:+.0f} s')
    bf = None
    for P0 in np.exp(np.linspace(np.log(500), np.log(7000), 12)):
        for e0 in (0.1, 0.4, 0.7):
            for w0 in (0.5, 2.0, 3.5, 5.0):
                for f0 in (0.1, 0.4, 0.7):
                    def res(p):
                        d = delay(t, p[0], p[1], p[2], p[3]) / 60
                        cc, _, _ = lsq(base + [d], y, er)
                        return (y - np.vstack(base + [d]).T @ cc) / er
                    try:
                        r = least_squares(res, [P0, e0, w0, t.min() + f0 * P0], bounds=([300, 0, -10, -1e4], [9000, 0.9, 20, 1e4]))
                    except Exception:
                        continue
                    if bf is None or r.cost < bf.cost:
                        bf = r
    x = bf.x
    print(f'   free eccentric orbit: P {x[0]:.0f} d, e {x[1]:.2f}, omega {np.degrees(x[2]) % 360:.0f} deg, chi2 {2 * bf.cost:.1f} for {len(t) - k - 5}')
    if rid == 'R371':
        print('   DR4 e and omega kept, period stepped, periastron free within +-400 d (chi2, best shift):')
        for Pt in [2500, 3000, 3500, 4000, 4500, 5000, 6000, 7000]:
            b = min((lsq(base + [delay(t, Pt, e, w, tp + dt) / 60], y, er)[1], dt, lsq(base + [delay(t, Pt, e, w, tp + dt) / 60], y, er)[0][k])
                    for dt in np.linspace(-400, 400, 161))
            fm = (abs(b[2]) / AU_S) ** 3 / (Pt / 365.25) ** 2
            print(f'     P {Pt} d: chi2 {b[0]:.1f}, periastron {b[1]:+.0f} d, A {b[2]:+.0f} s, f(m3) {fm:.3f} Msun')
