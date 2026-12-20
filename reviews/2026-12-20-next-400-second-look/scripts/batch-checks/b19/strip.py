"""Print a sector's curve in bins (ppt from segment median), one line per day.
  strip.py TIC BATCH SECTOR BIN_H [clip_ppt]"""
import sys
sys.path.insert(0, '/home/user/work/agent_scripts/b19')
import numpy as np
from lib import *
tic, batch, sec, bh = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4])
clip = float(sys.argv[5]) if len(sys.argv) > 5 else None
t, f, s, g = load(tic, batch)
m = s == sec
t, f, g = t[m], f[m], g[m]
y = (f / np.median(f) - 1) * 1e3
d0 = np.floor(t.min())
nb = int(round(24 / bh))
for d in np.arange(d0, np.floor(t.max()) + 1):
    row = []
    for k in range(nb):
        mm = (t >= d + k * bh / 24) & (t < d + (k + 1) * bh / 24)
        if mm.sum() == 0:
            row.append('   - ')
        else:
            v = y[mm].mean()
            if clip is not None:
                v = max(min(v, clip), -clip)
            row.append('%5.1f' % v)
    print('%7.0f ' % d + ' '.join(row))
