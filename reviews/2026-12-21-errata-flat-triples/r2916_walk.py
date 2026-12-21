"""R2916 (TIC 409899510, 3.2766 d): how far can the two orbital planes be brought together?

r2916_nbody.py holds Gaia DR4's outer inclination at 107.97 deg and finds one basin, with the
planes 86 deg apart. r2916_flat.py frees that inclination under its 5.19-deg error and starts
flat; every flat start cycle-slips (chi2 about 1e6), which says the optimiser could not get going
from cold, not that a flat orbit is excluded.

A cold start cannot distinguish those. This walks the mutual inclination instead: a Gaussian term
holds it at a target, the target steps down from the 86-deg solution, and every step warm-starts
from the one above, so the fit is carried continuously into the flat region rather than dropped
into it. What comes out is a profile of chi2 against mutual inclination, which answers the
question a cold start cannot: at what separation does the misfit start to climb, and how fast.

The reported chi2 excludes the holding term, so it compares directly with r2916-nbody-output.txt.

  python r2916_walk.py [--branch 0|1] [--step 2.0] [--stop 1.0] [--release]

Writes r2916-walk-<branch>.json and prints the profile.
"""
import os, sys, math, json, argparse
import numpy as np
from scipy.optimize import least_squares

HERE = os.path.dirname(os.path.abspath(__file__))
TRIPLES = os.environ.get('DUET_TRIPLES', os.path.join(HERE, '..', 'duet-findings', 'triples'))
sys.path.insert(0, TRIPLES)
import r2916_nbody as B  # noqa: E402

I2D, I2E = 107.972651, 5.185849      # Gaia DR4 outer inclination and its error, degrees
SIG_J = 0.25                          # degrees; the holding term's width
LO = [3.2760, B.T00 - 0.05, 0.5, -10.0, 0.02, 0.05, 60.0]
HI = [3.2772, B.T00 + 0.05, 2.65, 10.0, 3.0, 0.3, 150.0]


def mutual(p):
    """angle between the inner and outer orbital planes, degrees"""
    i1, O1, i2 = p[2], p[3], math.radians(p[6])
    c = math.cos(i1)*math.cos(i2) + math.sin(i1)*math.sin(i2)*math.cos(O1)
    return math.degrees(math.acos(max(-1.0, min(1.0, c))))


def resid(p, branch, j_target):
    """model residuals, the DR4 inclination term, and (when j_target is given) the holding term"""
    B.I2 = math.radians(p[6])
    r = np.r_[B.resid(np.asarray(p[:6]), False, branch), (p[6] - I2D) / I2E]
    if j_target is None:
        return r
    return np.r_[r, (mutual(p) - j_target) / SIG_J]


def chi2_free(p, branch):
    """chi2 of the model and the DR4 term alone: what the holding term is not paying for"""
    return float(np.sum(resid(p, branch, None) ** 2))


def parts(p, branch):
    r = resid(p, branch, None); nt, nT = len(B.TOB), len(B.TT)
    return float(np.sum(r[:nt]**2)), float(np.sum(r[nt:nt+nT]**2)), float(r[nt+nT]**2), float(r[-1])


def step(p0, branch, j_target, nfev):
    r = least_squares(resid, p0, args=(branch, j_target), bounds=(LO, HI),
                      x_scale='jac', max_nfev=nfev, diff_step=1e-7)
    return r.x.tolist()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--branch', type=int, default=0)
    ap.add_argument('--step', type=float, default=2.0)
    ap.add_argument('--stop', type=float, default=1.0)
    ap.add_argument('--nfev', type=int, default=200)
    ap.add_argument('--release', action='store_true', help='refit without the holding term at each rung')
    a = ap.parse_args()

    seed = json.load(open(os.path.join(TRIPLES, 'r2916-nbody.json')))
    p = list(seed['x']) + [I2D]
    p = step(p, a.branch, None, a.nfev)          # settle with i2 free, no holding term
    j0 = mutual(p)
    t_, d_, a_, i_ = parts(p, a.branch)
    print(f'R2916, branch {"published" if a.branch == 0 else "flipped"}: start from the held-i2 solution, '
          f'i2 freed under {I2D:.2f} +- {I2E:.2f} deg')
    print(f'  mutual {j0:6.2f} deg  chi2 {chi2_free(p, a.branch):10.1f}  '
          f'(times {t_:.1f}/{len(B.TOB)}, T14 {d_:.1f}/{len(B.TT)}, a0 {a_:.1f}, i2 pull {i_:+.2f})  '
          f'm3 {p[4]:.3f}  i1 {math.degrees(p[2]):.2f}  i2 {p[6]:.2f}  rho {p[5]:.4f}')

    rows = [dict(j_target=None, j=j0, chi2=chi2_free(p, a.branch), x=list(p),
                 parts=parts(p, a.branch), released=None)]
    targets = np.arange(math.floor(j0 / a.step) * a.step, a.stop - 1e-9, -a.step)
    print(f'  walking the mutual inclination down in {a.step:g}-deg steps, each warm-started from the one above')
    for jt in targets:
        p = step(p, a.branch, float(jt), a.nfev)
        j, c2 = mutual(p), chi2_free(p, a.branch)
        t_, d_, a_, i_ = parts(p, a.branch)
        rel = None
        if a.release:
            q = step(p, a.branch, None, a.nfev)
            rel = dict(j=mutual(q), chi2=chi2_free(q, a.branch))
        rows.append(dict(j_target=float(jt), j=j, chi2=c2, x=list(p), parts=(t_, d_, a_, i_), released=rel))
        tail = f'  -> released to {rel["j"]:5.2f} deg, chi2 {rel["chi2"]:.1f}' if rel else ''
        print(f'  mutual {j:6.2f} deg  chi2 {c2:10.1f}  (times {t_:8.1f}, T14 {d_:7.1f}, a0 {a_:.1f}, '
              f'i2 pull {i_:+.2f})  m3 {p[4]:.3f}  i1 {math.degrees(p[2]):.2f}  i2 {p[6]:.2f}  rho {p[5]:.4f}{tail}', flush=True)

    out = os.path.join(HERE, f'r2916-walk-{a.branch}.json')
    json.dump(rows, open(out, 'w'), indent=1)
    best = min(rows, key=lambda r: r['chi2'])
    print(f'  lowest chi2 on the walk: {best["chi2"]:.1f} at mutual {best["j"]:.2f} deg')


if __name__ == '__main__':
    main()
