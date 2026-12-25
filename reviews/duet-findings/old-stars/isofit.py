"""Masses and age of an eclipsing pair from its light curve, parallax and colour, both stars on one evolutionary track set at one age (no velocities).
Every whole eclipse in the QLP SAP light is divided by a line through its shoulders and folded; two quadratically limb-darkened discs, light travel over the exposure included as smearing.
Free: M1, M2, age, [M/H], cos i, e cos w (as the second eclipse's phase), e sin w, third light, a zero of each eclipse's time, one factor on both radii (0 +- 3%, the tracks' error), the extinction (a dust disc's, within a factor 2.2). Priors: [M/H] as given (sigma 0.3), third light 0 +- L3_sigma of systems.csv (wide where a neighbour shares the pixels), limb darkening of a 6,000-K star, u1 +- 0.1. The tracks do
not describe red dwarfs, so below 0.75 Msun the companion's radius (10%) and surface brightness (a factor of two) come loose from them. Imported by systems.py."""
import os;os.environ["OMP_NUM_THREADS"]=os.environ["OPENBLAS_NUM_THREADS"]="1"
import sys,numpy as np;H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[H,os.path.join(H,'..','long-orbits')]
import qlp,tracks
I=None;NB=100;x_=(np.arange(NB)+.5)/NB;mu=np.sqrt(1-x_**2);U=(.30,.27);LAM=786e-9
def loss(z,k,u=U):
    W=x_*(1-u[0]*(1-mu)-u[1]*(1-mu)**2);W=W/W.sum();z=np.abs(z)[:,None];r=x_[None,:];c=(r*r+z*z-k*k)/np.maximum(2*r*z,1e-9)
    f=np.where(z+r<=k,1.,np.where((z>=r+k)|(r>=z+k),0.,np.arccos(np.clip(c,-1,1))/np.pi));return (f*W).sum(1)
cg=.5*(1-np.cos(np.linspace(0,np.pi,48)))
def fast(z,k,u=U):
    lo=abs(1-k);g=np.r_[np.linspace(0,lo,24)[:-1],lo+(1+k-lo)*cg];return np.interp(z,g,loss(g,k,u),right=0.)
def bc(T): d=T-5772.;return .06+6.731e-5*d-6.647e-8*d**2+2.859e-11*d**3-7.197e-15*d**4                     # Andrae et al. 2018, G band
def Tcol(C,fe): return 5040/(.4929+.5092*C-.0353*C*C+.0192*fe-.0020*fe*fe-.0395*fe*C)                        # Mucciarelli et al. 2021, BP-RP, dwarfs
def folds(tic,P,T0,secs,hw1,hw2,ph2=.5,nb=50):
    """{(eclipse, cadence): (t from mid-eclipse in d, flux, error)}, each eclipse centred on the sector's own clock"""
    A={}
    for s in secs:
        L=qlp.lc(tic,s)
        if L is None: continue
        t,f=L;f=f/np.median(f);dt=np.median(np.diff(t));cad=200 if dt<.004 else 600 if dt<.01 else 1800
        if cad==1800: continue
        for w,off,hw in((0,0,hw1),(1,ph2,hw2)):
            for n in range(int((t[0]-T0)/P)-1,int((t[-1]-T0)/P)+2):
                c=T0+(n+off)*P;k=np.abs(t-c)<2.2*hw;x=t[k]-c;y=f[k]
                if (np.abs(x)<hw).sum()*dt<1.75*hw or (x<-1.1*hw).sum()*dt<.4*hw or (x>1.1*hw).sum()*dt<.4*hw: continue
                o=np.abs(x)>1.08*hw;p=np.polyfit(x[o],y[o],1);r=y[o]-np.polyval(p,x[o]);g=np.abs(r-np.median(r))<4*1.4826*np.median(np.abs(r-np.median(r)))+1e-9;p=np.polyfit(x[o][g],y[o][g],1);A.setdefault((w,cad),[]).append((x,y/np.polyval(p,x),s,np.std(r[g])))
    D={}
    for key,E in A.items():
        w,cad=key;hw=(hw1,hw2)[w];ed=np.linspace(-1.5*hw,1.5*hw,nb+1);c=(ed[1:]+ed[:-1])/2
        T=None
        for it in range(3):                                                                                   # shift each eclipse on to the mean, then stack
            X=[]
            for x,y,s,e in E:
                d=0.
                if T is not None and len(E)>1:
                    g=np.linspace(-.012,.012,49);q=[np.sum((y-np.interp(x-v,c,T))**2*(np.abs(x)<1.4*hw)) for v in g];j=int(np.argmin(q));d=g[j]
                X.append((x-d,y,e))
            x=np.concatenate([a for a,_,_ in X]);y=np.concatenate([a for _,a,_ in X]);v=np.concatenate([np.full(len(a),e) for a,_,e in X]);b=np.digitize(x,ed)-1;m=np.array([np.median(y[b==i]) if (b==i).any() else np.nan for i in range(nb)]);k=np.isfinite(m);T=np.interp(c,c[k],m[k])
        mm=np.array([np.average(y[b==i],weights=1/v[b==i]**2) if (b==i).any() else np.nan for i in range(nb)]);xx=np.array([np.mean(x[b==i]) if (b==i).any() else np.nan for i in range(nb)]);e=np.array([max(np.std(y[b==i]),np.median(v))/np.sqrt((b==i).sum()) if (b==i).any() else np.nan for i in range(nb)])
        D[key]=(xx[k],mm[k],np.maximum(e[k],1.5e-4),len(E))
    return D
