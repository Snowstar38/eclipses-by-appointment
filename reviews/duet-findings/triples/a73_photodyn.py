"""A73 (TIC 315721826) as three luminous limb-darkened spheres under their own gravity, fitted to all of its QLP light at once (sectors 17-86, 30-min bins): both eclipses as they fade, the extra dip of 2024 May 23 (BTJD 3453.50) and every quiet stretch.
An 8th-order symplectic integrator with light-travel time; each sector's depths may scale by a free factor (prior 1 +- 0.03, neighbours' light).  Gaia's orbit is not used in the fit, only compared.
Steps (search files go to ~/.cache/duet-a73; the result is a73-photodyn.json):
  data, events          the light, and each eclipse's time and depth from it (needs circumbinary/fetch.py's cache)
  fit front|behind N S  N random starts (seed S) fitted to times and depths only; add `times` to stop there
  hop N S, hop2 N S     perturb and refit the best ones, on times and depths, then with the light outside the eclipses
  velocities            Gaia DR4's epoch velocities of star 1 against the model that never saw them, then both together; writes a73-photodyn-rv.json (starts from a73-photodyn.json)
  light FILE            all the light at once from hop2's solutions;  scale: star 1's mass held;  show: the result, crossings, held-out dip, forecasts
Run from the repository root:  python3 reviews/duet-findings/triples/a73_photodyn.py <step>   (needs numba, SciPy, Astropy)"""
import os;os.environ['OMP_NUM_THREADS']='1';os.environ['NUMBA_NUM_THREADS']='1'
import sys,json,math,numpy as np
from numba import njit
from scipy.optimize import least_squares
from scipy.interpolate import CubicSpline
H=os.path.dirname(os.path.abspath(__file__));G=2.9591220828559e-4;RS=.00465047;CD=173.144633;TIC=315721826;T0R=3453.5
def data():
    sys.path.insert(0,os.path.join(H,'..','circumbinary'));import dips as D
    sys.path.insert(0,os.path.join(H,'..','timing'));import time_offsets as TO
    P,T0=17.538553,2870.7434;O=[]
    for s,t,c in D.data()[TIC]:
        f=c['F'].astype(float);ph=((t-T0)/P)%1;m=(np.abs((ph+.5)%1-.5)*P<.32)|(np.abs(ph-.49)*P<.62)|(np.abs(t-3453.5)<.35)
        y=f/D.S.rmed(t,f,~m,1.5)
        if s==85: k=(t>3630.8)&(t<3636.2);o=k&((t<3632.2)|(t>3635.3));y[k]=f[k]/np.polyval(np.polyfit(t[o]-3633,f[o],1),t[k]-3633);m|=k   # the two-day crossing: a straight line through the light on either side
        g=np.diff(t)>.25;ed=np.r_[t[0],t[1:][g],t[:-1][g],t[-1]];ok=np.isfinite(y)&(np.abs(t-3506.)>.5)&(np.min(np.abs(t[:,None]-ed[None]),1)>.12)
        q=ok&~m;t=t-np.ravel(TO.correction_min(s,t,310.554255,78.340072,tic=TIC))/1440;sd=1.4826*np.median(np.abs(np.diff(y[q])))/1.414;bad=q&(np.abs(y-1)>6*sd+.004)&~((t>3440)&(t<3480));ok&=~bad;t,y=t[ok],y[ok];O+=[(s,a,b,max(sd,4e-4)) for a,b in zip(t,y)]
    np.savetxt(os.path.join(H,'a73-light.csv'),O,fmt=['%d','%.5f','%.6f','%.6f'],delimiter=',',header='sector,btjd,flux,sigma',comments='')
@njit(cache=True)
def acc(x,m,a):
    a[:]=0.
    for i in range(3):
        for j in range(i+1,3):
            d0=x[j,0]-x[i,0];d1=x[j,1]-x[i,1];d2=x[j,2]-x[i,2];r=d0*d0+d1*d1+d2*d2;r=G/(r*math.sqrt(r))
            a[i,0]+=r*m[j]*d0;a[i,1]+=r*m[j]*d1;a[i,2]+=r*m[j]*d2;a[j,0]-=r*m[i]*d0;a[j,1]-=r*m[i]*d1;a[j,2]-=r*m[i]*d2
_Y=[.13020248308889008087881763,.56116298177510838456196441,-.38947496264484728640807860,.15884190655515560089621075,-.39590389413323757733623154,.18453964097831570709183254,.25837438768632204729397911,.29501172360931029887096624];Y8=np.array(_Y+[-.60550853383003451169892108]+_Y[::-1])   # Kahan and Li's 17-stage 8th-order symplectic step
@njit(cache=True)
def track(x0,v0,m,h,n):
    """Positions and velocities at steps of h; 25 steps a pair orbit keep the clock to seconds over 8 yr."""
    X=np.zeros((n+1,3,3));V=np.zeros((n+1,3,3));x=x0.copy();v=v0.copy();X[0]=x;V[0]=v;a=np.zeros((3,3));N=len(Y8)
    for k in range(n):
        x+=.5*Y8[0]*h*v
        for i in range(N):
            acc(x,m,a);v+=Y8[i]*h*a;x+=(.5*(Y8[i]+Y8[i+1]) if i<N-1 else .5*Y8[i])*h*v
        X[k+1]=x;V[k+1]=v
    return X,V
