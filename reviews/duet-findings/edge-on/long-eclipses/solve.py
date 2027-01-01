"""Periods that join a star's eclipses and leave no watched date empty.  solve.py events.csv out.csv   (events: eclfit's rows plus side a|b)"""
import sys,numpy as np,pandas as pd,glob,os
import longfit as L,eclfit as E
from multiprocessing import Pool
import json
def light(r):
    """every sector of a star: time at the Sun, light, drifts"""
    O=[]
    for f in FILES[r]:
        t,Cv,P,ok,cr=E.frame(f)
        if r not in Cv: continue
        a=E.q.loc[r];sh=E.L_delay(t.mean(),r,cr);y=L.mend(Cv[r][0])[ok];T=t[ok]+sh;u=(T-T.mean())/13.;O.append((f,T,y,np.c_[np.ones(len(T)),u,u*u,P.T[ok]]))
    return O
def look(S,tc,wd,ing):
    """depth in a window, and its error, None if unseen"""
    b=None
    for f,T,y,A in S:
        if tc<T[0]-wd/2 or tc>T[-1]+wd/2: continue
        n=np.abs(T-tc)<max(4.5,2*wd+2);inn=(np.abs(T-tc)<wd*.4).sum()
        if inn<.35*wd*.8*48 or n.sum()<80: continue
        x=np.clip((1+ing-np.abs(T[n]-tc)/(wd/2))/(2*ing),0,1);Q=np.linalg.qr(A[n])[0];xr=x-Q@(Q.T@x);v=(xr**2).sum();yr=y[n]-Q@(Q.T@y[n])
        if v<4: continue
        d=-(xr@yr)/v;res=yr+d*xr;e=max(L.rstd(res),L.rstd(np.diff(y[n]))/1.4)*3/np.sqrt(v);b=(d*1e3,e*1e3,f) if b is None or e*1e3<b[1] else b
    return b
def one(a):
    r,ev=a;S=light(r);g=E.q.loc[r];P0,sP=g.period,g.period_error;ev=ev.sort_values('t');O=[]
    c=None
    for sd,e in ev.groupby('side'):
        if len(e)>=2 and(c is None or e.ppt.median()*len(e)>c[1].ppt.median()*len(c[1])): c=(sd,e)
    tr=set()
    if c is not None:
        e=c[1];i,j=e.t.idxmin(),e.t.idxmax();dt=e.t[j]-e.t[i]
        if dt>.5*P0:
            n0=dt/P0;k=max(5*sP*n0/P0,.02*n0/10+.02)
            for n in range(max(1,int(np.ceil(n0-k-.1))),int(np.floor(n0+k+.1))+1): tr.add(round(dt/n,7))
    R=[]
    for P in tr:
        bad=0;z=[];seen=0;emp=0
        for sd,e in ev.groupby('side'):
            m=e.sort_values('te').iloc[0];wd,ing,dep=m.w_h/24,m.ing,m.ppt
            for t,te in zip(e.t,e.te): x=(t-m.t)/P;z.append((x-round(x))*P/np.hypot(.02,max(te,.003)*2))
            lo=min(T[0] for _,T,_,_ in S);hi=max(T[-1] for _,T,_,_ in S)
            for n in range(int(np.ceil((lo-m.t)/P)),int(np.floor((hi-m.t)/P))+1):
                b=look(S,m.t+n*P,wd,ing)
                if b is None: continue
                if b[0]>.5*dep: seen+=1
                elif b[0]+3*b[1]<.6*dep and b[1]<.2*dep: emp+=1
        R.append((emp*9+float(np.sum(np.minimum(np.square(z),100))),P,emp,seen,(P-P0)/sP))
    R.sort();return r,len(ev),R[:4]
def fl(a): return None
if __name__=='__main__':
    ev=pd.read_csv(sys.argv[1]);FILES={}
    for s in('plan.json','plan1.json'):
        for j in json.load(open(L.C+s)): FILES.setdefault(j[0],[]).append('%d-%d-%d'%tuple(j[3:6]))
    J=[(r,e) for r,e in ev.groupby('row')]
    with Pool(4) as p: X=p.map(one,J,chunksize=2)
    O=[]
    for r,n,R in X:
        o=dict(row=r,n=n)
        for k,(c,P,emp,seen,z) in enumerate(R[:3]): o.update({f'P{k}':P,f'cost{k}':round(c,1),f'empty{k}':emp,f'seen{k}':seen,f'z{k}':round(z,2)})
        O.append(o)
    pd.DataFrame(O).to_csv(sys.argv[2],index=False)
