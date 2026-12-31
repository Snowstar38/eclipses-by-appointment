"""Three stars under gravity (gravity.c) against the eclipses' light (light.npz, from cut.py) and Gaia's elements (../two-orbits/), for pairs whose eclipses change depth.
Star 1 is the one Gaia's velocities follow, star 2 its partner, star 3 the outer one.  Where the house's table has the inner orbit's date, Gaia says which eclipse hides star 1.
    python3 stars.py search TIC SEC SEED      blind starts on 4 processes -> sol-TIC-SEED.json in ~/.cache/duet-tipping
    python3 stars.py sample TIC SEC           mirrored readings of the best, polished -> solutions.json; the spread round the best -> draws.npz
    python3 stars.py unseen TIC SECTORS       the best refitted without some sectors, then set against them
    python3 stars.py show [TIC]               masses, seasons, depths by year, next dates -> output.txt
Needs numpy, scipy, pandas and gcc."""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,json,time,ctypes,numpy as np,pandas as pd;HERE=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[HERE];C=os.path.expanduser('~/.cache/duet-tipping/');os.makedirs(C,exist_ok=True)
from scipy.optimize import least_squares
T2=HERE+'../two-orbits/'
if not os.path.exists(C+'gravity.so') or os.path.getmtime(C+'gravity.so')<os.path.getmtime(HERE+'gravity.c'): os.system(f'gcc -O3 -march=native -ffast-math -shared -fPIC -o {C}gravity.so {HERE}gravity.c -lm')
Lb=ctypes.CDLL(C+'gravity.so');dp=ctypes.POINTER(ctypes.c_double);p_=lambda a:a.ctypes.data_as(dp);J0=936.875;G=2.959122082855911e-4;RS=215.032
np.seterr(all='ignore')
from cut import STAR,DPH
SW=None if 'SWAP' not in os.environ else bool(int(os.environ['SWAP']))
NAM='lnm1 lnm2 lnm3 lnR1 lnR2 lnJ L3 P1 dT ec1 es1 ci1 P2 dT2 ec2 es2 ci2 node'.split()
def kep(t,P,T,e): M=(2*np.pi*(t-T)/P+np.pi)%(2*np.pi)-np.pi;E=M+e*np.sin(M);[E:=E-(E-e*np.sin(E)-M)/(1-e*np.cos(E)) for _ in range(12)];return E,2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2))
def tperi_from_conj(tc,P,e,w):      # star 1 (or the pair) farthest at tc: nu + w = 90
    nu=np.pi/2-w;E=2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2));return tc-P*(E-e*np.sin(E))/2/np.pi
def body(t,P,T,e,w,ci,Om,mt):
    """star 1's place and speed relative to star 2, from star 1's own omega"""
    a=(G*mt*P*P/4/np.pi**2)**(1/3);E,nu=kep(t,P,T,e);r=a*(1-e*np.cos(E));n=2*np.pi/P;q=n*a/np.sqrt(1-e*e);u=nu+w;vr=q*e*np.sin(nu);vt=q*(1+e*np.cos(nu));si=np.sqrt(1-ci*ci);cO,sO=np.cos(Om),np.sin(Om)
    A=np.array([cO*np.cos(u)-sO*np.sin(u)*ci,sO*np.cos(u)+cO*np.sin(u)*ci,-np.sin(u)*si]);B=np.array([-cO*np.sin(u)-sO*np.cos(u)*ci,-sO*np.sin(u)+cO*np.cos(u)*ci,-np.cos(u)*si]);return r*A,vr*A+vt*B
M1={336750115:(1.15,.2),219205407:(.853,.02)}
EC={34040424:.3,219205407:.02,317868165:.15}
WIDE={120602501:dict(P2=2537.,sP2=334.,Tp2=-1155.8,sT2=265.,w2=156.9,sw2=5.,e2=.312,se2=.05,K2=4.5,sK2=9.,i2=85.75,si2=1.,K1=29.8,sK1=9.,e1=.3,se1=.1,w1=190.,sw1=30.)}      # Gaia's two-orbit sky solution, its omega's half-turn from the velocities
RV={120602501:'toi1366-velocities.csv'}      # Gaia DR4's epoch velocities, fitted with the light; the elements of both orbits then only guide the starts
I2={34040424:(105.0,1.)}
NODE={120602501:(42.9,2.),34040424:(2.9,3.5)} if 'NONODE' not in os.environ else {}      # the angle between the two orbits' lines of nodes on the sky, where Gaia sees both orbits (OrbitalAlternativeMultiple)
def SKY5695():
    o=pd.read_csv(T2+'../pull/orbits.csv.gz');o=o[o.review_id=='R5695'].copy();o['t_periastron']=o.t_periastron_btjd-J0;return o
