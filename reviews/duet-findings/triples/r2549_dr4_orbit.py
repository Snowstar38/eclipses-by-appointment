"""R2549 (TIC 372170356, 2.8356-d pair): its eclipse times against Gaia DR4's astrometric Orbital solution for the same
source (P 2902.2 d, e 0.708, i 85.03 deg, omega 354.56 deg, photocentre 4.7608 mas at parallax 4.0711 mas; row from the
house's December 20 pull of the full DR4 non-single-star tables, `Duet\\from-house-dec20e-asks\\adds-two-body.csv`; numbers
copied below; t_periastron counts from J2017.5 = BTJD 936.875). Eclipse times: the December 19 fold review's 52 per-event
primaries (QLP sectors 13, 27, 67; full-frame cubes 101-104), reviews/2026-12-19-dr4-fold-review/stars/372170356/phot.json,
and, as a check, the flank-baseline re-times timing/flank-retime-372170356.csv. The light-travel delay of the photocentre
orbit, (a0 sin i / c)(1 - e^2)/(1 + e cos nu) sin(nu + omega), is subtracted with only a linear ephemeris fitted, on both
omega branches (astrometry leaves omega, Omega ambiguous by 180 deg; DR4 reports Omega in [0, 180) for every astrometric
orbit, so the published omega is a convention); then a free scale with Gaia's P, T_p, e, omega as priors; then a control
with the periastron time scrambled over the period. The house's fit of the DR4 epoch velocities gives scale -0.75
(-0.90 to -0.57) on the same orbit (`Duet\\from-house-dec20e-asks\\astrorv-R2549.log`). Needs numpy, scipy.
Run from the repository root:
  python3 reviews/duet-findings/triples/r2549_dr4_orbit.py > reviews/duet-findings/triples/r2549-dr4-orbit-output.txt"""
import csv, json, numpy as np
from scipy.optimize import least_squares
d = json.load(open('reviews/2026-12-19-dr4-fold-review/stars/372170356/phot.json'))
ev = [e for e in d['events'] if e[5]]
cyc = np.array([e[0] for e in ev], float); t = np.array([e[1] for e in ev]); er = np.array([e[2] for e in ev])*1440
sec = np.array([e[4] for e in ev]); ffi = np.array([e[6] == 'ffi' for e in ev])
AU_MIN = 499.004784/60
# Gaia DR4 nss_two_body_orbit, solution_type Orbital, source 372170356's Gaia source (period errors from the same row)
G = dict(P=2902.2117826497097, Tp=-511.95753374781395+936.875, e=0.707549684038241, i=np.radians(85.02553714382067),
         w=np.radians(354.55845857522735), a=4.76080449448994, plx=4.071090462456237)
a0 = G['a']/G['plx']
def nu(tt, P, Tp, e):
    M = 2*np.pi*(tt-Tp)/P; E = M.copy()
    for _ in range(80): E = E - (E - e*np.sin(E) - M)/(1 - e*np.cos(E))
    return 2*np.arctan2(np.sqrt(1+e)*np.sin(E/2), np.sqrt(1-e)*np.cos(E/2))
def ltt(tt, P, Tp, e, w):
    n = nu(tt, P, Tp, e); return a0*np.sin(G['i'])*AU_MIN*(1-e*e)/(1+e*np.cos(n))*np.sin(n+w)
Pe, T0 = d['P'], d['T0']
y = (t - (T0 + Pe*cyc))*1440
X = np.vstack([np.ones_like(cyc), cyc]).T; W = 1/er**2
def linfit(v, w=W, XX=X):
    c, *_ = np.linalg.lstsq(XX*np.sqrt(w)[:,None], v*np.sqrt(w), rcond=None); r = v - XX@c
    return np.sum(w*r*r), r
print(f"photocentre a0 = {a0:.3f} au; a0 sin i / c = {a0*np.sin(G['i'])*AU_MIN:.2f} min; "
      f"delay over the orbit spans {ltt(np.linspace(0, G['P'], 4000), G['P'], G['Tp'], G["e"], G["w"]).max() - ltt(np.linspace(0, G["P"], 4000), G["P"], G["Tp"], G["e"], G["w"]).min():.2f} min")
