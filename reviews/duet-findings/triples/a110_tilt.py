"""A110 (TIC 158544874, TYC 7212-2039-1; Gaia DR3 SB2 22.05 d, e 0.041): its primary eclipse shortens and fades in every
TESS sector, faster each time. Every sector that holds a primary (10, 36, 63, 90, 99, 100, 111; 2019-2026) is measured on
the full-frame cubes with precession_cube.one unchanged (11 x 11 cutout at the cube WCS position, r <= 1.6 px aperture,
ring background, per-event line and exposure-averaged trapezoid with the QLP ingress fraction), so all seven epochs share
one photometry. Errors are scaled by sqrt(chi2nu) of each sector's trapezoid fit.
Model: a circular-orbit chord, T14 = (P/pi) asin(sqrt(rho^2 - c^2)/sqrt(1 - c^2)), rho = (R1 + R2)/a, c = cos i moving
linearly in time; fitted to the seven T14 (rho, c at 2023.0 and dc/dt free). Then: the inclination change per year, the
year the eclipse ends (c = rho). The chord alone leaves the depths out, so second: two limb-darkened stars (batman, quadratic
u 0.4, 0.25; radius ratio k, surface-brightness ratio J, a/R1, the impact parameter b moving linearly in time; e taken as 0)
fitted to the seven T14 and the seven depths together, depths with a 2% floor for the cameras' and apertures' dilution.
Last, the nodal-precession rate Gaia DR4's outer orbit can drive (quadrupole,
W0 = (3 pi/2)(m3/Mtot)(M12/Mtot) P1/P3^2 (1 - e3^2)^-1.5, times cos j sin j cos phi <= 1/2) for the mass it needs.
DR4's outer orbit is from precession-budget.csv (Orbital: P3 1076.5 d, e3 0.25, i3 104.4, significance 51.8).
Run from the repository root (network on first run; numpy, scipy, astropy):
  python3 reviews/duet-findings/triples/a110_tilt.py > reviews/duet-findings/triples/a110-tilt-output.txt
Writes a110-tilt-sectors.csv next to this script."""
import os, sys, csv, math
import numpy as np, batman
from scipy.optimize import least_squares
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import precession_cube as PC
from multiprocessing import Pool
P1 = 22.039984
SECT = (10, 36, 37, 63, 64, 90, 99, 100, 111)
J = [j for j in PC.targets() if j[0] == 'A110'][0]


SEC_OFF = 11.13          # secondary 0.505 P after the primary (the sector-90 cube light)


def one(s, off=0.0):
    j = list(J); j[4] = J[4] + off; j[7] = [s]
    try: return PC.one(tuple(j))
    except Exception: return []


def one_sec(s): return one(s, SEC_OFF)