class S:
    loose=False
    def __init__(s,tic,drop=(),swap=None):
        s.tic=tic;ra,de,P,T0,ph,H,cad=STAR[tic];d=np.load(HERE+'light.npz')[str(tic)];d=d[~np.isin(d[:,0],drop)];d=d[np.argsort(d[:,3],kind='stable')];s.sec,s.k,s.n,s.t,s.y,s.e,s.ex=d.T;s.t=s.t.copy();s.ex=s.ex.copy();s.P,s.T0,s.ph=P,T0,ph;s.ph+=(DPH[tic][1]*(np.median(s.t)-DPH[tic][0]) if tic in DPH else 0);s.setup(tic,swap)
        P,T0=s.P,s.T0;s.id=np.unique(np.c_[s.sec,s.k,s.n],axis=0,return_inverse=True)[1].ravel();s.nw=s.id.max()+1;s.E0=T0+P*np.round((np.median(s.t)-T0)/P);dep=np.maximum(0,1-s.y);s.e=np.hypot(s.e,.03*np.minimum(dep,.12));s.X=[]
        for w in range(s.nw):
            i=np.flatnonzero(s.id==w);x=s.t[i]-s.t[i].mean();A=np.c_[np.ones(len(i)),x/np.ptp(x)]/s.e[i][:,None];s.X.append((i,np.linalg.qr(A)[0]))
        s.R=[2.5,.6]
        g=pd.read_csv(T2+'house-outer-orbits.csv');sk=pd.concat([pd.read_csv(T2+'house-sky-orbits.csv'),SKY5695()]);el=pd.read_csv(T2+'../apsides/two-orbit-elements.csv').set_index('tic');q=pd.read_csv(T2+'eclipsers.csv').set_index('tic').loc[tic];s.q=q;w=pd.read_csv(T2+'weigh.csv').set_index('tic');nn=np.nan_to_num
        g=g[(g.tic==tic)&g.period2.notna()]
        if len(g): r=g.iloc[0];s.g=dict(w1=r.arg_periastron,sw1=r.arg_periastron_error,e1=r.eccentricity,se1=r.eccentricity_error,P2=r.period2,sP2=r.period2_error,Tp2=r.t_periastron2,sT2=r.t_periastron2_error,w2=r.arg_periastron2,sw2=r.arg_periastron2_error,e2=r.eccentricity2,se2=r.eccentricity2_error,K2=r.semi_amplitude_primary2,sK2=r.semi_amplitude_primary2_error)
        else:
            if tic not in el.index: r=pd.Series(dict(arg_periastron=0.,arg_periastron_error=180.,eccentricity=EC.get(tic,.1),eccentricity_error=.3 if tic==34040424 else .06,period2=q.period2,t_periastron2=0.,arg_periastron2=0.,eccentricity2=q.eccentricity2,eccentricity2_error=.12));s.loose=True
            else: r=el.loc[tic]
            s.g=dict(w1=r.arg_periastron,sw1=r.arg_periastron_error,e1=r.eccentricity,se1=r.eccentricity_error)
            if r.period2==r.period2: s.g.update(P2=r.period2,sP2=max(q.period2_error,1e-3*r.period2),Tp2=r.t_periastron2,w2=r.arg_periastron2,e2=r.eccentricity2,se2=r.eccentricity2_error,K2=q.semi_amplitude_primary2,sK2=w.sK2.get(tic,.12*q.semi_amplitude_primary2));sw=np.degrees(min(max(s.g['sK2']/s.g['K2'],nn(r.eccentricity2_error,nan=.1))/max(r.eccentricity2,.05),1.5));s.g.update(sw2=sw,sT2=sw/360*r.period2)
        s.g.update(K1=q.semi_amplitude_primary);s.g['sK1']=max(.03*s.g['K1'],.6)
        if tic in WIDE: s.g.update(WIDE[tic])
        if tic in RV: v=np.genfromtxt(HERE+RV[tic],delimiter=',',names=True);v=v[v['flagged']==0];s.rv=(np.ascontiguousarray(v['btjd']),v['rv_kms'],np.hypot(v['err_kms'],.3))
        z=sk[sk.tic==tic].sort_values('period_error')
        if len(z):
            z=z.iloc[0];s.g.update(i2=z.inclination,si2=max(z.inclination_error,1.))
            if tic in I2: s.g.update(i2=I2[tic][0],si2=I2[tic][1])          # the sky orbit fitted with the pair's own, where Gaia has both; the velocities keep the rest
            else: L=lambda w,T,P:w-360*T/P;G_=s.g;l0=L(G_['w2'],G_['Tp2'],G_['P2']);w=min((z.arg_periastron,z.arg_periastron+180),key=lambda x:abs((L(x,z.t_periastron,z.period)-l0+180)%360-180));s.g.update(P2=z.period,sP2=max(z.period_error,.5,abs(z.period-s.g.get('P2',z.period))),e2=z.eccentricity,se2=max(z.eccentricity_error,.03),Tp2=z.t_periastron,sT2=max(z.t_periastron_error,1),w2=w,sw2=z.arg_periastron_error)
        s.h=P/150;s.ld=np.array([.35,.35,.4])
        if 'P2' in s.g: G_=s.g;s.Tc2=J0+G_['Tp2']-tperi_from_conj(0,G_['P2'],G_['e2'],np.radians(G_['w2']));s.Tc2+=G_['P2']*np.round((s.E0-s.Tc2)/G_['P2']);s.kc=round((s.Tc2-J0)/G_['P2'])
        s.sig=np.array([.1,.08,.15,.08,.08,.1,.05,2e-3*P/10,.01,.01,.02,.004,.5,3.,.03,.03,.05,.1])
    def setup(s,tic,swap):
        g=pd.read_csv(T2+'house-outer-orbits.csv');g=g[g.tic==tic]
        if swap is None and len(g):
            r=g.iloc[0];tc=J0+r.t_periastron-tperi_from_conj(0,r.period,r.eccentricity,np.radians(r.arg_periastron));c=np.median(s.t);u=((tc-s.T0+s.P*0)/s.P);u-=np.round((tc-c)/s.P)*0;d=(u+.25)%1-.25;swap=abs((u-s.ph+.5)%1-.5)<abs((u+.5)%1-.5);s.gu=(u%1)
        if swap is None and tic==127662305: swap=True      # Gaia's omega with the second eclipse's phase; the other way fits worse by 300
        s.swap=bool(swap)
        if swap: s.T0+=s.ph*s.P;s.ph=1-s.ph;k=s.k==0;s.n=np.where(k,s.n-1,s.n);s.k=np.where(k,1.,0.)
    def unpack(s,x):
        m1,m2,m3,R1,R2=np.exp(x[:5]);J=np.exp(x[5]);k=(R2/R1)**2;L=np.array([1.,J*k,x[6]*(1+J*k),0.]);return np.array([m1,m2,m3]),np.array([R1,R2,.9*max(m3,.1)]),L
    def model(s,x,t=None,ex=None,h=None):
        m,R,L=s.unpack(x);t=s.t if t is None else t;ex=s.ex if ex is None else ex;P1,dT,ec,es,ci=x[7:12];P2,d2,ec2,es2,ci2,node=x[12:18];e=np.hypot(ec,es);w=np.arctan2(es,ec);e2=np.hypot(ec2,es2);w2=np.arctan2(es2,ec2);tE=s.E0
        r,v=body(tE,P1,tperi_from_conj(tE+dT,P1,e,w),e,w,ci,node,m[0]+m[1]);Rr,V=body(tE,P2,tperi_from_conj(s.Tc2+d2,P2,e2,w2),e2,w2,ci2,0.,m.sum());M=m.sum();mb=m[0]+m[1]
        C=Rr*m[2]/M;c=V*m[2]/M;st=np.concatenate([C+r*m[1]/mb,C-r*m[0]/mb,-Rr*mb/M,c+v*m[1]/mb,c-v*m[0]/mb,-V*mb/M]);o=np.empty(len(t));rv=np.empty((len(t),3));z=np.empty((len(t),2));t=np.ascontiguousarray(t,float);ex=np.ascontiguousarray(ex,float)
        Lb.run(p_(m),p_(st),ctypes.c_double(tE),ctypes.c_double(h or s.h),p_(t),p_(ex),len(t),p_(R),p_(L),p_(s.ld),p_(o),p_(rv),p_(z));return o,rv,z
    def light(s,x):
        o,_,_=s.model(x);r=(s.y-o)/s.e
        for i,Q in s.X: r[i]-=Q@(Q.T@r[i])
        return r
    def prior(s,x):
        m,R,L=s.unpack(x);g=s.g;ec,es,ci=x[9:12];e=np.hypot(ec,es);w=np.arctan2(es,ec);P1=s.P;K1=212.9107*P1**(-1/3)*m[1]/(m[0]+m[1])**(2/3)*np.sqrt(1-ci*ci)/np.sqrt(1-e*e)
        a=lambda d:(d+np.pi)%(2*np.pi)-np.pi;MR=lambda M:M**.85 if M<1 else M**.65
        q,Z=states(s,x,[J0]);_,eJ,wJ,*_=elem(Z[0][0][0]-Z[0][0][1],Z[0][1][0]-Z[0][1][1],m[0]+m[1]);e,w=eJ,np.radians(wJ)      # the pair's orbit as it stood at Gaia's mean date
        z=[(K1-g['K1'])/g['sK1'],(e-g['e1'])/max(g['se1'],.01),a(w-np.radians(g['w1']))*max(e,.01)/max(np.radians(g['sw1'])*g['e1'],.012),(x[5]-3*(m[1]/m[0]-1))/.8,(x[3]-np.log(1.05*MR(m[0])))/(.6 if x[3]>np.log(1.05*MR(m[0])) else .2),(x[4]-np.log(1.0*MR(m[1])))/.12,(x[0]-np.log(M1.get(s.tic,(s.q.m1,.2))[0]))/M1.get(s.tic,(0,.2))[1]]
        lg=np.log(max(x[6],1e-4)/max(.02,(m[2]**4/(m[0]**4+m[1]**4))));z.append(lg/1.);z.append(min(x[6],0)/.003)
        if 'P2' in g:
            P2,d2,ec2,es2,ci2,node=x[12:18];e2=np.hypot(ec2,es2);w2=np.arctan2(es2,ec2);K2=212.9107*P2**(-1/3)*m[2]/m.sum()**(2/3)*np.sqrt(1-ci2**2)/np.sqrt(1-e2*e2);r2=e2*0+g['e2'];mean=lambda t:t
            z+=[(K2-g['K2'])/g['sK2'],(P2-g['P2'])/np.hypot(1.2*g['sP2'],.7*g['P2']*(s.P/g['P2'])**(4/3)*.75),(ec2-g['e2']*np.cos(np.radians(g['w2'])))/np.hypot(g['se2'],.3*g['e2']*np.radians(min(g['sw2'],90))),(es2-g['e2']*np.sin(np.radians(g['w2'])))/np.hypot(g['se2'],.3*g['e2']*np.radians(min(g['sw2'],90))),(d2-s.kc*(P2-g['P2']))/(max(.02*g['P2'],2.,.05*g['P2'] if g['sw2']>30 else 0)+(1e3 if hasattr(s,'rv') else 0))]
            if s.loose: z[-3:]=[(e2-g['e2'])/g['se2'],0.,0.];z[2]=0.
            if 'i2' in g: z.append((abs(ci2)-abs(np.cos(np.radians(g['i2']))))/np.radians(g['si2']))
        if s.tic in NODE: z.append((np.degrees(np.arccos(np.cos(x[17])))-NODE[s.tic][0])/NODE[s.tic][1])
        if hasattr(s,'rv'): T,v,e=s.rv;r=(s.model(x,T,np.zeros(len(T)))[1][:,0]-v)/e;w=1/e/np.linalg.norm(1/e);z+=list(r-w*(w@r))
        return np.array(z)
    def res(s,x):
        try: r=np.r_[s.light(x),s.prior(x)]
        except Exception: r=np.full(len(s.t)+9+(5+('i2' in s.g) if 'P2' in s.g else 0)+(len(s.rv[0]) if hasattr(s,'rv') else 0)+(s.tic in NODE),50.)
        r=np.nan_to_num(np.clip(r,-1e3,1e3),nan=50.);return np.sign(r)*np.where(abs(r)<4,abs(r),np.sqrt(np.maximum(8*abs(r)-16,0)))
    def jac(s,x):
        h=.02*s.sig;return np.stack([(s.res(x+np.eye(18)[i]*h[i])-s.res(x-np.eye(18)[i]*h[i]))/2/h[i] for i in range(18)],1)
    def start(s,g):
        q=s.q;G_=s.g;m1=M1.get(s.tic,(q.m1,0))[0]*np.exp(g.normal()*.1);e=G_['e1'];w=np.radians(G_['w1']);m2=brent(lambda y:212.9107*s.P**(-1/3)*y/(m1+y)**(2/3)/np.sqrt(1-e*e)-G_['K1']);x=np.zeros(18);MR=lambda M:M**.85 if M<1 else M**.65
        x[0],x[1],x[3],x[4]=np.log(m1),np.log(m2),np.log(1.05*MR(m1)),np.log(MR(m2));x[5]=2*(m2/m1-1);x[7]=s.P;ph=s.ph;x[9]=np.pi/2*(ph-.5);e=abs(g.normal()*e*1.3) if s.loose else e;w=(np.arctan2(g.choice([1,-1])*np.sqrt(max(e*e-x[9]**2,1e-6)),x[9]) if s.loose else w);x[10]=np.sign(np.sin(w))*np.sqrt(max(e*e-x[9]**2,0));a=4.2083*((m1+m2)*s.P**2)**(1/3);x[11]=g.uniform(0,1.1)*(np.exp(x[3])+np.exp(x[4]))/a
        m3=brent(lambda y:212.9107*G_['P2']**(-1/3)*y/(m1+m2+y)**(2/3)/np.sqrt(1-G_['e2']**2)-G_['K2']);x[2]=np.log(m3);x[6]=max(.02,m3**4/(m1**4+m2**4))*.7;x[12]=G_['P2'];w2=g.uniform(-np.pi,np.pi) if s.loose else np.radians(G_['w2']);x[13]=g.uniform(-.5,.5)*G_['P2'] if s.loose else 0;x[14],x[15]=G_['e2']*np.cos(w2),G_['e2']*np.sin(w2);i2=G_.get('i2',90+g.normal()*20);x[16]=np.cos(np.radians(i2))*g.choice([1,-1]);x[17]=g.uniform(-np.pi,np.pi) if g.random()<.5 else g.normal()*.5;return x
    def bounds(s): lo=np.array([-2.5,-2.5,-3.5,-1.5,-1.5,-6,0,s.P*.97,-.4,-.8,-.8,-.25,s.g['P2']*(.8 if hasattr(s,'rv') else .9),-(.6 if s.loose else .2)*s.g['P2'],-.9,-.9,-1,-7]);hi=np.array([1.5,1.5,1.7,1.5,1.5,1.5,5,s.P*1.03,.4,.8,.8,.25,s.g['P2']*(1.6 if hasattr(s,'rv') else 1.1),(.6 if s.loose else .2)*s.g['P2'],.9,.9,1,7]);return lo,hi
