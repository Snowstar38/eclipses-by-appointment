"""Both clocks of the stars whose third body is a pair itself.  Pair A follows Gaia's second orbit; pair B, at the other end of it, must run late when A runs early, in the ratio of the masses.
B's clock: the light folded on B's period, A's eclipses cut out, one shift a half-sector against the mean shape; then a straight clock, and one with Gaia's delay times kB (kB < 0 expected, -M_A/M_B), at every period the sectors allow.
python3 reviews/duet-findings/triples/two-orbits/quadruples.py > .../quadruples-output.txt   ($EDGE as for clocks.py)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,pickle,numpy as np,pandas as pd,clocks as C,search as S
Q=C.Q;J0=C.J0
B={434452777:.44989,204698586:.84379,167800999:.79260,192008625:.14706,52368472:.16290,456855363:.39725,265143271:.78932,72542478:.56016}      # half the period where the two eclipses are alike
def light(t,D,kn,new=None):
    O=[]
    for s,T,X in sorted(D[t],key=lambda x:x[0]):
        T=T.astype(float);y=X[0].astype(float);g=np.isfinite(y)&np.isfinite(T)
        for P,T0,h in kn: g&=abs((T-T0)/P-np.round((T-T0)/P))*P>h*1.1
        T,y=T[g],y[g]
        O.append((s,T,y/np.median(y)))
    for (a,s),(T,y) in (new or {}).items():
        if a==t:
            g=np.isfinite(T)&np.isfinite(y)&(y>0)
            for P,T0,h in kn: g&=abs((T-T0)/P-np.round((T-T0)/P))*P>h*1.1
            O.append((s,T[g],y[g]/np.median(y[g])))
    return O
def flat(T,y,P):
    w=max(1.1*P,.7);r=np.full(len(T),np.nan)
    for g in np.split(np.arange(len(T)),np.flatnonzero(np.diff(T)>.4)+1):
        if len(g)<20: continue
        t,v=T[g],y[g]
        for i in range(len(g)):
            k=abs(t-t[i])<w
            if k.sum()>.6*2*w*48*.8: r[g[i]]=v[i]-np.mean(v[k])
    s=1.48*np.nanmedian(abs(r-np.nanmedian(r)));r[r>4*s+np.nanpercentile(r,99)]=np.nan;return r
NB=48
def shape(ph,r,w=None):
    H=6;X=np.concatenate([[np.cos(2*np.pi*k*ph),np.sin(2*np.pi*k*ph)] for k in range(1,H+1)]).T;c=np.linalg.lstsq(X,r,rcond=None)[0];return c
def val(c,ph): return sum(c[2*k]*np.cos(2*np.pi*(k+1)*ph)+c[2*k+1]*np.sin(2*np.pi*(k+1)*ph) for k in range(len(c)//2))
def halves(t,D,kn,P,new=None):
    """time of B's phase zero in every half-sector"""
    L=[]
    for s,T,y in light(t,D,kn,new):
        r=flat(T,y,P);g=np.isfinite(r);T,r=T[g],r[g]
        if len(T)<120: continue
        g=np.flatnonzero(np.diff(T)>.8);cut=np.split(np.arange(len(T)),g+1);c2=[]
        for q in cut:
            n=max(1,int(round(np.ptp(T[q])/12))) if len(q)>1 else 1;c2+=[z for z in np.array_split(q,n)]
        for q in c2:
            if len(q)>70 and np.ptp(T[q])>2.2*P: L.append((s,T[q],r[q]))
    # period inside one sector, then shapes
    def power(p): return sum(np.sum(val(shape((T/p)%1,r),(T/p)%1)**2) for s,T,r in L)
    G=P*np.linspace(.994,1.006,241);P=G[np.argmax([power(p) for p in G])]
    best=max(L,key=lambda l:len(l[1]));c=shape(((best[1]-best[1].mean())/P)%1,best[2]);O=None
    for it in range(4):
        O=[];Z=[]
        for s,T,r in L:
            m=T.mean();u=np.arange(0,1,.004);ph=(T-m)/P
            def chi(d): v=val(c,(ph-d)%1);a=(v@r)/(v@v);return np.sum((r-a*v)**2),a
            q=np.array([chi(d) for d in u]);bad=q[:,1]<.3;q[bad,0]=q[:,0].max();d=u[q[:,0].argmin()];f=np.linspace(d-.006,d+.006,25);z=np.array([chi(x)[0] for x in f]);a=np.polyfit(f-d,z,2);d0=d-a[1]/2/a[0] if a[0]>0 else d;sg2=z.min()/(len(T)-4);e=np.sqrt(sg2/a[0]) if a[0]>0 else .02;O.append((s,m+d0*P,e*P,chi(d0%1)[1]));Z.append(((ph-d0)%1,r))
        c=shape(np.concatenate([z[0] for z in Z]),np.concatenate([z[1] for z in Z]))
    return P,np.array(O),c
