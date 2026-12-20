import sys; sys.path.insert(0, '/home/user/work/agent_scripts/b17')
from lc import *
# usage: win.py tic half_d binmin t1 t2 ...
tic=sys.argv[1]; half=float(sys.argv[2]); bm=float(sys.argv[3])
t,f,s,g=load(tic)
for sec in sorted(set(s.tolist())):
    m=s==sec
    print(sec, 'segs', [(int(k), round(float(t[m&(g==k)].min()),2), round(float(t[m&(g==k)].max()),2)) for k in sorted(set(g[m].tolist()))], 'n', int(m.sum()), 'scatter', round(mad(np.diff(f[m]))/1.414*1e3,2))
for a in sys.argv[4:]:
    show_window(t,f,s,float(a),half,bm,'')