def brent(f):
    lo,hi=.02,20.
    for _ in range(60):
        m=.5*(lo+hi)
        if f(m)<0: lo=m
        else: hi=m
    return m
def firstP(s,x):
    """the osculating period and date that keep the main eclipses on their line: a few rounds of secant"""
    A=np.unique(s.n[s.k==0]);tt=[];
    for n in (A[0],A[len(A)//2],A[-1]): tt.append(s.T0+n*s.P)
    T=np.array(tt)
    for _ in range(5):
        O=[]
        for tc in T:
            g=tc+np.linspace(-1.5,1.5,61);_,_,z=s.model(x,g,np.zeros(61));z0=np.where(z[:,1]>0,z[:,0],1e9)
            if z0.min()>1e8: return None
            j=int(np.clip(z0.argmin(),1,59));c=np.polyfit(g[j-1:j+2]-g[j],z[j-1:j+2,0]**2,2);O.append(g[j]+np.clip(-c[1]/2/c[0],-.05,.05)-tc)
        O=np.array(O);c=np.polyfit((T-s.E0)/s.P,O,1);x[7]-=c[0];x[8]-=c[1]
        if abs(O).max()<.02: break
        if abs(x[7]/s.P-1)>.025: return None
    return x
def run(a):
    tic,sec,seed,drop=a;s=S(tic,drop,SW);g=np.random.default_rng(seed);lo,hi=s.bounds();t0=time.time();B=[];
    while time.time()-t0<sec*.6:
        x=firstP(s,s.start(g))
        if x is None or (x<=lo).any() or (x>=hi).any(): continue
        o=least_squares(s.res,x,bounds=(lo,hi),x_scale=s.sig,jac=s.jac,max_nfev=10);B.append((2*o.cost,o.x))
    B.sort(key=lambda b:b[0]);O=[]
    for c,x in B[:4]:
        if time.time()-t0>sec: break
        o=least_squares(s.res,x,bounds=(lo,hi),x_scale=s.sig,jac=s.jac,max_nfev=80);O.append((2*o.cost,list(o.x)))
    O.sort(key=lambda b:b[0]);return len(B),O
def st0(s,x):
    m,R,L=s.unpack(x);P1,dT,ec,es,ci=x[7:12];P2,d2,ec2,es2,ci2,node=x[12:18];e=np.hypot(ec,es);w=np.arctan2(es,ec);e2=np.hypot(ec2,es2);w2=np.arctan2(es2,ec2);tE=s.E0
    r,v=body(tE,P1,tperi_from_conj(tE+dT,P1,e,w),e,w,ci,node,m[0]+m[1]);Rr,V=body(tE,P2,tperi_from_conj(s.Tc2+d2,P2,e2,w2),e2,w2,ci2,0.,m.sum());M=m.sum();mb=m[0]+m[1];C=Rr*m[2]/M;c=V*m[2]/M
    return m,R,L,np.concatenate([C+r*m[1]/mb,C-r*m[0]/mb,-Rr*mb/M,c+v*m[1]/mb,c-v*m[0]/mb,-V*mb/M])
def states(s,x,T):
    m,R,L,st=st0(s,x);T=np.asarray(T,float);o=np.empty((len(T),18));T=np.ascontiguousarray(T);Lb.states(p_(m),p_(st),ctypes.c_double(s.E0),ctypes.c_double(s.h),p_(T),len(T),p_(o));return m,o.reshape(-1,2,3,3)
def elem(r,v,mt):
    """P, e, omega (of the body whose place relative to its partner is r), inclination, node, T_peri offset"""
    r=r*np.array([1,1,-1]);v=v*np.array([1,1,-1]);mu=G*mt;R=np.linalg.norm(r);h=np.cross(r,v);H=np.linalg.norm(h);E=np.cross(v,h)/mu-r/R;e=np.linalg.norm(E);a=1/(2/R-v@v/mu);P=2*np.pi*np.sqrt(a**3/mu)
    k=np.array([0,0,1.]);n=np.cross(k,h);n/=np.linalg.norm(n);i=np.arccos(h[2]/H);w=np.arctan2(E@np.cross(h/H,n),E@n);nu=np.arctan2(np.cross(E,r)@h/H,E@r);Ea=2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2));M=Ea-e*np.sin(Ea);return P,e,np.degrees(w)%360,np.degrees(i),np.degrees(np.arctan2(n[1],n[0]))%360,-M*P/2/np.pi
