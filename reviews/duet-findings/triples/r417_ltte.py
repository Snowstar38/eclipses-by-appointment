"""R417 (TIC 131731452): joint fit of both eclipses' times, 2019-2026, with apsidal motion and a light-travel orbit.
Times are r417-times.csv (from r417_timing.py). Model for eclipse k (s_A = +1, s_B = -1):
    t = T0_k + P n + s_k D(t) + L(t)
D is the apsidal displacement (linear in time, or quadratic as a test); L is the light-travel delay of the pair in a
circular orbit round a third body, L = A sin(2 pi (t - t0) / P_out) (common to both eclipses, so it cannot be
confused with apsidal motion, which moves A and B in opposite directions). The outer period is scanned on a grid.
Run from the repository root:  python3 reviews/duet-findings/triples/r417_ltte.py
"""
import numpy as np, csv

F = 'reviews/duet-findings/triples/r417-times.csv'


def load():
    R = list(csv.DictReader(open(F)))
    k = np.array([1 if r['eclipse'] == 'A' else -1 for r in R]); n = np.array([float(r['cycle']) for r in R])
    t = np.array([float(r['btjd']) for r in R]); e = np.array([float(r['err_min']) for r in R]) / 1440
    s = np.array([int(r['sector']) for r in R])
    return k, n, t, e, s


def design(k, n, t, quad=False, Pout=None, ecc=None):
    tm = (t - 3000) / 365.25
    cols = [(k == 1).astype(float), (k == -1).astype(float), n, k * tm]
    if quad: cols.append(k * tm**2)
    if Pout:
        ph = 2 * np.pi * (t - 3000) / Pout
        cols += [np.sin(ph), np.cos(ph)]
    return np.vstack(cols).T


def solve(X, t, e):
    W = 1 / e**2
    C = np.linalg.inv(X.T @ (X * W[:, None])); c = C @ (X.T @ (W * t)); r = t - X @ c
    return c, C, r, float(np.sum(W * r * r))


