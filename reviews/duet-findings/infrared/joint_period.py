"""Periods from two surveys that never saw each other: for rows whose tabled clock finds less than AMP of its eclipse in NEOWISE, or any rows named, NEOWISE (3.4 and 4.6 um) and ZTF (g, r, i) are scanned apart and together over periods near the tabled one, the epoch held to TESS's within a quarter of an eclipse.
Gains are chi2 (capped at 16 a point) against no eclipse, set beside the best of 40 false epochs scanned alike; P_err is half the width within 6 of the best; 'agree' = the period the two pick together is also within half an eclipse, over the ten years, of the one each picks alone.
Run from the repository root:  python3 reviews/duet-findings/infrared/joint_period.py [fraction] [rows]   (after neo_clock.py; ZTF light is cached in ~/.cache/duet-joint; writes joint-period.csv)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore');from multiprocessing import Pool;A=sys.argv[1:];sys.argv=sys.argv[:1]
D=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[D,os.path.join(D,'..','ztf')];import neo_clock as N,ztf_lc as Z;K=os.path.expanduser('~/.cache/duet-joint');os.makedirs(K,exist_ok=True)
FR=float(A[0]) if A else .003;AMP=float(os.environ.get('AMP',.55))
def ztf(r,ra,de):
    f=f'{K}/{r}.csv'
    if not os.path.exists(f):
        T,Y,S=[],[],[]
        try:
            for q in Z.lightcurves(ra,de,3.):
                if q['sep']<2 and len(q['t'])>15:
                    m=np.asarray(q['mag']);y=1-10**(-.4*(m-np.median(m)));T.append(np.asarray(q['t']));Y.append(y);S.append(np.full(len(y),max(1.4826*np.median(np.abs(y)),.008)))
        except KeyError: pass
        pd.DataFrame(dict(t=np.concatenate(T),y=np.concatenate(Y),s=np.concatenate(S)) if T else dict(t=[],y=[],s=[])).to_csv(f,index=False)
    d=pd.read_csv(f);return d.t.values,d.y.values,d.s.values
def curve(t,y,s,g,T0,T,d,sh):
    """gain of every period in g for the epoch T0+sh"""
    if not len(t): return np.zeros(len(g))
    w=1/s**2;c0=np.minimum(y*y*w,16);o=np.empty(len(g))
    for i in range(0,len(g),200): p=g[i:i+200,None];x=np.abs((t[None]-T0-sh+.5*p)%p-.5*p);m=d*np.clip((T/2-x)/(T/2*.65),0,1);o[i:i+200]=np.where(x<T/2,c0[None]-np.minimum((y[None]-m)**2*w[None],16),0).sum(1)
    return o
def one(a):
    r,e,P,T0,T,d,ra,de=a
    try:
        t,y,s=N.light(e);k=np.isfinite(y);t,y,s=t[k],y[k],s[k];n=max(1.4826*np.median(np.abs(y)),.006);s=s*max(1,n/np.median(s));zt=ztf(r,ra,de);far=max(np.abs(t-T0).max(),1);st=T/5/(far/P);g=P+np.arange(-FR*P,FR*P+st,st)
        f=lambda E0:max(((c.max(),a_[c.argmax()],b_[c.argmax()],g[c.argmax()],q) for q in(-.25*T,0,.25*T) for a_ in[curve(t,y,s,g,E0,T,d,q)] for b_ in[curve(*zt,g,E0,T,d,q)] for c in[a_+b_]),key=lambda v:v[0])
        J=f(T0);A1=curve(t,y,s,g,T0,T,d,J[4]);B1=curve(*zt,g,T0,T,d,J[4]);rng=np.random.default_rng(1);F=max(f(T0+q*P)[0] for q in rng.uniform(.06,.94,40) if abs(q-.5)>.04);tol=T/2/(far/P);c=A1+B1;u=g[(c>J[0]-6)&(np.abs(g-J[3])<tol)];i0=np.abs(g-P).argmin()
        def ins(u): x=np.abs((u[0]-T0-J[4]+.5*J[3])%J[3]-.5*J[3])<.2*T;return int(x.sum()),len(set(np.round((u[0][x]-T0)/J[3]).astype(int))),float(np.median(u[1][x])) if x.any() else np.nan
        a_,b_=ins((t,y)),ins(zt[:2]);return dict(row_id=r,P_tab=P,P_joint=J[3],P_err=max(np.ptp(u)/2,st) if len(u) else st,shift_h=J[4]*24,off_h_8yr=(J[3]-P)*2922/P*24,gain=J[0],gain_neo=J[1],gain_ztf=J[2],tab_neo=A1[i0],tab_ztf=B1[i0],false_max=F,P_neo=g[A1.argmax()],P_ztf=g[B1.argmax()] if len(zt[0]) else np.nan,agree=bool(abs(g[A1.argmax()]-J[3])<tol) and bool(len(zt[0]) and abs(g[B1.argmax()]-J[3])<tol),n_ztf=len(zt[0]),in_neo=a_[0],ecl_neo=a_[1],dip_neo=a_[2],in_ztf=b_[0],ecl_ztf=b_[1],dip_ztf=b_[2],depth_tab=d)
    except Exception as ex: return dict(row_id=r,note=repr(ex)[:80])
if __name__=='__main__':
    z=pd.read_csv(D+'/neo-clock.csv').set_index('row_id');C=pd.read_csv('catalogue/systems-table.csv',low_memory=False).drop_duplicates('row_id').set_index('row_id');R=A[1:] or list(z.index[(z.amp<AMP)&(z.depth>.03)&(z.T_h<20)]);E=N.load();E=dict(list(E[E.row_id.isin(R)].groupby('row_id')))
    with Pool(int(os.environ.get('NP',4))) as p:
        O=[]
        for o in p.imap_unordered(one,[(r,E[r],z.P[r],z['T0'][r],z.T_h[r]/24,z.depth[r],C.ra_deg[r],C.dec_deg[r]) for r in R]):
            O.append(o);print(o['row_id'],o.get('note',''),flush=True) if 'note' in o else None
    f=D+'/joint-period.csv';o=pd.DataFrame(O);o=pd.concat([pd.read_csv(f).query('row_id not in @R')]+[o]) if A[1:] and os.path.exists(f) else o
    o=o.sort_values('gain',ascending=False);o.round(7).to_csv(f,index=False,lineterminator='\n');print(len(o),'rows')
