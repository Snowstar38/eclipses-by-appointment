"""TIC 408342294 as bodies under gravity: two stars, and a small dark one round them.  Light from ../../triples/tipping/gravity.c."""
from lcs import *;import ctypes,subprocess,json
SO=os.path.expanduser('~/.cache/duet-tipping/t408-bodies.so');SRC=H+'bodies.c'
if not os.path.exists(SO) or os.path.getmtime(SO)<os.path.getmtime(SRC): subprocess.check_call(['gcc','-O3','-march=native','-ffast-math','-shared','-fPIC','-o',SO,SRC,'-lm'])
G=ctypes.CDLL(SO);PD=np.ctypeslib.ndpointer(np.float64,flags='C');I,F_=ctypes.c_int,ctypes.c_double
G.run.argtypes=[I,PD,PD,F_,F_,PD,PD,I,PD,F_,PD,PD];G.cross.argtypes=[I,PD,PD,F_,F_,F_,I,PD,I]
GM=2.959122082855911e-4;TR=2900.;RS=215.032
def kep(M,e):
    E=M+e*np.sin(M)
    for _ in range(50): E-=(E-e*np.sin(E)-M)/(1-e*np.cos(E))
    return E
def rel(P,e,w,i,Om,tp,t,m):
    """relative orbit (second body about first, or about the pair's centre): position au, velocity au/d; z to the observer. w = argument of the second body, conjunction in front at true anomaly pi/2 - w"""
    a=(GM*m*(P/2/np.pi)**2)**(1/3);n=2*np.pi/P;E=kep((n*(t-tp))%(2*np.pi),e);b=np.sqrt(1-e*e);x=a*(np.cos(E)-e);y=a*b*np.sin(E);r=1-e*np.cos(E);vx=-a*n*np.sin(E)/r;vy=a*n*b*np.cos(E)/r
    co,so,ci,si,cw,sw=np.cos(Om),np.sin(Om),np.cos(i),np.sin(i),np.cos(w),np.sin(w)
    f=lambda x,y:np.array([(x*cw-y*sw)*co-(x*sw+y*cw)*so*ci,(x*cw-y*sw)*so+(x*sw+y*cw)*co*ci,(x*sw+y*cw)*si]);return f(x,y),f(vx,vy)
def tconj(P,e,w,T): nu=np.pi/2-w;E=2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2));return T-(E-e*np.sin(E))*P/2/np.pi      # T: second body in front
def state(m,inner,outer=()):
    """inner: P,e,w,i,Om,T0 (star 2 in front near TR); outer: the same for each dark body round the pair's centre -> positions and velocities"""
    P,e,w,i,Om,T=inner;M=m[0]+m[1];d,v=rel(P,e,w,i,Om,tconj(P,e,w,T),TR,M);f=m[1]/M;r=np.zeros((2+len(outer),3));u=r.copy();r[0],r[1]=-f*d,(1-f)*d;u[0],u[1]=-f*v,(1-f)*v
    for k,(P,e,w,i,Om,T) in enumerate(outer): r[2+k],u[2+k]=rel(P,e,w,i,Om,tconj(P,e,w,T),TR,M+m[2+k])
    r-=(m[:,None]*r).sum(0)/m.sum();u-=(m[:,None]*u).sum(0)/m.sum();return np.r_[r.ravel(),u.ravel()]
def light_of(m,st,T,ex,R,L2,u,h=.05):
    o=np.zeros(len(T));G.run(len(m),m,st,TR,h,T,ex,len(T),R,L2,u,o);return o
def crossings(m,st,t0,t1,star=0,h=.1):
    O=[]
    for t in(t0,t1): o=np.zeros(4*400);n=G.cross(len(m),m,st,TR,h,t,star,o,400);O.append(o[:4*n].reshape(n,4))
    O=np.concatenate(O);return O[np.argsort(O[:,0])]
