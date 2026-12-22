"""R2347 (TIC 234527336): the slow term in the eclipse times as the light-travel orbit of a fourth body, tested against
Gaia DR4's epoch velocities.
Times: the 234-d three-body model (r2347_nbody.py) plus B cos(2 pi (t - tc)/P4) minutes (a circular outer orbit of a
fourth body seen by the whole triple), with P4 on a grid of 4-40 yr (4, 6-12 by 1, 14, 16, 20, 40) and B, tc free with the orbit. Data and weights as
r2347_quad.py --pernight: 27 TESS times (3-min floor), 6 TESS |cos i|, TESS's 2018 primaries, Earthshine's ASAS-SN
half-year depths and errata's 30 per-night ASAS-SN times (r2347-asassn-pernight-times.csv, inflated errors). Each P4 starts
from r2347_quad.py's best solution with B and tc set to give the same curvature at 2023.0.
Velocities: the light-travel term fixes the triple's line-of-sight velocity, v4(t) = c d(B cos)/dt. Over Gaia's 40 valid
epochs (2014.7-2019.8; reviews/duet-findings/triples/r2347-dr4-rv.csv, pulled by the house) the velocities are fitted with
the 13.28-d Keplerian, a 233.7-d sinusoid for the third star's reflex, a constant, and k * v4(t); k = 1 is the prediction,
k = 0 no fourth body. Errors with a 3-km/s jitter.
Run from the repository root:  python3 reviews/duet-findings/triples/r2347_fourth.py > reviews/duet-findings/triples/r2347-fourth-output.txt
Writes r2347-fourth.json. Needs numpy, scipy, pandas, rebound."""
import os, sys, json, math, multiprocessing as mp
import numpy as np, pandas as pd
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.argv = [sys.argv[0], '--pernight'] + sys.argv[1:]
import r2347_quad as R
import r2347_asassn as A
import r2347_nbody as N

C_KMS = 299792.458
YR = 365.25
TC0 = (2023.0 - 2014.936)*YR
L4 = dict(P4=10.0)
R.Q[0] = 0.0
_model = R._model


def model_4(p):
    r = _model(p)
    if r is None: return None
    t, c, n = r
    B, tc = L4['B'], L4['tc']
    return t + B*np.cos(2*np.pi*(t - tc)/(L4['P4']*YR))/1440, c, n


N.model = model_4


def F4(z):
    L4['B'], L4['tc'] = z[15], z[16]
    return R.Fq(np.asarray(z[:15]), qfix=0.0)


def job(args):
    P4, p15, B0, tc0 = args
    L4['P4'] = P4
    lo = list(A.LO) + [-200.0, TC0 - P4*YR]; hi = list(A.HI) + [200.0, TC0 + P4*YR]; xs = list(A.XS) + [0.5, 20.0]
    p0 = np.clip(np.r_[p15, B0, tc0], np.array(lo) + 1e-9, np.array(hi) - 1e-9)
    r = least_squares(F4, p0, bounds=(lo, hi), x_scale=xs, max_nfev=40)
    return P4, list(r.x), float(np.sum(r.fun**2))


# Gaia DR4 epoch velocities
RV = pd.read_csv(os.path.join(HERE, 'r2347-dr4-rv.csv'))
RV = RV[RV.rv_validity_flag.astype(str).str.lower() == 'true']
TRV = RV.obs_time_rv.values + 2455197.5 - 2457000.0; VRV = RV.radial_velocity.values; ERV = np.hypot(RV.radial_velocity_error.values, 3.0)
P1 = 13.28240


def kep(t, K, ecw, esw, Tp):
    e = min(math.hypot(ecw, esw), 0.9); w = math.atan2(esw, ecw)
    M = 2*np.pi*(t - Tp)/P1; E = M.copy()
    for _ in range(40): E = E - (E - e*np.sin(E) - M)/(1 - e*np.cos(E))
    nu = 2*np.arctan2(np.sqrt(1 + e)*np.sin(E/2), np.sqrt(1 - e)*np.cos(E/2))
    return K*(np.cos(nu + w) + e*np.cos(w))


def v4(t, P4, B, tc):
    return -C_KMS*(B*60.0)*(2*np.pi/(P4*YR*86400.0))*np.sin(2*np.pi*(t - tc)/(P4*YR))


