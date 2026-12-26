"""Rows whose two eclipses leave their clock together, as light travel round a third body makes them: the primaries' and secondaries' shifts of fit_ecc.py and light-travel/fit.py, QLP's clock faults taken off
(timing/time_offsets.py), each kind against a line of its own.  Listed: scatter over 9 times the errors (0.25 min added), secondaries following primaries at 0.5-1.5 with 4 sigma.  With row names: the sectors of 2025-26 are added
from the full-frame cubes and one Kepler orbit's light travel is fitted over a grid of outer periods.
Run from the repository root:  python3 reviews/duet-findings/timing/orbits-turning/in_step.py list | fit R479 R1133 ..."""
import os,sys;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H,H+'..',H+'../light-travel',H+'../../triples',H+'../../long-orbits',H+'../../ffi-pixels',H+'../../novelty']
import numpy as np,pandas as pd,glob,re,time_offsets as TO
from scipy.optimize import least_squares
from multiprocessing import Pool
C=pd.read_csv(H+'../../../../catalogue/systems-table.csv',low_memory=False).set_index('row_id');o=pd.read_csv(H+'turning.csv').set_index('row_id');Z=pd.concat([pd.read_csv(H+'../light-travel/sectors.csv').assign(set='n'),pd.read_csv(H+'sectors.csv').assign(set='e')])
def shifts(r):
    g=Z[Z.row_id==r].sort_values('t');x=C.loc[r];k=np.array([float(np.ravel(TO.correction_min(int(s),np.array([t]),x.ra_deg,x.dec_deg,tic=int(x.tic)))[0]) for s,t in zip(g.sector,g.t)]);k=np.nan_to_num(k)
    return g.t.values,g.sector.values,g.dp.values/60-k,g.dp_e.values/60,g.ds.values/60-k,g.ds_e.values/60
def lin(t,y,e): X=np.c_[np.ones(len(t)),t]/e[:,None];return y-np.c_[np.ones(len(t)),t]@np.linalg.lstsq(X,y/e,rcond=None)[0]
def stat(r):
    t,s,p,pe,q,qe=shifts(r)
    if len(t)<3 or np.ptp(t)<400: return None
    u=(t-t.mean())/365.25;ep,es=np.hypot(pe,.25),np.hypot(qe,.25);a,b=lin(u,p,ep),lin(u,q,ep);w=(a*a/es**2).sum();return dict(row_id=r,tic=int(C.tic[r]),P=o.P.get(r),n=len(t),span=np.ptp(t)/365.25,chi2=(a**2/ep**2).sum()/(len(t)-2),swing=np.ptp(a),follow=(a*b/es**2).sum()/w,follow_e=w**-.5,series=' '.join('%d:%+.1f/%+.1f'%(i,j,k) for i,j,k in zip(t,a,b)))
def cubes(r):
    import cubes as Q;from tess_stars2px import tess_stars2px_function_entry as X
    J=[(r,int(s)) for s in X(0,C.ra_deg[r],C.dec_deg[r])[3] if 98<s<112];return [a for a in map(Q.job,J) if a and 'note' not in a]
def kep(t,P,e,w,T):
    M=2*np.pi*(t-T)/P;E=M+e*np.sin(M)
    for _ in range(30): E=E-(E-e*np.sin(E)-M)/(1-e*np.cos(E))
    return np.sqrt(1-e*e)*np.sin(E)*np.cos(w)+(np.cos(E)-e)*np.sin(w)
def fit(a):
    r,P3,t,y,e,kind=a;best=None
    def f(v):
        ec=np.hypot(v[0],v[1])
        if ec>.9: return np.full(len(t),1e3)
        B=np.c_[kind==0,kind==1,t-t.mean(),kep(t,P3,ec,np.arctan2(v[1],v[0]),v[2]*P3)]/e[:,None];c=np.linalg.lstsq(B,y/e,rcond=None)[0];f.c=c;return B@c-y/e
    for ph in np.arange(0,1,.2):
        for ec in((.05,0),(-.3,.3)):
            q=least_squares(f,[*ec,ph],max_nfev=60)
            if best is None or 2*q.cost<best[1]: f(q.x);best=(P3,2*q.cost,np.hypot(*q.x[:2]),abs(f.c[3]))
    return best
