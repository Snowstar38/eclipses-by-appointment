"""Light of a tidally distorted, corotating star on a circular orbit: a Roche equipotential surface of a given volume radius r = R1/a and mass ratio q = M2/M1, gravity darkening I ~ g^y and quadratic limb darkening, summed over the visible disc.
amp(q,r,i,u1,u2,y) gives the cosine amplitudes at 1, 2 and 3 cycles an orbit in units of the star's own mean light, phase 0 with the companion in front.  Run as a script it checks the small-r limit against Morris (1985)."""
import numpy as np
NT,NP=60,120
_ct=(np.arange(NT)+.5)/NT*2-1;_ph=(np.arange(NP)+.5)/NP*2*np.pi;_C,_P=np.meshgrid(_ct,_ph,indexing='ij');_S=np.sqrt(1-_C**2)
L,M_,N=_S*np.cos(_P),_S*np.sin(_P),_C   # x to the companion, z along the spin
def pot(r,q): return 1/r+q*(1/np.sqrt(1-2*r*L+r*r)-r*L)+.5*(1+q)*r*r*(1-N*N)
def surface(q,R):
    """Radius along each direction of the equipotential whose volume radius is R (None past the inner Lagrange point)."""
    from scipy.optimize import brentq
    x=np.linspace(.01,.99,2000);W=1/x+q*(1/(1-x)-x)+.5*(1+q)*x*x;xl=x[W.argmin()];Wl=W.min()
    def solve(W0):
        r=np.full(L.shape,1/W0)
        for _ in range(60):
            d=np.sqrt(1-2*r*L+r*r);f=1/r+q*(1/d-r*L)+.5*(1+q)*r*r*_S**2-W0;g=-1/r**2+q*(-(r-L)/d**3-L)+(1+q)*r*_S**2;s=np.clip(f/g,-.05*r,.05*r);r=np.minimum(r-s,xl)
            if np.abs(s).max()<1e-10: break
        return r
    vol=lambda W0:np.mean(solve(W0)**3)**(1/3)
    if vol(Wl*1.0005)<R: return None
    return solve(brentq(lambda W0:vol(W0)-R,Wl*1.0005,2/R+5+3*q,xtol=1e-9))
def lobe(q):
    p=(1/q)**(1/3);return .49*p*p/(.6*p*p+np.log(1+p))
def light(q,R,inc=90.,u1=.45,u2=.15,y=.3,ph=np.linspace(0,.5,13)):
    r=surface(q,R)
    if r is None: return None
    x,yy,z=r*L,r*M_,r*N;d3=((1-x)**2+yy**2+z**2)**1.5
    gx=-x/r**3+q*((1-x)/d3-1)+(1+q)*x;gy=-yy/r**3-q*yy/d3+(1+q)*yy;gz=-z/r**3-q*z/d3;g=np.sqrt(gx**2+gy**2+gz**2);n=-np.array([gx,gy,gz])/g
    dA=r*r/np.clip(n[0]*L+n[1]*M_+n[2]*N,.05,1);I=(g/np.mean(g))**y;s=np.sin(np.radians(inc));c=np.cos(np.radians(inc));F=[]
    for p in ph:   # observer direction in the corotating frame, companion in front at 0
        a=2*np.pi*p;mu=np.clip(n[0]*s*np.cos(a)+n[1]*s*np.sin(a)+n[2]*c,0,1);F.append(np.sum(dA*I*mu*(1-u1*(1-mu)-u2*(1-mu)**2)))
    return np.array(F)
def amp(q,R,inc=90.,u1=.45,u2=.15,y=.3):
    ph=np.linspace(0,.5,13);F=light(q,R,inc,u1,u2,y,ph)
    if F is None: return None
    w=np.ones(13);w[[0,-1]]=.5;w/=w.sum();m=np.sum(w*F);return np.array([2*np.sum(w*F*np.cos(2*np.pi*k*ph))/m for k in(1,2,3)])
if __name__=='__main__':
    u,y=.55,.3;al=.15*(15+u)*(1+y)/(3-u)
    print('Morris coefficient %.3f'%al)
    for q in(.3,1.,3.):
        for R in(.05,.1,.15,.2,.25,.3,.35):
            a=amp(q,R,90.,u,0.,y)
            if a is not None: print('q %.1f r %.2f fill %.2f: cos1 %+.2f cos2 %+.2f cos3 %+.2f ppt; cos2 over Morris %.3f'%(q,R,R/lobe(q),*(1e3*a),-a[1]/(al*q*R**3)))