NQ=48;_x,_w=np.polynomial.legendre.leggauss(NQ);QR=np.sqrt(.5*(_x+1));U1,U2=.33,.22;_mu=np.sqrt(1-QR**2);QI=(1-U1*(1-_mu)-U2*(1-_mu)**2)*_w;QI/=QI.sum()
@njit(cache=True)
def lost(d,k):
    """Share of a limb-darkened disc of radius 1 hidden by a disc of radius k at distance d."""
    if d>=1+k: return 0.
    s=0.
    for i in range(NQ):
        r=QR[i]
        if r+d<=k: s+=QI[i]
        elif r>=d+k or d>=r+k: continue
        else:
            c=(r*r+d*d-k*k)/(2*r*d);s+=QI[i]*math.acos(min(1.,max(-1.,c)))/math.pi
    return s
@njit(cache=True)
def light(t,Xp,Vp,tp,hp,Xm,Vm,R,L):
    """Flux at times t (3 sub-exposures over 30 min)."""
    n=len(t);F=np.ones(n);p=np.zeros((3,3))
    for q in range(n):
        s=0.
        for u in (-1,0,1):
            tt=t[q]+u*.00694
            for b in range(3):
                te=tt
                for it in range(2):
                    z=te-tp;X,V,sg=(Xp,Vp,1.) if z>=0 else (Xm,Vm,-1.)
                    z=abs(z)/hp;k=int(z)
                    if k>len(X)-2: k=len(X)-2
                    w=z-k;h=sg*hp;a=1-3*w*w+2*w**3;d=w-2*w*w+w**3;e=w**3-w*w;f=3*w*w-2*w**3
                    for c in range(3): p[b,c]=a*X[k,b,c]+d*h*V[k,b,c]+f*X[k+1,b,c]+e*h*V[k+1,b,c]
                    te=tt-p[b,2]/CD
            fl=1.
            for i in range(3):
                for j in range(3):
                    if i!=j and p[j,2]<p[i,2]:
                        dd=math.hypot(p[i,0]-p[j,0],p[i,1]-p[j,1])
                        if dd<R[i]+R[j]: fl-=L[i]*lost(dd/R[i],R[j]/R[i])
            s+=fl
        F[q]=s/3
    return F
NM='P1 T1 h1 k1 i1 P2 Tc2 h2 k2 i2 dO m3 M1 M2 R1 R2 R3 L2 L3'.split()
def kep(P,Tc,e,w,inc,Om,mu,sup=False):
    """Relative state (outer body minus inner) at T0R of an orbit whose body is nearest us (z most negative) at Tc; `sup` sets Tc as the far side."""
    nu=(1.5 if not sup else .5)*math.pi-w;E=2*math.atan2(math.sqrt(1-e)*math.sin(nu/2),math.sqrt(1+e)*math.cos(nu/2));M=E-e*math.sin(E)+2*math.pi*(T0R-Tc)/P;E=M
    for _ in range(50): E-=(E-e*math.sin(E)-M)/(1-e*math.cos(E))
    a=(G*mu*P*P/4/math.pi**2)**(1/3);n=2*math.pi/P;r=1-e*math.cos(E);x=a*(math.cos(E)-e);y=a*math.sqrt(1-e*e)*math.sin(E);vx=-a*n*math.sin(E)/r;vy=a*n*math.sqrt(1-e*e)*math.cos(E)/r
    cw,sw,cO,sO,ci,si=math.cos(w),math.sin(w),math.cos(Om),math.sin(Om),math.cos(inc),math.sin(inc);f=lambda x,y:np.array([x*(cw*cO-sw*sO*ci)+y*(-sw*cO-cw*sO*ci),x*(cw*sO+sw*cO*ci)+y*(-sw*sO+cw*cO*ci),(x*sw+y*cw)*si]);return f(x,y),f(vx,vy)
def state(p,sup):
    P1,T1,h1,k1,i1,P2,Tc2,h2,k2,i2,dO,m3,M1,M2=p[:14];r,v=kep(P1,T1,math.hypot(h1,k1),math.atan2(k1,h1),math.radians(i1),0.,M1+M2);R,V=kep(P2,Tc2,math.hypot(h2,k2),math.atan2(k2,h2),math.radians(i2),math.radians(dO),M1+M2+m3,sup)
    m=np.array([M1,M2,m3]);x=np.array([-r*M2/(M1+M2),r*M1/(M1+M2),R]);u=np.array([-v*M2/(M1+M2),v*M1/(M1+M2),V]);return x-(m[:,None]*x).sum(0)/m.sum(),u-(m[:,None]*u).sum(0)/m.sum(),m
