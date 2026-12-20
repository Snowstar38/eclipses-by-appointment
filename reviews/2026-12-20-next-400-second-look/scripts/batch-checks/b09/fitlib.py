import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b09')
from lib import *
def trap(x,T14,fin):
    half=T14/2; flat=half*fin
    a=np.abs(x); out=np.zeros_like(a)
    out[a<=flat]=1.0
    r=(a>flat)&(a<half)
    out[r]=(half-a[r])/max(half-flat,1e-9)
    return out
def fit_event(t,y,tc0,T14s,fins,win,dtmax,step=0.5/1440,sig=None,linear=True):
    """fit depth, tc, T14, fin + local line. returns dict."""
    m=np.abs(t-tc0)<win
    x=t[m]-tc0; yy=y[m]
    if m.sum()<8: return None
    best=None
    grid=np.arange(-dtmax,dtmax+1e-9,step)
    for T14 in T14s:
        for fin in fins:
            chis=np.empty(len(grid)); amps=np.empty(len(grid))
            for i,dt in enumerate(grid):
                cols=[np.ones_like(x)]
                if linear: cols.append(x)
                cols.append(-trap(x-dt,T14,fin))
                M=np.vstack(cols).T
                c,*_=np.linalg.lstsq(M,yy,rcond=None)
                chis[i]=((yy-M@c)**2).sum(); amps[i]=c[-1]
            j=int(np.argmin(chis))
            if best is None or chis[j]<best['chi']:
                best=dict(chi=chis[j],T14=T14,fin=fin,j=j,chis=chis.copy(),amp=amps[j])
    chis=best['chis']; j=best['j']
    dof=max(m.sum()-5,1)
    s2=best['chi']/dof if sig is None else max(sig**2,best['chi']/dof)
    # error from chi2 curve: where chi2 rises by s2
    if 0<j<len(grid)-1:
        a,b,c=chis[j-1],chis[j],chis[j+1]
        den=a-2*b+c
        dt=grid[j]-0.5*(c-a)/den*step if den>0 else grid[j]
        lo=np.where(chis[:j]>b+s2)[0]; hi=np.where(chis[j:]>b+s2)[0]
        e1=(grid[j]-grid[lo[-1]]) if len(lo) else np.nan
        e2=(grid[j+hi[0]]-grid[j]) if len(hi) else np.nan
        et=np.nanmean([e1,e2])
        if not np.isfinite(et) or et<step: et=math.sqrt(2*s2/(den/step**2)) if den>0 else np.nan
        edge=False
    else:
        dt=grid[j]; et=np.nan; edge=True
    inn=np.abs(x-dt)<best['T14']/2
    eamp=math.sqrt(s2/max(inn.sum(),1))*1.3
    return dict(tc=tc0+dt,et=et,depth=best['amp'],edepth=eamp,T14=best['T14'],fin=best['fin'],n=int(m.sum()),nin=int(inn.sum()),edge=edge,rms=math.sqrt(best['chi']/dof))
