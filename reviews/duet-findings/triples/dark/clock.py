"""How wide is the hidden pair's own path?  Its eclipses come late when it is on the far side of the wide orbit: the swing in light-seconds is the path's size, whatever shines.  Gaia's wobble is the path of the light.
If the pair gives the light and the third body none, the two are equal; a third star's light makes Gaia's the smaller.  Each pair's eclipse times (../pull/times.csv.gz, times-fainter.csv.gz) against a straight clock, plus
light travel on DR4's orbit (size free) and the third star's pull on the pair (flat orbits, quadrupole; strength free: it gives the third body's share of the mass).   python3 clock.py  (1 min) -> clock.csv (SHIFT=0.25 or 0.12 first: the control on wrong dates, clock-control-*.csv)
  python3 clock.py times    eclipse times of the pairs R7661 on (QLP to sector 98, else TGLC) -> times-fainter.csv.gz (12 min)
sign: +1 if the pair moves as DR4's photocentre does, -1 against it (known only for rows with velocities, whose dates are the lit star's)."""
import os,sys,numpy as np,pandas as pd;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H,H+'../pull',H+'../turning'];import photometry as F,pull as U
from concurrent.futures import ProcessPoolExecutor
SH=float(os.environ.get('SHIFT','0'))      # SHIFT=0.25: the control, the same orbits on wrong dates
def cols(t,P,Tp,e,w,inc):
    M,E,v=U.kep(t,P,Tp,e);return (1-e*np.cos(E))*np.sin(v+w)*499.005/86400*np.sin(np.radians(inc)),v-M+e*np.sin(v)
def fit(X,y,e):
    u=np.ones(len(y))
    for _ in range(6): W=u/e;c=np.linalg.lstsq(X*W[:,None],y*W,rcond=None)[0];r=(y-X@c)/e;u=1/np.sqrt(1+(r/3)**2)
    return U.cost(r),c,np.sqrt(np.diag(np.linalg.pinv((X*(u/e)[:,None]).T@(X*(u/e)[:,None])))),r
