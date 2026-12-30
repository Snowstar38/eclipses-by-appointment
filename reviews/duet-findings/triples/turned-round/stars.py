"""Eclipse light of close pairs on stretched, turning orbits: Fit is two stars whose orbit turns steadily; Tri is two stars with their tides and relativity and a third star on Gaia's wide orbit, all under gravity.  Used by run.py and census.py."""
import os,sys;D9=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[D9,D9+'../apsides']
from common import *
import math
from numba import njit
from scipy.optimize import least_squares
x_,w_=np.polynomial.legendre.leggauss(24);X_=.5*(x_+1);W_=.5*w_
@njit(cache=True)
def lost(d,k,u,X_,W_):
    """share of the light of a linearly darkened disc of radius 1 hidden by a disc of radius k at distance d; rings in mu"""
    if d>=1+k: return 0.
    s=0.;n=0.
    for i in range(len(X_)):
        m=X_[i];r=math.sqrt(1-m*m);I=(1-u*(1-m))*m*W_[i];n+=I
        if r+d<=k: s+=I
        elif r>=d+k or d>=r+k: continue
        else: s+=I*math.acos(min(1.,max(-1.,(r*r+d*d-k*k)/(2*r*d))))/math.pi
    return s/n
@njit(cache=True)
def curve(t,ex,P,T0,ec,es,wd,r1,r2,ci,f1,f2,u,X_,W_,de=0.,dci=0.):
    """light lost.  T0: first eclipse's conjunction at the reference date 0; wd: turning, rad a day; P: mean time between first eclipses (sidereal)"""
    e=math.sqrt(ec*ec+es*es);w0=math.atan2(es,ec);n=2*math.pi/P-wd;o=np.zeros(len(t));e00=e
    nu=math.pi/2-w0;E=2*math.atan2(math.sqrt(1-e)*math.sin(nu/2),math.sqrt(1+e)*math.cos(nu/2));M0=E-e*math.sin(E)
    for q in range(len(t)):
        s=0.;m=3 if ex[q]>.012 else 1
        for j in range(m):
            tt=t[q]+(j-(m-1)/2)*ex[q]/m-T0;e=e00+de*tt;c_=ci+dci*tt;si2=1-c_*c_;M=M0+n*tt;M-=2*math.pi*math.floor(M/2/math.pi+.5);E=M+e*math.sin(M)
            for _ in range(6): E-=(E-e*math.sin(E)-M)/(1-e*math.cos(E))
            r=1-e*math.cos(E);cn=(math.cos(E)-e)/r;sn=math.sqrt(1-e*e)*math.sin(E)/r;w=w0+wd*tt;S=sn*math.cos(w)+cn*math.sin(w);d=r*math.sqrt(max(0.,1-S*S*si2))
            s+=f1*lost(d/r1,r2/r1,u,X_,W_) if S>0 else f2*lost(d/r2,r1/r2,u,X_,W_)
        o[q]=s/m
    return o
def prep(t,R,g,P,hw,bn=15/1440,extra=None):
    """every eclipse's stretch of light, binned to bn"""
    O=[]
    for z in g.sort_values('btjd').itertuples():
        if z.sector not in R or z.depth<=0: continue
        a,f=R[z.sector];k=abs(a-z.btjd)<hw;a,f=a[k],f[k].astype(float)
        if len(a)<8: continue
        ex=float(np.median(np.diff(a)));b=np.floor(a/bn).astype(int)
        if ex<bn*.7:
            u,i=np.unique(b,return_inverse=True);c=np.bincount(i);a=np.bincount(i,a)/c;f=np.array([np.median(f[i==j]) for j in range(len(u))]);k=c>=.5*np.median(c);a,f=a[k],f[k];ex=bn
        d=a-z.btjd;h=z.dur if hasattr(z,'dur') else hw*.45
        if (d<-.75*hw).sum()<2 or (d>.75*hw).sum()<2 or (abs(d)<.3*hw).sum()<.6*hw/ex*.7: continue
        O.append((z.sector,int(z.second),z.btjd,a,f/np.median(f),ex))
    return O
