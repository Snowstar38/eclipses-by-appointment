"""Can a bright twin hide in Gaia DR4's epoch velocities?  R935, R1150, R2709 and R3872: DR4's astrometric orbit fits either a dark third body or a near-twin of star 1 whose light nearly cancels the motion.
A near-twin's lines lie under star 1's and move the other way, so the outer swing it leaves can be small.  Here one velocity is the peak of both stars' lines (Gaussians 20 km/s wide, Gaia's resolution; 30 as a check), with the outer orbit held at DR4's elements on either branch of omega; for each third mass the light share is the one DR4's photocentre asks for.
Free: the pair's orbit (circular, eclipse period) and the systemic velocity.  Prints -2 ln L (Student t, 4 degrees of freedom).
Run from the repository root:  python3 reviews/duet-findings/triples/substellar/blend_velocities.py   (offline; needs SciPy, pandas)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,csv,numpy as np
from multiprocessing import Pool
from scipy.optimize import least_squares
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);import clock_nbody as N;S=N.S
F=os.path.join(H,'..','..','..','2026-12-25-fable51-run42-rv')
def gaia(r): return np.array(sorted((float(q['obs_time_rv'])-1802.5,float(q['radial_velocity']),float(q['radial_velocity_error'])) for q in csv.DictReader(open(os.path.join(F,r+'.csv'))) if q['rv_validity_flag']=='true' and q['radial_velocity'])).T
def kepler(T,P,e,w,Tp):
    M=2*np.pi*(T-Tp)/P;E=M+e*np.sin(M)
    for _ in range(60): E=E-(E-e*np.sin(E)-M)/(1-e*np.cos(E))
    nu=2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2));return np.cos(nu+w)+e*np.cos(w)
def peak(v1,v3,f,s):
    u=v1.copy() if f<.5 else v3.copy()
    for _ in range(40): a,b=(1-f)*np.exp(-(u-v1)**2/2/s/s),f*np.exp(-(u-v3)**2/2/s/s);u=(a*v1+b*v3)/(a+b)
    return u
def run(r,M12,Pin,K0,s=20.,add=1.5,masses=()):
    x=S.c.loc[r];x=x.iloc[0] if getattr(x,'ndim',1)>1 else x;T,V,E=gaia(r);W0=lambda br:kepler(T,x.period,x.eccentricity,np.radians(x.arg_periastron+br),936.875+x.t_periastron);O=[]
    for m in masses:
        Mt=M12+m;a=(Mt*(x.period/365.25)**2)**(1/3);a0=x.semi_major_axis/x.parallax;K12=29.7847*a*m/Mt*np.sin(np.radians(x.inclination))/(x.period/365.25)/np.sqrt(1-x.eccentricity**2)
        for side in(0,1):                                 # photocentre on star 1's side, or on the third star's
            f=m/Mt-a0/a if side==0 else m/Mt+a0/a
            if not -.02<=f<=.6: continue
            f=max(f,0.)
            for br in(0,180):
                W=W0(br)*K12;ph=2*np.pi*T/Pin;e=np.hypot(E,add);mod=lambda q:peak(q[0]+q[1]*np.cos(ph)+q[2]*np.sin(ph)+W,q[0]-W*M12/m,f,s);z=lambda q:(lambda t:np.sign(t)*np.sqrt(5*np.log1p(t*t/4)))((V-mod(q))/e)
                b=min((least_squares(z,[np.median(V),K0*np.cos(p),K0*np.sin(p)],x_scale=[1,3,3]) for p in np.arange(0,6.3,1.57)),key=lambda b:b.cost);O.append((2*b.cost,m,f,br,K12,np.hypot(*b.x[1:]),1.4826*np.median(np.abs(V-mod(b.x)))))
    return O
ROWS={'R935':(1.40,2.391194,53.,(.052,.1,.2,.4,.6,.8,.9,1.,1.1),6.),'R1150':(.92,5.431204,30.,(.17,.25,.35,.45,.55,.65,.75,.9),2.),'R2709':(1.17,7.53977,12.6,(.038,.1,.3,.5,.76,.9),3.),'R3872':(1.78,20.8645,32.,(.084,.2,.5,.8,1.07,1.2),4.)}   # pair's mass, period, K1, third masses, km/s added to Gaia's errors (makes the best case's scatter ordinary)
def job(a): r,s,m=a;M12,Pin,K0,_,add=ROWS[r];return a,run(r,M12,Pin,K0,s,add,(m,))
if __name__=='__main__':
    with Pool(4) as p: R=p.map(job,[(r,s,m) for r in ROWS for s in(20.,30.) for m in ROWS[r][3]],chunksize=1)
    for r in ROWS:
        for s in(20.,30.):
            O=[sorted(o) for a,o in R if a[:2]==(r,s) and o];b=min(o[0][0] for o in O);print('%s, lines %.0f km/s wide: third mass (light share): -2 ln L less the least, %.1f'%(r,s,b))
            for o,*_ in O: print('   %.3f (%.2f) %+.1f; pair pulled at %.1f km/s, star 1 round the pair at %.1f, scatter %.1f, omega +%d'%(o[1],o[2],o[0]-b,o[4],o[5],o[6],o[3]))
