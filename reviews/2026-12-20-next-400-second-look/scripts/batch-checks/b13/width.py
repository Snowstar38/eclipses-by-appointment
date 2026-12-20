"""Half-depth width and depth of dips at given phases. python3 -I width.py batch tic P T0 halfwin_h phase1 [phase2 ...]"""
import sys, math
import numpy as np
sys.path.insert(0, '/home/user/work/agent_scripts/b13')
import tool
batch, tic = sys.argv[1], sys.argv[2]; P, T0, hw = float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]) / 24
phs = [float(v) for v in sys.argv[6:]]
t, f, s, g = tool.load(batch, tic)
seg = s * 100 + g
ph = tool.wrap((t - T0) / P)
msk = np.zeros(len(t), bool)
for p in phs:
    msk |= np.abs(tool.wrap(ph - p)) * P < hw * 0.6
y = (f / tool.runmed(t, f, seg, 2.5, msk) - 1) * 1e3
for p in phs:
    for grp in [[int(v)] for v in sorted(set(s))] + [[int(v) for v in sorted(set(s))]]:
        m = np.isin(s, grp)
        x = tool.wrap(ph[m] - p) * P * 24
        k = np.abs(x) < hw * 24
        if k.sum() < 20:
            continue
        nb = int(2 * hw * 24 / 0.25)
        b, c = tool.fold_bins(x[k], y[m][k], -hw * 24, hw * 24, nb)
        cen = -hw * 24 + (np.arange(nb) + 0.5) * 0.25
        ok = np.isfinite(b)
        if ok.sum() < nb * 0.6:
            continue
        bb = np.interp(cen, cen[ok], b[ok])
        d = -np.min(bb); half = -d / 2
        i0 = np.argmin(bb)
        # crossings
        l = i0
        while l > 0 and bb[l] < half: l -= 1
        r = i0
        while r < nb - 1 and bb[r] < half: r += 1
        xl = np.interp(half, [bb[l], bb[l + 1]][::-1] if bb[l] < bb[l+1] else [bb[l+1], bb[l]], [cen[l], cen[l + 1]][::-1] if bb[l] < bb[l+1] else [cen[l+1], cen[l]]) if l < nb - 1 else cen[l]
        xr = np.interp(half, [bb[r - 1], bb[r]], [cen[r - 1], cen[r]]) if r > 0 else cen[r]
        lab = 'all' if len(grp) > 1 else f's{grp[0]}'
        print(f'{tic} phase {p:.4f} {lab:>4}: depth {d:7.2f} ppt, half-depth width {xr - xl:5.2f} h, mid of half-depth points {0.5*(xl+xr)*60:+6.1f} min, n={k.sum()}')