def one(a):
    r,(R,two)=a;k_=np.isfinite(R[:,1:4]).all(1);R,two=R[k_],two[k_]
    if len(R)<6 or not np.isfinite([r.arg_periastron,r.arg_periastron_error,r.t_periastron_error,r.inclination,r.period_error,r.eccentricity_error]).all(): return
    n,t,e=R[:,1],R[:,2],np.hypot(R[:,3],.4/1440);T0=t[len(t)//2];n=n-np.round(np.median(n));y0=t-T0;c=np.polyfit(n,y0,1,w=1/e);y=y0-np.polyval(c,n);Z=np.c_[np.ones(len(n)),n]+0.
    if two.std()>0: Z=np.c_[Z,two]
    e=np.maximum(e,1e-4);c0,_,_,rr=fit(Z,y,e);ep=len(np.unique(np.round(t/60)));s0=max(1,1.05*np.median(abs(np.diff(rr))));e=e*s0;c0=fit(Z,y,e)[0];k=Z.shape[1];pc=.1592*r.period_days**2/r.period*(1-r.eccentricity**2)**-1.5*1440      # minutes per unit of mass share
    if ep<k+1: return
    g=np.random.default_rng(1);B=[]
    for i in range(80 if SH==0 else 40):
        z=g.normal(size=5)*(i>0);w=np.radians(r.arg_periastron+z[0]*r.arg_periastron_error);Tp=r.t_periastron_btjd+SH*r.period+(.9*z[0]+.44*z[1])*r.t_periastron_error;P=r.period+z[2]*r.period_error;ec=float(np.clip(r.eccentricity+z[3]*r.eccentricity_error,0,.95));L,Q=cols(t,P,Tp,ec,w,r.inclination)
        pull=pc*.45*3*max(ec,.1)>.3
        for sg in(1,-1):
            X=np.c_[Z,sg*L,Q] if pull else np.c_[Z,sg*L];q=fit(X,y,e);f=q[1][k+1]*1440/pc if pull else np.nan;fe=q[2][k+1]*1440/pc if pull else np.nan
            if pull and not -.0<=f<=.75:      # the pull held inside what a third star can do
                f=min(max(f,0.),.75);q=fit(np.c_[Z,sg*L],y-Q*f*pc/1440,e);fe=np.nan
            B.append((q[0]+(z**2).sum()*.5*0,sg,q[1][k],q[2][k],f,fe,P,ec,(z[:4]**2).sum()))
    B=np.array(B);O=dict(review_id=r.name,times=len(t),epochs=ep,straight=c0,scale=s0)
    for sg,nm in((1,'with'),(-1,'against')):
        x=B[(B[:,1]==sg)&(B[:,2]>0)]
        if not len(x): O[nm]=np.nan;continue
        w=np.exp(-.5*(x[:,0]-x[:,0].min()));m=(w*x[:,2]).sum()/w.sum();O.update({nm:x[:,0].min(),nm+'_au':m,nm+'_err':np.hypot(np.sqrt((w*(x[:,2]-m)**2).sum()/w.sum()),x[x[:,0].argmin(),3]),nm+'_share':x[x[:,0].argmin(),4],nm+'_share_err':x[x[:,0].argmin(),5]})
    return O
def times():
    import sweep as W;d=F.hosts();h=pd.read_csv(H+'../../../2026-12-29-fainter-pairs/host-stars.csv',low_memory=False).set_index('review_id');d=d[d.index.isin(h.index)&(d.significance>15)&(d.period<2600)&(d.period_ratio>3)&(d.depth_ppt>8)];d=d.rename_axis('review_id').reset_index();print(len(d),flush=True);J=W.looks(d)
    with ProcessPoolExecutor(3) as p: D={t:v for t,w,v in p.map(W.star,[(int(r.tic),int(r.gaia_dr3),J.get(int(r.tic),[])) for r in d.itertuples()],chunksize=6)}
    d=d.set_index('tic');Q=[(int(t),{s:v[s] for s in sorted(v)[::max(1,-(-len(v)//12))]},d.loc[t]) for t,v in D.items() if len(v)>=2];print('light of',len(Q),flush=True)
    with ProcessPoolExecutor(3) as p: L=[x for x in p.map(U.timed,Q,chunksize=2) if x is not None]
    x=pd.DataFrame(np.concatenate(L),columns='tic second sector cycle btjd err_d depth chi2'.split()).astype(dict(tic=int,second=int,sector=int));import clock_faults as CF;x=CF.mend(x);x.sort_values(['tic','second','btjd']).round(dict(cycle=4,btjd=5,err_d=6,depth=5,chi2=2)).to_csv(H+'times-fainter.csv.gz',index=False,compression=dict(method='gzip',mtime=0));print(len(x),x.tic.nunique())
if __name__=='__main__':
    if sys.argv[1:]==['times']: times();sys.exit()
    T=pd.concat([pd.read_csv(f) for f in(H+'../pull/times.csv.gz',H+'times-fainter.csv.gz',H+'times-new.csv.gz') if os.path.exists(f)]);C='sector cycle btjd err_d depth chi2'.split();Z={t:U.prep(*(g[g.second==i][C].values for i in(0,1))) for t,g in T.groupby('tic')};d=F.hosts();d=d[d.solution_type!='SB1'].sort_values('significance',ascending=False);d=d[~d.index.duplicated()]
    J=[(r,Z[int(r.tic)]) for _,r in d.iterrows() if Z.get(int(r.tic)) is not None and len(Z[int(r.tic)][0])>5]
    with ProcessPoolExecutor(4) as p: O=[x for x in p.map(one,J,chunksize=4) if x]
    x=pd.DataFrame(O).set_index('review_id');x['a0']=d.semi_major_axis/d.parallax;x['a0_err']=x.a0*np.hypot(d.semi_major_axis_error/d.semi_major_axis,(d.parallax_error/d.parallax).fillna(.01));x=x.join(d[['tic','tier','period_days','period','eccentricity','inclination','significance','solution_type','depth_ppt','secondary_depth_ppt','dr4_K1']]);x.reset_index().round(4).to_csv(H+('clock.csv' if SH==0 else 'clock-control-%g.csv'%SH),index=False,lineterminator='\n');print(len(J),len(x))
