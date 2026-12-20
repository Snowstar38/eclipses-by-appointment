"""Template timing of every covered event for one star.
usage: timing.py tic [P T0 halfwin_h] [sec_phase]
Detrend: running median 2 d with eclipses masked. Template = global fold profile.
"""
import sys
sys.path.insert(0, '/home/user/work/agent_scripts/b05')
import numpy as np
from lc import *

tic = sys.argv[1]
A = astra(tic); M = mine(tic)
if len(sys.argv) > 3:
    P = float(sys.argv[2]); T0 = float(sys.argv[3])
else:
    P = M['P']; T0 = M['T0']
T14 = M['T14_h'] / 24
hw = float(sys.argv[4]) / 24 if len(sys.argv) > 4 else max(1.5 * T14, 0.15)
phase0 = float(sys.argv[5]) if len(sys.argv) > 5 else 0.0
t, f, s, g = load(tic)
seg = s * 100 + g
ph = wrap((t - T0) / P)
mask = np.abs(ph) * P < 0.8 * T14
if 'secondary' in M and M.get('secondary_detected'):
    mask |= np.abs(wrap(ph - M['secondary']['phase'])) * P < 0.8 * M['secondary']['T14_h'] / 24
if phase0:
    mask |= np.abs(wrap(ph - phase0)) * P < hw * 0.6
y = f / runmed(t, f, seg, 2.0, mask) - 1
sig = mad(y[~mask])
Tc = T0 + phase0 * P
cen, prof = make_template(t, y, P, Tc, hw, nb=max(20, int(2 * hw / (10 / 1440) / 1.0)))
print('tic', tic, 'P', P, 'T0', Tc, 'sig ppt %.2f' % (sig * 1e3), 'template min ppt %.2f' % (prof.min() * 1e3))
print('template (h:ppt):', ' '.join('%+.1f:%.1f' % (a * 24, b * 1e3) for a, b in zip(cen, prof)))
n0 = int(np.floor((t.min() - Tc) / P)) - 1; n1 = int(np.ceil((t.max() - Tc) / P)) + 1
rows = []
for n in range(n0, n1 + 1):
    tc = Tc + n * P
    m = np.abs(t - tc) < hw
    if m.sum() < 0.6 * 2 * hw / (10 / 1440):
        continue
    inn = (np.abs(t - tc) < 0.5 * T14).sum()
    r = fit_template(t, y, tc, cen, prof, hw, dmax=min(0.45 * hw, 0.2))
    if r is None:
        continue
    sec = int(np.bincount(s[m]).argmax())
    rows.append((n, sec, tc + r['dt'], r['dt'] * 1440, r['et'] * 1440 if np.isfinite(r['et']) else np.nan, r['amp'], r['n'], inn, r['edge']))
    print('n=%5d s%3d tc=%.5f O-C=%+7.2f +- %.2f min amp=%.3f npts=%d in=%d %s' % (n, sec, tc + r['dt'], r['dt'] * 1440, rows[-1][4], r['amp'], r['n'], inn, 'EDGE' if r['edge'] else ''))
good = [r for r in rows if not r[8] and np.isfinite(r[4]) and r[5] > 0.5 and r[7] >= 0.6 * T14 / (10 / 1440)]
if len(good) >= 3:
    n = np.array([r[0] for r in good], float); tc = np.array([r[2] for r in good]); e = np.hypot(np.array([r[4] for r in good]), 0.3) / 1440
    w = 1 / e ** 2
    A_ = np.vstack([np.ones_like(n), n]).T
    cov = np.linalg.inv(A_.T @ (A_ * w[:, None])); cf = cov @ (A_.T @ (w * tc))
    res = (tc - A_ @ cf) * 1440
    print('linear fit: P=%.7f +- %.7f T0=%.5f chi2=%.1f dof=%d rms=%.2f min' % (cf[1], np.sqrt(cov[1, 1]), cf[0], (w * (res / 1440) ** 2).sum(), len(good) - 2, np.sqrt(np.mean(res ** 2))))
    for r, rr in zip(good, res):
        print('   n=%5d s%3d res=%+7.2f +- %.2f amp=%.3f' % (r[0], r[1], rr, r[4], r[5]))
