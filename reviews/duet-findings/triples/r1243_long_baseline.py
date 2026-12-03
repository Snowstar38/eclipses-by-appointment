"""R1243: TESS eclipse times (2019-2024) joined with ASAS-SN V season times (2015-2017) from the house.

TESS: the 188 eclipses of R1243 in triples/orbital-timing-events.csv (kind 'pri'; equal eclipses timed as one family at
P = 0.6708 d). Frame: the weighted linear ephemeris of those eclipses, T0 0.214299 BTJD, P 0.67079753 d.
ASAS-SN: season mid-times in the same frame, V camera bb, fitted by Fable from Sky Patrol v2 with a brightness-matched
time-zero correction (-3.2 +- 2.4 min) and a 5.1-min season floor already in the errors:
  2015 +62.6 +- 11.2, 2016 +35.8 +- 7.4, 2017 +20.3 +- 28.9 min.
Each season sits at the mean BTJD of its fit's own in-eclipse points (Fable's season-epochs.csv: n 5/8/5, rms
99.9/105.5/117.0 d; the season labels are March-to-March bins, 2013 + (JD - 2456000) // 365.25, so "2015" is centred on
September 2014, "2016" on July 2015 and "2017" on August 2016). Each epoch's uncertainty, rms/sqrt(n), is added in
quadrature through each model's local slope (iterated). The g-band "2018" season (mean epoch BTJD 1124.5, rms 18.5 d,
n 4), not fitted, is the out-of-sample check.

Models (all with a free linear ephemeris):
  LT      light travel on Gaia DR3's Orbital solution (shape from A, B, F, G; P, T_p, e refitted with Gaia's errors as
          priors; free scale s), as triples/orbital_timing.py;
  LT-free the same with no priors on P, T_p, e;
  LT+Q    LT plus a quadratic term (constant dP/dE);
  Q       quadratic alone.
Needs numpy, scipy. Run from the repository root:
  python3 reviews/duet-findings/triples/r1243_long_baseline.py > reviews/duet-findings/triples/r1243-long-baseline-output.txt"""
import csv
import numpy as np
from scipy.optimize import least_squares

T0, P1 = 0.214299, 0.67079753
NSS = 'reviews/2026-12-01-opus-dr3-rv-census/dr3-nss_two_body_orbit.csv'
AU_D = 499.004784 / 86400
ev = [r for r in csv.DictReader(open('reviews/duet-findings/triples/orbital-timing-events.csv')) if r['review_id'] == 'R1243' and r['kind'] == 'pri']
t_tess = np.array([float(r['btjd']) for r in ev]); s_tess = np.array([float(r['err_min']) for r in ev])
E_tess = np.round((t_tess - T0) / P1); y_tess = (t_tess - T0 - P1 * E_tess) * 1440
# ASAS-SN seasons at the mean epoch of each fit's in-eclipse points (BTJD); epoch sigma = rms/sqrt(n)
T_G0 = np.array([-89.232, 210.027, 604.879])
t_g = T_G0.copy(); y_g = np.array([62.6, 35.8, 20.3]); s_g0 = np.array([11.2, 7.4, 28.9])
E_g = np.round((t_g - T0) / P1); SIG_T = np.array([44.7, 37.3, 52.3])

x = next(r for r in csv.DictReader(open(NSS)) if r['review_id'] == 'R1243' and r['nss_solution_type'] == 'Orbital')
g = lambda k: float(x[k])
A, B, F, G = (g(k + '_thiele_innes') for k in 'abfg')
u = (A * A + B * B + F * F + G * G) / 2; v = A * G - B * F; a0 = np.sqrt(u + np.sqrt((u + v) * (u - v)))
inc = np.arccos(np.clip(v / a0**2, -1, 1)); om = (np.arctan2(B - F, A + G) + np.arctan2(-B - F, A - G)) / 2
amp = a0 / g('parallax') * np.sin(inc) * AU_D * 1440
pri = np.array([g('period'), 389.0 + g('t_periastron'), g('eccentricity')]); sig = np.array([g('period_error'), g('t_periastron_error'), g('eccentricity_error')])


