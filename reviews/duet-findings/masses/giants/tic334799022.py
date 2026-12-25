"""TIC 334799022 (Gaia DR3 1427542233205183488, G 10.66): a giant bent by its companion's tide in 32 TESS sectors, weighed from the shape of that light, Gaia DR4's 30 epoch velocities (house pull, reviews/2026-12-25-fable51-rv-batch2) and Gaia's brightness.
Steps: `light` (network: QLP light in 2-h bins, harmonics of the orbit), then the default: the velocity orbit; a table of the Roche star's harmonics (roche_tide.py); draws of mass ratio, inclination (isotropic), gravity and limb darkening held to the tide's second and third harmonics and to the photometric radius; the orbit in the Galaxy.
Run from the repository root:  python3 reviews/duet-findings/masses/giants/tic334799022.py [light]   (Astropy for the light, SciPy, galpy)"""
import os;os.environ['OMP_NUM_THREADS']=os.environ['OPENBLAS_NUM_THREADS']='1'
import sys,csv,json,warnings,numpy as np;warnings.filterwarnings('ignore')
from scipy.optimize import least_squares,brentq
H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[H,os.path.join(H,'..','..','long-orbits')];import roche_tide as R
J=os.path.join(H,'tic334799022.json');TIC=334799022
q=[z for z in csv.DictReader(open(os.path.join(H,'..','..','..','2026-12-25-fable51-rv-batch2','TIC334799022.csv'))) if z['rv_validity_flag']=='true' and z['radial_velocity']]
T,V,E=np.array(sorted((float(z['obs_time_rv'])-1802.5,float(z['radial_velocity']),float(z['radial_velocity_error'])) for z in q)).T
def kep(T,P,Tp,h,k):
    e=min(.9,np.hypot(h,k));w=np.arctan2(k,h);M=2*np.pi*(T-Tp)/P;x=M+0
    for _ in range(40): x=x-(x-e*np.sin(x)-M)/(1-e*np.cos(x))
    f=2*np.arctan2(np.sqrt(1+e)*np.sin(x/2),np.sqrt(1-e)*np.cos(x/2));return np.cos(f+w)+e*np.cos(w)
def orbit():
    s=np.hypot(E,.5);r=min((least_squares(lambda p:(V-p[0]-p[1]*kep(T,*p[2:]))/s,[-131,40,26.44,900+d,.02,.02],x_scale=[1,1,.001,.3,.02,.02]) for d in np.linspace(0,26,8)),key=lambda r:r.cost);return r.x,np.sqrt(np.diag(np.linalg.inv(r.jac.T@r.jac))),2*r.cost
def conj(P,Tp,h,k):
    """Companion in front of the giant."""
    e=np.hypot(h,k);nu=np.pi/2-np.arctan2(k,h);x=2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2));return Tp+P*(x-e*np.sin(x))/2/np.pi
def light(p):
    import qlp
    L=qlp.allsec(TIC);t_,f_,s_=[],[],[]
    for s,(t,f) in sorted(L.items()):
        u,i=np.unique(np.floor(t*12).astype(int),return_inverse=True);n=np.bincount(i);t=np.bincount(i,t)/n;f=np.bincount(i,f/np.median(f))/n;g=np.diff(t)>.4;ed=np.r_[t[0],t[1:][g],t[:-1][g],t[-1]];k=np.min(np.abs(t[:,None]-ed[None]),1)>.25;t_+=list(t[k]);f_+=list(f[k]);s_+=[s]*k.sum()
    t,f,s=map(np.array,(t_,f_,s_));T0=conj(*p[2:])
    def fit(P,poly,use=slice(None)):
        t1,f1,s1=t[use],f[use],s[use];ph=2*np.pi*(t1-T0)/P;C=[g(k*ph) for k in range(1,6) for g in(np.cos,np.sin)]
        for a in np.unique(s1): m=s1==a;x=np.where(m,(t1-t1[m].mean())/13,0.);C+=[np.where(m,x**j,0.) for j in range(poly+1)]
        M=np.array(C).T;w=np.ones(len(t1))
        for _ in range(8): W=M*w[:,None];c=np.linalg.solve(W.T@W+1e-12*np.eye(M.shape[1]),W.T@(f1*w));r=f1-M@c;sd=1.4826*np.median(np.abs(r));w=np.sqrt(1/(1+(r/3/sd)**2))
        return c[:10],sd,t1,r
    G=np.arange(26.40,26.481,.002);D=[fit(P,1)[1] for P in G];P=G[int(np.argmin(D))];A=[fit(P,k) for k in(0,1,2)];Y=np.array([fit(P,1,np.isin(s,z))[0] for z in np.array_split(np.unique(s),8)]);err=Y.std(0,ddof=1)/8**.5+np.std([a[0] for a in A],0)
    print('%d sectors, %d points; period from the light %.3f d; companion in front at BTJD %.2f (Gaia); scatter %.1f ppt'%(len(L),len(t),P,T0,1e3*A[1][1]))
    for k in range(5): print('  harmonic %d: cos %+.1f +- %.1f, sin %+.1f +- %.1f ppt'%(k+1,1e3*A[1][0][2*k],1e3*err[2*k],1e3*A[1][0][2*k+1],1e3*err[2*k+1]))
    ph=((A[1][2]-T0)/P+.5)%1-.5;print('  light left over within 0.03 of the two conjunctions: %+.1f and %+.1f ppt'%(1e3*np.median(A[1][3][np.abs(ph)<.03]),1e3*np.median(A[1][3][np.abs(np.abs(ph)-.5)<.03])))
    json.dump(dict(P=float(P),amp=[float(v) for v in A[1][0]],err=[float(v) for v in err]),open(J,'w'))
