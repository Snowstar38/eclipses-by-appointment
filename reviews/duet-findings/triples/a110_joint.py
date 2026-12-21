"""A110 (TIC 158544874): what radius ratio and third light do the primary and secondary eclipses allow together?
a110_l3.py fits only the primary eclipse, where the companion's surface brightness J and any third light L3 enter as one
dilution and cannot be told apart. The secondary eclipse (0.505 P later, a110-secondary-sectors.csv: a110_tilt.one_sec on
the camera-2 sectors 10, 36, 63, 90 and 100, the same photometry and trapezoid) measures J directly: within a sector both
eclipses share the camera's dilution, and for circular orbits they share the overlap area, so their depth ratio is the
surface-brightness ratio weighted by each star's limb darkening over the overlap.
Model: two quadratically limb-darkened discs (u 0.4, 0.25 for both), radius ratio k = R2/R1, disc-averaged surface-
brightness ratio J (L2/L1 = k^2 J), third light l3 = L3/L1, a/R1, impact parameter b = b0 + b1 (t - 2023) in R1 units,
e = 0. The light lost is B(k, z)/(1 + k^2 J + l3) in the primary and k^2 J B(1/k, z/k)/(1 + k^2 J + l3) in the secondary, with
B(p, z) the limb-darkened fraction of a unit disc's light behind a disc of radius p at centre distance z (radial quadrature)
and z the projected separation in R1; each model eclipse is sampled at its sector's cadence, exposure-averaged, and measured
with precession_cube.one's own window and trapezoid (precession_budget.events/fitsec, ingress fraction 0.45), so the model
T14 and depths are the trapezoid's, as the data are.
Data: the seven primary T14 and depths of a110-tilt-sectors.csv (as a110_l3.py: errors scaled by sqrt(chi2nu) for T14, a 2%
floor on depths; camera 3 depth scale free, camera 4's held near the steady eclipsers' 0.995 +- 0.007,
s111-camera-depths.csv), and the five ratios D2/D1 (errors from both depths scaled by sqrt(chi2nu), 0.5% floor).
Printed: the radius-ratio profile with l3 free (>= 0) and with l3 = 0, J, l3, a/R1, R1 and R2 at DR4's masses, and the tilt
rate; then the rate a dark third star at DR4's a0 drives (a110_l3.py's budget: at most 0.0908 deg/yr beside 2.05 Msun).
Run from the repository root:  python3 reviews/duet-findings/triples/a110_joint.py > reviews/duet-findings/triples/a110-joint-output.txt"""
import os, csv, math
import numpy as np
from scipy.optimize import least_squares
H = os.path.dirname(os.path.abspath(__file__))
P1 = 22.039984; U = (0.4, 0.25)
yr = lambda s: 2018.57 + 27.4*(s - 1)/365.25
rows = list(csv.DictReader(open(os.path.join(H, 'a110-tilt-sectors.csv'))))
sec = {int(r['sector']): r for r in csv.DictReader(open(os.path.join(H, 'a110-secondary-sectors.csv')))}
s = np.array([int(r['sector']) for r in rows]); t = yr(s); cam = np.array([r['cam'] for r in rows])
T = np.array([float(r['T14_h']) for r in rows]); eT = np.array([float(r['T14_err_h'])*math.sqrt(max(1, float(r['chi2nu']))) for r in rows])
D = np.array([float(r['depth_ppt']) for r in rows]); eD = np.hypot([float(r['depth_err_ppt']) for r in rows], 0.02*D)
pri = {int(r['sector']): r for r in rows}
RS = sorted(x for x in sec if x in pri and pri[x]['cam'] == '2')
tr = yr(np.array(RS)); RAT, eR = [], []
for x in RS:
    a, b = pri[x], sec[x]; d1, d2 = float(a['depth_ppt']), float(b['depth_ppt'])
    e1 = float(a['depth_err_ppt'])*math.sqrt(max(1, float(a['chi2nu']))); e2 = float(b['depth_err_ppt'])*math.sqrt(max(1, float(b['chi2nu'])))
    RAT.append(d2/d1); eR.append(d2/d1*math.hypot(math.hypot(e1/d1, e2/d2), 0.005))
