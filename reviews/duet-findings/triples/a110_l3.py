"""A110 (TIC 158544874): does third light change the tilt rate, and what tilt rate can Gaia DR4's outer orbit drive?
Reads a110-tilt-sectors.csv (a110_tilt.py's one-photometry cube fits of the seven primary-eclipse sectors) and refits
a110_tilt.py's two-limb-darkened-star model (batman, quadratic u 0.4, 0.25; radius ratio k <= 1, surface-brightness
ratio J, a/R1, impact parameter b moving linearly in time, e = 0) to the seven T14 and seven depths, now with a constant
third light L3 diluting every depth: free, and on a grid 0-0.6 with the rest refitted. Then the radius ratio k, which
runs to its bound of 1, held on a grid 0.7-1.3 with J, a/R1, b and db/dt refitted (L3 = 0), the tilt rate at each. The tilt rate
di/dt = (db/dt) / (a/R1) / sqrt(1 - (b/(a/R1))^2) and its error come from the fit's full covariance (a/R1 included),
the errors scaled by sqrt(chi2/dof) where that exceeds 1.
DR4 budget: quadrupole nodal precession of the inner orbit, d(cos i1)/dt = (3 pi/2)(m3/Mtot) P1/P3^2 (1 - e3^2)^-1.5
cos j (z . (n3 x n1)) (precession_rate_check.py reproduces the rate to 0.3%). With the pair edge-on, cos j = sin i3 cos dOmega
and z . (n3 x n1) = sin i3 sin dOmega, so the largest rate over the unknown node difference is that rate x sin^2(i3)/2
(0.469 at DR4's i3 = 104.4 deg; 1/2 with i3 unknown), with DR4's NSS Orbital row
(P3 1076.47 d, e3 0.2495, a0 1.0666 +- 0.0206 mas, parallax 4.2167 mas) and a dark third star, which gives the least m3
for that a0: a0/plx = a_rel m3/Mtot.
Last, the k grid again on camera 2's five sectors alone (10, 36, 63, 90, 100: one camera, CCDs 3-4) and with a 5% depth floor,
since sectors 99 and 111 fall on cameras 3 and 4; and all seven sectors with a free depth scale for cameras 3 and 4.
Run from the repository root:  python3 reviews/duet-findings/triples/a110_l3.py > reviews/duet-findings/triples/a110-l3-output.txt"""
import os, csv, math
import numpy as np, batman
from scipy.optimize import least_squares
H = os.path.dirname(os.path.abspath(__file__))
P1 = 22.039984
rows = list(csv.DictReader(open(os.path.join(H, 'a110-tilt-sectors.csv'))))
s = np.array([int(r['sector']) for r in rows]); t = 2018.57 + 27.4*(s - 1)/365.25
T = np.array([float(r['T14_h']) for r in rows]); eT = np.array([float(r['T14_err_h'])*math.sqrt(max(1, float(r['chi2nu']))) for r in rows])
D = np.array([float(r['depth_ppt']) for r in rows]); eD = np.hypot([float(r['depth_err_ppt']) for r in rows], 0.02*D)


def phys(z, tt, L3):
    k, Jr, aR, b0, b1 = z; oT, oD = [], []
    for x in np.atleast_1d(tt):
        b = b0 + b1*(x - 2023); inc = math.degrees(math.acos(min(1, abs(b)/aR))); arg = (1 + k)**2 - b**2
        if arg <= 0: oT.append(0.0); oD.append(0.0); continue
        oT.append(P1/math.pi*math.asin(min(1, math.sqrt(arg)/(aR*math.sin(math.radians(inc)))))*24)
        pp = batman.TransitParams(); pp.t0 = 0; pp.per = P1; pp.rp = k; pp.a = aR; pp.inc = inc; pp.ecc = 0; pp.w = 90
        pp.u = [0.4, 0.25]; pp.limb_dark = 'quadratic'
        oD.append((1 - L3)*(1 - batman.TransitModel(pp, np.array([0.0])).light_curve(pp)[0])/(1 + k*k*Jr)*1e3)
    return np.array(oT), np.array(oD)


