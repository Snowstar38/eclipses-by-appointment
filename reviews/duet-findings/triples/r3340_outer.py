"""R3340 (TIC 239208882): the outer orbit that TESS's three sectors left open, from seven eclipses that ZTF caught in 2018-2023.
Three stars in one plane, seen edge-on (the pair's inclination does not change), integrated with a 6th-order symplectic scheme; light travel included.  Fitted: TESS's five primaries and five secondaries (third-bodies/tic239208882/events.csv, TESS-SPOC), the fall of e sin w, and ZTF's 1,504 points one by one (r3340-ztf.csv; an eclipse of 72 ppt and 4.4 h at every foretold primary; chi2 capped at 25 a point).
Steps, from the repository root:  python3 reviews/duet-findings/triples/r3340_outer.py scan N SEED [retro]   N starts, outer periods 100-700 d, on the times (TESS's, and ZTF's by eclipse)
                                  python3 reviews/duet-findings/triples/r3340_outer.py tess N SEED           the same without ZTF, then ZTF's light held against each solution
                                  python3 reviews/duet-findings/triples/r3340_outer.py hop N SEC SEED         the N best of the scan shaken and refitted for SEC seconds each
                                  python3 reviews/duet-findings/triples/r3340_outer.py light N               the N best on ZTF's light itself, and what each foretells (r3340-outer.json)
                                  python3 reviews/duet-findings/triples/r3340_outer.py show                  (needs numba, scipy)"""
import os;os.environ['OMP_NUM_THREADS']='1';os.environ['NUMBA_NUM_THREADS']='1'
import sys,json,math,time,numpy as np,pandas as pd;from numba import njit;from scipy.optimize import least_squares;from multiprocessing import Pool
D=os.path.dirname(os.path.abspath(__file__));CK=os.path.expanduser('~/.cache/duet-switch');G=2.9591220828559e-4;C=173.1446327;TR=2555.79485;DT=.4;SG=1
W=np.array([.784513610477560,.235573213359357,-1.17767998417887,0,-1.17767998417887,.235573213359357,.784513610477560]);W[3]=1-W.sum();CC=np.r_[W[0]/2,(W[1:]+W[:-1])/2,W[-1]/2];DD=np.r_[W,0]      # Yoshida's 6th order
@njit(cache=True)
def run(m,r,v,dt,n):
    X=np.empty((n+1,3,4));c=CC*dt;d=DD*dt
    for s in range(n+1):
        for i in range(3): X[s,i,0]=r[i,0];X[s,i,1]=r[i,1];X[s,i,2]=v[i,0];X[s,i,3]=v[i,1]
        for k in range(8):
            for i in range(3): r[i,0]+=c[k]*v[i,0];r[i,1]+=c[k]*v[i,1]
            if d[k]!=0:
                for i in range(3):
                    for j in range(i+1,3):
                        a=r[j,0]-r[i,0];b=r[j,1]-r[i,1];q=G*d[k]/(a*a+b*b)**1.5
                        v[i,0]+=m[j]*q*a;v[i,1]+=m[j]*q*b;v[j,0]-=m[i]*q*a;v[j,1]-=m[i]*q*b
    return X
def kep(mu,P,e,w,f,sg=1):
    a=(mu*(P/2/math.pi)**2)**(1/3);p=a*(1-e*e);r=p/(1+e*math.cos(f));u=f+w;k=math.sqrt(mu/p);return np.array([r*math.cos(u),sg*r*math.sin(u)]),np.array([-k*(math.sin(u)+e*math.sin(w)),sg*k*(math.cos(u)+e*math.cos(w))])
def body(x):
    P1,T1,h1,k1,P2,l2,h2,k2,m3,M=x;m2=.28/1.28*M;m1=M-m2;e1=math.hypot(h1,k1);W1=math.atan2(k1,h1);e2=math.hypot(h2,k2);W2=math.atan2(k2,h2)
    r1,v1=kep(G*M,P1,e1,W1,math.pi/2-W1);r2,v2=kep(G*(M+m3),P2,e2,W2,l2-W2,SG)          # at T1 the small star is in front; the outer star stands at angle l2
    m=np.array([m1,m2,m3]);b=-m3/(M+m3)*r2;vb=-m3/(M+m3)*v2;R=np.array([b-m2/M*r1,b+m1/M*r1,b+r2]);V=np.array([vb-m2/M*v1,vb+m1/M*v1,vb+v2]);return m,R,V