if os.path.exists(os.path.join(H,'a73-light.csv')):
    D_=np.loadtxt(os.path.join(H,'a73-light.csv'),delimiter=',',skiprows=1)
def use(since=0.,thin=1):
    """Light after `since`; quiet stretches (no eclipse, not near a crossing) thinned."""
    global SEC,T,Y,SG,SS,BACK
    a=D_[D_[:,1]>since];e=(np.abs((a[:,1]-2870.7434)/17.538553%1-.5)>.45)|(np.abs((a[:,1]-2870.7434)/17.538553%1-.49)<.07);a=a[e|(np.arange(len(a))%thin==0)|(np.abs(a[:,1]-3453.5)<8)|(np.abs(a[:,1]-3633.5)<2.8)];SEC,T,Y,SG=a.T;SS=[SEC==s for s in np.unique(SEC)];BACK=T0R-T.min()+1
if 'D_' in globals(): use()
HH=.5
def model(p,sup,t=None,back=None,fwd=220):
    t=T if t is None else t;back=back or BACK;x,v,m=state(p,sup);Xp,Vp=track(x,v,m,HH,int(fwd/HH));Xm,Vm=track(x,v,m,-HH,int(back/HH));R=np.array(p[14:17])*RS;L=np.array([1-p[17]-p[18],p[17],p[18]]);return light(t,Xp,Vp,T0R,HH,Xm,Vm,R,L)
def scaled(m):
    """Each sector's own depth factor, fitted with the prior."""
    out=np.empty(len(m));g=[]
    for k in SS:
        a=m[k]-1;w=1/SG[k]**2;c=(np.sum(w*a*(Y[k]-1))+1/.03**2)/(np.sum(w*a*a)+1/.03**2);out[k]=1+c*a;g.append(c)
    return out,np.array(g)
def prior(p):
    ms=lambda M:M**.9 if M<1.05 else M**1.25
    return np.array([(p[12]-1.1)/.15,(p[14]-ms(p[12]))/(.25*p[14]),(p[15]-ms(p[13]))/(.12*p[15]),(p[16]-ms(p[11]))/(.12*p[16]) if p[18]>.002 else 0.,p[2]/.3,p[7]/.3,p[8]/.3])
def resid(p,sup,clip=None):
    m,g=scaled(model(p,sup));s=np.hypot(np.hypot(SG,4e-4),.008*(1-m));r=(Y-m)/s
    if clip: r=np.sign(r)*np.where(np.abs(r)>clip,np.sqrt(np.maximum(2*clip*np.abs(r)-clip**2,0)),np.abs(r))
    return np.r_[r,(g-1)/.03,prior(p)]
WID=20.   # width of the spectral lines (Gaia's resolution, km/s)
def gaiarv():
    import csv
    return np.array(sorted((float(q['obs_time_rv'])-1802.5,float(q['radial_velocity']),float(q['radial_velocity_error'])) for q in csv.DictReader(open(os.path.join(H,'..','..','2026-12-25-fable51-rv-batch2','A73.csv'))) if q['rv_validity_flag']=='true' and q['radial_velocity'])).T
def blend(v,L,wid):
    """Peak of the sum of the three stars' lines, which is what one cross-correlation velocity follows."""
    u=v[0].copy()
    for _ in range(60): w=np.array([l*np.exp(-(u-z)**2/2/wid**2) for l,z in zip(L,v)]);u=(w*v).sum(0)/w.sum(0)
    return u
def lines(p,sup,t0):
    x,v,m=state(p,sup);n=int((T0R-t0.min()+30)/HH);U=track(x,v,m,-HH,n)[1][:,:,2];t=T0R-HH*np.arange(n+1);return 1731.4568*CubicSpline(t[::-1],U[::-1])(t0).T
def speeds(p,sup,L=None,wid=None,k=1.,full=False):
    """Velocities less the model's (star 1's line with stars 2 and 3 under it), a Student t of 4 degrees of freedom, systemic velocity fitted."""
    d=gaiarv();v=k*lines(p,sup,d[0]);r=d[1]-blend(v,[1-p[17]-p[18],p[17],p[18]] if L is None else L,wid or WID);e=np.hypot(d[2],1.5);g=np.median(r)
    for _ in range(25): w=5/(4+((r-g)/e)**2)/e**2;g=(w*r).sum()/w.sum()
    z=(r-g)/e;z=np.sign(z)*np.sqrt(5*np.log1p(z*z/4));return (z,g,r-g,v) if full else z
