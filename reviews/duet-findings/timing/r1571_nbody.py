"""R1571 (TIC 459969365, 9.0066 d): a three-body fit of its eclipse times.

Times: timing/r1571-events.csv, without the two sector-26 QLP events whose errors exceed 10 min. Model: a REBOUND
integration (IAS15) of the 9.0-d pair (two stars of M12/2 each, M12 = 2.0 Msun) and a tertiary on an eccentric
outer orbit; an eclipse is a minimum of the pair's sky separation (100 samples per inner orbit, refined with a
parabola) plus the light travel of the pair's centre of mass. Fitted: m3, P2, e2, omega2, the outer mean anomaly at
BTJD 1700, the inner e and omega (as e cos w, e sin w), the inner period and phase, and the outer inclination against
the line of sight (iout; the inner orbit at i = 90 deg, both nodes on the sky at 0, so iout - 90 is the mutual
inclination). The only free terms outside the integration are one zero point and one constant secondary offset
(the secondary template's grid offset, see the Timing entry). The secondaries' own drift against the primaries is
left to the physics: it is the test. Errors: the formal ones with a 1.0-min floor (timing/r1571-dynamical-output.txt).
The fitted m3 scales with the assumed pair mass M12 (first argument, default 2.0); the output file holds the runs
for 1.2, 2.0 and 3.0 Msun. Needs numpy, pandas, scipy, rebound. Run from the repository root (about 30-60 min each):
  for m in 1.2 2.0 3.0; do python3 reviews/duet-findings/timing/r1571_nbody.py $m; echo; done > reviews/duet-findings/timing/r1571-nbody-output.txt"""
import sys
import numpy as np, pandas as pd, rebound
from scipy.optimize import least_squares

e = pd.read_csv('reviews/duet-findings/timing/r1571-events.csv'); e = e[e.err_min < 10].reset_index(drop=True)
t = e.btjd.values; s = np.hypot(e.err_min.values, 1.0); kind = np.where(e.kind == 'sec', 2, 1)
M12 = float(sys.argv[1]) if len(sys.argv) > 1 else 2.0
T0, T1 = 1700.0, 3700.0; AU_MIN = 499.004784 / 60; NS = 100


def simulate(p, tend=T1):
    m3, P2, e2, w2, M2, ec, es, Pin, ph, iout = p
    ein = np.hypot(ec, es); win = np.arctan2(es, ec)
    sim = rebound.Simulation(); sim.G = 4 * np.pi**2; sim.integrator = 'ias15'
    sim.add(m=M12 / 2); sim.add(m=M12 / 2, P=Pin / 365.25, e=ein, omega=win, inc=np.pi / 2, Omega=0., l=ph)
    sim.add(m=m3, P=P2 / 365.25, e=e2, omega=w2, inc=np.radians(iout), Omega=0., M=M2, primary=sim.com())
    sim.move_to_com()
    dt = Pin / NS; ts = np.arange(0, tend - T0, dt); n = len(ts)
    out = np.empty((n, 4)); pp = sim.particles
    for k, tk in enumerate(ts):
        sim.integrate(tk / 365.25)
        a, b = pp[0], pp[1]
        out[k] = (b.x - a.x, b.y - a.y, b.z - a.z, (a.z + b.z) / 2)
    # line of sight along +z: the observer at z = +inf; sky plane x, y
    r2 = out[:, 0]**2 + out[:, 1]**2
    i = np.where((r2[1:-1] < r2[:-2]) & (r2[1:-1] <= r2[2:]))[0] + 1
    a_, b_, c_ = r2[i - 1], r2[i], r2[i + 1]; off = 0.5 * (a_ - c_) / (a_ - 2 * b_ + c_)
    T = T0 + ts[i] + off * dt - out[i, 3] * AU_MIN / 1440   # farther (z < 0) arrives later
    lab = np.where(out[i, 2] < 0, 1, 2)                       # star 2 behind (z < 0) = eclipse of star 2 ... label 1
    return T, lab