RAT, eR = np.array(RAT), np.array(eR)
SC = list(csv.DictReader(open(os.path.join(H, 's111-camera-depths.csv'))))
st = [x for x in SC if x['cam'] == '4' and x['row_id'] != 'A110' and int(x['earlier_n']) >= 2 and float(x['earlier_chi2nu']) < 10]
rv = np.array([float(x['ratio']) for x in st]); er = np.hypot([float(x['ratio_err']) for x in st], 0.01); ww = 1/er**2
S4, ES4 = (ww*rv).sum()/ww.sum(), 1/math.sqrt(ww.sum())
import sys; sys.path.insert(0, H)
import precession_budget as PB
TW, FING = 7.92/24, 0.45          # precession_cube.one's window T14 and ingress fraction for A110 (precession-budget*.csv)
RG = (np.arange(800) + 0.5)/800; IR = 1 - U[0]*(1 - np.sqrt(1 - RG**2)) - U[1]*(1 - np.sqrt(1 - RG**2))**2; WR = IR*RG; WR /= WR.sum()


def blocked(p, z):
    z = np.atleast_1d(np.asarray(z, float)); out = np.zeros(len(z)); m = z < 1 + p
    if m.any():
        zz = np.maximum(z[m], 1e-9)[:, None]; c = (RG[None, :]**2 + zz**2 - p**2)/(2*RG[None, :]*zz)
        out[m] = (WR[None, :]*np.arccos(np.clip(c, -1, 1))/math.pi).sum(1)
    return out


def measure(amp, k, b, aR, sector):
    """Noise-free light curve of one eclipse at the sector's cadence (exposure-averaged), measured with the same
    per-event window and trapezoid as precession_cube.one: returns (depth, T14 in h)."""
    texp = PB.cadence(sector); x = np.arange(-1.6*TW, 1.6*TW, min(texp, 10/1440))
    tt = x[:, None] + np.linspace(-0.5, 0.5, 7)[None, :]*texp
    z = np.sqrt(b**2 + (aR*np.sin(2*np.pi*tt/P1))**2)
    fl = 1 - amp(z.ravel()).reshape(z.shape).mean(1)
    r = PB.fitsec((x, fl, np.full(len(x), 1e-4), 1), TW, max(1 - fl.min(), 1e-4), FING, texp)
    return r[0][1], r[0][2]*24


def model(z, tt, ss=None, sec=True):
    k, J, aR, b0, b1, l3 = z; oT, o1, o2 = [], [], []
    den = 1 + k*k*J + l3
    for x, sx in zip(np.atleast_1d(tt), np.atleast_1d(ss)):
        b = abs(b0 + b1*(x - 2023))
        d1, T1 = measure(lambda q: blocked(k, q)/den, k, b, aR, sx)
        d2 = measure(lambda q: k*k*J*blocked(1/k, q/k)/den, k, b, aR, sx)[0] if sec else np.nan
        oT.append(T1); o1.append(d1*1e3); o2.append(d2*1e3)
    return np.array(oT), np.array(o1), np.array(o2)


def resid(z, kk, l3):
    zz = [kk, z[0], z[1], z[2], z[3], (z[6] if l3 is None else l3)]
    mT, m1, _ = model(zz, t, s, False); _, a1, a2 = model(zz, tr, np.array(RS))
    sc = np.where(cam == '3', z[4], np.where(cam == '4', z[5], 1.0))
    return np.r_[(mT - T)/eT, (m1*sc - D)/eD, (a2/a1 - RAT)/eR, (z[5] - S4)/ES4]


def fit(kk, l3, warm=None):
    """least squares at a held k; cold starts on a small grid, or one warm start from the neighbouring k"""
    lo = [0.05, 5, 0, -0.3, 0.5, 0.5] + ([0.0] if l3 is None else []); hi = [5, 80, 3, 0.3, 1.5, 1.5] + ([3.0] if l3 is None else [])
    starts = [warm] if warm is not None else [[J0, 35.0, b0, 0.08, 1.0, 1.0] + ([l0] if l3 is None else [])
                                             for J0 in (0.85, 1.3) for b0 in (0.3, 0.6) for l0 in ((0.0, 0.6) if l3 is None else (None,))]
    best = None
    for x0 in starts:
        try: r = least_squares(resid, np.clip(x0, np.array(lo) + 1e-6, np.array(hi) - 1e-6), args=(kk, l3), bounds=(lo, hi), diff_step=1e-4)
        except Exception: continue
        if best is None or r.cost < best.cost: best = r
    return best