def fit(L3=None):
    best = None
    lo, hi = [0.2, 0.05, 5, 0, -0.3], [1.0, 3, 80, 2, 0.3]
    for k0 in (0.6, 0.85, 1.0):
        for J0 in (0.5, 1.0, 1.8):
            for b0 in (0.1, 0.4, 0.8):
                for l0 in ((0.0, 0.2, 0.4) if L3 is None else (L3,)):
                    x0 = [k0, J0, 30.0, b0*(1 + k0), 0.03] + ([l0] if L3 is None else [])
                    lo_ = lo + ([0.0] if L3 is None else []); hi_ = hi + ([0.8] if L3 is None else [])
                    f = (lambda z: np.r_[(phys(z[:5], t, z[5])[0] - T)/eT, (phys(z[:5], t, z[5])[1] - D)/eD]) if L3 is None else \
                        (lambda z: np.r_[(phys(z, t, L3)[0] - T)/eT, (phys(z, t, L3)[1] - D)/eD])
                    try: r = least_squares(f, np.clip(x0, np.array(lo_) + 1e-6, np.array(hi_) - 1e-6), bounds=(lo_, hi_))
                    except Exception: continue
                    if best is None or r.cost < best.cost: best = r
    return best


def rate(r):
    z = r.x; k, Jr, aR, b0, b1 = z[:5]
    g = lambda q: q[4]/q[2]/math.sqrt(1 - (q[3]/q[2])**2)
    c2 = 2*r.cost; dof = 14 - len(z); cov = np.linalg.pinv(r.jac.T @ r.jac)*max(1, c2/dof)
    grad = np.zeros(len(z)); h = 1e-6
    for i in range(len(z)):
        q1 = np.array(z, float); q2 = q1.copy(); q1[i] += h; q2[i] -= h; grad[i] = (g(q1) - g(q2))/(2*h)
    e_full = math.sqrt(grad @ cov @ grad); e_b1 = math.sqrt(cov[4, 4])/aR
    return math.degrees(g(z)), math.degrees(e_full), math.degrees(e_b1), c2, dof, np.sqrt(np.diag(cov))


print('A110 primary eclipse, seven cube sectors (a110-tilt-sectors.csv), two stars with third light')
r0 = fit(0.0); d0, e0, eb0, c20, dof0, _ = rate(r0)
print(f'  L3 = 0 (a110_tilt.py): k {r0.x[0]:.3f} J {r0.x[1]:.2f} a/R1 {r0.x[2]:.1f} b(2023) {r0.x[3]:.3f} db/dt {r0.x[4]:+.4f}/yr; chi2 {c20:.1f} for {dof0}; '
      f'di/dt {d0:.3f} deg/yr, +- {eb0:.3f} from db/dt alone, +- {e0:.3f} with the full covariance')
rf = fit(None); df, ef, ebf, c2f, doff, sd = rate(rf)
print(f'  L3 free: L3 {rf.x[5]:.3f} +- {sd[5]:.3f}, k {rf.x[0]:.3f} J {rf.x[1]:.2f} a/R1 {rf.x[2]:.1f} b(2023) {rf.x[3]:.3f}; chi2 {c2f:.1f} for {doff}; '
      f'di/dt {df:.3f} +- {ef:.3f} deg/yr (full covariance)')
print('  L3 grid (rest refitted): L3, chi2, di/dt deg/yr, error (full covariance), k, a/R1')
prof = []
for L in (0.0, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6):
    r = fit(L); d, e, _, c2, dof, _ = rate(r); prof.append((L, c2, d, e))
    print(f'    {L:4.2f}  {c2:6.1f}  {d:.3f}  {e:.3f}  {r.x[0]:.3f}  {r.x[2]:.1f}')
c2min = min(p[1] for p in prof); ok = [p for p in prof if p[1] <= c2min + 4]
print(f'  within delta-chi2 4 of the best grid point: L3 {min(p[0] for p in ok):.2f}-{max(p[0] for p in ok):.2f}, '
      f'di/dt {min(p[2] - p[3] for p in ok):.3f}-{max(p[2] + p[3] for p in ok):.3f} deg/yr (1-sigma envelope)')

print('  k held (L3 = 0; J, a/R1, b, db/dt refitted): k, chi2, delta chi2, di/dt deg/yr, a/R1, b(2023)')
kp = []
for kk in (0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 1.0, 1.05, 1.1, 1.15, 1.2, 1.3):
    best = None
    for J0 in (0.5, 1.0, 1.8):
        for b0 in (0.1, 0.4, 0.8, 1.2):
            f = lambda z: np.r_[(phys([kk] + list(z), t, 0)[0] - T)/eT, (phys([kk] + list(z), t, 0)[1] - D)/eD]
            try: r = least_squares(f, [J0, 30.0, b0, 0.03], bounds=([0.05, 5, 0, -0.3], [5, 80, 3, 0.3]))
            except Exception: continue
            if best is None or r.cost < best.cost: best = r
    z = best.x; kp.append((kk, 2*best.cost, math.degrees(z[3]/z[1]/math.sqrt(1 - (z[2]/z[1])**2)), z[1], z[2]))
