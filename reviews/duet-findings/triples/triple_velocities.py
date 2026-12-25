"""Gaia DR4's epoch velocities (house pull, reviews/2026-12-25-fable51-rv-batch2) against the three-body solutions that were fitted to eclipses only: R563, R1341, R1337.
Each star's velocity is run back from the TESS years to Gaia's (2014-2020). R563: star 1's, with a free factor on the pair's orbit and one on the outer one (1 = as foretold).
R1341 and R1337, where a fourth star gives most of the light: a factor on the light-weighted sum of the pair's and the third star's velocities (1 = lines too blended to part, 0 = the fourth star's line alone).
Run from the repository root:  python3 reviews/duet-findings/triples/triple_velocities.py   (needs numba, SciPy)"""
import os,sys,json,csv,numpy as np
from scipy.interpolate import CubicSpline
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);import a73_photodyn as A
def gaia(r): return np.array(sorted((float(q['obs_time_rv'])-1802.5,float(q['radial_velocity']),float(q['radial_velocity_error'])) for q in csv.DictReader(open(os.path.join(H,'..','..','2026-12-25-fable51-rv-batch2',r+'.csv'))) if q['rv_validity_flag']=='true' and q['radial_velocity'])).T
def stars(x,tr,h,T,d=0.):
    """Stars 1-3 along the line of sight, km/s, and the pair's centre."""
    A.T0R=tr;q,v,m=A.state(np.array(x),False);n=int((tr-T.min()+60)/h);U=A.track(q,v,m,-h,n)[1][:,:,2];t=(tr-h*np.arange(n+1))[::-1];V=1731.4568*CubicSpline(t,U[::-1])(T+d).T;return V,(m[0]*V[0]+m[1]*V[1])/(m[0]+m[1])
def fit(B,V,E,j=1.5):
    """Least squares with Student t errors (4 degrees of freedom, 1.5 km/s added): factors, errors, -2 ln L."""
    e=np.hypot(E,j);M=np.array(B+[np.ones(len(V))]).T;w=1/e
    for _ in range(100): p=np.linalg.lstsq(M*w[:,None],V*w,rcond=None)[0];w=np.sqrt(5/(4+((V-M@p)/e)**2))/e
    r=(V-M@p)/e;return p,np.sqrt(np.diag(np.linalg.inv((M*w[:,None]).T@(M*w[:,None])))),(5*np.log1p(r*r/4)).sum()
def shuffled(B,V,E,n=2000):
    """How often velocities dealt out at random over the epochs do as well."""
    rng=np.random.default_rng(1);c=fit(B,V,E)[2];k=0
    for _ in range(n): j=rng.permutation(len(V));k+=fit(B,V[j],E[j])[2]<=c
    return k/n
if __name__=='__main__':
    T,V,E=gaia('R563');x=json.load(open(os.path.join(H,'r563-photodyn.json')));(a,b,c),o=stars(x,2863.,8.62/16,T);p=fit([a-o],V,E);q=fit([a-o,o],V,E);z=fit([],V-a,E)
    print('R563: %d velocities; -2 ln L of a constant %.1f, of the solution as foretold %.1f, pair alone %.1f; free factors: pair %.3f +- %.3f, outer %.2f +- %.2f (%.1f); outer motion foretold %.1f km/s peak to peak'%(len(T),fit([],V,E)[2],z[2],p[2],q[0][0],q[1][0],q[0][1],q[1][1],q[2],np.ptp(o)))
    for d in range(-40,41,10): (a2,_,_),o2=stars(x,2863.,8.62/16,T,d);print('   outer orbit moved %+d d: %.1f'%(d,fit([a-o,o2],V,E)[2]),end=';')
    print()
    for r,tr,h in(('R1341',2900.,.25),('R1337',2700.,.6)):
        T,V,E=gaia(r);x=json.load(open(os.path.join(H,f'switch-{r}.json')))['x'];(a,b,c),o=stars(x,tr,h,T);L=[1-x[17]-x[18],x[17]]
        # the photodynamical model's L3 lumps stars 3 and 4; star 3 as a dwarf of its mass
        l3=dict(R1341=.12,R1337=.012)[r];s=L[0]*a+L[1]*b+l3*c;n=fit([],V,E);u=fit([s],V,E);w=fit([L[0]*(a-o)+L[1]*(b-o)],V,E);y=fit([a-o],V,E)
        print('%s: %d velocities; light shares %.3f %.3f %.3f; -2 ln L of a constant %.1f, with the blend %.1f (factor %.2f +- %.2f, random epochs as good %.4f), pair only %.1f; star 1 alone: factor %.3f +- %.3f; the blend is foretold to move %.1f km/s peak to peak, its outer part %.1f'%(r,len(T),*L,l3,n[2],u[2],u[0][0],u[1][0],shuffled([s],V,E),w[2],y[0][0],y[1][0],np.ptp(s),np.ptp(L[0]*o+L[1]*o+l3*c)))
