import numpy as np, json, csv, math, sys
from numpy.lib.stride_tricks import sliding_window_view
ROOT='/home/user/eclipses-by-appointment/reviews/2026-12-20-next-400'
_Q=None
def queue():
    global _Q
    if _Q is None:
        with open(ROOT+'/queue.csv',encoding='utf-8-sig') as f: _Q={r['tic']:r for r in csv.DictReader(f)}
    return _Q
_O=None
def orbit(tic):
    global _O
    if _O is None:
        with open(ROOT+'/orbits/orbit-inputs.csv',encoding='utf-8-sig') as f: _O={r['tic']:r for r in csv.DictReader(f)}
    return _O[tic]
def load(tic):
    b=queue()[tic]['batch']
    z=np.load(f'{ROOT}/curves/{b}.npz',allow_pickle=False)
    t=z[tic+'_t'].astype(float); f=z[tic+'_f'].astype(float); s=z[tic+'_s'].astype(int); g=z[tic+'_g'].astype(int)
    ok=np.isfinite(t)&np.isfinite(f); t,f,s,g=t[ok],f[ok],s[ok],g[ok]
    o=np.argsort(t); return t[o],f[o],s[o],g[o]
def wrap(x): return (x+0.5)%1-0.5
def mad(x):
    x=x[np.isfinite(x)]; return 1.4826*np.median(np.abs(x-np.median(x)))
def runmed(t,f,seg,win_d,mask=None):
    cad=np.median(np.diff(t)); k=int(round(win_d/cad))|1
    trend=np.full(len(f),np.nan); ff=f.copy()
    if mask is not None: ff[mask]=np.nan
    for sid in np.unique(seg):
        i=np.where(seg==sid)[0]; x=ff[i]
        if len(x)<8: trend[i]=np.nanmedian(x) if np.isfinite(x).any() else 1; continue
        kk=max(min(k,len(x)//2*2-1),3); h=kk//2
        pad=np.concatenate([x[h:0:-1],x,x[-2:-h-2:-1]])
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter('ignore'); m=np.nanmedian(sliding_window_view(pad,kk),axis=1)
        bad=~np.isfinite(m)
        if bad.all(): m[:]=np.nanmedian(f[i])
        elif bad.any(): m[bad]=np.interp(np.where(bad)[0],np.where(~bad)[0],m[~bad])
        trend[i]=m
    return trend
def binfold(ph,y,nb,lo=0.0,hi=1.0):
    idx=np.floor((ph-lo)/(hi-lo)*nb).astype(int); ok=(idx>=0)&(idx<nb)
    s=np.bincount(idx[ok],y[ok],nb); c=np.bincount(idx[ok],minlength=nb)
    with np.errstate(all='ignore'): return np.where(c>0,s/c,np.nan),c
def pr(a,fmt='%.1f'): return ' '.join('-' if not np.isfinite(v) else fmt%v for v in a)
def conj(tic):
    """Gaia conjunction times A,B (BTJD) and errors ignored"""
    o=orbit(tic); P=float(o['period']); e=float(o['eccentricity']); om=np.deg2rad(float(o['arg_periastron'])); Tp=float(o['t_periastron'])+936.875
    out={}
    for s,v0 in (('A',np.pi/2),('B',3*np.pi/2)):
        v=v0-om; E=2*np.arctan2(np.sqrt(1-e)*np.sin(v/2),np.sqrt(1+e)*np.cos(v/2))
        out[s]=Tp+((E-e*np.sin(E))/(2*np.pi)%1)*P
    return P,e,np.rad2deg(om),Tp,out
def lsq_sin(t,y,freqs):
    cols=[np.ones_like(t)]
    for f in freqs: cols+= [np.cos(2*np.pi*f*t),np.sin(2*np.pi*f*t)]
    A=np.vstack(cols).T; c,*_=np.linalg.lstsq(A,y,rcond=None); return c,A@c
def periodogram(t,y,fmin,fmax,n):
    fr=np.linspace(fmin,fmax,n); p=np.empty(n); y=y-y.mean()
    for i,f in enumerate(fr):
        c=np.cos(2*np.pi*f*t); s=np.sin(2*np.pi*f*t)
        p[i]=((y@c)**2/(c@c)+(y@s)**2/(s@s))
    return fr,p/ (y@y)
def seglin(t,f,seg):
    """divide by per-segment linear fit (robust-ish)"""
    y=np.empty_like(f)
    for sid in np.unique(seg):
        i=seg==sid; tt=t[i]-t[i].mean()
        c=np.polyfit(tt,f[i],1) if i.sum()>10 else [0,np.median(f[i])]
        y[i]=f[i]/np.polyval(c,tt)-1
    return y
def time_event(t,y,tn,tmpl_x,tmpl_y,win,dmax,step=0.5/1440,order=1):
    """fit y ~ poly + a*template(x-dt); returns dt, err, amp, eamp, n"""
    m=np.abs(t-tn)<win
    if m.sum()<8: return None
    x=t[m]-tn; yy=y[m]
    grid=np.arange(-dmax,dmax+1e-9,step); chis=[]; amps=[]
    for dt in grid:
        tm=np.interp(x-dt,tmpl_x,tmpl_y,left=0,right=0)
        M=np.vstack([x**k for k in range(order+1)]+[tm]).T
        c,*_=np.linalg.lstsq(M,yy,rcond=None); chis.append(((yy-M@c)**2).sum()); amps.append(c[-1])
    chis=np.array(chis); j=int(np.argmin(chis))
    if j==0 or j==len(grid)-1: return dict(dt=grid[j],et=np.nan,amp=amps[j],n=int(m.sum()),edge=True)
    dof=max(len(x)-order-3,1); s2=chis[j]/dof
    a,b,c=chis[j-1],chis[j],chis[j+1]; curv=(a-2*b+c)/step**2
    dt=grid[j]-0.5*(c-a)/(a-2*b+c)*step
    et=math.sqrt(2*s2/curv) if curv>0 else np.nan
    return dict(dt=dt,et=et,amp=amps[j],n=int(m.sum()),edge=False,rms=math.sqrt(s2))
def template(t,y,P,T0,halfw,nb=60):
    ph=wrap((t-T0)/P)*P; m=np.abs(ph)<halfw
    prof,c=binfold(ph[m],y[m],nb,-halfw,halfw)
    x=-halfw+(np.arange(nb)+0.5)*2*halfw/nb
    ok=np.isfinite(prof); return x[ok],prof[ok]
