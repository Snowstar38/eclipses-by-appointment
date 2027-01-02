"""R4726 (TIC 352566383) as three stars: a 6.97-d pair whose eclipses come and go inside an 80.4-d orbit that has begun to eclipse too.  switch_photodyn.py's machinery, with the outer crossings of 2026 added.
Steps:  search N S   N random starts from seed S (times, depths and empty seasons of the pair, both outer crossings, and the outer passages of 2020 and 2023 that show nothing)
        hop K T S    the best K perturbed and refitted for T seconds each;   turn N S     N starts from the best ones with the periastron turned right round;
        save K   the best K into r4726-solutions.json;   show   their eclipse seasons, their next outer crossings, and what they say of the small dip at BTJD 4108.95, which the fit never sees
Run from the repository root:  python3 reviews/duet-findings/triples/r4726_photodyn.py <step>   (needs numba, SciPy; R4726's events from switch_photodyn.py R4726 data)"""
import os,sys,json,glob,time,math,warnings;import numpy as np
from multiprocessing import Pool
from scipy.optimize import least_squares
warnings.filterwarnings('ignore');H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);import switch_photodyn as S,a73_photodyn as A
CD=os.path.expanduser('~/.cache/duet-r4726');os.makedirs(CD,exist_ok=True);P,E0=6.9702,3141.80
OUT=((4110.44,2,0,.155,.012),(4140.63,0,2,.024,.004));NONE=(3145.46,2050.2)   # crossings: time, star in front, star behind, depth and its error; passages with nothing
def setup():
    S.setup('R4726');E=[e for e in S.EV]
    z=np.load(H+'/r4726-cube-lc.npz')   # 2026: the pair's dates in sectors 101-103 hold nothing
    for s in('s101','s102','s103'):
        t=z[s][0]
        for k in(0,.5):
            for n in np.arange(math.ceil((t[0]-E0)/P-k),(t[-1]-E0)/P-k): c=E0+(n+k)*P;E+=[np.array([0,c,.05,0.,0.])]*int((np.abs(t-c)<.12).any() and abs(c-4110.5)>.6)
    S.EV=np.array(sorted(E,key=lambda e:e[1]));S.FWD=4200-S.C['TR'];S.BACK=S.C['TR']-1640
def path(K,t):
    """Sky positions of the three stars at times t (cubic Hermite between steps)."""
    X,V,Y,W=K;z=(t-A.T0R)/S.HH;o=np.empty((len(t),3,3))
    for sg,X,V in((1,X,V),(-1,Y,W)):
        m=(z>=0) if sg>0 else (z<0);a=np.abs(z[m]);k=np.minimum(a.astype(int),len(X)-2);w=(a-k)[:,None,None];h=sg*S.HH
        o[m]=(1-3*w*w+2*w**3)*X[k]+(w-2*w*w+w**3)*h*V[k]+(3*w*w-2*w**3)*X[k+1]+(w**3-w*w)*h*V[k+1]
    return o
OE=.02
def outer(p,K):
    R=np.array(p[14:17]);L=[1-p[17]-p[18],p[17],p[18]];r=[]
    for t0,i,j,d,e in OUT:
        t=t0+np.arange(-6,6,.03);x=path(K,t);s=np.hypot(*(x[:,i]-x[:,j])[:,:2].T)/A.RS;s=np.where(x[:,i,2]<x[:,j,2],s,s+30)
        k=s.argmin();dm=L[j]*A.lost(s[k]/R[j],R[i]/R[j]);r+=[(t[k]-t0)/OE,(dm-d)/e if s[k]<R[i]+R[j] else -d/e-(s[k]-R[i]-R[j])*3]
    for t0 in NONE:
        x=path(K,t0+np.arange(-1,1,.05));s=(np.hypot(*(x[:,2]-x[:,0])[:,:2].T)/A.RS-R[2]-R[0]).min()
        r+=[min(0,s)*10]
    return r+[(p[5]-80.415)/1.2,(math.hypot(p[7],p[8])-.232)/.03]
def cost(p):
    if math.hypot(p[7],p[8])>.7 or math.hypot(p[2],p[3])>.5: return np.full(2*len(S.EV)+8+len(S.prior(p)),50.)
    try: K=S.tracks(p);r=S.times(p)
    except Exception: return np.full(2*len(S.EV)+8+len(S.prior(p)),50.)
    return np.nan_to_num(np.clip(np.r_[r,outer(p,K)],-300,300),nan=50.)
