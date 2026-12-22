"""R2916 (TIC 409899510): do its eclipse times also want a slow term besides the DR4 124.5-d third star?
r2916_nbody.py --free-outer (61 cube times with a 0.3-min floor, 11 T14, DR4's photocentre size, DR4 priors on the outer
orbit) with one more parameter: q (t - 2023.0)^2 minutes added to every model time (q in min per yr^2). Started from
r2916-nbody-free.json's best fit of each branch with q 0 and -1.
Run from the repository root:  python3 reviews/duet-findings/triples/r2916_quad.py > reviews/duet-findings/triples/r2916-quad-output.txt
Writes r2916-quad.json. Needs numpy, scipy, pandas, rebound."""
import os, sys, json, multiprocessing as mp
import numpy as np
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.argv = [sys.argv[0]]
import r2916_nbody as N

TQ = (2023.0 - 2014.936)*365.25
_model = N.model


def resid_q(z, branch):
    q = z[-1]; p = z[:-1]
    def mq(pp, fo, br):
        t, c = _model(pp, fo, br)
        return t + q*((t - TQ)/365.25)**2/1440, c
    N.model = mq
    try: return N.resid(p, True, branch)
    finally: N.model = _model


def fit(args):
    p0, branch, qfix = args
    lo = [3.2760, N.T00 - 0.05, 0.5, -10, 0.02, 0.05, 120, 0.0, -120, N.TPD - 40, -20.0]
    hi = [3.2772, N.T00 + 0.05, 2.65, 10, 3.0, 0.3, 129, 0.9, 230, N.TPD + 40, 20.0]
    if qfix is not None: lo[-1], hi[-1] = qfix - 1e-6, qfix + 1e-6
    z0 = np.clip(np.r_[p0, 0.0 if qfix is None else qfix], np.array(lo) + 1e-9, np.array(hi) - 1e-9)
    r = least_squares(resid_q, z0, args=(branch,), bounds=(lo, hi), x_scale='jac', max_nfev=250, diff_step=1e-7)
    return r.x.tolist(), float(np.sum(r.fun**2)), branch, qfix


if __name__ == '__main__':
    d = json.load(open(os.path.join(HERE, 'r2916-nbody-free.json')))
    starts = {}
    for x, c, b in d['top']:                         # [x, chi2, branch]
        if b not in starts or c < starts[b][1]: starts[b] = (x, c)
    jobs = []
    for b, (x, c) in starts.items():
        jobs += [(np.array(x[:10]), b, None), (np.array(x[:10]), b, 0.0)]
    with mp.Pool(4) as pool: out = pool.map(fit, jobs)
    nt = len(N.TOB)
    print('R2916 with a slow term q (t - 2023.0)^2 added to the three-body times (free outer orbit under DR4 priors):')
    res = []
    for z, c, b, qf in out:
        r = resid_q(np.array(z), b)
        lab = 'published' if b == 0 else 'flipped'
        print(f'  branch {lab}, q {"free" if qf is None else "held"} {z[-1]:+.2f} min/yr^2: chi2 {c:.1f} (times {np.sum(r[:nt]**2):.1f} for {nt}, '
              f'T14 {np.sum(r[nt:nt + len(N.TT)]**2):.1f}, a0 {r[nt + len(N.TT)]**2:.1f}) | m3 {z[4]:.3f}, rho {z[5]:.4f}, P2 {z[6]:.2f}, e2 {z[7]:.3f}')
        res.append(dict(branch=b, qfix=qf, z=z, chi2=c))
    json.dump(res, open(os.path.join(HERE, 'r2916-quad.json'), 'w'))
