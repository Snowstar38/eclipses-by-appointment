"""R3241 (TIC 198181362): do its eclipse times want a slow term besides the 237-d third star?
r3241_dr4orbit.F(p, dr4=True) (67 QLP times with a 0.5-min floor, twelve |cos i|, the 2019-20 limit, DR4's five
astrometric terms) with one more parameter: q (t - 2023.0)^2 minutes added to every model time (q in min per yr^2).
Started from r3241-joint.json's best solution with q 0 (free and held) and q -1.
Run from the repository root:  python3 reviews/duet-findings/triples/r3241_quad.py > reviews/duet-findings/triples/r3241-quad-output.txt
Writes r3241-quad.json. Needs numpy, scipy, pandas, rebound."""
import os, sys, json, multiprocessing as mp
import numpy as np
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import r3241_dr4orbit as D
N = D.N
D.setup()
TQ = (2023.0 - 2014.936)*365.25
Q = [0.0]
_model = N.model


def model_q(p):
    r = _model(p)
    if r is None: return None
    t, c, n = r
    return t + Q[0]*((t - TQ)/365.25)**2/1440, c, n


N.model = model_q


def Fq(z, qfix):
    Q[0] = z[-1] if qfix is None else qfix
    return D.F(list(z[:-1]), True)


def job(args):
    x, q0, qfix = args
    lo, hi, xs = list(N.LO) + [-20.0], list(N.HI) + [20.0], list(N.XS) + [0.1]
    z0 = np.clip(np.r_[x, q0], np.array(lo) + 1e-9, np.array(hi) - 1e-9)
    r = least_squares(Fq, z0, args=(qfix,), bounds=(lo, hi), x_scale=xs, max_nfev=80)
    return list(r.x), float(np.sum(r.fun**2)), qfix


if __name__ == '__main__':
    x = min(json.load(open(os.path.join(HERE, 'r3241-joint.json'))), key=lambda o: o['chi2'])['x']
    with mp.Pool(3) as pool: out = pool.map(job, [(x, 0.0, None), (x, -1.0, None), (x, 0.0, 0.0)])
    nt = len(N.TOB)
    print('R3241 with a slow term q (t - 2023.0)^2 in the three-body times (DR4 astrometric terms on; 80 iterations):')
    res = []
    for z, c, qf in out:
        r = Fq(np.array(z), qf)
        q = z[-1] if qf is None else qf
        print(f'  q {"held" if qf is not None else "free"} {q:+.2f} min/yr^2: chi2 {c:.1f} (times {np.sum(r[:nt]**2):.1f} for {nt}, |cos i| and limit '
              f'{np.sum(r[nt:nt + len(N.EPT)]**2):.1f}, astrometry {np.sum(r[-5:]**2):.1f}) | P2 {z[5]:.2f}, e2 {z[6]**2 + z[7]**2:.3f}, m3 {10**z[9]:.2f}')
        res.append(dict(z=z, chi2=c, qfix=qf))
    json.dump(res, open(os.path.join(HERE, 'r3241-quad.json'), 'w'))