class Fit:
    def __init__(s,O,Tr,deg=1,u=.25):
        s.O=O;s.Tr=Tr;s.u=u;s.S=sorted({o[0] for o in O});s.t=np.concatenate([o[3] for o in O])-Tr;s.ex=np.concatenate([np.full(len(o[3]),o[5]) for o in O]);s.i=np.cumsum([0]+[len(o[3]) for o in O]);s.sec=np.concatenate([np.full(len(o[3]),s.S.index(o[0])) for o in O]);s.y=np.concatenate([o[4] for o in O])
        s.Q=[]
        for o in O:
            v=np.vander((o[3]-o[2])*4,deg+1);q=np.linalg.qr(v)[0];s.Q.append(q)
        s.sg=np.full(len(s.t),1e-3)
    def model(s,p,dt=None,sc=None):
        n=len(s.S);P,T0,ec,es,wd,s_,lk,ci,f1,f2=p[:10];k=math.exp(lk);r1=s_/(1+k);dt=p[10:10+n];sc=np.exp(p[10+n:10+2*n]);return curve(s.t-dt[s.sec],s.ex,P,T0,ec,es,wd/365.25,r1,s_-r1,ci,f1,f2,s.u,X_,W_,s.de,s.dci)*sc[s.sec]
    def raw(s,p):
        z=s.y-1+s.model(p);o=np.empty(len(z))
        for q,a,b in zip(s.Q,s.i[:-1],s.i[1:]): o[a:b]=z[a:b]-q@(q.T@z[a:b])
        return o
    def res(s,p):
        n=len(s.S);dt=p[10:10+n];ls=p[10+n:10+2*n];lj=math.log(p[9]/p[8])-2*p[6]
        return np.r_[s.raw(p)/s.sg,dt/.05,(dt.mean())/1e-5,ls/s.dsc,ls.mean()/1e-4,(lj-s.jk[0]*p[6])/s.jk[1],max(0,p[8]+p[9]-.98)*100,(p[8]*p[9]<0)]
    de=0.;dci=0.;dsc=.1;jk=(1.2,.15)
    def fit(s,p,lo=None,hi=None,fix=(),n=60):
        free=np.array([i for i in range(len(p)) if i not in fix]);p=np.array(p,float);m=len(s.S)
        L=np.r_[p[0]-.01,p[1]-.2,-.7,-.7,-1.5,.02,-1.6,0,1e-4,1e-4,np.full(m,-.1),np.full(m,-1.)];U=np.r_[p[0]+.01,p[1]+.2,.7,.7,1.5,.8,1.6,.6,.98,.98,np.full(m,.1),np.full(m,1.)];xs=np.r_[1e-6,1e-3,1e-3,.01,.01,.01,.1,.01,.01,.01,np.full(m,1e-3),np.full(m,.03)]
        def f(v): q=p.copy();q[free]=v;return s.res(q)
        r=least_squares(f,np.clip(p[free],L[free]+1e-9,U[free]-1e-9),bounds=(L[free],U[free]),x_scale=xs[free],loss='soft_l1',f_scale=3,max_nfev=n);p[free]=r.x;s.J=r.jac;s.free=free;return 2*r.cost,p
    def noise(s,p):
        z=s.raw(p)
        for q in range(len(s.S)):
            k=s.sec==q;s.sg[k]=max(1.48*np.median(abs(z[k])),3e-5)*1.1

# three stars
import a73_photodyn as A
G=A.G
@njit(cache=True)
def track(x0,v0,m,h,n,B):
    """B: extra pull of the pair, au^5 (acceleration G M B / r^7 along the line)"""
    Y=A_Y8;N=len(Y);X=np.zeros((n+1,3,3));V=np.zeros((n+1,3,3));x=x0.copy();v=v0.copy();X[0]=x;V[0]=v;a=np.zeros((3,3))
    for k in range(n):
        x+=.5*Y[0]*h*v
        for i in range(N):
            A_acc(x,m,a);d=x[1]-x[0];r2=(d*d).sum();q=A_G*B/(r2**4)
            for c in range(3): a[0,c]+=q*m[1]*d[c];a[1,c]-=q*m[0]*d[c]
            v+=Y[i]*h*a;x+=(.5*(Y[i]+Y[i+1]) if i<N-1 else .5*Y[i])*h*v
        X[k+1]=x;V[k+1]=v
    return X,V