def star(M,a,z): return [10**float(i((z,M,a))) for i in I]
def predict(p,P,D=None):
    M1,M2,a,mh,ci,es,l3=p[:7];q=np.exp(p[9]) if len(p)>9 else 1.;z=np.log10(.014)+mh;R1,L1,T1=star(M1,a,z);R2,L2,T2=star(M2,a,z);R1*=q;R2*=q*(np.exp(p[10]) if len(p)>10 else 1.);A=4.2083*(M1+M2)**(1/3)*P**(2/3)       # solar radii
    pl=lambda T:1/np.expm1(1.4387769e-2/LAM/T);J=pl(T2)/pl(T1);J*=np.exp(p[11]) if len(p)>11 else 1.;u=(U[0]+(p[12] if len(p)>12 else 0),U[1]);k=R2/R1;l=J*k*k;f1=1/(1+l);O=dict(R1=R1,R2=R2,T1=T1,T2=T2,A=A,l=l,MG=-2.5*np.log10(10**(-.4*(4.74-2.5*np.log10(L1)-bc(T1)))+10**(-.4*(4.74-2.5*np.log10(L2)-bc(T2)))),T=(L1*T1+L2*T2)/(L1+L2),K1=212.91*(P)**(-1/3)*M2/(M1+M2)**(2/3)*np.sqrt(1-ci*ci),K2=212.91*(P)**(-1/3)*M1/(M1+M2)**(2/3)*np.sqrt(1-ci*ci))
    if D is None: return O
    F={}
    for (w,cad),(x,y,e,n) in D.items():
        s=1+es if w==0 else 1-es;d=A*(1-es*es)/s;v=2*np.pi*A/P*s/np.sqrt(1-es*es);t=x-(p[7+w] if len(p)>7 else 0);o=np.linspace(-1/3,1/3,3)*cad/86400;tt=(t[:,None]+o).ravel();z_=np.sqrt((v*tt)**2+(d*ci)**2)
        g=1-f1*fast(z_/R1,k,u) if w==0 else 1-(1-f1)*fast(z_/R2,1/k,u);F[w,cad]=(g*(1-l3)+l3).reshape(len(t),-1).mean(1)
    return O,F
def setup():
    global I
    if I is None: I=tracks.load()
class Fit:
    def __init__(s,D,P,MG,eMG,C,A0,mh,es=0.,ses=.02,smh=.3,infl=1.,s3=.03):s.s3=s3; setup();s.D,s.P,s.MG,s.eMG,s.C,s.A0,s.mh,s.es,s.ses,s.smh=D,P,MG,eMG,C,A0,mh,es,ses,smh;s.infl=infl
    def lnp(s,p):
        M1,M2,a,mh,ci,es,l3,d1,d2,q,q2,lj,du,xa=p
        if not(.3<M1<1.5 and .12<M2<1.5 and .3<a<13.8 and -2.14<mh<.19 and 0<=ci<.3 and abs(es)<.6 and -.3<l3<.7 and abs(d1)<.05 and abs(d2)<.05 and abs(q)<.1 and abs(q2)<.5 and abs(lj)<2 and abs(du)<.28 and abs(xa)<3): return -np.inf
        w=np.clip((.75-M2)/.1,0,1)
        try: O,F=predict(p,s.P,s.D)
        except Exception: return -np.inf
        if not np.isfinite(O['MG']): return -np.inf
        AG=s.A0*np.exp(xa);c=((O['MG']-s.MG+AG)/s.eMG)**2+((O['T']-Tcol(s.C-AG/1.9,min(mh,0)*1.2))/120.)**2+(xa/.8)**2+((mh-s.mh)/s.smh)**2+((es-s.es)/s.ses)**2+(l3/s.s3)**2+(q/.03)**2+(q2/(.015+.1*w))**2+(lj/(.04+.7*w))**2+(du/.1)**2
        for k,(x,y,e,n) in s.D.items(): c+=np.sum(((y-F[k])/(e*s.infl))**2)
        return -.5*c if np.isfinite(c) else -np.inf
    def best(s,starts,nit=2500):
        from scipy.optimize import minimize;B=None
        for p0 in starts:
            q=np.array(p0,float);st=np.array([.03,.03,1.,.1,.01,.01,.01,.001,.001,.01,.02,.05,.05,.3])
            for _ in range(3):
                r=minimize(lambda p:-s.lnp(p) if np.isfinite(s.lnp(p)) else 1e9,q,method='Nelder-Mead',options=dict(maxfev=nit//3,xatol=1e-5,fatol=1e-2,initial_simplex=np.vstack([q]+[q+np.eye(14)[i]*st[i]*(-1 if i==4 and q[4]>.02 else 1) for i in range(14)])));q=r.x
            if B is None or r.fun<B[0]: B=(r.fun,q)
        return B
    def sample(s,p,n=1100,burn=450,w=44,seed=1):
        import emcee;np.random.seed(seed);d=np.array([.015,.015,.8,.1,.003,.005,.01,.0005,.0005,.008,.01,.03,.04,.2]);X=[];assert np.isfinite(s.lnp(p)),'no valid start'
        while len(X)<w:
            q=p+d*np.random.normal(size=14)*(1 if len(X)<w*.7 else 3);q[4]=abs(q[4])
            if np.isfinite(s.lnp(q)): X.append(q)
        E=emcee.EnsembleSampler(w,14,s.lnp,moves=[(emcee.moves.DEMove(),.7),(emcee.moves.StretchMove(),.3)]);E.run_mcmc(np.array(X),n);s.lp=E.get_log_prob(discard=burn,flat=True);return E.get_chain(discard=burn,flat=True)