def rvfit(P4, B, tc, kfix=None):
    u = v4(TRV, P4, B, tc)
    def f(p):
        k = p[7] if kfix is None else kfix
        m = kep(TRV, *p[:4]) + p[4] + p[5]*np.cos(2*np.pi*TRV/233.7) + p[6]*np.sin(2*np.pi*TRV/233.7) + k*u
        return (VRV - m)/ERV
    best = None
    for Tp in np.linspace(0, P1, 12, endpoint=False):
        p0 = [48.0, 0.1, 0.0, 1700 + Tp, 0.0, 0.0, 0.0] + ([0.5] if kfix is None else [])
        r = least_squares(f, p0)
        if best is None or r.cost < best.cost: best = r
    return best, float(np.ptp(u)), u


if __name__ == '__main__' and '--summary' not in sys.argv:
    qb = min(json.load(open(os.path.join(HERE, 'r2347-quad.json')))['free'], key=lambda o: o['chi2'])['p']
    q = qb[15]; p15 = np.array(qb[:15])
    grid = (4.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0, 12.0, 14.0, 16.0, 20.0, 40.0)
    jobs = [(P4, p15, -2*q/(2*np.pi/P4)**2, TC0) for P4 in grid]
    with mp.Pool(4) as pool: out = pool.map(job, jobs)
    print(f'Fourth-body light travel, B cos(2 pi (t - tc)/P4), with the three-body orbit refitted (40 iterations; start q {q:+.2f}):')
    print(' P4 (yr)   chi2   TESS times  per-night  2018   B (min)  tc (yr)    v4 over Gaia (km/s)   RV: k free (chi2)   k=1 vs k=0 dchi2')
    res = []
    for P4, p, c in out:
        L4['P4'], L4['B'], L4['tc'] = P4, p[15], p[16]
        z = F4(p); nt = len(N.TOB)
        tt = float(np.sum(z[:nt]**2)); pn = float(np.sum(z[nt + 6:nt + 6 + 30]**2)); r18 = float(np.sum(z[nt + 36:nt + 37]**2))
        b, span, u = rvfit(P4, p[15], p[16]); b1, _, _ = rvfit(P4, p[15], p[16], 1.0); b0, _, _ = rvfit(P4, p[15], p[16], 0.0)
        Jc = b.jac; cov = np.linalg.pinv(Jc.T @ Jc); ke = math.sqrt(cov[7, 7])
        print(f' {P4:5.1f}   {c:6.1f}   {tt:6.1f}      {pn:6.1f}   {r18:5.1f}   {p[15]:+7.1f}  {2014.936 + p[16]/YR:8.2f}   '
              f'{u.min():+6.2f} to {u.max():+6.2f}     k {b.x[7]:+5.2f} +- {ke:.2f} ({2*b.cost:5.1f})     {2*b1.cost - 2*b0.cost:+6.1f}')
        res.append(dict(P4=P4, p=p, chi2=c, k=float(b.x[7]), k_err=ke, dchi2_k1_k0=2*b1.cost - 2*b0.cost, rv_chi2_k1=2*b1.cost))
    json.dump(res, open(os.path.join(HERE, 'r2347-fourth.json'), 'w'))


if __name__ == '__main__' or '--summary' in sys.argv:
    # minimum mass of the fourth body (circular, sin i = 1) for each period, triple of 1.1 + 1.3 + 0.3 Msun
    from scipy.optimize import brentq
    res = json.load(open(os.path.join(HERE, 'r2347-fourth.json')))
    print('\nMinimum fourth-body mass (triple 2.7 Msun, sin i 1): a_triple sin i = c * B')
    for r in res:
        a = abs(r['p'][15])*60*C_KMS/1.495978707e8          # au
        f = a**3/r['P4']**2
        m4 = brentq(lambda m: m**3 - f*(2.7 + m)**2, 1e-3, 20)
        sep = ((2.7 + m4)*r['P4']**2)**(1/3)
        print(f"  P4 {r['P4']:5.1f} yr: a sin i {a:.2f} au, f(m) {f:.4f} Msun, m4 >= {m4:.2f} Msun, separation {sep:.1f} au; RV k {r['k']:+.2f} +- {r['k_err']:.2f}, k=1 vs 0 {r['dchi2_k1_k0']:+.1f}"
              + (f"; times + velocities (k=1) chi2 {r['chi2'] + r['rv_chi2_k1']:.1f}" if 'rv_chi2_k1' in r else ''))