def rate(z): return math.degrees(z[3]/z[1]/math.sqrt(1 - (z[2]/z[1])**2))


print('A110, primary (7 sectors) and secondary/primary depth ratios (camera-2 sectors ' + ', '.join(map(str, RS)) + ')')
print('  measured D2/D1: ' + ', '.join(f'{a:.3f} +- {b:.3f}' for a, b in zip(RAT, eR)) + f'; camera 4 scale prior {S4:.4f} +- {ES4:.4f}')
for M in (2.05,):
    aAU = (M*(P1/365.25)**2)**(1/3)*215.032
FC = {}
for lab, l3 in (('third light free (>= 0)', None), ('no third light', 0.0)):
    print(f'  {lab}: k, chi2, J, l3, L3 share of the total, a/R1, R1 and R2 (Rsun, pair 2.05 Msun), b(2023), di/dt deg/yr')
    prof = []; res = {}
    KG = (0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 1.0, 1.1, 1.2)
    res[0.8] = fit(0.8, l3)
    for kk in (0.85, 0.9, 0.95, 1.0, 1.1, 1.2): res[kk] = fit(kk, l3, list(res[KG[KG.index(kk) - 1]].x))
    for kk in (0.75, 0.7, 0.65, 0.6): res[kk] = fit(kk, l3, list(res[KG[KG.index(kk) + 1]].x))
    for kk in KG:
        r = res[kk]; z = r.x; l = z[6] if l3 is None else 0.0; c2 = 2*r.cost
        prof.append((kk, c2, rate(z)))
        if l3 == 0.0 and kk in (0.7, 0.8, 0.9, 1.0):
            zz = [kk, z[0], z[1], z[2], z[3], 0.0]; tf = np.array([yr(113.5), 2028.0, 2030.0]); fT, f1, _ = model(zz, tf, np.array([113, 113, 113]), False)
            tend = 2023 + (1 + kk - z[2])/z[3] if z[3] > 0 else float('nan')
            FC[kk] = f'k {kk:.1f}: db/dt {z[3]:+.4f} R1/yr, eclipses end ({1 + kk:.1f} R1) about {tend:.0f}; trapezoid T14 / depth (camera-2 scale) at ' + \
                ', '.join(f'{a:.1f}: {b_:.2f} h / {c:.0f} ppt' for a, b_, c in zip(tf, fT, f1))
        print(f'    {kk:4.2f}  {c2:6.1f}  J {z[0]:.3f}  l3 {l:.3f}  L3/Ltot {l/(1 + kk*kk*z[0] + l):.3f}  a/R1 {z[1]:5.1f}  R1 {aAU/z[1]:.3f} R2 {kk*aAU/z[1]:.3f}  '
              f'b {z[2]:.3f}  rate {rate(z):.4f}')
    m = min(p[1] for p in prof); kb = min(prof, key=lambda p: p[1])
    ok1 = [p for p in prof if p[1] <= m + 1]; ok4 = [p for p in prof if p[1] <= m + 4]
    print(f'    best k {kb[0]:.2f} (chi2 {m:.1f}); within delta chi2 1: k {min(p[0] for p in ok1):.2f}-{max(p[0] for p in ok1):.2f}, rate '
          f'{min(p[2] for p in ok1):.3f}-{max(p[2] for p in ok1):.3f}; within 4: k {min(p[0] for p in ok4):.2f}-{max(p[0] for p in ok4):.2f}, rate '
          f'{min(p[2] for p in ok4):.3f}-{max(p[2] for p in ok4):.3f} deg/yr')
print('  DR4 dark third star at its a0 drives at most 0.0908 deg/yr (pair 2.05 Msun) or 0.0869 (2.35 Msun): a110_l3.py; '
      'a rate r needs sin(2 dOmega) >= r / that maximum')
print('  forecasts, no third light:')
for kk in sorted(FC): print('    ' + FC[kk])
