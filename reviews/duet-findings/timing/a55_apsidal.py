"""A55 (BD+60 397, TIC 11156440): eclipse geometry, radii and apsidal motion from TESS.
Both eclipses are flat-bottomed: at conjunction A (near periastron) the smaller star transits the larger one
(0.46 d long); at conjunction B (near apastron) the larger star hides the smaller one completely (1.30 d).
Steps:
1. Light curves from MAST's public AWS bucket (stpubdata): QLP sectors 18 and 85 (SAP_FLUX: QLP's detrended
   flux distorts both eclipses), TESS-SPOC sector 58 (PDCSAP) and QLP sector 58 (SAP) as a check. No sector of
   this star falls in the QLP clock-fault ranges (14-15, 100 on; time_offsets.py).
2. A two-sphere eclipse model (quadratic limb darkening u = 0.3, 0.2 for both stars, Keplerian orbit) fitted to
   the three sector-58 TESS-SPOC eclipses: e cos w, e sin w, i, R1/a, R2/a and star 2's share of the light.
3. Each eclipse timed on its own with that shape held fixed: centre, depth scale and a quadratic local baseline;
   errors from the residual-permutation spread when that exceeds the formal one.
4. The interval from conjunction A to conjunction B per orbit, its change per cycle, and the GR + tidal rate
   (apsidal_rates.py) with the fitted radii, Gaia's K1 and a mass grid for star 2.
Needs numpy, scipy, astropy. Run from the repository root:
    python3 reviews/duet-findings/timing/a55_apsidal.py > reviews/duet-findings/timing/a55-apsidal-output.txt
"""
import os, sys, urllib.request, numpy as np
from astropy.io import fits
from scipy.optimize import least_squares
sys.path.insert(0, 'reviews/duet-findings/timing')
from apsidal_rates import dw_gr, dw_tide, dinterval_dw, a_rsun

B = 'https://stpubdata.s3.amazonaws.com/'
CACHE = os.path.expanduser('~/.cache/eba-tess')
OUT = 'reviews/duet-findings/timing/'
P0 = 21.254868
FILES = {  # key: (bucket key, flux column, cadence in days, events (approximate centre, conjunction, half window))
    's18': ('mast/hlsp/qlp/s0018/0000/0000/1115/6440/hlsp_qlp_tess_ffi_s0018-0000000011156440_tess_v01_llc.fits', 'SAP_FLUX', 1800 / 86400,
            [(1801.373, 'A', 1.0), (1813.598, 'B', 1.6)]),
    's58': ('mast/hlsp/tess-spoc/s0058/target/0000/0000/1115/6440/hlsp_tess-spoc_tess_phot_0000000011156440-s0058_tess_v1_lc.fits', 'PDCSAP_FLUX', 200 / 86400,
            [(2885.372, 'A', 1.0), (2897.594, 'B', 1.6), (2906.627, 'A', 1.0)]),
    's58-qlp': ('mast/hlsp/qlp/s0058/0000/0000/1115/6440/hlsp_qlp_tess_ffi_s0058-0000000011156440_tess_v01_llc.fits', 'SAP_FLUX', 200 / 86400,
                [(2885.372, 'A', 1.0), (2897.594, 'B', 1.6), (2906.627, 'A', 1.0)]),
    's85': ('mast/hlsp/qlp/s0085/0000/0000/1115/6440/hlsp_qlp_tess_ffi_s0085-0000000011156440_tess_v01_llc.fits', 'SAP_FLUX', 200 / 86400,
            [(3620.259, 'B', 1.6), (3629.290, 'A', 1.0)]),
}


def load(key):
    k, col, cad, ev = FILES[key]
    os.makedirs(CACHE, exist_ok=True); f = os.path.join(CACHE, k.split('/')[-1])
    if not os.path.exists(f):
        urllib.request.urlretrieve(B + k, f + '.part'); os.rename(f + '.part', f)
    d = fits.open(f)[1].data
    t, y, q = np.array(d['TIME'], float), np.array(d[col], float), np.array(d['QUALITY'])
    m = np.isfinite(t) & np.isfinite(y)
    return t[m], y[m], q[m]


