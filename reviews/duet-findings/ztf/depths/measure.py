"""Does an eclipse keep its depth in ZTF, 2018-2024?  For each row in fetch.py's cache: the ephemeris the reviews used, ZTF's points
folded, object by object normalised (median of 120 d around, out of eclipse) with two harmonics of the orbit removed, and a trapezoid fitted to all years at once: depth per
band, T14 (0.6-1.5 of the tabled one), ingress share, a clock shift and a period correction within the clock's own room. Then the same with
the depth sloping linearly in time, and season by season.  Errors come from the scatter out of eclipse (0.6-sigma-clipped MAD per object) and are
scaled up by the fit's own chi2 where that is over 1.
Run from the repository root:  python3 reviews/duet-findings/ztf/depths/measure.py > reviews/duet-findings/ztf/depths/measure-output.txt   (writes depths.csv; about a minute)"""
import os,sys,glob,numpy as np,pandas as pd
from multiprocessing import Pool
os.environ['OMP_NUM_THREADS']='1'
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(H,'..','..','second-eclipsers')); import search as S
C=os.path.expanduser('~/.cache/duet-ztf/'); cat=pd.read_csv('catalogue/systems-table.csv',low_memory=False).set_index('row_id'); E=S.ephem()
def trap(d,T,q):
    """unit-depth trapezoid; d days from mid, T first to last contact, q ingress share of T/2"""
    return np.clip((T/2-np.abs(d))/(q*T/2),0,1)
def num(v):
    try: return float(v)
    except (TypeError,ValueError): return np.nan
def prep(row):
    c=cat.loc[row]; e=E.get(int(c.tic)); f=C+row+'.npz'
    if e is None or not os.path.exists(f): return None
    P,T0,dur,sp=e; T=num(c.primary_duration_h); T=(T if T==T and T>0 else dur)/24
    if not (np.isfinite(P) and np.isfinite(T0) and T==T and T>0): return None
    z=np.load(f); t,b,m,o=(z[k] for k in ('t','band','mag','obj'))
    k=np.isfinite(t)&np.isfinite(m)&(m>5)&(m<25); t,b,m,o=t[k],b[k],m[k],o[k]
    if len(t)<80: return None
    ph=((t-T0)/P+.5)%1-.5; sp=sp if sp==sp and .02<abs(sp)<.98 else .5; ps=((t-T0)/P-sp+.5)%1-.5
    near=np.abs(ph)*P<.9*T; sec=np.abs(ps)*P<.9*T; y=np.full(len(t),np.nan); s=np.full(len(t),np.nan)
    for q in np.unique(o):
        k=o==q; g=k&~near&~sec
        if g.sum()<30: continue
        r=m[k]-np.median(m[g]); tt=t[k]; gg=g[k]; hh=ph[k]
        A=lambda x,u: np.c_[np.ones(len(x)),np.cos(2*np.pi*x),np.sin(2*np.pi*x),np.cos(4*np.pi*x),np.sin(4*np.pi*x)]
        w=gg&(np.abs(r)<5*1.4826*np.median(np.abs(r[gg]))+.01)
        if w.sum()<20: continue
        r=r-A(hh,0)@np.linalg.lstsq(A(hh[w],0),r[w],rcond=None)[0]
        base=np.array([np.median(r[u]) if (u:=gg&(np.abs(tt-x)<60)).sum()>5 else np.median(r[gg]) for x in tt]); r=r-base
        y[k]=1-10**(-.4*r); s[k]=max(1.4826*np.median(np.abs(r[gg]))*.921,.003)
    k=np.isfinite(y)&(s<.06); 
    return dict(P=P,T0=T0,T=T,t=t[k],y=y[k],s=s[k],b=b[k].astype(int),sec=sec[k],depth=num(c.primary_depth_ppt)/1000,ph=ph[k])
def solve(D,sh,dp,T,q,slope):
    n=np.round((D['t']-D['T0'])/D['P']); d=D['t']-D['T0']-n*D['P']-sh-dp*(D['t']-2459800+2457000); f=trap(d,T,q); X=[]
    B=np.unique(D['b'])
    for u in B: X.append(f*(D['b']==u))
    X=np.array(X).T; 
    c=np.linalg.lstsq(X/D['s'][:,None],D['y']/D['s'],rcond=None)[0]; M=X@c
    if slope:
        x=(D['t']-1800)/365.25; X2=np.c_[M,M*x]; W=X2/D['s'][:,None]; N=W.T@W
        if np.linalg.det(N)<=0: return None
        g=np.linalg.solve(N,W.T@(D['y']/D['s'])); V=np.linalg.inv(N); M=X2@g; return (((D['y']-M)/D['s'])**2).sum(),g,V,f,B,c
    return (((D['y']-M)/D['s'])**2).sum(),c,f,B