if __name__=='__main__':
    if sys.argv[1]=='list':
        R=pd.DataFrame([s for s in map(stat,Z.row_id.unique()) if s]);T=''.join(open(f,encoding='utf-8').read() for f in glob.glob(H+'../../*/README.md'));q=R[(R.chi2>9)&(R.follow/R.follow_e>4)&((R.follow-1).abs()<.5)].copy();q['entries']=[len(re.findall(r+r'\b',T)) for r in q.row_id]
        print(len(R),'rows with both eclipses in three or more sectors;',len(q),'move them in step');q.sort_values('chi2',ascending=False).round(2).to_csv(H+'in-step.csv',index=False,lineterminator='\n');print(q[q.entries<2].sort_values('chi2',ascending=False).round(2).to_string());sys.exit()
    with Pool(4) as pool:
        for r in sys.argv[2:]:
            t,s,p,pe,q,qe=shifts(r);T=list(t);Y=list(p);E=list(pe);K=[0]*len(t);T+=list(t);Y+=list(q);E+=list(qe);K+=[1]*len(t);x=o.loc[r]
            S=Z[Z.row_id==r].iloc[0];G=pd.read_csv(H+'stars.csv').set_index('row_id');ref=(G.phase[r]-S.phase0)*x.P*1440 if S.set=='e' else 0
            for c in (cubes(r) if S.set=='e' else []):
                if c['d_e']<3: T+=[c['t']]*2;Y+=[c['pri_min'],c['pri_min']+c['d_min']+ref];E+=[c['d_e']]*2;K+=[0,1]
            T,Y,E,K=map(np.array,(T,Y,E,K));E=np.hypot(E,.25);B=np.c_[K==0,K==1,T-T.mean()]/E[:,None];c0=((Y/E-B@np.linalg.lstsq(B,Y/E,rcond=None)[0])**2).sum();span=np.ptp(T);W=np.array(pool.map(fit,[(r,P3,T,Y,E,K) for P3 in np.geomspace(max(120,8*x.P),6*span,90)],chunksize=4))
            m=W[:,1].argmin();ok=W[W[:,1]<W[m,1]+9];A=ok[:,3];M=x.M
            fm=lambda P3,a:(a*60*2.998e8)**3*4*np.pi**2/(6.674e-11*(P3*86400)**2)/1.989e30
            def m3(f):
                z=.3
                for _ in range(200): z=(f*(M+z)**2)**(1/3)
                return z
            print(f'\n{r} (TIC {int(C.tic[r])}), P {x.P:.4f} d, {len(T)} means over {span/365.25:.1f} yr: line chi2 {c0:.0f} for {len(T)-3}; best orbit P3 {W[m,0]:.0f} d, e {W[m,2]:.2f}, amplitude {W[m,3]:.1f} min, chi2 {W[m,1]:.0f} for {len(T)-8}, third star >= {m3(fm(W[m,0],W[m,3])):.2f} Msun (pair {M:.1f})');print('   within 9 of it: P3',' '.join(f'{a:.0f}({b:.0f})' for a,b in ok[:,:2]));order=np.argsort(T);l=lin((T-T.mean())/365.25,Y-np.where(K==1,(Y[K==1]/E[K==1]**2).sum()/(1/E[K==1]**2).sum()-(Y[K==0]/E[K==0]**2).sum()/(1/E[K==0]**2).sum(),0),E);print('   '+' '.join(f'{T[i]:.0f}{"ps"[K[i]]}{l[i]:+.1f}' for i in order))
