"""R4920 (TIC 219380046) as three stars, all its eclipse light at once: a 2.807-d pair inside a 151.9-d orbit, whose three double crossings TESS caught in sectors 31, 87 and 97.
Input r4920-light.csv (step `data`, from full-frame cubes: a Gaussian star, a level and a slope fitted to 5 x 5 pixels of every frame; 10-min bins, 30-min frames in sectors 4-6).  Each window has its own baseline, a line.
The integrator, the discs and the parameters are a73_photodyn.py's.  SUP=1 (default): the pair crosses the third star's face; SUP=0: the third star passes in front.
Steps, in the order that led here:
  data; search N S (random starts on sector 87 alone, N a core, seed S); search3 SEC S (random starts on the three crossings at once, each with its own clocks); widen N K (N of search3's families from the K-th on, taken to all the light); fit K S (K shaken refits of S seconds)
  held (sector 87's solutions of `search` taken to the light before sector 97, whose crossing is then foretold); sample N; errors; forecast; figure; show
Run from the repository root:  python3 reviews/duet-findings/triples/r4920_photodyn.py <step>   (needs numba, SciPy, emcee; `data` also Astropy)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,json,math,time,numpy as np
from multiprocessing import Pool
from scipy.optimize import least_squares
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);import a73_photodyn as A
from numba import njit
SUP=os.environ.get('SUP','1')=='1';TAG='' if SUP else '-front'
A.T0R=TR=3672.6;P1=2.8071952;P2=151.8663;NM=A.NM;HH=P1/16;JS=os.path.join(H,f'r4920-solution{TAG}.json');CSV=os.path.join(H,'r4920-light.csv');SR=os.path.expanduser(f'~/.cache/duet-r4920-search{TAG}.json')
RA,DE=76.73134475,-51.17216771
DEP=float(os.environ.get("DEP",".08"))
CROSS={31:(2153.,2155.),87:(3671.7,3673.6),97:(3976.15,3978.1)}
def data():
    sys.path.insert(0,os.path.join(H,'compact'));from psf import star
    O=[]
    for s in(4,5,6,31,32,87,97,98):
        t,y=star('R4920',s,RA,DE);ph=(t-3671.873+P1/4)%(P1/2)-P1/4;w=np.round((t-3671.873)/(P1/2)).astype(int);k=np.abs(ph)<.2
        if s in CROSS: a,b=CROSS[s];j=(t>a)&(t<b);w[j]=99999;k=(k&~((t>a-.2)&(t<b+.2)))|j
        for v in np.unique(w[k]):
            j=np.where(k&(w==v))[0]
            if v<99999 and(len(j)<(10 if s<27 else 30) or (np.abs(ph[j])<.05).sum()<(4 if s<27 else 10)): continue
            u=y[j]/(np.median(y[j]) if v<99999 else np.median(y[j][-15:]))
            if v==99999: d=np.abs(np.diff(u,3))/20**.5*1.4826;n=len(u);sd=np.array([np.median(d[max(0,i-17):i+14]) for i in range(n)]);sd=np.maximum(sd,np.median(sd));sd[t[j]<3976.6]=np.maximum(sd[t[j]<3976.6],.02) if s==97 else sd[t[j]<3976.6]
            else:
                z=t[j]-t[j].mean();o=np.abs(ph[j])>.075;c=np.polyfit(z[o],u[o],1);r=u-np.polyval(c,z);sd=np.full(len(j),max(1.4826*np.median(np.abs(r[o])),.004))
                if sd[0]>.02: continue
            O+=[(s,v,a,b,c) for a,b,c in zip(t[j],u,sd)]
    np.savetxt(CSV,O,fmt=['%d','%d','%.5f','%.5f','%.5f'],delimiter=',',header='sector,window,btjd,flux,sigma',comments='')
@njit(cache=True)
def half(r,d,k):
    """half-width of the arc of radius r (on a disc of radius 1) under a disc of radius k at distance d"""
    if r+d<=k: return math.pi
    if r>=d+k or d>=r+k: return 0.
    return math.acos(min(1.,max(-1.,(r*r+d*d-k*k)/(2*r*d))))
@njit(cache=True)
def both(x1,y1,k1,x2,y2,k2):
    """share of a disc's light hidden by two discs together, their overlap counted once"""
    d1=math.hypot(x1,y1);d2=math.hypot(x2,y2);g=abs(math.atan2(y1,x1)-math.atan2(y2,x2));g=min(g,2*math.pi-g);s=0.
    for i in range(A.NQ):
        a=half(A.QR[i],d1,k1);b=half(A.QR[i],d2,k2);c=max(0.,min(2*a,2*b,a+b-g));c+=max(0.,a+b+g-2*math.pi) if c<min(2*a,2*b) else 0.;s+=A.QI[i]*min(2*math.pi,2*a+2*b-c)/2/math.pi
    return s