if __name__ == '__main__':
    with Pool(4) as p: res = p.map(one, SECT)
    rows = [r for x in res for r in x]
    with open(os.path.join(H, 'a110-tilt-sectors.csv'), 'w', newline='') as fh:
        w = csv.DictWriter(fh, rows[0].keys()); w.writeheader(); w.writerows(rows)
    s = np.array([r['sector'] for r in rows]); T = np.array([float(r['T14_h']) for r in rows])
    eT = np.array([float(r['T14_err_h']) * math.sqrt(max(1.0, float(r['chi2nu']))) for r in rows])
    D = np.array([float(r['depth_ppt']) for r in rows]); eD = np.array([float(r['depth_err_ppt']) for r in rows])
    t = np.array([2018.57 + 27.4 * (x - 1) / 365.25 for x in s])        # sector 1 started 2018-07-25
    print('A110 primary eclipse on the cubes, one photometry for every sector (errors scaled by sqrt(chi2nu)):')
    for x, tt, a, b, d, e, r in zip(s, t, T, eT, D, eD, rows):
        print(f'  sector {x:3d} ({tt:.2f}, camera {r["cam"]} CCD {r["ccd"]}, {r["n_events"]} eclipse(s)): T14 {a:.3f} +- {b:.3f} h, depth {d:.1f} +- {e:.1f} ppt')
    with Pool(4) as p: rs = [r for x in p.map(one_sec, SECT) for r in x]
    print('A110 secondary eclipse (0.505 P after the primary), same photometry and trapezoid (the primary\'s ingress fraction):')
    for r in rs:
        print(f'  sector {r["sector"]:3d} ({2018.57 + 27.4 * (r["sector"] - 1) / 365.25:.2f}, {r["n_events"]} eclipse(s)): T14 {float(r["T14_h"]):.3f} +- '
              f'{float(r["T14_err_h"]) * math.sqrt(max(1.0, float(r["chi2nu"]))):.3f} h, depth {float(r["depth_ppt"]):.1f} ppt, centre {float(r["shift_min"]):+.1f} min')
    ts = np.array([2018.57 + 27.4 * (r['sector'] - 1) / 365.25 for r in rs]); Ts = np.array([float(r['T14_h']) for r in rs])
    es = np.array([float(r['T14_err_h']) * math.sqrt(max(1.0, float(r['chi2nu']))) for r in rs]); w = 1 / es**2
    As = np.vstack([np.ones_like(ts), ts - 2023]).T; Cs = np.linalg.inv(As.T @ (As * w[:, None])); bs = Cs @ (As.T @ (w * Ts))
    print(f'  secondary T14 line {bs[1] * 60:+.2f} +- {math.sqrt(Cs[1, 1]) * 60:.2f} min per yr, chi2 {float(((Ts - As @ bs)**2 * w).sum()):.1f} for {len(Ts) - 2}')
    A = np.vstack([np.ones_like(t), t - 2023]).T
    for lab, y, e in (('primary T14 (h)', T, eT), ('primary depth (ppt)', D, eD)):
        w = 1 / e**2; C = np.linalg.inv(A.T @ (A * w[:, None])); b = C @ (A.T @ (w * y)); c2 = float(((y - A @ b)**2 * w).sum())
        Q = np.vstack([np.ones_like(t), t - 2023, (t - 2023)**2]).T; Cq = np.linalg.inv(Q.T @ (Q * w[:, None])); bq = Cq @ (Q.T @ (w * y))
        c2q = float(((y - Q @ bq)**2 * w).sum())
        print(f'  {lab}: line {b[1]:+.4f} +- {math.sqrt(C[1,1]):.4f} per yr, chi2 {c2:.1f} for {len(y)-2}; parabola chi2 {c2q:.1f} for {len(y)-3}, '
              f'curvature {bq[2]:+.4f} +- {math.sqrt(Cq[2,2]):.4f} per yr^2')
    def chord(q, tt):
        rho, c0, c1 = q; c = c0 + c1 * (tt - 2023)
        x = np.clip((rho**2 - c**2) / (1 - c**2), 1e-12, None)
        return P1 / math.pi * np.arcsin(np.sqrt(x)) * 24
    best = None
    for rho0 in (0.03, 0.05, 0.08, 0.12):
        for f in (0.2, 0.5, 0.8):
            try:
                r = least_squares(lambda q: (chord(q, t) - T) / eT, [rho0, f * rho0, 0.001], bounds=([0.005, 0, -0.05], [0.4, 0.4, 0.05]))
            except Exception: continue
            if best is None or r.cost < best.cost: best = r
    q = best.x; cov = np.linalg.pinv(best.jac.T @ best.jac); c2 = 2 * best.cost; dof = len(T) - 3
    e = np.sqrt(np.diag(cov) * max(1, c2 / dof))
    print(f'\nchord model: rho = (R1 + R2)/a = {q[0]:.4f} +- {e[0]:.4f}, cos i(2023.0) = {q[1]:.4f} +- {e[1]:.4f}, d cos i/dt = {q[2]:+.5f} +- {e[2]:.5f} per yr; chi2 {c2:.1f} for {dof}')
    print('  residuals (h): ' + ' '.join(f'{v:+.3f}' for v in chord(q, t) - T))
    di = math.degrees(q[2]); print(f'  inclination moving {di:.3f} +- {math.degrees(e[2]):.3f} deg per yr away from edge-on (i(2023.0) = {math.degrees(math.acos(q[1])):.2f} deg)')
    # draws for the end date and the forecast
    rng = np.random.default_rng(1); Z = rng.multivariate_normal(q, cov * max(1, c2 / dof), 4000); Z = Z[(Z[:, 0] > 0) & (Z[:, 2] > 0)]
    end = 2023 + (Z[:, 0] - Z[:, 1]) / Z[:, 2]
    print(f'  eclipses end (cos i = rho) in {np.median(end):.1f} (68%: {np.percentile(end, 16):.1f}-{np.percentile(end, 84):.1f}); '
          f'T14 forecast 2027.5 {np.median(chord(Z.T, 2027.5)):.2f} h, 2028.5 {np.median(chord(Z.T, 2028.5)):.2f} h, 2030.0 {np.median([chord(z, 2030.0) for z in Z[:500]]):.2f} h')
    # two limb-darkened stars, T14 and depth together
    def phys(z, tt):
        k, Jr, aR, b0, b1 = z; oT, oD = [], []
        for x in np.atleast_1d(tt):
            b = b0 + b1 * (x - 2023); inc = math.degrees(math.acos(min(1, abs(b) / aR))); arg = (1 + k)**2 - b**2
            if arg <= 0: oT.append(0.0); oD.append(0.0); continue
            oT.append(P1 / math.pi * math.asin(min(1, math.sqrt(arg) / (aR * math.sin(math.radians(inc))))) * 24)
            pp = batman.TransitParams(); pp.t0 = 0; pp.per = P1; pp.rp = k; pp.a = aR; pp.inc = inc; pp.ecc = 0; pp.w = 90
            pp.u = [0.4, 0.25]; pp.limb_dark = 'quadratic'
            oD.append((1 - batman.TransitModel(pp, np.array([0.0])).light_curve(pp)[0]) / (1 + k * k * Jr) * 1e3)
        return np.array(oT), np.array(oD)
    eDf = np.hypot(eD, 0.02 * D)
    def resp(z): mT, mD = phys(z, t); return np.r_[(mT - T) / eT, (mD - D) / eDf]
    bp = None
    for k0 in (0.5, 0.8, 1.0):
        for J0 in (0.5, 1.0):
            for b0 in (0.2, 0.5, 0.8):
                try: r = least_squares(resp, [k0, J0, 20.0, b0 * (1 + k0), 0.02], bounds=([0.2, 0.05, 5, 0, -0.3], [1.0, 3, 60, 2, 0.3]))
                except Exception: continue
                if bp is None or r.cost < bp.cost: bp = r
    z = bp.x; ez = np.sqrt(np.diag(np.linalg.pinv(bp.jac.T @ bp.jac))); mT, mD = phys(z, t)
    print(f'\ntwo stars, T14 and depth together: k {z[0]:.3f}{" (at its bound)" if z[0] > 0.999 else ""}, J {z[1]:.2f}, a/R1 {z[2]:.1f}, '
          f'b(2023.0) {z[3]:.3f} +- {ez[3]:.3f}, db/dt {z[4]:+.4f} +- {ez[4]:.4f} per yr (R1); chi2 {2*bp.cost:.1f} for {2*len(t)-5}')
    print('  T14 residuals (h) ' + ' '.join(f'{v:+.3f}' for v in mT - T) + '; depth residuals (ppt) ' + ' '.join(f'{v:+.1f}' for v in mD - D))
    dip = z[4] / z[2] / math.sqrt(1 - (z[3] / z[2])**2)
    fT, fD = phys(z, np.array([2027.5, 2028.5, 2030.0]))
    print(f'  inclination moving {math.degrees(dip):.3f} +- {math.degrees(ez[4] / z[2]):.3f} deg per yr; eclipses end (b = 1 + k) in {2023 + ((1 + z[0]) - z[3]) / z[4]:.1f}; '
          f'forecast T14 {fT[0]:.2f}, {fT[1]:.2f}, {fT[2]:.2f} h and depth {fD[0]:.0f}, {fD[1]:.0f}, {fD[2]:.0f} ppt at 2027.5, 2028.5, 2030.0')
    # what the DR4 tertiary can drive
    P3, e3 = 1076.47, 0.2495
    di_rad = min(q[2] / math.sqrt(1 - q[1]**2), dip)
    print(f'\nGaia DR4 outer orbit P3 {P3:.0f} d, e3 {e3:.2f}: W0 = (3 pi/2) mu P1/P3^2 (1-e3^2)^-1.5 = {1.5*math.pi*P1/P3**2*(1-e3**2)**-1.5*365.25:.4f} mu rad/yr, '
          f'mu = (m3/Mtot)(M12/Mtot)')
    for M12 in (2.0, 2.5, 3.0):
        need = abs(di_rad) / (0.5 * 1.5 * math.pi * P1 / P3**2 * (1 - e3**2)**-1.5 * 365.25)
        roots = [m for m in np.linspace(0.01, 5, 5000) if abs(m / (M12 + m) * M12 / (M12 + m) - need) < 2e-4]
        print(f'  pair {M12} Msun: |di/dt| {abs(di_rad):.5f} rad/yr needs mu >= {need:.4f}, i.e. m3 >= {roots[0]:.2f} Msun' if roots else
              f'  pair {M12} Msun: needs mu >= {need:.4f}, beyond any m3')
