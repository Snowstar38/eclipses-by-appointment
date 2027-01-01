"""Quick eclipses inside the light of the slow eclipsers: each star's stored light (store.py), its slow eclipses cut out, is searched for a box that repeats every 0.35-12 d.
STORE=file.pkl python3 inner_pairs.py fit.csv out.csv"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,pickle,numpy as np,pandas as pd,longfit as L
from multiprocessing import Pool
D={}
def flat(t,y,w=1.2):
    n=max(int(w*48)|1,9);z=np.lib.stride_tricks.sliding_window_view(np.pad(y,n//2,mode='edge'),n);return y/np.median(z,1)-1
def series(r,ev,w=1.2):
    T=[];Y=[]
    for f,v in D[r].items():
        t,Cv,P,ok,cr=v;a=Cv[r][0];g=ok&np.isfinite(a);k=np.ones(len(t),bool)
        for e in ev.itertuples():
            if e.f==f: k&=np.abs(t-e.t_raw)>.62*e.w_h/24
        gap=np.r_[True,np.diff(t)>.3]
        g&=k&~gap&~np.roll(gap,1);
        if g.sum()<200: continue
        x=flat(t[g],a[g],w);s=max(L.rstd(x),1e-5);i=x<3*s;T.append(t[g][i]);Y.append(x[i]/s)
    return (np.concatenate(T),np.concatenate(Y)) if T else (np.zeros(0),np.zeros(0))
def search(t,y):
    span=t[-1]-t[0];best=(0,)
    # sector by sector power, added, so that a coarse step in period will do
    sec=np.cumsum(np.r_[0,np.diff(t)>20]);B=[]
    P=1/np.arange(1/12.,1/.35,.0012);S=np.zeros(len(P))
    for s in np.unique(sec):
        i=sec==s;ts,ys=t[i]-t[i][0],y[i]
        for j,p in enumerate(P):
            nb=max(int(round(p/.08)),8);b=((ts/p)%1*nb).astype(int);n=np.bincount(b,minlength=nb);z=-np.bincount(b,ys,minlength=nb);z2=z+np.roll(z,-1);n2=n+np.roll(n,-1);q=np.where(n>2,z/np.sqrt(np.maximum(n,1)),0).max();q2=np.where(n2>4,z2/np.sqrt(np.maximum(n2,1)),0).max();S[j]+=max(q,q2)**2
    S/=len(np.unique(sec));m=np.array([np.median(S[max(0,j-60):j+61]) for j in range(0,len(P),20)]);m=np.interp(np.arange(len(P)),np.arange(0,len(P),20),m);R=S/m;j=R.argmax();return P[j],S[j],R[j],len(np.unique(sec))
def one(a):
    r,ev=a;t,y=series(r,ev)
    if len(t)<400: return (r,np.nan,0,0,0,0)
    p,s,q,n=search(t,y);i=sorted([0]);return (r,p,s,q,n,np.percentile(y,1))
if __name__=='__main__':
    for (r,f),v in pickle.load(open(os.path.expanduser(os.environ['STORE']),'rb')).items(): D.setdefault(r,{})[f]=v
    e=pd.read_csv(sys.argv[1]);J=[(r,g) for r,g in e.groupby('row') if r in D]
    with Pool(4) as p: X=p.map(one,J,chunksize=4)
    d=pd.DataFrame(X,columns='row Pin power over sectors p1'.split()).sort_values('over',ascending=False);d.to_csv(sys.argv[2],index=False);print(d.head(60).round(3).to_string())
