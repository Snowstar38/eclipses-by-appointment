"""amplitude spectrum per sector with eclipses masked. usage: spec.py tic P T0 T14h secphase wd fmin fmax"""
import sys, numpy as np
sys.path.insert(0, '/home/user/work/agent_scripts/b15')
import lc
tic = sys.argv[1]; P = float(sys.argv[2]); T0 = float(sys.argv[3]); T14 = float(sys.argv[4]) / 24; sp = float(sys.argv[5]); wd = float(sys.argv[6])
fmin = float(sys.argv[7]); fmax = float(sys.argv[8])
t, f, s, g = lc.load(tic)
seg = s * 100 + g
ph = lc.wrap((t - T0) / P)
mask = (np.abs(ph) * P < 0.8 * T14) | ((np.abs(lc.wrap(ph - sp)) * P < 0.8 * T14) if sp >= 0 else False)
y = f / lc.runmed(t, f, seg, wd, mask) - 1
ok = ~mask & (np.abs(y) < 8 * lc.mad(y[~mask]))
fr = np.arange(fmin, fmax, 0.002)
def amp_spec(tt, yy):
    out = np.empty(len(fr))
    for i, v in enumerate(fr):
        a = 2 * np.pi * v * tt
        out[i] = 2 * np.hypot((yy * np.cos(a)).mean(), (yy * np.sin(a)).mean())
    return out
for sec in sorted(set(s)):
    m = ok & (s == sec)
    A = amp_spec(t[m] - t[m].mean(), y[m] - y[m].mean())
    idx = np.argsort(A)[::-1]; picked = []
    for i in idx:
        if all(abs(fr[i] - p) > 0.06 for p in picked):
            picked.append(fr[i])
        if len(picked) >= 5: break
    print(f's{sec} (n={m.sum()}, scatter {lc.mad(y[m])*1e3:.2f} ppt): ' + '; '.join(f'f={p:.3f} P={1/p:.4f}d amp={A[np.argmin(np.abs(fr-p))]*1e3:.2f}' for p in picked))