def ecl(x,t0,t1):
    """times of primaries and secondaries as seen, with cycle numbers; e sin w at each primary"""
    out=[];T1=x[1]
    for sg,span in((-1,T1-t0),(1,t1-T1)):
        m,R,V=body(x);n=int(span/DT)+2;S=run(m,R.copy(),V.copy(),sg*DT,n);t=T1+sg*DT*np.arange(n+1);d=S[:,1]-S[:,0];i=np.where(d[:-1,0]*d[1:,0]<0)[0]
        h=sg*DT;f0,f1,g0,g1=d[i,0],d[i+1,0],d[i,2]*h,d[i+1,2]*h;u=f0/(f0-f1)
        for _ in range(4): H=(2*u**3-3*u**2+1)*f0+(u**3-2*u**2+u)*g0+(3*u**2-2*u**3)*f1+(u**3-u**2)*g1;Hp=(6*u**2-6*u)*(f0-f1)+(3*u**2-4*u+1)*g0+(3*u**2-2*u)*g1;u=u-H/Hp
        z=(1-u)*d[i,1]+u*d[i+1,1];b=((m[0]*S[:,0]+m[1]*S[:,1])/(m[0]+m[1]))[:,1];zb=(1-u)*b[i]+u*b[i+1];tt=t[i]+u*h-(zb-0)/C
        for p in(1,-1): k=z*p>0;q=np.sort(tt[k]);out.append((p,q))
        # e sin w
        if sg>0: mu=G*(m[0]+m[1]);X,Z,U,Vz=d[:,0],d[:,1],d[:,2],d[:,3];L=X*Vz-Z*U;r=np.hypot(X,Z);es=(-U*L/mu-Z/r);ES=(t,es)
    pr=np.unique(np.round(np.concatenate([q for p,q in out if p>0]),6));se=np.unique(np.round(np.concatenate([q for p,q in out if p<0]),6));pr=pr[np.r_[True,np.diff(pr)>1]];se=se[np.r_[True,np.diff(se)>1]];return pr,se,ES
E_=pd.read_csv(D+'/../../2026-12-20-next-400-second-look/third-bodies/tic239208882/events.csv');E_=E_[E_['product']=='tess-spoc'];TP=E_[E_.kind=='primary'][['t_mid','t_err_min']].values;TS=E_[E_.kind=='secondary'][['t_mid','t_err_min']].values
if not (np.abs(TP[:,0]-3274.16689)<.01).any(): TP=np.r_[TP,[[3274.16689,.8]]]
ZT=np.array([(-77,.1,.7),(-57,.72,.25),(-56,.55,.3),(-45,-.6,1.3),(-38,1.02,.3),(-30,1.2,1.),(-17,.4,1.1)]);ZT=np.c_[TR+17.1057*ZT[:,0]+ZT[:,1]/24,ZT[:,2]/24]
L=pd.read_csv(D+'/r3340-ztf.csv').values;LT,LY,LS=L[:,0].astype(float),L[:,1].astype(float),np.hypot(L[:,2].astype(float),.004);USE=dict(ztf=True,light=False)
near=lambda T,t:T[np.abs(T[:,None]-t[None]).argmin(0)] if len(T) else np.full(len(t),1e4)
def model(pr): x=np.abs(near(pr,LT)-LT);return .072*np.clip((.0917-x)/(.0917*.5),0,1)
def chiz(pr): return np.minimum(((LY-model(pr))/LS)**2,25).sum()-np.minimum((LY/LS)**2,25).sum()
def res(x,full=False,z=None):
    e2=math.hypot(x[6],x[7])
    N=13+(len(ZT) if USE['ztf'] and not USE['light'] else 0)+(len(LT) if USE['light'] else 0)
    if e2>.92: return np.full(N,1e3)
    pr,se,(t,es)=ecl(x,1200. if USE['ztf'] else 2540.,3300.)
    if len(pr)<3 or len(se)<3: return np.full(N,1e3)
    f=1. if z is None else z;r=[(near(pr,TP[:,0])-TP[:,0])*1440/np.hypot(TP[:,1],.5)/f,(near(se,TS[:,0])-TS[:,0])*1440/np.hypot(TS[:,1],1)/f];g=lambda a:np.interp(a,t,es)
    r.append([(g(2563)+.02)/.04,(g(3272)-g(2563)+.04)/.02,(x[9]-1.28)/.1]);USE['ztf'] and not USE['light'] and r.append((near(pr,ZT[:,0])-ZT[:,0])/ZT[:,1]/(1 if z is None else z**.5))
    if USE['light']: r.append((LY-model(pr))/LS*(np.abs(LY-model(pr))/LS<5)+5*(np.abs(LY-model(pr))/LS>=5))
    return np.concatenate(r)
