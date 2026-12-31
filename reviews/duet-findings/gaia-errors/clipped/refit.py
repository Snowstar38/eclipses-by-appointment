"""Do the velocities that Gaia DR4 leaves out of its orbits (outlier_status 8) belong to them?  Every epoch-velocity file in the repository: an orbit is fitted to the kept epochs and the left-out ones are set against it.
python3 refit.py > refit-output.txt   -> refit.csv   (30 s on 4 cores)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import glob,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__))+'/';ROOT=H+'../../../../'
c=pd.read_csv(ROOT+'catalogue/systems-table.csv',dtype=str).set_index('gaia_dr3_source_id')
def files():
    R={}
    for f in sorted(glob.glob(ROOT+'reviews/**/*.csv',recursive=True)):
        with open(f,errors='replace') as h: l=h.readline()
        if not all(k in l for k in('outlier_status','radial_velocity_error','obs_time_rv','source_id')): continue
        d=pd.read_csv(f)
        for s,g in d.groupby('source_id'):
            g=g[g.rv_validity_flag.astype(str).str.lower().isin(['true','1','t'])&g.radial_velocity.notna()]
            if s not in R and len(g)>=8: R[s]=g[['obs_time_rv','radial_velocity','radial_velocity_error','outlier_status']]
    v=pd.read_csv(H+'../../triples/r5081/velocities.csv');R[5007910568394356992]=pd.DataFrame(dict(obs_time_rv=v.btjd+1802.5,radial_velocity=v.rv,radial_velocity_error=v.err,outlier_status=v.clipped*8));return R
def kep(M,e):
    M=(M+np.pi)%(2*np.pi)-np.pi;E=M+e*np.sin(M)
    for _ in range(25): E=E-np.clip((E-e*np.sin(E)-M)/(1-e*np.cos(E)),-.6,.6)
    return 2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2))
def fit(t,v,s,P0,dP):
    best=None;PP=np.linspace(P0-dP,P0+dP,9) if dP else [P0]
    def one(P,e,ph):
        nu=kep(2*np.pi*((t-t0)/P-ph),e);A=np.c_[np.ones(len(t)),np.cos(nu),np.sin(nu)]/s[:,None];q,*_=np.linalg.lstsq(A,v/s,rcond=None);return ((v/s-A@q)**2).sum(),q
    t0=t.mean()
    for P in PP:
        for e in (0,.1,.2,.3,.4,.5,.6,.65,.7,.75,.8,.85):
            for ph in np.arange(0,1,.02 if e>.5 else .05):
                x,q=one(P,e,ph)
                if best is None or x<best[0]: best=(x,P,e,ph,q)
                if e==0: break
    st=np.array([dP/8 if dP else 0,.03,.01])
    for it in range(60):
        b0=best[0]
        for d in np.vstack([np.eye(3),-np.eye(3),np.random.default_rng(it).normal(size=(10,3))]):
            P,e,ph=np.array(best[1:4])+d*st
            if not 0<=e<.95 or (dP and abs(P-P0)>dP): continue
            x,q=one(P,e,ph)
            if x<best[0]: best=(x,P,e,ph,q)
        if best[0]>b0-1e-3: st=st/1.7
    x,P,e,ph,q=best;return x,P,e,np.hypot(q[1],q[2]),q,ph,t0
def job(a):
    s,g=a;g=g.copy();cl=(g.outlier_status==8).values;r=c.loc[str(s)] if str(s) in c.index else None
    if r is not None and isinstance(r,pd.DataFrame): r=r.iloc[0]
    P=float(r.gaia_orbit_period_d) if r is not None and r.gaia_orbit_period_d==r.gaia_orbit_period_d else np.nan
    if P!=P: P=float(r.eclipse_period_d) if r is not None and r.eclipse_period_d==r.eclipse_period_d else np.nan
    if P!=P: return None
    use=(g.outlier_status==0).values|cl;g=g[use];cl=cl[use];t,v,er=g.obs_time_rv.values-1802.5,g.radial_velocity.values,g.radial_velocity_error.values;dP=P*P/1700*.05
    a_=fit(t[~cl],v[~cl],er[~cl],P,dP);b_=fit(t,v,er,P,dP);nu=kep(2*np.pi*((t-a_[6])/a_[1]-a_[5]),a_[2]);pr=np.c_[np.ones(len(t)),np.cos(nu),np.sin(nu)]@a_[4];d=(v-pr)/er
    return dict(row=r.row_id,src=s,P=P,n=len(t),nclip=cl.sum(),x_keep=a_[0],e_keep=a_[2],K_keep=a_[3],x_all=b_[0],e_all=b_[2],K_all=b_[3],off=np.round(d[cl],1).tolist(),gaiaK=r.gaia_K1_kms,gaiae=r.gaia_eccentricity)
if __name__=='__main__':
    from multiprocessing import Pool
    R=files();J=[(s,g) for s,g in R.items() if (g.outlier_status==8).any() and (g.outlier_status==0).sum()>=8]
    with Pool(4) as p: O=[o for o in p.imap(job,J) if o]
    d=pd.DataFrame(O);d['good']=(d.x_keep/(d.n-d.nclip-5)<3)&(d.e_keep<.9)&(d.K_keep>10)
    d.round(3).to_csv(H+'refit.csv',index=False);print(len(R),'stars with 8 or more good epochs,',len(J),'of them with some left out; a sound orbit from the kept ones in',d.good.sum())
    g=d[d.good];z=np.concatenate([np.atleast_1d(x) for x in g.off]);w=np.concatenate([[r]*len(x) for r,x in zip(g.row,g.off)]);print('left-out epochs of these:',len(z),'; within 2 sigma',(abs(z)<2).sum(),', within 3',(abs(z)<3).sum(),'; the others:',[(a,b) for a,b in zip(w,z) if abs(b)>=3])
    for _,r in g.iterrows(): print(f'{r.row:6s} P {r.P:9.3f}  left out {r.nclip:2d} of {r.n:2d}  e {r.e_keep:.3f} -> {r.e_all:.3f}  K {r.K_keep:.2f} -> {r.K_all:.2f}  chi2 {r.x_keep:.1f} -> {r.x_all:.1f}  off by {r.off} sigma')
