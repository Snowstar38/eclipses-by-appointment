"""TIC 316045876: do ASAS-SN's eclipse times (Earthshine) see the three-body model's outer-orbit swing?

Earthshine's ASAS-SN Sky Patrol V and g light (2014-2026, 5,112 points) gives one eclipse-time shift per sixth of the
outer orbit (phase zero at DR4's SB1 periastron, BTJD 850.243, P 198.88993 d), with an offset and a period correction
free and errors from injection at false epochs: tic316045876-asassn-bins.csv. This script builds the same three-body
model as tic316045876_nbody.py and tic316045876_gaia_epochs.py (pair = the companion on Gaia DR4's 198.89-d orbit,
0.65/0.35 split, circular 5.854-d inner orbit at i 92.13 deg, node +0.25 deg; outer i 93.0 deg; light time from the
pair's own line-of-sight position) with a fixed-step RK4 integrator in numpy (P0/300 steps), over RV-star mass
1.2/1.4/1.6, outer e 0.15/0.17/0.197, omega 277.8/297.8 and periastron BTJD 2058-2089.5; fits each model to the 26 TESS
times (line plus model), carries its primaries over 2014.2-2026.9, removes a line, averages them in the same six
outer-phase bins and fits a scale s (with an offset) to the ASAS-SN bins. Its best periastrons match the REBOUND grid's
(e 0.17: 2077.5; e 0.197: 2070). Needs numpy, pandas. Run from the repository root (about 7 min on 4 cores);
prints to triples/tic316045876-asassn-bins-output.txt."""
import itertools, multiprocessing as mp
import numpy as np, pandas as pd
G = 2.9591220828559115e-4; C_AU_D = 173.144632674; D2R = np.pi / 180


def kep2cart(mu, a, e, inc, Om, om, f):
    r = a * (1 - e ** 2) / (1 + e * np.cos(f)); u = om + f
    cO, sO, ci, si = np.cos(Om), np.sin(Om), np.cos(inc), np.sin(inc)
    x = r * (cO * np.cos(u) - sO * np.sin(u) * ci); y = r * (sO * np.cos(u) + cO * np.sin(u) * ci); z = r * np.sin(u) * si
    p = a * (1 - e ** 2); h = np.sqrt(mu / p)
    vx = -h * (cO * (np.sin(u) + e * np.sin(om)) + sO * (np.cos(u) + e * np.cos(om)) * ci)
    vy = -h * (sO * (np.sin(u) + e * np.sin(om)) - cO * (np.cos(u) + e * np.cos(om)) * ci)
    vz = h * (np.cos(u) + e * np.cos(om)) * si
    return np.stack([x, y, z], -1), np.stack([vx, vy, vz], -1)


def true_anom(M, e):
    E = M.copy()
    for _ in range(60):
        E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    return 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))


def setup(mS, mC, Tp, e, om, iin, Oin, iout, Oout, P0, Pout, t0=1750.0):
    """Arrays of models (all same length). Returns masses (N,3), pos (N,3,3), vel (N,3,3)."""
    mS, mC, Tp, e, om, iin, Oin, iout = [np.atleast_1d(np.asarray(v, float)) for v in (mS, mC, Tp, e, om, iin, Oin, iout)]
    N = max(len(v) for v in (mS, mC, Tp, e, om, iin, Oin, iout))
    b_ = lambda v: np.broadcast_to(v, (N,)).astype(float)
    mS, mC, Tp, e, om, iin, Oin, iout = map(b_, (mS, mC, Tp, e, om, iin, Oin, iout))
    ma, mb = .65 * mC, .35 * mC
    mu1 = G * (ma + mb); a1 = (mu1 * (P0 / 2 / np.pi) ** 2) ** (1 / 3)
    r1, v1 = kep2cart(mu1, a1, 0 * a1, iin * D2R, Oin * D2R, 0 * a1, -Oin * D2R)     # l = 0, omega = 0 -> f = -Omega
    mu2 = G * (ma + mb + mS); a2 = (mu2 * (Pout / 2 / np.pi) ** 2) ** (1 / 3)
    f2 = true_anom(2 * np.pi / Pout * (t0 - Tp), e)
    r2, v2 = kep2cart(mu2, a2, e, iout * D2R, np.full(N, Oout * D2R), om * D2R, f2)
    m = np.stack([ma, mb, mS], -1)
    pa = np.zeros((N, 3)); pb = r1.copy(); va = np.zeros((N, 3)); vb = v1.copy()
    com = (ma[:, None] * pa + mb[:, None] * pb) / (ma + mb)[:, None]; vcom = (ma[:, None] * va + mb[:, None] * vb) / (ma + mb)[:, None]
    ps = com + r2; vs = vcom + v2
    pos = np.stack([pa, pb, ps], 1); vel = np.stack([va, vb, vs], 1)
    M = m.sum(1)[:, None]
    pos -= (m[:, :, None] * pos).sum(1, keepdims=True) / M[:, :, None]
    vel -= (m[:, :, None] * vel).sum(1, keepdims=True) / M[:, :, None]
    return m, pos, vel


