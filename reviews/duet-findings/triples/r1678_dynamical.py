"""R1678: are its eclipse-time swings the dynamical pull of a tertiary on Gaia's 219-day orbit?

Times: R1678's 29 QLP eclipses in triples/orbital-timing-events.csv (sectors 18-86). Linear ephemeris plus one
secondary-minus-primary offset (optionally drifting linearly in time, for apsidal motion of the eccentric inner orbit).
Delay models, each with Gaia DR3's P2, T_p, e2 as priors:
  LT     light travel on Gaia's photocentre orbit, free scale s (as triples/orbital_timing.py)
  D      leading coplanar dynamical term A (nu2 - M2 + e2 sin nu2) (Borkovits et al. 2016)
  D+Q    D plus the mutual-inclination term B [sin(2nu2 + 2g2) + e2 sin(nu2 + 2g2) + e2/3 sin(3nu2 + 2g2)]
m3/M123 >= A 2 pi P2 / P1^2 (1 - e2^2)^1.5 (coplanar; larger for inclined orbits).
Needs numpy, scipy, pandas. Run from the repository root:
  python3 reviews/duet-findings/triples/r1678_dynamical.py > reviews/duet-findings/triples/r1678-dynamical-output.txt"""
import csv
import numpy as np, pandas as pd
from scipy.optimize import least_squares

NSS = 'reviews/2026-12-01-opus-dr3-rv-census/dr3-nss_two_body_orbit.csv'
AU_D = 499.004784 / 86400; P1 = 9.338199
e = pd.read_csv('reviews/duet-findings/triples/orbital-timing-events.csv'); e = e[e.review_id == 'R1678'].reset_index(drop=True)
t = e.btjd.values; y = e.oc_min.values; s = e.err_min.values; w = 1 / s**2
sec = (e.kind == 'sec').values.astype(float)

x = next(r for r in csv.DictReader(open(NSS)) if r['review_id'] == 'R1678' and r['nss_solution_type'] == 'Orbital')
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
    P, Tp, ee = q[0], q[1], np.clip(q[2], 0, 0.95); M, nu = anom(P, Tp, ee)
    if kind == 'LT': return q[3] * amp * (1 - ee * ee) / (1 + ee * np.cos(nu)) * np.sin(nu + om)
    d = q[3] * (nu - M + ee * np.sin(nu))
    if kind == 'D+Q': d = d + q[4] * (np.sin(2 * nu + 2 * q[5]) + ee * np.sin(nu + 2 * q[5]) + ee / 3 * np.sin(3 * nu + 2 * q[5]))
    return d


def X(drift):
    c = [np.ones_like(t), e.cycle.values.astype(float), sec]
    if drift: c.append(sec * (t - 2700) / 1000)
    return np.array(c).T


def resid(q, kind, drift):
    yy = y - delay(q, kind); XX = X(drift); c, *_ = np.linalg.lstsq(XX * np.sqrt(w)[:, None], yy * np.sqrt(w), rcond=None); return yy - XX @ c, c


def fit(kind, drift, prior=True):
    best = None
    starts = []
    for P in (pri[0] + sig[0] * np.linspace(-3, 3, 7) if prior else np.linspace(150, 300, 31)):
        for Tp in pri[1] + np.linspace(0, 1, 8, endpoint=False) * P:
            for A0 in ((-8, 8) if kind == 'LT' else (-40, 40)):
                ex = [[]] if kind != 'D+Q' else [[b, gg] for b in (-10, 10) for gg in (0, 0.8, 1.6, 2.4)]
                starts += [np.r_[P, Tp, pri[2], A0, xx] for xx in ex]
    for q0 in starts:
        f = (lambda q: np.r_[resid(q, kind, drift)[0] * np.sqrt(w), (q[:3] - pri) / sig]) if prior else (lambda q: resid(q, kind, drift)[0] * np.sqrt(w))
        try: L = least_squares(f, q0, x_scale='jac', max_nfev=400)
        except Exception: continue
        if best is None or L.cost < best.cost: best = L
    q = best.x; r, c = resid(q, kind, drift); chi = np.sum(r**2 * w); dof = len(y) - X(drift).shape[1] - len(q)
    cov = np.linalg.pinv(best.jac.T @ best.jac) * max(chi / max(dof, 1), 1)
    return q, cov, chi, dof, r, c


print(f"R1678 (TIC 297650480): {len(y)} QLP eclipses in {e.sector.nunique()} sectors; P1 {P1} d; Gaia DR3 Orbital P2 {pri[0]:.1f} +- {sig[0]:.1f} d, "
      f"T_p {pri[1]:.1f} +- {sig[1]:.1f} BTJD, e2 {pri[2]:.3f} +- {sig[2]:.3f}; photocentre light-travel semi-amplitude {amp:.2f} min")
