"""Eclipses of the stacked-appointment rows whose reviewed times scatter although they last under 45 h, timed again on QLP SAP light: one trapezoid shape a star and kind (its own T14 and ingress), a free depth and a cubic baseline each time, clocks corrected (timing/time_offsets.py); the two walls also timed apart.
Run from the repository root:  python3 reviews/duet-findings/long-orbits/stacked/retime.py > reviews/duet-findings/long-orbits/stacked/retime-output.txt   (writes times.csv)"""
import os,sys,numpy as np,pandas as pd
from scipy.optimize import minimize
H=os.path.dirname(os.path.abspath(__file__));D=os.path.join(H,'..','..');sys.path[:0]=[os.path.join(D,'timing'),os.path.join(H,'..')];import time_offsets as C,qlp
R=os.path.join(D,'..','2026-12-24-stacked-appointments');h=pd.read_csv(os.path.join(R,'host-stars.csv')).set_index('review_id');e=pd.read_csv(os.path.join(R,'events','events.csv'));W=sys.argv[1:] or 'R3936 R3902 R3991 R4134 R3976 R3996 R4033 R3913'.split();O=[]
def trap(x,T,a): return -np.clip((T/2-np.abs(x))/a,0,1)
for r in W:
    t=int(h.tic[r]);P=h.period_days[r]
    for kind,g in e[(e.tic==t)&(e.used==1)&(e.source=='QLP')].groupby('kind'):
        T0=h.duration_h[r]/24;L=[]
        for b in g.itertuples():
            x=qlp.lc(t,b.sector)
            if x is None: continue
            u,f=x;u=u-float(np.ravel(C.correction_min(int(b.sector),b.btjd,h.ra_deg[r],h.dec_deg[r],t))[0])/1440;c0=b.btjd;k=np.abs(u-c0)<T0*.5+max(.8,.6*T0)
            if (u[k]<c0-.45*T0).sum()<10 or (u[k]>c0+.45*T0).sum()<10: continue
            u,f=u[k]-c0,f[k]/np.median(f[k]);n=max(1,int(round(1/48/np.median(np.diff(u)))));m=len(u)//n*n;L.append((b.sector,b.cycle,c0,u[:m].reshape(-1,n).mean(1),np.median(f[:m].reshape(-1,n),1)))
        if len(L)<3: continue
        def one(u,f,T,a,side=0):
            G=np.arange(-.35,.35,.01);S=[]
            for d in G:
                x=u-d;k=np.ones(len(u),bool) if not side else (side*x>-.05*T);A=np.c_[np.ones(k.sum()),u[k],u[k]**2,u[k]**3,trap(x[k],T,a)] if not side else np.c_[np.ones(k.sum()),u[k],u[k]**2,trap(x[k],T,a)];c,*_=np.linalg.lstsq(A,f[k],rcond=None);S.append((np.sum((f[k]-A@c)**2)/max(k.sum()-A.shape[1]-1,1),c[-1]))
            S=np.array(S);i=np.clip(S[:,0].argmin(),2,len(G)-3);p=np.polyfit(G[i-2:i+3],S[i-2:i+3,0],2);d=-p[1]/2/p[0] if p[0]>0 else G[i];s2=S[i,0];n=len(u)/6     # red noise: one independent point in 3 h
            return d,np.sqrt(max(s2/p[0]/n,0)) if p[0]>0 else np.nan,S[i,1],s2
        z=minimize(lambda q:sum(one(u,f,q[0],q[1])[3]/np.var(np.diff(f)) for *_,u,f in L)+(1e3 if q[1]<.03 or q[1]>q[0]/2 else 0),[T0,.2*T0],method='Nelder-Mead',options=dict(maxfev=30,xatol=.005,fatol=1e-3));T,a=z.x
        for s,cy,c0,u,f in L:
            d,er,dep,_=one(u,f,T,a);i=one(u,f,T,a,-1);o=one(u,f,T,a,1);O.append((r,t,kind,s,cy,c0+d,1440*er,1e3*dep,1440*(i[0]-d),1440*(o[0]-d),24*T,24*a))
o=pd.DataFrame(O,columns='row_id tic kind sector cycle btjd err_min depth_ppt ingress_min egress_min T14_h wall_h'.split())
o['oc_min']=np.nan
for r,x in o.groupby('row_id'):
    K=sorted(x.kind.unique());A=np.c_[[(x.kind==k).astype(float) for k in K]].T;A=np.c_[A,x.cycle];w=1/np.hypot(x.err_min,3);c,*_=np.linalg.lstsq(A*w.values[:,None],x.btjd*w,rcond=None);o.loc[x.index,'oc_min']=1440*(x.btjd-A@c)
o.round(4).to_csv(os.path.join(H,'times.csv'),index=False)
for (r,k),x in o.groupby(['row_id','kind']):
    print(r,k,'T14 %.1f h wall %.1f h'%(x.T14_h.iloc[0],x.wall_h.iloc[0]))
    for q in x.itertuples(): print('   s%d %.3f  O-C %+6.1f +- %4.1f min  depth %5.1f  ingress %+5.0f egress %+5.0f'%(q.sector,q.btjd,q.oc_min,q.err_min,q.depth_ppt,q.ingress_min,q.egress_min))
