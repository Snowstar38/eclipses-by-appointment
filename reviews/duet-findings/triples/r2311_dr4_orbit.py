"""R2311 (TIC 206550313, 3.3927-d pair): its eclipse times against Gaia DR4's astrometric Orbital solution for the same
source (4910281151393815040; P 2827.6 +- 304.5 d, e 0.383, i 146.65 deg, photocentre 1.0823 mas at parallax 1.7884 mas;
from the house's December 20 DR4 pull, `Duet\\from-house-dec20-asks\\dr4_nss_two_body_orbit.csv`; t_periastron counts from
J2017.5 = BTJD 936.875). Eclipse times: the December 19 fold review's 53 per-event primaries (QLP sectors 2, 28, 29, 68,
69; full-frame cubes 103-105), reviews/2026-12-19-dr4-fold-review/stars/206550313/phot.json. The light-travel delay of
the photocentre orbit, (a0 sin i / c)(1 - e^2)/(1 + e cos nu) sin(nu + omega), is subtracted with nothing fitted but a
linear ephemeris (astrometry leaves omega ambiguous by 180 deg, so both signs are tried); then a free scale with Gaia's
P, T_p, e, omega as priors; then a control with the periastron time scrambled over the period. Needs numpy, scipy.
Run from the repository root:
  python3 reviews/duet-findings/triples/r2311_dr4_orbit.py > reviews/duet-findings/triples/r2311-dr4-orbit-output.txt"""
import json, numpy as np
from scipy.optimize import least_squares
d = json.load(open('reviews/2026-12-19-dr4-fold-review/stars/206550313/phot.json'))
ev = np.array([(e[0], e[1], e[2]*1440, e[4], e[6] == 'ffi') for e in d['events'] if e[5]], dtype=object)
cyc = ev[:,0].astype(float); t = ev[:,1].astype(float); er = ev[:,2].astype(float); sec = ev[:,3].astype(int); ffi = ev[:,4].astype(bool)
AU_MIN = 499.004784/60
# DR4 Orbital solution (gaiadr4.nss_two_body_orbit), t_periastron days from J2017.5 -> BTJD +936.875
G = dict(P=2827.5517585, eP=304.48764, Tp=33.12943+936.875, eTp=16.058641, e=0.38250622, ee=0.05489344,
         w=np.radians(219.5026), ew=np.radians(7.833981), i=np.radians(146.650094), a=1.0823250, plx=1.788435)
a0 = G['a']/G['plx']  # au, photocentre semi-major axis
def nu(tt, P, Tp, e):
    M = 2*np.pi*(tt-Tp)/P; E = M.copy()
    for _ in range(60): E = E - (E - e*np.sin(E) - M)/(1 - e*np.cos(E))
    return 2*np.arctan2(np.sqrt(1+e)*np.sin(E/2), np.sqrt(1-e)*np.cos(E/2))
def ltt(tt, P, Tp, e, w):  # minutes, photocentre orbit's z / c, sign convention +z away
    n = nu(tt, P, Tp, e); return a0*np.sin(G['i'])*AU_MIN*(1-e*e)/(1+e*np.cos(n))*np.sin(n+w)
y0 = None
def model(p, tt, cc):
    c0, c1, s, P, Tp, e, w = p
    return c0 + c1*cc + s*ltt(tt, P, Tp, e, w)
Pe = d['P']; T0 = d['T0']
y = (t - (T0 + Pe*cyc))*1440
def res(p, prior=True, fix_s=None):
    pp = list(p)
    if fix_s is not None: pp = pp[:2] + [fix_s] + pp[2:]
    r = (y - model(pp, t, cyc))/er
    if prior:
        r = np.concatenate([r, [(pp[3]-G['P'])/G['eP'], (pp[4]-G['Tp'])/G['eTp'], (pp[5]-G['e'])/G['ee'], (pp[6]-G['w'])/G['ew']]])
    return r