if __name__ == '__main__':
    k, n, t, e, s = load()
    N = len(t)
    c0, C0, r0, x0 = solve(design(k, n, t), t, e)
    print(f'{N} times ({(k==1).sum()} A, {(k==-1).sum()} B)')
    print(f'M0 common period + linear apsidal drift: chi2 {x0:.1f} for {N-4};  dD/dt = {c0[3]*1440:+.3f} +- {np.sqrt(C0[3,3])*1440:.3f} min/yr')
    cq, Cq, rq, xq = solve(design(k, n, t, quad=True), t, e)
    print(f'M1 + quadratic apsidal term: chi2 {xq:.1f} for {N-5};  curvature {cq[4]*1440:+.3f} +- {np.sqrt(Cq[4,4])*1440:.3f} min/yr^2')
    grid = np.exp(np.linspace(np.log(150), np.log(4000), 4000))
    chis = np.array([solve(design(k, n, t, Pout=p), t, e)[3] for p in grid])
    i = np.argmin(chis); Pb = grid[i]
    cb, Cb, rb, xb = solve(design(k, n, t, Pout=Pb), t, e)
    A = np.hypot(cb[4], cb[5]); eA = np.sqrt((cb[4]**2 * Cb[4,4] + cb[5]**2 * Cb[5,5]) / A**2)
    print(f'M2 linear apsidal + light-travel orbit: best P_out {Pb:.0f} d, chi2 {xb:.1f} for {N-7};  semi-amplitude {A*1440:.2f} +- {eA*1440:.2f} min')
    print('   local chi2 minima (P_out, chi2):')
    loc = [j for j in range(1, len(grid)-1) if chis[j] < chis[j-1] and chis[j] < chis[j+1]]
    for j in sorted(loc, key=lambda j: chis[j])[:6]:
        cc = solve(design(k, n, t, Pout=grid[j]), t, e)[0]
        print(f'     {grid[j]:7.0f} d  chi2 {chis[j]:6.1f}  amplitude {np.hypot(cc[4],cc[5])*1440:5.2f} min')
    # look-elsewhere: the M0 residuals scatter sc = sqrt(chi2/dof) times their stated errors, so both the observed
    # chi2 drop and the trial drops are measured with errors scaled by sc. Trials: M0 model plus Gaussian noise
    sc = np.sqrt(x0 / (N - 4)); es = e * sc; rng = np.random.default_rng(1)
    X0 = design(k, n, t); m0 = X0 @ c0; sub = grid[::10]; drops = []
    for _ in range(400):
        tt = m0 + rng.normal(0, es)
        drops.append(solve(X0, tt, es)[3] - min(solve(design(k, n, tt, Pout=p), tt, es)[3] for p in sub))
    drops = np.array(drops); obs = (x0 - xb) / sc**2
    print(f'   errors scaled by {sc:.2f}: chi2 drop {obs:.1f}; noise trials give {np.median(drops):.1f} median, '
          f'{np.percentile(drops,95):.1f} at 95%; false-alarm fraction {(drops >= obs).mean():.2f}')
    print(f'   M1 curvature with scaled errors: {cq[4]/np.sqrt(Cq[4,4])/sc:.1f} sigma')
    # 95% upper limit on the light-travel semi-amplitude vs outer period (scaled errors)
    print('\n95% upper limit on the light-travel semi-amplitude (errors scaled), and the smallest semi-amplitude a third body')
    print('able to tilt the pair at 0.153 deg/yr can have at that period (mutual inclination 45 deg, which needs the least')
    print('mass; |sin i_out| >= sin(88 - 45) = 0.68 since the inner orbit is near edge-on):')
    Pin = 13.0336 / 365.25; M12 = 1.87; didt = np.radians(0.153)
    def limit(Po):
        cc, CC, _, _ = solve(design(k, n, t, Pout=Po), t, es)
        return np.hypot(cc[4], cc[5]) + 1.96 * np.sqrt(np.max(np.linalg.eigvalsh(CC[4:6, 4:6])))
    def amin(Po):
        q = (Po / 365.25)**2 * didt / (0.75 * np.pi * Pin)
        if q >= 1: return q, np.inf, np.inf
        m3 = q * M12 / (1 - q); aout = ((M12 + m3) * (Po / 365.25)**2)**(1/3)
        return q, m3, aout * q * 499 / 60 * 0.68
    fine = np.arange(150, 1801, 2.0)
    ok = np.array([amin(p)[2] <= limit(p) * 1440 for p in fine])
    print(f'   allowed outer periods on a 2-d grid, 150-1800 d: {fine[ok].min():.0f}-{fine[ok].max():.0f} d '
          f'({ok.sum()} of {len(fine)} grid points); every period above {fine[ok].max():.0f} d is excluded')
    for Po in (150, 200, 300, 400, 600, 800, 1000, 1200, 1500):
        lim = limit(Po)
        q, m3, am = amin(Po)
        print(f'   P_out {Po:5d} d: limit {lim*1440:5.2f} min; m3 >= {m3:.3f} Msun, predicted >= {am:5.2f} min'
              f'{"  EXCLUDED" if am > lim*1440 else ""}')
    print('\nResiduals of M2 (min):')
    for kk, nn, tt, ee, ss, rr, r00 in zip(k, n, t, e, s, rb, r0):
        print(f'   {"A" if kk==1 else "B"} s{ss:3d} cycle {int(nn):4d}  M0 {r00*1440:+6.2f}  M2 {rr*1440:+6.2f} +- {ee*1440:.2f}')
    # A minus B, sector by sector: the apsidal part alone
    print('\nSector means of O-C about M0 (min), A and B separately: common shifts are light-travel, opposite ones apsidal')
    for ss in np.unique(s):
        a = (s == ss) & (k == 1); b = (s == ss) & (k == -1)
        fa = f'{np.average(r0[a], weights=1/e[a]**2)*1440:+6.2f}' if a.any() else '   ---'
        fb = f'{np.average(r0[b], weights=1/e[b]**2)*1440:+6.2f}' if b.any() else '   ---'
        print(f'   s{ss:3d}  A {fa}  B {fb}')
