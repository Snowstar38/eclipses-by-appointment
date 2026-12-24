"""How much third light does R3091's eclipse shape allow? Full-frame cubes at 200 s (sectors 67, 95, 102, 103; 3x3 pixels), every whole primary centred,
flattened with a line over T14/2 +- 0.12 d and stacked per sector in 4-min bins. A quadratically limb-darkened disc crossed by a dark one
(200-s smear): k, b, speed shared; one flux scale per sector (1 = undiluted; third light L3 = 1 - scale), u1, u2 = 0.30, 0.24 +- 0.10 (F-G star in TESS).
Errors from the out-of-eclipse scatter. L3 is stepped for the least diluted sector. Then what k and b mean: the stellar density for DR4's
e and w, the companion's radius for a 1.0-1.5 Rsun star, and the secondary's depth, stacked at its own phase.
Run from the repository root:  python3 reviews/duet-findings/triples/r3091_thirdlight.py > reviews/duet-findings/triples/r3091-thirdlight-output.txt   (network, about 1 min)"""
import os,sys,math,numpy as np
from scipy.optimize import least_squares
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(H,'..','timing'));_a,sys.argv=sys.argv,['x']
import cube_retime as CR
sys.argv=_a
P,T0,T14=8.172390256,3027.4047,3.97/24;SEC=(67,95,102,103);TEFF=(6020,150);LOC=os.environ.get('R3091_CACHE')
def get(s):
    if LOC: z=np.load(f'{LOC}/s{s}.npz');return s,z['t'],z['f']
    r=CR.cube_lc(s,338.287311,-75.250368);return s,r[0],r[1]
x_=(np.arange(160)+.5)/160;mu=np.sqrt(1-x_**2)
def loss(z,k,u1,u2):
    W=x_*(1-u1*(1-mu)-u2*(1-mu)**2);W=W/W.sum();z=np.abs(z)[:,None];r=x_[None,:]
    c=(r*r+z*z-k*k)/np.maximum(2*r*z,1e-9);f=np.where(z+r<=k,1.,np.where((z>=r+k)|(r>=z+k),0.,np.arccos(np.clip(c,-1,1))/np.pi));return (f*W).sum(1)