def lt(t, P, Tp, e):
    M = 2 * np.pi * (t - Tp) / P; Ea = M.copy()
    for _ in range(60): Ea = Ea - (Ea - e * np.sin(Ea) - M) / (1 - e * np.cos(Ea))
    nu = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(Ea / 2), np.sqrt(1 - e) * np.cos(Ea / 2))
    return amp * (1 - e * e) / (1 + e * np.cos(nu)) * np.sin(nu + om)


def model(q, t, E, kind):
    c0, c1 = q[0], q[1]; out = c0 + c1 * E / 1e4
    if kind in ('LT', 'LT-free', 'LT+Q'): out = out + q[2] * lt(t, q[3], q[4], np.clip(q[5], 0, 0.95))
    if kind == 'LT+Q': out = out + q[6] * (E / 1e4)**2
    if kind == 'Q': out = out + q[2] * (E / 1e4)**2
    return out


def fit(kind, use_g=True, starts=None):
    t = np.r_[t_tess, t_g] if use_g else t_tess; E = np.r_[E_tess, E_g] if use_g else E_tess
    y = np.r_[y_tess, y_g] if use_g else y_tess
    best = None
    for q0 in starts:
        s_g = s_g0.copy()
        for _ in range(4):   # epoch uncertainty through the local slope
            s = np.r_[s_tess, s_g] if use_g else s_tess
            def f(q):
                r = (y - model(q, t, E, kind)) / s
                return np.r_[r, (q[3:6] - pri) / sig] if kind in ('LT', 'LT+Q') else r
            L = least_squares(f, q0, x_scale='jac'); q0 = L.x
            if use_g:
                d = (model(L.x, t_g + 1, E_g + 1 / P1, kind) - model(L.x, t_g - 1, E_g - 1 / P1, kind)) / 2
                s_g = np.sqrt(s_g0**2 + (d * SIG_T)**2)
        chi_t = np.sum(((y_tess - model(L.x, t_tess, E_tess, kind)) / s_tess)**2)
        chi_g = np.sum(((y_g - model(L.x, t_g, E_g, kind)) / s_g)**2) if use_g else np.nan
        if best is None or L.cost < best[0].cost: best = (L, chi_t, chi_g, s_g)
    L, chi_t, chi_g, s_g = best
    J = L.jac; cov = np.linalg.pinv(J.T @ J); return L.x, cov, chi_t, chi_g, s_g


grid = lambda extra=(): [np.r_[0, 0, s0, P, Tp, pri[2], *extra] for P in np.linspace(700, 1500, 9) for Tp in pri[1] + np.linspace(0, 1, 6, endpoint=False) * P for s0 in (-2, 2)]
print(f"R1243 (TIC 158619708): Gaia DR3 Orbital P {pri[0]:.1f} +- {sig[0]:.1f} d, T_p {pri[1]:.1f} +- {sig[1]:.1f} BTJD, e {pri[2]:.3f} +- {sig[2]:.3f}; "
      f"photocentre light-travel semi-amplitude {amp:.1f} min")
print(f"TESS: {len(t_tess)} eclipses, sectors 15-77 (2019.6-2024.2). ASAS-SN V seasons at mean epochs BTJD "
      + ", ".join(f"{v:+.1f}" for v in T_G0) + " (sigma " + ", ".join(f"{v:.0f}" for v in SIG_T) + " d).\n")