def start(rng):
    x=S.start(rng,80.4+rng.normal(0,.15));x[0]=P+rng.normal(0,.01);x[4]=90+rng.uniform(-2,2);x[6]=3140+rng.uniform(-40,40) if rng.random()<.2 else 3145.46+rng.normal(0,1.)-(0 if rng.random()<.5 else 50.2);x[7:9]=.22*np.array([math.cos(a:=rng.uniform(0,6.283)),math.sin(a)]);x[9]=90+rng.choice([-1,1])*rng.uniform(.5,6);x[10]=rng.choice([-1,1])*rng.uniform(0,30) if rng.random()<.7 else rng.uniform(-180,180)
    return np.clip(x,S.LO+1e-6,S.HI-1e-6)
fit=lambda x,n,f=4.:least_squares(cost,np.clip(x,S.LO+1e-6,S.HI-1e-6),bounds=(S.LO,S.HI),x_scale=S.XS,loss='soft_l1',f_scale=f,max_nfev=n)
def pattern(p):
    """How far the seasons and the outer crossings are from what is seen, times left out."""
    K=S.tracks(p);r=[]
    for kd,t,e,d,_ in S.EV[::2]:
        if kd<0: continue
        tc,s,k=A.meet(t,A.T0R,*K,S.HH);s/=A.RS*(p[14]+p[15]);r.append(min(0,s-1)*8 if not kd else (s-(.85 if d<.05 else .4))*(8 if d<.05 else 4 if s>.4 else 0))
    o=outer(p,K);return np.r_[r,np.clip([o[0]/20,o[1]/6,o[2]/20,o[3]/6,o[4]/4,o[5]/4],-6,6)]
def one(seed):
    setup();rng=np.random.default_rng(seed);b=(1e99,None)
    for _ in range(int(os.environ.get('ND',400))):
        x=start(rng)
        try: c=np.log1p(pattern(x)**2).sum()
        except Exception: continue
        if c<b[0]: b=(c,x)
    x=b[1]
    for S.TE,S.DE,n in((.05,.3,12),(.01,.1,15),(.002,.05,20)): q=fit(x,n);x=q.x
    return float(2*q.cost),[float(v) for v in x]
def hop(a):
    """Perturb, refit with the clock loose, then tighter in steps; walk on from the best (or, now and then, from the latest)."""
    global OE
    x,seed,secs=a;setup();rng=np.random.default_rng(seed);b=np.array(x);S.TE,S.DE=.002,.05;c=2*fit(b,1).cost;t0=time.time();y=b;g=0
    W=np.array([.0005,.003,.004,.004,.4,.1,.3,.02,.02,.4,1.5,.05,.02,.01,.02,.01,.02,.0003,.002,.02])
    while time.time()-t0<secs:
        z=y+rng.normal(0,1,20)*W*rng.choice([.5,1.5,4])*(g>0);g+=1
        for S.TE,S.DE,OE,n in((.02,.1,.4,8),(.007,.07,.1,8),(.002,.05,.02,10)): q=fit(z,n);z=q.x
        if 2*q.cost<c: c,b=float(2*q.cost),q.x
        y=q.x if 2*q.cost<c*1.3 else b
    return float(c),[float(v) for v in b]
def turned(a):
    """One start from a good solution x with the outer orbit's periastron turned to the angle w and Gaia's eccentricity."""
    global OE
    x,w,seed=a;setup();rng=np.random.default_rng(seed);z=np.array(x);z[7:9]=.232*math.cos(w),.232*math.sin(w);z[6]+=rng.normal(0,2);z[5]=80.4+rng.normal(0,.3);z[11]*=rng.uniform(.7,1.3);z[10]*=rng.uniform(.6,1.4);z[2:4]+=rng.normal(0,.01,2)
    for S.TE,S.DE,OE,n in((.03,.1,.8,10),(.01,.1,.2,10),(.004,.07,.05,10),(.002,.05,.02,12)): q=fit(z,n);z=q.x
    return float(2*q.cost),[float(v) for v in z]
def best(k,pat='*'):
    R=sorted(q for f in glob.glob(f'{CD}/{pat}.json') for q in json.load(open(f)));Z=[]
    for q in R:
        if all(abs(S.tilt(q[1])-S.tilt(z[1]))>1 or abs(q[1][9]-z[1][9])>.7 or abs(q[1][4]-z[1][4])>.7 for z in Z): Z.append(q)
    return Z[:k]
