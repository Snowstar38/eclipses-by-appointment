"""R2916 (TIC 409899510): per-eclipse mid-times from the cube light curves of r2916_band.py (r2916-cube-lc.npz), each
eclipse fitted with its sector's stacked trapezoid shape (depth, T14, flat part from r2916-band.csv) and only the
mid-time and a linear baseline free.  Errors from the residual scatter scaled to unit reduced chi2 per sector.
Also: T14 of every sector against a circular-orbit chord model T14 = (P/pi) sqrt(rho^2 - c(t)^2) with c = cos i linear
in time, and the third-body period that a nodal precession this fast allows (quadrupole rate, Soderhjelm 1975:
|di/dt| <= pi/U0 at sin 2j = 1, U0 = (4/3)(P2^2/P1)(M123/m3)(1-e2^2)^1.5).
python3 r2916_times.py -> r2916-times.csv, r2916-times-output.txt"""
import os, numpy as np, pandas as pd
from scipy.optimize import least_squares
from r2916_band import P, T0, PH2, exptime, model
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = []
def say(*a):
    s = ' '.join(str(x) for x in a); print(s); OUT.append(s)
B = pd.read_csv(os.path.join(HERE, 'r2916-band.csv')); L = np.load(os.path.join(HERE, 'r2916-cube-lc.npz'))
rows = []
for s in (34, 61, 88, 99, 111):
    t, f = L[f's{s}']; ex = exptime(s)
    for kind, ph in (('P', 0.0), ('S', PH2)):
        sh = B[(B.sector == s) & (B.kind == kind)].iloc[0]; dep, T14, Tf = sh.depth_ppt / 1e3, sh.T14_h / 24, sh.flat_h / 24
        cyc = np.round((t - T0 - ph * P) / P)
        for c in np.unique(cyc):
            tc = T0 + (c + ph) * P; w = (cyc == c) & (np.abs(t - tc) < 1.6 * 2.4 / 24); x = t[w] - tc
            if min(np.sum((x > -T14 / 2) & (x < 0)), np.sum((x < T14 / 2) & (x > 0))) < 3 or np.sum(np.abs(x) > T14 / 2) < 6: continue
            r = least_squares(lambda p: f[w] - model(x, [p[0], dep, T14, Tf], ex) * (p[1] + p[2] * x), [0, 1, 0])
            s2 = np.sum(r.fun ** 2) / max(w.sum() - 3, 1); e = np.sqrt(np.linalg.pinv(r.jac.T @ r.jac)[0, 0] * s2)
            rows.append(dict(sector=s, kind=kind, cycle=int(c), t_pred=round(tc, 5), t_obs=round(tc + r.x[0], 6), oc_min=round(r.x[0] * 1440, 2), err_min=round(e * 1440, 2)))
R = pd.DataFrame(rows); R.to_csv(os.path.join(HERE, 'r2916-times.csv'), index=False)
say('O-C against P = %.9f d, T0 = BTJD %.6f (minutes; weighted mean +- error, scatter/err per sector)' % (P, T0))
for (s, k), g in R.groupby(['sector', 'kind']):
    w = 1 / g.err_min ** 2; m = np.sum(g.oc_min * w) / w.sum(); chi = np.sum(((g.oc_min - m) / g.err_min) ** 2) / max(len(g) - 1, 1)
    say(f'  s{s} {k}: {len(g)} eclipses, {m:+.2f} +- {1/np.sqrt(w.sum()):.2f}, reduced chi2 about the mean {chi:.1f}; first-to-last slope {np.polyfit(g.t_obs, g.oc_min, 1)[0]:+.3f} min/d')
# chord model for T14
b = B[(B.sector > 8) | (B.kind == 'P')]; ty = b.year.values - 2023; T = b.T14_h.values / 24; e = np.maximum(b.err_T14.values, 0.03) / 24
f_ = lambda p, t: P / np.pi * np.sqrt(np.clip(p[0] ** 2 - (p[1] + p[2] * t) ** 2, 0, None))
r = least_squares(lambda p: (f_(p, ty) - T) / e, [0.14, 0.1, -0.006]); C = np.sqrt(np.diag(np.linalg.inv(r.jac.T @ r.jac)))
rho, c0, c1 = r.x
say(f'T14 chord model (11 sector values, T14 errors floored at 0.03 h): rho = (R1+R2)/a = {rho:.3f} +- {C[0]:.3f}, cos i(2023.0) = {c0:.3f} +- {C[1]:.3f}, '
    f'd(cos i)/dt = {c1:+.4f} +- {C[2]:.4f} per yr, chi2 {np.sum(r.fun**2):.1f} for {len(T)-3} dof')
say(f'  -> di/dt = {np.degrees(-c1):.2f} +- {np.degrees(C[2]):.2f} deg/yr; eclipses began (cos i = rho) near {2023 + (rho - c0) / c1:.1f}; '
    f'longest T14 (edge-on) {P / np.pi * rho * 24:.2f} h; T14 forecast 2028.0 {f_(r.x, 5.0)*24:.2f} h, 2030.0 {f_(r.x, 7.0)*24:.2f} h')
rate = np.radians(np.degrees(-c1)) # rad/yr
for q in (0.2, 0.33, 0.5):
    for rr, lab in ((rate, 'best'), (rate - 2 * C[2], '2-sigma low')):
        U0 = np.pi / rr * 365.25  # days, max |di/dt| = pi/U0 at sin 2j = 1
        say(f'  m3/M123 = {q}: P2 <= {np.sqrt(0.75 * U0 * P * q):.0f} d ({lab} rate, e2 = 0)')
open(os.path.join(HERE, 'r2916-times-output.txt'), 'w').write('\n'.join(OUT) + '\n')
