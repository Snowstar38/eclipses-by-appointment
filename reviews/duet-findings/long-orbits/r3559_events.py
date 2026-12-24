"""R3559 (TIC 323135338): each primary (A, 29.57-d reference) and secondary (B) eclipse timed and its T14 measured, on the
full-frame cubes (timing/cube_retime.cube_lc, 3x3 aperture; sectors 11-93, sector 94 has no cube WCS) and on QLP SAP flux,
in 30-min bins with one trapezoid flat fraction per eclipse kind and a quadratic baseline. Sector 12 is scattered light.
Writes r3559-events.csv (oc_min: against the cube primaries' line, secondaries at phase 0.594).
Run from the repository root:  python3 reviews/duet-findings/long-orbits/r3559_events.py > reviews/duet-findings/long-orbits/r3559-events-output.txt
Needs numpy, pandas, scipy, astropy."""
import sys,os
import numpy as np,pandas as pd
from multiprocessing import Pool
from scipy.optimize import least_squares
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import qlp as full,retime as RT
def cube(s):
    sys.path.insert(0,os.path.join(HERE,'..','timing')); a,sys.argv=sys.argv,[sys.argv[0]]
    import cube_retime as CR
    sys.argv=a
    r=CR.cube_lc(s,127.72848813,-81.49279342); return s,None if r is None else (r[0],r[1])
P=29.57154;T0=3045.816
LQ=full.allsec(323135338,[11,13,38,39,64,65,66,93,94])
if __name__=='__main__':
    with Pool(8) as p: LC={s:x for s,x in p.map(cube,(11,13,38,39,64,65,66,93)) if x is not None}
G=[('B',c) for c in(1614.3,1673.45,2353.67,2383.2,3063.4,3092.95,3832.3,3861.85)]+[('A',c) for c in(1655.98,2336.1,2365.7,3045.8,3075.4,3104.97,3844.25,3873.8)]
def seg(L,c,w):
    for s,(t,f) in L.items():
        if t[0]<c<t[-1]:
            m=np.abs(t-c)<w;t,f=t[m],f[m]/np.median(f[m])
            if len(t)<40: return None
            # bin to 30 min for uniform smear, clip
            b=np.floor(t/(1/48)).astype(int);u=np.unique(b);n=np.array([(b==k).sum() for k in u]);k0=u[n>=max(1,.5*np.median(n))]
            x=np.array([t[b==k].mean() for k in k0]);y=np.array([np.median(f[b==k]) for k in k0])
            ok=np.abs(y-np.median(y))<.08;return s,x[ok],y[ok]
def run(L,lab):
    rows=[]
    for kind in 'AB':
        ev=[]
        for k,c in G:
            if k!=kind: continue
            q=seg(L,c,1.0)
            if q is not None: ev.append((c,)+q)
        sg=[1.4826*np.median(np.abs(np.diff(f)))/2**.5 for *_,f in ev]
        def res(p):
            return np.concatenate([RT.fit1(t,f,1,np.exp(p[0]),1/(1+np.exp(-p[1])),c+p[2+i],2)[1]/sg[i] for i,(c,s,t,f) in enumerate(ev)])
        q=min((least_squares(res,np.r_[np.log(.54),x,np.zeros(len(ev))],loss='soft_l1',x_scale=np.r_[.05,.5,np.full(len(ev),.02)]) for x in(0.,1.5)),key=lambda z:z.cost)
        T=np.exp(q.x[0]);fr=1/(1+np.exp(-q.x[1]))
        for i,(c,s,t,f) in enumerate(ev):
            z=least_squares(lambda p:RT.fit1(t,f,1,np.exp(p[0]),fr,c+p[1],2)[1]/sg[i],[np.log(T),q.x[2+i]],loss='soft_l1',x_scale=.02)
            z1=least_squares(lambda p:RT.fit1(t,f,1,T,fr,c+p[0],2)[1]/sg[i],[q.x[2+i]],loss='soft_l1',x_scale=.02)
            C=np.linalg.inv(z.jac.T@z.jac);r=z.fun;kk=len(r)//4;sc=max(1,r.std())*max(1,r[:kk*4].reshape(kk,4).mean(1).std()*2/r.std())
            rows.append(dict(src=lab,kind=kind,sector=s,btjd=c+z1.x[0],err_min=(1/(z1.jac.T@z1.jac)[0,0])**.5*sc*1440,depth_ppt=RT.fit1(t,f,1,T,fr,c+z1.x[0],2)[0][0]*1e3,T14_h=np.exp(z.x[0])*24,eT14_h=np.exp(z.x[0])*24*C[0,0]**.5*sc,flat=fr))
    d=pd.DataFrame(rows);d['cycle']=np.where(d.kind=='A',np.round((d.btjd-T0)/P),np.round((d.btjd-T0)/P-.59)).astype(int)
    return d
if __name__=='__main__':
    d=pd.concat([run(LC,'cube'),run(LQ,'qlp')])
    A=d[(d.kind=='A')&(d.src=='cube')];p=np.polyfit(A.cycle,A.btjd,1,w=1/A.err_min);print('A line',p)
    d['oc_min']=(d.btjd-np.polyval(p,d.cycle+np.where(d.kind=='B',.594,0)))*1440
    print(d.round(4).to_string());d.round(6).to_csv(os.path.join(HERE,'r3559-events.csv'),index=False)
