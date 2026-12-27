"""The outer orbit and the third star of a compact triple from its eclipse times alone, with Gaia DR4's outer orbit as a prior: three stars in one plane, integrated (three_body.py).
Free: the pair's e cos w and e sin w, the outer period, periastron time, e cos w and e sin w, and m3 over the pair's mass; a straight line in cycle number is taken out of the residuals, so the mean clock and epoch need no search.  An astrometric orbit does not say
which body leads, so each row has two branches, w as published (0) and w + 180 deg (1).  The pair's mass (PAIR below) enters only through the light travel.  Times have a floor of 0.7 min.
Run from the repository root (needs numba, scipy):
  python3 reviews/duet-findings/triples/compact/clock.py hop SEC N rows|row:branch ...     shake the best known solutions for SEC seconds in N chains (solutions.json); with SKIP=104,105 those sectors are left out (solutions-without.json)
  python3 .../clock.py show [rows]                                       both branches of every row
  python3 .../clock.py foretell rows                                     the left-out sectors (SKIP, or all of 2026) against solutions-without.json and against a straight clock
  python3 .../clock.py forecast rows                                     eclipses of 2027 January to May (forecast.csv)
  python3 .../clock.py profile SEC rows                                  chi2 with m3 / pair held on a grid, beside weigh.py's chi2 for the same ratio (profile.csv)
  python3 .../clock.py ratios SEC rows|row:branch                        the same grid without weigh.py, for rows not weighed (ratios.csv)"""
