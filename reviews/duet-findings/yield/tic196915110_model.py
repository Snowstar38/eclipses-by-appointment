"""TIC 196915110: one physical model of its six eclipses in sectors 13, 91 and 92 (batman), with the orbit's eccentricity free.

The companion transits the giant at conjunction A (quadratic limb darkening, u1 0.50 +- 0.1 and u2 0.20 +- 0.1 as
Gaussian priors for a TESS-band 5,000 K giant) and is totally occulted at conjunction B (uniform disc). Free: the
time of occultation, period, a/R1, b (at conjunction A), R2/R1, the companion's share of the light, e cos w,
e sin w, the two limb-darkening coefficients, and a quadratic baseline per event over +-(T14/2 + 2.5 d). QLP SAP
flux in 30-min bins less each sector's ellipsoidal harmonic (as tic331825104_events.py, whose functions are reused with this star's period; sector 66, whose
light curve is dominated by scattered light (rms 6 ppt), is left out; supersampled 5 times), over
+-3.5 d of each event, least squares with per-event errors set to that event's rms; parameter errors from the Jacobian
scaled to chi2/dof = 1.

Run from the repository root after nothing (the light curves are fetched and cached):
    python3 reviews/duet-findings/yield/tic196915110_model.py
Needs numpy, scipy, astropy, batman-package. Writes tic196915110-model-output.txt.
"""
import importlib.util, os
import numpy as np, batman
from scipy.optimize import least_squares

HERE = 'reviews/duet-findings/yield/'
spec = importlib.util.spec_from_file_location('ev', HERE + 'tic331825104_events.py'); ev = importlib.util.module_from_spec(spec); spec.loader.exec_module(ev)
ev.TIC, ev.P_G = 196915110, 33.090254
ev.CACHE = os.path.expanduser('~/.cache/eba-tess/tic196915110'); os.makedirs(ev.CACHE, exist_ok=True)
ev.SECT = {13: [('A', 1658.44), ('B', 1675.16)], 91: [('A', 3776.85), ('B', 3793.38)], 92: [('A', 3809.69), ('B', 3826.48)]}
OUT = []
def P_(*a): s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)

T_B0, P0 = 1675.16, 33.097
segs = []
for s, evs in ev.SECT.items():
    t, y = ev.load(s); y, _ = ev.deharm(t, y, [c for _, c in evs])
    for k, t0 in evs:
        sel = np.abs(t - t0) < 3.5
        if sel.sum() < 60: continue
        segs.append(dict(s=s, kind=k, t=t[sel], y=y[sel], t0=t0))


def light(p, t, kind):
    tB, P, aR, b, k, L2, ec, es, u1, u2 = p[:10]
    e = np.hypot(ec, es); w = np.degrees(np.arctan2(es, ec))
    # inclination from b at conjunction A (the transit): b = aR cos i (1 - e^2)/(1 + e sin w)
    ci = b / aR * (1 + es) / (1 - e ** 2); inc = np.degrees(np.arccos(np.clip(ci, -1, 1)))
    pr = batman.TransitParams()
    pr.per, pr.rp, pr.a, pr.inc, pr.ecc, pr.w = P, k, aR, inc, e, w
    pr.limb_dark, pr.u = 'quadratic', [u1, u2]
    pr.fp = L2 / (1 - L2)
    # the transit's centre from the occultation's: batman's t0 is the transit; t_secondary follows from e, w
    pr.t0 = 0.0; pr.t_secondary = 0.0
    m0 = batman.TransitModel(pr, np.array([0.0]))
    tsec = m0.get_t_secondary(pr)
    pr.t0 = tB - tsec; pr.t_secondary = tB
    if kind == 'A':
        m = batman.TransitModel(pr, t, supersample_factor=5, exp_time=30 / 1440)
        f = m.light_curve(pr)                       # giant = 1 out of eclipse; companion adds fp
        return (f + pr.fp) / (1 + pr.fp) - 1
    m = batman.TransitModel(pr, t, transittype='secondary', supersample_factor=5, exp_time=30 / 1440)
    return m.light_curve(pr) / (1 + pr.fp) - 1


def resid(p):
    out = []
    for i, g in enumerate(segs):
        a0, a1, a2 = p[10 + 3 * i: 13 + 3 * i]; x = g['t'] - g['t0']
        out.append((g['y'] - (light(p, g['t'], g['kind']) + a0 + a1 * x + a2 * x * x)) / g['sig'])
    out.append(np.array([(p[8] - 0.50) / 0.1, (p[9] - 0.20) / 0.1]))
    return np.concatenate(out)


