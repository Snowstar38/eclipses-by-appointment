"""R1576 (TIC 6660276; twin eclipses, true period 4.5629 d): a three-body fit of its eclipse times.

Times: every eclipse in TESS-SPOC sectors 43-45 and QLP sector 71 (timing/r1576-events.csv, from the short-baseline
sweep's machinery at the half period, so primaries and secondaries alternate; at 2P they are the same depth). In
sector 45 the eclipses arrive 75 min later within 20 days (about 3 min per day), far beyond any light-travel rate
(that would be 2% of c), so the model is dynamical. A REBOUND integration (IAS15) of the pair (two stars of M12/2 each,
M12 = 3.2 Msun for two 7,200 K stars of 2.2 Rsun) and a tertiary, coplanar and edge-on, the inner orbit circular; an
eclipse is a minimum of the pair's sky separation (60 samples per inner orbit, refined with a parabola) plus the light
travel of the pair's centre of mass. Fitted: m3, P2, e2, omega2, the outer mean anomaly at BTJD 2470, the inner
period and phase. One free zero point. Errors: the formal ones with a 0.5-min floor. A multistart over P2 (60-1000 d),
e2 and omega2 maps which outer periods can make the sector-45 jump. Needs numpy, pandas, scipy, rebound.
Run from the repository root:
  python3 reviews/duet-findings/timing/r1576_nbody.py > reviews/duet-findings/timing/r1576-nbody-output.txt
"""
import sys, concurrent.futures as cf
import numpy as np, pandas as pd, rebound
from scipy.optimize import least_squares

e = pd.read_csv('reviews/duet-findings/timing/r1576-events.csv')
t = e.btjd.values; s = np.hypot(e.err_min.values, 0.5)
M12 = float(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1] != 'quick' else 3.2
T0, T1 = 2470.0, 3262.0; AU_MIN = 499.004784 / 60; NS = 60; PH = 2.281447


def minima(p, tend=T1):
    m3, P2, e2, w2, M2, Pin, ph = p
    sim = rebound.Simulation(); sim.G = 4 * np.pi ** 2; sim.integrator = 'ias15'
    sim.add(m=M12 / 2); sim.add(m=M12 / 2, P=Pin / 365.25, e=0.0, inc=np.pi / 2, Omega=0., l=ph)
    sim.add(m=m3, P=P2 / 365.25, e=e2, omega=w2, inc=np.pi / 2, Omega=0., M=M2, primary=sim.com())
    sim.move_to_com()
    dt = Pin / NS; ts = np.arange(0, tend - T0, dt); out = np.empty((len(ts), 3)); pp = sim.particles
    for k, tk in enumerate(ts):
        sim.integrate(tk / 365.25); a, b = pp[0], pp[1]
        out[k] = (b.x - a.x, b.y - a.y, (a.z + b.z) / 2)
    r2 = out[:, 0] ** 2 + out[:, 1] ** 2
    i = np.where((r2[1:-1] < r2[:-2]) & (r2[1:-1] <= r2[2:]))[0] + 1
    a_, b_, c_ = r2[i - 1], r2[i], r2[i + 1]; off = 0.5 * (a_ - c_) / (a_ - 2 * b_ + c_)
    return T0 + ts[i] + off * dt - out[i, 2] * AU_MIN / 1440


CYC = np.round((t - t[0]) / PH).astype(int)


def resid(p):
    try:
        T = minima(p)
    except Exception:
        return np.full(len(t), 1e3)
    j0 = np.argmin(np.abs(T - t[0])); j = j0 + CYC
    if j[-1] >= len(T):
        return np.full(len(t), 1e3)
    d = (t - T[j]) * 1440
    c = np.sum(d / s ** 2) / np.sum(1 / s ** 2)
    return (d - c) / s


def start(args):
    P2, e2, w2, M2, q = args
    Pin = 2 * PH * (1 - 0.0); ph = (np.pi / 2 - 2 * np.pi * (t[0] - T0) / Pin) % (2 * np.pi)
    p0 = np.array([q * M12, P2, e2, w2, M2, Pin, ph])
    lb = [0.05, 40, 0.0, -10, -10, Pin - 0.01, -1]; ub = [8, 1500, 0.9, 10, 10, Pin + 0.01, 7.5]
    try:
        r = least_squares(resid, p0, bounds=(lb, ub), x_scale='jac', diff_step=1e-6, max_nfev=25)
        return 2 * r.cost, r.x
    except Exception:
        return np.inf, p0


if __name__ == '__main__':
    print(f'{len(t)} eclipses, BTJD {t.min():.0f}-{t.max():.0f}; pair {M12:.1f} Msun; errors with a 0.5-min floor')
    rng = np.random.default_rng(3)
    grid = [(P2, e2, w2, M2, q) for P2 in (60, 100, 160, 250, 400, 650, 1000) for e2 in (0.4, 0.7)
            for w2 in np.radians((0, 90, 180, 270)) for M2 in np.linspace(0, 2 * np.pi, 3, endpoint=False) for q in (0.3,)]
    with cf.ProcessPoolExecutor(8) as ex:
        res = list(ex.map(start, grid))
    res = sorted(res, key=lambda r: r[0])
    print('best starts (chi2 after a short fit):')
    for c2, p in res[:10]:
        print(f'  chi2 {c2:8.1f}: m3 {p[0]:.2f}, P2 {p[1]:.1f} d, e2 {p[2]:.2f}, w2 {np.degrees(p[3]) % 360:.0f}')
    byP = {}
    for c2, p in res:
        k = min((60, 100, 160, 250, 400, 650, 1000), key=lambda v: abs(np.log(p[1] / v)))
        byP[k] = min(byP.get(k, np.inf), c2)
    print('best chi2 by the outer period the fit ended near:', ', '.join(f'{k} d: {v:.0f}' for k, v in sorted(byP.items())))
    # refine the best five
    fin = []
    for c2, p in res[:5]:
        lb = [0.05, 40, 0.0, -10, -10, p[5] - 0.01, -1]; ub = [8, 1500, 0.95, 10, 10, p[5] + 0.01, 7.5]
        r = least_squares(resid, p, bounds=(lb, ub), x_scale='jac', diff_step=1e-6, max_nfev=300)
        fin.append((2 * r.cost, r.x, r))
    fin.sort(key=lambda q: q[0])
    print('\nrefined:')
    for c2, p, r in fin:
        T2p = T0 + (-p[4] % (2 * np.pi)) / (2 * np.pi) * p[1]
        print(f'  chi2 {c2:7.1f} for {len(t) - 8}: m3 {p[0]:.2f} Msun, P2 {p[1]:.1f} d, e2 {p[2]:.3f}, w2 {np.degrees(p[3]) % 360:.0f} deg, '
              f'periastron BTJD {T2p:.1f} (+ k P2), inner P {p[5]:.5f} d')
    c2, p, r = fin[0]
    rr = resid(p) * s
    print(f'best: residual rms {np.std(rr):.2f} min; params ' + ' '.join(f'{v:.8g}' for v in p))
    e['model_resid_min'] = rr
    print(e[['sector', 'btjd', 'oc_min', 'model_resid_min']].round(2).to_string(index=False))