def inner(m,S): return elem(S[0][0]-S[0][1],S[1][0]-S[1][1],m[0]+m[1])
def outer(m,S): c=lambda q:(m[0]*q[0]+m[1]*q[1])/(m[0]+m[1]);return elem(c(S[0])-S[0][2],c(S[1])-S[1][2],m.sum())
def passes(s,x,t1,n=20000):
    m,R,L,st=st0(s,x);o=np.empty((n,3));k=Lb.passes(p_(m),p_(st),ctypes.c_double(s.E0),ctypes.c_double(s.P/100),ctypes.c_double(t1),n,p_(o));return m,R,L,o[:k]
def light_lost(s,R,L,gap,front1):
    """depth for a projected gap; front1: star 1 nearer"""
    f,o=(1,0) if front1 else (0,1);d=gap/R[f];k=R[o]/R[f];return L[f]/L.sum()*hid(d,k,s.ld[f])
X,W=np.polynomial.legendre.leggauss(40)
def hid(d,k,u):
    if d>=1+k: return 0.
    lo=max(d-k,0)
    if lo>=1: return 0.
    mh=np.sqrt(1-lo*lo);mu=.5*mh*(X+1);w=.5*mh*W;r=np.sqrt(1-mu*mu);I=(1-u*(1-mu))*mu;c=np.clip((r*r+d*d-k*k)/(2*r*max(d,1e-9)),-1,1);fr=np.where(r+d<=k,np.pi,np.where((r>=d+k)|(d>=r+k),0,np.arccos(c)));return (w*I*fr).sum()/np.pi/(.5-u/6)
