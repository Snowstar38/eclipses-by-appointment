"""Beats as an orbit's clock.  Every wave of a vibrating star keeps one pitch, one strength and one phase through all TESS sectors, and all of them share the delay of the star's orbit.  Imported by run.py."""
import os;os.environ.setdefault('OMP_NUM_THREADS','2')
import numpy as np
from scipy.optimize import least_squares
def kepler(t,P,T,ec,es):
    """distance (in units of a) and angle from the sky's plane of a star that is farthest from us at date T; ec, es = e cos w, e sin w with its own w"""
    e=np.hypot(ec,es);w=np.arctan2(es,ec);nu=np.pi/2-w;E0=2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2));M=2*np.pi*(t-T)/P+E0-e*np.sin(E0);E=M+e*np.sin(M)
    for _ in range(40): E=E-(E-e*np.sin(E)-M)/(1-e*np.cos(E))
    return 1-e*np.cos(E),2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2))+w
def far(t,P,T,ec=0.,es=0.): r,th=kepler(t,P,T,ec,es);return r*np.sin(th)      # how far beyond the middle, per a sin i
class Clock:
    """D: {sector: (dates, fast light, exposure in days)}.  a: swing in light seconds (a sin i / c)"""
    def __init__(s,D,lo=5.,hi=45.):
        s.D=D;k=sorted(D);s.t,s.y=[np.concatenate([D[q][i] for q in k]).astype(float) for i in(0,1)];s.w=np.concatenate([np.full(len(D[q][0]),1/np.std(D[q][1])) for q in k]);s.dt=np.concatenate([np.full(len(D[q][0]),D[q][2]) for q in k]);s.F=np.zeros(0);s.t0=s.t.mean();s.lo,s.hi=lo,hi;s.a=0.;s.r=s.y*s.w
    def cols(s,z,F=None): F=s.F if F is None else F;u=(s.t-s.t0-z*s.a/86400)[:,None];p=2*np.pi*u*F;k=np.sinc(F[None]*s.dt[:,None])*s.w[:,None];return np.cos(p)*k,np.sin(p)*k,u
    def solve(s,z,it=2,hold=False):
        """improves pitches and (unless held) the swing on the delay shape z"""
        y=s.y*s.w
        for i in range(it+1):
            C,S,u=s.cols(z);n=len(s.F);M=np.c_[C,S];p=np.linalg.lstsq(M.T@M,M.T@y,rcond=1e-10)[0];r=y-M@p
            if i==it: break
            d=2*np.pi*(p[n:]*C-p[:n]*S);A=np.c_[M,d*u] if hold else np.c_[M,d*u,-(d@s.F)*z/86400];V=np.linalg.pinv(A.T@A);x=V@(A.T@r);s.F=s.F+np.clip(x[2*n:3*n],-1e-3,1e-3)
            if not hold: s.a+=np.clip(x[-1],-40,40);s.v=V[-1,-1]
        s.p,s.r=p,r;s.noise();return s
    def noise(s): m=8;R=np.add.reduceat(s.r,np.arange(0,len(s.r),m))[:-1];s.red=max(1,np.sqrt((R**2).mean()/m/s.r.var()));s.chi=s.r@s.r;s.unit=np.sqrt(s.chi/len(s.r))*s.red      # one sigma of noise, waves still in it counted
    err=property(lambda s:np.sqrt(abs(s.v))*s.unit)
    def grow(s,z,n,least=15,batch=6):
        """takes in the strongest waves left, up to n"""
        N,h=1<<21,1/288
        f=np.fft.rfftfreq(N,h);ok=(f>s.lo)&(f<s.hi)&(f<.49/s.dt.min());i=np.round((s.t-s.t.min())/h).astype(int)
        while len(s.F)<n:
            P=abs(np.fft.rfft(np.bincount(i,s.r,minlength=N)[:N]))**2/len(s.r)*2/s.r.var();k=ok.copy()
            for v in s.F: k&=abs(f-v)>1.2/np.ptp(s.t)
            j=np.where(k,P,0).argmax()
            if P[j]<least: break
            s.F=np.append(s.F,f[j]);s.solve(z,1,hold=True)
            if len(s.F)%batch==0: s.solve(z,2)
        return s.solve(z,3)
    def twin(s,D=None): b=Clock(D or s.D,s.lo,s.hi);b.F,b.a=s.F.copy(),s.a;b.t0=s.t0;return b
    def worse(s,z,a): b=s.twin();b.a=a;b.solve(z,4,hold=True);return (b.chi-s.chi)/s.unit**2      # by how much the fit is worse with the swing held at a
    def leave_out(s,shape): return [s.twin({k:v for k,v in s.D.items() if k!=q}).solve2(shape) for q in s.D]
    def solve2(s,shape): return s.solve(shape(s.t),3).a
