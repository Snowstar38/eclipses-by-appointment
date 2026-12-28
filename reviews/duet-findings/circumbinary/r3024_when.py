"""R3024: when the body that made the two dips crosses star 1 next, on each of the six orbits that join them.
A body of no mass moves in the field of both stars (4th-order symplectic steps of 0.1 d), in front of star 1 at both dips; its period is solved so that it arrives at the second one, and it is then followed through 2027.
Star 1 itself swings up to 3.6 million km across the line of sight, which moves a crossing by up to 1.3 d at 373 d.  The pair is run three ways (e 0.225 with periastron near the eclipse or opposite it, and round), the body's orbit round and at e 0.1 and 0.2 with eight periastron angles; orbits too fast for the 9.4-h dip (over 56 km/s) are dropped.
Run from the repository root:  python3 reviews/duet-findings/circumbinary/r3024_when.py   (offline, about two minutes on four cores)"""
import numpy as np
from multiprocessing import Pool
from astropy.time import Time
G=6.674e-11*1.989e30/1e9*86400**2;M1,M2=1.0375,.191;PB,T0=16.320837,2994.951679;C1,C2=2827.191,3570.906;H=.1;END=4756.  # km, d, Msun; END = 2027 December 26
PAIRS=((.225,np.radians(42.)),(.225,np.radians(222.)),(0.,0.))  # eccentricity, star 1's true anomaly at its eclipse
E2=np.array([0.]+[.1]*8+[.2]*8);A2=np.array([0.]+2*[k*np.pi/4 for k in range(8)])
w1=1/(2-2**(1/3));STEPS=(w1,1-2*w1,w1)
def pair(t,e,nu0):
    """Sky place (positive the way a body in front moves) and height of both stars; star 2 stands in front of star 1 at T0."""
    a=(G*(M1+M2)*(PB/2/np.pi)**2)**(1/3);E0=2*np.arctan2(np.sqrt(1-e)*np.sin(nu0/2),np.sqrt(1+e)*np.cos(nu0/2));M=E0-e*np.sin(E0)+2*np.pi*(t-T0)/PB;u=M
    for _ in range(12): u=u-(u-e*np.sin(u)-M)/(1-e*np.cos(u))
    th=2*np.arctan2(np.sqrt(1+e)*np.sin(u/2),np.sqrt(1-e)*np.cos(u/2))-nu0;r=a*(1-e*np.cos(u))/(M1+M2);X,Z=r*np.sin(th),r*np.cos(th);return (-M2*X,-M2*Z),(M1*X,M1*Z)
def pull(t,x,z,c):
    (a,b),(p,q)=pair(t,*c);r=((x-a)**2+(z-b)**2)**1.5;s=((x-p)**2+(z-q)**2)**1.5;return -G*(M1*(x-a)/r+M2*(x-p)/s),-G*(M1*(z-b)/r+M2*(z-q)/s)
def follow(P,c,end):
    """Crossings (time, speed in km/s) of every orbit after the first dip, and the speed at the first."""
    mu=G*(M1+M2);p=(mu*(P/2/np.pi)**2)**(1/3)*(1-E2**2);x0=pair(C1,*c)[0][0];nu=A2
    for _ in range(3): al=np.arcsin(x0*(1+E2*np.cos(nu))/p);nu=A2+al
    r=p/(1+E2*np.cos(nu));vr=np.sqrt(mu/p)*E2*np.sin(nu);vt=np.sqrt(mu/p)*(1+E2*np.cos(nu));x,z=r*np.sin(al),r*np.cos(al);vx,vz=vr*np.sin(al)+vt*np.cos(al),vr*np.cos(al)-vt*np.sin(al)
    t=C1;D=x-x0;out=[[] for _ in P];v0=(vx-(pair(t+.01,*c)[0][0]-pair(t-.01,*c)[0][0])/.02)/86400
    for _ in range(int((end-C1)/H)):
        for w in STEPS: h=w*H;x=x+vx*h/2;z=z+vz*h/2;t+=h/2;a,b=pull(t,x,z,c);vx=vx+a*h;vz=vz+b*h;x=x+vx*h/2;z=z+vz*h/2;t+=h/2
        N=x-pair(t,*c)[0][0]
        for j in np.nonzero((D<0)&(N>=0)&(z>0)&(t>C1+1))[0]: out[j].append((t-H*N[j]/(N[j]-D[j]),(N[j]-D[j])/H/86400))
        D=N
    return out,v0
def solve(a):
    n,c=a;P=np.full(len(E2),(C2-C1)/n);Q=m0=None
    for _ in range(6):
        o,v=follow(P,c,C2+12);m=np.array([min((x[0]-C2 for x in k),key=abs) if k else np.nan for k in o])
        if Q is None: s=np.full(len(P),float(n))
        else: d=P-Q;s=np.where(np.abs(d)>1e-9,(m-m0)/np.where(d==0,1,d),n);s=np.where(np.abs(s)>.1,s,n)
        Q,m0=P,m;P=P-np.nan_to_num(m)/s
    o,v=follow(Q,c,END);return n,c,[(E2[j],[k[0] for k in o[j] if k[0]>4397.]) for j in range(len(Q)) if abs(m0[j])<.02 and v[j]<56]
def day(t): u=Time(t+2457000,format='jd').datetime;return '%s %.1f'%(u.strftime('%b'),u.day+u.hour/24+u.minute/1440)
if __name__=='__main__':
    with Pool(4) as p: R=p.map(solve,[(n,c) for n in(8,6,5,4,3,2) for c in PAIRS],chunksize=1)
    print('crossings of 2027 (UT days) by period: on a round orbit, and the span over the body\'s e up to 0.2 and the three pairs')
    for n in(8,6,5,4,3,2):
        S=[(e,k) for m,_,z in R if m==n for e,k in z];r=[k for e,k in S if e==0];L=min(len(k) for k in r);out=[]
        for i in range(L):
            m=np.mean([k[i] for k in r]);g=[t for _,k in S for t in k if abs(t-m)<.25*(C2-C1)/n];out.append('%s (%s to %s)'%(day(m),day(min(g)),day(max(g))))
        print('  %.1f d, %d orbits: '%((C2-C1)/n,len(S))+'; '.join(out))
