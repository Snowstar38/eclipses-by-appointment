"""R2347: the fourth body fitted to the eclipse times and Gaia's proper motions together.

r2347_fourth.py fits the light-travel orbit (P4 on a grid, B and tc free) with the three-body model to the times
(r2347_quad.py --pernight data and weights). r2347_astrometry.py then holds that orbit fixed and asks Gaia's DR2, DR3
and DR4 proper motions for its inclination and node. Here both are fitted at once: the 17 parameters of
r2347_fourth.py plus cos i and Omega of the fourth body's orbit, with the system's proper motion solved linearly
inside every evaluation, and the six proper motions (r2347_astrometry.py's errors and sampling; --pos adds the DR3
and DR4 positions) as six more residuals. Two starts per P4: the best (cos i, Omega) of r2347_astrometry.py's grid
for that period's fixed orbit, and the best with the other sign of cos i. Afterwards the Gaia DR4 epoch velocities are
fitted as in r2347_fourth.py with the fourth body's velocity at its predicted size (k = 1) and free.
Run from the repository root:  python3 reviews/duet-findings/triples/r2347_astrometry_joint.py > reviews/duet-findings/triples/r2347-astrometry-joint-output.txt
Writes r2347-astrometry-joint.json. Needs numpy, scipy, pandas, rebound, astropy."""
import os, sys, json, math, multiprocessing as mp
import numpy as np
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ARGS = sys.argv[1:]
sys.argv = [sys.argv[0]] + [a for a in ARGS if a in ('--pos', '--uniform', '--frame')]
import r2347_astrometry as G
sys.argv = [sys.argv[0]]
import r2347_fourth as F
import r2347_asassn as A

GRID = (6.0, 7.0, 8.0, 9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 16.0)
ROWS = json.load(open(os.path.join(HERE, 'r2347-fourth.json')))


def astr_resid(P4, B, tc, ci, om):
    t = G.D - G.orbit_vec(P4, B, tc, ci, om)
    W = 1/G.E; Aw = G.AL*W[:, None]; b = t*W
    x, *_ = np.linalg.lstsq(Aw, b, rcond=None)
    return b - Aw @ x, x


def FJ(z):
    r1 = F.F4(z[:17])
    r2, _ = astr_resid(F.L4['P4'], z[15], z[16], z[17], z[18])
    return np.r_[r1, r2]


def grid_starts(P4, B, tc):
    CI = np.linspace(-0.99, 0.99, 100); OM = np.radians(np.arange(0, 360, 2.0))
    best = {+1: (1e99, None), -1: (1e99, None)}
    for ci in CI:
        for om in OM:
            r, _ = astr_resid(P4, B, tc, ci, om); c = float(r @ r); s = 1 if ci >= 0 else -1
            if c < best[s][0]: best[s] = (c, (ci, om))
    return [best[+1][1], best[-1][1]]


def job(args):
    P4, p17, ci0, om0 = args
    F.L4['P4'] = P4
    lo = list(A.LO) + [-200.0, F.TC0 - P4*F.YR, -0.999, -4*np.pi]
    hi = list(A.HI) + [200.0, F.TC0 + P4*F.YR, 0.999, 4*np.pi]
    xs = list(A.XS) + [0.5, 20.0, 0.02, 0.05]
    p0 = np.clip(np.r_[p17, ci0, om0], np.array(lo) + 1e-9, np.array(hi) - 1e-9)
    r = least_squares(FJ, p0, bounds=(lo, hi), x_scale=xs, max_nfev=40)
    return P4, list(map(float, r.x)), float(np.sum(r.fun**2))


def nearest_row(P4):
    return min(ROWS, key=lambda r: abs(r['P4'] - P4))


def main():
    jobs = []
    for P4 in GRID:
        p = np.array(nearest_row(P4)['p'])
        if P4 != nearest_row(P4)['P4']:   # keep the curvature at 2023.0: B (2 pi/P4)^2 cos(phase) fixed, same tc
            P0 = nearest_row(P4)['P4']; p[15] *= (P4/P0)**2
        for (ci, om) in grid_starts(P4, p[15], p[16]):
            jobs.append((P4, p, ci, om))
    with mp.Pool(4) as pool: out = pool.map(job, jobs)
    best = {}
    for P4, z, c in out:
        if P4 not in best or c < best[P4][1]: best[P4] = (z, c)
    tag = ('-pos' if '--pos' in ARGS else '') + ('-uniform' if '--uniform' in ARGS else '') + ('-frame' if '--frame' in ARGS else '')
    print('Fourth body fitted to the eclipse times and Gaia DR2/DR3/DR4 proper motions together '
          f"({'with' if '--pos' in ARGS else 'without'} the DR3/DR4 positions; sampling {'uniform' if '--uniform' in ARGS else 'DR4 velocity transits'}):")
    print(' P4 (yr)  total   times   astrometry   B (min)  tc (yr)   cos i   i (deg)  Omega   m4 (Msun)  sep (au)   RV k free         RV chi2 k=1   times+astr+RV(k=1)')
    res = []
    for P4 in GRID:
        z, c = best[P4]
        F.L4['P4'] = P4
        rt = F.F4(np.array(z[:17])); ct = float(rt @ rt)
        ra, mu = astr_resid(P4, z[15], z[16], z[17], z[18]); ca = float(ra @ ra)
        ci = z[17]; si = math.sqrt(1 - ci*ci)
        a1 = abs(z[15])*G.AU_PER_MIN/si; m4 = G.m4_from(a1, P4); sep = (G.MTRIPLE + m4)**(1/3)*P4**(2/3)
        b, _, _ = F.rvfit(P4, z[15], z[16]); b1, _, _ = F.rvfit(P4, z[15], z[16], 1.0)
        J = b.jac; cov = np.linalg.pinv(J.T @ J); ke = math.sqrt(cov[7, 7])
        tot = c + 2*b1.cost
        print(f'  {P4:5.1f}  {c:6.1f}  {ct:6.1f}   {ca:6.1f}     {z[15]:+6.2f}  {2014.936 + z[16]/F.YR:7.2f}   {ci:+.3f}   {math.degrees(math.acos(ci)):5.1f}  '
              f'{math.degrees(z[18]) % 360:5.0f}    {m4:5.2f}     {sep:5.1f}    {b.x[7]:+.2f} +- {ke:.2f}      {2*b1.cost:6.1f}        {tot:6.1f}')
        res.append(dict(P4=P4, p=z, chi2=c, chi2_times=ct, chi2_astrometry=ca, mu=list(map(float, mu)), m4=m4, sep=sep,
                        k=float(b.x[7]), k_err=ke, rv_chi2_k1=2*b1.cost, total=tot))
    bb = min(res, key=lambda r: r['total'])
    print(f"\nBest: P4 {bb['P4']:.0f} yr, times + proper motions + velocities chi2 {bb['total']:.1f}; m4 {bb['m4']:.2f} Msun at {bb['sep']:.1f} au, "
          f"cos i {bb['p'][17]:+.3f}; system proper motion {bb['mu'][0]:+.3f}, {bb['mu'][1]:+.3f} mas/yr")
    within = [r['P4'] for r in res if r['total'] < bb['total'] + 4]
    print(f"Within 4 of the best: P4 {', '.join(f'{p:g}' for p in within)} yr; m4 {min(r['m4'] for r in res if r['P4'] in within):.2f}-"
          f"{max(r['m4'] for r in res if r['P4'] in within):.2f} Msun")
    json.dump(res, open(os.path.join(HERE, f'r2347-astrometry-joint{tag}.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
