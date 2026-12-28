"""Where theory puts steps in the spin of a star on a stretched orbit (Dewberry 2024, arXiv 2403.06979).  A star with a convective envelope carries slow waves steered by its own turning; the longest (m = 2) runs ahead of
the star at beta times its spin.  The tide's k-th beat meets it when orbit period / spin period = k/(2 + beta), and the spin can be held there.  beta depends on how the star's mass is layered; it is worked out here for slow turning, no layering
by buoyancy and no viscosity: omega A x = -2i C x over flows with div(rho v) = 0, rho v = curl curl(S Y r) + curl(T Y r), S and T polynomials times the density, degrees 2 to 8.
Checks: a uniform star (0.2319, -1.2319 exactly), polytropes 1 (0.557, -1.100) and 1.5 (0.69, -1.07 in the paper).
Run from the repository root:  python3 reviews/duet-findings/spots/inertial.py > reviews/duet-findings/spots/inertial-output.txt   (15 s)"""
import os;os.environ['OMP_NUM_THREADS']='2'
import numpy as np;from numpy.polynomial.legendre import leggauss;from numpy.polynomial.chebyshev import chebvander,chebder,chebval
from scipy.integrate import solve_ivp;from scipy.optimize import brentq;from scipy.special import lpmv;from math import factorial;from scipy.linalg import eigh
def profile(n=1.5,fc=0.,rc=0.):
    """density of an envelope P = K rho^(1+1/n) round a point core with a share fc of the mass, from rc (of the radius) to the surface; returns rho(r) on r in (rc,1)"""
    if fc==0:
        s=solve_ivp(lambda x,y:[y[1],-max(y[0],0)**n-2*y[1]/x],(1e-6,40),[1,0],events=[E(lambda x,y:y[0])],rtol=1e-10,atol=1e-12,dense_output=True);X=s.t_events[0][0];return lambda r:np.maximum(s.sol(np.maximum(r*X,1e-6))[0],1e-12)**n
    # theta' = -(m)/r^2, m' = q theta^n r^2, inward from the surface: theta(1)=0, m(1)=1, m(rc)=fc fixes q
    def go(q): return solve_ivp(lambda r,y:[-y[1]/r**2,q*max(y[0],0)**n*r**2],(1,rc),[0,1],rtol=1e-9,atol=1e-12,dense_output=True)
    q=np.exp(brentq(lambda l:go(np.exp(l)).y[1,-1]-fc,-8,12));s=go(q);return lambda r:np.maximum(s.sol(r)[0],1e-12)**n
def E(f): f.terminal=True;return f
def modes(rho,rc=0.,L=14,N=14,m=2,nr=160,nt=80,flex=True):
    x,w=leggauss(nr);u=.5*(x+1);r=rc+(1-rc)*(1-(1-u)**2);wr=w*.5*(1-rc)*2*(1-u);h=1e-5*(1-r+1e-6);R=rho(r);dR=(rho(r+h)-rho(r-h))/2/h
    c,wt=leggauss(nt);s=np.sqrt(1-c*c);wt=wt*2*np.pi;z=2*(r-rc)/(1-rc)-1;T=chebvander(z,N-1);dT=np.stack([chebval(z,chebder(np.eye(N)[k])) if k else 0*z for k in range(N)],1)*2/(1-rc)
    def Y(l):
        a=np.sqrt((2*l+1)/4/np.pi*factorial(l-m)/factorial(l+m));y=a*lpmv(m,l,c);d=(l*c*y-(np.sqrt((2*l+1)/(2*l-1)*(l*l-m*m))*a_(l-1) if l>m else 0))/s;return y,d
    a_=lambda l:np.sqrt((2*l+1)/4/np.pi*factorial(l-m)/factorial(l+m))*lpmv(m,l,c)
    F=[]   # each: radial parts and angular parts of rho v / sqrt(rho)
    for l in range(2,L+1):
        y,d=Y(l)
        g=r**(l+1) if rc==0 else r*0+1
        dg=(l+1)*r**l if rc==0 else r*0
        if l%2==0:
            e=(1-r)*(1 if rc==0 else (r-rc));de=-1+0*r if rc==0 else (1-r)-(r-rc)
            S=(R*e*g)[:,None]*T;dS=(dR*e*g+R*de*g+R*e*dg)[:,None]*T+(R*e*g)[:,None]*dT
            F.append((l*(l+1)*S/r[:,None]**2,dS/r[:,None],y,d,1j*m*y/s))
        else:
            S=(R*g)[:,None]*T;F.append((0*S,S/r[:,None],0*y,1j*m*y/s,-d))
    W=(wr*r*r/R)[:,None];K=len(F);A=np.zeros((K*N,K*N),complex);C=A.copy()
    for i,(ai,bi,ri,ti,pi) in enumerate(F):
        for j,(aj,bj,rj,tj,pj) in enumerate(F):
            J=lambda f:(f*wt).sum();q=slice(i*N,i*N+N),slice(j*N,j*N+N)
            aa,ab,ba,bb=ai.T@(W*aj),ai.T@(W*bj),bi.T@(W*aj),bi.T@(W*bj)
            A[q]=aa*J(ri*rj)+bb*J(ti.conj()*tj+pi.conj()*pj)
            C[q]=ab*J(ri*(-s*pj))+bb*J(ti.conj()*(-c*pj)+pi.conj()*c*tj)+ba*J(pi.conj()*s*rj)
    A=(A+A.conj().T)/2;B=-2j*C;B=(B+B.conj().T)/2;D=1/np.sqrt(np.diag(A).real);A=A*D[:,None]*D;B=B*D[:,None]*D
    e,V=np.linalg.eigh(A);k=e>1e-10*e.max();Q=V[:,k]/np.sqrt(e[k]);o,U=np.linalg.eigh(Q.conj().T@B@Q);X=Q@U
    # weight of each degree: how large-scale a mode is
    P=np.array([[abs(X[i*N:i*N+N,j].conj()@A[i*N:i*N+N,i*N:i*N+N]@X[i*N:i*N+N,j]) for i in range(K)] for j in range(len(o))]);return o,P/P.sum(1)[:,None],X
if __name__=='__main__':
    def pick(p,rc,L,N):
        o,P,_=modes(p,rc,L,N);d=(P*np.arange(2,L+1)).sum(1);a=np.flatnonzero((o>.1)&(o<1.2));b=np.flatnonzero((o<-.7)&(o>-1.4));return o[a[d[a].argmin()]],o[b[d[b].argmin()]]
    print('beta of the longest forward and backward waves (degrees to 6, then to 8), and the spin/orbit periods 2+beta over k = 3 4 5 6 9')
    for nm,a,rc in [('uniform',None,0),('polytrope 1',(1.,),0),('polytrope 1.5, a fully convective star',(1.5,),0)]+[(f'giant: point core of {f:.2f} of the mass, envelope from {r:.2f} R',(1.5,f,r),r) for f in(.15,.25,.35,.5) for r in(.05,.1)]:
        p=(lambda r:0*r+1.) if a is None else profile(*a);x,y=pick(p,rc,6,10),pick(p,rc,8,14 if rc else 10);print(f'{nm:62s}{x[0]:+.3f} {y[0]:+.3f}   {x[1]:+.3f} {y[1]:+.3f}   '+' '.join(f'{(2+y[0])/k:.3f}' for k in(3,4,5,6,9)))