@njit(cache=True)
def light(t,ex,Xp,Vp,tp,hp,Xm,Vm,R,L,CD=173.144633):
    n=len(t);F=np.ones(n);p=np.zeros((3,3))
    for q in range(n):
        s=0.;N=5 if ex[q]>.015 else 3
        for u in range(N):
            tt=t[q]+((u+.5)/N-.5)*ex[q]
            for b in range(3):
                te=tt
                for it in range(2):
                    z=te-tp;X,V,sg=(Xp,Vp,1.) if z>=0 else (Xm,Vm,-1.);z=abs(z)/hp;k=min(int(z),len(X)-2);w=z-k;h=sg*hp;a=1-3*w*w+2*w**3;d=w-2*w*w+w**3;e=w**3-w*w;f=3*w*w-2*w**3
                    for c in range(3): p[b,c]=a*X[k,b,c]+d*h*V[k,b,c]+f*X[k+1,b,c]+e*h*V[k+1,b,c]
                    te=tt-p[b,2]/CD
            fl=1.
            for i in range(3):
                j=(i+1)%3;l=(i+2)%3;x1,y1,x2,y2=(p[j,0]-p[i,0])/R[i],(p[j,1]-p[i,1])/R[i],(p[l,0]-p[i,0])/R[i],(p[l,1]-p[i,1])/R[i];k1,k2=R[j]/R[i],R[l]/R[i]
                h1=p[j,2]<p[i,2] and x1*x1+y1*y1<(1+k1)**2;h2=p[l,2]<p[i,2] and x2*x2+y2*y2<(1+k2)**2
                if h1 and h2: fl-=L[i]*both(x1,y1,k1,x2,y2,k2)
                elif h1: fl-=L[i]*A.lost(math.hypot(x1,y1),k1)
                elif h2: fl-=L[i]*A.lost(math.hypot(x2,y2),k2)
            s+=fl
        F[q]=s/N
    return F
LO=np.array([P1-.02,3671.7,-.5,-.5,80,P2-1.5,3671.6,-.7,-.7,86,-200,.2,.2,.2,.2,.2,.2,.005,.005]);HI=np.array([P1+.02,3673.6,.5,.5,100,P2+1.5,3673.6,.7,.7,94,200,3,2.5,2.5,4,4,6,.6,.99])
XS=np.array([.0003,.004,.005,.02,.3,.02,.02,.03,.03,.05,2,.05,.04,.04,.03,.03,.04,.01,.02]);DX=np.array([2e-6,1e-4,1e-4,5e-4,.01,2e-4,2e-4,3e-4,3e-4,.001,.02,.004,.004,.004,.003,.003,.003,3e-4,3e-4])
def use(keep=lambda s,w:True):
    global S,W,T,Y,SG,J,EX,FW_,BK
    D=np.loadtxt(CSV,delimiter=',',skiprows=1);D=D[[bool(keep(s,w)) for s,w in D[:,:2]]];S,W,T,Y,SG=D.T;EX=np.where(S<27,.0208,.00694);K=S*1e6+W;J=[]
    for q in np.unique(K): j=np.where(K==q)[0];u=2*(T[j]-T[j[0]])/(T[j[-1]]-T[j[0]])-1;V=np.vander(u,4 if S[j[0]]==97 and W[j[0]]==99999 else 2);J.append((j,V@np.linalg.pinv(V/SG[j,None])/SG[j][None]))
    FW_=max(T.max()-TR,0)+3;BK=max(TR-T.min(),0)+3
