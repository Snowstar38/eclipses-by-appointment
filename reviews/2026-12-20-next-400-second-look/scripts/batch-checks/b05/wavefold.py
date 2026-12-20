"""Remove an orbital wave (harmonics 1..K per sector, fitted outside a window around phase 0 and optional 2nd phase)
and print the per-sector fold near the eclipse. usage: wavefold.py tic P T0 halfwin_h [K] [rm_days]
"""
import sys
sys.path.insert(0, '/home/user/work/agent_scripts/b05')
import numpy as np
from lc import *

tic = sys.argv[1]; P = float(sys.argv[2]); T0 = float(sys.argv[3]); hw = float(sys.argv[4]) / 24
K = int(sys.argv[5]) if len(sys.argv) > 5 else 4
rm = float(sys.argv[6]) if len(sys.argv) > 6 else max(2.5 * P, 3.0)
t, f, s, g = load(tic)
seg = s * 100 + g
ph = wrap((t - T0) / P)
y0 = f / runmed(t, f, seg, rm) - 1          # long trend only
res = np.zeros_like(y0)
for sec in np.unique(s):
    m = s == sec
    msk = np.abs(ph[m]) * P < hw
    cols = [np.ones(m.sum())]
    for k in range(1, K + 1):
        cols += [np.cos(2 * np.pi * k * ph[m]), np.sin(2 * np.pi * k * ph[m])]
    A = np.vstack(cols).T
    cf, *_ = np.linalg.lstsq(A[~msk], y0[m][~msk], rcond=None)
    res[m] = y0[m] - A @ cf
sig = mad(res[np.abs(ph) * P > hw])
print('tic', tic, 'P', P, 'T0', T0, 'residual scatter ppt %.2f' % (sig * 1e3))
nb = 36
for sec in list(np.unique(s)) + ['all']:
    m = np.ones(len(t), bool) if sec == 'all' else s == sec
    cen, mm, c = fold(t[m], res[m], P, T0, nb=nb, lo=-3 * hw / P, hi=3 * hw / P)
    print('s', sec, ' '.join('%+.1f:%.1f' % (a * P * 24, b * 1e3) for a, b, n in zip(cen, mm, c) if n > 0))
cen, mm, c = fold(t, res, P, T0, nb=100)
print('full residual fold:', ' '.join('%.2f:%.1f' % (a, b * 1e3) for a, b in zip(cen, mm)))
cen, mm, c = fold(t, y0, P, T0, nb=100)
print('full plain fold:', ' '.join('%.2f:%.1f' % (a, b * 1e3) for a, b in zip(cen, mm)))
np.save(f'/home/user/work/agent_out/b05/res_{tic}.npy', np.vstack([t, res, s]))