XS=np.array([.01,.0005,.003,.02,3.,.15,.05,.05,.03,.1])
LO=np.array([16.8,TR-.02,-.35,-.25,70,-30,-.65,-.65,.003,.9]);HI=np.array([17.4,TR+.02,-.15,.2,1200,40,.65,.65,2.,1.7])
def lsq(x,z,n):
    J=lambda y,*a:np.array([(res(np.clip(y+h,LO,HI),z=z)-res(np.clip(y-h,LO,HI),z=z))/(np.clip(y+h,LO,HI)-np.clip(y-h,LO,HI)).sum() for h in np.diag(XS*.02)]).T
    return least_squares(lambda y:res(y,z=z),np.clip(x,LO+1e-9,HI-1e-9),J,bounds=(LO,HI),x_scale=XS,loss='soft_l1' if z>1 else 'linear',max_nfev=n)
def one(a):
    seed,P2=a;rng=np.random.default_rng(seed);best=None
    for _ in range(40):
        e2=rng.uniform(0,.6);w2=rng.uniform(0,2*math.pi);x=np.array([17.103+rng.normal(0,.01),TR,-.2487+rng.normal(0,.002),rng.normal(-.02,.03),P2*rng.uniform(.98,1.02),rng.uniform(0,2*math.pi),e2*math.cos(w2),e2*math.sin(w2),rng.uniform(.05,.6),1.28]);c=np.log1p(res(x,z=20.)**2).sum()
        if best is None or c<best[0]: best=(c,x)
    x=best[1]
    try:
        for z in(30.,6.,1.): q=lsq(x,z,15 if z>1 else 30);x=q.x
    except Exception: return None
    return float(2*q.cost),x.tolist()
def hop(a):
    x0,seed,n=a;rng=np.random.default_rng(seed);x=np.array(x0);c=float((res(x)**2).sum());t0=time.time()
    while time.time()-t0<n:
        y=x+rng.normal(0,1,10)*XS*np.array([1,1,1,1,3,2,2,2,2,.7])*rng.choice([.2,.6,1.5])
        try:
            q=lsq(y,6.,8);q=lsq(q.x,1.,14)
            if 2*q.cost<c-.01: c,x=float(2*q.cost),q.x
        except Exception: pass
    return c,x.tolist()
def lit(x):
    global DT;DT=.25;USE['light']=True
    try: q=lsq(np.array(x),1.,12);C_=np.linalg.pinv((q.jac*XS).T@(q.jac*XS))*np.outer(XS,XS);return float(2*q.cost),q.x.tolist(),C_.tolist()
    except Exception as ex: print(repr(ex)[:99]);return None
def line(c,x):
    x=np.array(x);u=USE['ztf'];USE['ztf']=True;pr,se,_=ecl(x,1200.,4900.);USE['ztf']=u;f=pr[(pr>4380)&(pr<4900)];oc=[(t-TR-17.1057*round((t-TR)/17.1057))*24 for t in f];K=29.785*x[8]/(x[8]+x[9])*((x[8]+x[9])/(x[4]/365.25))**(1/3)/math.sqrt(1-x[6]**2-x[7]**2)
    return 'chi2 %.1f  P2 %.2f m3 %.3f e2 %.3f w2 %.0f M %.2f e1 %.4f w1 %.1f P1 %.4f | ZTF light dchi2 %.0f | pair K %.1f km/s | 2027 O-C h %s'%(c,x[4],x[8],math.hypot(x[6],x[7]),math.degrees(math.atan2(x[7],x[6]))%360,x[9],math.hypot(x[2],x[3]),math.degrees(math.atan2(x[3],x[2]))%360,x[0],chiz(pr),K,' '.join('%+.1f'%o for o in oc[1:9]))