for drift in (False, True):
    XX = X(drift); c, *_ = np.linalg.lstsq(XX * np.sqrt(w)[:, None], y * np.sqrt(w), rcond=None); chi0 = np.sum((y - XX @ c)**2 * w)
    print(f"\nsecondary offset {'drifting linearly' if drift else 'constant'}: linear ephemeris chi2 {chi0:.0f} ({len(y) - XX.shape[1]} dof)")
    for kind, prior in (('LT', True), ('D', True), ('D', False), ('D+Q', True)):
        q, cov, chi, dof, r, c = fit(kind, drift, prior); err = np.sqrt(np.diag(cov)); mv = (q[:3] - pri) / sig
        line = (f"  {kind:4s} {'Gaia priors' if prior else 'no priors  '}: chi2 {chi:7.1f} ({dof} dof, reduced {chi / max(dof, 1):5.2f}); P2 {q[0]:.1f} +- {err[0]:.1f}, "
                f"T_p {q[1]:.0f}, e2 {np.clip(q[2], 0, 0.95):.2f} +- {err[2]:.2f}; moved P {mv[0]:+.1f}, T_p {mv[1]:+.1f}, e {mv[2]:+.1f} sigma")
        if kind == 'LT': line += f"; s {q[3]:+.2f} +- {err[3]:.2f}"
        else:
            ee = np.clip(q[2], 0, 0.95); frac = abs(q[3]) / 1440 * 2 * np.pi * q[0] / P1**2 * (1 - ee**2)**1.5
            line += f"; A {q[3]:+.1f} +- {err[3]:.1f} min -> m3/M123 >= {frac:.2f}"
            if kind == 'D+Q': line += f"; B {q[4]:+.1f} +- {err[4]:.1f} min"
        line += f"; sec-pri offset {c[2]:+.1f} min" + (f", drift {c[3]:+.1f} min per 1000 d" if drift else "")
        print(line)
        if kind == 'D' and prior and drift:
            print("     residuals by sector (min): " + ', '.join(f"s{k} {np.sqrt(np.mean(r[e.sector == k]**2)):.1f}" for k in sorted(e.sector.unique())))

# Out-of-sample check: sector 25 (2020 May-June) has no QLP times; triples/r1678_ffi.py times its primaries on the
# full-frame images. They go into the QLP primaries' frame (the events file's oc_min = btjd - (T0 + P cycle)), less
# the FFI-minus-QLP primary offset measured in sector 19 (+2.2 min).
import os
FF = 'reviews/duet-findings/triples/r1678-ffi-times.csv'
if os.path.exists(FF):
    pr = e[e.kind == 'pri']; Pq, T0q = np.polyfit(pr.cycle, pr.btjd - pr.oc_min / 1440, 1)
    ff = pd.read_csv(FF); s19 = ff[(ff.sector == 19) & (ff.kind == 'pri')].merge(pr[['cycle', 'btjd']], on='cycle', suffixes=('', '_q'))
    dq = ((s19.btjd - s19.btjd_q) * 1440).mean()
    f25 = ff[(ff.sector == 25) & (ff.kind == 'pri')]
    t25 = f25.btjd.values; E25 = f25.cycle.values.astype(float); y25 = (t25 - T0q - Pq * E25) * 1440 - dq; s25 = f25.err_min.values
    print(f"\nSector 25 primaries on the full-frame images (FFI minus QLP primary offset in s19 {dq:+.1f} min removed): "
          + ', '.join(f"cycle {int(c)} {v:+.1f} +- {s:.1f}" for c, v, s in zip(E25, y25, s25)) + " min")
    t_save = t.copy()
    for kind in ('LT', 'D+Q'):
        q, cov, chi, dof, r, c = fit(kind, False, True)
        t = t25; pred = c[0] + c[1] * E25 + delay(q, kind); t = t_save
        chi25 = np.sum(((y25 - pred) / np.hypot(s25, 1.0))**2)
        print(f"  {kind:4s} fitted to QLP only predicts " + ', '.join(f"{p:+.1f}" for p in pred) + f" min: chi2 {chi25:.1f} for 3 (errors with a 1-min floor)")
    # refit with them included
    t = np.r_[t, t25]; y = np.r_[y, y25]; s = np.r_[s, np.hypot(s25, 1.0)]; w = 1 / s**2; sec = np.r_[sec, np.zeros(3)]
    e = pd.concat([e, pd.DataFrame({'cycle': E25, 'sector': 25, 'kind': 'pri'})], ignore_index=True)
    q, cov, chi, dof, r, c = fit('D+Q', False, True); err = np.sqrt(np.diag(cov)); mv = (q[:3] - pri) / sig; ee = np.clip(q[2], 0, 0.95)
    frac = abs(q[3]) / 1440 * 2 * np.pi * q[0] / P1**2 * (1 - ee**2)**1.5
    print(f"  D+Q with sector 25: chi2 {chi:.1f} ({dof} dof); P2 {q[0]:.1f} +- {err[0]:.1f}, e2 {ee:.2f} +- {err[2]:.2f}; moved P {mv[0]:+.1f}, T_p {mv[1]:+.1f}, "
          f"e {mv[2]:+.1f} sigma; A {q[3]:+.1f} +- {err[3]:.1f} min -> m3/M123 >= {frac:.2f}; B {q[4]:+.1f} +- {err[4]:.1f} min")
    q, cov, chi, dof, r, c = fit('LT', False, True)
    print(f"  LT  with sector 25: chi2 {chi:.1f} ({dof} dof); s {q[3]:+.2f}")