CYC = e.cycle.values.astype(int)


def model(p):
    """predicted times matched by cycle number: label-1 eclipses are primaries, cycle c0 + j for the j-th one, with c0
    set by the primary nearest the first observed primary; each secondary takes the cycle of the primary before it."""
    T, lab = simulate(p)
    Tp = T[lab == 1]; Ts = T[lab == 2]
    if len(Tp) < 10 or len(Ts) < 10: return None
    t1 = t[kind == 1][0]; j0 = np.argmin(np.abs(Tp - t1)); c0 = CYC[kind == 1][0] - j0
    pred = np.full(len(t), np.nan)
    jp = CYC - c0
    ok = (jp >= 0) & (jp < len(Tp))
    pred[(kind == 1) & ok] = Tp[jp[(kind == 1) & ok]]
    # secondaries: the first label-2 eclipse after each primary
    js = np.searchsorted(Ts, Tp)
    okk = (kind == 2) & ok
    jj = js[jp[okk]]; good = jj < len(Ts)
    tmp = np.full(okk.sum(), np.nan); tmp[good] = Ts[jj[good]]; pred[okk] = tmp
    return pred


SWAP = [False]


def resid(p):
    pred = model(p)
    if pred is None or np.isnan(pred).any(): return np.full(len(t), 1e3)
    d = (t - pred) * 1440
    X = np.array([np.ones_like(t), CYC - 300., (kind == 2).astype(float)]).T / s[:, None]
    c, *_ = np.linalg.lstsq(X, d / s, rcond=None)
    return d / s - X @ c