def fit(O,P,r,free=False,off=0.,sign=None):
    t,e=O[:,1],np.hypot(O[:,2]*1.3,.4/1440);Pg,Tp,ec,w,K=r['period2'],r['t_periastron2']+J0+off*r['period2'],r['eccentricity2'],np.radians(r['arg_periastron2']),r['semi_amplitude_primary2'];y=C.orbit(t,Pg,Tp,ec,w,K);sp=np.ptp(t);G=np.arange(P*.9985,P*1.0015,.012*P*P/sp) ;out=[]
    for k_ in((0,1) if not free else (1,)):
        b=(1e9,)
        for p in G:
            x=t-t.mean();n=np.round(x/p);res=x-n*p;a0=np.angle(np.sum(np.exp(2j*np.pi*res/p)/e**2))/2/np.pi*p;res=(res-a0+p/2)%p-p/2
            X=np.c_[np.ones(len(t)),n]+0. if not k_ else np.c_[np.ones(len(t)),n,y-y.mean()]
            c=np.linalg.lstsq(X/e[:,None],res/e,rcond=None)[0];v=(res-X@c)/e;q=(np.clip(v,-5,5)**2).sum()
            if q<b[0]: b=(q,p+c[1],c[-1] if k_ else 0,np.sqrt(np.linalg.inv((X/e[:,None]).T@(X/e[:,None]))[-1,-1]))
        out.append(b)
    return out
from scipy.optimize import least_squares
def joint(O,P,r,A,extra=None):
    """Gaia's elements within their errors, both clocks: B's times O, A's times A (or None). -> dict"""
    import weigh as Wg
    E=lambda c,d,m:max(float(np.nan_to_num(r[c],nan=d)),m);P2,T2,e2,w2,K=r['period2'],r['t_periastron2']+J0,r['eccentricity2'],np.radians(r['arg_periastron2']),r['semi_amplitude_primary2']
    sg=np.array([E('period2_error',.02*P2,1e-4*P2),E('t_periastron2_error',.2*P2,.002*P2),E('eccentricity2_error',.1,.01),np.radians(E('arg_periastron2_error',90,1)),E('semi_amplitude_primary2_error',.2*K,.02*K)])
    tb,eb=O[:,1],np.hypot(O[:,2]*1.3,.4/1440)
    def el(p): return P2+p[0]*sg[0],T2+p[3]*sg[3]/2/np.pi*P2+p[1]*max(.35*sg[1],.01*P2),float(np.clip(e2+p[2]*sg[2],0,.9)),w2+p[3]*sg[3],max(K+p[4]*sg[4],.1)
    k0=fit(O,P,r)[1];n=np.round((tb-tb[0]-k0[2]*(C.orbit(tb,P2,T2,e2,w2,K)-C.orbit(tb[:1],P2,T2,e2,w2,K)))/k0[1])
    if A is not None: nA,tA,eA,Z=A;s2=Q.rob(Z,tA,eA)[1]
    def res(p,full=False):
        a=el(p);y=C.orbit(tb,*a[:4],a[4]);X=np.c_[np.ones(len(tb)),n];t=tb-tb.mean()+np.exp(p[5])*y;c=np.linalg.lstsq(X/eb[:,None],t/eb,rcond=None)[0];v=(t-X@c)/eb;o=[v,p[:5]]
        if A is not None:
            y=C.orbit(tA,*a[:4],a[4])+Wg.pull(tA,a[0],a[1],a[2],a[3],r['P1'],0,0)/(1+np.exp(p[5]));c2,ra,_=Q.rob(Z,tA-y,eA*r['scale'],8);o.append(np.sign(ra)*np.sqrt(18*(np.sqrt(1+(ra/3)**2)-1)))
        return (c,v,o) if full else np.concatenate(o)
    b=min((least_squares(res,[0,0,0,x,0,np.log(q)],max_nfev=80) for x in(-1,0,1) for q in(.8,1.6)),key=lambda z:z.cost);V=np.linalg.inv(b.jac.T@b.jac);a=el(b.x);c,v,o=res(b.x,True);k=np.exp(b.x[5]);f=lambda a:1.0361e-7*a[4]**3*a[0]*(1-a[2]**2)**1.5
    G=np.random.default_rng(1).multivariate_normal(b.x,V,4000);m=np.array([[f(el(g))*(1+np.exp(g[5]))**2,f(el(g))*(1+np.exp(g[5]))**2*np.exp(g[5])] for g in G])
    return dict(chi2=2*b.cost,chi2_B=(v**2).sum(),nB=len(tb),nA=0 if A is None else len(tA),chi2_A=0 if A is None else (o[2]**2).sum(),straight_B=fit(O,P,r)[0][0],P2=a[0],T2=a[1],e2=a[2],w2=np.degrees(a[3]),K2=a[4],ratio=k,e_ratio=k*V[5,5]**.5,MB=np.median(m[:,0]),MB_lo=np.percentile(m[:,0],16),MB_hi=np.percentile(m[:,0],84),MA=np.median(m[:,1]),MA_lo=np.percentile(m[:,1],16),MA_hi=np.percentile(m[:,1],84),pulls=b.x[:5],line=c,t0=tb.mean(),n=n,PB=c[1],x=b.x,V=V)
