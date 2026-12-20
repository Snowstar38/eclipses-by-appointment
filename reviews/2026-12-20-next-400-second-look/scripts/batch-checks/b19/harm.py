"""Amplitude and phase of each orbital harmonic N, per sector, away from periastron.
  harm.py TIC BATCH P T0 exclude_halfwidth_phase Nmax"""
import sys
sys.path.insert(0, '/home/user/work/agent_scripts/b19')
import numpy as np
from lib import *
tic, batch = sys.argv[1], sys.argv[2]
P, T0, excl, Nmax = float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]), int(sys.argv[6])
t, f, s, g = load(tic, batch)
seg = s * 100 + g
y = f.copy()
for sid in np.unique(seg):
    m = seg == sid
    # remove a slow cubic per segment
    c = np.polyfit(t[m] - t[m].mean(), f[m], 3)
    y[m] = f[m] / np.polyval(c, t[m] - t[m].mean()) - 1
ph = (t - T0) / P
keep = np.abs(wrap(ph)) > excl
res = {}
for sec in np.unique(s):
    m = keep & (s == sec)
    cols = [np.ones(m.sum())]
    for N in range(1, Nmax + 1):
        cols += [np.cos(2 * np.pi * N * ph[m]), np.sin(2 * np.pi * N * ph[m])]
    A = np.vstack(cols).T
    cf, *_ = np.linalg.lstsq(A, y[m], rcond=None)
    r = y[m] - A @ cf
    cov = np.linalg.inv(A.T @ A) * r.var()
    res[sec] = (cf, np.sqrt(np.diag(cov)), r.std())
print('N  ' + '  '.join('s%d amp_ppt(err) phase_cyc' % sec for sec in res))
for N in range(1, Nmax + 1):
    out = []
    for sec, (cf, e, rs) in res.items():
        a, b = cf[2 * N - 1], cf[2 * N]
        amp = np.hypot(a, b) * 1e3; ea = np.hypot(e[2 * N - 1], e[2 * N]) / np.sqrt(2) * 1e3
        out.append('%.3f(%.3f) %+.3f' % (amp, ea, np.arctan2(b, a) / (2 * np.pi)))
    print('%2d  ' % N + '   '.join(out))
# also: periodogram of the non-harmonic search around the strongest: scan frequency near N/P
for sec, (cf, e, rs) in res.items():
    print('s%d residual rms %.3f ppt' % (sec, rs * 1e3))