LO=[16.7,3449.1,-.3,-.3,86,116,3436,-.6,-.6,80,-40,.05,.7,.5,.7,.5,.05,.05,0.];HI=[18.3,3450.6,.3,.3,94,136,3471,.6,.6,100,40,1.6,1.6,1.4,2.2,1.6,1.6,.45,.45]
XS=[.003,.01,.01,.02,.1,.2,.3,.05,.05,.3,1,.05,.05,.05,.03,.03,.05,.01,.01]
def solve(x,sup,n,clip=4): 
    q=least_squares(resid,np.clip(x,np.array(LO)+1e-6,np.array(HI)-1e-6),bounds=(LO,HI),x_scale=XS,args=(sup,clip),max_nfev=n);return q
@njit(cache=True)
def meet(t0,tr,Xp,Vp,Xm,Vm,h0):
    """Observed time, separation (au) and which star is in front (+1 star 2) of the pair's conjunction nearest t0 (the track starts at tr)."""
    t=t0;r=np.zeros((2,3));u=np.zeros((2,3))
    for it in range(9):
        z=t-tr;X,V,sg=(Xp,Vp,1.) if z>=0 else (Xm,Vm,-1.)
        z=abs(z)/h0;k=min(int(z),len(X)-2);w=z-k;h=sg*h0
        for b in range(2):
            for c in range(3):
                r[b,c]=(1-3*w*w+2*w**3)*X[k,b,c]+(w-2*w*w+w**3)*h*V[k,b,c]+(3*w*w-2*w**3)*X[k+1,b,c]+(w**3-w*w)*h*V[k+1,b,c];u[b,c]=(1-w)*V[k,b,c]+w*V[k+1,b,c]
        dx,dy=r[1,0]-r[0,0],r[1,1]-r[0,1];vx,vy=u[1,0]-u[0,0],u[1,1]-u[0,1];st=-(dx*vx+dy*vy)/(vx*vx+vy*vy);t+=min(.6,max(-.6,st))
    return t+.5*(r[0,2]+r[1,2])/CD,math.hypot(dx,dy),1. if r[1,2]<r[0,2] else -1.
def events():
    """Mid-times and depths of the eclipses from the light itself (trapezoids)."""
    use();O=[];f=lambda q,t:1-q[1]*np.clip((q[2]/2-np.abs(t-q[0]))/(q[2]/2*q[3]),0,1)
    for ph,h,kd in((0.,.35,1),(.49,.65,-1)):
        for n in range(-70,60):
            c=2870.7434+(n+ph)*17.538553;k=np.abs(T-c)<h
            if k.sum()<8: continue
            t,y,s=T[k],Y[k],SG[k];d=1-y;b=(d*(d>.4*d.max())).sum();c=(t*d*(d>.4*d.max())).sum()/b;k=np.abs(T-c)<.26;t,y=T[k],Y[k];s=np.hypot(SG[k],.003)
            if (t<c-.05).sum()<4 or (t>c+.05).sum()<4 or (np.abs(t-c)<.05).sum()<3: continue
            q=least_squares(lambda q:(f(q,t)-y)/s,[c,1-y.min(),.28,.7],bounds=([c-.1,.01,.1,.2],[c+.1,.5,.45,1]),x_scale=[.01,.01,.02,.1]);J=np.linalg.pinv(q.jac.T@q.jac)*max(1,2*q.cost/max(1,len(t)-4))
            O.append((kd,q.x[0],max(np.sqrt(J[0,0]),.0012),1-y.min(),q.x[2]*24))
    np.savetxt(os.path.join(H,'a73-events.csv'),sorted(O,key=lambda o:o[1]),fmt=['%d','%.5f','%.5f','%.4f','%.3f'],delimiter=',',header='kind,btjd,err_d,depth,t14_h',comments='')
if os.path.exists(os.path.join(H,'a73-events.csv')): EV=np.loadtxt(os.path.join(H,'a73-events.csv'),delimiter=',',skiprows=1)
def times(p,sup):
    x,v,m=state(p,sup);h=.5;Xp,Vp=track(x,v,m,h,450);Xm,Vm=track(x,v,m,-h,3400);r=[];L=[1-p[17]-p[18],p[17]];R=p[14:16]
    for kd,t,e,d,_ in EV[EV[:,2]<.004]:
        tc,s,k=meet(t,T0R,Xp,Vp,Xm,Vm,h);s/=RS;i=0 if kd>0 else 1;r+=[(t-tc)/math.hypot(TERR,e),(L[i]*lost(s/R[i],R[1-i]/R[i])-d)/(DERR*d) if k==kd else 20.]
    return np.r_[r,prior(p)]
TERR=.003;DERR=.04
def both(p,sup):
    """Times and depths of the pair's eclipses with the light outside them (the dip of BTJD 3453.50 and all the places without one)."""
    r=times(p,sup);m=model(p,sup)-1;q=np.where(QT,(Y-1-m)/np.where(np.abs(T-3453.5)<.35,.001,.002),0.);return np.r_[r,np.sign(q)*np.minimum(np.abs(q),np.sqrt(4*np.abs(q)+1e-12)*1.)]
