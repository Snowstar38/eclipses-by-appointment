"""Stack events with a local polynomial baseline.
  stack.py TIC BATCH P T0 T14_h [phase] [order] [nbins] [span_T14]
Prints per-event depth (mean within +-0.25 T14) and stacked profile per sector and overall."""
import sys
sys.path.insert(0, '/home/user/work/agent_scripts/b19')
import numpy as np
from lib import *
tic, batch = sys.argv[1], sys.argv[2]
P, T0, T14 = float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]) / 24
phs = float(sys.argv[6]) if len(sys.argv) > 6 else 0.0
order = int(sys.argv[7]) if len(sys.argv) > 7 else 2
nb = int(sys.argv[8]) if len(sys.argv) > 8 else 24
span = float(sys.argv[9]) if len(sys.argv) > 9 else 2.0
t, f, s, g = load(tic, batch)
n0 = int(np.floor((t.min() - T0) / P)) - 1; n1 = int(np.ceil((t.max() - T0) / P)) + 1
X = []; Y = []; S = []; ev = []
for n in range(n0, n1 + 1):
    tc = T0 + (n + phs) * P
    m = np.abs(t - tc) < span * T14
    if m.sum() < 12:
        continue
    x = t[m] - tc; y = f[m]
    oot = np.abs(x) > 0.6 * T14
    inn = np.abs(x) < 0.25 * T14
    if (oot & (x < 0)).sum() < 4 or (oot & (x > 0)).sum() < 4 or inn.sum() < 2:
        continue
    c = np.polyfit(x[oot], y[oot], order)
    yn = y / np.polyval(c, x) - 1
    sig = np.std(yn[oot])
    d = -yn[inn].mean(); ed = sig / np.sqrt(inn.sum())
    sec = int(np.bincount(s[m]).argmax())
    ev.append((n, sec, tc, d * 1e3, ed * 1e3))
    X.append(x / T14); Y.append(yn); S.append(np.full(len(x), sec))
if not ev:
    print('no events'); sys.exit()
X = np.concatenate(X); Y = np.concatenate(Y); S = np.concatenate(S)
print('events (cycle sector t depth_ppt err):')
print(' '.join('%d:s%d:%.1f/%.1f' % (e[0], e[1], e[3], e[4]) for e in ev))
ev = np.array(ev)
w = 1 / ev[:, 4] ** 2
mean = (w * ev[:, 3]).sum() / w.sum()
print('weighted mean depth %.2f +- %.2f ppt, chi2/dof %.1f/%d; n=%d in sectors %s' % (mean, 1 / np.sqrt(w.sum()), (w * (ev[:, 3] - mean) ** 2).sum(), len(ev) - 1, len(ev), sorted(set(ev[:, 1].astype(int)))))
for par in (0, 1):
    m = ev[:, 0].astype(int) % 2 == par
    if m.sum():
        ww = w[m]; print(' parity %d: %.2f +- %.2f (n=%d)' % (par, (ww * ev[m, 3]).sum() / ww.sum(), 1 / np.sqrt(ww.sum()), m.sum()))
cen = (np.arange(nb) + 0.5) / nb * 2 * span - span
print('bin centres (T14 units): ' + ' '.join('%+.2f' % c for c in cen))
for sec in list(np.unique(S)) + ['all']:
    m = np.ones(len(X), bool) if sec == 'all' else S == sec
    mm, e, c = fold(X[m], Y[m], nb, -span, span)
    print('s%s: %s' % (sec, show(mm)))
