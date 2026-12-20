"""CLI: quick looks at one star.
  tool.py secfold TIC BATCH P T0 NB [detrend_days|0] [lo hi]   per-sector fold, ppt
  tool.py win TIC BATCH TC HALF_D [BIN_MIN]                    raw window around a time
  tool.py events TIC BATCH P T0 HALF_D [BIN_MIN] [PHASE]       windows at every covered cycle
  tool.py info TIC BATCH                                       segments and time ranges
"""
import sys
sys.path.insert(0, '/home/user/work/agent_scripts/b19')
import numpy as np
from lib import *

cmd = sys.argv[1]; tic = sys.argv[2]; batch = sys.argv[3]
t, f, s, g = load(tic, batch)
seg = s * 100 + g
if cmd == 'info':
    for sid in np.unique(seg):
        m = seg == sid
        print(sid, '%.3f-%.3f' % (t[m].min(), t[m].max()), m.sum(), 'cad %.1f min' % (np.median(np.diff(t[m])) * 1440), 'med %.4f mad %.2f ppt' % (np.median(f[m]), 1482.6 * np.median(np.abs(f[m] - np.median(f[m])))))
elif cmd == 'secfold':
    P = float(sys.argv[4]); T0 = float(sys.argv[5]); nb = int(sys.argv[6])
    dd = float(sys.argv[7]) if len(sys.argv) > 7 else 0
    lo = float(sys.argv[8]) if len(sys.argv) > 8 else 0.0; hi = float(sys.argv[9]) if len(sys.argv) > 9 else 1.0
    y = f.copy()
    if dd > 0:
        y = f / runmed(t, f, seg, dd)
    else:
        for sid in np.unique(seg):
            m = seg == sid; y[m] = f[m] / np.median(f[m])
    y = y - 1
    ph = (t - T0) / P
    ph = ph % 1 if lo >= 0 else wrap(ph)
    for sec in list(np.unique(s)) + ['all']:
        m = np.ones(len(t), bool) if sec == 'all' else s == sec
        mm, e, c = fold(ph[m], y[m], nb, lo, hi)
        print('s%s n=%d: %s' % (sec, m.sum(), show(mm)))
elif cmd == 'win':
    tc = float(sys.argv[4]); half = float(sys.argv[5]); bm = float(sys.argv[6]) if len(sys.argv) > 6 else 30
    window(t, f, s, tc, half, bin_min=bm, label='t=%.4f' % tc)
elif cmd == 'events':
    P = float(sys.argv[4]); T0 = float(sys.argv[5]); half = float(sys.argv[6]); bm = float(sys.argv[7]) if len(sys.argv) > 7 else 30
    phs = float(sys.argv[8]) if len(sys.argv) > 8 else 0.0
    n0 = int(np.floor((t.min() - T0) / P)) - 1; n1 = int(np.ceil((t.max() - T0) / P)) + 1
    for n in range(n0, n1 + 1):
        tc = T0 + (n + phs) * P
        m = np.abs(t - tc) < half
        if m.sum() < 8:
            continue
        window(t, f, s, tc, half, bin_min=bm, label='n=%d t=%.4f' % (n, tc))
