"""R1243: do the eclipse times allow Gaia DR4's outer period (AstroSpectroSB1 P 1191.2 +- 5.0 d, e 0.097)?

Same TESS times and ASAS-SN V/g seasons as triples/r1243_all_seasons.py (2021 g season left out, season epoch
uncertainty carried through the local slope). Light-travel model with amplitude, omega and T_p free (no Gaia
astrometric prior), linear ephemeris free: (a) P3 and e free; (b) P3 and e held at DR4's values; (c) a P3 scan.
DR4 values from reviews/2026-12-08-errata-run98-asks/dr4-orbits.csv. Needs numpy, scipy. Run from the repository root:
  python3 reviews/duet-findings/triples/r1243_dr4_period.py > reviews/duet-findings/triples/r1243-dr4-period-output.txt"""
import csv
import numpy as np
from scipy.optimize import least_squares

T0, P1 = 0.214299, 0.67079753
ev = [r for r in csv.DictReader(open('reviews/duet-findings/triples/orbital-timing-events.csv')) if r['review_id'] == 'R1243' and r['kind'] == 'pri']
t_tess = np.array([float(r['btjd']) for r in ev]); s_tess = np.array([float(r['err_min']) for r in ev])
E_tess = np.round((t_tess - T0) / P1); y_tess = (t_tess - T0 - P1 * E_tess) * 1440
gs = [r for r in csv.DictReader(open('reviews/duet-findings/triples/r1243-asassn-g-season-times.csv')) if r['season_label'] != '2021']
t_g = np.r_[[-89.232, 210.027, 604.879], [float(r['mean_epoch_btjd']) for r in gs]]
y_g = np.r_[[62.6, 35.8, 20.3], [float(r['shift_zero_corrected_min']) for r in gs]]
s_g0 = np.r_[[11.2, 7.4, 28.9], [float(r['total_err_min']) for r in gs]]
SIG = np.r_[[44.7, 37.3, 52.3], [float(r['epoch_rms_d']) / np.sqrt(float(r['n_in_eclipse'])) for r in gs]]
E_g = np.round((t_g - T0) / P1)
t = np.r_[t_tess, t_g]; E = np.r_[E_tess, E_g]; y = np.r_[y_tess, y_g]
d4 = next(r for r in csv.DictReader(open('reviews/2026-12-08-errata-run98-asks/dr4-orbits.csv')) if r['row_id'] == 'R1243')
P4, sP4, e4 = float(d4['period']), float(d4['period_error']), float(d4['eccentricity'])


def lt(tt, K, P, Tp, e, w):
    M = 2 * np.pi * (tt - Tp) / P; Ea = M.copy()
    for _ in range(50): Ea = Ea - (Ea - e * np.sin(Ea) - M) / (1 - e * np.cos(Ea))
    nu = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(Ea / 2), np.sqrt(1 - e) * np.cos(Ea / 2))
    return K * ((1 - e * e) / (1 + e * np.cos(nu)) * np.sin(nu + w) + e * np.sin(w))


def model(q, tt, EE, P=None, e=None):
    c0, c1, K, Tp, w = q[:5]
    P = q[5] if P is None else P; e = np.clip(q[6], 0, 0.9) if e is None else e
    return c0 + c1 * EE / 1e4 + lt(tt, K, P, Tp, e, w)


def fit(P=None, e=None):
    best = None
    Pg = [P] if P is not None else np.linspace(900, 1400, 11)
    for P0 in Pg:
        for Tp0 in np.linspace(0, P0, 6, endpoint=False):
            for w0 in (0.5, 2.0, 3.6, 5.2):
                q0 = np.r_[0, 0, 30, Tp0, w0] if P is not None else np.r_[0, 0, 30, Tp0, w0, P0, 0.1]
                s_g = s_g0.copy()
                for _ in range(3):
                    s = np.r_[s_tess, s_g]
                    L = least_squares(lambda q: (y - model(q, t, E, P, e)) / s, q0, x_scale='jac'); q0 = L.x
                    sl = (model(L.x, t_g + 1, E_g + 1 / P1, P, e) - model(L.x, t_g - 1, E_g - 1 / P1, P, e)) / 2
                    s_g = np.sqrt(s_g0**2 + (sl * SIG)**2)
                chi_t = np.sum(((y_tess - model(L.x, t_tess, E_tess, P, e)) / s_tess)**2)
                chi_g = np.sum(((y_g - model(L.x, t_g, E_g, P, e)) / s_g)**2)
                if best is None or chi_t + chi_g < best[1] + best[2]: best = (L.x, chi_t, chi_g, L)
    q, ct, cg, L = best; cov = np.linalg.pinv(L.jac.T @ L.jac)
    return q, ct, cg, cov


print(f"R1243: Gaia DR4 {d4['nss_solution_type']} P {P4:.1f} +- {sP4:.1f} d, e {e4:.3f}, i {float(d4['inclination']):.1f}; "
      f"{len(t_tess)} TESS eclipses + {len(t_g)} ASAS-SN seasons (2015-2023)\n")
qa, cta, cga, cva = fit()
print(f"(a) P3, e free:      chi2 TESS {cta:6.1f}, ASAS-SN {cga:5.1f}, total {cta + cga:6.1f}; P3 {qa[5]:.0f} +- {np.sqrt(cva[5, 5]):.0f} d, e {qa[6]:.2f}, "
      f"K {abs(qa[2]):.1f} min")
qb, ctb, cgb, cvb = fit(P4, e4)
print(f"(b) DR4 P3, e fixed: chi2 TESS {ctb:6.1f}, ASAS-SN {cgb:5.1f}, total {ctb + cgb:6.1f}; K {abs(qb[2]):.1f} +- {np.sqrt(cvb[2, 2]):.1f} min; "
      f"delta chi2 vs (a) {ctb + cgb - cta - cga:+.1f} for 2 fewer parameters")
print("\n(c) P3 scan, e free, other elements refitted:")
for P in [1050, 1080, 1100, 1115, 1130, 1150, 1170, 1191, 1210, 1240]:
    best = None
    for e0 in (0.0, 0.1, 0.2):
        def f2(q, P=P): return (y - model(np.r_[q[:5], P, q[5]], t, E)) / np.r_[s_tess, s_g0]
        for Tp0 in np.linspace(0, P, 6, endpoint=False):
            for w0 in (0.5, 2.0, 3.6, 5.2):
                L = least_squares(f2, np.r_[0, 0, 30, Tp0, w0, e0], x_scale='jac')
                if best is None or L.cost < best.cost: best = L
    print(f"   P3 {P:5d} d: chi2 {2 * best.cost:6.1f} (season epoch smear not included), e {np.clip(best.x[5], 0, 0.9):.2f}, K {abs(best.x[2]):.1f} min")

print("\n(d) TESS alone (2019.6-2024.2), P3 scan with e free:")
for P in [1000, 1050, 1080, 1115, 1150, 1191, 1240, 1300]:
    best = None
    for e0 in (0.0, 0.1, 0.2):
        def f3(q, P=P): return (y_tess - model(np.r_[q[:5], P, q[5]], t_tess, E_tess)) / s_tess
        for Tp0 in np.linspace(0, P, 6, endpoint=False):
            for w0 in (0.5, 2.0, 3.6, 5.2):
                L = least_squares(f3, np.r_[0, 0, 30, Tp0, w0, e0], x_scale='jac')
                if best is None or L.cost < best.cost: best = L
    print(f"   P3 {P:5d} d: chi2 TESS {2 * best.cost:6.1f} (188), e {np.clip(best.x[5], 0, 0.9):.2f}, K {abs(best.x[2]):.1f} min")