if __name__=='__main__':
    m=sys.argv[1]
    if m in('scan','tess'):
        USE['ztf']=m=='scan';n,s=int(sys.argv[2]),int(sys.argv[3]);SG=-1 if 'retro' in sys.argv else 1;f=f'{CK}/r3340-{m}{"-retro" if SG<0 else ""}.json';os.makedirs(CK,exist_ok=True);P=np.exp(np.random.default_rng(s).uniform(np.log(100),np.log(700),n))
        with Pool(4) as p: Q=[q for q in p.imap_unordered(one,[(s*10000+i,v) for i,v in enumerate(P)],chunksize=2) if q]
        Q=sorted(Q+(json.load(open(f)) if os.path.exists(f) else []));json.dump(Q[:400],open(f,'w'));K=[]
        for c,x in Q:
            if all(abs(x[4]/y[4]-1)>.01 or abs(x[8]-y[8])>.03 for _,y in K): K.append((c,x))
        for c,x in K[:14]: print(line(c,x),flush=True)
    if m=='hop':                          # shake and refit the leaders of a scan, SEC seconds each
        USE['ztf']='notztf' not in sys.argv;SG=-1 if 'retro' in sys.argv else 1;f=f'{CK}/r3340-{"scan" if USE["ztf"] else "tess"}{"-retro" if SG<0 else ""}.json';Q=json.load(open(f));K=[];n,sec,seed=(int(v) for v in sys.argv[2:5])
        for c,x in Q:
            if all(abs(x[4]/y[4]-1)>.01 or abs(x[8]-y[8])>.03 for _,y in K): K.append((c,x))
        with Pool(4) as p: W=p.map(hop,[(x,seed+i,sec) for i,(c,x) in enumerate(K[:n])],chunksize=1)
        W=[list(w) for w in W];json.dump(sorted(W+[list(q) for q in Q])[:400],open(f,"w"));[print(line(c,x),flush=True) for c,x in sorted(W)]
    if m=='light':
        Q=json.load(open(f'{CK}/r3340-scan.json'));K=[];n=int(sys.argv[2]);DT=.25
        for c,x in Q:
            if all(abs(x[4]/y[4]-1)>.01 or abs(x[8]-y[8])>.03 for _,y in K): K.append((c,x))
        USE['light']=True
        with Pool(4) as p: W=sorted([w for w in p.map(lit,[x for c,x in K[:n]],chunksize=1) if w])
        json.dump([dict(chi2=c,x=x,cov=v) for c,x,v in W],open(D+'/r3340-outer.json','w'));[print(line(c,x),flush=True) for c,x,v in W]
    if m=='show':
        W=json.load(open(D+'/r3340-outer.json'));DT=.2;print('The solutions, on all the light (chi2 against the best):');[print('  %+.1f '%(w['chi2']-W[0]['chi2']),line(w['chi2']-len(LT),w['x'])) for w in W]
        x=np.array(W[0]['x']);V=np.array(W[0]['cov']);rng=np.random.default_rng(1);S=[np.clip(v,LO,HI) for v in rng.multivariate_normal(x,V,60)];names=['P1','T1','e1 cos w1','e1 sin w1','P2','angle of star 3 at T1','e2 cos w2','e2 sin w2','m3','m1 + m2'];print('Best solution (osculating at BTJD %.3f):'%TR);[print('  %-22s %11.4f +- %.4f'%(a,b,c)) for a,b,c in zip(names,x,np.sqrt(np.diag(V)))]
        pr,se,_=ecl(x,-60.,5300.);A=[ecl(s,-60.,5300.) for s in S];sd=lambda t,i:float(np.std([near(a[i],np.array([t]))[0]-t for a in A]))*24
        print('TESS primaries, seen less model (min):',np.round((TP[:,0]-near(pr,TP[:,0]))*1440,1),' secondaries:',np.round((TS[:,0]-near(se,TS[:,0]))*1440,1))
        print("ZTF's eclipses: mid-eclipse foretold, nights' points within 3 h (hours from the middle: ppt seen, ppt foretold)");M=model(pr)*1e3
        for t in pr[(pr>1190)&(pr<3300)]:
            k=np.abs(LT-t)<.09
            if k.any(): print('  %.3f '%t,'  '.join('%+.2f: %.0f, %.0f'%((a-t)*24,b*1e3,q) for a,b,q in sorted(zip(LT[k],LY[k],M[k]))[:14]))
        for v,nt in((1615.0774,'6.5 ppt low'),(1233.0375,'16.4 ppt low')): t=near(pr,np.array([v]))[0];print("Gaia's visit of BTJD %.4f (%s) comes %+.2f +- %.2f h from the middle of the nearest primary"%(v,nt,(v-t)*24,sd(t,0)))
        for sg,lab in((1,'in front of'),(-1,'behind')):
            o=[]
            for a,b in((1000,5300),):
                y=x.copy();mm,R,Vv=body(y)
                for s_,span in((-1,TR+60),(1,5300-TR)): n=int(span/DT)+1;Z=run(mm,R.copy(),Vv.copy(),s_*DT,n);t=TR+s_*DT*np.arange(n+1);d=Z[:,2]-(mm[0]*Z[:,0]+mm[1]*Z[:,1])[:]/(mm[0]+mm[1]);i=np.where(d[:-1,0]*d[1:,0]<0)[0];o+=[t[j]+s_*DT*d[j,0]/(d[j,0]-d[j+1,0]) for j in i if d[j,1]*sg>0]
            print(f'third star {lab} the pair (BTJD):',np.round(sorted(o),1))
        iso=lambda t:str(np.datetime64('2014-12-08T12:00')+np.timedelta64(int(round(t*1440)),'m')).replace('T',' ');print('To come (UTC):');[print('  primary %s +- %.1f h (72 ppt, 4.4 h)   secondary after %.3f d'%(iso(t),sd(t,0),(se[se>t][0]-t))) for t in pr[(pr>4390)&(pr<4760)]]
