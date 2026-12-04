"""R1576: does a tilted outer orbit let a lighter third body make the eclipse jump?

The coplanar fit at Gaia DR4's outer period (timing/r1576_gaia_dr4.py) needs m3 about 0.8 of the pair's mass, which
Gaia's photocentre orbit says gives only 12-15% of the light. Here the outer orbit keeps Gaia's sky inclination
(87.6 deg) and its node is turned by dOmega on the sky against the edge-on inner orbit, so the mutual inclination is
about dOmega. For each dOmega (0-75 deg) the fit frees m3, e2, omega2, the periastron, the inner period and phase,
with P2 at Gaia's 170.134 d and the pair at 3.2 Msun; same integrator and eclipse finder as timing/r1576_nbody.py.
Run from the repository root:
  python3 reviews/duet-findings/timing/r1576_mutual_inclination.py > reviews/duet-findings/timing/r1576-mutual-inclination-output.txt
"""
import sys, importlib.util, concurrent.futures as cf
import numpy as np, rebound
from scipy.optimize import least_squares

sys.argv = ['x', '3.2']
spec = importlib.util.spec_from_file_location('nb', 'reviews/duet-findings/timing/r1576_nbody.py')
nb = importlib.util.module_from_spec(spec); spec.loader.exec_module(nb)
P2 = 170.134149; INC2 = np.radians(87.566); M12 = 3.2


def minima(p, dO):
    m3, e2, w2, M2, Pin, ph = p
    sim = rebound.Simulation(); sim.G = 4 * np.pi ** 2; sim.integrator = 'ias15'
    sim.add(m=M12 / 2); sim.add(m=M12 / 2, P=Pin / 365.25, e=0.0, inc=np.pi / 2, Omega=0., l=ph)
    sim.add(m=m3, P=P2 / 365.25, e=e2, omega=w2, inc=INC2, Omega=dO, M=M2, primary=sim.com())
    sim.move_to_com()
    dt = Pin / nb.NS; ts = np.arange(0, nb.T1 - nb.T0, dt); out = np.empty((len(ts), 3)); pp = sim.particles
    for k, tk in enumerate(ts):
        sim.integrate(tk / 365.25); a, b = pp[0], pp[1]
        out[k] = (b.x - a.x, b.y - a.y, (a.z + b.z) / 2)
    r2 = out[:, 0] ** 2 + out[:, 1] ** 2
    i = np.where((r2[1:-1] < r2[:-2]) & (r2[1:-1] <= r2[2:]))[0] + 1
    a_, b_, c_ = r2[i - 1], r2[i], r2[i + 1]; off = 0.5 * (a_ - c_) / (a_ - 2 * b_ + c_)
    return nb.T0 + ts[i] + off * dt - out[i, 2] * nb.AU_MIN / 1440, np.sqrt(r2[i]) / 0.0102   # separation in Rsun


def resid(p, dO):
    try:
        T, sep = minima(p, dO)
    except Exception:
        return np.full(len(nb.t), 1e3)
    j0 = np.argmin(np.abs(T - nb.t[0])); j = j0 + nb.CYC
    if j[-1] >= len(T):
        return np.full(len(nb.t), 1e3)
    d = (nb.t - T[j]) * 1440; c = np.sum(d / nb.s ** 2) / np.sum(1 / nb.s ** 2)
    return (d - c) / nb.s


def run(dOdeg):
    dO = np.radians(dOdeg); best = None
    Pin = 2 * nb.PH; ph = (np.pi / 2 - 2 * np.pi * (nb.t[0] - nb.T0) / Pin) % (2 * np.pi)
    for m30 in (1.0, 2.5):
        for w0 in (np.radians(142), np.radians(322)):
            p0 = np.array([m30, 0.59, w0, 2 * np.pi * (nb.T0 - 2534.0) / P2, Pin, ph])
            lb = [0.05, 0.0, -10, -10, Pin - 0.01, -1]; ub = [8, 0.95, 10, 10, Pin + 0.01, 7.5]
            r = least_squares(resid, p0, args=(dO,), bounds=(lb, ub), x_scale='jac', diff_step=1e-6, max_nfev=150)
            if best is None or r.cost < best.cost:
                best = r
    p = best.x; T, sep = minima(p, dO)
    Tp = nb.T0 + (-p[3] % (2 * np.pi)) / (2 * np.pi) * P2; Tp += P2 * round((2533.5 - Tp) / P2)
    return dOdeg, 2 * best.cost, p, Tp, sep.min(), sep.max()


if __name__ == '__main__':
    with cf.ProcessPoolExecutor(6) as ex:
        res = list(ex.map(run, (0, 15, 30, 45, 60, 75)))
    print(f'{len(nb.t)} eclipses; pair {M12} Msun; P2 fixed at {P2} d; outer sky inclination 87.6 deg')
    print('dOmega  chi2(29 dof)   m3    e2   omega2  periastron  min-max sky separation at eclipse (Rsun; sum of radii 4.4)')
    for dO, c2, p, Tp, smin, smax in res:
        print(f'{dO:5d}   {c2:8.1f}   {p[0]:5.2f}  {p[1]:.3f}  {np.degrees(p[2]) % 360:6.1f}  {Tp:8.1f}   {smin:.2f}-{smax:.2f}')
