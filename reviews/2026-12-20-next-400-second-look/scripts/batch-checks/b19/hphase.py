"""Amplitude/phase of chosen orbital harmonics one at a time, per sector.
  hphase.py TIC BATCH P T0 excl N1,N2,..."""
import sys
sys.path.insert(0, '/home/user/work/agent_scripts/b19')
import numpy as np
from lib import *
tic, batch = sys.argv[1], sys.argv[2]
P, T0, excl = [float(v) for v in sys.argv[3:6]]
Ns = [int(v) for v in sys.argv[6].split(',')]
t, f, s, g = load(tic, batch)
seg = s * 100 + g
y = f.copy(); ph = (t - T0) / P; keep = np.abs(wrap(ph)) > excl
for sid in np.unique(seg):
    m = seg == sid; mk = m & keep
    c = np.polyfit(t[mk] - t[m].mean(), f[mk], 3)
    y[m] = f[m] / np.polyval(c, t[m] - t[m].mean()) - 1
for sec in np.unique(s):
    m = keep & (s == sec)
    for N in Ns:
        A = np.vstack([np.cos(2 * np.pi * N * ph[m]), np.sin(2 * np.pi * N * ph[m]), np.ones(m.sum())]).T
        cf, *_ = np.linalg.lstsq(A, y[m], rcond=None)
        r = y[m] - A @ cf
        e = np.sqrt(np.diag(np.linalg.inv(A.T @ A)) * r.var())
        amp = np.hypot(cf[0], cf[1])
        print('s%d N=%d amp %.3f +- %.3f ppt, phase of maximum %.3f +- %.3f cycles of the harmonic' % (sec, N, amp * 1e3, e[0] * 1e3, (np.arctan2(cf[1], cf[0]) / (2 * np.pi)) % 1, e[0] / amp / (2 * np.pi)))
