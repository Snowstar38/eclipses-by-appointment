"""The same interval in TESS's 2025-26 full-frame cubes (sectors 99-111), which no fit in fit_ecc.py or turning.py has seen: triples/cube_light.py's photometry in 10-minute bins, light-travel/fit.py's shifts, each row's
template and ephemeris from stars.csv.  Rows: those of turning.csv with a predicted relativistic drift over 0.03 min/yr or a drift off zero by 4 sigma, and an error under 0.4 min/yr.
Run from the repository root:  python3 reviews/duet-findings/timing/orbits-turning/cubes.py   (after turning.py; network; writes cube-sectors.csv)"""
import os,sys,warnings;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H+'../light-travel',H+'../../triples',H+'../../long-orbits',H+'..',H+'../../ffi-pixels',H+'../../novelty']
from fit import *
from concurrent.futures import ProcessPoolExecutor
H=os.path.dirname(os.path.abspath(__file__))+'/';warnings.filterwarnings('ignore')
C=pd.read_csv(H+'../../../../catalogue/systems-table.csv',low_memory=False).set_index('row_id');o=pd.read_csv(H+'turning.csv').set_index('row_id');E=pd.read_csv(H+'stars.csv').set_index('row_id');A=pd.read_csv(H+'../light-travel/stars.csv').set_index('row_id');S=pd.read_csv(H+'../light-travel/sample.csv').set_index('row_id')
def light(tic,ra,de,s):      # cube_light.one with finer bins
    import ffi_wcs as W,tess_cube as TC;from tess_stars2px import tess_stars2px_function_entry as X
    o=X(tic,ra,de,trySector=s)
    try: L=W.locate(s,ra,de)
    except Exception: L=[]
    if not L or not np.isfinite(L[0][2]): L=[(int(o[4][0]),int(o[5][0]),float(o[6][0])-1,float(o[7][0])-1)] if len(o[3]) and o[3][0]==s else []
    if not L: return None
    cam,ccd,col,r=L[0];r0,c0=int(round(r))-6,int(round(col))-6;d=TC.cached_cutout(s,cam,ccd,r0,c0,13,f'cl{tic}');t=(d['TSTART']+d['TSTOP'])/2;q=d.get('DQUALITY',d.get('QUALITY'));f=d['flux'].astype(float);k=(q==0)&np.isfinite(f).all(axis=(0,1));f,t=f[:,:,k],t[k]
    y,x=np.mgrid[:13,:13];R=np.hypot(y-(r-r0),x-(col-c0));bg=np.median(f[R>=4],axis=0);z=(f-bg)[R<=1.6].sum(0);g=(z>0)&(bg<np.median(bg)+8*1.4826*np.median(np.abs(bg-np.median(bg)))+50);t,z=t[g],z[g]/np.median(z[g])
    b=np.floor(t*144).astype(int);b-=b[0];n=np.bincount(b);w=n>=.5*np.median(n[n>0]);tt=np.bincount(b,t)[w]/n[w];zz=np.bincount(b,z)[w]/n[w];e=np.r_[tt[0],tt[1:][np.diff(tt)>.25],tt[:-1][np.diff(tt)>.25],tt[-1]];w=np.min(np.abs(tt[:,None]-e[None]),1)>.05;return tt[w],zz[w]
def job(a):
    r,s=a;x=o.loc[r]
    try:
        v=light(int(x.tic),C.ra_deg[r],C.dec_deg[r],s)
        if v is None: return None
        t,y=np.asarray(v[0],float),np.asarray(v[1],float);k=np.isfinite(t)&np.isfinite(y);t,y=t[k],y[k];y=y/np.median(y)
        if len(t)<300: return None
        if x.set=='eccentric': T0,ph=E['T0'][r],None
        else: T0,ph=None,None
        L=[(s,t,y,np.median(np.diff(t)))];P=x.P;q0=(E if x.set=='eccentric' else A).loc[r];c1=q0.c;c2=q0.c2 if x.set=='eccentric' else q0.c
        if x.set=='eccentric': T0=E['T0'][r];ph=E.phase[r]
        else:
            z=pd.read_csv(H+'../light-travel/sectors.csv');z=z[z.row_id==r];T0=S['T0'][r];ph=.5+A.dt2[r]/86400/P     # light-travel's line is anchored below
        ev=events(L,P,T0,0,x.W*1.25);best=None
        for d in np.linspace(-1,1,21)*.5*x.W if x.set!='eccentric' else np.linspace(-.3,.3,13)*x.W:
            q=secfit(ev,x.W,x.tau,c1,d,False) if ev else None
            if q and q[2]>.3*x.d_pri and (best is None or q[4]<best[4]): best=q
        if best is None: return None
        p=secfit(ev,x.W,x.tau,c1,best[0]);e2=events(L,P,T0+p[0],ph,x.W2*1.05);t2=x.tau2 if x.tau2==x.tau2 else x.tau;b2=None
        for d in np.linspace(-.3,.3,13)*x.W2:
            q=secfit(e2,x.W2,t2,c2,d,False) if e2 else None
            if q and q[2]>.3*x.d_sec and (b2 is None or q[4]<b2[4]): b2=q
        if b2 is None: return None
        q=secfit(e2,x.W2,t2,c2,b2[0]);return dict(row_id=r,sector=s,t=np.mean([e[5] for e in ev]),np=len(ev),ns=len(e2),d_min=(q[0])*1440,d_e=np.hypot(p[1],q[1])*1440,Dp=p[2],Ds=q[2],pri_min=p[0]*1440)
    except Exception as ex: return dict(row_id=r,sector=s,note=repr(ex)[:80])
if __name__=='__main__':
    from tess_stars2px import tess_stars2px_function_entry as X
    g=o[(o.slope_e<.4)&((o.pred.abs()>.03)&(o.es_gaia.notna()|(o.es_len.abs()>.06))|(o.slope.abs()>4*np.hypot(o.slope_e,.03)))]
    i,_,_,sec,*_=X(np.arange(len(g)),C.ra_deg[g.index].values,C.dec_deg[g.index].values);J=[(g.index[a],int(s)) for a,s in zip(i,sec) if 98<s<112];print(len(g),'rows;',len(J),'star-sectors',flush=True)
    if len(sys.argv)>1: J=J[::int(sys.argv[1])]
    with ProcessPoolExecutor(6) as p: R=[a for a in p.map(job,J) if a]
    pd.DataFrame(R).round(4).to_csv(H+'cube-sectors.csv',index=False,lineterminator='\n');print(len(R))
