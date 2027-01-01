"""Two discs on one orbit, fitted to every eclipse of a slow pair at once.   pairfit.py TIC...
Free: period, date, e cos w, e sin w, the radii over the separation, the tilt, the small star's share of the light, the big star's limb darkening.  Each window keeps its own slope and drifts.
A star with one eclipse of each kind (TIC 93954286) has period and e cos w tied together: take the period from Gaia there."""
import sys,json,numpy as np,pandas as pd,longfit as L,eclfit as E
from multiprocessing import Pool
WIDE=False
RN=(np.arange(120)+.5)/120
def hidden(z,k,u1,u2):
    """share of a darkened disc of radius 1 hidden by a dark one of radius k whose centre is z away"""
    mu=np.sqrt(1-RN**2);I=(1-u1*(1-mu)-u2*(1-mu)**2)*RN;r=RN[None];z=np.maximum(z,1e-9)[:,None];c=(r*r+z*z-k*k)/(2*r*z);f=np.arccos(np.clip(c,-1,1))/np.pi;return (f*I).sum(1)/I.sum()
def model(t,p):
    P,T0,ec,es,rs,k,ci,l2,u1=p;e=np.hypot(ec,es);w=np.arctan2(es,ec);r1=rs/(1+k);nu0=np.pi/2-w;E0=2*np.arctan2(np.sqrt(1-e)*np.sin(nu0/2),np.sqrt(1+e)*np.cos(nu0/2));M=2*np.pi*(t-T0)/P+E0-e*np.sin(E0);X=M.copy()
    for _ in range(12): X=X-(X-e*np.sin(X)-M)/(1-e*np.cos(X))
    nu=2*np.arctan2(np.sqrt(1+e)*np.sin(X/2),np.sqrt(1-e)*np.cos(X/2));r=1-e*np.cos(X);th=nu+w;si=np.sqrt(1-ci*ci);d=r*np.sqrt(1-(np.sin(th)*si)**2);front=np.sin(th)>0   # front: the small star crosses the big one
    f=np.ones(len(t));i=front&(d<rs);f[i]-=(1-l2)*hidden(d[i]/r1,k,u1,.2)
    j=~front&(d<rs);f[j]-=l2*hidden(d[j]/(r1*k),1/k,.35,.2)
    return f
def load(r,ev):
    O=[]
    for x in ev.itertuples():
        t,Cv,P,ok,cr=E.frame(x.f);y=L.mend(Cv[r][0])[ok];T=t[ok];sh=E.L_delay(x.t_raw,r,cr);n=np.abs(T-x.t_raw)<x.w_h/48+1.8;u=(T-x.t_raw)/3;A=np.c_[np.ones(len(T)),u,P.T[ok]][n];Q=np.linalg.qr(A)[0];O.append((T[n]+sh,y[n],Q,L.rstd(np.diff(y[n]))/1.41))
    return O
def resid(p,D,sg):
    R=[]
    for (t,y,Q,h),s in zip(D,sg): d=(y-model(t,p));R.append((d-Q@(Q.T@d))/s)
    return np.concatenate(R)
LO=np.array([-9e9,-9e9,-.9,-.9,.005,.01,0,.0003,0.]);HI=np.array([9e9,9e9,.9,.9,.6,.99,.5,.9,1.])
def lm(p,D,sg,st,it=60):
    lam=1e-2;r=resid(p,D,sg);c=r@r
    for _ in range(it):
        J=np.array([(resid(np.clip(p+np.eye(len(p))[i]*st[i],LO,HI),D,sg)-r)/st[i] for i in range(len(p))]).T;A=J.T@J;g=J.T@r;im=False
        for _ in range(7):
            q=np.clip(p-np.linalg.solve(A+lam*np.diag(np.diag(A)+1e-12),g),LO,HI);r2=resid(q,D,sg);c2=r2@r2
            if c2<c: im=c-c2;p,r,c=q,r2,c2;lam=max(lam/5,1e-9);break
            lam*=6
        if im is False or im<1e-3*max(1,c/1e4): break
    return p,c,np.sqrt(np.diag(np.linalg.pinv(A))),len(r)
def fit(a):
    r,ev,P,Ttr,start=a;ev=ev[(ev.left>6)&(ev.right>6)];D=load(r,ev);sg=[max(d[3],2e-4) for d in D];tr=ev[ev.transit];tot=ev[~ev.transit];l2=float(tot.ppt.median()/1e3);dt=float(tr.ppt.median()/1e3);best=None
    w1,w2=tr.w_h.median()/24,tot.w_h.median()/24
    k0=np.sqrt(dt/(1-l2));GR=[(k0*a,b,c) for a in(.93,1.15) for b in(.3,.6) for c in(0.,)] if not WIDE else [(min(k0*a,.9),b,c) for a in(1.,1.7) for b in(.25,.65) for c in(-.3,0.,.3)]
    for k,ci,es0 in GR:
        if 1:
            x=(tot.t.iloc[0]-Ttr)/P%1;rs=np.pi*np.mean([w1,w2])/P;p=np.array([P,Ttr,np.pi/2*(x-.5),es0,rs*1.1*np.sqrt(1-es0*es0),k,ci*rs,l2,.55]);st=np.array([1e-5*P/50,.002,1e-4,1e-3,rs*1e-3,k*3e-3,rs*.01,l2*.003,.01]);q=lm(p,D,sg,st,30 if WIDE else 60)
            if best is None or q[1]<best[1]: best=q
    p,c,e,n=best;c2=c/n;sg=[s*np.sqrt(c2) for s in sg];p,c,e,n=lm(p,D,sg,st,20);e=e*1.5   # slow noise
    return r,p,e,c2,n,[len(d[0]) for d in D],D
def say(R):
    for r,p,e,c2,n,_,_ in R:
        P,T0,ec,es,rs,k,ci,l2,u1=p;r1=rs/(1+k);O=dict(row=r,chi2_n=round(c2,2),n=n);a1=4.2083*P**(2/3)   # separation of a pair of 1 Msun, in Rsun
        print(r[1:],'chi2/n %.2f of %d'%(c2,n),'| P %.5f+-%.5f T0 %.4f+-%.4f'%(P,e[0],T0,e[1]),'| e cos w %.5f+-%.5f e sin w %.3f+-%.3f'%(ec,e[2],es,e[3]),'| r1 %.5f r2 %.5f k %.4f+-%.4f sum %.5f+-%.5f'%(r1,r1*k,k,e[5],rs,e[4]),'| i %.2f b %.2f'%(np.degrees(np.arccos(ci)),ci/r1),'| l2 %.4f+-%.4f u1 %.2f'%(l2,e[7],u1),'| J %.3f'%(l2/(1-l2)/k**2),'| R1 %.2f R2 %.2f x M^(1/3)'%(r1*a1,r1*k*a1))
if __name__=='__main__':
    ev=pd.read_csv('ev2.csv');S={'Q396469340':(82.5946,3289.0205,'a'),'Q20423599':(70.75985,1495.8984,'a'),'Q146479013':(154.22618,4347.3508,'a'),'Q148994191':(170.73738,3704.9532,'a'),'Q93954286':(138.813,2246.8539,'a')}
    J=[]
    for r in(['Q'+x for x in sys.argv[1:]] or S): P,T,sd=S[r];g=ev[ev.row==r].copy();g['transit']=g.side==sd;J.append((r,g,P,T,None))
    with Pool(4) as p: R=p.map(fit,J,chunksize=1)
    say(R)
    import pickle;pickle.dump(R,open('pairfit.pkl','wb'))
