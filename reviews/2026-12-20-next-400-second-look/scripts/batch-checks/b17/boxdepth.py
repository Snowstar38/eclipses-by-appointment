import sys; sys.path.insert(0, '/home/user/work/agent_scripts/b17')
from lc import *
# fixed-ephemeris box depth by sector, with empirical noise from other phases
# usage: boxdepth.py tic P T0 dur_h [detrend_d=1.0]
tic = sys.argv[1]; P = float(sys.argv[2]); T0 = float(sys.argv[3]); dur = float(sys.argv[4]) / 24
wd = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0
t, f, s, g = load(tic); seg = s * 100 + g
ph = wrap((t - T0) / P) * P
mask = np.abs(ph) < 0.75 * dur
y = f / runmed(t, f, seg, wd, mask) - 1


def depth_at(sel, off):
    x = wrap((t[sel] - T0 - off) / P) * P
    inn = np.abs(x) < dur / 2
    out = (np.abs(x) > dur * 0.75) & (np.abs(x) < 3 * dur)
    if inn.sum() < 3 or out.sum() < 3:
        return np.nan, 0
    return (np.mean(y[sel][out]) - np.mean(y[sel][inn])) * 1e3, inn.sum()


offs = np.arange(0.06, 0.94, dur / P) * P
for name, sel in [('ALL', np.ones(len(t), bool))] + [(f's{k}', s == k) for k in sorted(set(s.tolist()))]:
    d0, n = depth_at(sel, 0.0)
    ctrl = np.array([depth_at(sel, o)[0] for o in offs]); ctrl = ctrl[np.isfinite(ctrl)]
    sd = mad(ctrl)
    print(f'{name:5s} depth {d0:6.2f} ppt  n_in {n:4d}  control scatter {sd:.2f} (max {np.nanmax(ctrl):.2f}, min {np.nanmin(ctrl):.2f}, n {len(ctrl)})  z {d0/sd:.1f}')
# scan of all phases, top 5 dips
d = np.array([depth_at(np.ones(len(t), bool), o)[0] for o in np.arange(0, 1, dur / P / 2) * P])
phs = np.arange(0, 1, dur / P / 2)
o = np.argsort(-np.nan_to_num(d))[:6]
print('deepest phases:', ', '.join(f'{phs[i]:.3f}:{d[i]:.2f}' for i in o))