def tr(t,k,b,v,u1,u2,sm=200/3600): return sum(loss(np.hypot(b,v*(t+d*sm)),k,u1,u2) for d in(-.333,0,.333))/3        # t in hours
def main():
    with Pool(4) as p: L={s:(t,f) for s,t,f in p.map(get,SEC)}
    ST={};S2={};n_={}
    for s,(t,f) in L.items():
        X=[];Y=[];X2=[];Y2=[];ne=0
        for n in range(math.floor((t[0]-T0)/P),math.ceil((t[-1]-T0)/P)+1):
            c=T0+n*P;m=np.abs(t-c)<T14/2+.14
            if m.sum()<.9*(T14+.28)*432: continue
            x,y=t[m]-c,f[m]
            def r(p): q=1-p[2]*loss(np.hypot(.3,1.25*(x-p[0])*24/2.),.22,.3,.24)/.052;bl=1;A=np.c_[q,q*x];co,*_=np.linalg.lstsq(A,y,rcond=None);return y-A@co
            z=min((least_squares(r,[d,0,.05],x_scale=[.002,1,.01]) for d in(-.01,.01)),key=lambda q:q.cost);d=z.x[0];x=x-d;o=np.abs(x)>T14/2+.012;o&=np.abs(x)<T14/2+.125
            q=np.polyfit(x[o],y[o],1);X.append(x*24);Y.append(y/np.polyval(q,x));ne+=1
        for n in range(math.floor((t[0]-T0)/P)-1,math.ceil((t[-1]-T0)/P)+1):
            c=T0+(n+.52271)*P;m=np.abs(t-c)<.3
            if m.sum()<.9*.6*432: continue
            x,y=t[m]-c,f[m];o=np.abs(x)>.12;q=np.polyfit(x[o],y[o],1);X2.append(x*24);Y2.append(y/np.polyval(q,x))
        ST[s]=tuple(map(np.concatenate,(X,Y)));n_[s]=ne
        if X2: S2[s]=tuple(map(np.concatenate,(X2,Y2)))
    D=[]
    for s,(x,y) in ST.items():
        b=np.floor(x*15).astype(int);u=np.unique(b);u=u[np.abs(u/15)<(T14/2+.12)*24];a=np.array([(x[b==k].mean(),np.mean(y[b==k]),(b==k).sum()) for k in u]);o=np.abs(x)>T14*12+.4;sd=1.4826*np.median(np.abs(y[o]-np.median(y[o])));D.append((s,a[:,0],a[:,1],sd/np.sqrt(a[:,2])));print(f's{s}: {n_[s]} whole primaries, {len(x)} frames, scatter {sd*1e3:.2f} ppt')
    N=sum(len(d[1]) for d in D)
    def res(p,L3=None):
        k,b,v,u1,u2=p[:5];sc=p[5:9].copy()
        if L3 is not None: sc=sc/sc.max()*(1-L3)
        r=[(y-1-c0-c1*x+q*tr(x-t0,k,b,v,u1,u2))/e for (s,x,y,e),q,c0,c1,t0 in zip(D,sc,p[9:13],p[13:17],p[17:21])];return np.r_[np.concatenate(r),(u1-.30)/.1,(u2-.24)/.1,(p[5:9].max()-1)*10 if L3 is not None else 0]
    def fit(L3):
        best=None
        for k0,b0 in((.25,.6),(.35,.4)):
            k=k0*1.;z=least_squares(res,np.r_[k,b0,math.sqrt((1+k)**2-b0**2)/1.98,.3,.24,np.ones(4),np.zeros(12)],kwargs=dict(L3=L3),bounds=(np.r_[.05,0,.1,0,-.3,np.full(4,.05),np.full(12,-.5)],np.r_[1.2,1.8,2,1,1,np.full(4,1.5),np.full(12,.5)]),x_scale=np.r_[.01,.05,.02,.1,.1,np.full(4,.03),np.full(12,.002)],max_nfev=80)
            if best is None or z.cost<best.cost: best=z
        return best
    print(f'{N} bins; third light of the least diluted sector stepped:')
    G=[0,.1,.2,.3,.4,.5,.6,.7]
    global _f;_f=fit
    with Pool(4) as p: Z=p.map(_w,G)
    c0=min(2*z.cost for z in Z);X=np.concatenate([a for a,_ in S2.values()]);Y=np.concatenate([b for _,b in S2.values()]);b_=np.floor(X*6).astype(int);u=np.unique(b_);n=np.array([(b_==k).sum() for k in u]);u=u[n>.6*np.median(n)]
    X,Y,EY=np.array([(X[b_==k].mean(),Y[b_==k].mean(),1.25*np.std(Y[b_==k])/(b_==k).sum()**.5) for k in u]).T;EY=np.full(len(Y),np.median(EY))
    rng=np.random.default_rng(2)
    for l,z in zip(G,Z):
        k,b,v,u1,u2=z.x[:5];sc=z.x[5:9]/z.x[5:9].max()*(1-l)
        def r2(p):                                      # second eclipse: same bodies at (1+es)/(1-es) times the distance; the dark disc's light is uniform and fully behind
            f=(1+p[0])/(1-p[0]);w=lambda t:np.hypot(b*f,v/f*(t-p[1]));cov=lambda q:np.where(q<=1-k,1.,np.where(q>=1+k,0.,(1+k-q)/(2*k)));return (Y-1-p[3]-p[4]*X+p[2]*cov(w(X)))/EY
        q=min((least_squares(r2,[e,0,.005,0,0],x_scale=[.02,.05,.001,.001,.001],bounds=([-.4,-1,0,-.1,-.1],[.4,1,.1,.1,.1])) for e in(.05,.15)),key=lambda q:q.cost);es=q.x[0];ees=np.linalg.inv(q.jac.T@q.jac)[0,0]**.5
        ec=math.pi/2*(.52271+q.x[1]/24/P-.5);e2=es*es+ec*ec;arR=v*P*24*math.sqrt(1-e2)/2/math.pi/(1+es);rho=.01343*arR**3/P**2         # (M1+M2)/R1^3, solar
        d=[]
        for _ in range(4000):                           # light: M1 1.12+-0.10, Gaia DR3 Teff 6020+-150 K, DR4 parallax and extinction give the share of G light star 1 can supply
            m=rng.normal(1.12,.10);T=rng.normal(TEFF[0],TEFF[1]);R=((m+m*.3)/(rho*float(np.clip(1+3*rng.normal(0,min(ees,.04)/(1+es)),.5,2))))**(1/3);x=T-5772;bc=.06+6.731e-5*x-6.647e-8*x*x+2.859e-11*x**3;Mg=4.74-5*math.log10(R)-10*math.log10(T/5772)-bc;Mo=12.438+5*math.log10(rng.normal(1.3486,.02)/100)-rng.uniform(.0,.2);d.append((R,10**(-.4*(Mg-Mo)),m))
        R,sh,m=np.array(d).T;R2=k*np.median(R);K=212.9*R2/(1.12+R2)**(2/3)/P**(1/3)/math.sqrt(1-e2)
        print(f'  L3 {l:.1f}: chi2 {2*z.cost:.1f} (+{2*z.cost-c0:.1f}) k {k:.3f} b {b:.2f} scales {np.round(sc,3)} | second eclipse {q.x[2]*1e3:.2f} ppt, e sin w {es:+.3f}+-{ees:.3f}, chi2 {2*q.cost:.0f}/{len(X)-5} | a/R1 {arR:.1f}, density {rho:.2f}, R1 {np.median(R):.2f}, companion {R2:.2f} Rsun (K1 near {K:.0f} km/s if as many Msun), surface brightness ratio {q.x[2]/(1-l)/k**2:.3f}; star 1 gives {np.median(sh):.2f} ({np.quantile(sh,.16):.2f}-{np.quantile(sh,.84):.2f}) of the G light, {1-l:.1f} asked')
    # the light-travel orbit of the timing (r3091-cube-vs-lc.csv primaries, cubes + 7.47 min), circular, and the least third mass that can make it
    import csv
    from scipy.optimize import brentq
    R=[r for r in csv.DictReader(open(os.path.join(H,'..','timing','r3091-cube-vs-lc.csv'))) if r['kind']=='pri']
    t=np.array([float(r['btjd']) for r in R]);o=np.array([float(r['lc_oc']) if r['lc_oc'] else float(r['cube_oc'])+7.47 for r in R]);e=np.hypot([float(r['lc_err']) if r['lc_oc'] else float(r['cube_err']) for r in R],.5)
    print('light travel, circular, pair 1.12 + 0.38 Msun: outer period, chi2 for 4, half-amplitude, least third mass (edge-on)')
    for P3 in range(3500,10001,500):
        a=2*np.pi*(t-2700)/P3;A=np.c_[np.ones(len(t)),t-2700,np.sin(a),np.cos(a)];co,*_=np.linalg.lstsq(A/e[:,None],o/e,rcond=None);h=math.hypot(co[2],co[3]);au=h*60/499.005
        m3=brentq(lambda m:((P3/365.25)**2*(1.50+m))**(1/3)*m/(1.50+m)-au,1e-3,1e3);print(f'  {P3} d: chi2 {(((A@co-o)/e)**2).sum():.1f}, {h:.1f} min = {au:.2f} au, m3 >= {m3:.2f}')
    for s,(x,y) in S2.items():
        i=np.abs(x)<1.3;o=np.abs(x)>3.0;print(f's{s} second eclipse: {1e3*(np.median(y[o])-np.median(y[i])):.2f} +- {1e3*1.25*np.std(y[o])/i.sum()**.5:.2f} ppt')
def _w(l): return _f(l)
if __name__=='__main__': main()