if __name__=='__main__':
    m=sys.argv[1]
    if m=='search':
        n,s=int(sys.argv[2]),int(sys.argv[3]);R=[];t0=time.time()
        with Pool(4) as p:
            for q in p.imap_unordered(one,range(s,s+n)):
                R.append(q);json.dump(sorted(R),open(f'{CD}/s{s}.json','w'))
        print('%d starts %.0f s'%(n,time.time()-t0));[print(S.line(*q),'tilt %.1f'%S.tilt(q[1])) for q in sorted(R)[:8]]
    if m=='hop':
        with Pool(4) as p: R=sorted(p.map(hop,[(q[1],int(sys.argv[4])+i,float(sys.argv[3])) for i,q in enumerate(best(int(sys.argv[2])))],chunksize=1))
        json.dump(R,open(f'{CD}/hop{sys.argv[4]}.json','w'));[print(S.line(*q),'tilt %.1f'%S.tilt(q[1])) for q in R]
    if m=='turn':
        B=best(3);n=int(sys.argv[2]);R=[]
        with Pool(4) as p:
            for q in p.imap_unordered(turned,[(B[i%len(B)][1],2*math.pi*i*.381966,int(sys.argv[3])+i) for i in range(n)]): R.append(q);json.dump(sorted(R),open(f'{CD}/turn{sys.argv[3]}.json','w'))
        [print(S.line(*q),'tilt %.1f'%S.tilt(q[1])) for q in sorted(R)[:6]]
    if m=='events':
        setup();c,x=best(1)[0];x=np.array(x);print(S.line(c,x),'tilt %.1f'%S.tilt(x))
        for o in S.times(x,full=True): print('  %+d %.3f  O-C %+6.1f min  depth %.4f model %.4f  s %.2f'%(o[0],o[1],o[2]*1440,o[3],o[4],o[6]))
        print('outer:',' '.join('%.2f'%v for v in outer(x,S.tracks(x))))
    if m=='save': json.dump(best(int(sys.argv[2])),open(H+'/r4726-solutions.json','w'))
    if m=='show':
        yr=lambda t:2000+(t+2457000-2451544.5)/365.25;setup();z=np.load(H+'/r4726-cube-lc.npz')['s101'];t,f=z;a=np.abs(t-4108.95)<.055;b=(np.abs(t-4108.95)>.12)&(np.abs(t-4108.95)<.6);y=f-np.polyval(np.polyfit(t[b]-4108.95,f[b],1),t-4108.95);print('dip at 4108.95: %.1f +- %.1f ppt'%(-1e3*y[a].mean(),1e3*y[b].std()/a.sum()**.5))
        for c,x in json.load(open(H+'/r4726-solutions.json')):
            x=np.array(x);S.FWD,S.BACK=7000.,1700.;K=S.tracks(x);u=np.arange(4107.3,4111.9,.01);R=x[14:17]*A.RS;L=np.array([1-x[17]-x[18],x[17],x[18]]);l=1-A.light(u,K[0],K[1],A.T0R,S.HH,K[2],K[3],R,L)
            O=S.seasons(x,1500,9000);E=[o[1] for o in O if o[3]>.002];g=np.where(np.diff(E)>60)[0]
            print('cost %.0f  outer %.2f d  tilt %.1f deg  %.2f + %.2f + %.2f Msun  the pair eclipses '%(c,x[5],S.tilt(x),x[12],x[13],x[11])+', '.join('%.1f to %.1f'%(yr(p),yr(q)) for p,q in zip(np.r_[E[0],np.array(E)[g+1]],np.r_[np.array(E)[g],E[-1]])))
            n=l>.001;e=np.where(np.diff(n.astype(int))!=0)[0]+1;print('   sector 101, model dips (BTJD, ppt): '+'; '.join('%.2f to %.2f, %.1f'%(u[p],u[q-1],1e3*l[p:q].max()) for p,q in zip(e[::2],e[1::2])))
            v=np.arange(4060,5200,.02);p=path(K,v);W=[]
            for i,j,nm in((2,0,'in front of star 1'),(0,2,'behind star 1')):
                s_=np.where(p[:,i,2]<p[:,j,2],np.hypot(*(p[:,i]-p[:,j])[:,:2].T)/A.RS-x[14]-x[16],9)
                for q in np.where((s_[1:-1]<s_[:-2])&(s_[1:-1]<=s_[2:])&(s_[1:-1]<0))[0]+1: W.append((v[q],nm))
            print('   outer crossings: '+'; '.join('%.2f %s'%w for w in sorted(W)));n[0]=n[-1]=False
