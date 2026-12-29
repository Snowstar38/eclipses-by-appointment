"""R6039 (TIC 279328387, HD 18220): three stars under gravity fitted to all its TESS light: the pair's shallow eclipses (sectors 4-108), the pair crossing the giant's face at BTJD 3954 and the giant hiding both of its stars, one after the other, at BTJD 4298.6.
Stars 1 and 2 are the pair, star 3 the giant.  Integrator and parameters are a73_photodyn.py's, overlaps r4920_photodyn.py's; Gaia DR4's SB1 row (three conjunctions of 2017-18, eccentricity, direction, K 33.07 km/s) is met at Gaia's own dates, since the pair turns the wide orbit by some 1 deg a year.
  r6039-light.npz   BTJD, light, error, exposure, window, order of its baseline, sector: full-frame cubes (../../edge-on/unseen/common.py cubes, unflattened), 30- and 60-minute means; crossings carry an error of 0.17% for the slow waves
  search SEC SEED   random starts;   refine SEC   shaken refits   (4 cores; ~/.cache/duet-hidden-fits/R6039.json);   save   into r6039-solutions.json
  show, forecast, blind SEC (one crossing left out, foretold from the rest), figure
Run from the repository root:  python3 reviews/duet-findings/triples/hidden-pairs/r6039.py STEP   (needs numba, SciPy)"""
import os;os.environ['OMP_NUM_THREADS']='1';os.environ['NUMBA_NUM_THREADS']='1'
import sys,json,math,time,numpy as np
H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H+'..')
import a73_photodyn as A,r4920_photodyn as B
from multiprocessing import Pool
from scipy.optimize import least_squares
T0=4298.;A.T0R=B.TR=T0;P1=7.40902;E0=4298.;HH=P1/16;FT=os.path.expanduser('~/.cache/duet-hidden-fits/');os.makedirs(FT,exist_ok=True);NM=A.NM;N=len(NM)
def setup():
    global T,Y,S,EX,GI,SE,GR,LO,HI,XS,DX
    a=np.load(H+'r6039-light.npz')['Z'];T,Y,S,EX,GI,OR,SE=a.T;S=S.copy();GR=[]
    for w in np.unique(GI): i=np.where(GI==w)[0];x=(T[i]-T[i].mean())/np.ptp(T[i]);GR.append((i,np.vander(x,int(OR[i[0]])+1)))
    LO=np.array([P1-.04,4297.4,-.12,-.12,65,208.4,4298.3,.05,-.25,85,-200,.6,.4,.3,.5,.3,6,.004,.94]);HI=np.array([P1+.04,4299.2,.12,.12,115,211,4299.3,.33,.15,95,200,3.5,2.2,2.,3.5,3,40,.03,.988])
    XS=np.array([1e-4,.01,.005,.01,.3,.05,.03,.005,.005,.2,1.,.08,.05,.05,.04,.04,.3,.0005,.0008]);DX=np.array([2e-6,2e-4,1e-4,2e-4,.01,2e-3,1e-3,3e-4,3e-4,.004,.04,.004,.004,.004,.003,.003,.02,1e-5,2e-5])
def tr(p,lo,hi): x,v,m=A.state(p,False);return (*A.track(x,v,m,HH,int((hi-T0)/HH)+4),*A.track(x,v,m,-HH,int((T0-lo)/HH)+4))
def raw(p,t=None,ex=None,K=None):
    t,ex=(T,EX) if t is None else (t,ex if ex is not None else np.full(len(t),.007));K=K or tr(p,min(t.min(),T0-5)-1,max(t.max(),T0+5)+1);return B.light(t,ex,K[0],K[1],T0,HH,K[2],K[3],np.array(p[14:17])*A.RS,np.array([1-p[17]-p[18],p[17],p[18]]))
def fitted(p,K=None):
    r=raw(p,K=K);m=r.copy();b=np.empty(len(m))
    for i,V in GR: M=V*m[i][:,None]/S[i][:,None];b[i]=V@np.linalg.lstsq(M,Y[i]/S[i],rcond=None)[0]
    return b*m,r,b
