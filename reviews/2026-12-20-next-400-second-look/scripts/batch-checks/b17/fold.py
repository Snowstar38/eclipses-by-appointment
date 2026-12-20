import sys; sys.path.insert(0, '/home/user/work/agent_scripts/b17')
from lc import *
# usage: fold.py tic P T0 [nb] [detrend_width_d or 0] [harm nh]
tic = sys.argv[1]; P = float(sys.argv[2]); T0 = float(sys.argv[3])
nb = int(sys.argv[4]) if len(sys.argv) > 4 else 100
wd = float(sys.argv[5]) if len(sys.argv) > 5 else 0
t, f, s, g = load(tic)
seg = s * 100 + g
y = f / runmed(t, f, seg, wd) - 1 if wd > 0 else f / np.nanmedian(f) - 1
ph = ((t - T0) / P) % 1
print(tic, 'P', P, 'T0', T0, 'points', len(t), 'sectors', sorted(set(s.tolist())), 'scatter ppt', round(mad(np.diff(y)) / 1.414 * 1e3, 2))
b, c = binned(ph, y, 0, 1, nb)
print('ALL  ', fmt(b * 1e3))
for sec in sorted(set(s.tolist())):
    m = s == sec
    b, c = binned(ph[m], y[m] - np.median(y[m]), 0, 1, nb)
    print(f's{sec:<4d}', fmt(b * 1e3))