p0 = [0, 0, 1, G['P'], G['Tp'], G['e'], G['w']]
out = {}
print(f"photocentre a0 = {a0:.3f} au; a0 sin i = {a0*np.sin(G['i']):.3f} au = {a0*np.sin(G['i'])*AU_MIN:.2f} min")
# 1) linear only
X = np.vstack([np.ones_like(cyc), cyc]).T; W = 1/er**2
c, *_ = np.linalg.lstsq(X*np.sqrt(W)[:,None], y*np.sqrt(W), rcond=None); r = y - X@c
chi_lin = np.sum(W*r*r); print(f"linear ephemeris only: chi2 {chi_lin:.1f} / {len(y)-2}")
for s in sorted(set(sec)):
    m = sec == s; print(f"  s{s}: mean O-C {np.average(r[m], weights=W[m]):+.2f} +- {np.sqrt(1/W[m].sum()):.2f} min, n {m.sum()}")
# 2) Gaia orbit, scale fixed +1 and -1, elements held at Gaia's
for sgn in (+1, -1):
    yy = y - sgn*ltt(t, G['P'], G['Tp'], G['e'], G['w'])
    c, *_ = np.linalg.lstsq(X*np.sqrt(W)[:,None], yy*np.sqrt(W), rcond=None); rr = yy - X@c
    print(f"Gaia orbit as published, scale {sgn:+d}: chi2 {np.sum(W*rr*rr):.1f} / {len(y)-2}")
    for s in sorted(set(sec)):
        m = sec == s; print(f"  s{s}: {np.average(rr[m], weights=W[m]):+.2f}")
# 3) free scale with Gaia priors on P, Tp, e, w
best = None
for s0 in (1, -1, 3, -3):
    for dT in (-1, 0, 1):
        p = [0, 0, s0, G['P'], G['Tp']+dT*G['eTp'], G['e'], G['w']]
        f = least_squares(res, p)
        if best is None or f.cost < best.cost: best = f
p = best.x; J = best.jac; cov = np.linalg.pinv(J.T@J); chi = np.sum(res(p, prior=False)**2); dof = len(y) - 3
sc = max(chi/dof, 1); err = np.sqrt(np.diag(cov)*sc)
print(f"free scale, Gaia priors: s {p[2]:+.2f} +- {err[2]:.2f}; P {p[3]:.0f} +- {err[3]:.0f}; Tp {p[4]:.0f} +- {err[4]:.0f}; e {p[5]:.3f}; w {np.degrees(p[6]):.1f}; chi2 times {chi:.1f} / {dof}")
rr = y - model(p, t, cyc)
for s in sorted(set(sec)):
    m = sec == s; print(f"  s{s}: {np.average(rr[m], weights=W[m]):+.2f}")

# control: same orbit with the periastron time scrambled over the period
rng = np.random.default_rng(1)
def chi_fixed(P, Tp, e, w, sgn):
    yy = y - sgn*ltt(t, P, Tp, e, w)
    c, *_ = np.linalg.lstsq(X*np.sqrt(W)[:,None], yy*np.sqrt(W), rcond=None); rr = yy - X@c
    return np.sum(W*rr*rr), rr
ctrl = np.array([min(chi_fixed(G['P'], G['Tp'] + u*G['P'], G['e'], G['w'], s)[0] for s in (1, -1)) for u in rng.uniform(0, 1, 2000)])
print(f"control, periastron scrambled (2000): chi2 <= 88.1 in {np.mean(ctrl <= 88.1):.3f}; median {np.median(ctrl):.1f}")
# departure of the 2026 cube sectors from the line through the QLP sectors, observed and predicted
q = ~ffi
def dep(v):
    c = np.polyfit(t[q], v[q], 1, w=np.sqrt(W[q])); r = v - np.polyval(c, t)
    return np.average(r[ffi], weights=W[ffi])
obs = dep(y); print(f"2026 departure from the QLP line: observed {obs:+.2f} min")
D = []
for _ in range(4000):
    P = rng.normal(G['P'], G['eP']); Tp = rng.normal(G['Tp'], G['eTp']); e = np.clip(rng.normal(G['e'], G['ee']), 0, 0.9); w = rng.normal(G['w'], G['ew'])
    D.append(dep(-ltt(t, P, Tp, e, w)))
D = np.array(D); print(f"predicted by Gaia's orbit (scale -1, elements drawn from their errors): {np.median(D):+.2f} (16-84% {np.percentile(D,16):+.2f} to {np.percentile(D,84):+.2f})")
# forecast of the delay, 2027-2032
for tt in (4400, 4600, 4800, 5000, 5500, 6000):
    print(f"  BTJD {tt}: delay {-ltt(np.array([tt]), G['P'], G['Tp'], G['e'], G['w'])[0]:+.2f} min (relative to its orbit mean 0)")
