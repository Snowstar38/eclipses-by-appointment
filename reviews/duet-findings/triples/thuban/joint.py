"""Thuban's third star from everything at once: TESS's ten eclipses (thuban.py), Gaia DR4's 41 velocities one by one (gaia-velocities.csv), and the pair's path across the sky from Hipparcos to Gaia (Brandt 2021).
Gaia's lines blend the two stars, so its pull k on the bright star's velocity is free, with a square term; 0.3 km/s are added to each error.  The sky path needs the pair's node (Pavlovski et al. 2022: 252.6 deg) and distance (87.07 pc, from the pair's own size).
  python3 joint.py blind     fits that never saw the sky or the single velocities, asked for both          -> blind-output.txt
  python3 joint.py grid      the best at each length of the wide orbit, by what is allowed in (LOVE)       -> joint-grid-LVS.json, grid-output.txt
  python3 joint.py best      length free, errors by draws, mirrored orbits tried (100 s)                  -> joint.json, best-output.txt
  python3 joint.py hold      fits blind to 2024, asked for its eclipses                                  -> hold-joint-output.txt
  python3 joint.py tell      the wide orbit, where the third star is, other people's velocities, 2027     -> tell-output.txt
  python3 joint.py past      tilt and eclipses from 3000 BC to AD 4000 (100 s)                           -> past.npz, past-output.txt
  LOVE=LVS: L light, V velocities, S sky; NODE=252.6 or 72.6"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,json,numpy as np,thuban as T
from multiprocessing import Pool
from scipy.optimize import least_squares
H=T.H;LOVE=os.environ.get('LOVE','LVS');NODE=float(os.environ.get('NODE','252.6'));DIST=87.07;JIT=.3
V=np.genfromtxt(H+'gaia-velocities.csv',delimiter=',',skip_header=1);VE=np.hypot(V[:,2],JIT)
yr=lambda y:(y-2000)*365.25+2451545.-2457000
# Hipparcos-Gaia catalogue: proper motions (RA*, Dec), mas/yr
PM=[('hip',(-56.313,16.761),(.372,.400)),('hg',(-54.383,16.880),(.018,.018)),('gaia',(-56.351,12.329),(.411,.326))]
THIP=yr(np.linspace(1989.95,1993.15,7));TG=yr(np.linspace(2014.57,2017.40,7));EH=yr(1991.35);EG=yr(2016.0)
def follow(q):
    """velocity of the pair's middle and of star 1 about it at Gaia's dates (km/s), sky place of the middle at the two missions (mas, x along the pair's node)"""
    s=T.sim(T.conv(q)[:12]);W=np.r_[V[:,0],TG,THIP];o=np.argsort(-W);P=np.zeros((len(W),4))
    for j in o:
        s.integrate(W[j]);a,b=s.particles[0],s.particles[1];m=T.M1+T.M2;P[j]=((T.M1*a.vz+T.M2*b.vz)/m*1731.46,(a.vz-b.vz)*T.M2/m*1731.46,(T.M1*a.x+T.M2*b.x)/m*1000/DIST,(T.M1*a.y+T.M2*b.y)/m*1000/DIST)
    n=len(V);return P[:n,0],P[:n,1],P[n:n+7,2:],P[n+7:,2:]
def velocity(q,F=None,full=False):
    c,u,_,_=F or follow(q);y=(V[:,1]-c)/VE;A=np.c_[np.ones(len(u)),u,u*u/50]/VE[:,None];k=np.linalg.lstsq(A,y,rcond=None)[0];r=y-A@k;return (r,k,c) if full else r
def sky(q,F=None,full=False,node=None):
    _,_,g,h=F or follow(q);n=np.radians(NODE if node is None else node);R=np.array([[np.sin(n),np.cos(n)],[np.cos(n),-np.sin(n)]])   # (x along node, y 90 deg on in position angle) -> (RA*, Dec)
    g=g@R.T;h=h@R.T;ln=lambda t,p,t0:np.polyfit((t-t0)/365.25,p,1);a=ln(TG,g,EG);b=ln(THIP,h,EH);m=np.array([b[0],(a[1]-b[1])/24.65,a[0]]);d=np.array([p[1] for p in PM])-m;w=1/np.array([p[2] for p in PM]);mu=(d*w**2).sum(0)/(w**2).sum(0);r=((d-mu)*w).ravel();return (r,m,mu) if full else r
def parts(q):
    F=follow(q);return dict(L=np.r_[T.res(q,True,False)],V=velocity(q,F),S=sky(q,F))
def res(q,love=None):
    love=love or LOVE
    try:
        o=[]
        if 'L' in love: o.append(T.res(q,True,False))
        if 'V' in love or 'S' in love:
            F=follow(q)
            if 'V' in love: r=velocity(q,F);o.append(np.sign(r)*np.sqrt(18*(np.sqrt(1+(r/3)**2)-1)))
            if 'S' in love: o.append(sky(q,F))
        return np.concatenate(o)
    except Exception: return np.full((556 if 'L' in love else 0)+(41 if 'V' in love else 0)+(6 if 'S' in love else 0),1e3)
def lean(q): th=T.conv(np.array(q));return np.degrees(np.arccos(np.cos(th[4])*np.cos(th[9])+np.sin(th[4])*np.sin(th[9])*np.cos(th[10])))
def say(q):
    q=np.array(q);p=parts(q);c={k:(v**2).sum() for k,v in p.items()};_,m,mu=sky(q,full=True);r,k,_=velocity(q,full=True);th=T.conv(q)
    return f"light {c['L']:.1f} of 552, velocities {c['V']:.1f} of 41, sky {c['S']:.1f} of 6; P2 {th[5]:.0f} d, periastron {th[6]:.0f}, e2 {th[7]:.2f}, m3 {th[11]:.2f}, tilt3 {np.degrees(th[9]):.0f}, node3-node1 {np.degrees(th[10]):.0f}, lean {lean(q):.0f} deg; k {k[1]:.3f}; pull of the third star on the sky motion, Gaia less long-term {m[2][0]-m[1][0]:+.2f} {m[2][1]-m[1][1]:+.2f}, Hipparcos less long-term {m[0][0]-m[1][0]:+.2f} {m[0][1]-m[1][1]:+.2f} mas/yr"
def do_blind():
    print('seen in the Hipparcos-Gaia catalogue: Gaia less long-term -1.97 -4.55 (+-0.41 0.33), Hipparcos less long-term -1.93 -0.12 (+-0.37 0.40) mas/yr')
    R=[('light alone',q) for _,q in json.load(open(H+'three-light.json'))[:3]]+[('light and Gaia\'s second orbit, %d d'%P,q) for P,_,q in json.load(open(H+'profile.json')) if 3800<=P<=9500]
    for n,q in R:
        for node in(252.6,72.6): r,m,_=sky(np.array(q),full=True,node=node);print(f'{n:44s} node {node:5.1f}: sky {(r**2).sum():6.1f}  Gaia {m[2][0]-m[1][0]:+.2f} {m[2][1]-m[1][1]:+.2f}  Hipparcos {m[0][0]-m[1][0]:+.2f} {m[0][1]-m[1][1]:+.2f}  velocities {(velocity(np.array(q))**2).sum():.1f}')
    z=np.array(R[0][1]);z[11]=1e-6;print('no third star: sky %.1f, velocities %.1f'%((sky(z)**2).sum(),(velocity(z)**2).sum()))
FR=[i for i in range(17) if i!=5]
def _g(a):
    P2,x,love=a;x=np.array(x);x[5]=np.log(P2);x[11]=np.clip(x[11],.05,2.4)
    def f(y): q=x.copy();q[FR]=y;return res(q,love)
    z=least_squares(f,x[FR],x_scale=T.SC[FR],bounds=(T.LO[FR],T.HI[FR]),max_nfev=30);q=x.copy();q[FR]=z.x;return P2,2*z.cost,q.tolist()
GR=[4500,5000,5500,6000,6500,7000,7500,8000,9000,10000,12000,15000]
def do_grid():
    S=[q for _,_,q in json.load(open(H+'profile.json')) if _ and 4300<=_<=12000]+[q for _,q in json.load(open(H+'three-light.json'))[:2]]
    G0=[(P,q,LOVE) for P in GR for q in sorted(S,key=lambda q:abs(q[5]-np.log(P)))[:3]]
    with Pool(4) as p:
        R=p.map(_g,G0,chunksize=1);B={P:min((r for r in R if r[0]==P),key=lambda r:r[1]) for P in GR}
        for it in range(2):      # each length again from its neighbours' best
            A=[(P,B[GR[j]][2],LOVE) for i,P in enumerate(GR) for j in(i-1,i+1) if 0<=j<len(GR)]
            for r in p.map(_g,A,chunksize=1):
                if r[1]<B[r[0]][1]: B[r[0]]=r
    json.dump([B[P] for P in GR],open(H+f'joint-grid-{LOVE}.json','w'))
    for P in GR: print(f'{B[P][1]:.1f}',P,say(B[P][2]),flush=True)
def _free(a):
    x,love,hold,n=a
    if hold: T.DAT[:]=[d for d in T.FULL if d[1]<70]
    z=least_squares(lambda q:res(q,love),x,x_scale=T.SC,bounds=(T.LO,T.HI),max_nfev=n);T.DAT[:]=T.FULL;return 2*z.cost,z.x.tolist(),z.jac.tolist()
def _c(a): return 2*.5*(res(np.array(a))**2).sum()
def grid(P): return np.array([r for r in json.load(open(H+'joint-grid-LVS.json')) if r[0]==P][0][2])
def do_best():
    """length free; errors from the curvature there, draws reweighted by their true chi2; mirrored orbits tried"""
    M=[]
    for f in(lambda q:q,lambda q:q.__setitem__(9,np.pi-q[9]),lambda q:q.__setitem__(10,-q[10]),lambda q:q.__setitem__(slice(8,11),[q[8]+np.pi,np.pi-q[9],q[10]+np.pi])): x=grid(7000).copy();f(x);x[8]=(x[8]+np.pi)%(2*np.pi)-np.pi;x[10]=(x[10]+np.pi)%(2*np.pi)-np.pi;M.append(x)
    with Pool(4) as p:
        R=p.map(_free,[(x,'LVS',False,25) for x in M],chunksize=1)
        for n,r in zip(('as found','tilt mirrored','node mirrored','both turned round'),R): print(f'{n:18s} chi2 {r[0]:.1f}  '+say(r[1]),flush=True)
        c,q,J=min(R,key=lambda r:r[0]);q=np.array(q);SCL=np.array(T.SC);J=np.array(J)*SCL;C=np.linalg.inv(J.T@J+np.diag([1e-4]*17));L=np.linalg.cholesky(C)*SCL[:,None];g=np.random.default_rng(1);nu=6
        def draw(q,L,n): z=g.normal(size=(n,17));f=np.sqrt(nu/g.chisquare(nu,n));y=q+(z*f[:,None])@L.T;ok=((y>T.LO)&(y<T.HI)).all(1);u=((z*f[:,None])**2).sum(1)[ok];return y[ok],u
        for it,n in enumerate((900,900,1600)):       # Student-t draws, weighted by true chi2; centre and spread learnt twice
            Q,u=draw(q,L,n);X=np.array(p.map(_c,Q.tolist(),chunksize=10));lw=-.5*X+.5*(nu+17)*np.log1p(u/nu);w=np.exp(lw-lw.max());w/=w.sum();print('effective draws %.0f of %d'%(1/(w**2).sum(),n),flush=True)
            if it<2: m=w@Q;D=(Q-m)/SCL;V=(D*w[:,None]).T@D;k=1/(w**2).sum();f=k/(k+60);q0=q;q=f*m+(1-f)*q;L=np.linalg.cholesky(f*V+(1-f)*(L/SCL[:,None])@(L/SCL[:,None]).T)*SCL[:,None]
        q=np.array(min(R,key=lambda r:r[0])[1]);i=g.choice(len(Q),400,p=w);json.dump(dict(best=q.tolist(),chi2=c,draws=Q[np.unique(i)].tolist(),weights=np.bincount(i,minlength=len(Q))[np.unique(i)].tolist()),open(H+'joint.json','w'))
def do_hold():
    """fits blind to 2024, then asked for its three eclipses"""
    from scipy.optimize import minimize_scalar;from scipy.interpolate import CubicSpline
    with Pool(4) as p: R=p.map(_free,[(grid(P),l,True,25) for l in('LVS','LS') for P in(7000,7500)],chunksize=1)
    for l,(c,q,_) in zip(('light, velocities, sky',)*2+('light, sky',)*2,R):
        r,m=T.light(T.conv(np.array(q)),True,True);o=[]
        for (k,s,n,c0,t,y),(yy,_) in zip(T.DAT,m):
            if s<70: continue
            f=CubicSpline(t,yy)
            def g(d): M=f(np.clip(t-d,t[0],t[-1]));X=np.c_[M,M*(t-c0)];a=np.linalg.lstsq(X,y,rcond=None)[0];return ((y-X@a)**2).sum()
            o.append(f"s{s} {'primary' if k==0 else 'secondary'} {minimize_scalar(g,bounds=(-.03,.03),method='bounded').x*1440:+.1f}")
        print(f'{l}, 2024 unseen: chi2 {c:.1f}, P2 {np.exp(q[5]):.0f} d, m3 {q[11]:.2f}; 2024 eclipses against its forecast, minutes: '+', '.join(o),flush=True)
def draws(n=None):
    d=json.load(open(H+'joint.json'));Q=np.repeat(np.array(d['draws']),d['weights'],0);return Q if n is None else Q[np.random.default_rng(3).permutation(len(Q))[:n]]
def _tell(q):
    q=np.array(q);th=T.conv(q);s=T.sim(th[:12]);o={};m=T.M1+T.M2
    v=[];n=np.radians(NODE);S=[]
    for y in(2022.7,2027.,2030.,2033.,2036.,2039.):
        s.integrate(yr(y));a,b,c=s.particles;x=c.x-(T.M1*a.x+T.M2*b.x)/m;z=c.y-(T.M1*a.y+T.M2*b.y)/m;S+= [np.hypot(x,z)*1000/DIST,np.degrees(n+np.arctan2(z,x))%360]
    s=T.sim(th[:12]);e=T.eclipses(q,4600,4660);a2=(m+q[11])**(1/3)*(th[5]/365.25)**(2/3)
    return v,S,[x[0] for x in e],[x[1] for x in e],[th[5],th[6] if th[6]>4500 else th[6]+th[5],th[7],th[11],lean(q),a2,np.degrees(q[4])]
def do_tell():
    from astropy.time import Time;q=draws(200);P=Pool(4);R=P.map(_tell,q.tolist(),chunksize=5);pm=lambda a,f='%.2f':(f+' +- '+f)%(np.mean(a),np.std(a))
    A=np.array([r[4] for r in R]);print('wide orbit '+pm(A[:,0],'%.0f'),'d; next closest pass',Time(A[:,1].mean()+2457000,format='jd').iso[:10],'+- %.0f d'%A[:,1].std(),'; e2',pm(A[:,2]),'; third star',pm(A[:,3]),'Msun; lean',pm(A[:,4],'%.1f'),'deg; long axis',pm(A[:,5],'%.1f'),'au')
    s=[]
    for r in q:
        S=T.sim(T.conv(r)[:12]);w=[]
        for y in(2023.4,2020.0,2016.4,2008.2,2003.6):
            S.integrate(yr(y));a,b=S.particles[:2];w.append((T.M1*a.vz+T.M2*b.vz)/(T.M1+T.M2)*1731.46)
        s.append(w)
    s=np.array(s);print('foretold less 2016.4: 2003.6',pm(s[:,4]-s[:,2]),' 2008.2',pm(s[:,3]-s[:,2]),' 2023.4',pm(s[:,0]-s[:,2]));print('published less Bischoff et al. 2017 (2016.4, -13.50 +- 0.12): Kallinger et al. 2004 (2003) -0.67 +- 0.25, Behr et al. 2009 (2007-08) -2.09 +- 0.33, Bertrand et al. 2025 (2023) -2.08 +- 0.13; zero points of the spectrographs not matched')
    D=np.array([r[1] for r in R])
    for j,y in enumerate((2022.7,2027.,2030.,2033.,2036.,2039.)): print(y,'third star at',pm(D[:,2*j],'%.0f'),'mas, position angle',pm(np.degrees(np.unwrap(np.radians(D[:,2*j+1]))),'%.0f'))
    E=np.array([r[2] for r in R])
    for j in range(E.shape[1]): print(R[0][3][j],Time(E[:,j].mean()+2457000,format='jd').iso[:16],'UTC (barycentre) +- %.1f min'%(E[:,j].std()*1440))
def _past(q):
    q=np.array(q);th=T.conv(q);R=(th[12]+th[13])*T.RS;o=[]
    for sg in(-1,1):
        s=T.sim(th[:12])
        for y in (range(2000,-3050,-25) if sg<0 else range(2025,4001,25)):
            s.integrate(yr(float(y)));b=s.particles[1].orbit(primary=s.particles[0]);w=b.omega-np.pi;c=abs(np.cos(b.inc))*b.a*(1-b.e**2);o.append((y,np.degrees(b.inc),c/(1+b.e*np.sin(w))/R,c/(1-b.e*np.sin(w))/R,b.e,np.degrees(w)%360))
    return sorted(o)
def do_past():
    """does the pair eclipse, century by century, 3000 BC to 4000 AD (astronomical years)"""
    with Pool(4) as p: R=np.array(p.map(_past,draws(32).tolist(),chunksize=1))
    np.savez_compressed(H+'past.npz',R=R.astype('f4'))
    for j in range(0,R.shape[1],4): r=R[:,j];print('%6d  tilt %5.1f (%.1f..%.1f)  e %.2f  deep eclipse in %3.0f%%, shallow in %3.0f%% of the solutions'%(r[0,0],np.median(r[:,1]),r[:,1].min(),r[:,1].max(),np.median(r[:,4]),100*(r[:,2]<1).mean(),100*(r[:,3]<1).mean()))
if __name__=='__main__': globals()['do_'+sys.argv[1]](*sys.argv[2:])