if __name__ == '__main__':
    print(f'{len(t)} eclipses ({(kind == 2).sum()} secondaries); pair {M12:.1f} Msun; errors with a 1.0-min floor')
    # Starting points: outer orbit from timing/r1571-dynamical-output.txt; inner period and phase set from the times.
    Pin0 = 9.006620
    best = None
    for e2 in (0.45, 0.55, 0.65):
        for m3 in (0.4 * M12, 0.9 * M12):
            for w2 in np.radians(np.arange(0, 360, 45)):
                # mean anomaly at T0 so that periastron falls near BTJD 2146
                M20 = 2 * np.pi * (T0 - 2146.0) / 473.8
                tp0 = t[kind == 1][0]
                for ph in [np.pi / 2 - 2 * np.pi * (tp0 - T0) / Pin0 + k * np.pi + dd for k in (0, 1) for dd in np.linspace(-0.06, 0.06, 7)]:
                    ph = ph % (2 * np.pi)
                    p0 = np.array([m3, 473.8, e2, w2, M20, 0.0, 0.0, Pin0, ph, 90.0])
                    r = resid(p0)
                    c2 = np.sum(r**2)
                    if best is None or c2 < best[0]: best = (c2, p0)
        print(f'  grid e2 {e2}: best chi2 so far {best[0]:.0f}', flush=True)
    p0 = best[1]
    lb = [0.05, 460, 0.0, -10, -10, -0.2, -0.2, 9.0065, -1.0, 50]; ub = [6, 490, 0.9, 10, 10, 0.2, 0.2, 9.0067, 7.5, 130]
    # first the outer orbit, inner circular and coplanar
    def r_c(q): return resid(np.r_[q[:5], 0, 0, q[5:7], 90.0])
    r = least_squares(r_c, np.r_[p0[:5], p0[7:9]], bounds=(np.r_[lb[:5], lb[7:9]], np.r_[ub[:5], ub[7:9]]), x_scale='jac', diff_step=1e-6, max_nfev=300)
    pc = np.r_[r.x[:5], 0, 0, r.x[5:7], 90.0]
    print(f'coplanar, inner circular: chi2 {2 * r.cost:.1f} for {len(t) - 2 - 7}; m3 {pc[0]:.2f}, P2 {pc[1]:.2f}, e2 {pc[2]:.3f}, w2 {np.degrees(pc[3]) % 360:.0f}', flush=True)
    r2 = None
    for i0 in (90.0, 100.0):
        rr = least_squares(resid, np.r_[pc[:9], i0] + np.r_[0, 0, 0, 0, 0, 0.002, 0.002, 0, 0, 0], bounds=(lb, ub), x_scale='jac', diff_step=1e-6, max_nfev=400)
        print(f'  all free from i_out {i0:.0f}: chi2 {2 * rr.cost:.1f}', flush=True)
        if r2 is None or rr.cost < r2.cost: r2 = rr
    pf = r2.x
    J = r2.jac; cov = np.linalg.pinv(J.T @ J); err = np.sqrt(np.diag(cov))
    names = ['m3 (Msun)', 'P2 (d)', 'e2', 'omega2 (rad)', 'M2 at BTJD 1700 (rad)', 'e_in cos w', 'e_in sin w', 'P_in osc (d)', 'inner phase (rad)', 'i_out (deg)']
    print(f'all free: chi2 {2 * r2.cost:.1f} for {len(t) - 2 - 10}')
    for n_, v, er in zip(names, pf, err): print(f'  {n_:24s} {v:+.5f} +- {er:.5f}')
    ein = np.hypot(pf[5], pf[6]); print(f'  inner e {ein:.4f}, mutual inclination {abs(pf[9] - 90):.1f} deg; m3/M123 {pf[0] / (pf[0] + M12):.2f}')
    T2p = T0 + (-pf[4] % (2 * np.pi)) / (2 * np.pi) * pf[1]
    print(f'  outer periastron BTJD {T2p:.1f} (+ k x {pf[1]:.2f} d)')
    rr = resid(pf) * s
    ph = ((t - T2p) / pf[1]) % 1
    print(f'  residual rms {np.std(rr):.2f} min (formal errors median {np.median(e.err_min):.2f}); within 0.05 of periastron {np.std(rr[(ph < .05) | (ph > .95)]):.2f}, elsewhere {np.std(rr[(ph >= .05) & (ph <= .95)]):.2f}')
    # the eclipse interval: secondary minus primary, per sector, observed against model
    pred = model(pf); d = (t - pred) * 1440
    X = np.array([np.ones_like(t), CYC - 300., (kind == 2).astype(float)]).T / s[:, None]
    c, *_ = np.linalg.lstsq(X, d / s, rcond=None)
    e['model_oc'] = e.oc_min - (d - (X * s[:, None]) @ c)
    print('\nsector medians, secondary minus primary (min; zero point arbitrary): observed, model')
    for sec_, g in e.groupby('sector'):
        if (g.kind == 'pri').any() and (g.kind == 'sec').any():
            o = g[g.kind == 'sec'].oc_min.median() - g[g.kind == 'pri'].oc_min.median()
            m = g[g.kind == 'sec'].model_oc.median() - g[g.kind == 'pri'].model_oc.median()
            print(f'  s{sec_:3d} BTJD {g.btjd.mean():7.1f}: {o:+7.2f} {m:+7.2f}')
    # forecast through 2027
    T, lab = simulate(pf, tend=4800)
    Tp_ = T[lab == 1]; cyc = np.round((Tp_ - Tp_[0]) / 9.00662)
    A = np.vstack([np.ones_like(cyc), cyc]).T; w_ = Tp_ < T1; cc, *_ = np.linalg.lstsq(A[w_], Tp_[w_], rcond=None)
    print('\nforecast, primary O-C against the model\'s own 2019-2024 linear ephemeris (min):')
    for b in range(4000, 4801, 50):
        k = np.argmin(np.abs(Tp_ - b)); print(f'  BTJD {Tp_[k]:.1f}: {(Tp_[k] - A[k] @ cc) * 1440:+.1f}')
    print('best parameters:', ' '.join(f'{v:.8g}' for v in pf))
