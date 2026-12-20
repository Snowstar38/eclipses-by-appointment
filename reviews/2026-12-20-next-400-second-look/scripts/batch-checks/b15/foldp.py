"""fold detrended flux at arbitrary period. usage: foldp.py tic P T0 wd nb [bysector]"""
import sys, numpy as np
sys.path.insert(0, '/home/user/work/agent_scripts/b15')
import lc
tic = sys.argv[1]; P = float(sys.argv[2]); T0 = float(sys.argv[3]); wd = float(sys.argv[4]); nb = int(sys.argv[5])
t, f, s, g = lc.load(tic)
seg = s * 100 + g
y = f / lc.runmed(t, f, seg, wd) - 1 if wd > 0 else f - 1
sig = lc.mad(y); ok = np.abs(y) < 8 * sig
ph = ((t - T0) / P) % 1
b, c = lc.binned(ph[ok], y[ok], 0, 1, nb)
print('scatter', round(sig * 1e3, 2), 'all:', lc.fmt(b * 1e3, 2))
if len(sys.argv) > 6:
    for sec in sorted(set(s)):
        m = ok & (s == sec)
        b, c = lc.binned(ph[m], y[m], 0, 1, nb)
        print(f's{sec}:', lc.fmt(b * 1e3, 1))
