"""Out-of-eclipse periodogram per sector, with eclipses masked, and fold correlation between sectors.
python3 -I ooe.py batch tic P T0 mask_halfwidth_phase fmin fmax [sec_phase]"""
import sys, math
import numpy as np
sys.path.insert(0, '/home/user/work/agent_scripts/b13')
import tool
batch, tic = sys.argv[1], sys.argv[2]
P, T0, mw, fmin, fmax = [float(v) for v in sys.argv[3:8]]
sp = float(sys.argv[8]) if len(sys.argv) > 8 else None
t, f, s, g = tool.load(batch, tic)
seg = s * 100 + g
ph = (t - T0) / P
msk = np.abs(tool.wrap(ph)) < mw
if sp is not None:
    msk |= np.abs(tool.wrap(ph - sp)) < mw
y = np.empty_like(f)
for sid in np.unique(seg):
    i = seg == sid
    y[i] = (f[i] / np.nanmedian(f[i][~msk[i]]) - 1) * 1e3
    # remove a per-segment line
    j = i & ~msk
    c = np.polyfit(t[j] - t[j].mean(), y[j], 1)
    y[i] -= np.polyval(c, t[i] - t[j].mean())
fr = np.linspace(fmin, fmax, 3000)
folds = {}
for sec in [int(v) for v in sorted(set(s))]:
    m = (s == sec) & ~msk
    tt, yy = t[m], y[m] - y[m].mean()
    amp = np.array([math.hypot(2 * (yy * np.cos(2 * np.pi * v * tt)).mean(), 2 * (yy * np.sin(2 * np.pi * v * tt)).mean()) for v in fr])
    o = np.argsort(amp)[::-1]; seen = []
    for i in o:
        if all(abs(fr[i] - v) > 0.08 for v in seen):
            seen.append(fr[i])
        if len(seen) >= 6:
            break
    print(f's{sec} n={m.sum()} top peaks: ' + '; '.join(f'f={v:.4f} (x P = {v*P:.3f}) amp {amp[np.argmin(abs(fr-v))]:.2f}' for v in seen))
    b, c = tool.fold_bins(ph[m] % 1, yy, 0, 1, 100)
    folds[sec] = b
ks = sorted(folds)
for i in range(len(ks)):
    for j in range(i + 1, len(ks)):
        a, b = folds[ks[i]], folds[ks[j]]
        ok = np.isfinite(a) & np.isfinite(b)
        print(f'fold correlation s{ks[i]} vs s{ks[j]}: r={np.corrcoef(a[ok], b[ok])[0,1]:.3f} over {ok.sum()} bins; rms {np.std(a[ok]):.2f} / {np.std(b[ok]):.2f} ppt')
