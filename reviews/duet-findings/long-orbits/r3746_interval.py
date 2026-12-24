"""R3746 (TIC 231296904, 101.97 d): do its two eclipses keep one period? Primaries in sectors 4 and 97, secondaries in 3, 30 and 97, on the
full-frame cubes and on QLP, one trapezoid per eclipse kind, linear and quadratic baselines.
Run from the repository root:  python3 reviews/duet-findings/long-orbits/r3746_interval.py > reviews/duet-findings/long-orbits/r3746-interval-output.txt
Needs numpy, scipy, pandas, astropy."""
import sys,os,numpy as np
from multiprocessing import Pool
from scipy.optimize import least_squares
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
import qlp as full,retime as RT
def cube(s):
    sys.path.insert(0,os.path.join(HERE,'..','timing'));a,sys.argv=sys.argv,[sys.argv[0]]
    import cube_retime as CR
    sys.argv=a;r=CR.cube_lc(s,45.15235774,-52.96015631);return s,(r[0],r[1])
def seg(t,f,c,wl,wr,nb=48):
    m=(t>c-wl)&(t<c+wr);t,f=t[m],f[m]/np.median(f[m]);b=np.floor(t*nb).astype(int);u=np.unique(b);n=np.array([(b==k).sum() for k in u]);u=u[n>=max(1,.5*np.median(n))]
    return np.array([t[b==k].mean() for k in u]),np.array([np.median(f[b==k]) for k in u])
with Pool(4) as p: LC=dict(p.map(cube,(3,4,30,97)))
R={}
for src in('cube','qlp'):
  for kind,L in(('A',[(4,1435.334,1.2,1.0),(97,3984.675,1.2,1.0)]),('B',[(3,1404.12,1.4,1.4),(30,2117.93,1.6,1.6),(97,3953.4,.95,1.6)])):
    ev=[]
    for s,c,a,b in L:
        t,f=LC[s] if src=='cube' else full.lc(231296904,s);x,y=seg(t,f,c,a,b);ev.append((s,c,x,y))
    for deg in(1,2):
        sg=[1.4826*np.median(np.abs(np.diff(e[3])))/2**.5 for e in ev]
        res=lambda p:np.concatenate([RT.fit1(x,y,1,np.exp(p[0]),1/(1+np.exp(-p[1])),c+p[2+i],deg)[1]/sg[i] for i,(s,c,x,y) in enumerate(ev)])
        q=least_squares(res,np.r_[np.log(.6 if kind=='A' else .55),1.,np.zeros(len(ev))],loss='soft_l1',x_scale=np.r_[.05,.5,np.full(len(ev),.02)])
        T,fr=np.exp(q.x[0]),1/(1+np.exp(-q.x[1]))
        for i,(s,c,x,y) in enumerate(ev):
            z=least_squares(lambda p:RT.fit1(x,y,1,np.exp(p[0]),fr,c+p[1],deg)[1]/sg[i],[np.log(T),q.x[2+i]],loss='soft_l1',x_scale=.02);r=z.fun;kk=len(r)//4;sc=max(1,r.std())*max(1,r[:kk*4].reshape(kk,4).mean(1).std()*2/r.std());C=np.linalg.inv(z.jac.T@z.jac)
            R[src,deg,kind,s]=(c+q.x[2+i],C[1,1]**.5*sc)
            print(src,deg,kind,s,'t %.4f +- %.1f min T14 %.2f +- %.2f h'%(c+q.x[2+i],C[1,1]**.5*sc*1440,np.exp(z.x[0])*24,np.exp(z.x[0])*24*C[0,0]**.5*sc),'dep %.1f'%(RT.fit1(x,y,1,T,fr,c+q.x[2+i],deg)[0][0]*1e3),'n',len(x))
    
  for deg in(1,2):
    g=lambda k,s:R[src,deg,k,s]
    PA=(g('A',97)[0]-g('A',4)[0])/25;PB=(g('B',97)[0]-g('B',3)[0])/25;P1=(g('B',30)[0]-g('B',3)[0])/7;P2=(g('B',97)[0]-g('B',30)[0])/18
    print(src,deg,'P_A %.5f P_B %.5f  B 3-30 %.5f 30-97 %.5f  interval change %.0f min'%(PA,PB,P1,P2,(PB-PA)*25*1440))