A_Y8=A.Y8;A_acc=A.acc;A_G=A.G
@njit(cache=True)
def lightcurve(t,ex,X,V,t0,h,r1,r2,f1,f2,u,X_,W_):
    o=np.zeros(len(t));p=np.zeros((2,3));CD=173.144633
    for q in range(len(t)):
        s=0.;m=3 if ex[q]>.012 else 1
        for j in range(m):
            tt=t[q]+(j-(m-1)/2)*ex[q]/m
            for b in range(2):
                te=tt
                for it in range(3):
                    y=(te-t0)/h;k=int(y)
                    if k<0: k=0
                    if k>len(X)-2: k=len(X)-2
                    w=y-k;a0=1-3*w*w+2*w**3;d0=w-2*w*w+w**3;e0=w**3-w*w;f0=3*w*w-2*w**3
                    for c in range(3): p[b,c]=a0*X[k,b,c]+d0*h*V[k,b,c]+f0*X[k+1,b,c]+e0*h*V[k+1,b,c]
                    te=tt-p[b,2]/CD
            d=math.hypot(p[0,0]-p[1,0],p[0,1]-p[1,1]);
            if d<r1+r2: s+=f1*lost(d/r1,r2/r1,u,X_,W_) if p[1,2]<p[0,2] else f2*lost(d/r2,r1/r2,u,X_,W_)
        o[q]=s/m
    return o
# wide orbit, Gaia DR4 (row of star 3: its velocity orbit's periastron)
_o=wide()
def w_of(t):
    z=_o.loc[t];return dict(P=(z.period,z.period_error),Tp=(z.t_periastron_btjd,z.t_periastron_error),e=(z.eccentricity,z.eccentricity_error),w=(z.arg_periastron,z.arg_periastron_error),i=(z.inclination,z.inclination_error))