def work(row):
    D=prep(row)
    if D is None: return None
    k=(np.abs(D['ph'])*D['P']<1.6*D['T'])&~D['sec']&(np.abs(D['y'])<1.2)
    D={a:(v[k] if isinstance(v,np.ndarray) else v) for a,v in D.items()}
    if k.sum()<12: return None
    ine=np.abs(D['ph'])*D['P']<.4*D['T']
    if ine.sum()<5: return None
    best=None
    for T in D['T']*np.array([.7,.85,1,1.2,1.4]):
        for q in (.25,.6,1.):
            for sh in D['T']*np.linspace(-.35,.35,8):
                for dp in D['T']*np.linspace(-.3,.3,7)/1200:
                    r=solve(D,sh,dp,T,q,False)
                    if best is None or r[0]<best[0]: best=(r[0],sh,dp,T,q)
    chi0,sh,dp,T,q=best; base=((D['y']/D['s'])**2).sum(); r1=solve(D,sh,dp,T,q,True); r0=solve(D,sh,dp,T,q,False)
    if r1 is None: return None
    n=len(D['t']); sc=max(1,chi0/max(n-6,1)); chi1,g,V,f,B,c=r1; a=g[1]/g[0]; full=f>.5
    # slope relative to the depth at mid-data
    x0=(np.average(D['t'][full],weights=1/D['s'][full]**2)-1800)/365.25 if full.sum() else 0; mid=g[0]+g[1]*x0; es=np.sqrt(V[1,1]*sc)
    X2=np.c_[M0:=sum(c[i]*f*(D['b']==u) for i,u in enumerate(B)),M0*(D['t']-1800)/365.25]; u2=X2*((D['y']-X2@g)/D['s']**2)[:,None]; ni=np.unique(np.round(D['t']),return_inverse=True)[1]; Z=np.zeros((ni.max()+1,2)); np.add.at(Z,ni,u2); es=max(es,np.sqrt((V@(Z.T@Z)@V)[1,1]))   # nights as the unit
    out=dict(row=row,P=D['P'],tess_depth=D['depth']*1000,T14_h=T*24,n_near=n,n_deep=int(full.sum()),nights=len(np.unique(np.round(D['t'][full]))),chi2_none=base,chi2=chi0,dof=n-6,scale=sc,snr=np.sqrt(max(base-chi0,0)/sc),expected=np.sqrt(((f*D['depth']/D['s'])**2).sum()),slope=g[1]/mid if mid else np.nan,slope_err=es/abs(mid) if mid else np.nan,z=g[1]/es,shift_min=sh*1440,**{f'depth_{"gri"[u]}':1000*v for u,v in zip(B,c)})
    M=sum(c[i]*f*(D['b']==u) for i,u in enumerate(B)); yr=2018+(D['t']-1119.5)/365.25; se=[]
    for a0 in np.arange(2018,2025,1.):
        w=(yr>=a0)&(yr<a0+1)&(f>.3)
        if w.sum()>1: v=(M[w]**2/D['s'][w]**2).sum(); se.append(f'{a0:.0f}:{(M[w]*D["y"][w]/D["s"][w]**2).sum()/v:.2f}({np.sqrt(sc/v):.2f},{w.sum()})')
    out['seasons']=' '.join(se); return out
if __name__=='__main__':
    R=sorted(os.path.basename(f)[:-4] for f in glob.glob(C+'*.npz')); 
    with Pool(int(os.environ.get('NP','4'))) as p: O=[o for o in p.imap_unordered(work,R,chunksize=8) if o]
    d=pd.DataFrame(O).sort_values('row'); d.round(4).to_csv(os.path.join(H,'depths.csv'),index=False)
    g=d[d.snr>8]; print(len(R),'rows read;',len(d),'with points in eclipse;',len(g),'eclipses seen over 8 sigma')
    ok=g[(g.nights>=5)&(np.nanmin(g[['depth_g','depth_r']],axis=1)>.4*g.tess_depth)&(np.nanmax(g[['depth_g','depth_r']],axis=1)<3*g.tess_depth)&(g.scale<8)]; print(len(ok),'of them clean: five nights or more in eclipse, depths within 0.4-3 of TESS in both bands, scatter under 2.8 times the formal'); g=ok
    print('slope pulls of those: robust width %.2f, median %.2f'%(1.4826*np.median(np.abs(g.z-g.z.median())),g.z.median()))
    pd.set_option('display.width',250); print(g.reindex(g.z.abs().sort_values(ascending=False).index)[['row','P','tess_depth','depth_g','depth_r','n_deep','nights','scale','snr','slope','slope_err','z','seasons']].head(40).round(3).to_string(index=False))
