"""R2502: Gaia DR4's epoch velocities of star 1 (r2502-dr4-epoch-rv.csv, 2014-2019) against switch_photodyn.py's solutions, which never saw them: one systemic velocity, then also a factor k on the third star's share of star 1's motion (1 = as the solution has it).
Run from the repository root:  python3 reviews/duet-findings/triples/r2502_velocities.py   (needs the light step's file)"""
import os,sys,json,numpy as np
from scipy.optimize import least_squares
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);import switch_photodyn as S
A=S.A;S.setup('R2502');d=np.loadtxt(os.path.join(H,'r2502-dr4-epoch-rv.csv'),delimiter=',',skiprows=1);T,V,E=d.T;KMS=1731.4568
def parts(x):
    """Star 1's velocity along the line of sight (away from us positive): about the pair's centre, and that centre's own."""
    q,v,m=A.state(x,False);n=int((A.T0R-T.min()+30)/S.HH);X,U=A.track(q,v,m,-S.HH,n);t=A.T0R-S.HH*np.arange(n+1);f=lambda a:np.interp(T,t[::-1],a[::-1]);c=(m[0]*U[:,0,2]+m[1]*U[:,1,2])/(m[0]+m[1]);return KMS*f(U[:,0,2]-c),KMS*f(c)
N=4.;rho=lambda z:(N+1)*np.log1p(z*z/N)   # Student t, 4 degrees of freedom: Gaia's errors are long-tailed
def best(fun,p):
    b=min((least_squares(lambda q:np.sqrt(rho((V-fun(q))/np.hypot(E,3.))),np.r_[p,0.]+s*np.r_[np.zeros(len(p)),1.]) for s in(-20,0,20)),key=lambda b:b.cost);return 2*b.cost,b.x
if __name__=='__main__':
    c0=best(lambda q:q[0]*np.ones(len(T)),[])[0];print('R2502: %d velocities; -2 ln L with a constant alone %.1f'%(len(T),c0))
    for c,x in json.load(open(f'{S.CDIR}/R2502-light.json')):
        a,b=parts(np.array(x));w=best(lambda q:a+b+q[0],[]);n=best(lambda q:a+q[0],[]);k=best(lambda q:a+q[0]*b+q[1],[1.]);g=np.linspace(-2,3,101);L=np.array([best(lambda q:a+z*b+q[0],[])[0] for z in g]);i=g[L<L.min()+1]
        print('  %.1f d, tilt %.0f, m3 %.2f, chi2 of the light %.0f: pair alone %.1f, with the third star %.1f, k %+.2f (%+.2f to %+.2f) %.1f; reflex %.0f km/s peak to peak'%(x[5],S.tilt(x),x[11],c,n[0],w[0],k[1][0],i.min(),i.max(),k[0],np.ptp(b)))
