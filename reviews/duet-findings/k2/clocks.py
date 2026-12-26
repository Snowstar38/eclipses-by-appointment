"""Eclipse times of the K2 rows, K2 (2014-2018) against TESS (QLP sectors to 98): trapezoid smeared over the exposure, one shape a data set and eclipse, a line or parabola of its own under every event, one time and depth an event.
Run from the repository root:  python3 reviews/duet-findings/k2/clocks.py   (writes events.csv; needs light.parquet from lightcurves.py; about 4 min the first time, for QLP)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,re,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore');from multiprocessing import Pool;from scipy.optimize import minimize_scalar,minimize
D=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[D+'/../second-eclipsers',D+'/../long-orbits',D+'/../timing']
import qlp,time_offsets as TO
C=pd.read_csv('catalogue/systems-table.csv',low_memory=False).drop_duplicates('row_id').set_index('row_id')
def num(v):
    a=[float(q) for q in re.findall(r'[\d.]+',str(v).replace('–',' '))] if str(v)!='nan' else [];return np.mean(a) if a else np.nan
def trap(x,T,f,ex,n=7):                      # depth-1 trapezoid of full length T, flat share f, averaged over exposure ex (days)
    o=(np.arange(n)+.5)/n-.5;return np.clip((T/2-np.abs(x[...,None]+o*ex))/(T/2*(1-f)+1e-9),0,1).mean(-1)
def flat(t,y,mask,w):
    g=np.arange(t[0],t[-1]+w/8,w/8);u=t[~mask];v=y[~mask];a=np.searchsorted(u,g-w/2);b=np.searchsorted(u,g+w/2);m=np.array([np.median(v[i:j]) if j-i>6 else np.nan for i,j in zip(a,b)]);k=np.isfinite(m);return y/np.interp(t,g[k],m[k])
def sets(r,k2only=False):                                  # [(name,t,y,exposure)]
    L=pd.read_parquet(os.path.expanduser('~/.cache/duet-k2/light.parquet'));L=L[L.row_id==r];o=[]
    for s,g in L.groupby('seg'):
        q=g.pdc if g.pdc.notna().sum()>400 else g.sap;k=np.isfinite(q)&(q>.3*np.nanmedian(q[q>0]))&((g.qual&(1|2|4|8|32|64|128|32768|1048576))==0 if g.pdc.notna().sum()>400 else True);o.append((f'c{int(s)-100}',g.btjd[k].values,(q[k]/np.median(q[k])).values,.0204))
    if k2only: return o
    for s,(t,y) in qlp.allsec(int(C.tic[r])).items():
        if len(t)<300: continue
        b=TO.correction_min(s,t.mean(),C.ra_deg[r],C.dec_deg[r],tic=int(C.tic[r]));o.append((f's{s}',t-b/1440,y/np.median(y),.0208 if s<27 else .00694 if s<56 else .00231))
    return o
def fitset(S,P,T0,T,rng,f0=.4):                     # S: data sets sharing a shape; returns shape and events
    W=max(.5*T+.12,min(1.3*T,.5*T+.35));ev=[]
    for nm,t,y,ex in S:
        for n in range(int(np.floor((t[0]-T0)/P)),int(np.ceil((t[-1]-T0)/P))+1):
            c=T0+n*P;k=np.abs(t-c)<W+rng
            if k.sum()<5: continue
            ev.append([nm,n,c,t[k],y[k],ex])
    def one(e,tc,T,f,full=False):
        nm,n,c,t,y,ex=e;k=np.abs(t-tc)<W;t,y=t[k],y[k];x=t-tc
        if k.sum()<6 or (np.abs(x)<T/2).sum()<max(2,.35*T/ex) or (x<-T/2).sum()<2 or (x>T/2).sum()<2: return None
        A=np.c_[np.ones(len(x)),x/W]+0;A=np.c_[A,(x/W)**2] if len(x)>9 else A;m=trap(x,T,f,ex);A=np.c_[A,-m];w=np.ones(len(x))
        for _ in range(3): p=np.linalg.lstsq(A*w[:,None],y*w,rcond=None)[0];r=y-A@p;s=max(1.4826*np.median(np.abs(r)),1e-5);w=1/np.maximum(1,np.abs(r)/(4*s))**.5
        return ((np.minimum(np.abs(r),6*s))**2).sum(),p[-1]/p[0],len(x),r.std() if full else 0
    tc={i:e[2] for i,e in enumerate(ev)};f=min(f0,.9);G=np.linspace(-rng,rng,int(max(41,2*rng/(T/12)))|1)
    for it in range(4):
        for i,e in enumerate(ev):
            g=(np.array([(lambda q:q[0] if q and q[1]>0 else np.inf)(one(e,e[2]+d,T,f)) for d in G]) if it==0 else None);c=e[2]+G[g.argmin()] if it==0 and np.isfinite(g).any() else tc[i];h=T/8 if it<2 else T/20
            b=minimize_scalar(lambda c:(one(e,c,T,f) or [1e9])[0],bounds=(c-h,c+h),method='bounded',options=dict(xatol=2e-5));tc[i]=b.x if b.fun<1e8 else c
        def tot(p):
            if not(.4<p[0]<2.2 and 0<=p[1]<.97): return 1e9
            return sum((q[0]/max(q0,1e-12)) for i,e in enumerate(ev) for q in[one(e,tc[i],T_0*p[0],p[1])] if q for q0 in[N[i]])
        T_0=T;N={i:((one(e,tc[i],T,f) or [1e-9])[0]) for i,e in enumerate(ev)};m=minimize(tot,[1,f],method='Nelder-Mead',options=dict(xatol=1e-3,fatol=1e-3,maxiter=90));
        if m.fun<1e8: T,f=T_0*m.x[0],m.x[1]
    O=[]
    for i,e in enumerate(ev):
        q=one(e,tc[i],T,f,True)
        if not q: continue
        s2=q[0]/max(q[2]-5,1);h=T/16;c=[one(e,tc[i]+d,T,f) for d in(-h,0,h)];u=(c[0][0]+c[2][0]-2*c[1][0])/h**2/2 if c[0] and c[2] else 0;O.append((e[0],e[1],tc[i],np.sqrt(s2/u) if u>0 else np.nan,q[1],np.sqrt(s2*4/max((trap(e[3]-tc[i],T,f,e[5])**2).sum(),1e-9)),q[2]))
    return T,f,O
def star(r):
    try:
        import search as Z;c=C.loc[r];q=Z.ephem().get(int(c.tic));P,T0=(q[0],q[1]) if q else (float(c.eclipse_period_d),np.nan);T=num(c.primary_duration_h);T=(T if T==T and T>0 else (q[2] if q and q[2]==q[2] else 3))/24;S=sets(r);K=[s for s in S if s[0][0]=='c'];E=[s for s in S if s[0][0]=='s'];O=[]
        if T0!=T0: return [dict(row_id=r,err='no epoch')]
        B=np.arange(0,1,T/P/5);cd=lambda a:np.abs((a+.5)%1-.5)
        def curve(Q):
            X=[(t,flat(t,y,np.zeros(len(t),bool),max(1.,4*T))) for nm,t,y,ex in Q];t=np.concatenate([x[0] for x in X]);z=np.concatenate([x[1] for x in X]);ph=((t-T0)/P)%1;o=np.argsort(ph);ph,z=ph[o],z[o];h=T/P*.3;pp=np.r_[ph-1,ph,ph+1];zz=np.r_[z,z,z];i,j=np.searchsorted(pp,B-h),np.searchsorted(pp,B+h);return np.array([np.median(zz[a:b]) if b-a>3 else np.nan for a,b in zip(i,j)])
        cv=curve(E if E else K);cv=np.where(np.isfinite(cv),cv,1.);n=1.4826*np.median(np.abs(cv-1));i=np.where(cd(B)<max(1.5*T/P,.02),cv,9).argmin();p1=(B[i]+.5)%1-.5;far=(cd(B-p1)>1.6*T/P)&(cd(B-p1)>.03);j=np.where(far,cv,9).argmin();p2=B[j];d1,d2=1-cv[i],1-cv[j];second=d2>max(5*n,.0006);shape={}
        for name,Q in(('tess',E),('k2',K)):
            if not Q: continue
            sh=0
            if name=='k2' and E:                    # the whole pattern may have slid since: the shift that lays TESS's folded eclipses on K2's
                ck=curve(Q);G=np.arange(-.5,.5,T/P/8);fn=lambda a:np.interp((a)%1,np.r_[B,1],np.r_[cv,cv[0]],);dip=np.minimum(cv-1,0)
                sc=[np.nanmean((ck-1-np.interp((B-g)%1,np.r_[B,1],np.r_[dip,dip[0]]))**2) for g in G];b0=int(np.argmin(np.array(sc)+1e-3*np.nanmin(sc)*np.abs(G)));sh=G[b0]
                near=np.abs(G)<max(.75*T/P,.01)
                if np.array(sc)[near].min()<1.15*sc[b0]: sh=G[near][np.array(sc)[near].argmin()]
            for kind,p0 in(('pri',p1),('sec',p2)):
                if kind=='sec' and not second: continue
                a,f,o=fitset(Q,P,T0+(p0+sh)*P,shape.get(kind,(T,.4))[0],(shape.get(kind,(T,.4))[0])*(.5 if name=='tess' else .4),shape.get(kind,(T,.4))[1]);shape.setdefault(kind,(a,f));O+=[dict(row_id=r,set=name,kind=kind,T14_h=a*24,flat=f,seg=x[0],n=x[1],btjd=x[2],err_min=x[3]*1440,depth=x[4],depth_e=x[5],pts=x[6],P0=P,T0=T0,shift=sh*P if name=='k2' else 0.) for x in o]
        return O
    except Exception as e: import traceback;return [dict(row_id=r,err=traceback.format_exc()[-300:])]
if __name__=='__main__':
    R=sys.argv[1:] or sorted(pd.read_csv(D+'/match.csv').row_id.unique())
    with Pool(4) as p: o=[x for l in p.imap(star,R,chunksize=1) for x in l]
    d=pd.DataFrame(o)
    if 'err' in d: print(d[d.err.notna()][['row_id','err']].to_string());d=d[d.err.isna()].drop(columns='err')
    if not sys.argv[1:]: d.round(6).to_csv(D+'/events.csv',index=False,lineterminator='\n')
    print(d.groupby(['row_id','set','kind']).agg(T14=('T14_h','first'),flat=('flat','first'),n=('btjd','size'),d=('depth','median'),e=('err_min','median'),a=('btjd','min'),b=('btjd','max')).round(4).to_string())