class Tri(Fit):
    """p: P1 T1 ec es i1 dO | s lk f1 f2 | turn(tide+GR, deg/yr) q=m3/M12 | P3 Tp e3 w3 i3 (sigmas) | lnM12 | dt, scales"""
    NP=18
    def __init__(s,O,t,M12,q,tide,dts=2/1440,fwd=0,T0=None,flip=0,**k):
        super().__init__(O,0.,**k);s.w=w_of(t);s.M12,s.q0,s.tide=M12,q,tide;s.tm,s.tM=s.t.min()-6,s.t.max()+6+fwd;s.T0=T0 or (s.tm+s.tM)/2;s.dts=dts;s.flip=flip
    def orbit(s,p,h=None):
        P1,T1,ec,es,i1,dO=p[:6];w=s.w;P3,Tp,e3,w3,i3=[w[k][0]+p[12+j]*w[k][1] for j,k in enumerate(('P','Tp','e','w','i'))];M=s.M12*math.exp(p[17]);m3=p[11]*M;A.T0R=s.T0;h=h or P1/30
        W=math.radians(w3+s.flip);nu=1.5*math.pi-W;E=2*math.atan2(math.sqrt(1-e3)*math.sin(nu/2),math.sqrt(1+e3)*math.cos(nu/2));Tc=Tp+(E-e3*math.sin(E))*P3/2/math.pi;Tc+=P3*round((s.T0-Tc)/P3);T=T1+P1*round((s.T0-T1)/P1)
        x,v,m=A.state(np.array([P1,T,-ec,-es,i1,P3,Tc,e3*math.cos(W),e3*math.sin(W),i3,dO,m3,M*.5,M*.5]),False);e2=ec*ec+es*es;a=(G*M*(P1/2/math.pi)**2)**(1/3);g=(1+1.5*e2+e2*e2/8)/(1-e2)**5;B=math.radians(p[10])/365.25*P1/2/math.pi/(2.5*g)*a**5
        n1=int((s.tM-s.T0)/h)+3;n0=int((s.T0-s.tm)/h)+3;f=track(x,v,m,h,n1,B);b=track(x,v,m,-h,n0,B);return np.concatenate([b[0][:0:-1],f[0]]),np.concatenate([b[1][:0:-1],f[1]]),s.T0-h*n0,h,a
    def model(s,p):
        n=len(s.S);X,V,t0,h,a=s.orbit(p);k=math.exp(p[7]);r1=p[6]/(1+k);dt=p[18:18+n];sc=np.exp(p[18+n:18+2*n]);return lightcurve(s.t-dt[s.sec],s.ex,X[:,:2],V[:,:2],t0,h,r1*a,(p[6]-r1)*a,p[8],p[9],s.u,X_,W_)*sc[s.sec]
    def res(s,p,parts=False):
        n=len(s.S);lj=math.log(p[9]/p[8])-2*p[7];pr=np.r_[p[18:18+n]/s.dts,p[18+n:18+2*n]/s.dsc,(lj-s.jk[0]*p[7])/s.jk[1],p[12:17],(math.log(p[11]/s.q0))/.2,p[17]/.1,(p[10]-s.tide[0])/s.tide[1]];return (s.raw(p)/s.sg,pr) if parts else np.r_[s.raw(p)/s.sg,pr]
    def fit(s,p,fix=(),n=30,fs=3):
        p=np.array(p,float);m=len(s.S);free=np.array([i for i in range(len(p)) if i not in fix]);L=np.r_[p[0]-.02,p[1]-.3,-.7,-.7,60,-1e4,.05,-1.5,1e-4,1e-4,-2,.05,-np.full(5,6.),-.6,np.full(m,-.05),np.full(m,-1.)];U=np.r_[p[0]+.02,p[1]+.3,.7,.7,120,1e4,.7,1.5,.9,.9,8,3,np.full(5,6.),.6,np.full(m,.05),np.full(m,1.)];xs=np.r_[1e-5,1e-3,1e-3,.01,.5,5,.01,.1,.005,.005,.1,.05,np.ones(5),.1,np.full(m,1e-3),np.full(m,.03)]
        def f(v): q=p.copy();q[free]=v;return s.res(q)
        r=least_squares(f,np.clip(p[free],L[free]+1e-9,U[free]-1e-9),bounds=(L[free],U[free]),x_scale=xs[free],loss='soft_l1',f_scale=fs,max_nfev=n);p[free]=r.x;s.J=r.jac;s.free=free;return 2*r.cost,p
def lean(p,w):
    i3=math.radians(w['i'][0]+p[16]*w['i'][1]);i=math.radians(p[4]);return math.degrees(math.acos(math.cos(i)*math.cos(i3)+math.sin(i)*math.sin(i3)*math.cos(math.radians(p[5]))))
def conj(X,V,t0,h,sec):
    d=X[:,1]-X[:,0];s=-1 if sec else 1   # star 2 nearer (z smaller) at first eclipses
    x=d[:,0];i=np.flatnonzero((x[1:]*x[:-1]<0)&(s*d[1:,2]<0));dv=V[:,1]-V[:,0];o=[]
    for j in i:
        w=x[j]/(x[j]-x[j+1])
        for _ in range(4):
            a0=1-3*w*w+2*w**3;d0=w-2*w*w+w**3;e0=w**3-w*w;f0=3*w*w-2*w**3;v=a0*x[j]+d0*h*dv[j,0]+f0*x[j+1]+e0*h*dv[j+1,0];vp=(1-w)*dv[j,0]*h+w*dv[j+1,0]*h;w-=v/vp
        z=.5*((1-w)*(X[j,0,2]+X[j,1,2])+w*(X[j+1,0,2]+X[j+1,1,2]));o.append(t0+(j+w)*h+z/173.144633)
    return np.array(o)