def quiet(thin):
    global QT
    use(0,thin);ph=((T-2870.7434)/17.538553)%1;QT=(np.abs((ph+.5)%1-.5)*17.54>.36)&(np.abs(ph-.49)*17.54>.68)
def start(rng):
    return [17.538+rng.normal(0,.02),3449.85+rng.normal(0,.02),rng.normal(-.02,.03),rng.normal(0,.08),90+rng.choice([-1,1])*rng.uniform(.6,1.8),rng.uniform(123.5,126.5),3453.5+rng.uniform(-3.5,3.5),rng.normal(0,.15),rng.normal(0,.15),90+rng.normal(0,.5),rng.normal(0,4),rng.uniform(.3,1.1),rng.uniform(1.,1.25),rng.uniform(.8,1.),rng.uniform(1.,1.4),rng.uniform(.8,1.),rng.uniform(.4,.9),rng.uniform(.17,.3),rng.uniform(.01,.12)]
ONLY='times' in sys.argv
def job(a):
    seed,sup,ns=a;rng=np.random.default_rng(seed);best=None
    for _ in range(ns):
        x=start(rng);c=np.log1p((times(x,sup)[:-7]/10)**2).sum()
        if best is None or c<best[0]: best=(c,x)
    x=np.clip(best[1],np.array(LO)+1e-6,np.array(HI)-1e-6)
    try:
        q=least_squares(times,x,bounds=(LO,HI),x_scale=XS,args=(sup,),loss='soft_l1',f_scale=5,max_nfev=50);x=q.x
        if q.cost>4000: return float(2*q.cost),[float(v) for v in x]
        q=least_squares(times,x,bounds=(LO,HI),x_scale=XS,args=(sup,),max_nfev=60);x=q.x
        if ONLY: return float(2*q.cost),[float(v) for v in x]
        use(0,6);q=solve(x,sup,30)
    except Exception as e: return None
    return float(2*q.cost),[float(v) for v in q.x]
def hop(a):
    """Perturb and refit a times-and-depths solution."""
    c,x,sup,seed,n=a;rng=np.random.default_rng(seed);x=np.array(x);lo,hi=np.array(LO)+1e-6,np.array(HI)-1e-6
    for k in range(n):
        y=np.clip(x+rng.normal(0,1,19)*np.array(XS)*rng.choice([.5,2,6]),lo,hi)
        try: q=least_squares(times,y,bounds=(LO,HI),x_scale=XS,args=(sup,),loss='soft_l1',f_scale=3,max_nfev=25);q=least_squares(times,q.x,bounds=(LO,HI),x_scale=XS,args=(sup,),max_nfev=25)
        except Exception: continue
        if 2*q.cost<c: c,x=float(2*q.cost),q.x
    return c,[float(v) for v in x],sup
def hop2(a):
    """Perturb and refit with both(), at errors of 2.6 min and 2.5%, then 1.2 min."""
    global TERR,DERR
    x,sup,seed,n=a;rng=np.random.default_rng(seed);x=np.array(x);lo,hi=np.array(LO)+1e-6,np.array(HI)-1e-6;quiet(10);TERR,DERR=.0008,.02;c=(both(x,sup)**2).sum()
    for k in range(n):
        y=np.clip(x+rng.normal(0,1,19)*np.array(XS)*(0 if k==0 else rng.choice([.3,1,3])),lo,hi);y[18]=max(y[18],.03);q=least_squares(both,y,bounds=(LO,HI),x_scale=XS,args=(sup,),max_nfev=30)
        if 2*q.cost<c: c,x=float(2*q.cost),q.x
    return float(c),[float(v) for v in x],sup
def errors(x,sup):
    """1-sigma errors from the Jacobian, sigma scaled to the light's scatter and widened by 2 for its 2-h correlation."""
    use(0,4);x=np.array(x);r0=resid(x,sup,4);J=np.array([(resid(x+np.eye(19)[i]*XS[i]*.02,sup,4)-resid(x-np.eye(19)[i]*XS[i]*.02,sup,4))/(XS[i]*.04) for i in range(19)]).T;k=2*np.sqrt((r0**2).sum()/len(r0));J[:len(T)]/=k;S=np.array(XS);J=J*S;C=np.linalg.inv(J.T@J);return C*np.outer(S,S)