def k3(p): m3,M1,M2=p[11:14];e=math.hypot(p[7],p[8]);return 212.9*p[5]**(-1/3)*(M1+M2)*math.sin(math.radians(p[9]))/(m3+M1+M2)**(2/3)/math.sqrt(1-e*e)
ms=lambda M:M**.9 if M<1.05 else M**1.2
GC=((944.337,1),(1020.19,-1),(1153.994,1));GT=850.   # Gaia's conjunctions (SB1 row; 1: the giant in front) and the middle of its 5.5 years
def swing(p): m3,M1,M2=p[11:14];m=M1+M2;a1=(m*(p[0]/365.25)**2)**(1/3);a2=((m+m3)*(p[5]/365.25)**2)**(1/3);return .75*2*math.pi/p[5]*M1*M2/m**2*(a1/a2)**2/(1-p[7]**2-p[8]**2)**2      # radians a day by which the pair turns the wide orbit's long axis
def conj(p,X,sg=-1):
    """when the giant and the pair's middle line up near Gaia's three dates (light time left out: Gaia's dates are the giant's)"""
    m=p[12:14];c=(X[:,0]*m[0]+X[:,1]*m[1])/m.sum()-X[:,2];O=math.radians(p[10]);u=c[:,0]*math.cos(O)+c[:,1]*math.sin(O);t=T0+sg*HH*np.arange(len(X));z=np.where(u[1:]*u[:-1]<0)[0];o=[]
    for g,s in GC:
        k=z[(c[z,2]*s>0)&(abs(t[z]-g)<60)]
        if len(k)==0: o.append(60.);continue
        k=k[np.argmin(abs(t[k]-g))];o.append(t[k]+sg*HH*u[k]/(u[k]-u[k+1])-g)
    return o
def prior(p,K=None):
    K=K or tr(p,925,T0+5);d=swing(p)*(T0-GT);h=p[7]*math.cos(d)+p[8]*math.sin(d);k=p[8]*math.cos(d)-p[7]*math.sin(d);q=conj(p,K[2])
    return np.array([(k3(p)-33.07)/.15,(h-.2175)/.004,(k+.1083)/.004,*(np.array(q)/.25),(p[11]-1.25)/.4,min(0,p[14]-.95*ms(p[12]))/.05,max(0,p[14]-1.9*ms(p[12]))/.1,(p[15]-1.03*ms(p[13]))/.07,max(0,p[13]-p[12])/.03,p[3]/.05])
def res(p): K=tr(p,925,T.max()+1);m,r,_=fitted(p,K);return np.r_[(Y-m)/np.hypot(S,.03*(1-r)),prior(p,K)]
def jac(x): f=res(x);return np.array([(res(x+d*np.eye(N)[i])-f)/d for i,d in enumerate(np.where(x+DX<HI,DX,-DX))]).T
def solve(x,n): return least_squares(res,np.clip(x,LO+1e-9,HI-1e-9),jac=jac,bounds=(LO,HI),x_scale=XS,loss='soft_l1',f_scale=3.,max_nfev=n)
EC=2164.62531
def clock(p,n=288):
    """the pair's period turned until its eclipse of BTJD 2164.625 falls there"""
    p=p.copy()
    for _ in range(4):
        X=tr(p,EC-3,T0+3)[2];d=X[:,1]-X[:,0];t=T0-HH*np.arange(len(X));z=np.where((d[1:,0]*d[:-1,0]<0)&(d[1:,2]<0))[0];u=d[z,0]/(d[z,0]-d[z+1,0]);c=t[z]-HH*u;j=np.argmin(abs(c-EC))
        k=round((T0-EC)/P1);p[0]+=(c[j]-EC)/k
    return p
def start(rg):
    m3=rg.uniform(1,2.);mb=1.9;[mb:=(.7165*(m3+mb)**2)**(1/3) for _ in range(30)];q=rg.uniform(.65,1);M1=mb/(1+q);s=rg.choice([-1,1]);i1=90+s*rg.uniform(2,7);tilt=rg.uniform(-25,25)
    if rg.random()<.25: tilt+=180
    p=np.array([P1+rg.normal(0,.003),4298.32+rg.normal(0,.03),rg.normal(-.018,.004),0,i1,209.657,4298.8,.232,-.073,90+rg.normal(0,1.2),(tilt+180)%360-180,m3,M1,mb-M1,ms(M1)*rg.uniform(1,1.7),ms(mb-M1),rg.uniform(12,24),rg.uniform(.006,.012),.97]);return clock(p)
def cost(x): return np.minimum(np.abs(res(x)),6).sum()
DROP=None
def search(a):
    sd,sec=a[:2];setup()
    if len(a)>2: S[(EX>.03)&(SE==a[2])]=9.
    rg=np.random.default_rng(sd);t0=time.time();L=[]
    while time.time()-t0<sec*.3: x=start(rg);L.append((cost(x),x))
    L.sort(key=lambda z:z[0]);o=[];k=0
    while time.time()-t0<sec and k<len(L):
        try: r=solve(L[k][1],25);o.append((2*r.cost,r.x.tolist()))
        except Exception: pass
        k+=1
    return sorted(o)
