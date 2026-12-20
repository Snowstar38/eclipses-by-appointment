"""per-sector detrended primary folds. usage: evfold.py tic P T0 T14h wd [halfwin_in_T14=2] [nb=16]"""
import sys, numpy as np
sys.path.insert(0, '/home/user/work/agent_scripts/b15')
import lc
tic = sys.argv[1]; P = float(sys.argv[2]); T0 = float(sys.argv[3]); T14 = float(sys.argv[4]) / 24; wd = float(sys.argv[5])
hw = float(sys.argv[6]) if len(sys.argv) > 6 else 2.0; nb = int(sys.argv[7]) if len(sys.argv) > 7 else 16
t, f, s, g = lc.load(tic)
seg = s * 100 + g
ph = lc.wrap((t - T0) / P)
mask = np.abs(ph) * P < 0.75 * T14
y = f / lc.runmed(t, f, seg, wd, mask) - 1
sig = lc.mad(y[~mask])
print('scatter ppt', round(sig * 1e3, 2))
x = ph * P
cen = (np.arange(nb) + 0.5) / nb * 2 * hw * T14 - hw * T14
print('hours:', ' '.join(f'{c*24:+.1f}' for c in cen))
for sec in sorted(set(s)):
    m = s == sec
    b, c = lc.binned(x[m], y[m], -hw * T14, hw * T14, nb)
    inn = m & (np.abs(x) < 0.3 * T14); out = m & (np.abs(x) > 0.75 * T14) & (np.abs(x) < 3 * T14)
    d = (np.mean(y[out]) - np.mean(y[inn])) if inn.sum() > 2 and out.sum() > 2 else np.nan
    e = sig * np.sqrt(1 / max(inn.sum(), 1) + 1 / max(out.sum(), 1))
    print(f's{sec}: ' + lc.fmt(b * 1e3) + f' | depth {d*1e3:.2f}+-{e*1e3:.2f} ppt (n_in {inn.sum()}), sector scatter {lc.mad(y[m & ~mask])*1e3:.2f}')
b, c = lc.binned(x, y, -hw * T14, hw * T14, nb)
print('all: ' + lc.fmt(b * 1e3))
