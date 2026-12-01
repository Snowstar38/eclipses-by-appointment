"""R417 (TIC 131731452): one physical eclipse model for 2019-2026, with the inclination free in each sector.

Two limb-darkened spheres (quadratic u1 = 0.40, u2 = 0.25 for both, TESS band, about 6,000 K) on a Keplerian orbit:
fractional radii r1 = R1/a, r2 = R2/a, surface-brightness ratio J (star 2 over star 1), e cos w, e sin w, the
period and one conjunction time are common to all sectors; each sector has its own inclination and its own depth
scale (flux = 1 - k_s (1 - model): QLP's deblending and a fixed aperture's dilution vary by sector, so depths
alone cannot be trusted across sectors, while durations and ingress shapes can). Gaia's SB1 e = 0.153 +- 0.019 and w = 91.8 +- 6.6 deg
enter as Gaussian priors (photometry alone trades e sin w against the radii). Model points are averaged over
each exposure (30-min, 10-min, 200-s). Data: QLP SAP flux (sectors 9-90) and the FFI aperture photometry of
`r417_ffi.py` (sectors 99, 110), windows of +-0.55 d around both eclipses, each divided by a line fitted outside
+-0.18 d. A second fit fixes k_s = 1 on the QLP sectors (depths taken at face value) to show the inclinations
do not depend on that choice. Run from the repository root after r417_fading.py and r417_ffi.py have cached
their data:  python3 reviews/duet-findings/triples/r417_model.py
"""
import sys, numpy as np
from scipy.optimize import least_squares
sys.path.insert(0, 'reviews/duet-findings/novelty'); sys.path.insert(0, 'reviews/duet-findings/triples')
import r417_fading as R

U1, U2 = 0.40, 0.25
GE, GW = (0.1529, 0.0186), (91.81, 6.60)            # Gaia DR3 SB1 (historical/gaia.json)
RHO = (np.arange(400) + 0.5) / 400
IR = 1 - U1 * (1 - np.sqrt(1 - RHO**2)) - U2 * (1 - np.sqrt(1 - RHO**2))**2
NORM = np.sum(IR * RHO)


def blocked(d, k):
    """fraction of a limb-darkened unit disk's light hidden by a disk of radius k at centre distance d"""
    d = np.atleast_1d(d)[:, None]; rho = RHO[None, :]
    with np.errstate(invalid='ignore', divide='ignore'):
        c = (rho**2 + d**2 - k**2) / (2 * rho * d)
    frac = np.where(d < 1e-9, (rho < k).astype(float), np.arccos(np.clip(c, -1, 1)) / np.pi)
    return np.sum(frac * IR[None, :] * rho, axis=1) / NORM


def kepler(M, e):
    E = M.copy()
    for _ in range(30):
        E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    return 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))


def flux(t, P, TA, r1, r2, J, ec, es, inc):
    """star 1 is eclipsed at TA (conjunction with nu + w = 90 deg)"""
    e = np.hypot(ec, es); w = np.arctan2(es, ec)
    nu_c = np.pi / 2 - w
    Ec = 2 * np.arctan2(np.sqrt(1 - e) * np.sin(nu_c / 2), np.sqrt(1 + e) * np.cos(nu_c / 2))
    Mc = Ec - e * np.sin(Ec)
    nu = kepler(Mc + 2 * np.pi * (t - TA) / P, e)
    r = (1 - e**2) / (1 + e * np.cos(nu))
    u = nu + w
    d = r * np.sqrt(1 - np.sin(inc)**2 * np.sin(u)**2)
    front2 = np.sin(u) > 0                           # star 2 nearer the observer: star 1 eclipsed
    L1, L2 = 1.0, J * (r2 / r1)**2
    out = np.ones_like(t)
    m = front2 & (d < r1 + r2)
    out[m] -= L1 * blocked(d[m] / r1, r2 / r1)
    m = (~front2) & (d < r1 + r2)
    out[m] -= L2 * blocked(d[m] / r2, r1 / r2)
    return (out - 1) / (L1 + L2) + 1


def smeared(t, cad, *p):
    n = 7 if cad > 0.015 else (3 if cad > 0.005 else 1)
    off = ((np.arange(n) + 0.5) / n - 0.5) * cad
    return np.mean([flux(t + o, *p) for o in off], axis=0)


def data():
    import r417_ffi as F, tess_cube as C
    from toi2008_ffi import phot
    out = []
    for s, (t, f) in sorted(R.load_qlp().items()):
        out.append((s, t, f, 'QLP'))
    for s, cam, ccd, col, row in F.positions():
        if s not in (99, 110): continue
        d = C.cached_cutout(s, cam, ccd, int(round(row)) - 8, int(round(col)) - 8, 15, 'tic131731452')
        t, y, _, _ = phot(d); out.append((s, t, y + 1, 'FFI'))
    sets = []
    for s, t, f, src in out:
        cad = np.median(np.diff(t)); tt, yy = [], []
        for T0, P in ((1554.93187, 13.033725), (1548.61485, 13.0333221)):
            for n, tc, dt, y in R.events(t, f, P, T0):
                tt.append(tc + dt); yy.append(y)
        if tt:
            sets.append(dict(s=s, src=src, cad=cad, t=np.concatenate(tt), y=np.concatenate(yy)))
    return sets