def shake(a):
    x,sd,sec=a;setup();rg=np.random.default_rng(sd);t0=time.time();b=None
    while time.time()-t0<sec:
        try: r=solve(np.array(b.x if b is not None else x)+(rg.normal(0,1.5,N)*XS if b is not None or sd%4 else 0),15)
        except Exception: continue
        if b is None or r.cost<b.cost: b=r
    return 2*b.cost,b.x.tolist()
F=lambda t='':FT+f'R6039{t}.json'
load=lambda t='':json.load(open(F(t))) if os.path.exists(F(t)) else []
def show(x): x=np.array(x);z=res(x)[:len(T)]**2;c=lambda s,e:z[(SE==s)&(EX>.03 if e else EX<.03)].mean();return ' '.join('%s %.5g'%v for v in zip(NM,x))+'  K3 %.2f e2 %.3f tilt %.1f chi2 %.0f/%d  s97 crossing %.2f s108 crossing %.2f eclipses %s'%(k3(x),math.hypot(x[7],x[8]),B.tilt(x),z.sum(),len(T),c(97,1),c(108,1),' '.join('%d:%.2f'%(s,c(s,0)) for s in np.unique(SE)))
iso=lambda t:str(np.datetime64('2014-12-08T12:00')+np.timedelta64(int(round(t*1440)),'m')).replace('T',' ')
def marks(x,s):
    """when each star of the pair is on (sector 97) or behind (108) the giant's disc"""
    x=np.array(x);K=tr(x,T.min()-1,T.max()+3);lo,hi=(3948,3962) if s==97 else (4292,4306);X,sg=(K[0],1) if lo>T0 else (K[2],-1);t=T0+sg*HH*np.arange(len(X));o=np.argsort(t);g=np.arange(lo,hi,.01);O=[]
    from scipy.interpolate import CubicSpline
    X=np.concatenate([K[2][::-1],K[0][1:]]);t=T0+HH*(np.arange(len(X))-(len(K[2])-1));C=CubicSpline(t,X)(g)
    for i in(0,1): d=np.hypot(*(C[:,i]-C[:,2])[:,:2].T);j=np.flatnonzero(d<x[16]*A.RS);O.append((f'star {i+1}',g[j[0]],g[j[-1]]) if len(j) else (f'star {i+1}',np.nan,np.nan))
    return O
def depth(x,t0):
    t=np.arange(t0,t0+7.6,.01)
    for k in range(4):
        d=1-raw(x,t);
        if (d>.0008).sum()<60: break
        t=t+30
    p=[d[j] for j in range(1,len(d)-1) if d[j]>=d[j-1] and d[j]>d[j+1]];p=sorted(p)[::-1]+[0,0];return p[:2]
def errors(x,n=300):
    f=res(x);J=jac(x)/np.sqrt(np.sqrt(1+(f/3)**2))[:,None];w,V=np.linalg.eigh(np.linalg.pinv(J.T@J));q=lambda p:dict(giant=p[11],M1=p[12],M2=p[13],pair=p[12]+p[13],R1=p[14],R2=p[15],R3=p[16],tilt=B.tilt(p),i1=p[4],i2=p[9],light1=100*(1-p[17]-p[18]),light2=100*p[17]);a=q(x);Z=[q(np.clip(x+(V*np.sqrt(np.clip(w,0,None)))@z,LO,HI)) for z in np.random.default_rng(0).normal(size=(n,N))]
    return '; '.join('%s %.4g +- %.2g'%(c,a[c],np.std([z[c] for z in Z])) for c in a)
