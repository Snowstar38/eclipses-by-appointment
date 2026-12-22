"""R2347: the fourth star as a body in the fit of the eclipse data, against its light-travel term alone.

r2347_fourth.py and r2347_astrometry_joint.py carry the fourth star as a light-travel term B cos(2 pi (t - tc)/P4)
on the three-body model. Here it is a fourth body in the integration (r2347_quadruple.build4: circular, the period,
sky inclination, B and tc of a row of r2347-astrometry-joint.json, m4 from B), so its pull on the triple acts on the
times and the pair's tilt as well as its light travel. Its node against the triple's and the sign of its cos i are
not known (r2347_quadruple.py), so they are held at each of 24 orientations (node difference 0-330 deg in 30-deg
steps, cos i either sign) while the triple's twelve parameters and the three nuisances of r2347_quad.py --pernight
(same data and weights: 27 TESS times with the 3-min floor, TESS's |cos i|, 2018's primaries, Earthshine's ASAS-SN
half-year depths, errata's 30 per-night times) are refitted from that row's triple (least squares, 25 iterations).
The light-travel-only fit of the same row and data, refitted the same way, is the reference.
Run from the repository root:  python3 reviews/duet-findings/triples/r2347_quadruple_fit.py > reviews/duet-findings/triples/r2347-quadruple-fit-output.txt
Writes r2347-quadruple-fit.csv. Needs numpy, scipy, pandas, rebound."""
import os, sys, json, math, multiprocessing as mp
import numpy as np, pandas as pd
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.argv = [sys.argv[0]]
import r2347_fourth as F          # loads r2347_quad --pernight's data and weights
import r2347_quadruple as Q
N, R, A = F.N, F.R, F.A
LTT_BUILD = N.build
PERIODS = (9.0, 11.0, 16.0)


def fit(args):
    P4, sign, dOm = args
    r = Q.ROWS[P4]; p = np.array(r['p']); B, tc, ci = p[15], p[16], sign*p[17]
    m4 = Q.m4_for(B, P4, ci, p[9]); Q.TC_BTJD[0] = tc
    F.L4.update(P4=P4, B=B if dOm is None else 0.0, tc=tc)
    N.build = LTT_BUILD if dOm is None else (lambda x: Q.build4(x, P4, m4, B, tc, ci, dOm))
    lo, hi = np.array(A.LO) + 1e-9, np.array(A.HI) - 1e-9
    f = lambda z: R.Fq(z, qfix=0.0)
    p0 = np.clip(p[:15], lo, hi)
    c0 = float(np.sum(f(p0)**2))
    res = least_squares(f, p0, bounds=(lo, hi), x_scale=A.XS, max_nfev=25)
    z = res.fun; nt = len(N.TOB)
    return dict(P4=P4, m4=m4, sign=sign, dOmega=np.nan if dOm is None else dOm, chi2_start=c0, chi2=float(np.sum(z**2)),
                tess_times=float(np.sum(z[:nt]**2)), pernight=float(np.sum(z[nt + 6:nt + 36]**2)),
                i1=float(res.x[4]), inc2=float(res.x[10]), node2=float(res.x[11]), m3=10**float(res.x[9]))


def main():
    jobs = []
    for P4 in PERIODS:
        jobs.append((P4, 1, None))
        jobs += [(P4, s, float(d)) for s in (1, -1) for d in range(0, 360, 30)]
    with mp.Pool(4) as pool: out = pool.map(fit, jobs)
    df = pd.DataFrame(out); df.to_csv(os.path.join(HERE, 'r2347-quadruple-fit.csv'), index=False)
    print('R2347: fourth star as a body (24 orientations) against its light-travel term alone; chi2 of r2347_quad.py --pernight data')
    for P4 in PERIODS:
        d = df[df.P4 == P4]; ref = d[d.dOmega.isna()].iloc[0]; q = d[d.dOmega.notna()]
        print(f'\nP4 {P4:.0f} yr, m4 {q.m4.iloc[0]:.2f} Msun: light-travel term alone chi2 {ref.chi2:.1f} (start {ref.chi2_start:.1f}; TESS times {ref.tess_times:.1f}, per-night {ref.pernight:.1f})')
        print(f'  as a body: chi2 {q.chi2.min():.1f}-{q.chi2.max():.1f} (median {q.chi2.median():.1f}); before refitting {q.chi2_start.min():.1f}-{q.chi2_start.max():.1f}')
        for _, g in q.sort_values(['sign', 'dOmega'], ascending=[False, True]).iterrows():
            print(f'    cos i {"+" if g.sign > 0 else "-"}  dOmega {g.dOmega:5.0f}: chi2 {g.chi2:6.1f} (start {g.chi2_start:7.1f})  TESS {g.tess_times:5.1f}  per-night {g.pernight:5.1f}  m3 {g.m3:.3f}  inc2 {g.inc2:6.2f}  node2 {g.node2:+7.2f}')


if __name__ == '__main__':
    main()
