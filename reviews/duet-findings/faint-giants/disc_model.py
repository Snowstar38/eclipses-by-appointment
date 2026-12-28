"""A tide-stretched giant beside a partner in an opaque disc, seen from any side: numpy alone.
The giant is a Roche surface (partly or wholly full), with gravity and linear limb darkening on a black body; the disc is a cylinder of radius Rd and half-thickness H round the partner; in its middle sits a small bright
source that the giant hides.  Lengths are in units of the separation, the giant at the origin, the partner at x = 1; phase 0 has the giant in front; q = partner's mass over the giant's.
seg(u) is the share of a round star past a straight edge (u = -1 first contact, 1 last)."""
import numpy as np
HC=1.4387769e4;UM=dict(g=.477,r=.623,T=.8,w2=4.6)
LIMB={b:lambda T,v=v:np.interp(T,[3900,4500,5000,5500,6500],v) for b,v in dict(g=[.95,.9,.84,.77,.66],r=[.83,.76,.68,.61,.52],w2=[.22,.2,.18,.17,.15]).items()}
def steep(um,T): x=HC/(um*T);return x/(1-np.exp(-x))        # d ln B / d ln T
def planck(um,T): return 1/(um**5*np.expm1(HC/(um*T)))
def seg(u): c=np.clip(u,-1,1);return np.where(u<=-1,0.,np.where(u>=1,1.,(np.arccos(-c)+c*np.sqrt(1-c*c))/np.pi))
def l1(q):
    from scipy.optimize import brentq
    return brentq(lambda x:-1/x**2+q*(1/(1-x)**2-1)+(1+q)*x,1e-3,1-1e-3)
def egg(q): p=(1/q)**(1/3);return .49*p*p/(.6*p*p+np.log(1+p))
def surface(q,f,nt=30,npz=60):
    """points, normals, areas and gravities of a star whose polar radius is f times that of the full lobe, and its mean radius"""
    pot=lambda x,y,z:1/np.sqrt(x*x+y*y+z*z)+q*(1/np.sqrt((x-1)**2+y*y+z*z)-x)+(1+q)/2*(x*x+y*y);xl=l1(q);PL=pot(xl,0,0);lo,hi=1e-3,.6
    for _ in range(45): m=(lo+hi)/2;lo,hi=(m,hi) if pot(0,0,m)>PL else (lo,m)
    P=pot(0,0,lo*f);C,F=np.meshgrid((np.arange(nt)+.5)/nt*2-1,(np.arange(npz)+.5)/npz*2*np.pi,indexing='ij');S=np.sqrt(1-C*C);n=np.stack([C,S*np.cos(F),S*np.sin(F)],-1).reshape(-1,3);lo=np.full(len(n),1e-3);hi=np.full(len(n),xl)
    for _ in range(27): m=(lo+hi)/2;v=pot(*(n*m[:,None]).T)>P;lo=np.where(v,m,lo);hi=np.where(v,hi,m)
    r=lo;X=n*r[:,None];d=X-np.array([1,0,0]);G=-X/(r**3)[:,None]-q*d/((d*d).sum(1)**1.5)[:,None];G[:,0]+=-q+(1+q)*X[:,0];G[:,1]+=(1+q)*X[:,1];g=np.sqrt((G*G).sum(1));N=-G/g[:,None]
    return X,N,r*r*(4*np.pi/len(n))/(n*N).sum(1),g,((r**3).mean())**(1/3)
def sight(ph,inc): p=2*np.pi*np.asarray(ph,float);return np.stack([-np.cos(p)*np.sin(inc),np.sin(p)*np.sin(inc),np.cos(inc)+0*p],-1)
def outline(X,l):
    """on the sky: how far the partner's place is from the giant's centre, and the giant's edge in that direction"""
    ex=np.array([l[1],-l[0],0]);ex/=np.linalg.norm(ex);ey=np.cross(l,ex);u,v=X@ex,X@ey;U,V=ex[0],ey[0];rho=max(np.hypot(U,V),1e-9);m=np.abs(u*V-v*U)/rho<.012;return rho,((u*U+v*V)/rho)[m].max() if m.any() else 0
FP=np.linspace(0,.07,29)
def geometry(q,inc,f,Rd,H,ph,**k):
    """mu: cosine of each patch of the giant towards us, 0 where unseen or behind the disc; rim: the share of the disc's edge in sight; d: how deep inside the giant's outline the partner is on the phases FP"""
    i=np.radians(inc);X,N,A,g,Rv=surface(q,f,**k);L=sight(ph,i);mu=np.clip(L@N.T,0,None);px,py,pz=X[:,0]-1,X[:,1],X[:,2];lx,ly,lz=L[:,0:1],L[:,1:2],L[:,2:3];a=lx**2+ly**2;b=px*lx+py*ly;D=b*b-a*(px**2+py**2-Rd**2);sq=np.sqrt(np.where(D>0,D,0));s1,s2=(-b-sq)/a,(-b+sq)/a;z1,z2=pz+s1*lz,pz+s2*lz
    mu=np.where((D>0)&(s2>0)&(np.minimum(z1,z2)<H)&(np.maximum(z1,z2)>-H),0,mu);rim=np.ones(len(L));t=(np.arange(40)+.5)/40*np.pi-np.pi/2;w=np.cos(t);nb=72
    for k_,l in enumerate(L):
        if l[0]>-.7: continue                                       # the partner is not behind the giant
        ex=np.array([l[1],-l[0],0]);ex/=np.linalg.norm(ex);ey=np.cross(l,ex);u,v=X@ex,X@ey;e=np.zeros(nb);np.maximum.at(e,((np.arctan2(v,u)+np.pi)/2/np.pi*nb).astype(int)%nb,np.hypot(u,v));fa=np.arctan2(l[1],l[0]);s=0
        for h in np.array([-.75,-.25,.25,.75])*H:
            Y=np.stack([1+Rd*np.cos(fa+t),Rd*np.sin(fa+t),0*t+h],-1);u,v=Y@ex,Y@ey;c=(np.arctan2(v,u)+np.pi)/2/np.pi*nb-.5;j=np.floor(c).astype(int);c=c-j;s+=((np.hypot(u,v)>=((1-c)*e[j%nb]+c*e[(j+1)%nb])*1.004)|(Y@l>=0))@w
        rim[k_]=s/(4*w.sum())
    d=np.array([np.subtract(*outline(X,l)[::-1]) for l in sight(FP,i)]);d=np.poly1d(np.polyfit(FP**2,d,3))(FP**2);return dict(mu=mu,A=A,g=g,Rv=Rv,rim=rim,proj=4*Rd*H,d=d)
def giant(G,band,T,beta):
    """the giant's light in units of a uniform sphere of its mean size"""
    u=LIMB[band](T);w=G['A']*(G['g']/np.average(G['g'],weights=G['A']))**(beta*steep(UM[band],T));m=G['mu'];return (m*(1-u*(1-m)))@w/(1-u/3)/(np.pi*G['Rv']**2)
