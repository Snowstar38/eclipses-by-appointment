import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b01')
from lib import *
# usage: timeit.py tic half_d inner_d dmax_d [phase_offset] [order]
tic=sys.argv[1]; half=float(sys.argv[2]); inner=float(sys.argv[3]); dmax=float(sys.argv[4])
ph=float(sys.argv[5]) if len(sys.argv)>5 else 0.0
order=int(sys.argv[6]) if len(sys.argv)>6 else 1
t,f,s,g=load(tic); m=mine(tic)
P=m['P']; T0=m['T0']+ph*P
print(tic,'P',P,'T0',T0,'phase offset',ph)
res,(tx,ty)=time_all(t,f,s,P,T0,half,inner,dmax,order=order)
print('template (h:ppt):',' '.join(f"{a*24:+.1f}:{b*1e3:.1f}" for a,b in zip(tx,ty) if abs(a)<inner*1.3))
good=[r for r in res if np.isfinite(r['et_min']) and r['amp']>0.5 and r['et_min']<30]
if len(good)>2:
    L=linfit(good)
    print(f"line: P={L['P']:.7f}+-{L['eP']:.7f} T0={L['T0']:.5f} chi2={L['chi2']:.1f}/{L['dof']}")
    bys={}
    for r,rr,e in zip(good,L['res_min'],L['e_min']): bys.setdefault(r['sector'],[]).append((rr,e))
    print('O-C by sector:',' '.join(f"s{k} {np.average([a for a,b in v],weights=[1/b**2 for a,b in v]):+.2f}+-{1/np.sqrt(sum(1/b**2 for a,b in v)):.2f}({len(v)})" for k,v in sorted(bys.items())))
