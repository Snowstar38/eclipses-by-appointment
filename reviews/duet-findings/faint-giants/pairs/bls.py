"""Dips that repeat every 0.38-9 d: a box search in each sector by itself, summed over the sectors at each period (so a swinging clock does no harm): bls.csv"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,glob,time,numpy as np,pandas as pd,numba
from concurrent.futures import ProcessPoolExecutor
W=os.path.expanduser(os.environ.get('GP','~/.cache/duet-giant-pairs/A'))+'/';FR=np.arange(1/9.,2.6,.001);NB=100
@numba.njit(cache=True,fastmath=True)
def detr(t,f,w):
    """light over a running median of +-w days, breaks at gaps left alone"""
    n=len(t);o=np.empty(n);a=0;b=0
    for i in range(n):
        while t[a]<t[i]-w: a+=1
        while b<n and t[b]<=t[i]+w: b+=1
        o[i]=np.median(f[a:b])
    return o
@numba.njit(cache=True,fastmath=True)
def bls(t,y,FR,NB,WD):
    """y: light over noise, mean 0; returns for each frequency the best box's dchi2, its phase and width"""
    m=len(FR);S=np.zeros(m);ph=np.zeros(m);wd=np.zeros(m);n=len(t);T=(y*0+1).sum()
    for k in range(m):
        s=np.zeros(2*NB);c=np.zeros(2*NB);f=FR[k]
        for i in range(n):
            x=t[i]*f;j=int((x-np.floor(x))*NB)
            if j==NB: j=0
            s[j]+=y[i];c[j]+=1
        s[NB:]=s[:NB];c[NB:]=c[:NB];best=0.
        for w in WD:
            a=s[:w].sum();b=c[:w].sum()
            for j in range(NB):
                if a<0 and b>=3 and b<.5*n:
                    q=a*a/b*n/(n-b)
                    if q>best: best=q;ph[k]=(j+.5*w)/NB;wd[k]=w
                a+=s[j+w]-s[j];b+=c[j+w]-c[j]
        S[k]=best
    return S,ph,wd
WD=np.array([3,5,8,12])
def clean(t,f,w=.75):
    g=np.isfinite(f);t=t[g];f=f[g]
    if len(t)<150: return None
    m=np.median(f)
    if not m>0: return None
    f=np.where(f>.05*m,f,np.nan);g=np.isfinite(f);t=t[g];f=f[g]
    r=f/detr(t,f.astype(float),w)-1;r[~np.isfinite(r)]=0;br=np.flatnonzero(np.diff(t)>.5);e=np.r_[t[0],t[br],t[br+1],t[-1]];u=np.min(np.abs(t[:,None]-e),1)>.3
    s=1.4826*np.median(np.abs(r[u]-np.median(r[u])));u&=(r<4*s)
    return t[u],r[u],s
def star(a):
    i,L=a;tot=np.zeros(len(FR));n=0;sd=[];one=[]
    for s,t,f in L:
        c=clean(t,f)
        if c is None: continue
        t,r,sg=c;y=np.clip(r/sg,-12,4);y=y-y.mean();y/=max(1.,1.)
        S,ph,wd=bls(t,y,FR,NB,WD);md=np.median(S);S=S/max(md/6.,1.);tot+=S;n+=1;sd.append(sg);one.append(S.max())
    if not n: return None
    # running median over frequency
    k=101;p=np.pad(tot,k//2,mode='reflect');b=np.median(np.lib.stride_tricks.sliding_window_view(p,k),1);z=(tot-b);sc=1.4826*np.median(np.abs(z));j=int(np.argmax(z));zz=z/sc
    v=np.abs(FR/FR[j]-1)>.02;ot=np.ones(len(FR),bool)
    for h in(1,2,3,.5,1/3,1.5,2/3): ot&=np.abs(FR/(FR[j]*h)-1)>.015
    return dict(source_id=i,n=n,sd=np.median(sd),f=FR[j],P=1/FR[j],z=zz[j],excess=z[j],per=z[j]/n,second=zz[ot].max(),one=max(one))
def shard(fn):
    d=np.load(fn);e=np.r_[0,np.cumsum(d['n'])];G={}
    t,k=d['t'],d['k'].astype(float)
    for j,(i,s) in enumerate(zip(d['id'],d['s'])): G.setdefault(int(i),[]).append((int(s),t[e[j]:e[j+1]],k[e[j]:e[j+1]]))
    return [x for x in map(star,G.items()) if x]
if __name__=='__main__':
    F=sorted(glob.glob(W+'lc/[0-9]*.npz'));t=time.time();O=[]
    with ProcessPoolExecutor(4) as p:
        for x in p.map(shard,F): O+=x
    pd.DataFrame(O).to_csv(W+'bls.csv',index=False);print(len(O),time.time()-t)