m = min(p[1] for p in kp)
for p in kp: print(f'    {p[0]:4.2f}  {p[1]:6.1f}  {p[1] - m:5.1f}  {p[2]:.4f}  {p[3]:5.1f}  {p[4]:.3f}')
okk = [p for p in kp if p[1] - m <= 1]; ok4 = [p for p in kp if p[1] - m <= 4]
print(f'  di/dt over k with delta chi2 <= 1: {min(p[2] for p in okk):.3f}-{max(p[2] for p in okk):.3f}; <= 4: {min(p[2] for p in ok4):.3f}-{max(p[2] for p in ok4):.3f} deg/yr '
      f'(k = 1 gives the largest rate)')
KMIN = min(p[2] for p in ok4)

P3, e3, a0, ea0, plx = 1076.47, 0.2495, 1.0666, 0.0206, 4.2167
i3 = 104.403; GEO = math.sin(math.radians(i3))**2/2
K = 1.5*math.pi*P1/P3**2*(1 - e3**2)**-1.5*365.25*GEO
print(f'\nDR4 budget: largest di/dt = {math.degrees(K):.4f} (m3/Mtot) deg/yr at the best node difference (geometry factor sin^2 i3/2 = {GEO:.3f})')
for M12 in (2.05, 2.35):
    def a1(m3): return ((M12 + m3)*(P3/365.25)**2)**(1/3)*m3/(M12 + m3)
    lo = [m for m in np.linspace(0.01, 2, 20000) if a1(m) >= (a0 - ea0)/plx][0]
    md = [m for m in np.linspace(0.01, 2, 20000) if a1(m) >= a0/plx][0]
    hi = [m for m in np.linspace(0.01, 2, 20000) if a1(m) >= (a0 + ea0)/plx][0]
    rmax = math.degrees(K)*md/(M12 + md)
    need = lambda dd: (lambda q: q*M12/(1 - q))(math.radians(dd)/K)
    print(f'  pair {M12} Msun: dark m3 {md:.3f} ({lo:.3f}-{hi:.3f}) drives at most {rmax:.4f} deg/yr; '
          f'the L3 = 0 rate {d0:.3f} +- {e0:.3f} sits {(d0 - rmax)/e0:.1f} sigma above it and needs m3 >= {need(d0):.3f}; '
          f'the L3-free rate {df:.3f} +- {ef:.3f} sits {(df - rmax)/ef:.1f} sigma above; '
          f'the k profile reaches {KMIN:.3f} within delta chi2 4')


print('\nVariants, k held (chi2, di/dt deg/yr at k 0.7, 0.8, 0.9, 1.0):')
for lab, sel, floor in (('all seven sectors, 2% depth floor', lambda r: True, 0.02), ('all seven, 5% floor', lambda r: True, 0.05),
                        ('camera 2 only (five sectors), 2% floor', lambda r: r['cam'] == '2', 0.02), ('camera 2 only, 5% floor', lambda r: r['cam'] == '2', 0.05)):
    rr = [r for r in rows if sel(r)]
    sv = np.array([int(r['sector']) for r in rr]); tv = 2018.57 + 27.4*(sv - 1)/365.25
    Tv = np.array([float(r['T14_h']) for r in rr]); eTv = np.array([float(r['T14_err_h'])*math.sqrt(max(1, float(r['chi2nu']))) for r in rr])
    Dv = np.array([float(r['depth_ppt']) for r in rr]); eDv = np.hypot([float(r['depth_err_ppt']) for r in rr], floor*Dv)
    out = []
    for kk in (0.7, 0.8, 0.9, 1.0):
        best = None
        for J0 in (0.5, 1.0, 1.8):
            for b0 in (0.1, 0.4, 0.8, 1.2):
                f = lambda z: np.r_[(phys([kk] + list(z), tv, 0)[0] - Tv)/eTv, (phys([kk] + list(z), tv, 0)[1] - Dv)/eDv]
                try: r = least_squares(f, [J0, 30.0, b0, 0.03], bounds=([0.05, 5, 0, -0.3], [5, 80, 3, 0.3]))
                except Exception: continue
                if best is None or r.cost < best.cost: best = r
        z = best.x; out.append(f'{2*best.cost:.1f}, {math.degrees(z[3]/z[1]/math.sqrt(1 - (z[2]/z[1])**2)):.3f}')
    print(f'  {lab}: ' + ' | '.join(out))