rows = []
best = {}
for kind, use_g, st in [('LT', False, grid()), ('LT', True, grid()), ('LT-free', True, grid()), ('LT+Q', True, grid((0,))), ('Q', True, [np.r_[0, 0, 0]])]:
    q, cov, ct, cg, s_g = fit(kind, use_g, st)
    npar = len(q); n = len(t_tess) + (3 if use_g else 0)
    lab = f"{kind:7s} {'TESS+ASAS-SN' if use_g else 'TESS only   '}"
    line = f"{lab}  chi2 TESS {ct:6.1f} ({len(t_tess)})"
    if use_g:
        pred = model(q, t_g, E_g, kind)
        line += f", ASAS-SN {cg:5.1f} (3): predicted " + ', '.join(f"{p:+.1f}" for p in pred) + " min"
    else:
        pred = model(q, t_g, E_g, kind)
        line += ", predicts ASAS-SN seasons " + ', '.join(f"{p:+.1f}" for p in pred) + " min (observed +62.6, +35.8, +20.3)"
    print(line)
    if kind.startswith('LT'):
        moved = (q[3:6] - pri) / sig
        print(f"         s {q[2]:+.2f} +- {np.sqrt(cov[2, 2]):.2f}, P3 {q[3]:.0f} +- {np.sqrt(cov[3, 3]):.0f} d, T_p {q[4]:.0f}, e {q[5]:.2f}; Gaia elements moved "
              f"{np.round(moved, 1).tolist()} sigma")
    if kind in ('LT+Q', 'Q'):
        c2 = q[-1] if kind == 'LT+Q' else q[2]; sc2 = np.sqrt(cov[-1, -1] if kind == 'LT+Q' else cov[2, 2])
        # O-C = c2 (E/1e4)^2 min -> dP/dE = 2 c2 / 1e8 min per cycle; dP/dt = dP/dE / P
        dPdE = 2 * c2 / 1e8 / 1440; dPdt = dPdE / P1 * 365.25 * 86400
        print(f"         quadratic {c2:+.1f} +- {sc2:.1f} min per (1e4 cycles)^2: dP/dt {dPdt:+.2e} s/yr on the 0.6708-d family "
              f"({2 * dPdt:+.2e} s/yr on the 1.3416-d orbit), P/Pdot {P1 / (dPdE / P1) / 365.25 / 1e6:.1f} Myr")
    rows.append((kind, use_g, ct, cg)); best[(kind, use_g)] = q
    t18 = np.array([1124.478]); E18 = np.round((t18 - T0) / P1)     # the g "2018" season's mean in-eclipse epoch (January 2018)
    d18 = (model(q, t18 + 18.5, E18 + 18.5 / P1, kind)[0] - model(q, t18 - 18.5, E18 - 18.5 / P1, kind)[0]) / 2
    print(f"         predicts the g 2018 season (BTJD 1124.5 +- 18.5 rms) at {model(q, t18, E18, kind)[0]:+.1f} min, +-{abs(d18):.1f} over its spread "
          f"(ASAS-SN g 2018, not fitted: +23.6, errors 5-7 min)")

print("\nRobustness of the LT+Q quadratic and of LT's ASAS-SN misfit to where the seasons sit (offset from the mean epochs, epoch sigma scale):")
for d0, sg in [(-30, 1.0), (0, 1.0), (30, 1.0), (0, 0.5), (0, 2.0)]:
    t_g = T_G0 + d0; E_g = np.round((t_g - T0) / P1); SIG_T = np.array([44.7, 37.3, 52.3]) * sg
    q1, _, _, cg1, _ = fit('LT', True, [best[('LT', True)]])
    q2, c2v, _, cg2, _ = fit('LT+Q', True, [best[('LT+Q', True)]])
    print(f"   mean {d0:+d} d, sigma x{sg:.1f}: LT ASAS-SN chi2 {cg1:5.1f} (3); LT+Q ASAS-SN chi2 {cg2:4.1f}, quadratic {q2[-1]:+.0f} +- {np.sqrt(c2v[-1, -1]):.0f} ({q2[-1] / np.sqrt(c2v[-1, -1]):.1f} sigma)")