def acc(m, pos):
    a = np.zeros_like(pos)
    for i, j in ((0, 1), (0, 2), (1, 2)):
        d = pos[:, j] - pos[:, i]; r3 = (d ** 2).sum(-1) ** 1.5
        a[:, i] += G * m[:, j, None] * d / r3[:, None]; a[:, j] -= G * m[:, i, None] * d / r3[:, None]
    return a


def run(m, pos, vel, t0, t1, dt):
    """RK4 from t0 to t1 (either direction). Returns lists (per model) of primary and secondary eclipse times."""
    N = len(m); h = dt if t1 > t0 else -dt; nstep = int(np.ceil(abs(t1 - t0) / dt))
    def fz(p, v):
        d = p[:, 1] - p[:, 0]; w = v[:, 1] - v[:, 0]
        return d[:, 0] * w[:, 0] + d[:, 1] * w[:, 1]
    hist_t, hist_f, hist_z = [], [], []
    out = [[] for _ in range(N)]; sec = [[] for _ in range(N)]
    t = t0; fs = fz(pos, vel)
    H = [(t, fs.copy(), pos.copy())]
    for k in range(nstep):
        k1v = acc(m, pos); k1x = vel
        k2v = acc(m, pos + .5 * h * k1x); k2x = vel + .5 * h * k1v
        k3v = acc(m, pos + .5 * h * k2x); k3x = vel + .5 * h * k2v
        k4v = acc(m, pos + h * k3x); k4x = vel + h * k3v
        pos = pos + h / 6 * (k1x + 2 * k2x + 2 * k3x + k4x); vel = vel + h / 6 * (k1v + 2 * k2v + 2 * k3v + k4v)
        t = t0 + (k + 1) * h; f1 = fz(pos, vel)
        H.append((t, f1.copy(), pos.copy())); H = H[-4:]
        # sign change in time order: f goes - to + as time increases
        cross = (fs < 0) & (f1 >= 0) if h > 0 else (f1 < 0) & (fs >= 0)
        if cross.any() and len(H) == 4:
            ts = np.array([x[0] for x in H]); F = np.stack([x[1] for x in H], 1)
            for i in np.where(cross)[0]:
                c = np.polyfit(ts - ts[-1], F[i], 3); rr = np.roots(c)
                rr = rr[np.isreal(rr)].real; lo, hi = sorted([0.0, -h])
                rr = rr[(rr >= lo - 1e-9) & (rr <= hi + 1e-9)]
                if len(rr) == 0:
                    continue
                tc = ts[-1] + rr[0]
                # positions at tc by linear interpolation between the bracketing steps
                w = (tc - H[-2][0]) / (H[-1][0] - H[-2][0]); P_ = (1 - w) * H[-2][2][i] + w * H[-1][2][i]
                za = (m[i, 0] * P_[0, 2] + m[i, 1] * P_[1, 2]) / (m[i, 0] + m[i, 1])
                (out if P_[1, 2] < P_[0, 2] else sec)[i].append(tc + za / C_AU_D)
        fs = f1
    return [np.sort(np.array(o)) for o in out], [np.sort(np.array(o)) for o in sec]


OUT = 'reviews/duet-findings/triples/'
POUT, K1, IOUT, OOUT = 198.89, 27.8, 92.0, 68.0
P0, T0, G2 = 5.8543349, 3.52074, 0.4975
TPDR4, PO = -86.632 + 936.875, 198.88993
T1, T2 = -300., 4390.


def mcomp(mS, e):
    fm = 1.0361e-7 * POUT * K1 ** 3 * (1 - e ** 2) ** 1.5; lo, hi = .1, 10.
    for _ in range(80):
        mid = .5 * (lo + hi); g = (mid * np.sin(np.radians(IOUT))) ** 3 / (mS + mid) ** 2 - fm
        lo, hi = (lo, mid) if g > 0 else (mid, hi)
    return .5 * (lo + hi)


def job(grid):
    mS, e, om, Tp = map(np.array, zip(*grid))
    mC = np.array([mcomp(a, b) for a, b in zip(mS, e)])
    m, p, v = setup(mS, mC, Tp, e, om, 92.13, OOUT + .25, 93.0, OOUT, P0, POUT)
    (fp, fs), (bp, bs) = run(m, p, v, 1750., T2 + 30, P0 / 300), run(m, p, v, 1750., T1 - 30, P0 / 300)
    return [(np.unique(np.r_[bp[k], fp[k]]), np.unique(np.r_[bs[k], fs[k]])) for k in range(len(grid))]


