"""R2916: how good is the three-body fit of r2916_nbody.py (outer orbit held at DR4, published branch, which the times
prefer) when the mutual inclination j between the pair and the third star's orbit is held at a set value?
A third star at j > 39.2 deg drives Zeiyel-Kozai-Lidov cycles of the pair's eccentricity on about
(P2^2/P1)(M123/m3)(1-e2^2)^1.5/(2 pi) ~ 8 yr here; general relativity (apsidal period ~8,000 yr) and tides
((R/a)^5 ~ 1e-6) are far too slow to stop them, and the pair is circular (secondary at phase 0.49979, equal durations),
so a long-lived system wants j < 39 deg or j > 141 deg.  Each j is a penalty term (0.2 deg width) added to the fit;
four starts per j (i1 84 or 96 deg, Omega1 set to give j, both signs), 60 evaluations each.  Also integrates the best fit and each profile point for 200 yr and reports
the pair's largest eccentricity.
python3 r2916_mutual.py -> r2916-mutual-output.txt, r2916-mutual.json"""
import math, json, os, sys, multiprocessing as mp
import numpy as np, rebound
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import r2916_nbody as N
JS = (15, 25, 35, 39, 50, 65, 80, 100, 115, 130, 141, 155, 165)
def mutual(x):
    P1, t0, i1, O1, m3, *_ = N.unpack(x, False)
    cj = math.cos(i1) * math.cos(N.I2) + math.sin(i1) * math.sin(N.I2) * math.cos(O1); return math.degrees(math.acos(max(-1, min(1, cj))))
def job(args):
    j, i1, O1 = args
    f = lambda p: np.concatenate([N.resid(p, False, 0), [(mutual(p) - j) / 0.2]])
    lo = [3.2760, N.T00 - 0.05, 0.5, -10, 0.02, 0.05]; hi = [3.2772, N.T00 + 0.05, 2.65, 10, 3.0, 0.3]
    try:
        r = least_squares(f, [N.P0, N.T00, i1, O1, 0.5, 0.135], bounds=(lo, hi), x_scale='jac', max_nfev=60, diff_step=1e-7)
        return j, r.x.tolist(), float(np.sum(N.resid(r.x, False, 0) ** 2)), mutual(r.x)
    except Exception: return j, None, 1e99, None
def emax(x, years=200):
    sim = N.build(np.array(x), False, 0); sim.dt = 0.02; e = 0.0
    for t in np.linspace(sim.t, sim.t + years * 365.25, 4000):
        sim.integrate(t); e = max(e, sim.particles[1].orbit(primary=sim.particles[0]).e)
    return e
if __name__ == '__main__':
    starts = []
    for j in JS:   # i1 84 or 96 deg; Omega1 solved so that the start sits at j (both signs); skipped where j cannot be reached
        for i1 in (84.0, 96.0):
            ci = (math.cos(math.radians(j)) - math.cos(math.radians(i1)) * math.cos(N.I2)) / (math.sin(math.radians(i1)) * math.sin(N.I2))
            if abs(ci) <= 1:
                for sg in (1, -1): starts.append((j, math.radians(i1), sg * math.acos(ci)))
            else: starts.append((j, math.radians(i1), 0.0 if ci > 1 else math.pi))
    with mp.Pool(os.cpu_count()) as pool: res = pool.map(job, starts)
    best = {}
    for j, x, c2, jj in res:
        if x is not None and (j not in best or c2 < best[j][1]): best[j] = (x, c2, jj)
    with mp.Pool(os.cpu_count()) as pool: em = pool.map(emax, [best[j][0] for j in JS])
    B = json.load(open(os.path.join(HERE, 'r2916-nbody.json')))
    OUT = ['R2916: three-body fit (DR4 outer orbit held, published branch) with the mutual inclination held',
           f'  free fit: chi2 {B["chi2"]:.1f} at j {mutual(B["x"]):.1f} deg; pair alone (a line through the times) 264.3 for the times alone']
    for j, e in zip(JS, em):
        x, c2, jj = best[j]; r = N.resid(np.array(x), False, 0); nt = len(N.TOB)
        OUT.append(f'  j {jj:6.1f} deg: chi2 {c2:7.1f} (times {np.sum(r[:nt]**2):6.1f}, T14 {np.sum(r[nt:nt+len(N.TT)]**2):5.1f}, a0 {r[-1]**2:4.1f}) '
                   f'm3 {x[4]:.3f} rho {x[5]:.4f} i1 {math.degrees(x[2]):.2f}; largest pair e over 200 yr {e:.3f}')
    OUT.append(f'  best free fit: largest pair e over 200 yr {emax(B["x"]):.3f}')
    print('\n'.join(OUT)); open(os.path.join(HERE, 'r2916-mutual-output.txt'), 'w').write('\n'.join(OUT) + '\n')
    json.dump({str(j): best[j] for j in JS}, open(os.path.join(HERE, 'r2916-mutual.json'), 'w'), indent=1)


def onset(x, years=200):
    """years after BTJD ~3719 until the pair's eccentricity first passes 0.01, 0.1 and 0.5 (best free fit)"""
    sim = N.build(np.array(x), False, 0); sim.dt = 0.02; t0 = sim.t; out = {}
    for t in np.linspace(t0, t0 + years * 365.25, 8000):
        sim.integrate(t); e = sim.particles[1].orbit(primary=sim.particles[0]).e
        for th in (0.01, 0.1, 0.5):
            if th not in out and e > th: out[th] = (t - t0) / 365.25
    return out


def stable_without_a0(args):
    """a stable mutual inclination with DR4's photocentre size left out: does the tilt plus the times allow it?"""
    j, i1, O1 = args
    N.USE['a0'] = 0.0
    f = lambda p: np.concatenate([N.resid(p, False, 0), [(mutual(p) - j) / 0.2]])
    lo = [3.2760, N.T00 - 0.05, 0.5, -10, 0.02, 0.05]; hi = [3.2772, N.T00 + 0.05, 2.65, 10, 3.0, 0.3]
    best = None
    for m3 in (0.3, 1.0):
        r = least_squares(f, [N.P0, N.T00, i1, O1, m3, 0.135], bounds=(lo, hi), x_scale='jac', max_nfev=150, diff_step=1e-7)
        rr = N.resid(r.x, False, 0); nt = len(N.TOB)
        c = (np.sum(rr[:nt] ** 2), np.sum(rr[nt:nt + len(N.TT)] ** 2), r.x[4], mutual(r.x))
        if best is None or c[0] + c[1] < best[0] + best[1]: best = c
    N.USE['a0'] = 1.0
    return j, best
