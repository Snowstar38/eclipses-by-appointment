import sys
sys.path.insert(0, '/home/user/work/agent_scripts/b19')
import numpy as np
from lib import *
t, f, s, g = load('259151170', '19')
P, T0 = 17.3230147, 2894.70835
def norm(tc, half=0.4, inner=0.1):
    m = np.abs(t - tc) < half
    x = t[m] - tc; y = f[m]
    oot = np.abs(x) > inner
    c = np.polyfit(x[oot], y[oot], 1) if (oot & (x < 0)).sum() > 2 and (oot & (x > 0)).sum() > 2 else [0, np.median(y[oot])]
    return x, y / np.polyval(c, x) - 1
def cross(x, y, thr, side):
    idx = range(len(x) - 1)
    out = []
    for k in idx:
        if side == 'egress' and x[k] > 0 and y[k] <= thr < y[k + 1]:
            out.append(x[k] + (thr - y[k]) / (y[k + 1] - y[k]) * (x[k + 1] - x[k]))
        if side == 'ingress' and x[k + 1] < 0 and y[k + 1] <= thr < y[k]:
            out.append(x[k] + (thr - y[k]) / (y[k + 1] - y[k]) * (x[k + 1] - x[k]))
    return out
print('primary egress crossings (min from line) at -70,-140,-210 ppt')
for n in (0, 43):
    x, y = norm(T0 + n * P)
    print(n, [['%.2f' % (v * 1440) for v in cross(x, y, thr, 'egress')] for thr in (-0.07, -0.14, -0.21)], 'ingress', [['%.2f' % (v * 1440) for v in cross(x, y, thr, 'ingress')] for thr in (-0.07, -0.14, -0.21)])
print('secondary crossings at -12,-24,-36 ppt; mid = (ingress+egress)/2')
for n in range(-70, 50):
    tc = T0 + (n + 0.2979) * P
    if (np.abs(t - tc) < 0.3).sum() < 15:
        continue
    x, y = norm(tc)
    mids = []
    for thr in (-0.012, -0.024, -0.036):
        a = cross(x, y, thr, 'ingress'); b = cross(x, y, thr, 'egress')
        if a and b:
            mids.append((a[-1] + b[0]) / 2 * 1440)
    print(n, 'sector', np.unique(s[np.abs(t - tc) < 0.3]), 'tmid %.5f' % (tc + (np.mean(mids) / 1440 if mids else np.nan)), 'mids(min)', ['%.2f' % v for v in mids], 'depth %.1f' % (-np.median(y[np.abs(x) < 0.02]) * 1e3))