def bins(P_):
    s = (P_ > T1) & (P_ < T2); t = P_[s]; n = np.arange(len(t))
    assert np.all(np.abs(np.diff(t) - np.median(np.diff(t))) < 0.05)
    y = (t - np.polyval(np.polyfit(n, t, 1), n)) * 1440
    k = np.minimum((np.mod(t - TPDR4, PO) / PO * 6).astype(int), 5)
    b = np.array([y[k == j].mean() for j in range(6)]); return b - b.mean()


if __name__ == '__main__':
    ev = pd.read_csv(OUT + 'tic316045876-times.csv')
    tobs = ev.btjd.values; err = ev.err_min.values; cyc = ev.cycle.values.astype(float); pri = (ev.kind == 'pri').values
    ocobs = (tobs - (T0 + (cyc + np.where(pri, 0, G2)) * P0)) * 1440
    A = pd.read_csv(OUT + 'tic316045876-asassn-bins.csv'); obs, eb = A.oc_min.values, A.err_min.values; w = 1 / eb ** 2
    bo = obs - np.sum(w * obs) / w.sum()
    grid = list(itertools.product([1.2, 1.4, 1.6], [0.15, 0.17, 0.197], [277.8, 297.8], np.arange(2058., 2091., 1.5)))
    with mp.Pool(4) as pool:
        res = [r for part in pool.map(job, [grid[i::8] for i in range(8)]) for r in part]
    order = [g for i in range(8) for g in grid[i::8]]
    rows = []
    for (mS, e, om, Tp), (P_, S_) in zip(order, res):
        mo = []
        for arr in (P_, S_):
            sel = (arr > 1700) & (arr < 3500); n = np.arange(len(arr)); c = np.polyfit(n[sel], arr[sel], 1)
            mo.append((arr, (arr - np.polyval(c, n)) * 1440))
        mod = np.where(pri, np.interp(tobs, *mo[0]), np.interp(tobs, *mo[1]))
        X = np.vstack([np.ones_like(cyc), cyc]).T / err[:, None]
        x = np.linalg.lstsq(X, (ocobs - mod) / err, rcond=None)[0]; chi = np.sum(((ocobs - mod) / err - X @ x) ** 2)
        b = bins(P_); bm = b - np.sum(w * b) / w.sum()
        s = np.sum(w * bo * bm) / np.sum(w * bm ** 2); se = 1 / np.sqrt(np.sum(w * bm ** 2))
        rows.append(dict(mS=mS, e=e, om=om, Tp=Tp, chi2=chi, s=s, se=se, chi_s1=np.sum(w * (bo - bm) ** 2),
                         chi_flat=np.sum(w * bo ** 2), **{f'b{j}': b[j] for j in range(6)}))
    g = pd.DataFrame(rows); best = g.loc[g.chi2.idxmin()]; sc = best.chi2 / 23; g['dchi'] = (g.chi2 - best.chi2) / sc
    print(f'{len(g)} models fitted to the 26 TESS times: best chi2 {best.chi2:.1f} for 23 (errors scaled by {np.sqrt(sc):.2f} for dchi2)')
    print('ASAS-SN bins (min, weighted mean removed): ' + ' '.join(f'{x:+.1f}+-{e_:.1f}' for x, e_ in zip(bo, eb)))
    for e_, h in g.groupby('e'):
        r = h.loc[h.dchi.idxmin()]
        print(f'best at e {e_:.3f} (omega {r.om}, RV star {r.mS}, periastron {r.Tp}; dchi2 {r.dchi:.1f}): model bins '
              + ' '.join(f'{r[f"b{j}"]:+.1f}' for j in range(6))
              + f'; s = {r.s:+.2f} +- {r.se:.2f}; chi2 {r.chi_s1:.1f} at s = 1, {r.chi_flat:.1f} flat (5 dof)')
    ok = g[g.dchi < 4]; wt = np.exp(-.5 * ok.dchi)
    print(f'{len(ok)} models within dchi2 4: s {ok.s.min():+.2f} to {ok.s.max():+.2f} (weighted {np.sum(wt * ok.s) / wt.sum():+.2f}), '
          f'error {ok.se.min():.2f}-{ok.se.max():.2f}; expected dchi2 between s = 0 and s = 1: {(1 / ok.se ** 2).min():.1f}-{(1 / ok.se ** 2).max():.1f}')
