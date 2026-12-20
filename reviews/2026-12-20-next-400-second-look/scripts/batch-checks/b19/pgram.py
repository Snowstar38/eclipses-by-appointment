"""Sinusoid-fit periodogram per sector (or all), out of a masked phase range.
  pgram.py TIC BATCH P T0 exclude_halfwidth_phase fmin fmax [poly_order] [all]"""
import sys
sys.path.insert(0, '/home/user/work/agent_scripts/b19')
import numpy as np
from lib import *
tic, batch = sys.argv[1], sys.argv[2]
P, T0, excl, fmin, fmax = [float(v) for v in sys.argv[3:8]]
order = int(sys.argv[8]) if len(sys.argv) > 8 else 3
t, f, s, g = load(tic, batch)
seg = s * 100 + g
y = f.copy()
ph = (t - T0) / P
keep = np.abs(wrap(ph)) > excl
for sid in np.unique(seg):
    m = seg == sid
    mk = m & keep
    c = np.polyfit(t[mk] - t[m].mean(), f[mk], order)
    y[m] = f[m] / np.polyval(c, t[m] - t[m].mean()) - 1
groups = [(('s%d' % sec), keep & (s == sec)) for sec in np.unique(s)]
if 'all' in sys.argv:
    groups.append(('all', keep))
for name, m in groups:
    tt = t[m] - t[m].mean(); yy = y[m] - y[m].mean()
    base = np.ptp(tt)
    fr = np.arange(fmin, fmax, 0.1 / base)
    pw = np.empty(len(fr)); phs = np.empty(len(fr))
    for i, q in enumerate(fr):
        c = np.cos(2 * np.pi * q * tt); sn = np.sin(2 * np.pi * q * tt)
        A = np.vstack([c, sn, np.ones_like(tt)]).T
        cf, *_ = np.linalg.lstsq(A, yy, rcond=None)
        pw[i] = np.hypot(cf[0], cf[1])
    noise = np.median(pw)
    # top local maxima
    loc = np.where((pw[1:-1] > pw[:-2]) & (pw[1:-1] > pw[2:]))[0] + 1
    top = loc[np.argsort(pw[loc])[::-1][:8]]
    print(name, 'n=%d base=%.1f d median amp %.3f ppt' % (m.sum(), base, noise * 1e3))
    for j in top:
        print('   f=%.4f c/d (P=%.3f h)  amp %.3f ppt  f*Porb=%.3f' % (fr[j], 24 / fr[j], pw[j] * 1e3, fr[j] * P))