import sys,os;D=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,D);from three_body import *;import json,time,pandas as pd;from multiprocessing import Pool
o=pd.read_csv(D+'rows.csv').set_index('row_id');TW=2*math.pi;SKIP=tuple(int(v) for v in os.environ.get('SKIP','').split(',') if v);SOL=D+('solutions-without.json' if SKIP else 'solutions.json')
PAIR=dict(R4140=(1.2,.6),R4141=(.51,.95),R4142=(1.4,.97),R4143=(1.2,.95),R4144=(1.,.95),R4146=(1.2,.95),R4149=(1.62,.9),R4150=(2.,.9),R4151=(2.6,.97),R4160=(1.1,.3),R4683=(2.,.9),R4766=(2.,.9),R4769=(2.,.8),R4763=(1.4,.97),R4768=(1.3,.9),R4767=(1.7,.8),R4770=(2.2,.7),R4771=(2.,.7),R4777=(2.4,.9),R4776=(1.7,.6))     # Msun, m2/m1
class Fit:
    def __init__(s,r,skip=SKIP,free=False,fl=None):
        M,q=PAIR[r]
        x=o.loc[r];s.r=r;s.x=x;d=pd.read_csv(D+f'events/{r}.csv');s.all=d;d=d[~d.sector.isin(skip)]
        s.p=d[d.kind=='pri'];s.s=d[d.kind=='sec'];p=s.p;A=np.polyfit(p.cycle,p.btjd,1,w=1/np.hypot(p.err_min,5));s.Pm,s.Tm=A;s.n0=int(p.cycle.iloc[len(p)//2]);s.T1=A[1]+A[0]*s.n0
        s.extra=0;s.sec=len(s.s)>=3;s.ph=float(np.median((s.s.btjd-A[1])/A[0]-s.s.cycle)) if s.sec else .5;s.M=M;s.q=q;s.free=free
        s.lo=min(d.btjd)-3*A[0];s.hi=max(d.btjd)+3*A[0];s.fl=fl or .7;s.D=d
        s.Tp=x.Tp;k=round((s.T1-s.Tp)/x.P2);s.Tp+=k*x.P2;s.sP=max(np.hypot(x.eP2,.003*x.P2),1e-3);s.sT=math.hypot(x.eTp,abs(k)*x.eP2);s.sT0=x.eTp;s.k=k;s.TpG=x.Tp
        s.se=max(x.ee2,.02);s.sw=math.radians(max(x.ew2,3)) if x.ew2==x.ew2 else 1.;s.kap=0.
    def run(s,y,lo=None,hi=None,**k):
        h1,k1,P2,Tp,ec,es,m3=y[:7];P1=s.Pm*(1+s.kap*m3);S=setup(P1,s.T1,h1,k1,P2,Tp,math.hypot(ec,es),math.atan2(es,ec),m3*s.M,s.M,s.q,**k);return ecl(S,P1,s.T1,lo or s.lo,hi or s.hi)
    def cal(s,y):
        """osculating period that gives the seen mean period"""
        for _ in range(3): E=s.run(y);t=E[E[:,1]>0,0];n=np.arange(len(t));P=np.polyfit(n,t,1)[0];s.kap-=(P/s.Pm-1)/y[6]
    def ts(s,y,**k):
        E=s.run(y,**k);a=E[E[:,1]>0];b=E[E[:,1]<0];return a,b
    def oc(s,y,d=None,**k):
        """seen minus model with a line in cycle number taken out"""
        a,b=s.ts(y,**k);tp,ts=a[:,0],b[:,0];ip=np.argmin(np.abs(tp-s.T1));np_=np.arange(len(tp))-ip+s.n0
        i=np.argmin(np.abs(ts-(s.T1+s.ph*s.Pm)));ns=np.arange(len(ts))-i+s.n0
        g=lambda n,N,T:np.interp(n,N,T)
        rp=(s.p.btjd.values-g(s.p.cycle.values,np_,tp))*1440;rs=(s.s.btjd.values-g(s.s.cycle.values,ns,ts))*1440 if s.sec else np.zeros(0)
        ep=np.hypot(s.p.err_min.values,s.fl);es=np.hypot(s.s.err_min.values,s.fl) if s.sec else np.zeros(0)
        n=np.r_[s.p.cycle.values,s.s.cycle.values+s.ph] if s.sec else s.p.cycle.values;r=np.r_[rp,rs];e=np.r_[ep,es];n=n-s.n0
        A=np.c_[np.ones(len(n)),n]/e[:,None];z=np.linalg.lstsq(A,np.clip(r,-400,400)/e,rcond=None)[0];s.line=z;return (r-z[0]-z[1]*n)/e,r-z[0]-z[1]*n
    def pri(s,y,br):
        h1,k1,P2,Tp,ec,es,m3=y[:7];e2=math.hypot(ec,es);w=math.atan2(es,ec);x=s.x;dw=(w-math.radians(x.w2)-br*math.pi+math.pi)%TW-math.pi
        q=[(m3-.5)/3,h1/.3,k1/.3]
        if not s.free: q+=[(P2-x.P2)/s.sP,((Tp-s.TpG)-round((Tp-s.TpG)/x.P2)*P2)/s.sT0/1.2,(e2-x.e2)/s.se,dw/s.sw/1.2]
        else: q+=[max(0,e2-.7)*30]
        return np.array(q)
    def res(s,y,br,soft=0):
        if math.hypot(y[4],y[5])>.9 or math.hypot(y[0],y[1])>.8: return np.full(len(s.p)+len(s.s)*s.sec+(4 if s.free else 7)+s.extra,1e3)
        r=s.oc(y)[0]
        if soft: r=np.sign(r)*np.sqrt(np.log1p((r/soft)**2)*2)*1.
        else: r=r/np.sqrt(1+(r/8)**2*.5)
        return np.r_[r,s.pri(y,br)*(1 if not soft else .5)]
    def solve(s,y,br,ladder=(20,5,0),nf=14):
        LO=np.array([-.5,-.5,s.x.P2*.3 if s.free else s.x.P2-6*s.sP,-1e9,-.9,-.9,.01]);HI=np.array([.5,.5,s.x.P2*3 if s.free else s.x.P2+6*s.sP,1e9,.9,.9,4.]);xs=np.array([.002,.02,s.x.P2*.002,s.x.P2*.03,.05,.05,.05])
        for z in ladder:
            s.cal(y);f=lambda u:s.res(u,br,z)
            J=lambda u:(lambda f0:np.array([(f(u+h*g)-f0)/(h*g).sum() for h in np.diag(xs*.01) for g in[1 if ((u+h)<HI).all() else -1]]).T)(f(u))
            y=least_squares(f,np.clip(y,LO+1e-9,HI-1e-9),J,bounds=(LO,HI),x_scale=xs,max_nfev=nf).x
        s.cal(y);R=s.res(y,br);return float((R**2).sum()),y
    def start(s,rng,br):
        x=s.x;e2=np.clip(x.e2+rng.normal()*s.se,.01,.85);w=math.radians(x.w2)+br*math.pi+rng.normal()*s.sw;P2=x.P2+rng.normal()*s.sP;h=math.pi/2*(s.ph-.5)
        return np.array([h+1e-4,rng.normal(0,.03 if abs(h)<.01 else .15),P2,s.TpG+rng.normal()*s.sT0+s.k*P2,e2*math.cos(w),e2*math.sin(w),rng.uniform(.15,.8)])
def desc(F,c,y):
    r,m=F.oc(np.array(y));n=len(r);return f'{F.r} chi2 {c:.0f} (times {(r**2).sum():.0f}/{n}) rms {np.sqrt(np.mean(m**2)):.1f} min | m3/M {y[6]:.3f} P2 {y[2]:.3f} e2 {math.hypot(y[4],y[5]):.3f} w2 {math.degrees(math.atan2(y[5],y[4]))%360:.0f} Tp {y[3]:.1f} e1 {math.hypot(y[0],y[1]):.4f}'
def hop(a):
    r,br,seed,sec,ys=a;F=Fit(r);rng=np.random.default_rng(seed);t0=time.time();best=None
    for y in ys or rough(r,br,seed,.3*sec):
        F.kap=0
        try: q=F.solve(np.array(y),br,(20,5,0),10)
        except Exception: continue
        if best is None or q[0]<best[0]: best=q
    if best is None: return r,br,1e9,[0.]*7
    cur=best;k=0
    while time.time()-t0<sec:
        s=[1.,3.,.3][k%3];k+=1;y=F.start(rng,br) if k%7==0 else cur[1]+s*rng.normal(size=7)*np.array([.0002,.01,F.sP*.4,F.x.P2*.012,.03,.03,.05*max(cur[1][6],.2)])
        try: q=F.solve(y,br,(4,0),9)
        except Exception: continue
        if q[0]<cur[0]+4*rng.exponential(): cur=q
        if q[0]<best[0]: best=q
    return r,br,best[0],best[1].tolist()
def rough(r,b,seed,sec):
    """the best six of as many random starts as fit in sec seconds"""
    F=Fit(r);rng=np.random.default_rng(seed);c=[];t0=time.time()
    while time.time()-t0<sec:
        y=F.start(rng,b);F.kap=0
        try:
            F.cal(y)
            if F.sec:
                for _ in range(2): R=F.oc(y)[1];g=np.median(R[len(F.p):])-np.median(R[:len(F.p)]);y[0]+=np.clip(g/1440/F.Pm*math.pi/2,-.1,.1)
            v=float((F.res(y,b,20)**2).sum())
        except Exception: continue
        if v==v: c.append((v,y.tolist()))
    return [y for c_,y in sorted(c)[:6]]
def held(a):
    """the best fit with m3 over the pair held at g"""
    r,br,g,sec,y=a;F=Fit(r);pr=F.pri;F.pri=lambda y_,b:np.r_[pr(y_,b),(y_[6]-g)/(.002*g)];F.extra=1;y=np.array(y);k=y[6]/g;y[6]=g;rng=np.random.default_rng(int(g*1e4));t0=time.time();best=None;n=0;y[4:6]*=min(max(k,.6),1.6) if math.hypot(*y[4:6])*k<.6 else 1
    while best is None or time.time()-t0<sec:
        z=(best[1] if best else y).copy()
        if n: z=z+[1.,2.5,.4][n%3]*rng.normal(size=7)*np.array([.0002,.01,F.sP*.4,F.x.P2*.012,.03,.03,0])
        n+=1
        try: q=F.solve(z,br,(4,0),9)
        except Exception:
            if n>6: return r,br,g,1e9,None
            continue
        if best is None or q[0]<best[0]: best=q
    return r,br,g,best[0],best[1].tolist()
def load(f): return json.load(open(f)) if os.path.exists(f) else {}
def keys(A): return [(a.split(':')[0],int(b)) for a in A for b in(a.split(':')[1:] or '01')]
if __name__=='__main__':
    m,A=(sys.argv[1:2] or ['show'])[0],sys.argv[2:]
    if m=='hop':
        Z=load(SOL);K=keys(A[2:]);J=[]
        for r,b in K: ys=[Z[f'{r}:{b}'][1]] if f'{r}:{b}' in Z else None;J+=[(r,b,int(time.time())%10**6+i,float(A[0]),ys) for i in range(int(A[1]))]
        with Pool(4) as p: R=p.map(hop,J,chunksize=1)
        for r,b,c,y in sorted(R):
            if len(sys.argv)>5 or len({q[0] for q in R})==1: print('  ',r,b,round(c),np.round(y,3))
            if c<1e8 and(f'{r}:{b}' not in Z or c<Z[f'{r}:{b}'][0]): Z[f'{r}:{b}']=[round(c,2),y]
        json.dump(Z,open(SOL,'w'),indent=0);A=A[2:]
    if m in('hop','show'):
        Z=load(SOL)
        for r,b in keys(A) if A else sorted((k.split(':')[0],int(k[-1])) for k in Z): F=Fit(r);c,y=Z[f'{r}:{b}'];y=np.array(y);F.cal(y);print(f'branch {b}',desc(F,c,y),'| against DR4 (sigma): P2 %.1f, Tp %.1f, e2 %.1f, w2 %.1f'%tuple(F.pri(y,b)[3:]))
    if m=='foretell':
        Z=load(D+'solutions-without.json')
        for r,b in keys(A):
            d=pd.read_csv(D+f'events/{r}.csv');h=d[d.sector.isin(SKIP)] if SKIP else d[d.sector>98];F=Fit(r,skip=tuple(h.sector.unique()));c,y=Z[f'{r}:{b}'];y=np.array(y);F.cal(y);F.oc(y);z=F.line.copy();F.hi=h.btjd.max()+30;pr,se=F.ts(y);V=[];U=[];E=[]
            for kd,Q,off,g0 in(('pri',pr[:,0],0.,F.p),('sec',se[:,0],F.ph,F.s)):
                g=h[h.kind==kd]
                if len(g)==0 or len(g0)<4: continue
                i=np.argmin(np.abs(Q-(F.T1+off*F.Pm)));n=np.arange(len(Q))-i+F.n0;V+=list((g.btjd-np.interp(g.cycle,n,Q))*1440-z[0]-z[1]*(g.cycle+off-F.n0));U+=list((g.btjd-np.polyval(np.polyfit(g0.cycle,g0.btjd,1,w=1/np.hypot(g0.err_min,1)),g.cycle))*1440);E+=list(np.hypot(g.err_min,F.fl))
            V,U,E=map(np.array,(V,U,E));print(f'{r} branch {b}: {len(V)} eclipses of sectors '+' '.join(map(str,sorted(h.sector.unique())))+f' never fitted: foretold to {np.sqrt((V**2).mean()):.1f} min rms (mean {V.mean():+.1f}, chi2 {((V/E)**2).sum():.0f}); a straight clock misses by {np.sqrt((U**2).mean()):.1f} min rms (chi2 {((U/E)**2).sum():.0f})')
    if m=='forecast':
        Z=load(SOL);O=[]
        for r in A:
            b='01'[int(Z.get(f'{r}:1',[1e9])[0]<Z.get(f'{r}:0',[1e9])[0])];F=Fit(r);y=np.array(Z[f'{r}:{b}'][1]);F.cal(y);F.oc(y);z=F.line.copy();F.hi=4540.
            for kd,Q,off in(('deeper',F.ts(y)[0],0.),('other',F.ts(y)[1],F.ph)):
                i=np.argmin(np.abs(Q[:,0]-(F.T1+off*F.Pm)));n=np.arange(len(Q))-i+F.n0;t=Q[:,0]+(z[0]+z[1]*(n+off-F.n0))/1440
                O+=[(r,kd,round(v,4),str(np.datetime64('2014-12-08T12:00')+np.timedelta64(int(round(v*1440)),'m')).replace('T',' '),round((v-F.Tm-F.Pm*(k+off))*1440,1)) for v,k in zip(t,n) if v>4402]
        pd.DataFrame(O,columns='row_id eclipse btjd utc late_min'.split()).sort_values(['row_id','btjd']).to_csv(D+'forecast.csv',index=False,lineterminator='\n')
    if m=='profile':
        import weigh as W;Z=load(SOL);G=[.2,.3,.42,.55,.7,.85,1.05,1.4];K=keys(A[1:])
        with Pool(4) as p: R=p.map(held,[(r,b,g,float(A[0]),Z[f'{r}:{b}'][1]) for r,b in K for g in G],chunksize=1)
        O=[]
        for r,b,g,c,y in R:
            if y is None: continue
            w=W.weigh(r,g);v=w[3];O.append(dict(row_id=r,branch=b,ratio=g,chi2_clock=c,chi2_light=w[0],m1=v['m'][0],m2=v['m'][1],m3=v['m'][2],L3=v['L3'],P2=y[2],e2=math.hypot(*y[4:6]),w2=math.degrees(math.atan2(y[5],y[4]))%360))
        O=pd.DataFrame(O).round(3);f=D+'profile.csv';P=pd.read_csv(f) if os.path.exists(f) else None
        if P is not None: O=pd.concat([P[~P.set_index(['row_id','branch']).index.isin(O.set_index(['row_id','branch']).index)],O])
        O.sort_values(['row_id','branch','ratio']).to_csv(f,index=False,lineterminator='\n');print(O.to_string(index=False))
    if m=='ratios':
        Z=load(SOL);K=[(r.split(':')[0],int((r+':0').split(':')[1])) for r in A[1:]]
        with Pool(4) as p: R=p.map(held,[(r,b,g,float(A[0]),Z[f'{r}:{b}'][1]) for r,b in K for g in(.15,.25,.4,.6,.9,1.3,2.,3.)],chunksize=1)
        O=pd.DataFrame([(r,b,g,round(c,1),*np.round([y[2],math.hypot(*y[4:6]),math.degrees(math.atan2(y[5],y[4]))%360],3)) for r,b,g,c,y in R if y],columns='row_id branch ratio chi2_clock P2 e2 w2'.split());O.to_csv(D+'ratios.csv',index=False,lineterminator='\n');print(O.to_string(index=False))