def crossings(p,sup,t0,t1):
    """Every time one star hides part of another between t0 and t1 (BTJD): time of least light, depth (ppt), length (h)."""
    t=np.arange(t0,t1,.02);m=model(np.array(p),sup,t=t,back=T0R-t0+1,fwd=max(1,t1-T0R+1));k=np.where(1-m>5e-4)[0];O=[]
    for g in np.split(k,np.where(np.diff(k)>1)[0]+1):
        if len(g)<3: continue
        c=t[g][m[g].argmin()]
        x,v,ms=state(np.array(p),sup);n=int(abs(c-T0R)/HH)+1;X=track(x,v,ms,(c-T0R)/n,n)[0][n];w=''.join(f'{j+1} before {i+1} ' for i in range(3) for j in range(3) if i!=j and X[j,2]<X[i,2] and math.hypot(X[i,0]-X[j,0],X[i,1]-X[j,1])<1.15*(p[14+i]+p[14+j])*RS);O.append((float(c),1e3*float(1-m[g].min()),24*float(t[g][-1]-t[g][0]),w))
    return O
def held(a):
    """Refit with M1 held: all lengths, masses and radii start scaled to it."""
    x,sup,M=a;use(0,8);x=np.array(x);q=M/x[12];x[11:14]*=q;x[14:17]*=q**(1/3);global LO,HI;l,h=list(LO),list(HI);l[12],h[12]=M-1e-5,M+1e-5
    for cl,k in((30,12),(8,12),(4,20)): x=least_squares(resid,np.clip(x,np.array(l)+1e-7,np.array(h)-1e-7),bounds=(l,h),x_scale=XS,args=(sup,cl),max_nfev=k).x
    r=resid(x,sup,4);return M,float((r[:-7]**2).sum()),float((r[-7:]**2).sum()),[float(v) for v in x]
def joint(a):
    """Light with star 1's mass held at M (every length, mass and radius starts scaled to it), then the velocities' chi2 there: the light does not care about the scale, the velocities set it."""
    x,sup,M=a;use(0,8);x=np.array(x);q=M/x[12];x[11:14]*=q;x[14:17]*=q**(1/3);l,h=np.array(LO),np.array(HI);l[[11,13,14,15]]=.05,.4,.6,.4;l[12],h[12]=M-1e-5,M+1e-5
    for cl,k in((30,8),(4,15)): x=least_squares(resid,np.clip(x,l+1e-7,h-1e-7),bounds=(l,h),x_scale=XS,args=(sup,cl),max_nfev=k).x
    r=resid(x,sup,4);return float(M),float((speeds(x,sup)**2).sum()),float((r[:len(T)]**2).sum()),float((r[-7:]**2).sum()),[float(v) for v in x]