if __name__=='__main__':
    D=S.load();k=pd.read_csv(C.W+'known.csv');x=C.pairs().set_index('tic')
    s=pd.read_parquet(C.W+'sample.parquet').merge(pd.read_csv(C.W+'tic.csv',dtype={'source_id':str})[['source_id','tic']],on='source_id').set_index('tic');new=None;f=os.path.expanduser('~/.cache/duet-unseen/two-newest.pkl')
    if os.path.exists(f) and '-old' not in sys.argv: new={q:v for q,v in pickle.load(open(f,'rb')).items() if not isinstance(v,str)}
    J={};GA={t:g for t,g in pd.read_csv(C.H+'times.csv.gz').groupby('tic')};wg=pd.read_csv(C.H+'weigh.csv').set_index('tic');sc=wg.scale.to_dict()
    for t,P in B.items():
        r=s.loc[t]
        try: P,O,c=halves(t,D,k[k.tic==t][['P','T0','h']].values,P,new)
        except Exception as ex: print(t,repr(ex)[:80]);continue
        if len(O)<5: print(t,'few',len(O));continue
        a,b=fit(O,P,r);w=[fit(O,P,r,True,o)[0] for o in(.25,.5,.75)];amp=r.semi_amplitude_primary2*r.period2*np.sqrt(1-r.eccentricity2**2)/2/np.pi/299792.458*1440
        print(f'{t} A {r.period:.3f} d, wide {r.period2:.1f} +- {r.period2_error:.1f} d, A swings +-{amp:.1f} min; B {b[1]:.6f} d, {len(O)} times in {len(set(O[:,0]))} sectors, err {np.median(O[:,2])*1440:.1f} min | straight {a[0]:.1f}, Gaia {b[0]:.1f} kB {b[2]:.2f} +- {b[3]:.2f}, orbit off by 1/4 1/2 3/4: '+' '.join(f'{z[0]:.1f}({z[2]:.1f})' for z in w),flush=True)
        A=None
        if t in GA: z=C.data(GA[t]);A=z if z is not None and len(z[0])>4 else None
        r=r.copy();r['P1']=x.P[t] if t in x.index else r['period'];r['scale']=sc.get(t,1.) or 1.;j=joint(O,P,r,A);J[t]=(j,O,P);print(f"      both clocks: chi2 {j['chi2']:.1f} for {j['nB']} B and {j['nA']} A times (B alone {j['chi2_B']:.1f}, straight {j['straight_B']:.1f}; A {j['chi2_A']:.1f}); M_A/M_B {j['ratio']:.2f} +- {j['e_ratio']:.2f}; M_A {j['MA']:.2f} ({j['MA_lo']:.2f}-{j['MA_hi']:.2f}), M_B {j['MB']:.2f} ({j['MB_lo']:.2f}-{j['MB_hi']:.2f}) Msun / sin^3 i; P2 {j['P2']:.1f} e2 {j['e2']:.2f} K2 {j['K2']:.1f}, pulls "+' '.join(f'{v:+.1f}' for v in j['pulls']),flush=True)
    pickle.dump(J,open(C.W+'quad'+('-old' if '-old' in sys.argv else '')+'.pkl','wb'))
