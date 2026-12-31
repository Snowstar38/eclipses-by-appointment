"""Do the eclipses run early and late as Gaia's second orbit says?  The second orbit of an SB1SB1 or SB2SB1 star is the pair's own motion round a third star, so the light's delay across it is foretold with nothing left to fit: delay = (K2 P2/2 pi c) sqrt(1-e2^2) (r/a) sin(v+w).
  times   every eclipse of the pairs that fold on Gaia's inner period, timed in QLP light (sectors to 98) -> times.csv.gz (3 min)
  test    straight clock, the foretold delay, the delay with a free size k, and k with the orbit's elements free within Gaia's errors; the same with the orbit a quarter, half and three quarters of a turn off -> clocks.csv (3 min)
  show    -> clocks-output.txt
Needs $EDGE as left by sample.py, tic.py, ../../edge-on/fetch.py, search.py, vet.py and summ.py.   python3 reviews/duet-findings/triples/two-orbits/clocks.py STEP"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,warnings,numpy as np,pandas as pd;warnings.filterwarnings('ignore')
from multiprocessing import Pool
from scipy.optimize import least_squares
H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H+'../pull',H+'../../edge-on'];W=os.path.expanduser(os.environ.get('EDGE','~/.cache/duet-edge/'))
import pull as Q
J0=936.875     # J2017.5 in BTJD, the zero of DR4's periastron times
def pairs():
    x=pd.read_parquet(W+'summ.parquet').reset_index();x=x[(x['same']>=3)&(x.d>.001)].copy();x['P']=np.where(x.Pe.notna()&(x.ePe<2e-3*x.P/x.P**.5),x.Pe,x.P);x['T0']=x['t0'].fillna(x.b0);return x
def _t(a):
    r,L=a;D={s:(t,X[0].astype(float)) for s,t,X in L};h=min(max(r['T'],1.2)/24*.6,.13*r['P'])
    try:
        A,_=Q.times(D,r['P'],r['T0'],h,[]);B=np.empty((0,6));ph=((r['ph2']-r['b0'])/r['P'])%1
        if r['B_d']==r['B_d'] and r['B_d']>.0012 and r['s2']>6: B,_=Q.times(D,r['P'],r['T0'],h,[],ph)
    except Exception as e: return None
    return np.concatenate([np.c_[np.full(len(x),r['tic']),np.full(len(x),i),x] for i,x in enumerate((A,B))])
def step_times():
    import search as S;D=S.load();x=pairs();J=[(r,D[r['tic']]) for r in x.to_dict('records')];J.sort(key=lambda j:j[0]['P'])
    with Pool(4) as p: L=[y for y in p.imap_unordered(_t,J) if y is not None and len(y)]
    d=pd.DataFrame(np.concatenate(L),columns='tic second sector cycle btjd err_d depth chi2'.split()).astype(dict(tic=int,second=int,sector=int));import clock_faults as CF;d=CF.mend(d);d.sort_values(['tic','second','btjd']).round(dict(cycle=4,btjd=5,err_d=6,depth=5,chi2=2)).to_csv(H+'times.csv.gz',index=False);print(len(x),d.tic.nunique(),len(d))
def orbit(t,P,Tp,e,w,K):
    M,E,v=Q.kep(t,P,Tp,e);return K*P*np.sqrt(1-e*e)/2/np.pi/299792.458*(1-e*np.cos(E))*np.sin(v+w)       # days, + late
def data(g):
    z=Q.prep(*(g[g.second==i][['sector','cycle','btjd','err_d','depth','chi2']].values for i in(0,1)))
    if z is None: return None
    R,two=z;n,t,e=R[:,1],R[:,2],np.hypot(R[:,3],.25/1440);Z=np.c_[tuple([np.ones(len(n)),n-np.round(n.mean())]+([two] if two.std()>0 else []))].astype(float);return n,t,e,Z
def shift(t,P,dP): return dP*(t-J0)/P
def test(a):
    r,g=a;z=data(g)
    if z is None or len(z[0])<6: return None
    n,t,e,Z=z;sec=np.floor(t/27).astype(int)
    c,rr,w=Q.rob(Z,t,e)
    # the points' own scatter inside a sector, not the clock's
    s2=[];
    for u in np.unique(sec):
        k=sec==u
        if k.sum()>3: q=rr[k]-np.median(rr[k]);s2+=list((q*np.sqrt(k.sum()/(k.sum()-1)))**2)
    s=max(1,np.sqrt(np.median(s2)/.4549)) if len(s2)>5 else 1.
    W1=1/e/s
    def fit(y,free):
        X=Z if not free else np.c_[Z,y];q=t if free else t-y;c,r_,w=Q.rob(X*1.,q,e*s,12);return Q.cost(r_),(c[-1] if free else 1.),np.sqrt(np.linalg.inv((X*W1[:,None]*w[:,None]).T@(X*W1[:,None]*w[:,None]))[-1,-1]) if free else 0
    P,Tp,ec,om,K=r['period2'],r['t_periastron2']+J0,r['eccentricity2'],np.radians(r['arg_periastron2']),r['semi_amplitude_primary2']
    sT,se,sw,sP,sK=[max(float(np.nan_to_num(r[c],nan=d)),m) for c,d,m in(('t_periastron2_error',.2*P,.002*P),('eccentricity2_error',.1,.01),('arg_periastron2_error',90,1),('period2_error',.02*P,1e-4*P),('semi_amplitude_primary2_error',.2*K,.02*K))];sw=np.radians(sw)
    # Gaia's periastron date and angle err together: the pair's place on the orbit (date - w P/2 pi) is known better than either
    out=dict(tic=r['tic'],source_id=r['source_id'],type=r['solution_type'],P1=r['P1'],P2=P,e2=ec,K2=K,sig=r['significance'],n=len(t),epochs=len(np.unique(np.floor(t/50))),span=np.ptp(t),scale=s,err_min=1440*s*np.median(e)/np.sqrt(len(t)))
    out['c0']=Q.cost(Q.rob(Z,t,e*s,12)[1]);ph=.2387*r['P1']**2/P*(1-ec**2)**-1.5*1440;out['pull']=ph
    for j,q in enumerate((0,.25,.5,.75)):
        T=Tp+q*P;y=orbit(t,P,T,ec,om,K);yl=y-Z@np.linalg.lstsq(Z*W1[:,None],y*W1,rcond=None)[0];sw_=np.sqrt(((yl*W1)**2).sum())
        if j==0: out['due']=sw_;out['swing_min']=np.ptp(yl)*1440;out['semi_min']=K*P*np.sqrt(1-ec*ec)/2/np.pi/299792.458*1440
        a1=fit(y,False);a2=fit(y,True);tag='' if j==0 else f'_{int(q*100)}'
        out['c1'+tag]=a1[0];out['ck'+tag]=a2[0];out['k'+tag]=a2[1];out['ek'+tag]=a2[2]
        # elements free within Gaia's errors, w and date tied
        def res(p,kfree=True):
            P_=P+p[0]*sP;e_=np.clip(ec+p[1]*se,0,.95);w_=om+p[2]*sw;sTs=max(sT*.35,.02*P);T_=T+p[2]*sw/2/np.pi*P+p[3]*sTs;y=orbit(t,P_,T_,e_,w_,K)
            if kfree: X=np.c_[Z,y];pk=[]
            else: X=Z;y=y*(1+p[4]*sK/K);pk=[p[4]]
            q=t if kfree else t-y;c,rr,w=Q.rob(X,q,e*s,6);v=np.sign(rr)*np.sqrt(2*9*(np.sqrt(1+(rr/3)**2)-1));return np.r_[v,p[:4],pk]
        b=min((least_squares(res,x0,kwargs=dict(kfree=False),method='trf',max_nfev=25,diff_step=1e-3) for x0 in(np.zeros(5),np.array([0,0,1.,0,0]),np.array([0,0,-1.,0,0]))),key=lambda q:q.cost);out['cg'+tag]=2*b.cost
        if j==0: out.update(pP=b.x[0],pe=b.x[1],pw=b.x[2],pT=b.x[3],pK=b.x[4])
    return out
def rows():
    s=pd.read_parquet(W+'sample.parquet').merge(pd.read_csv(W+'tic.csv',dtype={'source_id':str})[['source_id','tic']],on='source_id');x=pairs().set_index('tic');s=s[s.tic.isin(x.index)&s.period2.notna()].copy();s['P1']=x.P.reindex(s.tic).values;return s
def step_test():
    d=pd.read_csv(H+'times.csv.gz');G={t:g for t,g in d.groupby('tic')};J=[(r,G[r['tic']]) for r in rows().to_dict('records') if r['tic'] in G]
    with Pool(4) as p: o=pd.DataFrame([x for x in p.imap_unordered(test,J) if x])
    o.sort_values('due',ascending=False).to_csv(H+'clocks.csv',index=False,float_format='%.5g');print(len(o))
if __name__=='__main__': globals()['step_'+sys.argv[1]]()