def main():
    for g in segs: g['sig'] = 1e-3
    p0 = [T_B0, P0, 5.5, 0.3, 0.09, 0.010, 0.0, 0.03, 0.50, 0.20] + [0, 0, 0] * len(segs)
    lo = [T_B0 - 0.2, P0 - 0.01, 2, 0, 0.02, 0.0, -0.2, -0.2, 0, -0.5] + [-1] * 3 * len(segs)
    hi = [T_B0 + 0.2, P0 + 0.01, 15, 1.2, 0.4, 0.2, 0.2, 0.2, 1.2, 1.0] + [1] * 3 * len(segs)
    best = None
    for b0 in (0.1, 0.4, 0.7, 0.9):
        p0[3] = b0
        r = least_squares(resid, p0, bounds=(lo, hi), x_scale='jac')
        if best is None or r.cost < best.cost: best = r
    # per-event noise from the residuals, then refit
    p = best.x
    for i, g in enumerate(segs):
        a0, a1, a2 = p[10 + 3 * i: 13 + 3 * i]; x = g['t'] - g['t0']
        g['sig'] = np.std(g['y'] - (light(p, g['t'], g['kind']) + a0 + a1 * x + a2 * x * x))
    r = least_squares(resid, p, bounds=(lo, hi), x_scale='jac')
    n = sum(len(g['t']) for g in segs); dof = n - len(r.x)
    chi2 = np.sum(r.fun ** 2); cov = np.linalg.pinv(r.jac.T @ r.jac) * chi2 / dof; er = np.sqrt(np.diag(cov))
    nm = ['T_B', 'P', 'a/R1', 'b', 'R2/R1', 'L2/(L1+L2)', 'e cos w', 'e sin w', 'u1', 'u2']
    P_(f'{len(segs)} events, {n} points; chi2 {chi2:.0f} for {dof} with per-event rms ' + ', '.join(f"s{g['s']}{g['kind']} {1e3 * g['sig']:.2f}" for g in segs) + ' ppt')
    for j, k in enumerate(nm):
        P_(f'   {k:12s} {r.x[j]:.6f} +- {er[j]:.6f}')
    tB, P, aR, b, k, L2, ec, es = r.x[:8]
    e = np.hypot(ec, es); w = np.degrees(np.arctan2(es, ec)) % 360
    ci = b / aR * (1 + es) / (1 - e ** 2); inc = np.degrees(np.arccos(ci))
    P_(f'   e = {e:.4f}, omega = {w:.1f} deg (batman: transit at true anomaly 90 - omega, as for Gaia conjunction A with the giant omega); i = {inc:.2f} deg')
    P_(f'   Gaia DR3 SB1 (the giant): P 33.0903 +- 0.0174, e 0.0348 +- 0.0232, omega 212.0 +- 29.4 deg, K1 34.87 km/s')
    sb = L2 / (1 - L2) / k ** 2
    Tg = 4700.0
    hk = 6.62607e-34 * 2.99792458e8 / 1.380649e-23 / 0.80e-6
    T2 = hk / np.log(1 + (np.exp(hk / Tg) - 1) / sb)
    P_(f'   companion surface brightness {sb:.2f} times the giant mean in TESS; at 0.80 um and a 4,700 K giant (BP-RP 1.40) that is {T2:.0f} K')
    K1 = 34.865
    a1 = K1 * 1e3 * P * 86400 * np.sqrt(1 - e ** 2) / (2 * np.pi * np.sin(np.radians(inc))) / 6.957e8
    for R1 in (8.0, 9.6, 11.5):
        a = aR * R1
        Mt = (a * 6.957e8) ** 3 * 4 * np.pi ** 2 / (6.674e-11 * (P * 86400) ** 2) / 1.989e30
        M2 = Mt * a1 / a; M1 = Mt - M2
        L2s = (k * R1) ** 2 * (T2 / 5772) ** 4
        P_(f'   R1 {R1:5.2f} Rsun (photometric 9.6): a {a:.1f} Rsun, M1 {M1:.2f}, M2 {M2:.2f} Msun, R2 {k * R1:.2f} Rsun, companion L {L2s:.1f} Lsun')
    from astropy.time import Time
    nx = [tB + n * P for n in range(int(np.ceil((4382 - tB) / P)), int((4900 - tB) / P) + 1)]
    P_('   coming occultations (UTC): ' + ', '.join(Time(x + 2457000, format='jd').iso[:16] for x in nx[:6])
       + '; transits half a period later')
    # impact parameter: refit at fixed b
    P_('   chi2 at fixed b (refitted): ' + ', '.join(
        f"{bb:.1f}: {np.sum(least_squares(resid, np.r_[r.x[:3], bb, r.x[4:]], bounds=(np.r_[lo[:3], bb - 1e-6, lo[4:]], np.r_[hi[:3], bb + 1e-6, hi[4:]]), x_scale='jac').fun ** 2) - chi2:+.1f}"
        for bb in (0.0, 0.2, 0.4, 0.6, 0.8)))
    # the duration difference that e sin w carries: refit with e sin w held at 0 (Gaia's e is within 1.5 sigma of 0)
    lo0, hi0 = list(lo), list(hi); lo0[7], hi0[7] = -1e-6, 1e-6
    p0z = np.r_[r.x[:7], 0.0, r.x[8:]]
    rz = least_squares(resid, p0z, bounds=(lo0, hi0), x_scale='jac')
    P_(f'   e sin w held at 0 (refitted): chi2 {np.sum(rz.fun ** 2) - chi2:+.1f}; a/R1 {rz.x[2]:.2f}, b {rz.x[3]:.2f}, R2/R1 {rz.x[4]:.4f}, '
       f'u1 {rz.x[8]:.2f}, u2 {rz.x[9]:.2f}')
    open(HERE + 'tic196915110-model-output.txt', 'w').write('\n'.join(OUT) + '\n')


if __name__ == '__main__':
    main()
