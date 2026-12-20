"""print binned raw flux around times. usage: look.py tic half_d step_d t1 t2 ..."""
import sys, numpy as np
sys.path.insert(0, '/home/user/work/agent_scripts/b15')
import lc
tic = sys.argv[1]; half = float(sys.argv[2]); step = float(sys.argv[3])
t, f, s, g = lc.load(tic)
for a in sys.argv[4:]:
    t0 = float(a)
    m = np.abs(t - t0) < half
    if m.sum() == 0:
        print(a, 'no data'); continue
    print(f't0={t0} sector {set(s[m].tolist())} segs {set(g[m].tolist())} npts {m.sum()}  seg span: ' + ', '.join(f'{t[(s==ss)&(g==gg)].min():.2f}-{t[(s==ss)&(g==gg)].max():.2f}' for ss in set(s[m].tolist()) for gg in set(g[(s==ss)&m].tolist())))
    print('  ' + lc.show(t, f, t0, half, step))