if __name__=='__main__':
    st=sys.argv[1]
    if st in('search','refine'):
        sec=float(sys.argv[2]);L=load()
        with Pool(4) as p: R=[z for r in p.map(search,[(int(sys.argv[3])+i,sec) for i in range(4)]) for z in r] if st=='search' else p.map(shake,[(L[i%4][1],100+i,sec) for i in range(4)])
        json.dump(sorted(L+[list(r) for r in R])[:60],open(F(),'w'));setup();print(len(R));[print('%.0f'%c,show(x)) for c,x in sorted(R)[:6]]
    elif st=='blind':      # random starts on everything but one crossing, which the best of them then foretells
        for s in(97,108):
            if len(sys.argv)>3 and int(sys.argv[3])!=s: continue
            with Pool(4) as p: R=sorted(z for r in p.map(search,[(40+i,float(sys.argv[2]),s) for i in range(4)]) for z in r)
            setup();i=(EX>.03)&(SE==s);print(f'sector {s} crossing left out')
            for c,x in R[:3]:
                m,r,b=fitted(np.array(x));print('  cost %.0f, scatter of the light it never saw %.5f about the forecast, %.5f about a flat line; correlation %.2f; '%(c,np.std(Y[i]-m[i]),np.std(Y[i]),np.corrcoef(r[i],Y[i])[0,1])+'; '.join('%s %.2f-%.2f'%z for z in marks(x,s)))
                json.dump(x,open(F(f'-blind{s}'),'w')) if c==R[0][0] else 0
    elif st=='save': L=[z for z in load() if z[1][9]];json.dump([x for _,x in L[:8]],open(H+'r6039-solutions.json','w'),indent=0)
    elif st=='show':
        setup();X=[np.array(x) for x in json.load(open(H+'r6039-solutions.json'))]
        for x in X: print('%.0f '%(res(x)**2).sum(),show(x))
        print(errors(X[0]))
        for x in X[:3]:
            G=globals();old=G['GC'];G['GC']=((3955.386,-1),(4298.849,1));q=conj(x,tr(x,925,T0+15)[2]);K=tr(x,925,T0+15)[0];q[1]=conj(x,K,1)[1];G['GC']=old;print('  the pair turns the wide orbit by %.2f deg a year; middle of the pair in line with the giant against Gaia\'s orbit carried forward unturned: sector 97 %+.2f d, sector 108 %+.2f d; Gaia\'s own three dates met to %s d'%(math.degrees(swing(x))*365.25,*q,np.round(conj(x,tr(x,925,T0+5)[2]),2)))
        for s in(97,108): print('contacts in sector',s,'; '.join('%s %.2f-%.2f'%z for z in marks(X[0],s)))
    elif st=='forecast':
        setup()
        for n,x in enumerate(json.load(open(H+'r6039-solutions.json'))[:3]):
            x=np.array(x);print('solution',n+1);t=np.arange(4320,5700,.02);d=1-raw(x,t);w=d>.0008;e=np.where(np.diff(np.r_[0,w.astype(int),0]))[0];w=np.convolve(w,np.ones(40),'same')>25;e=np.where(np.diff(np.r_[0,w.astype(int),0]))[0]
            for a,b in zip(e[::2],e[1::2]): print('   crossing',iso(t[a]),'to',iso(t[b-1]),'deepest %.2f%% at %s'%(100*d[a:b].max(),iso(t[a+d[a:b].argmax()])))
            print('   depth of the pair\'s deeper and shallower eclipse by year:',' '.join('%d:%.2f/%.2f%%'%(y,*(100*v for v in depth(x,(y-2014.94)*365.25))) for y in range(2017,2045,2)))
    elif st=='figure':
        import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
        setup();x=np.array(json.load(open(H+'r6039-solutions.json'))[0]);m,r,b=fitted(x);f=plt.figure(figsize=(14,8),facecolor='#fcfcfb');ax=[f.add_subplot(2,1,1)]+[f.add_subplot(2,3,3+i) for i in(1,2,3)]
        for a,(s,lo,hi,t) in zip(ax,((108,4293.4,4304.6,'2026: one star of the pair goes behind the giant, then the other, and they come out one at a time'),(97,3949,3960.4,'2025: the pair crosses the giant\'s face'),(31,2149.4,2150.25,'2020: the pair\'s own eclipse'),(107,4287.,4287.0+.0,'2026'))):
            i=(SE==s)&(T>lo)&(T<(hi if hi>lo else 9e9));i&=(EX>.03) if s in(97,108) else (EX<.03)
            if s==107: k=np.unique(GI[i])[0];i=GI==k;t='2026: the same eclipse, half as deep'
            a.plot(T[i],100*Y[i]/b[i],'.',color='#2a78d6',ms=5);g=np.arange(T[i].min(),T[i].max(),.01);a.plot(g,100*raw(x,g,K=tr(x,T.min()-1,T.max()+3)),color='#0b0b0b',lw=1.3);a.set_title(t,fontsize=10,loc='left');a.set_facecolor('#fcfcfb');a.grid(color='#e1e0d9',lw=.6);[a.spines[z].set_visible(False) for z in('top','right')];a.set_xlabel('BTJD (days)')
            if s in(31,107): a.set_ylim(99.4,100.2)
        ax[0].set_ylabel('light (%)');ax[1].set_ylabel('light (%)');plt.tight_layout();plt.savefig(H+'r6039.png',dpi=95)