print('  all seven, cameras 3 and 4 with free depth scales (camera 2 the reference), 2% floor: k, chi2, di/dt, scale cam 3, scale cam 4')
cam = np.array([r['cam'] for r in rows])
for kk in (0.7, 0.8, 0.9, 1.0):
    best = None
    for J0 in (0.5, 1.0, 1.8):
        for b0 in (0.1, 0.4, 0.8, 1.2):
            def f(z):
                mT, mD = phys([kk] + list(z[:4]), t, 0); sc = np.where(cam == '3', z[4], np.where(cam == '4', z[5], 1.0))
                return np.r_[(mT - T)/eT, (mD*sc - D)/eD]
            try: r = least_squares(f, [J0, 30.0, b0, 0.03, 1.0, 1.0], bounds=([0.05, 5, 0, -0.3, 0.5, 0.5], [5, 80, 3, 0.3, 1.5, 1.5]))
            except Exception: continue
            if best is None or r.cost < best.cost: best = r
    z = best.x
    print(f'    {kk:.1f}  {2*best.cost:5.1f}  {math.degrees(z[3]/z[1]/math.sqrt(1 - (z[2]/z[1])**2)):.3f}  {z[4]:.3f}  {z[5]:.3f}')

# camera 4's depth scale as measured on steady eclipsers (s111_camera_depths.py): rows on camera 4 in sector 111 with two or
# more earlier cube sectors agreeing to chi2/dof < 10, their sector-111 depth over their 2025-26 mean, weighted with a 1% floor
SC = list(csv.DictReader(open(os.path.join(H, 's111-camera-depths.csv'))))
st = [x for x in SC if x['cam'] == '4' and x['row_id'] != 'A110' and int(x['earlier_n']) >= 2 and float(x['earlier_chi2nu']) < 10]
rv = np.array([float(x['ratio']) for x in st]); er = np.hypot([float(x['ratio_err']) for x in st], 0.01); ww = 1/er**2
S4, ES4 = (ww*rv).sum()/ww.sum(), 1/math.sqrt(ww.sum())
print(f'  camera 4 scale held near the steady eclipsers\' {S4:.4f} +- {ES4:.4f} ({len(st)} rows: ' + ', '.join(x["row_id"] for x in st) +
      '), camera 3 free, 2% floor: k, chi2 (with the prior term), di/dt, scale cam 3, scale cam 4')
for kk in (0.7, 0.8, 0.9, 1.0):
    best = None
    for J0 in (0.5, 1.0, 1.8):
        for b0 in (0.1, 0.4, 0.8, 1.2):
            def f(z):
                mT, mD = phys([kk] + list(z[:4]), t, 0); sc = np.where(cam == '3', z[4], np.where(cam == '4', z[5], 1.0))
                return np.r_[(mT - T)/eT, (mD*sc - D)/eD, (z[5] - S4)/ES4]
            try: r = least_squares(f, [J0, 30.0, b0, 0.03, 1.0, 1.0], bounds=([0.05, 5, 0, -0.3, 0.5, 0.5], [5, 80, 3, 0.3, 1.5, 1.5]))
            except Exception: continue
            if best is None or r.cost < best.cost: best = r
    z = best.x
    print(f'    {kk:.1f}  {2*best.cost:5.1f}  {math.degrees(z[3]/z[1]/math.sqrt(1 - (z[2]/z[1])**2)):.3f}  {z[4]:.3f}  {z[5]:.3f}')
    tf = np.array([2018.57 + 27.4*(113.5 - 1)/365.25, 2028.0, 2030.0]); fT, fD = phys([kk] + list(z[:4]), tf, 0)
    print(f'         forecast (camera-2 depth scale) T14 / depth at {tf[0]:.2f} (sectors 113-114), 2028.0, 2030.0: ' +
          ', '.join(f'{a:.2f} h / {b:.0f} ppt' for a, b in zip(fT, fD)))
