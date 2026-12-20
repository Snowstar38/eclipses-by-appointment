import sys, numpy as np
sys.path.insert(0, '/home/user/work/agent_scripts/b15')
import lc
tic = sys.argv[1]; P = float(sys.argv[2]); T0 = float(sys.argv[3]); wd = float(sys.argv[4]); Ns = [int(v) for v in sys.argv[5].split(',')] if len(sys.argv) > 5 and sys.argv[5] else []
nb = int(sys.argv[6]) if len(sys.argv) > 6 else 100
t, f, s, g = lc.load(tic)
seg = s * 100 + g
y = f / lc.runmed(t, f, seg, wd) - 1
sig = lc.mad(y); ok = np.abs(y) < 8 * sig
t, y, s = t[ok], y[ok], s[ok]
ph = ((t - T0) / P)
cols = [np.ones_like(t)]
for N in Ns:
    cols += [np.cos(2 * np.pi * N * ph), np.sin(2 * np.pi * N * ph)]
M = np.vstack(cols).T
cf = np.linalg.lstsq(M, y, rcond=None)[0]
for i, N in enumerate(Ns):
    print(f'N={N}: amp {np.hypot(cf[1+2*i], cf[2+2*i])*1e3:.2f} ppt, phase {np.degrees(np.arctan2(cf[2+2*i], cf[1+2*i])):.0f} deg')
yr = y - M @ cf
print('scatter before/after ppt', lc.mad(y) * 1e3, lc.mad(yr) * 1e3)
b, c = lc.binned(ph % 1, yr, 0, 1, nb)
print('fold after removing harmonics, %d bins from phase 0 (ppt):' % nb)
print(lc.fmt(b * 1e3, 2))
for sec in sorted(set(s)):
    m = s == sec
    b, c = lc.binned(ph[m] % 1, yr[m], 0, 1, nb // 2)
    print(f's{sec}:', lc.fmt(b * 1e3, 1))
