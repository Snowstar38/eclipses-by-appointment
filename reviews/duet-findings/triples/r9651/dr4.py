"""R9651 with DR4's tilt of the wide orbit, 85.87 +- 2.73 degrees (or mirrored, 94.13), added to the fit of three.py.   python3 dr4.py > dr4-output.txt  (3 min, 4 processes) -> dr4.json"""
import json,numpy as np,three as T
from multiprocessing import Pool
from scipy.optimize import least_squares
g=lambda q:(min(abs(np.degrees(q[9])-85.87),abs(np.degrees(q[9])-94.13)))/2.73
def lean(q): return np.degrees(np.arccos(np.cos(q[4])*np.cos(q[9])+np.sin(q[4])*np.sin(q[9])*np.cos(q[10])))
def job(a):
    q,i=a;q=np.array(q)
    if i: q[9]=np.radians(i)
    q=np.clip(q,np.array(T.LO)+1e-6,np.array(T.HI)-1e-6)
    s=lambda x:np.r_[T.res(x),(np.degrees(x[9])-(85.87 if q[9]<np.pi/2 else 94.13))/2.73];z=least_squares(s,q,x_scale=T.SC,bounds=(T.LO,T.HI),max_nfev=30);return 2*z.cost,z.x.tolist()
if __name__=='__main__':
    S=[r for r in json.load(open(T.H+'solutions.json')) if r[0]<90]
    print('without the tilt: '+', '.join(f"{r[0]:.0f} at {np.degrees(r[1][9]):.0f}" for r in S[:20]))
    U=[];[U.append(r[1]) for r in S if all(abs(np.degrees(r[1][9]-u[9]))+abs(lean(np.array(r[1]))-lean(np.array(u)))>4 for u in U)]
    with Pool(4) as p: R=sorted(p.map(job,[(u,i) for u in U[:8] for i in(0,85.87,94.13)],chunksize=1))
    json.dump(R[:8],open(T.H+'dr4.json','w'))
    for c,q in R[:8]: q=np.array(q);r,z,o=T.res(q,True);print(f"with it: chi2 {c:.1f} (times {(r**2).sum():.0f} of {len(r)}, depths {(z**2).sum():.0f} of {len(z)}, tilt {np.degrees(q[9]):.1f}, off by {g(q):.1f} errors); lean {lean(q):.0f}, pair {q[11]:.2f}, third {q[13]:.2f} Msun, P2 {np.exp(q[5]):.1f}, e2 {q[7]:.2f}")
