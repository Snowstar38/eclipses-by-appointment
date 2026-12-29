"""Thuban (alpha Draconis, TIC 165991532): a third star behind its shifting eclipses.  Two eclipsing stars and a third, followed whole by gravity (rebound), against ten TESS eclipses (2-minute light, sectors 14-76, in half-hour means: light.npz) and the path Gaia DR4 reads for the pair in its velocities.
The two stars' masses are held at 3.186 and 2.431 Msun (Pavlovski et al. 2022); eccentricity and long axis lean on the published ones; 120 ppm an point.
  python3 thuban.py times      each eclipse against the mean shape of its kind: when, how deep, how long     -> times-output.txt
  python3 thuban.py two        two stars alone, and with tilt, axis, shape and period drifting steadily      -> two-output.txt
  python3 thuban.py three N    N random starts, light and Gaia's curve (GAIA=0: light alone) -> three.json   (4 min for 60)
  python3 thuban.py profile    the best at each length of the wide orbit                     -> profile.json, profile-output.txt
  python3 thuban.py hold N     starts that never saw 2024, and what they say of it           -> hold-output.txt
  python3 thuban.py forecast   coming eclipses, and the tilt through the years               -> forecast-output.txt"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,json,time,numpy as np,rebound
from multiprocessing import Pool
from scipy.optimize import least_squares,minimize_scalar
from scipy.interpolate import CubicSpline,LSQUnivariateSpline
H=os.path.dirname(os.path.abspath(__file__))+'/';G=2.959122082855911e-4;CC=173.1446;RS=0.00465047;GAIA=os.environ.get('GAIA','1')=='1'
_z=np.load(H+'light.npz');_e=np.r_[0,np.cumsum(_z['meta'][:,4].astype(int))];DAT=[(int(m[0]),int(m[1]),int(m[2]),m[3],_z['t'][a:b],_z['y'][a:b]) for m,a,b in zip(_z['meta'],_e,_e[1:])];FULL=DAT[:]
M1,M2=3.186,2.431
# light lost by star A when a dark disc of radius r (in units of A's) sits at z; linear+quadratic limb darkening by rings
def table(r,u,N=160,Z=260):
    z=np.linspace(0,1+r,Z);x=(np.arange(N)+.5)/N;x=np.sqrt(x)      # equal-area rings
    I=1-u*(1-np.sqrt(1-x*x));T=I.mean();L=[]
    for q in z:
        if q==0: a=np.where(x<r,np.pi,0.)
        else: c=(x*x+q*q-r*r)/(2*x*q);a=np.arccos(np.clip(c,-1,1))
        L.append((I*a/np.pi).mean()/T)
    return z,np.array(L)
T0=2500.
def sim(p,third=True):
    P1,tp1,e1,w1,i1,P2,tp2,e2,w2,i2,O2,m3=p
    s=rebound.Simulation();s.G=G;s.add(m=M1);a=(G*(M1+M2)*P1**2/4/np.pi**2)**(1/3);s.add(m=M2,a=a,e=e1,omega=w1+np.pi,inc=i1,Omega=0.,M=2*np.pi*(T0-tp1)/P1)
    if third and m3>0: a2=(G*(M1+M2+m3)*P2**2/4/np.pi**2)**(1/3);s.add(m=m3,a=a2,e=e2,omega=w2+np.pi,inc=i2,Omega=O2,M=2*np.pi*(T0-tp2)/P2)
    s.move_to_com();s.t=T0;return s
# sky: x,y; +z away from us (w is the primary's, as in velocities)
def tracks(p,third=True):
    s=sim(p,third);O={}
    J=sorted(range(len(DAT)),key=lambda j:-DAT[j][3])
    for sg in(-1,1):
        s=sim(p,third);L=[j for j in range(len(DAT)) if (DAT[j][3]>T0)==(sg>0)];L.sort(key=lambda j:sg*DAT[j][3])
        for j in L:
            c=DAT[j][3];s.integrate(c);q=[]
            ss=s.copy()      # positions from a copy, +-0.75 d
            pos=[]
            ss.integrate(c-.75)
            for u in np.linspace(-.75,.75,9): ss.integrate(c+u);P=ss.particles;pos.append([[P[k].x,P[k].y,P[k].z] for k in(0,1)])
            O[j]=np.array(pos)
    return O
def light(th,third=True,full=False):
    p=th[:12];R1,R2,J,u1,u2=th[12:17];O=tracks(p,third);z1,l1=table(R2/R1,u1);z2,l2=table(R1/R2,u2) ;F1=1.;F2=J*(R2/R1)**2;o=[];mod=[]
    for j,(k,s,n,c,t,y) in enumerate(DAT):
        cs=CubicSpline(c+np.linspace(-.75,.75,9),O[j]);v=cs(t);dv=cs(t,1);a=v[:,0]-0*dv[:,0];b=v[:,1]
        # each star seen where it was when its light left: shift by z/c
        A=a-dv[:,0]*(a[:,2:3]/CC);Bb=b-dv[:,1]*(b[:,2:3]/CC);d=np.hypot(A[:,0]-Bb[:,0],A[:,1]-Bb[:,1])/RS;behind=a[:,2]>b[:,2]        # star 1 behind -> primary eclipse
        los=np.interp(d/R1,z1,l1,right=0)*F1 if behind.mean()>.5 else np.interp(d/R2,z2,l2,right=0)*F2
        m=1-los/(F1+F2);X=np.c_[m,m*(t-c)];w=1/1.2e-4;q=np.linalg.lstsq(X,y,rcond=None)[0];r=(y-X@q)*w;o.append(r);mod.append((X@q,r))
    return (np.concatenate(o),mod) if full else np.concatenate(o)
def conv(q):
    """q: P1,Tpri,e1cosw,e1sinw,i1, lnP2,Tq,e2,w2,i2,O2,m3,R1,R2,J,u1,u2"""
    e=np.hypot(q[2],q[3]);w=np.arctan2(q[3],q[2]);v=np.pi/2-w;E=2*np.arctan2(np.sqrt(1-e)*np.sin(v/2),np.sqrt(1+e)*np.cos(v/2));tp=q[1]-(E-e*np.sin(E))*q[0]/2/np.pi
    return np.r_[q[0],tp,e,w,q[4],np.exp(q[5]),q[6],q[7],q[8:]]
SC=np.array([.003,.01,.003,.003,.01,.05,40,.1,.5,.3,.3,.1,.05,.05,.03,.1,.1])
LO=np.array([51.3,2621.3,.3,.05,1.40,np.log(180),-1e5,0,-20,.2,-20,0,4.,1.5,.3,0,0]);HI=np.array([51.55,2621.8,.5,.3,1.5707,np.log(40000),1e5,.85,20,np.pi-.2,20,2.5,6.,3.5,1.6,1,1])
def pri(q):
    e=np.hypot(q[2],q[3]);w=np.degrees(np.arctan2(q[3],q[2]));return np.array([(e-.422)/.003,(w-21.4)/.6,(q[15]-.35)/.12,(q[16]-.35)/.12])
TG=np.linspace(-60,1800,14);SV=.55       # Gaia's span; km/s given to each of 14 points on its curve
def kep(t,P,T,e,w):
    M=2*np.pi*(t-T)/P;E=M+0
    for _ in range(80): E=M+e*np.sin(E)
    v=2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2));return np.cos(v+w)+e*np.cos(w)
GZ=2.0365*kep(TG,2427.4,-1165.998+936.875,.171,np.radians(135.0))
def gaia(q):
    """the pair's own speed along the line of sight against Gaia's second orbit, constant free"""
    try:
        s=sim(conv(q)[:12]);o=[]
        for x in TG[::-1]: s.integrate(x);p=s.particles;o.append((M1*p[0].vz+M2*p[1].vz)/(M1+M2)*1731.46)
    except Exception: return np.full(14,100.)
    d=(np.array(o[::-1])-GZ)/SV;return d-d.mean()
def res(q,third=True,g=None):
    g=GAIA if g is None else g;n=sum(len(d[4]) for d in DAT)
    try: r=light(conv(q),third)
    except Exception: r=np.full(n,1e3)
    r=np.sign(r)*np.sqrt(50*(np.sqrt(1+(r/5)**2)-1));return np.r_[r,pri(q),gaia(q)] if (g and third) else np.r_[r,pri(q)]
q0=np.array([51.4175,2621.5419,.422*np.cos(np.radians(21.4)),.422*np.sin(np.radians(21.4)),np.radians(85.4),np.log(2427),-229,.17,2.36,1.5,0,0,4.93,2.33,.9,.4,.4]);F2=[0,1,2,3,4,12,13,14,15,16]
def two():
    b=None
    for i1 in(84.8,85.4,86.):
        x=q0[F2].copy();x[4]=np.radians(i1)
        def f(x): q=q0.copy();q[F2]=x;return res(q,False)
        z=least_squares(f,x,x_scale=SC[F2],bounds=(LO[F2],HI[F2]),max_nfev=60);b=z if b is None or z.cost<b.cost else b
    q=q0.copy();q[F2]=b.x;return 2*b.cost,q
def start(a):
    seed,q2=a;g=np.random.default_rng(seed);q=q2.copy();P2=np.exp(g.uniform(np.log(1200),np.log(9000)));q[5]=np.log(P2);q[6]=g.uniform(1000,1000+P2);q[7]=g.uniform(0,.5);q[8]=g.uniform(0,6.28);q[9]=np.arccos(g.uniform(-.7,.7));q[10]=g.uniform(-np.pi,np.pi);q[11]=g.uniform(.1,.6)
    try: z=least_squares(res,q,x_scale=SC,bounds=(LO,HI),max_nfev=35);return 2*z.cost,z.x.tolist()
    except Exception: return 1e9,q.tolist()
def say(c,q):
    th=conv(np.array(q));r=light(th);g=gaia(np.array(q));m=np.degrees(np.arccos(np.cos(th[4])*np.cos(th[9])+np.sin(th[4])*np.sin(th[9])*np.cos(th[10])));return f'chi2 {c:.1f}: light {(r**2).sum():.1f} of {len(r)}, Gaia curve {(g**2).sum():.1f} of 14 (no third star {(((GZ-GZ.mean())/SV)**2).sum():.1f}); P2 {th[5]:.0f} d, periastron {th[6]:.0f}, e2 {th[7]:.2f}, m3 {th[11]:.2f} Msun, lean between the orbits {m:.0f} deg, i1 {np.degrees(th[4]):.2f}, R {th[12]:.2f} {th[13]:.2f}'
def do_two():
    c,q=two();print(f'two stars alone: chi2 {c:.0f} for {sum(len(d[4]) for d in DAT)} points');global tracks;keep=tracks;b=None
    def tr2(th,D):
        P,tp,e,w,i=th[:5];a=(G*(M1+M2)*P**2/4/np.pi**2)**(1/3);O={}
        for j,(k,s,n,c,t,y) in enumerate(DAT):
            u=c+np.linspace(-.75,.75,9);yr=(c-2500)/365.25;W=w+D[0]*yr;I=i+D[1]*yr;ec=float(np.clip(e+D[2]*yr,0,.9));M=2*np.pi*((u-tp)/P+D[3]*1e-6*(u-2500)**2/P);E=M+0
            for _ in range(60): E=M+ec*np.sin(E)
            v=2*np.arctan2(np.sqrt(1+ec)*np.sin(E/2),np.sqrt(1-ec)*np.cos(E/2));r=a*(1-ec*np.cos(E));y_=r*np.sin(v+W);rel=np.c_[r*np.cos(v+W),y_*np.cos(I),y_*np.sin(I)];O[j]=np.stack([rel*M2/(M1+M2),-rel*M1/(M1+M2)],1)
        return O
    def f(x):
        global tracks;p=q0.copy();p[F2]=x[:10];th=conv(p);tracks=lambda _,third=True:tr2(th,x[10:]*np.array([.001,.001,.001,1.]));return res(p,False)
    for s in range(4): z=least_squares(f,np.r_[q[F2],np.random.default_rng(s).normal(0,.3,4)],bounds=(np.r_[LO[F2],[-30]*4],np.r_[HI[F2],[30]*4]),x_scale=np.r_[SC[F2],1,1,1,1],max_nfev=60);b=z if b is None or z.cost<b.cost else b
    print(f'long axis, tilt, shape and period each drifting steadily: chi2 {2*b.cost:.0f}');tracks=keep
def do_three(n=60):
    c,q=two()
    with Pool(4) as p: O=sorted(p.imap_unordered(start,[(i,q) for i in range(int(n))]),key=lambda o:o[0])
    json.dump(O[:12],open(H+('three.json' if GAIA else 'three-light.json'),'w'))
    for c,q in O[:8]: print(say(c,q),flush=True)
def _prof(a):
    P2,x=a;x=np.array(x);x[5]=np.log(P2);x[11]=np.clip(x[11]*(P2/6000)**.7,.05,2.4);fr=[i for i in range(17) if i!=5]
    def f(y): q=x.copy();q[fr]=y;return res(q)
    z=least_squares(f,x[fr],x_scale=SC[fr],bounds=(LO[fr],HI[fr]),max_nfev=30);q=x.copy();q[fr]=z.x;return P2,2*z.cost,q.tolist()
def do_profile():
    x=[r for r in json.load(open(H+'profile.json')) if r[0]==6000][0][2]      # started from the best of `three`
    with Pool(4) as p: R=p.map(_prof,[(P,x) for P in(2600,3000,3400,3800,4300,5000,6000,7500,9500,12000,16000)],chunksize=1)
    json.dump(R,open(H+'profile.json','w'))
    for P2,c,q in R: print(P2,say(c,q))
def do_hold(n=40):
    DAT[:]=[d for d in FULL if d[1]<70];c,q=two();print(f'seven eclipses of 2019-2022, two stars alone: chi2 {c:.0f}')
    with Pool(4) as p: O=sorted(p.imap_unordered(start,[(500+i,q) for i in range(int(n))]),key=lambda o:o[0])
    DAT[:]=FULL
    def off(q,third):
        r,m=light(conv(np.array(q)),third,True);o=[]
        for (k,s,n,c0,t,y),(yy,_) in zip(DAT,m):
            if s<70: continue
            f=CubicSpline(t,yy)
            def g(d): M=f(np.clip(t-d,t[0],t[-1]));X=np.c_[M,M*(t-c0)];a=np.linalg.lstsq(X,y,rcond=None)[0];return ((y-X@a)**2).sum()
            o.append(f"s{s} {'primary' if k==0 else 'secondary'} {minimize_scalar(g,bounds=(-.03,.03),method='bounded').x*1440:+.1f}")
        return ', '.join(o)
    print('2024 eclipses against two stars, minutes:',off(q,False))
    for c,q in O[:6]: th=conv(np.array(q));print(f'chi2 {c:.1f} P2 {th[5]:.0f} d m3 {th[11]:.2f}: 2024 eclipses against its forecast, minutes: '+off(q,True),flush=True)
def eclipses(q,t1,t2):
    """every eclipse between two dates: middle of the light lost (each star seen where its light left it), kind, hours from first to last touch"""
    th=conv(q);s=sim(th[:12]);o=[];s.integrate(t1);R1,R2,J,u1,u2=th[12:17];last=[];t=t1;L=(table(R2/R1,u1),table(R1/R2,u2))
    while t<t2:
        p=s.particles;t+=.5;s.integrate(t);d=np.hypot(p[0].x-p[1].x,p[0].y-p[1].y)/RS
        if len(last)>=2 and last[-1]<last[-2] and last[-1]<d and last[-1]<25:
            ss=s.copy();g=np.linspace(t-1.4,t+.4,37);D=[]
            for x in g: ss.integrate(x);D.append([[z.x,z.y,z.z] for z in ss.particles[:2]])
            D=np.array(D);cs=CubicSpline(g,D);f=np.linspace(g[0],g[-1],20001);v=cs(f);dv=cs(f,1);A=[v[:,k,:2]-dv[:,k,:2]*(v[:,k,2:3]/CC) for k in(0,1)];y=np.hypot(*(A[0]-A[1]).T)/RS;w=f[y<R1+R2];k=0 if D[18,0,2]>D[18,1,2] else 1;z,l=L[k];l=np.interp(y/(R1,R2)[k],z,l,right=0)
            if len(w)>2: o.append(((f*l).sum()/l.sum(),('primary','secondary')[k],(w[-1]-w[0])*24))
        last=(last+[d])[-3:]
    return o
def do_forecast():
    from astropy.time import Time;R=[r for r in json.load(open(H+'profile.json')) if 4200<=r[0]<=9600];E=[eclipses(np.array(q),4600,4760) for _,_,q in R]
    for j in range(len(E[0])): a=np.array([e[j][0] for e in E]);print(E[0][j][1],Time(a.mean()+2457000,format='jd').iso[:16],'UTC (barycentre), solutions spread +-%.0f min, %.1f h long'%(np.ptp(a)*720,np.mean([e[j][2] for e in E])))
    for P2,_,q in R:
        o=[]
        for yr in(1880,1900,1920,1940,1960,1980,2000,2020,2040,2060,2100): s=sim(conv(np.array(q))[:12]);s.integrate(2500+365.25*(yr-2021.8));o.append(f'{yr} {np.degrees(s.particles[1].orbit(primary=s.particles[0]).inc):.2f}')
        print('wide orbit',P2,'d, tilt of the pair (deg):',' | '.join(o))
def do_times():
    for k,nm,W in((0,'primary',.36),(1,'secondary',.31)):
        E=[d for d in DAT if d[0]==k];D=[0.]*len(E);A=[1.]*len(E);Z=[]
        for _,s,n,c,t,y in E: x=t-c;o=abs(x)>W+.02;p=np.polyfit(x[o],y[o],1) if (x[o]<0).any() and (x[o]>0).any() else [0,np.median(y[o])];Z.append((x,1-y/np.polyval(p,x)))
        for it in range(15):
            X=np.concatenate([z[0]-d for z,d in zip(Z,D)]);Y=np.concatenate([z[1]/q for z,q in zip(Z,A)]);m=abs(X)<W+.06;i=np.argsort(X[m]);xs=X[m][i]+np.arange(m.sum())*1e-9;sp=LSQUnivariateSpline(xs,Y[m][i],np.linspace(-W-.03,W+.03,17),k=3);f=lambda u:np.where(abs(u)<W+.05,sp(np.clip(u,xs[0],xs[-1])),0);O=[]
            for j,(x,d) in enumerate(Z):
                def chi(v,w=None,full=False): w=np.ones(len(x),bool) if w is None else w;B=np.c_[f(x-v),np.ones(len(x)),x][w];c=np.linalg.lstsq(B,d[w],rcond=None)[0];return c[0] if full else ((d[w]-B@c)**2).sum()
                g=lambda w=None,c=0:minimize_scalar(lambda v:chi(v,w),bounds=(c-.03,c+.03),method='bounded',options=dict(xatol=1e-6)).x;v=g(None,D[j]);O.append((v,chi(v,None,True),(g(x>-.02,v)-g(x<.02,v))*1440 if (x<-.3).any() and (x>.3).any() else np.nan))
            D=[o[0] for o in O];A=[o[1] for o in O]
        n=np.array([e[2] for e in E]);t=np.array([e[3]+d for e,d in zip(E,D)]);c=np.polyfit(n-50,t,1);print(nm,'straight clock P %.5f d'%c[0])
        for e,tt,o in zip(E,t,O): print('  sector %d  BTJD %.5f  off the straight clock %+.1f min  depth x%.4f  longer than the mean by %+.1f min'%(e[1],tt,(tt-np.polyval(c,e[2]-50))*1440,o[1],o[2]))
if __name__=='__main__': globals()['do_'+sys.argv[1]](*sys.argv[2:])