def fit(sets, free_k):
    ns = len(sets)
    p0 = [13.03355, 1554.932, 0.045, 0.040, 0.70, 0.005, 0.153] + [np.radians(88.5)] * ns + [1.0] * ns
    lo = [13.03, 1554.90, 0.02, 0.02, 0.1, -0.3, -0.5] + [np.radians(80)] * ns + [0.3] * ns
    hi = [13.04, 1554.96, 0.15, 0.15, 3.0, 0.3, 0.5] + [np.radians(90)] * ns + [3.0] * ns

    def res(p):
        g = p[:7]; out = []
        for j, S in enumerate(sets):
            k = p[7 + ns + j] if (free_k or S['src'] == 'FFI') else 1.0
            m = smeared(S['t'], S['cad'], g[0], g[1], g[2], g[3], g[4], g[5], g[6], p[7 + j])
            r = (S['y'] - (1 - k * (1 - m)))
            out.append(r / S['sig'])
        ecc = np.hypot(g[5], g[6]); w = np.degrees(np.arctan2(g[6], g[5]))
        out.append(np.array([(ecc - GE[0]) / GE[1], ((w - GW[0] + 180) % 360 - 180) / GW[1]]))   # Gaia SB1 e and omega
        return np.concatenate(out)

    for S in sets:
        S['sig'] = 1.4826 * np.median(np.abs(np.diff(S['y']))) / np.sqrt(2)
    s = least_squares(res, p0, bounds=(lo, hi), x_scale='jac')
    J = s.jac; chi = np.sum(s.fun**2); dof = len(s.fun) - len(s.x)
    C = np.linalg.pinv(J.T @ J) * max(chi / dof, 1)
    return s.x, np.sqrt(np.diag(C)), chi, dof


if __name__ == '__main__':
    sets = data()
    for free_k in (True, False):
        x, e, chi, dof = fit(sets, free_k)
        ns = len(sets)
        print(f"\n{'Depth scale free in every sector' if free_k else 'Depth scale 1 on QLP sectors (free on FFI)'}: chi2 {chi:.0f} for {dof}")
        names = ['P', 'T_A', 'r1', 'r2', 'J', 'ecosw', 'esinw']
        print('  ' + ', '.join(f'{n} {v:.6g} +- {s:.2g}' for n, v, s in zip(names, x[:7], e[:7])))
        ecc = np.hypot(x[5], x[6]); w = np.degrees(np.arctan2(x[6], x[5]))
        print(f'  e = {ecc:.4f}, w = {w:.1f} deg (star 1 eclipsed at T_A); (R1+R2)/a = {x[2] + x[3]:.4f}')
        tt = np.array([np.mean(S['t']) for S in sets]); ii = np.degrees(x[7:7 + ns]); ei = np.degrees(e[7:7 + ns])
        for S, tm, i_, ei_, k, ek in zip(sets, tt, ii, ei, x[7 + ns:], e[7 + ns:]):
            if not free_k and S['src'] == 'QLP': k, ek = 1.0, 0.0
            print(f'  s{S["s"]:3d} {S["src"]}  BTJD {tm:7.1f} ({2014 + (tm + 2457000 - 2456658.5) / 365.25:.2f})  i = {i_:.3f} +- {ei_:.3f} deg   depth scale {k:.3f} +- {ek:.3f}')
        yr = (tt - tt.mean()) / 365.25; W = 1 / ei**2
        A = np.vstack([np.ones_like(yr), yr]).T; Cv = np.linalg.inv(A.T @ (A * W[:, None])); c = Cv @ (A.T @ (W * ii))
        rr = ii - A @ c
        print(f'  di/dt = {c[1]:+.4f} +- {np.sqrt(Cv[1, 1]):.4f} deg/yr (chi2 about the line {np.sum(W * rr**2):.1f} for {ns - 2}; '
              f'errors scaled: +- {np.sqrt(Cv[1, 1] * max(1, np.sum(W * rr**2) / (ns - 2))):.4f})')
        b_now = [((1 - ecc**2) / (1 + ecc * np.sin(np.radians(w)))) * np.cos(np.radians(i_)) / (x[2] + x[3]) for i_ in ii]
        print(f'  impact at conjunction A in units of R1+R2: {b_now[0]:.3f} (first) to {b_now[-1]:.3f} (last); eclipses at A end when it reaches 1')
        if c[1] < 0:
            ib = np.degrees(np.arccos((x[2] + x[3]) * (1 + ecc * np.sin(np.radians(w))) / (1 - ecc**2)))
            ib2 = np.degrees(np.arccos((x[2] + x[3]) * (1 - ecc * np.sin(np.radians(w))) / (1 - ecc**2)))
            for lab, il in (('A', ib), ('B', ib2)):
                print(f'  eclipse {lab} vanishes at i = {il:.2f} deg: in {(il - ii[-1]) / c[1]:.1f} yr at the fitted rate (from {2014 + (tt[-1] + 2457000 - 2456658.5) / 365.25:.1f})')
