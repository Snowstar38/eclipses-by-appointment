"""Bisector timing of every eclipse: half-depth crossing times on ingress and egress.
  bisect.py TIC BATCH P T0 T14_h [phase_offset] [levels]
Prints per event: cycle, sector, mid-time, O-C (min) against the given line, depth (ppt), width at half depth (h).
Then per-sector means and a local period per sector.
"""
import sys
sys.path.insert(0, '/home/user/work/agent_scripts/b19')
import numpy as np
from lib import *

tic, batch = sys.argv[1], sys.argv[2]
P, T0, T14 = float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]) / 24
phs = float(sys.argv[6]) if len(sys.argv) > 6 else 0.0
levels = [float(v) for v in sys.argv[7].split(',')] if len(sys.argv) > 7 else [0.3, 0.5, 0.7]
t, f, s, g = load(tic, batch)
n0 = int(np.floor((t.min() - T0) / P)) - 1; n1 = int(np.ceil((t.max() - T0) / P)) + 1
rows = []
for n in range(n0, n1 + 1):
    tc = T0 + (n + phs) * P
    m = np.abs(t - tc) < 1.6 * T14
    if m.sum() < 10:
        continue
    x = t[m] - tc; y = f[m]
    oot = np.abs(x) > 0.62 * T14
    left = oot & (x < 0); right = oot & (x > 0)
    if left.sum() < 3 or right.sum() < 3:
        continue
    c = np.polyfit(x[oot], y[oot], 1)
    yn = y / np.polyval(c, x) - 1
    bot = np.abs(x) < 0.12 * T14
    if bot.sum() < 2:
        continue
    depth = -np.median(yn[bot])
    sig = 1.4826 * np.median(np.abs(yn[oot] - np.median(yn[oot])))
    mids = []; widths = []
    okev = True
    for lv in levels:
        thr = -lv * depth
        # ingress: last time before centre where flux is above thr then goes below
        xi = x[x < 0]; yi = yn[x < 0]
        xe = x[x > 0]; ye = yn[x > 0]
        ti = te = None
        for k in range(len(xi) - 1, 0, -1):
            if yi[k] <= thr < yi[k - 1]:
                ti = xi[k - 1] + (thr - yi[k - 1]) / (yi[k] - yi[k - 1]) * (xi[k] - xi[k - 1]); break
        for k in range(0, len(xe) - 1):
            if ye[k] <= thr < ye[k + 1]:
                te = xe[k] + (thr - ye[k]) / (ye[k + 1] - ye[k]) * (xe[k + 1] - xe[k]); break
        if ti is None or te is None:
            okev = False; break
        mids.append((ti + te) / 2); widths.append(te - ti)
    if not okev:
        continue
    sec = int(np.bincount(s[m]).argmax())
    rows.append((n, sec, tc + np.mean(mids), np.mean(mids) * 1440, depth * 1e3, widths[len(widths) // 2] * 24, np.ptp(mids) * 1440, sig * 1e3))
print('cycle sector tmid O-C_min depth_ppt halfwidth_h bisector_spread_min oot_sigma_ppt')
for r in rows:
    print('%5d s%-3d %.5f %+7.2f %7.2f %6.3f %5.2f %5.2f' % r)
rows = np.array(rows)
if len(rows):
    for sec in np.unique(rows[:, 1]):
        m = rows[:, 1] == sec
        oc = rows[m, 3]; nn = rows[m, 0]
        line = ''
        if m.sum() >= 3 and np.ptp(nn) >= 2:
            c = np.polyfit(nn, rows[m, 2], 1)
            res = rows[m, 2] - np.polyval(c, nn)
            line = ' local P=%.6f (rms %.2f min)' % (c[0], np.std(res) * 1440)
        print('s%d n=%d mean O-C %+.2f +- %.2f min, depth %.2f +- %.2f, width %.3f h%s' % (sec, m.sum(), oc.mean(), oc.std(ddof=1) / np.sqrt(m.sum()) if m.sum() > 1 else np.nan, rows[m, 4].mean(), rows[m, 4].std(ddof=1) / np.sqrt(m.sum()) if m.sum() > 1 else np.nan, rows[m, 5].mean(), line))
