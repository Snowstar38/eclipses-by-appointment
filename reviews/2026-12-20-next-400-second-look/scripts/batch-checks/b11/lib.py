import numpy as np, json, sys
from numpy.lib.stride_tricks import sliding_window_view
ROOT='/home/user/eclipses-by-appointment/reviews/2026-12-20-next-400'
def load(batch,tic):
    z=np.load(f'{ROOT}/curves/{batch}.npz',allow_pickle=False)
    t=z[tic+'_t'].astype(float);f=z[tic+'_f'].astype(float);s=z[tic+'_s'].astype(int);g=z[tic+'_g'].astype(int)
    ok=np.isfinite(t)&np.isfinite(f);t,f,s,g=t[ok],f[ok],s[ok],g[ok]
    o=np.argsort(t);return t[o],f[o],s[o],g[o]
def wrap(x): return (x+0.5)%1-0.5
def mad(x):
    x=x[np.isfinite(x)];return 1.4826*np.median(np.abs(x-np.median(x)))
def runmed(t,f,seg,width_d,mask=None):
    tr=np.full(len(f),np.nan);ff=f.copy()
    if mask is not None: ff[mask]=np.nan
    cad=np.median(np.diff(t))
    for sid in np.unique(seg):
        i=np.where(seg==sid)[0];x=ff[i]
        k=int(round(width_d/cad))|1;k=max(3,min(k,len(x)//2*2-1))
        if len(x)<8: tr[i]=np.nanmedian(x);continue
        h=k//2;pad=np.concatenate([x[h:0:-1],x,x[-2:-h-2:-1]])
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter('ignore');m=np.nanmedian(sliding_window_view(pad,k),axis=1)
        bad=~np.isfinite(m)
        if bad.all(): m[:]=np.nanmedian(f[i])
        elif bad.any(): m[bad]=np.interp(np.where(bad)[0],np.where(~bad)[0],m[~bad])
        tr[i]=m
    return tr
def fold(t,y,P,T0,nb=50,lo=-0.5,hi=0.5):
    ph=wrap((t-T0)/P);idx=np.floor((ph-lo)/(hi-lo)*nb).astype(int);ok=(idx>=0)&(idx<nb)
    s=np.bincount(idx[ok],y[ok],nb);c=np.bincount(idx[ok],minlength=nb)
    with np.errstate(all='ignore'): m=s/c
    cen=lo+(np.arange(nb)+0.5)*(hi-lo)/nb
    return cen,m,c
def pr(cen,m,c=None,scale=1e3,fmt='{:+.3f}:{:.1f}'):
    print(' '.join(fmt.format(a,b*scale) for a,b in zip(cen,m)))
def secinfo(t,s,g):
    for sec in np.unique(s):
        i=s==sec
        print(f's{sec}: n={i.sum()} t={t[i].min():.3f}-{t[i].max():.3f} cad={np.median(np.diff(t[i]))*1440:.1f}min segs={np.unique(g[i])}')
def window(t,y,tc,half,step=None):
    m=np.abs(t-tc)<half
    return t[m],y[m]
def binned(t,y,w):
    if len(t)==0: return np.array([]),np.array([])
    b=np.floor((t-t[0])/w).astype(int);u=np.unique(b)
    return np.array([t[b==k].mean() for k in u]),np.array([y[b==k].mean() for k in u])
def harm_per_sector(t,y,s,P,T0,nh=3,mask=None):
    """fit and remove harmonics per sector; returns residual"""
    out=np.zeros_like(y)
    for sec in np.unique(s):
        i=s==sec;ph=(t[i]-T0)/P
        cols=[np.ones(i.sum()),t[i]-t[i].mean()]
        for k in range(1,nh+1): cols+=[np.cos(2*np.pi*k*ph),np.sin(2*np.pi*k*ph)]
        A=np.vstack(cols).T
        mm=np.ones(i.sum(),bool) if mask is None else ~mask[i]
        cf,*_=np.linalg.lstsq(A[mm],y[i][mm],rcond=None)
        out[i]=y[i]-A@cf
    return out