if __name__=='__main__':
    p,e,c=orbit();f=1.0361e-7*p[1]**3*p[2]*(1-p[4]**2-p[5]**2)**1.5;print('velocities: %d, gamma %.1f +- %.1f, K1 %.2f +- %.2f km/s, P %.4f +- %.4f d, e %.3f +- %.3f, chi2 %.0f for %d; mass function %.4f Msun'%(len(T),p[0],e[0],p[1],e[1],p[2],e[2],np.hypot(*p[4:]),e[4],c,len(T)-6,f))
    if 'light' in sys.argv: light(p)
    d=json.load(open(J));a3=-d['amp'][4];s2,s3=max(d['err'][2],.0010),max(d['err'][4],.0003);a2=np.hypot(d['amp'][2],d['amp'][3]);P=p[2]
    Q=np.array([.5,.7,1.,1.4,2.,2.8,4.,6.]);I=np.array([35.,45,55,65,75,90]);Y=np.array([.15,.5]);U=np.array([.25,.55]);X=np.array([.55,.62,.69,.76,.83,.89,.94,.98])
    from multiprocessing import Pool
    from scipy.interpolate import RegularGridInterpolator as G
    J0=[(q_,x,i,u,y) for q_ in Q for x in X for i in I for u in U for y in Y]
    with Pool(4) as z: Z=np.array(z.starmap(R.amp,[(q_,x*R.lobe(q_),i,u,.2,y) for q_,x,i,u,y in J0],chunksize=24))
    Z=Z.reshape(len(Q),len(X),len(I),len(U),len(Y),3);g=[G((np.log(Q),X,np.cos(np.radians(I))[::-1],U,Y),Z[:,:,::-1,:,:,k]) for k in(1,2)]
    n=1500000;r=np.random.default_rng(2);lq=r.uniform(np.log(.5),np.log(6),n);x=r.uniform(.55,.98,n);ci=r.uniform(0,np.cos(np.radians(35)),n);u=r.uniform(.25,.55,n);y=r.uniform(.15,.5,n);S=np.c_[lq,x,ci,u,y];q_=np.exp(lq);si=np.sqrt(1-ci**2);fm=r.normal(f,3*f*e[1]/p[1],n)
    M1=fm*(1+q_)**2/(q_*si)**3;a=(M1*(1+q_)*(P/365.25)**2)**(1/3)*215.03;R1=x*np.vectorize(R.lobe)(q_)*a
    # radius: G 10.657, BP-RP 0.772, dust 0.01-0.03 in E(B-V), parallax 0.543 +- 0.012 with Gaia's zero point near -0.03 mas
    plx=r.normal(.558,.02,n);eb=r.uniform(.0,.04,n);MG=10.657+5*np.log10(plx/100)-2.6*eb;Te=r.normal(5950,150,n);L=10**(.4*(4.74-MG+.05));Rp=np.sqrt(L)*(5772/Te)**2
    c2,c3=g[0](S),g[1](S);w=np.exp(-.5*(((-c2-a2)/s2)**2+((-c3-a3)/s3)**2+((R1-Rp)/(.02*Rp))**2));print('tide %.1f +- %.1f and %.1f +- %.1f ppt; %d effective draws'%(1e3*a2,1e3*s2,1e3*a3,1e3*s3,w.sum()**2/(w*w).sum()))
    def pct(v): j=np.argsort(v);c=np.cumsum(w[j]);return np.interp([.5,.16,.84,.025,.975],c/c[-1],v[j])
    i=np.degrees(np.arccos(ci));tr=(R1+.01)/a>ci
    for l,v in(('giant (Msun)',M1),('companion (Msun)',q_*M1),('mass ratio M2/M1',q_),('radius (Rsun)',R1),('share of Roche lobe',x),('inclination',i),('luminosity (Lsun)',L),('log g',4.438+np.log10(M1/R1**2))): print('  %-20s %.2f (%.2f to %.2f; 95%% %.2f to %.2f)'%(l,*pct(v)))
    print('  share of draws where the companion crosses the giant: %.2f; giant under 0.45 Msun, below any single star that has got this far: %.3f; companion under 0.75, 1.1 Msun: %.2f, %.2f'%((w*tr).sum()/w.sum(),w[M1<.45].sum()/w.sum(),w[q_*M1<.75].sum()/w.sum(),w[q_*M1<1.1].sum()/w.sum()))
    from galpy.orbit import Orbit;from galpy.potential import MWPotential2014 as MW;import astropy.units as un
    for D in(1/.558,1/.52,1/.60):
        O=Orbit([253.3627397680048,56.47980012063814,D,-9.831,4.193,p[0]],radec=True,ro=8.2,vo=233.,zo=.0208,solarmotion='schoenrich');O.integrate(np.linspace(0,8,8001)*un.Gyr,MW);print('in the Galaxy, at %.2f kpc: %.0f km/s around it (the Sun 245), e %.2f, from %.1f to %.1f kpc, up to %.1f kpc from the plane'%(D,O.vT(use_physical=True),O.e(),O.rperi(),O.rap(),O.zmax()))