def tracks(p,f=None,b=None): x,v,m=A.state(p,SUP);return *A.track(x,v,m,HH,int((f or FW_)/HH)+2),*A.track(x,v,m,-HH,int((b or BK)/HH)+2)
def flux(p,t,ex=None,f=None,b=None): K=tracks(p,f,b);return light(t,np.full(len(t),.00694) if ex is None else ex,K[0],K[1],TR,HH,K[2],K[3],np.array(p[14:17])*A.RS,np.array([1-p[17]-p[18],p[17],p[18]]))
MM=np.array([.15,.23,.37,.44,.50,.57,.63,.70,.73,.82,.88,.94,1.02,1.08,1.33,1.61,1.9,2.5]);MT=np.array([12.1,11.,9.6,8.7,8.05,7.4,7.05,6.3,6.,5.45,5.05,4.7,4.1,3.9,3.,2.35,1.6,.5]);MT0=4.69      # T 14.38, Gaia DR3's 1.134 mas (+0.03), 0.02 mag of dust
MS=lambda M:M**.9 if M<1.05 else M**1.25
def prior(p):
    """Wide: stars 1 and 2 on the main sequence for their masses (light 0.4 mag, radius 15%), star 3 free to have aged (up to 1.2 mag and 40%); DR4's eccentricity."""
    M=(p[12],p[13],p[11]);L=(1-p[17]-p[18],p[17],p[18]);d=[MT0-2.5*math.log10(max(l,1e-5))-np.interp(m,MM,MT) for l,m in zip(L,M)]
    return np.array([d[0]/.4,d[1]/.4,(d[2]+.5)/.5,(p[14]-MS(M[0]))/(.15*p[14]),(p[15]-MS(M[1]))/(.15*p[15]),(p[16]-1.15*MS(M[2]))/(.2*p[16]),p[2]/.3,p[3]/.3,(math.hypot(p[7],p[8])-.322)/.1,min(0,L[0])*200])
def model(p,full=False):
    """light lost, each sector's depths times its own factor (1 +- 0.08: a star ten times brighter lies 100 arcsec away and its wings differ from sector to sector), and the baselines"""
    o=flux(p,T,EX)-1;B=np.zeros(len(T));B0=np.zeros(len(T));g={}
    for j,V in J: B[j]=V@o[j];B0[j]=V@(Y[j]-1)
    for s_ in np.unique(S): k=S==s_;h=(o-B)[k];w=SG[k]**-2.;c=((w*h*(Y-1-B0)[k]).sum()+1/DEP**2)/((w*h*h).sum()+1/DEP**2);o[k]*=c;B[k]*=c;g[int(s_)]=c
    return (o,B0-B,g) if full else (o,B0-B)
def res(p,fl=0.):
    n=len(T)+10+len(np.unique(S))
    if math.hypot(p[2],p[3])>.7 or math.hypot(p[7],p[8])>.8: return np.full(n,30.)
    try: o,B,g=model(p,True)
    except Exception: return np.full(n,30.)
    return np.nan_to_num(np.r_[(Y-1-o-B)/np.hypot(np.hypot(SG,fl),.01*np.abs(o)),prior(p),[(c-1)/DEP for c in g.values()]],nan=30.)
