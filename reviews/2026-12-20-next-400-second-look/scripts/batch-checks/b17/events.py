import sys; sys.path.insert(0, '/home/user/work/agent_scripts/b17')
from lc import *
# usage: events.py tic P T0 T14_h fin [win_in_T14=2.0] [order=2] [phase_offset=0]
tic = sys.argv[1]; P = float(sys.argv[2]); T0 = float(sys.argv[3]); T14 = float(sys.argv[4]) / 24; fin = float(sys.argv[5])
winf = float(sys.argv[6]) if len(sys.argv) > 6 else 2.0
order = int(sys.argv[7]) if len(sys.argv) > 7 else 2
poff = float(sys.argv[8]) if len(sys.argv) > 8 else 0.0
quiet = len(sys.argv) > 9


def trap(x, T14, fin):
    half = T14 / 2; flat = half * fin
    a = np.abs(x); out = np.zeros_like(a)
    out[a <= flat] = 1.0
    r = (a > flat) & (a < half)
    out[r] = (half - a[r]) / max(half - flat, 1e-9)
    return out


t, f, s, g = load(tic)
seg = s * 100 + g
y = f / np.nanmedian(f) - 1
T0 = T0 + poff * P
n0 = int(np.floor((t.min() - T0) / P)) - 1; n1 = int(np.ceil((t.max() - T0) / P)) + 1
win = winf * T14
dmax = max(0.5 * T14, 60 / 1440)
grid = np.arange(-dmax, dmax + 1e-9, 1 / 1440)
rows = []
for n in range(n0, n1 + 1):
    tn = T0 + n * P
    m = np.abs(t - tn) < win
    if m.sum() < 10:
        continue
    # keep one segment
    sg = np.bincount(seg[m] - seg[m].min()).argmax() + seg[m].min()
    m &= seg == sg
    x = t[m] - tn; yy = y[m]
    inn = np.abs(x) < T14 / 2
    cad = 10 / 1440 if np.median(np.diff(t)) < 0.01 else np.median(np.diff(t))
    cov = inn.sum() * np.median(np.diff(x)) / T14
    lo = (x < -T14 / 2).sum(); hi = (x > T14 / 2).sum()
    if cov < 0.5 or lo < 4 or hi < 4:
        continue
    chis = []; amps = []
    cols = [x ** k for k in range(order + 1)]
    for dt in grid:
        M = np.vstack(cols + [-trap(x - dt, T14, fin)]).T
        cf, *_ = np.linalg.lstsq(M, yy, rcond=None)
        chis.append(((yy - M @ cf) ** 2).sum()); amps.append(cf[-1])
    chis = np.array(chis); j = int(np.argmin(chis))
    dof = max(len(x) - order - 3, 1); s2 = chis[j] / dof
    edge = j == 0 or j == len(grid) - 1
    if not edge:
        a, b, c = chis[j - 1], chis[j], chis[j + 1]
        curv = (a - 2 * b + c) / (grid[1] - grid[0]) ** 2
        dt = grid[j] - 0.5 * (c - a) / (a - 2 * b + c) * (grid[1] - grid[0])
        et = math.sqrt(2 * s2 / curv) if curv > 0 else np.nan
    else:
        dt = grid[j]; et = np.nan
    M = np.vstack(cols + [-trap(x - dt, T14, fin)]).T
    cov_m = np.linalg.pinv(M.T @ M) * s2
    rows.append((n, int(s[m][0]), tn + dt, dt * 1440, et * 1440 if np.isfinite(et) else np.nan, amps[j] * 1e3, math.sqrt(cov_m[-1, -1]) * 1e3, cov, edge))
if not quiet:
    print(tic, 'P', P, 'T0', T0, 'T14 h', T14 * 24, 'fin', fin)
    print('  n   sec  tc         O-C(min) err   depth(ppt) err  cov edge')
    for r in rows:
        print(f'{r[0]:5d} s{r[1]:<3d} {r[2]:.4f} {r[3]:+7.1f} {r[4]:5.1f} {r[5]:7.2f} {r[6]:5.2f} {r[7]:.2f} {"E" if r[8] else ""}')
# summary by sector
good = [r for r in rows if not r[8] and np.isfinite(r[4]) and r[5] / max(r[6], 1e-9) > 4]
print('good', len(good), 'of', len(rows))
if len(good) >= 2:
    n = np.array([r[0] for r in good], float); tc = np.array([r[2] for r in good]); et = np.hypot(np.array([r[4] for r in good]) / 1440, 20 / 86400)
    w = 1 / et ** 2; piv = (w * n).sum() / w.sum()
    A = np.vstack([np.ones_like(n), n - piv]).T
    cov = np.linalg.inv(A.T @ (A * w[:, None])); cf = cov @ (A.T @ (w * tc)); res = tc - A @ cf
    chi2 = (w * res ** 2).sum()
    print(f'line P={cf[1]:.7f}+-{math.sqrt(cov[1,1]):.7f} T0={cf[0]-cf[1]*piv:.5f} Tpiv={cf[0]:.5f}+-{math.sqrt(cov[0,0]):.5f} at n={piv:.1f} chi2 {chi2:.1f}/{len(good)-2} rms {np.sqrt(np.mean(res**2))*1440:.2f} min')
    for sec in sorted({r[1] for r in good}):
        k = np.array([r[1] == sec for r in good])
        ww = w[k]
        d = np.array([r[5] for r in good])[k]; ed = np.array([r[6] for r in good])[k]
        print(f'  s{sec}: n={k.sum()} O-C {np.sum(ww*res[k])/ww.sum()*1440:+.2f}+-{1/math.sqrt(ww.sum())*1440:.2f} min; depth {np.sum(d/ed**2)/np.sum(1/ed**2):.2f}+-{1/math.sqrt(np.sum(1/ed**2)):.2f} ppt (scatter {np.std(d):.2f})')
