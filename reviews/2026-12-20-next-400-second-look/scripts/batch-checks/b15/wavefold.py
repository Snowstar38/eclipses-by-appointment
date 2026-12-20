"""per-sector fold of lightly detrended flux at P, T0. usage: wavefold.py tic P T0 wd nb"""
import sys, numpy as np
sys.path.insert(0, '/home/user/work/agent_scripts/b15'); import lc
tic = sys.argv[1]; P = float(sys.argv[2]); T0 = float(sys.argv[3]); wd = float(sys.argv[4]); nb = int(sys.argv[5])
t, f, s, g = lc.load(tic); seg = s * 100 + g
y = f / lc.runmed(t, f, seg, wd) - 1 if wd > 0 else f - 1
ph = ((t - T0) / P) % 1
for sec in sorted(set(s)):
    m = s == sec
    b, c = lc.binned(ph[m], y[m], 0, 1, nb)
    # phase of minimum and first-harmonic phases
    a1 = 2 * np.pi * ph[m]
    M = np.vstack([np.ones(m.sum()), np.cos(a1), np.sin(a1), np.cos(2*a1), np.sin(2*a1)]).T
    cf = np.linalg.lstsq(M, y[m], rcond=None)[0] * 1e3
    print(f's{sec}: ' + lc.fmt(b * 1e3, 0) + f' | A1={np.hypot(cf[1],cf[2]):.1f} ph1={np.degrees(np.arctan2(cf[2],cf[1])):.0f} A2={np.hypot(cf[3],cf[4]):.1f} ph2={np.degrees(np.arctan2(cf[4],cf[3])):.0f}')
