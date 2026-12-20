"""Per-sector harmonic description of the orbital wave, phases measured from Gaia conjunction A. python3 -I wave.py batch tic [P]"""
import sys, math, json
import numpy as np
sys.path.insert(0, '/home/user/work/agent_scripts/b13')
import tool
batch, tic = sys.argv[1], sys.argv[2]
J = json.load(open(f'/home/user/work/out/json/{tic}.json'))
P = float(sys.argv[3]) if len(sys.argv) > 3 else J['P']
T0 = J['T0']
out, n, q, err = tool.conj_phase(tic, P, T0, n_mc=1500)
dA, sA = out['A']
# shift T0 so that phase 0 = conj A (propagated with P)
T0A = T0 - dA * P
t, f, s, g = tool.load(batch, tic)
seg = s * 100 + g
y = np.empty_like(f)
for sid in np.unique(seg):
    i = seg == sid
    y[i] = (f[i] / np.nanmedian(f[i]) - 1) * 1e3
ph = (t - T0A) / P
print(f'{tic} P={P:.6f} (Gaia {q[0]:.6f}+-{err[0]:.6f}); phase zero = Gaia conj A, uncertain by {sA:.3f} cycles (+ period propagation over {abs(n)} cycles: {abs(n)*err[0]/q[0]:.3f} if Gaia P were used)')
grid = np.linspace(0, 1, 1000, endpoint=False)
for grp in [[int(v)] for v in sorted(set(s))] + [[int(v) for v in sorted(set(s))]]:
    m = np.isin(s, grp) & (np.abs(y) < 8 * tool.mad(y) + 60)
    if m.sum() < 300:
        continue
    cols = [np.ones(m.sum())]
    for k in (1, 2, 3, 4):
        cols += [np.cos(2 * np.pi * k * ph[m]), np.sin(2 * np.pi * k * ph[m])]
    for sid in np.unique(seg[m]):
        i = seg[m] == sid
        tt = np.where(i, t[m] - t[m][i].mean(), 0.0)
        cols += [tt]
        if i.sum() > 600:
            cols += [tt ** 2 - np.where(i, (tt[i] ** 2).mean(), 0.0) * i]
    A = np.vstack(cols).T
    cf, *_ = np.linalg.lstsq(A, y[m], rcond=None)
    res = y[m] - A @ cf
    w = sum(cf[2 * k - 1] * np.cos(2 * np.pi * k * grid) + cf[2 * k] * np.sin(2 * np.pi * k * grid) for k in (1, 2, 3, 4))
    imin = np.argmin(w); imax = np.argmax(w)
    far = np.abs(tool.wrap(grid - grid[imin])) > 0.25
    i2 = np.where(far)[0][np.argmin(w[far])]
    a1 = math.hypot(cf[1], cf[2]); a2 = math.hypot(cf[3], cf[4])
    p1 = (math.atan2(-cf[2], -cf[1]) / (2 * np.pi)) % 1
    p2 = (math.atan2(-cf[4], -cf[3]) / (2 * np.pi) / 2) % 0.5
    lab = 'all' if len(grp) > 1 else f's{grp[0]}'
    print(f'  {lab:>4}: n={m.sum():5d} A1={a1:5.2f} min@{p1:.3f} | A2={a2:5.2f} min@{p2:.3f}(+0.5) | deepest min {w[imin]:6.1f}@{grid[imin]:.3f}, other min {w[i2]:6.1f}@{grid[i2]:.3f}, max {w[imax]:5.1f}@{grid[imax]:.3f}, resid {tool.mad(res):.2f}')
# residual fold after the all-sector 4-harmonic fit (last fit in the loop is 'all')
b, c = tool.fold_bins(ph[m] % 1, res, 0, 1, 100)
print('  residual fold (100 bins from conj A, ppt): ' + tool.fmt(b))