def polish(x):
    lo,hi=s.bounds();y=firstP(s,x.copy())
    if y is None: return 1e9,x
    y=np.clip(y,lo+1e-6,hi-1e-6)
    for _ in range(3 if len(s.t)<1500 else 1): o=least_squares(s.res,y,bounds=(lo,hi),x_scale=s.sig,jac=s.jac,max_nfev=60 if len(s.t)<1500 else 25);y=o.x
    return 2*o.cost,o.x
def lp(x): 
    lo,hi=s.bounds()
    return 1e9 if (x<=lo).any() or (x>=hi).any() else float((s.res(x)**2).sum())
def chain(a):
    X,seed,sec=a;g=np.random.default_rng(seed);n,d=X.shape;C=np.array([lp(x) for x in X]);K=[];t0=time.time();it=0;ac=0
    while time.time()-t0<sec:
        it+=1
        for i in range(n):
            a,b=g.choice(n,2,replace=False);y=X[i]+(1. if it%8==0 else 2.38/np.sqrt(2*d)*g.uniform(.5,1.2))*(X[a]-X[b])+g.normal(size=d)*1e-4*s.sig;c=lp(y)
            if c-C[i]<-2*np.log(g.random()): X[i],C[i]=y,c;ac+=1
        K.append(np.c_[C,X].copy())
    K=np.array(K);return K[len(K)//3:],ac/it/n
def lean(x): return np.degrees(np.arccos(np.clip(x[11]*x[16]+np.sqrt((1-x[11]**2)*(1-x[16]**2))*np.cos(x[17]),-1,1)))

def readings(tic):
    import glob;g=np.random.default_rng(3);B=[o for p in glob.glob(f'{C}sol-{tic}-*.json') for o in json.load(open(p))]+json.load(open(HERE+'solutions.json')).get(str(tic),[]);B.sort(key=lambda b:b[0]);x0=np.array(B[0][1]);V=[x0]+[np.array(b[1]) for b in B[1:4]]
    for si in(1,-1):
        for nd in(x0[17],-x0[17],np.pi-x0[17],np.pi+x0[17]):
            for fl in(1,-1): v=x0.copy();v[16]*=si;v[11]*=fl;v[17]=(nd+np.pi)%(2*np.pi)-np.pi;V.append(v)
    return V+[x0+g.normal(size=18)*s.sig*.7 for _ in range(4)]
def refit(k):
    g=np.random.default_rng(k);y=firstP(s,X0+g.normal(size=18)*s.sig*(.5+k%3));lo,hi=s.bounds()
    if y is None: return 1e9,X0
    for _ in range(2): o=least_squares(s.res,np.clip(y,lo+1e-6,hi-1e-6),bounds=(lo,hi),x_scale=s.sig,jac=s.jac,max_nfev=40);y=o.x
    return 2*o.cost,o.x
Y=lambda t:2015+(t-23.5)/365.25;T_=lambda y:(y-2015)*365.25+23.5
def path(x,y0=1980,y1=2110):
    m,R,L,_=st0(s,x);o=np.concatenate([passes(s,x,T_(y0))[3],passes(s,x,T_(y1))[3]]);o=o[o[:,0].argsort()];d=np.array([light_lost(s,R,L,q[1],q[2]>0) for q in o]);return [(o[w,0],d[w]) for w in(o[:,2]<0,o[:,2]>=0)]
def seasons(t,e,thr=2e-3):
    on=Y(t[e>thr]);
    if not len(on): return []
    g=np.flatnonzero(np.diff(on)>1.2);return [(float(round(a,1)),float(round(b,1))) for a,b in zip(np.r_[on[0],on[g+1]],np.r_[on[g],on[-1]])]
if __name__=='__main__':
    from multiprocessing import Pool
    from datetime import datetime,timedelta
    k=sys.argv[1];tic=int(sys.argv[2]) if len(sys.argv)>2 else 0;js=HERE+'solutions.json';ALL=json.load(open(js)) if os.path.exists(js) else {}
    if k=='search':
        sd=int(sys.argv[4])
        with Pool(4) as p: R=p.map(run,[(tic,float(sys.argv[3]),sd+i,()) for i in range(4)])
        json.dump(sorted([o for _,r in R for o in r],key=lambda b:b[0]),open(f'{C}sol-{tic}-{sd}.json','w'))
    elif k=='sample':
        s=S(tic);g=np.random.default_rng(3)
        with Pool(4) as p: R=sorted(p.map(polish,readings(tic),chunksize=1),key=lambda b:b[0])
        U=[]
        for c,x in R:
            if c<R[0][0]+150 and all(abs(lean(x)-lean(u))>2 or abs(abs(x[16])-abs(u[16]))>.05 or abs(c-v)>6 for v,u in U): U.append((c,x))
        ALL[str(tic)]=[(round(c,2),[float('%.10g'%v) for v in x]) for c,x in U];json.dump(ALL,open(js,'w'),indent=0);x=U[0][1];J=s.jac(x);Lc=np.linalg.cholesky(np.linalg.inv(J.T@J+np.diag(1/(30*s.sig)**2)))
        with Pool(4) as p: Q=p.map(chain,[(np.array([x+Lc@g.normal(size=18)*.6 for _ in range(28)]),i,float(sys.argv[3])) for i in range(4)])
        K=np.concatenate([q[0].reshape(-1,19) for q in Q]);D=dict(np.load(HERE+'draws.npz')) if os.path.exists(HERE+'draws.npz') else {};D[str(tic)]=K[g.choice(len(K),200)];np.savez_compressed(HERE+'draws.npz',**D)
    elif k=='unseen':
        dr=tuple(int(v) for v in sys.argv[3].split(','));f=S(tic);s=S(tic,dr);s.E0,s.Tc2,s.kc,s.T0,s.ph=f.E0,f.Tc2,f.kc,f.T0,f.ph;X0=np.array(ALL[str(tic)][0][1])
        with Pool(4) as p: c,x=min(p.map(refit,range(12),chunksize=1),key=lambda b:b[0])
        o,_,_=f.model(x);u=np.isin(f.sec,dr);print(tic,'without',dr,f'chi2 {(s.light(x)**2).sum():.0f}/{len(s.t)}, lean {lean(x):.0f}, seasons',*[seasons(*q) for q in path(x)])
        for w in np.unique(f.id[u]):
            i,Q=f.X[w];t,y,m=f.t[i],f.y[i],o[i];q=lambda a,b:(lambda e:((e-Q@(Q.T@e))**2).sum())((y-1+b*(1-np.interp(t-a,t,m)))/f.e[i]);G=np.arange(-90,91,3)/1440;A_=np.arange(.4,1.7,.03);Z=np.array([[q(a,b) for b in A_] for a in G]);j=np.unravel_index(Z.argmin(),Z.shape);print(f"  s{int(f.sec[i[0]])} {'main second'.split()[int(f.k[i[0]])]}: foretold {1e3*(1-m.min()):.0f} ppt, seen {1e3*(1-m.min())*A_[j[1]]:.0f}, {G[j[0]]*1440:+.0f} min")
    elif k=='show':
        O=[];say=lambda q:(print(q,flush=True),O.append(q));DR=np.load(HERE+'draws.npz');q=lambda v:'%.3g ± %.2g'%(np.median(v),(np.percentile(v,84)-np.percentile(v,16))/2);dt=lambda b:(datetime(2014,12,8,12)+timedelta(days=float(b))).strftime('%Y-%m-%d %H:%M')
        for tt in ([tic] if tic else [int(v) for v in ALL]):
            s=S(tt);K=DR[str(tt)][:40];M=np.exp(K[:,1:6]);x=np.array(ALL[str(tt)][0][1]);say(f'TIC {tt}: chi2 {(s.light(x)**2).sum():.0f} for {len(s.t)} points in {s.nw} windows, {min(s.t):.0f} to {max(s.t):.0f}');E=np.array([inner(*[v if i==0 else v[0] for i,v in enumerate(states(s,k_[1:],[J0]))])+outer(*[v if i==0 else v[0] for i,v in enumerate(states(s,k_[1:],[J0]))]) for k_ in K])
            say('  masses '+', '.join(q(M[:,i]) for i in range(3))+'; radii '+', '.join(q(M[:,i]) for i in(3,4))+f'; lean {q(np.array([lean(k_[1:]) for k_ in K]))} deg');say('  at J2017.5: e1 '+q(E[:,1])+', omega1 '+q(E[:,2])+', P2 '+q(E[:,6])+', e2 '+q(E[:,7])+', omega2 '+q(E[:,8])+', i2 '+q(E[:,9]))
            for c,v in ALL[str(tt)][:6]:
                v=np.array(v);PA=path(v);say(f'  reading {c:.0f}, lean {lean(v):.0f}: '+'; '.join(f"star {i+1} hidden, over 2 ppt "+', '.join(f'{a}-{b}' for a,b in seasons(*w) if b>2010 and a<2060)+' ['+' '.join(f'{y}:{1e3*w[1][abs(Y(w[0])-y)<.5].max():.0f}' for y in(2019,2023,2027,2030,2035,2045))+']' for i,w in enumerate(PA)))
            for i in(0,1):
                N=[path(k_[1:],2024,2028)[i] for k_ in K[:20]];n=min((w[0]>4383).sum() for w in N);n=min(n,4);a=np.array([w[0][w[0]>4383][:n] for w in N]);b=np.array([w[1][w[0]>4383][:n] for w in N]);say(f'  star {i+1} hidden next: '+', '.join(f'{dt(np.median(a[:,j]))} ({1e3*np.median(b[:,j]):.0f} ppt)' for j in range(n)))
        if not tic: open(HERE+'output.txt','w').write('\n'.join(O)+'\n')