def orbit(c,P,T,ec,es,free=('a','ec','es','T'),it=10):
    """the beats alone: swing, e cos w, e sin w, date and period.  returns values and errors in the order a, ec, es, T, P"""
    q=np.array([c.a,ec,es,T,P],float);on=[('a','ec','es','T','P').index(k) for k in free];st=np.array([0,1e-3,1e-3,1e-2,1e-3]);b=c.twin();Z=lambda q:far(b.t,q[4],q[3],q[1],q[2]);y=b.y*b.w;n=len(b.F)
    for i in range(it+1):
        z=Z(q);b.a=q[0];C,S,u=b.cols(z);M=np.c_[C,S];p=np.linalg.lstsq(M.T@M,M.T@y,rcond=1e-10)[0];r=y-M@p
        if i==it: break
        d=2*np.pi*(p[n:]*C-p[:n]*S);J=-(d@b.F)/86400;A=np.column_stack([M,d*u]+[J*z if k==0 else J*q[0]*(Z(q+st*(np.arange(5)==k))-z)/st[k] for k in on]);H=A.T@A;s=np.sqrt(np.diag(H));V=np.linalg.pinv(H/np.outer(s,s),rcond=1e-12)/np.outer(s,s);x=V@(A.T@r);b.F=b.F+np.clip(x[2*n:3*n],-1e-4,1e-4);dq=x[3*n:];g=[abs(v) for v,k in zip(dq,on) if k in(1,2)];q[on]+=dq*min(1,.15/max(g+[1e-9]))
        if np.hypot(q[1],q[2])>.93: q[1:3]*=.9/np.hypot(q[1],q[2])
    b.p,b.r=p,r;b.noise();e=np.zeros(5);e[on]=np.sqrt(abs(np.diag(V)[3*n:]))*b.unit;return q,e,b
# eclipses: two limb-darkened discs
_r=np.sqrt((np.arange(60)+.5)/60)
def hidden(z,k,u):
    """share of a limb-darkened disc of radius 1 behind a dark disc of radius k at distance z"""
    z=np.abs(z)[:,None];I=1-u*(1-np.sqrt(1-_r*_r));c=(_r*_r+z*z-k*k)/np.maximum(2*_r*z,1e-12);h=np.where(z+_r<=k,1.,np.where((z>=_r+k)|(z<=_r-k),0.,np.arccos(np.clip(c,-1,1))/np.pi));return (h*I).sum(1)/I.sum()
def eclipses(ev,P,T,start,free,uA=.5,uB=.35,sig=8e-4,prior=()):
    """star B is behind star A at T.  start: rA, rB (shares of a), cos i, light of B, e cos w, e sin w (B's own w), shift of T.  ev: (dates, light, waves of B, B vibrates and is hidden?)"""
    def res(q,full=False):
        p=np.array(start,float);p[free]=q;O=[];rA,rB,ci,L=p[:4]
        for x,f,m,v in ev:
            r,th=kepler(x,P,T+p[6],p[4],p[5]);s=np.sin(th);z=r*np.sqrt(np.maximum(0,1-s*s*(1-ci*ci)));hB=np.where(s>0,hidden(z/rB,rA/rB,uB),0);hA=np.where(s<=0,hidden(z/rA,rB/rA,uA),0);y=1-L*hB-(1-L)*hA;u=x-x.mean();d=(f-m*(1-hB*v))/y;A=np.c_[np.ones(len(x)),u,u*u];q_=np.linalg.lstsq(A,d,rcond=None)[0];O.append((x,(f-m*(1-hB*v))/(A@q_),y,(d-A@q_)*y))
        return O if full else np.r_[np.concatenate([o[3] for o in O])/sig,[(p[i]-v)/s for i,v,s in prior]]
    z=least_squares(res,np.array(start,float)[free],x_scale=np.array([.01,.01,.01,.02,.02,.05,.02])[free],loss='soft_l1');O=res(z.x,True);r=np.concatenate([o[3] for o in O]);p=np.array(start,float);p[free]=z.x;e=np.zeros(7);e[free]=np.sqrt(np.diag(np.linalg.pinv(z.jac.T@z.jac)))*max(1,1.48*np.median(abs(r))/sig);return p,e,1.48*np.median(abs(r)),O,z.cost