chi=lambda x:float((np.clip(np.abs(res(x)),0,6)**2).sum())
def jac(x,fl=0.): f=res(x,fl);return np.array([(res(x+d*np.eye(19)[i],fl)-f)/d for i,d in enumerate(np.where(x+DX<HI,DX,-DX))]).T
solve=lambda x,n,fl=0.:least_squares(res,np.clip(x,LO+1e-6,HI-1e-6),jac=jac,bounds=(LO,HI),x_scale=XS,loss='soft_l1',f_scale=5.,max_nfev=n,args=(fl,)).x
def tilt(x): i1,i2,d=(math.radians(x[k]) for k in(4,9,10));return math.degrees(math.acos(max(-1,min(1,math.cos(i1)*math.cos(i2)+math.sin(i1)*math.sin(i2)*math.cos(d)))))
def line(c,x): return '%.0f '%c+' '.join('%s %.5g'%z for z in zip(NM,x))+'  tilt %.2f'%tilt(x)
def draw(r):
    m=np.sort(r.uniform(.5,1.1,2))[::-1];m3=r.uniform(.6,1.6);R=[MS(m[0])*r.uniform(.9,1.2),MS(m[1])*r.uniform(.9,1.2),MS(m3)*r.uniform(.9,1.7)];l=10**(-.4*np.interp([*m,m3],MM,MT));l[2]*=(R[2]/MS(m3))**2;l/=l.sum();w=r.uniform(0,2*math.pi);e=abs(r.normal(.3,.06))
    return np.array([P1,3671.873+r.choice([0,P1/2]),r.normal(0,.005),r.normal(0,.03),r.choice([1,-1])*r.uniform(0,5)+90,P2,3672.6+r.uniform(-.5,.5),e*math.cos(w),e*math.sin(w),90+r.uniform(-.4,.4),r.choice([0,180])+r.normal(0,3),m3,*m,*R,l[1],l[2]])
