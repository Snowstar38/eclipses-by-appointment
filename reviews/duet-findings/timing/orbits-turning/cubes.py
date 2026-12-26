"""The same interval in TESS's 2025-26 full-frame cubes (sectors 99-111), which no fit in fit_ecc.py or turning.py has seen: triples/cube_light.py's photometry, light-travel/fit.py's shifts, each row's
template and ephemeris from stars.csv.  Rows: those of turning.csv with a predicted relativistic drift over 0.03 min/yr or a drift off zero by 4 sigma, and an error under 0.4 min/yr.
Run from the repository root:  python3 reviews/duet-findings/timing/orbits-turning/cubes.py   (after turning.py; network; writes cube-sectors.csv)"""
import os,sys,warnings;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H+'../light-travel',H+'../../triples',H+'../../long-orbits',H+'..',H+'../../ffi-pixels',H+'../../novelty']
from fit import *
from concurrent.futures import ProcessPoolExecutor
H=os.path.dirname(os.path.abspath(__file__))+'/';warnings.filterwarnings('ignore')
C=pd.read_csv(H+'../../../../catalogue/systems-table.csv',low_memory=False).set_index('row_id');o=pd.read_csv(H+'turning.csv').set_index('row_id');E=pd.read_csv(H+'stars.csv').set_index('row_id');A=pd.read_csv(H+'../light-travel/stars.csv').set_index('row_id');S=pd.read_csv(H+'../light-travel/sample.csv').set_index('row_id')
def job(a):
    r,s=a;x=o.loc[r]
    try:
        import cube_light as CL;v=CL.one(('x',int(x.tic),C.ra_deg[r],C.dec_deg[r],s))
        if v is None: return None
        t,y=np.asarray(v[1],float),np.asarray(v[2],float);k=np.isfinite(t)&np.isfinite(y);t,y=t[k],y[k];y=y/np.median(y)
        if len(t)<300: return None
        if x.set=='eccentric': T0,ph=E['T0'][r],None
        else: T0,ph=None,None
        L=[(s,t,y,np.median(np.diff(t)))];P=x.P
        if x.set=='eccentric': T0=E['T0'][r];ph=E.phase[r]
        else:
            z=pd.read_csv(H+'../light-travel/sectors.csv');z=z[z.row_id==r];T0=S['T0'][r];ph=.5+A.dt2[r]/86400/P     # light-travel's line is anchored below
        ev=events(L,P,T0,0,x.W*1.25);best=None
        for d in np.linspace(-1,1,21)*.5*x.W if x.set!='eccentric' else np.linspace(-.3,.3,13)*x.W:
            q=secfit(ev,x.W,x.tau,.2,d,False) if ev else None
            if q and q[2]>.3*x.d_pri and (best is None or q[4]<best[4]): best=q
        if best is None: return None
        p=secfit(ev,x.W,x.tau,.2,best[0]);e2=events(L,P,T0+p[0],ph,x.W2*1.05);t2=x.tau2 if x.tau2==x.tau2 else x.tau;b2=None
        for d in np.linspace(-.3,.3,13)*x.W2:
            q=secfit(e2,x.W2,t2,.2,d,False) if e2 else None
            if q and q[2]>.3*x.d_sec and (b2 is None or q[4]<b2[4]): b2=q
        if b2 is None: return None
        q=secfit(e2,x.W2,t2,.2,b2[0]);return dict(row_id=r,sector=s,t=np.mean([e[5] for e in ev]),np=len(ev),ns=len(e2),d_min=(q[0])*1440,d_e=np.hypot(p[1],q[1])*1440,Dp=p[2],Ds=q[2],pri_min=p[0]*1440)
    except Exception as ex: return dict(row_id=r,sector=s,note=repr(ex)[:80])
if __name__=='__main__':
    from tess_stars2px import tess_stars2px_function_entry as X
    g=o[(o.slope_e<.4)&((o.pred.abs()>.03)&(o.es_gaia.notna()|(o.es_len.abs()>.06))|(o.slope.abs()>4*np.hypot(o.slope_e,.03)))]
    i,_,_,sec,*_=X(np.arange(len(g)),C.ra_deg[g.index].values,C.dec_deg[g.index].values);J=[(g.index[a],int(s)) for a,s in zip(i,sec) if 98<s<112];print(len(g),'rows;',len(J),'star-sectors',flush=True)
    if len(sys.argv)>1: J=J[::int(sys.argv[1])]
    with ProcessPoolExecutor(16) as p: R=[a for a in p.map(job,J) if a]
    pd.DataFrame(R).round(4).to_csv(H+'cube-sectors.csv',index=False,lineterminator='\n');print(len(R))