# ---- two-sphere eclipse model
NA = 400
def blocked(Ro, Rb, d, u1, u2):
    rho = (np.arange(NA) + 0.5) / NA * Ro; dr = Ro / NA
    mu = np.sqrt(1 - (rho / Ro) ** 2); w = (1 - u1 * (1 - mu) - u2 * (1 - mu) ** 2) * 2 * np.pi * rho * dr
    d = np.atleast_1d(d)[:, None]
    with np.errstate(invalid='ignore', divide='ignore'):
        f = np.arccos(np.clip((rho ** 2 + d ** 2 - Rb ** 2) / (2 * rho * np.maximum(d, 1e-12)), -1, 1)) / np.pi
    f = np.where(d + rho <= Rb, 1.0, f); f = np.where(rho >= d + Rb, 0.0, f); f = np.where(d >= rho + Rb, 0.0, f)
    return (f * w).sum(1) / w.sum()


def lc(t, tA, ecw, esw, inc, r1, r2, L2, P=P0, u=(0.3, 0.2)):
    """Relative flux; tA = conjunction A (nu + w = 90 deg, star 1 behind). Radii in units of a."""
    e = np.hypot(ecw, esw); w = np.arctan2(esw, ecw)
    nuA = np.pi / 2 - w; EA = 2 * np.arctan2(np.sqrt(1 - e) * np.sin(nuA / 2), np.sqrt(1 + e) * np.cos(nuA / 2))
    M = np.mod(2 * np.pi * (t - tA) / P + EA - e * np.sin(EA), 2 * np.pi); E = M.copy()
    for _ in range(30): E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    nu = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2)); r = 1 - e * np.cos(E)
    i = np.radians(inc); x = r * np.cos(nu + w); y = r * np.sin(nu + w) * np.cos(i); z = r * np.sin(nu + w) * np.sin(i)
    d = np.hypot(x, y); f = np.ones_like(t); s1 = z > 0
    if s1.any(): f[s1] -= (1 - L2) * blocked(r1, r2, d[s1], *u)
    if (~s1).any(): f[~s1] -= L2 * blocked(r2, r1, d[~s1], *u)
    return f


def supersampled(t, p, cad):
    n = 7 if cad > 0.01 else 3
    return np.mean([lc(t + (j - (n - 1) / 2) / n * cad, *p) for j in range(n)], axis=0)


def segments(key):
    t, y, q = load(key); out = []
    for tc, conj, hw in FILES[key][3]:
        s = np.abs(t - tc) < hw; tt, yy = t[s], y[s]
        out.append([tt, yy / np.median(yy[np.abs(tt - tc) > hw - 0.4]), tc, conj])
    return out


def fit_events(segs, p, cad, free, order=2, clip=5):
    """Least squares over the segments; free: indices of p left free (+ a depth scale); local polynomial baselines."""
    keep = [np.ones(len(s[0]), bool) for s in segs]
    def res(x):
        pp = list(p); [pp.__setitem__(j, v) for j, v in zip(free, x[:-1])]; out = []
        for (tt, yy, tc, _), k in zip(segs, keep):
            m = 1 - x[-1] * (1 - supersampled(tt[k], pp, cad))
            A = np.vstack([m * (tt[k] - tc) ** j for j in range(order + 1)]).T
            out.append(A @ np.linalg.lstsq(A, yy[k], rcond=None)[0] - yy[k])
        return np.concatenate(out)
    x0 = [p[j] for j in free] + [1.0]; sc = [{0: 1e-3, 1: 1e-4, 2: 1e-3, 3: 0.05, 4: 1e-4, 5: 1e-4, 6: 1e-3}[j] for j in free] + [1e-2]
    for _ in range(5):
        s = least_squares(res, x0, x_scale=sc); x0 = s.x
        r = s.fun; mad = 1.4826 * np.median(np.abs(r)); i0 = 0; changed = False
        for j in range(len(segs)):
            n = keep[j].sum(); bad = np.where(keep[j])[0][np.abs(r[i0:i0 + n]) > clip * mad]; i0 += n
            if len(bad): keep[j][bad] = False; changed = True
        if not changed: break
    J = s.jac; sig = np.std(s.fun); C = np.linalg.inv(J.T @ J) * sig ** 2
    return s.x, np.sqrt(np.diag(C)), sig, keep, res