def refine(a):
    """All the light at once, from a times-and-depths solution; the cap on single points tightens as the fit closes in."""
    x,sup,n,thin=a;use(0,thin);x=np.array(x)
    for cl,k in n: x=solve(x,sup,k,cl).x
    r=resid(x,sup,4);return float((r**2).sum()),[float(v) for v in x],sup
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='data': data()
    if mode=='events': events()
    if mode=='hop2':
        from multiprocessing import Pool
        f=os.path.expanduser('~/.cache/duet-a73/hop2.json');R=sorted(json.load(open(f if os.path.exists(f) else os.path.expanduser('~/.cache/duet-a73/hop.json'))))[:4];n=int(sys.argv[2])
        with Pool(4) as p: Q=sorted(p.map(hop2,[(R[i%len(R)][1],R[i%len(R)][2],int(sys.argv[3])+i,n) for i in range(8)],chunksize=1))
        json.dump(Q,open(f,'w'))
        for c,x,s_ in Q[:4]: quiet(10);TERR,DERR=.0008,.02;r=both(np.array(x),s_);ne=len(r)-len(T)-7;print(round(c,1),'pair %.1f/%d dip %.1f/%d quiet %.1f/%d'%((r[:ne]**2).sum(),ne,(r[ne+7:][np.abs(T-3453.5)<.35]**2).sum(),(np.abs(T-3453.5)<.35).sum(),(r[ne+7:][np.abs(T-3453.5)>=.35]**2).sum(),QT.sum()),dict(zip(NM,[round(float(v),4) for v in x])))
    if mode=='light':
        from multiprocessing import Pool
        f=os.path.expanduser('~/.cache/duet-a73/light.json');R=sorted(json.load(open(sys.argv[2])))[:4]
        with Pool(4) as p: Q=sorted(p.map(refine,[(np.array(r[1])*(1+1e-4*(np.arange(19)==16+i%3)*300*(i>0)),r[2],[(200,10),(30,10),(8,10),(4,15)],4) for i,r in enumerate(R)],chunksize=1))
        json.dump(Q,open(f,'w'))
        for c,x,s_ in Q[:3]: use(0,4);print('behind' if s_ else 'front',round(c,1),'for',len(T),dict(zip(NM,[round(float(v),4) for v in x])))
    if mode=='scale':
        from multiprocessing import Pool
        x,sup=json.load(open(os.path.join(H,'a73-photodyn.json')))
        with Pool(4) as p: Q=p.map(held,[(x,sup,M) for M in(.95,1.02,1.09,1.13,1.17,1.21,1.25,1.33)],chunksize=1)
        use(0,8);n=len(T);c0=min(q[1] for q in Q);k=4*c0/n;print('M1 held (Msun): chi2 of the light, scaled so that its scatter gives 1 a point and widened by 4 for correlation')
        for M,c,pr,x in Q: print('  %.2f  d chi2 %.1f  prior %.1f  M2 %.3f M3 %.3f R1 %.3f R2 %.3f R3 %.3f L2 %.3f L3 %.3f i1 %.2f i2 %.2f P2 %.2f'%(M,(c-c0)/k,pr,x[13],x[11],*x[14:19],x[4],x[9],x[5]))
    if mode=='velocities':
        from multiprocessing import Pool
        x,sup=json.load(open(os.path.join(H,'a73-photodyn.json')));x=np.array(x);d=gaiarv();c=lambda **k:(speeds(x,sup,**k)**2).sum();one=[1,0,0]
        print('%d velocities, BTJD %.0f to %.0f; -2 ln L of a constant %.1f; the eclipse model as it stands (M1 %.2f) %.1f'%(len(d[0]),d[0].min(),d[0].max(),c(k=0.),x[12],c()))
        for n,L,w in(('star 1 alone',one,20.),('three lines, light shares of the eclipses',None,14.),('  the same, 20 km/s wide',None,20.),('  the same, 28 km/s wide',None,28.)):
            g=np.arange(.8,1.05,.0025);q=np.array([c(L=L,wid=w,k=k) for k in g]);i=g[q<q.min()+1];k=g[q.argmin()];print('  %-42s size of the orbits x %.3f (%.3f to %.3f), so masses x %.3f; -2 ln L %.1f'%(n,k,i.min(),i.max(),k**3,q.min()))
        with Pool(4) as p: Q=p.map(joint,[(x,sup,M) for M in np.arange(.78,.95,.02)],chunksize=1)
        for q in Q: print('  M1 held at %.2f: velocities %.1f, light %.1f, prior %.1f;'%q[:4],'M2 %.3f M3 %.3f R1 %.3f R2 %.3f R3 %.3f'%tuple(q[4][k] for k in(13,11,14,15,16)))
        M,c=np.array([q[:2] for q in Q]).T;k=c<c.min()+8;a=np.polyfit(M[k],c[k],2);m=-a[1]/2/a[0];print('  M1 = %.3f +- %.3f Msun'%(m,a[0]**-.5));q=joint((x,sup,m));print('  there: velocities %.1f, light %.1f'%q[1:3]);json.dump([list(q[4]),sup],open(os.path.join(H,'a73-photodyn-rv.json'),'w'))
        z,g,r,v=speeds(np.array(q[4]),sup,full=True);print('  systemic velocity %.1f km/s; velocities scatter %.1f km/s about the model (median error %.1f); orbits: K1 %.1f, K2 %.1f km/s'%(g,1.4826*np.median(np.abs(r)),np.median(d[2]),*[29.7847*q[4][j]/(q[4][12]+q[4][13])*((q[4][12]+q[4][13])/(q[4][0]/365.25))**(1/3) for j in(13,12)]))
    if mode=='show':
        from astropy.time import Time
        x,sup=json.load(open(os.path.join(H,'a73-photodyn.json')));use(0,1);m,g=scaled(model(x,sup));r=Y-m;e=np.sqrt(np.diag(errors(x,sup)));use(0,1);iso=lambda t:Time(t+2457000,format='jd').iso[:16]
        print('A73, three stars, third star on the far side at Tc2; %d points'%len(T))
        for a,b,c in zip(NM,x,e): print('  %-3s %.4f +- %.4f'%(a,b,c))
        a=(sum(x[11:14])*(x[5]/365.25)**2)**(1/3);i1,i2,d=map(math.radians,(x[4],x[9],x[10]));print('  M2/M1 %.3f, M3/M1 %.3f'%(x[13]/x[12],x[11]/x[12]));print('  mutual inclination %.2f deg, e2 %.3f, a2 %.3f au, densities M/R^3 %.2f %.2f %.2f'%(math.degrees(math.acos(math.cos(i1)*math.cos(i2)+math.sin(i1)*math.sin(i2)*math.cos(d))),math.hypot(x[7],x[8]),a,*[M/R**3 for M,R in zip((x[12],x[13],x[11]),x[14:17])]))
        k=1-m>.0015;rob=lambda z:1e3*1.4826*np.median(np.abs(z));print('  scatter about the model: %.2f ppt in eclipse (%d points), %.2f ppt out of it; the dip of 3453.50: chi2 %.0f with it for %d points, %.0f without'%(rob(r[k]),k.sum(),rob(r[~k]),*(lambda q:(np.sum((r[q]/SG[q])**2),q.sum(),np.sum(((Y[q]-1)/SG[q])**2)))(np.abs(T-3453.5)<.35)))
        O=crossings(x,sup,1700,6200);P=lambda o:'  BTJD %.2f  %s  %.0f ppt %.1f h  %s'%(o[0],iso(o[0]),o[1],o[2],o[3])
        print('crossings that involve the third star, 2019-2034:')
        for o in O:
            if '3' in o[3]: q=np.abs(T-o[0])<.2;print(P(o),'| in the light: %.1f +- %.1f ppt'%(1e3*np.mean(1-Y[np.abs(T-o[0])<.06]),1e3*np.std(Y[q])/3) if q.sum()>8 else '')
        print('the pair\'s eclipses, 2 before 1 the deeper: the next ten, the ones of TESS sectors 123-124, and how the depths run')
        E=[o for o in O if '3' not in o[3]]
        for o in [o for o in E if o[0]>4400][:10]+[o for o in E if 4995<o[0]<5055]: print(P(o))
        for a in range(1700,6200,365): q=[o for o in E if a<=o[0]<a+365];print('  from %s: deeper %s ppt, shallower %s ppt'%(iso(a)[:7],*('%.0f-%.0f'%(min(z),max(z)) if z else '-' for z in ([o[1] for o in q if o[3].startswith('2')],[o[1] for o in q if o[3].startswith('1')]))))
        sys.path.insert(0,os.path.join(H,'..','circumbinary'));import dips as DD
        t,c=[(t,c) for s,t,c in DD.data()[TIC] if s==80][0];q=(t>3505.87)&(t<3506.32);tt,y=t[q],c['F'][q].astype(float)/np.median(c['F'][(t>3506.15)&(t<3506.32)]);y=y;w=np.linspace(-.12,.12,97);mm=[model(np.array(x),sup,t=tt+z-.0023) for z in w];ch=[np.sum((y-a)**2)/8e-4**2 for a in mm];j=int(np.argmin(ch));print('held out, sector 80, BTJD 3506.00: %d points, lowest light %.1f ppt (model %.1f); best shift of the model %.0f min; scatter about it %.1f ppt, %.1f without a crossing'%(len(tt),1e3*(1-y.min()),1e3*(1-min(mm[48])),-1440*w[j],1e3*np.std(y-mm[j]),1e3*np.std(y-1)))
        xx,vv,ms=state(np.array(x),sup);X,_=track(xx,vv,ms,-HH,int(2400/HH));rr=(X[:,0]*ms[0]+X[:,1]*ms[1])/(ms[0]+ms[1])-X[:,2];tt=T0R-HH*np.arange(len(X));z=rr[:,0];c=np.where((z[:-1]<0)&(z[1:]>=0))[0];c=tt[c]-HH*z[c]/(z[c]-z[c+1]);print('mean outer period, 2017-2024: %.2f d'%(-np.diff(c).mean()));gm=(tt<936.875+365.25*2.45)&(tt>936.875-365.25*2.95);R3=np.linalg.norm(rr[gm],axis=1);print('outer distance over Gaia DR4 (2014.6-2020.0): %.3f to %.3f au, e about %.3f'%(R3.min(),R3.max(),(R3.max()-R3.min())/(R3.max()+R3.min())))
    if mode=='hop':
        import glob
        from multiprocessing import Pool
        f=os.path.expanduser('~/.cache/duet-a73/hop.json');R=json.load(open(f)) if os.path.exists(f) else [(c,x,w=='behind') for w in('front','behind') for g in glob.glob(os.path.expanduser(f'~/.cache/duet-a73/{w}-*.json')) for c,x in json.load(open(g))[:6]]
        R=[r for w in(True,False) for r in sorted(r for r in R if r[2]==w)[:8]];n=int(sys.argv[2])
        with Pool(4) as p: Q=p.map(hop,[(*r,int(sys.argv[3])+i,n) for i,r in enumerate(R)],chunksize=1)
        json.dump(Q,open(f,'w'))
        for w in(True,False):
            for c,x,_ in sorted(q for q in Q if q[2]==w)[:3]: print('behind' if w else 'front',round(c,1),dict(zip(NM,[round(float(v),3) for v in x])))
    if mode=='fit':
        from multiprocessing import Pool
        import time;t0=time.time();sup=sys.argv[2]=='behind';n=int(sys.argv[3]);s0=int(sys.argv[4])
        f=os.path.expanduser(f'~/.cache/duet-a73/{sys.argv[2]}-{s0}.json');R=[]
        with Pool(2) as p:
            for r in p.imap_unordered(job,[(s0+i,sup,500) for i in range(n)]):
                if r: R=sorted(R+[r]);json.dump(R,open(f,'w'));print(sys.argv[2],len(T),'points',round(time.time()-t0),'s')
        for c,x in R[:4]: print(round(c,1),dict(zip(NM,np.round(x,3))))