chi_lin, r = linfit(y); print(f"linear ephemeris only: chi2 {chi_lin:.1f} / {len(y)-2}")
for s in sorted(set(sec)):
    m = sec == s; print(f"  s{s}: mean O-C {np.average(r[m], weights=W[m]):+.2f} +- {np.sqrt(1/W[m].sum()):.2f} min, n {m.sum()}")
for sgn in (+1, -1):
    chi, rr = linfit(y - sgn*ltt(t, G['P'], G['Tp'], G['e'], G['w']))
    print(f"Gaia orbit as published, scale {sgn:+d}: chi2 {chi:.1f} / {len(y)-2}  ("
          + ", ".join(f"s{s} {np.average(rr[sec==s], weights=W[sec==s]):+.2f}" for s in sorted(set(sec))) + ")")
# free scale with only the linear terms (elements held)
L = ltt(t, G['P'], G['Tp'], G['e'], G['w']); X3 = np.vstack([np.ones_like(cyc), cyc, L]).T
c3, *_ = np.linalg.lstsq(X3*np.sqrt(W)[:,None], y*np.sqrt(W), rcond=None); r3 = y - X3@c3
chi3 = np.sum(W*r3*r3); cov = np.linalg.inv((X3*W[:,None]).T@X3); sc = max(chi3/(len(y)-3), 1)
print(f"scale free, elements held: s {c3[2]:+.2f} +- {np.sqrt(cov[2,2]*sc):.2f} (errors x sqrt({sc:.2f})); chi2 {chi3:.1f} / {len(y)-3}")
# free scale with Gaia's elements as priors; errors from the same DR4 row
# DR4 errors for this row
eP, eTp, ee, ew = 0, 0, 0, 0
for rw in csv.DictReader(open('reviews/duet-findings/triples/r2549-dr4-orbit-row.csv')):
    eP, eTp, ee, ew = float(rw['period_error']), float(rw['t_periastron_error']), float(rw['eccentricity_error']), np.radians(float(rw['arg_periastron_error']))
def res(p, prior=True):
    c0, c1, s, P, Tp, e, w = p
    rr = (y - (c0 + c1*cyc + s*ltt(t, P, Tp, np.clip(e, 0, 0.97), w)))/er
    if prior: rr = np.concatenate([rr, [(P-G['P'])/eP, (Tp-G['Tp'])/eTp, (e-G['e'])/ee, (w-G['w'])/ew]])
    return rr
best = None
for s0 in (1, -1, 2, -2):
    for dT in (-1, 0, 1):
        f = least_squares(res, [0, 0, s0, G['P'], G['Tp']+dT*eTp, G['e'], G['w']])
        if best is None or f.cost < best.cost: best = f
p = best.x; J = best.jac; cov = np.linalg.pinv(J.T@J); chi = np.sum(res(p, prior=False)**2); dof = len(y) - 3
err = np.sqrt(np.diag(cov)*max(chi/dof, 1))
print(f"free scale, Gaia priors: s {p[2]:+.2f} +- {err[2]:.2f}; P {p[3]:.0f} +- {err[3]:.0f}; Tp {p[4]:.0f} +- {err[4]:.0f}; "
      f"e {p[5]:.3f}; w {np.degrees(p[6])%360:.1f}; chi2 times {chi:.1f} / {dof}")
# control: periastron scrambled
rng = np.random.default_rng(1)
best_fixed = min(linfit(y - s*L)[0] for s in (1, -1))
ctrl = np.array([min(linfit(y - s*ltt(t, G['P'], G['Tp'] + u*G['P'], G['e'], G['w']))[0] for s in (1, -1)) for u in rng.uniform(0, 1, 2000)])
print(f"control, periastron scrambled (2000): chi2 <= {best_fixed:.1f} in {np.mean(ctrl <= best_fixed):.3f}; median {np.median(ctrl):.1f}")
# flank-baseline re-times: same test
F = list(csv.DictReader(open('reviews/duet-findings/timing/flank-retime-372170356.csv')))
ft = np.array([float(f['btjd']) for f in F]); fc = np.array([float(f['cycle']) for f in F]); fe = np.array([float(f['err_line_min']) for f in F])
fy = (ft - (T0 + Pe*fc))*1440; fW = 1/fe**2; fX = np.vstack([np.ones_like(fc), fc]).T
print(f"flank re-times ({len(F)}): linear chi2 {linfit(fy, fW, fX)[0]:.1f}; "
      + "; ".join(f"scale {s:+d} chi2 {linfit(fy - s*ltt(ft, G['P'], G['Tp'], G['e'], G['w']), fW, fX)[0]:.1f}" for s in (1, -1)))
