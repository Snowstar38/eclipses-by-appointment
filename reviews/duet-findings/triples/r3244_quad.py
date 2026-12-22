"""R3244 (TIC 234331676): do its eclipse times want a slow term besides the 142-d third star?
r3244_joint_leaveout.F(p, -1) (22 cube primary times with a 0.5-min floor, four durations, four secondary offsets, Gaia DR4's
astrometric elements and the twin-branch omega2) with one more parameter: q (t - 2023.0)^2 minutes added to every model
time (q in min per yr^2). Started from r3244-joint-leaveout.json's all-pairs solution with q 0 (free and held) and -1.
Run from the repository root:  python3 reviews/duet-findings/triples/r3244_quad.py > reviews/duet-findings/triples/r3244-quad-output.txt
Writes r3244-quad.json. Needs numpy, scipy, pandas, rebound."""
import os, sys, json, multiprocessing as mp
import numpy as np
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import r3244_joint_leaveout as JL
N = JL.N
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
    return JL.F(list(z[:-1]), -1)


def job(args):
    x, q0, qfix = args
    lo, hi, xs = list(N.LO) + [-20.0], list(N.HI) + [20.0], list(N.XS) + [0.1]
    z0 = np.clip(np.r_[x, q0], np.array(lo) + 1e-9, np.array(hi) - 1e-9)
    r = least_squares(Fq, z0, args=(qfix,), bounds=(lo, hi), x_scale=xs, max_nfev=120)
    return list(r.x), float(np.sum(r.fun**2)), qfix


if __name__ == '__main__':
    x = json.load(open(os.path.join(HERE, 'r3244-joint-leaveout.json')))['-1']['x']
    with mp.Pool(3) as pool: out = pool.map(job, [(x, 0.0, None), (x, -1.0, None), (x, 0.0, 0.0)])
    print('R3244 with a slow term q (t - 2023.0)^2 in the three-body times (joint objective, all pairs; 120 iterations):')
    res = []
    for z, c, qf in out:
        r = Fq(np.array(z), qf)
        q = z[-1] if qf is None else qf
        print(f'  q {"held" if qf is not None else "free"} {q:+.2f} min/yr^2: chi2 {c:.1f} (times {np.sum(r[:22]**2):.1f} for 22, durations {np.sum(r[22:26]**2):.1f}, '
              f'offsets {np.sum(r[26:30]**2):.1f}, DR4 {np.sum(r[30:]**2):.1f}) | P2 {z[5]:.2f}, e2 {z[6]**2 + z[7]**2:.3f}, m3 {10**z[9]:.2f}')
        res.append(dict(z=z, chi2=c, qfix=qf))
    json.dump(res, open(os.path.join(HERE, 'r3244-quad.json'), 'w'))