def main():
    print(__doc__.split('\n')[0])
    # 2. geometry from sector 58 TESS-SPOC
    segs = segments('s58'); cad = FILES['s58'][2]; global segs58; segs58 = segs
    p = [2885.372, 0.10, 0.45, 89.5, 0.08, 0.035, 0.18]
    x, ex, sig, _, _ = fit_events(segs, p, cad, free=[0, 1, 2, 3, 4, 5, 6])
    geo = list(x[:7]); names = ['t_A (BTJD)', 'e cos w', 'e sin w', 'i (deg)', 'R1/a', 'R2/a', 'L2/(L1+L2)']
    print('\nGeometry from the three sector-58 TESS-SPOC eclipses (rms %.2f ppt):' % (sig * 1e3))
    for n, v, e in zip(names, x, ex): print(f'  {n:12s} {v:.5f} ± {e:.5f} (formal)')
    e_ = np.hypot(geo[1], geo[2]); w_ = np.degrees(np.arctan2(geo[2], geo[1]))
    J = (geo[6] / (1 - geo[6])) / (geo[5] / geo[4]) ** 2
    print(f'  e = {e_:.4f}, omega = {w_:.2f} deg (Gaia DR3 SB1: 0.459 ± 0.039, 85.3 ± 2.9); star 2 / star 1 TESS surface brightness {J:.2f}')
    # 2a. limb darkening: other fixed pairs
    global lc
    base_lc = lc
    for uu in ((0.2, 0.2), (0.4, 0.2), (0.25, 0.3), (0.45, 0.05)):
        lc = lambda t, *a, P=P0, u=uu: base_lc(t, *a, P=P, u=u)
        xu, _, su, _, _ = fit_events(segs, p, cad, free=[0, 1, 2, 3, 4, 5, 6])
        print(f'  limb darkening {uu}: e cos w {xu[1]:.5f} e sin w {xu[2]:.4f} i {xu[3]:.2f} R1/a {xu[4]:.4f} R2/a {xu[5]:.4f} L2 {xu[6]:.4f} rms {su * 1e3:.3f} ppt')
    lc = base_lc
    # 2b. the same geometry per sector (e cos w, e sin w free)
    print('\nPer-sector e cos w and e sin w (i, radii, light ratio held; depth scale free):')
    for key in ['s18', 's58', 's58-qlp', 's85']:
        sg = segments(key); g = list(geo); n0 = round((sg[0][2] - geo[0]) / P0); g[0] = geo[0] + n0 * P0
        xx, ee, sg_, _, _ = fit_events(sg, g, FILES[key][2], free=[0, 1, 2])
        print(f'  {key:8s} e cos w {xx[1]:.5f} ± {ee[1]:.5f}   e sin w {xx[2]:.4f} ± {ee[2]:.4f}   omega {np.degrees(np.arctan2(xx[2], xx[1])):.3f}')
    # 3. single-event times
    global DGEO
    tt_ = np.linspace(geo[0] + 11.5, geo[0] + 13.0, 30001); z = lc(tt_, *geo)
    DGEO = tt_[np.argmin(z)] - geo[0]   # B minimum (flat bottom: use the mid-point of the flat part)
    flat = tt_[z < z.min() + 1e-9]; DGEO = 0.5 * (flat[0] + flat[-1]) - geo[0]
    print(f'\nModel interval from conjunction A to the middle of eclipse B: {DGEO:.5f} d')
    print('\nSingle-event times (shape fixed at the sector-58 geometry; centre, depth scale, quadratic baseline):')
    rows = []
    for key in ['s18', 's58', 's58-qlp', 's85']:
        cad = FILES[key][2]
        for seg in segments(key):
            tt, yy, tc, conj = seg
            g = list(geo); n = round((tc - geo[0] - (0 if conj == 'A' else 12.224)) / P0); g[0] = geo[0] + n * P0
            xx, ee, s_, keep, res = fit_events([seg], g, cad, free=[0])
            # residual permutation for red noise
            r0 = res(xx); k = keep[0]; mdl = yy[k] + r0
            shifts = []
            for j in range(0, len(r0), max(1, len(r0) // 30)):
                seg2 = [tt[k], mdl - np.roll(r0, j), tc, conj]
                x2, _, _, _, _ = fit_events([seg2], g, cad, free=[0], clip=99); shifts.append(x2[0])
            err = max(ee[0], np.std(shifts))
            tev = xx[0] + (DGEO if conj == 'B' else 0.0)   # a B event's fit gives the A time its shape implies
            rows.append((key, conj, n, tev, err, ee[0], xx[1], s_))
            print(f'  {key:8s} {conj} cycle {n:4d}  t = {tev:.5f} ± {err * 1440:.2f} min (formal {ee[0] * 1440:.2f})  depth scale {xx[1]:.3f}  rms {s_ * 1e3:.2f} ppt')
    with open(OUT + 'a55-eclipse-times.csv', 'w') as f:
        f.write('product,conjunction,cycle,t_btjd,err_min,formal_err_min,depth_scale,rms_ppt\n')
        for r in rows: f.write(f'{r[0]},{r[1]},{r[2]},{r[3]:.6f},{r[4] * 1440:.3f},{r[5] * 1440:.3f},{r[6]:.4f},{r[7] * 1e3:.3f}\n')
    # 4. interval A -> B per orbit
    T = {(r[0], r[1], r[2]): (r[3], r[4]) for r in rows}
    def D(key, cyc, A=None):
        tB, eB = T[(key, 'B', cyc)]; tA, eA = A if A else T[(key, 'A', cyc)]
        return tB - tA, np.hypot(eA, eB)
    print('\nInterval from conjunction A to conjunction B (same orbit):')
    d18 = D('s18', -51); d58 = D('s58', 0); d58q = D('s58-qlp', 0)
    # sector 85: B (cycle 34) with A of the same cycle from the A ephemeris of sectors 18 and 58, or from its own
    # A event one cycle later (the A event of sector 85 lies in scattered light)
    a = np.array([(r[2], r[3], r[4]) for r in rows if r[0] in ('s18', 's58') and r[1] == 'A'])
    w = 1 / a[:, 2] ** 2; Am = np.vstack([np.ones(len(a)), a[:, 0]]).T; C = np.linalg.inv(Am.T @ (Am * w[:, None])); pa = C @ (Am.T @ (w * a[:, 1]))
    tA34 = pa[0] + 34 * pa[1]; etA34 = np.sqrt(C[0, 0] + 34 ** 2 * C[1, 1] + 2 * 34 * C[0, 1])
    d85e = D('s85', 34, A=(tA34, etA34))
    tA35, eA35 = T[('s85', 'A', 35)]; d85o = (T[('s85', 'B', 34)][0] - (tA35 - pa[1]), np.hypot(eA35, T[('s85', 'B', 34)][1]))
    print(f'  A ephemeris from sectors 18 + 58: P = {pa[1]:.6f} ± {np.sqrt(C[1, 1]) * 86400:.2f} s; sector 85 A event is {(tA35 - pa[0] - 35 * pa[1]) * 1440:+.2f} min off it')
    for lab, (v, e), cyc in [('2019 s18', d18, -51), ('2022 s58', d58, 0), ('2022 s58 QLP', d58q, 0),
                             ('2024 s85, A from the 2019-22 ephemeris', d85e, 34), ('2024 s85, A from its own event', d85o, 34)]:
        print(f'  {lab:40s} cycle {cyc:4d}  {v:.5f} d ± {e * 1440:.2f} min  ({(v - d58[0]) * 1440:+.2f} min vs 2022)')
    floor = abs(T[('s58', 'B', 0)][0] - T[('s58-qlp', 'B', 0)][0])
    print(f'  product floor (TESS-SPOC minus QLP on the same sector-58 B eclipse): {floor * 1440:.2f} min, added to each interval below')
    pts = [(-51, d18), (0, d58), (34, d85e)]
    c = np.array([q[0] for q in pts]); v = np.array([q[1][0] for q in pts]); ev = np.hypot([q[1][1] for q in pts], floor)
    Am = np.vstack([np.ones(3), c]).T; W = 1 / ev ** 2; Cc = np.linalg.inv(Am.T @ (Am * W[:, None])); pc = Cc @ (Am.T @ (W * v))
    chi = np.sum(((v - Am @ pc) / ev) ** 2)
    print(f'  line through 2019, 2022 and 2024 (A from the ephemeris): {pc[1] * 86400:+.2f} ± {np.sqrt(Cc[1, 1]) * 86400:.2f} s per cycle, chi2 {chi:.1f} for 1 dof')
    # same-product series: QLP in all three years (sector 58's QLP B time sits 0.8 min later than TESS-SPOC's)
    pts = [(-51, d18), (0, d58q), (34, d85e)]
    c = np.array([q[0] for q in pts]); v = np.array([q[1][0] for q in pts]); ev = np.array([q[1][1] for q in pts])
    Am = np.vstack([np.ones(3), c]).T; W = 1 / ev ** 2; Cc = np.linalg.inv(Am.T @ (Am * W[:, None])); pc = Cc @ (Am.T @ (W * v))
    chi = np.sum(((v - Am @ pc) / ev) ** 2)
    print(f'  QLP only (2019, 2022, 2024): {pc[1] * 86400:+.2f} ± {np.sqrt(Cc[1, 1]) * 86400:.2f} s per cycle, chi2 {chi:.2f} for 1 dof; '
          f'steps {(d58q[0] - d18[0]) / 51 * 86400:+.2f} and {(d85e[0] - d58q[0]) / 34 * 86400:+.2f} s per cycle')
    # cadence check: sector-58 TESS-SPOC binned to 30 min (sector 18's cadence) and timed the same way
    sh = []
    for seg in segs58:
        tt, yy, tc, conj = seg; edges = np.arange(tt.min(), tt.max(), 1800 / 86400); ix = np.digitize(tt, edges)
        ok = [k for k in np.unique(ix) if (ix == k).sum() >= 8]
        tb = np.array([tt[ix == k].mean() for k in ok]); yb = np.array([yy[ix == k].mean() for k in ok])
        g = list(geo); n = round((tc - geo[0] - (0 if conj == 'A' else DGEO)) / P0); g[0] = geo[0] + n * P0
        xb, _, _, _, _ = fit_events([[tb, yb, tc, conj]], g, 1800 / 86400, free=[0]); sh.append((xb[0] - g[0]) * 1440)
    print(f'  30-min binning of sector 58 moves the A and B times by {", ".join(f"{x:+.2f}" for x in sh)} min')
    # the sector-85 A event: background and ingress-only time
    t, yv, q = load('s85'); d = fits.open(os.path.join(CACHE, FILES['s85'][0].split('/')[-1]))[1].data
    tb, bk = np.array(d['TIME'], float), np.array(d['SAP_BKG'], float)
    for lab, lo, hi in (('B event (3620.26)', 3618.8, 3621.8), ('A event (3629.29)', 3628.3, 3630.3)):
        m = (tb > lo) & (tb < hi) & np.isfinite(bk)
        print(f'  sector 85 {lab}: median background {np.median(bk[m]):.0f}, 5-95% {np.percentile(bk[m], 5):.0f} to {np.percentile(bk[m], 95):.0f}; quality-flagged {np.mean(q[(t > lo) & (t < hi)] != 0):.0%}')
    seg = [s_ for s_ in segments('s85') if s_[3] == 'A'][0]; g = list(geo); g[0] = geo[0] + 35 * P0
    halves = {}
    for lab, m in (('ingress', seg[0] < seg[2] + 0.02), ('egress', seg[0] > seg[2] - 0.02)):
        xh, eh, _, _, _ = fit_events([[seg[0][m], seg[1][m], seg[2], 'A']], g, FILES['s85'][2], free=[0], order=1); halves[lab] = (xh[0], eh[0])
    print('  sector 85 A event from its ingress alone %.5f ± %.2f min, from its egress alone %.5f ± %.2f min' % (halves['ingress'][0], halves['ingress'][1] * 1440, halves['egress'][0], halves['egress'][1] * 1440))
    d85i = (T[('s85', 'B', 34)][0] - (halves['ingress'][0] - pa[1]), np.hypot(halves['ingress'][1], T[('s85', 'B', 34)][1]))
    print(f'  2024 s85, A from the ingress alone: {d85i[0]:.5f} d ± {d85i[1] * 1440:.2f} min ({(d85i[0] - d58[0]) * 1440:+.2f} min vs 2022)')
    # Table A1b's ephemeris for this star (P 21.254843 +- 0.000012, T0 BJD 2458801.37455 +- 0.00065)
    print('  A times against Table A1b (P 21.254843, T0 BTJD 1801.37455): ' + ', '.join(
        f'{r[0]} {(r[3] - 1801.37455 - round((r[3] - 1801.37455) / 21.254843) * 21.254843) * 1440:+.2f} min' for r in rows if r[1] == 'A' and r[0] != 's58-qlp'))
    r1 = (d58[0] - d18[0]) / 51 * 86400; er1 = np.hypot(d58[1], d18[1]) / 51 * 86400
    r2 = (d85e[0] - d58[0]) / 34 * 86400; er2 = np.hypot(d85e[1], d58[1]) / 34 * 86400
    r3 = (d85o[0] - d58[0]) / 34 * 86400; er3 = np.hypot(d85o[1], d58[1]) / 34 * 86400
    print(f'  change per cycle: 2019-22 {r1:+.2f} ± {er1:.2f} s; 2022-24 {r2:+.2f} ± {er2:.2f} s (A from the ephemeris) or {r3:+.2f} ± {er3:.2f} s (A from the sector-85 event)')
    # GR + tides with the fitted radii
    e = e_; w = np.radians(w_); K, eK = 54.935, 3.523
    dIdw = dinterval_dw(e, w, P0, 'A')
    print(f'\nExpected change per cycle of the A-to-B interval (dI/dw = {dIdw * 1440 * np.pi / 180:.1f} min per degree):')
    print('  M2    K1    M1    a     R1    R2   GR only   GR+tides k2=0.002 / 0.004 / 0.006 (s per cycle)')
    for M2 in (1.4, 1.6, 1.8, 2.0):
        for KK in (K - eK, K, K + eK):
            f = 1.0361e-7 * KK ** 3 * P0 * (1 - e ** 2) ** 1.5 / np.sin(np.radians(geo[3])) ** 3
            Mt = np.sqrt(M2 ** 3 / f); M1 = Mt - M2; aa = a_rsun(P0, Mt); R1, R2 = geo[4] * aa, geo[5] * aa
            gr = dw_gr(P0, M1, M2, e); tot = [gr + dw_tide(P0, M1, M2, R1, R2, e, k) for k in (0.002, 0.004, 0.006)]
            print(f'  {M2:.1f} {KK:5.1f} {M1:5.2f} {aa:5.1f} {R1:5.2f} {R2:5.2f}  {dIdw * gr * 86400:+6.2f}   ' + ' / '.join(f'{dIdw * x * 86400:+6.2f}' for x in tot))
    print('  The forecast in apsidal-forecast.csv (TIC radius 6.56 Rsun for star 1, 1 Msun) gives 93 min over 2019.5-2028.5, about -36 s per cycle.')


if __name__ == '__main__':
    main()