fL = ltt(ft, G['P'], G['Tp'], G['e'], G['w']); fX3 = np.vstack([np.ones_like(fc), fc, fL]).T
c, *_ = np.linalg.lstsq(fX3*np.sqrt(fW)[:,None], fy*np.sqrt(fW), rcond=None); rr = fy - fX3@c; cv = np.linalg.inv((fX3*fW[:,None]).T@fX3)
print(f"  flank, scale free: s {c[2]:+.2f} +- {np.sqrt(cv[2,2]*max(np.sum(fW*rr*rr)/(len(fy)-3),1)):.2f}; chi2 {np.sum(fW*rr*rr):.1f} / {len(fy)-3}")
# delay at each sector's mid-time (flipped branch), and forecast
print("delay on the flipped branch (scale -1) at each sector, relative to the orbit's mean:")
for s in sorted(set(sec)):
    tm = t[sec == s].mean(); print(f"  s{s} BTJD {tm:.0f}: {-ltt(np.array([tm]), G['P'], G['Tp'], G['e'], G['w'])[0]:+.2f} min")
Tp_next = G['Tp'] + G['P']*np.ceil((4400 - G['Tp'])/G['P'])
print(f"next periastron BTJD {Tp_next:.0f} (+- {eTp:.0f}); delay forecast, scale -1:")
for tt in (4400, 4600, 4800, 5000, 5200, 5400, 5600, 6000):
    print(f"  BTJD {tt}: {-ltt(np.array([tt]), G['P'], G['Tp'], G['e'], G['w'])[0]:+.2f} min")
# profile of the scale with Gaia's elements as priors (chi2 of times plus priors)
print("profile of the scale, Gaia priors (chi2 times + priors):")
def res_s(q, s): return res([q[0], q[1], s, *q[2:]])
for sv in (-2.5, -2.0, -1.68, -1.5, -1.25, -1.0, -0.75, -0.5, 0.0, 1.0):
    bb = min((least_squares(res_s, [0, 0, G['P'], G['Tp']+dT*eTp, G['e'], G['w']], args=(sv,)) for dT in (-1, 0, 1)), key=lambda f: f.cost)
    print(f"  s {sv:+.2f}: chi2 {2*bb.cost:.1f} (times {np.sum(res([bb.x[0], bb.x[1], sv, *bb.x[2:]], prior=False)**2):.1f}); P {bb.x[2]:.0f}")
# TESS sector 114 (camera 4, about BTJD 4465, March 2027): predicted O-C against this file's reference ephemeris
t114 = np.array([4465.0]); c114 = np.round((t114 - T0)/Pe)
c, *_ = np.linalg.lstsq(X*np.sqrt(W)[:,None], y*np.sqrt(W), rcond=None)
print(f"sector 114 forecast, O-C at BTJD 4465 (reference P {Pe:.7f}, T0 {T0:.5f}):")
print(f"  straight line through all times: {c[0]+c[1]*c114[0]:+.2f} min")
cL, *_ = np.linalg.lstsq(X*np.sqrt(W)[:,None], (y + L)*np.sqrt(W), rcond=None)
print(f"  Gaia orbit, scale -1, elements held: {cL[0]+cL[1]*c114[0] - ltt(t114, G['P'], G['Tp'], G['e'], G['w'])[0]:+.2f} min")
print(f"  Gaia priors fit (scale {p[2]:+.2f}): {p[0]+p[1]*c114[0] + p[2]*ltt(t114, p[3], p[4], p[5], p[6])[0]:+.2f} min")