def seek(a):
    seed,n=a;r=np.random.default_rng(seed);use(lambda s,w:s==87 and(w==99999 or abs(w)<4));Q=[]
    for _ in range(n): x=draw(r);Q.append((float((np.clip(np.abs(res(x,.05)),0,8)**2).sum()),x))
    Q.sort(key=lambda q:q[0]);o=[]
    for c,x in Q[:max(4,n//150)]:
        for fl in(.05,.015,.004,0): x=solve(x,12,fl)
        o.append((chi(x),x.tolist()))
    return o
# the three crossings at once, each with its own clocks: x and then T1, Tc2 in sector 31 and in sector 97 (less 541 and 108 pair orbits, 10 and 2 outer ones)
E3={31:(2153.9,-541,-10),87:(TR,0,0),97:(3977.1,108,2)}
def use3():
    global D3
    D3=[];use(lambda s,w:s in E3 and(w==99999 or abs(3671.873+w*P1/2-E3[int(s)][0])<4.5))
    for s in E3: k=S==s;D3.append((s,k,T[k],EX[k]))
def res3(y,fl=0.):
    x=y[:19]
    if math.hypot(x[2],x[3])>.7 or math.hypot(x[7],x[8])>.8: return np.full(len(T)+15,30.)
    o=np.empty(len(T));sl=0.
    for (s,k,t,ex),d1,d2 in zip(D3,(y[19],0,y[21]),(y[20],0,y[22])):
        A.T0R=E3[s][0];p=x.copy();p[1]=x[1]+E3[s][1]*P1+d1;p[6]=x[6]+E3[s][2]*P2+d2;X,v,m=A.state(p,SUP);h=HH/2;a=A.track(X,v,m,h,int(6/h));b=A.track(X,v,m,-h,int(6/h));o[k]=light(t,ex,*a,A.T0R,h,*b,np.array(p[14:17])*A.RS,np.array([1-p[17]-p[18],p[17],p[18]]))-1
    A.T0R=TR;B=np.zeros(len(T))
    for j,V in J: B[j]=V@(Y[j]-1-o[j])
    return np.nan_to_num(np.r_[(Y-1-o-B)/np.hypot(np.hypot(SG,fl),.01*np.abs(o)),prior(x),(x[0]-2.8065)/.001,np.array([y[19]-.01,y[21]+.0,])/.03,np.array([y[20],y[22]])/.15],nan=30.)
L3_=np.r_[LO,-.15,-1,-.15,-1];H3_=np.r_[HI,.15,1,.15,1];X3_=np.r_[XS,.004,.02,.004,.02];DX3=np.r_[DX,1e-4,2e-4,1e-4,2e-4]
def jac3(x,fl=0.): f=res3(x,fl);return np.array([(res3(x+d*np.eye(23)[i],fl)-f)/d for i,d in enumerate(np.where(x+DX3<H3_,DX3,-DX3))]).T
def solve3(x,n,fl=0.): return least_squares(res3,np.clip(x,L3_+1e-6,H3_-1e-6),jac=jac3,bounds=(L3_,H3_),x_scale=X3_,loss='soft_l1',f_scale=5.,max_nfev=n,args=(fl,)).x
def seek3(a):
    seed,secs=a;r=np.random.default_rng(seed);use3();o=[];t0=time.time();rob=lambda x,fl:float((np.log1p((res3(x,fl)/3)**2)*9).sum())
    while time.time()-t0<secs*.35:
        x=np.r_[draw(r),r.normal(0,.01),r.normal(0,.1),r.normal(0,.01),r.normal(0,.1)];o.append((rob(x,.06),x))
        if len(o)>3000: o=sorted(o,key=lambda q:q[0])[:200]
    o=sorted(o,key=lambda q:q[0])[:40];i=0;Q=[]
    while time.time()-t0<secs and i<len(o):
        x=solve3(o[i][1],10,.06);i+=1
        if rob(x,.06)<2.5*min([rob(q[1],.06) for q in Q] or [1e9]): x=solve3(solve3(x,10,.015),10);Q.append((float((np.clip(np.abs(res3(x)),0,6)**2).sum()),x))
    return [(c,x.tolist()) for c,x in Q]
def thin(k): return lambda s,w:w==99999 or w%k==0
def scan(x,i,h,n):
    """x[i] put at the best of 2n+1 values h apart, the others held"""
    v=x[i]+h*np.arange(-n,n+1);c=[]
    for q in v: z=x.copy();z[i]=q;c.append(float(np.log1p((res(z,.02)/3)**2).sum()))
    x=x.copy();x[i]=v[int(np.argmin(c))];return x
def wide(a):
    """from sector 87 outwards; the two periods are scanned before each new sector's light joins the fit"""
    x=np.array(a[1]);t=thin(5)
    for keep,h1,h2 in((lambda s,w:s==87 and t(s,w),1e-4,0),(lambda s,w:s in(87,97) and t(s,w) and not(s==97 and w==99999),1.2e-4,0),(lambda s,w:s in(87,97) and t(s,w),2e-5,.02),(lambda s,w:s in(87,97,98) and t(s,w),2e-5,0),(lambda s,w:s>30 and t(s,w) and not(s==31 and w==99999),1.5e-5,0),(lambda s,w:s>30 and t(s,w),4e-6,.005),(t,8e-6,0)):
        use(keep);x=scan(x,0,h1,30);x=scan(x,5,h2,40) if h2 else x
        for fl in(.05,.015,0): x=solve(x,10,fl)
    return chi(x),x.tolist()
def blind(a):
    """from a solution of sector 87 alone to all the light before sector 97's crossing; nothing later is ever read"""
    x=np.array(a[1]);t=thin(5);E=lambda s,w:s<97
    for keep,h1,h2 in((lambda s,w:s==87 and t(s,w),1e-4,0),(lambda s,w:s in(31,32,87) and t(s,w) and not(s==31 and w==99999),3e-5,0),(lambda s,w:s in(31,32,87) and t(s,w),4e-6,.01),(lambda s,w:E(s,w) and t(s,w),8e-6,0)):
        use(keep);x=scan(x,0,h1,40);x=scan(x,5,h2,120) if h2 else x
        for fl in(.05,.015,0): x=solve(x,10,fl)
    return chi(x),x.tolist()
def hop(a):
    x,seed,secs=a;use(thin(4));r=np.random.default_rng(seed);b=solve(np.array(x),15);c=chi(b);t0=time.time()
    while time.time()-t0<secs:
        z=b+r.normal(0,1,19)*XS*r.choice([.5,2,6])
        if r.random()<.4: z[9]=180-z[9]
        if r.random()<.3: z[4]=180-z[4]
        q=solve(solve(z,8,.01),12);d=chi(q)
        if d<c-.01: c,b=d,q
    return c,b.tolist()
def lnp(x):
    if (x<=LO).any() or (x>=HI).any(): return -np.inf
    r=res(x);n=len(T);return -.5*(float((np.clip(r[:n],-6,6)**2).sum())+float((r[n:]**2).sum()))
def shaken(a):
    x,i=a;r=np.random.default_rng(i);x=np.array(x);z=x+r.normal(0,1,19)*XS*np.where(np.isin(np.arange(19),(0,1,5,6)),0,2)
    z=scan(scan(z,0,8e-6,30),5,.004,30)
    for fl in(.05,.015,0): z=solve(z,12,fl)
    return chi(z),z.tolist()
def dips(x,a,b,step=.005):
    """times in a..b when more light is lost than the pair's own eclipses take: middle, deepest, hours"""
    t=np.arange(a,b,step);f=1-flux(x,t,f=max(b-TR,1)+3,b=max(TR-a,1)+3);k=f>.17;e=np.where(np.diff(np.r_[0,k,0]))[0];return [(t[p+f[p:q].argmax()],f[p:q].max(),(q-p)*step*24) for p,q in zip(e[::2],e[1::2])]
def iso(t): return str(np.datetime64('2014-12-08T12:00')+np.timedelta64(int(round(t*1440)),'m')).replace('T',' ')
if __name__=='__main__':
    m=sys.argv[1]
    if m=='data': data();sys.exit()
    if m=='search':
        t0=time.time()
        with Pool(4) as p: R=sum(p.map(seek,[(int(sys.argv[3])*100+i,int(sys.argv[2])) for i in range(4)]),[])
        old=json.load(open(SR)) if os.path.exists(SR) else [];R=sorted(old+R,key=lambda r:r[0])[:60];json.dump(R,open(SR,'w'));use(lambda s,w:s==87 and(w==99999 or abs(w)<4));print(len(T),'points',time.time()-t0,'s')
        for c,x in R[:8]: print(line(c,x))
    if m=='search3':
        F=SR.replace('search','search3');t0=time.time()
        with Pool(4) as p: R=sum(p.map(seek3,[(int(sys.argv[3])*100+i,float(sys.argv[2])) for i in range(4)]),[])
        R=sorted((json.load(open(F)) if os.path.exists(F) else [])+R,key=lambda r:r[0])[:60];json.dump(R,open(F,'w'));use3();print(len(T),'points, solutions',len(R))
        for c,x in R[:10]: print(line(c,x[:19]),'slips',np.round(x[19:],4))
    if m=='widen':
        R=[(c,x[:19]) for c,x in json.load(open(SR.replace('search','search3')))];K=[]
        for c,x in R:
            g=(round(x[10]/180)%2,round((x[1]-3671.873)/P1*2),x[7]>0)
            if g not in [k[2] for k in K]: K.append((c,x,g))
        with Pool(4) as p: print(len(K),'starts');use(thin(5));Q=sorted(p.map(wide,K[int(sys.argv[3]):int(sys.argv[3])+int(sys.argv[2])],chunksize=1),key=lambda r:r[0])
        use();print(len(T),'points');[print(line(c,x)) for c,x in Q[:6]]
        if not os.path.exists(JS) or Q[0][0]<json.load(open(JS))['chi2']: json.dump(dict(chi2=Q[0][0],points=len(T),x=Q[0][1]),open(JS,'w'))
    if m in('fit','show','held','sample','errors','forecast','figure'): use();x=np.array(json.load(open(JS))['x'])
    if m=='fit':
        use(thin(4))
        with Pool(4) as p: R=sorted(p.map(hop,[(x,i+int(time.time())%9999,float(sys.argv[3])) for i in range(int(sys.argv[2]))]),key=lambda r:r[0])
        for c,z in R: print(line(c,z))
        if R[0][0]<chi(x): json.dump(dict(chi2=R[0][0],points=len(T),x=R[0][1]),open(JS,'w'))
    if m=='show':
        print(line(chi(x),x),'for',len(T),'points');o,B,g=model(x,True);print('  priors',np.round(prior(x),1),'  depth factors',{k:round(float(v),3) for k,v in g.items()});r=(Y-1-o-B)/SG
        for s in np.unique(S):
            for c in(0,1):
                k=(S==s)&((W==99999)==c)
                if k.sum(): print('  sector %d%s: chi2 %.0f for %d'%(s,' crossing' if c else '',(np.clip(r[k],-6,6)**2).sum(),k.sum()))
    if m=='held':   # sectors 97 and 98 never read: the starts are step `search`'s, made from sector 87 alone
        K={}
        for c,z in json.load(open(SR)): K.setdefault((round(z[10]/180)%2,round((z[1]-3671.873)/P1*2)%2,z[7]>0),(c,z))
        with Pool(4) as p: R=sorted(p.map(blind,list(K.values()),chunksize=1),key=lambda r:r[0])
        for c,z in R: print(line(c,np.array(z)))
        y=np.array(R[0][1]);use(lambda s,w:s==97 and w==99999);o,B=model(y);r=(Y-1-o-B)/SG;print('the crossing of sector 97, never fitted: chi2 %.0f for %d points (fitted with it: %.0f)'%((r**2).sum(),len(T),(res(x)[:len(T)]**2).sum()));b=[]
        for d in np.arange(-.3,.301,.004): T0_=T.copy();T[:]=T-d;o,B=model(y);T[:]=T0_;b.append(((((Y-1-o-B)/SG)**2).sum(),d))
        print('moved in time for the best match: %+.0f min, chi2 %.0f'%(min(b)[1]*1440,min(b)[0]));json.dump(y.tolist(),open(os.path.join(H,'r4920-held.json'),'w'))
    if m=='sample':   # N more steps of 44 walkers, kept in ~/.cache/duet-r4920-chain.npy
        import emcee
        F=os.path.expanduser('~/.cache/duet-r4920-chain.npy');use(thin(8));C=np.load(F) if os.path.exists(F) else None
        if C is None: J_=np.array([(res(x+np.eye(19)[i]*DX)-res(x-np.eye(19)[i]*DX))/2/DX[i] for i in range(19)]).T*XS;V=np.linalg.inv(J_.T@J_)*np.outer(XS,XS);r=np.random.default_rng(2);Z=[z for z in r.multivariate_normal(x,V*.5,400) if np.isfinite(lnp(z))][:44]
        else: Z=C[-1,:,:19]
        with Pool(4) as p: E=emcee.EnsembleSampler(44,19,lnp,pool=p,moves=[(emcee.moves.DEMove(),.7),(emcee.moves.DESnookerMove(),.1),(emcee.moves.StretchMove(),.2)]);E.run_mcmc(np.array(Z),int(sys.argv[2]))
        D=np.concatenate([E.get_chain(),E.get_log_prob()[:,:,None]],2)[4::5];D=D if C is None else np.concatenate([C,D]);np.save(F,D);print(len(D)*5,'steps, acceptance %.2f, best %.1f, start %.1f'%(E.acceptance_fraction.mean(),D[:,:,-1].max(),lnp(x)),'median by quarter',[round(float(np.median(q)),1) for q in np.array_split(D[:,:,-1],4)])
    if m=='errors':
        D=np.load(os.path.expanduser('~/.cache/duet-r4920-chain.npy'));Z=D[len(D)//2:,:,:19].reshape(-1,19);hy=math.hypot;G=[(n,Z[:,i]) for i,n in enumerate(NM)]+[(n,np.array([g(z) for z in Z[::5]])) for n,g in(('tilt_deg',tilt),('e1',lambda z:hy(z[2],z[3])),('e2',lambda z:hy(z[7],z[8])),('w2_deg',lambda z:math.degrees(math.atan2(z[8],z[7]))),('M2/M1',lambda z:z[13]/z[12]),('M3/(M1+M2)',lambda z:z[11]/(z[12]+z[13])),('R1/R3',lambda z:z[14]/z[16]),('R2/R3',lambda z:z[15]/z[16]),('density1',lambda z:z[12]/z[14]**3),('density2',lambda z:z[13]/z[15]**3),('density3',lambda z:z[11]/z[16]**3))]
        with open(os.path.join(H,'r4920-errors.csv'),'w') as f:
            f.write('parameter,median,minus,plus\n')
            for n,v in G: a,b,c=np.percentile(v,[16,50,84]);f.write('%s,%.7g,%.2g,%.2g\n'%(n,b,b-a,c-b));print('%s %.6g -%.2g +%.2g'%(n,b,b-a,c-b),end='; ')
        np.savetxt(os.path.join(H,'r4920-draws.csv'),Z[np.random.default_rng(0).permutation(len(Z))[:40]],fmt='%.8g',delimiter=',',header=','.join(NM),comments='')
    if m=='forecast':
        Z=np.loadtxt(os.path.join(H,'r4920-draws.csv'),delimiter=',',skiprows=1) if os.path.exists(os.path.join(H,'r4920-draws.csv')) else [];O=[]
        for a,b in((1320,3700),(3700,5200)):
            for t,d,h in dips(x,a,b): O.append((t,d,h))
        for t,d,h in O:
            s=[min(q,key=lambda v:abs(v[0]-t))[0] for q in(dips(z,t-.6,t+.6) for z in(Z[:10] if t>4400 else [])) if q];print('BTJD %.3f %s UTC  %2.0f%% lost  %4.1f h%s'%(t,iso(t),100*d,h,'  +- %.0f min'%(np.std(s)*1440) if s else ''))
    if m=='figure':
        import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
        from matplotlib.patches import Circle
        use(lambda s,w:w==99999);o,B=model(x);f=plt.figure(figsize=(14,7.6));g=f.add_gridspec(2,3,height_ratios=(1.35,1),hspace=.32,wspace=.16);ink,red='#1f2933','#c2410c';K=tracks(x,310,1530);R=np.array(x[14:17]);tm={31:[2153.555,2154.365],87:[3672.22,3673.025],97:[3976.43,3976.82,3977.08]};nm={31:'October 2020',87:'December 2024',97:'October 2025'}
        for i,s in enumerate((31,87,97)):
            a=f.add_subplot(g[0,i]);k=S==s;a.plot(T[k],100*(Y-B)[k],'.',color='#9aa5b1',ms=4);a.plot(T[k],100*(1+o[k]),color=red,lw=1.5);a.set_title(f'{nm[s]} (sector {s})',loc='left',fontsize=11,color=ink);a.set_ylim(15,106);a.set_xlabel('day (BTJD)');a.ticklabel_format(useOffset=False);a.grid(alpha=.2);a.spines[['top','right']].set_visible(False)
            if i==0: a.set_ylabel('light, % of full')
            b=f.add_subplot(g[1,i])
            for n,t in enumerate(tm[s]):
                a.axvline(t,color='#64748b',lw=.7,ls=':');a.text(t,102.5,'abc'[n],ha='center',fontsize=9,color='#475569')
                j=int(round(abs(t-TR)/HH));z=abs(t-TR);X,V=(K[0],K[1]) if t>=TR else (K[2],K[3]);sg=1 if t>=TR else -1;j=int(z/HH);u=(z-j*HH)*sg;q=np.array([X[j,c]+V[j,c]*u for c in range(3)]);h=1-(z/HH-j);a0=[np.array(v) for v in(X[j],X[j+1])];w=z/HH-j;H_=sg*HH;q=(1-3*w*w+2*w**3)*X[j]+(w-2*w*w+w**3)*H_*V[j]+(3*w*w-2*w**3)*X[j+1]+(w**3-w*w)*H_*V[j+1];q=q/A.RS;cx=n*2.6
                for v in [v for v in np.argsort(-q[:,2]) if abs(q[v,0]-q[2,0])<1.6]: b.add_patch(Circle((cx+q[v,0]-q[2,0],q[v,1]-q[2,1]),R[v],color=('#b45309','#dc6b2f','#f6c453')[v],ec='#7c2d12',lw=.6))
                b.text(cx,-1.5,'abc'[n],ha='center',color='#475569')
            b.set_xlim(-1.3,6.6);b.set_ylim(-1.75,1.0);b.set_aspect('equal');b.axis('off')
        f.savefig(os.path.join(H,'r4920-crossings.png'),dpi=95,bbox_inches='tight')
