"""TIC 239208882: for each TESS three-body minimum (nbody-solutions.json, chi2 < 15) search its neighbourhood for a point
that also agrees with Gaia's 85 G visits: Nelder-Mead on chi2_TESS + chi2_Gaia (nbody.resid2 and nbody.gaia_check;
Gaia chi2 capped at 25 per visit, null = no eclipse seen = 65.1). The backward extrapolation over 2-7 years moves the
2014-2020 eclipses by hours for parameter changes inside the TESS errors, so a minimum is 'excluded by Gaia' only if no
neighbour passes. Writes nbody-solutions-gaia.json and refine-gaia-output.txt.
Run from the repository root (2 processes):  python3 reviews/2026-12-20-next-400-second-look/third-bodies/tic239208882/refine_gaia.py"""
import os, sys, json, math, multiprocessing as mp, numpy as np
from scipy.optimize import minimize
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import nbody as N
tg, yg = N.gaia_visits()


def total(q):
    if not (0 < q[2]**2 + q[3]**2 < 0.8 and -2.5 < q[5] < 0.5): return 1e6
    r = N.resid2(q); ct = float(np.sum(r**2))
    if ct > 200: return 1e4 + ct
    x, m = N.anchor(q[:6], q[6])
    if x is None: return 1e6
    g = N.gaia_check(x, q[6], tg, yg)
    return ct + (g[0] if g else 300.0)


def refine(s):
    x = np.array(s['p']); q0 = np.array([x[1], x[2], x[4], x[5], x[6], x[7], s['P2']])
    step = np.array([2e-3, 5e-3, 0.02, 0.02, 0.03, 0.02, 0.004*s['P2']])
    simplex = np.vstack([q0] + [q0 + step*np.eye(7)[i] for i in range(7)])
    r = minimize(total, q0, method='Nelder-Mead', options=dict(initial_simplex=simplex, maxfev=260, xatol=1e-5, fatol=0.05))
    q = r.x; res = N.resid2(q); x, m = N.anchor(q[:6], q[6]); g = N.gaia_check(x, q[6], tg, yg)
    return dict(start_P2=s['P2'], start_chi2=s['chi2'], start_chi2_gaia=s['chi2_gaia'], chi2=float(np.sum(res**2)), chi2_gaia=g[0] if g else None, P1_mean_gaia_era=g[1] if g else None,
                gaia_worst=g[2] if g else None, P2=float(q[6]), m3=float(10**x[7]), e2=float(x[4]**2 + x[5]**2), w2=math.degrees(math.atan2(x[5], x[4])) % 360, lam2=math.degrees(x[6]) % 360,
                P1=float(x[0] + N.PREF), e1=float(x[1]**2 + x[2]**2), w1=math.degrees(math.atan2(x[2], x[1])) % 360, Tc=float(x[3] + N.TOB[0]), p=list(map(float, x)),
                res_min=[round(float(v), 2) for v in (m[0] - N.TOB)*1440], esw_model=[round(float(v), 4) for v in m[1]])


if __name__ == '__main__':
    S = json.load(open(os.path.join(HERE, 'nbody-solutions.json'))); sols = [s for s in S['solutions'] if s['chi2'] < 15]
    out = [f'Gaia null chi2 {S["gaia_null_chi2"]:.1f}; TESS data {S["ndata"]} (two anchors), 9 parameters', 'start: P2 chi2 chi2_G -> refined: P2 m3 e2 chi2 chi2_G meanP(2014-20) worst Gaia visits']
    R = []
    with mp.Pool(2) as pool:
        for r in pool.imap(refine, sols):
            R.append(r)
            out.append(f"{r['start_P2']:7.2f} {r['start_chi2']:6.2f} {r['start_chi2_gaia']:6.1f} -> {r['P2']:7.2f} {r['m3']:.3f} {r['e2']:.2f} {r['chi2']:6.2f} {r['chi2_gaia']:6.1f} {r['P1_mean_gaia_era']:.5f} {r['gaia_worst']}")
            print(out[-1], flush=True)
            S2 = dict(S); S2['solutions'] = R; json.dump(S2, open(os.path.join(HERE, 'nbody-solutions-gaia.json'), 'w'), indent=0)
    open(os.path.join(HERE, 'refine-gaia-output.txt'), 'w').write('\n'.join(out) + '\n')
