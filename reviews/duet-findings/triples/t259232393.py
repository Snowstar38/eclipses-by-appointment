"""TIC 259232393: three stars under gravity against its six crossings (TESS sectors 17 40 51 74 85, ZTF 2020 and 2022) and the stretches with none.
t259232393-light.npz: BTJD, light, error, band (0 TESS, 1 r, 2 g), 30-minute bins from full-frame pixels (../triples/compact/psf.py) and ZTF by night.
python t259232393.py say    the solutions in t259232393-solution.json: masses, errors, chi2, every eclipse to 2028, the figure (~1 min)
python t259232393.py fit    polish both from random steps (~2 min)"""
import sys,os,json,numpy as np,numba as nb;from scipy.optimize import least_squares
D_=os.path.dirname(os.path.abspath(__file__))+'/t259232393-';z=np.load(D_+'light.npz');T,F,S,K=z['t'],z['f'].astype(float),z['e'].astype(float),z['k'].astype(int);nE=int(z['events'])
# elements p: masses A B C, radii A B C, B's share of the light in TESS r g, wide orbit P T0 e.cosw e.sinw cos(i), pair P phase e.cosw e.sinw cos(i) node; osculating at TE
xg,wg=np.polynomial.legendre.leggauss(24);xg=(xg+1)/2;wg=wg/2
@nb.njit(fastmath=True)
def hid(d,R,k,u):
    """share of a disc of radius R (linear limb darkening u) hidden by a disc of radius k at distance d"""
    if d>=R+k: return 0.
    s=0.
    for j in range(len(xg)):
        r=xg[j]*R
        if d<1e-6: a=np.pi if r<k else 0.
        else:
            c=(d*d+r*r-k*k)/(2*d*r);a=0. if c>=1 else(np.pi if c<=-1 else np.arccos(c))
        s+=wg[j]*2*a*r*R*(1-u*(1-np.sqrt(1-xg[j]**2)))
    return s/(np.pi*R*R*(1-u/3))
@nb.njit(fastmath=True)
def kep(M,e):
    M=(M+np.pi)%(2*np.pi)-np.pi;E=M+e*np.sin(M)
    for _ in range(8): E-=(E-e*np.sin(E)-M)/(1-e*np.cos(E))
    return E
@nb.njit(fastmath=True)
def orb(t,P,T0,ec,es,a,ci,Om):
    """relative vector; at T0 the body is in front (z>0) at conjunction; w measured so that the conjunction in front is at w+f=pi/2"""
    e=np.sqrt(ec*ec+es*es);w=np.arctan2(es,ec);f0=np.pi/2-w;E=2*np.arctan(np.sqrt((1-e)/(1+e))*np.tan(f0/2));Mt=E-e*np.sin(E)
    E=kep(Mt+2*np.pi*(t-T0)/P,e);X=a*(np.cos(E)-e);Y=a*np.sqrt(1-e*e)*np.sin(E);cw,sw=np.cos(w),np.sin(w);u=X*cw-Y*sw;v=X*sw+Y*cw;si=np.sqrt(max(0.,1-ci*ci));y=v*ci;co,so=np.cos(Om),np.sin(Om)
    return u*co-y*so,u*so+y*co,v*si
LO=np.array([.80,.36,.08,.74,.35,.10,.03,.004,.001,611.5,2704,-.09,-.09,-.012,5,0,-.6,-.6,-1,-np.pi])
HI=np.array([.95,.58,.33,.90,.60,.36,.06,.04,.03,617,2714,.09,.09,.012,60,1,.6,.6,1,np.pi])
def rad(m): return .97*m+.015
G=4.2083**3*4*np.pi**2  # Rsun^3 Msun^-1 d^-2
@nb.njit(fastmath=True)
def acc(r,m,a):
    a[:]=0.
    for i in range(3):
        for j in range(i+1,3):
            d0=r[j,0]-r[i,0];d1=r[j,1]-r[i,1];d2=r[j,2]-r[i,2];q2=d0*d0+d1*d1+d2*d2;q=G/(q2*np.sqrt(q2))
            a[i,0]+=q*m[j]*d0;a[i,1]+=q*m[j]*d1;a[i,2]+=q*m[j]*d2;a[j,0]-=q*m[i]*d0;a[j,1]-=q*m[i]*d1;a[j,2]-=q*m[i]*d2
W1=1/(2-2**(1/3));W0=1-2*W1
@nb.njit(fastmath=True)
def path(p,te,t0,t1,h):
    """positions and speeds of A,B,C on a grid t0..t1 (Yoshida 4) from elements at te"""
    mA,mB,mC=p[0],p[1],p[2];m2=mB+mC;M=mA+m2;a1=4.2083*(M*p[9]**2)**(1/3);a2=4.2083*(m2*p[14]**2)**(1/3)
    def st(t):
        X=np.array(orb(t,p[9],p[10],p[11],p[12],a1,p[13],0.));x=np.array(orb(t,p[14],te+p[15]*p[14],p[16],p[17],a2,p[18],p[19]));r=np.empty((3,3));r[0]=-m2/M*X;c=mA/M*X;r[1]=c+mC/m2*x;r[2]=c-mB/m2*x;return r
    e=.002;rs=st(te);vs=(8*(st(te+e)-st(te-e))-(st(te+2*e)-st(te-2*e)))/12/e
    n0=int(np.ceil((te-t0)/h));n1=int(np.ceil((t1-te)/h));R=np.empty((n0+n1+1,3,3));U=np.empty_like(R);m=np.array([mA,mB,mC]);a=np.empty((3,3));R[n0]=rs;U[n0]=vs
    for sg,n in((-1,n0),(1,n1)):
        r=rs.copy();v=vs.copy()
        for k in range(1,n+1):
            for w in(W1,W0,W1):
                d=sg*h*w;r+=.5*d*v;acc(r,m,a);v+=d*a;r+=.5*d*v
            R[n0+sg*k]=r;U[n0+sg*k]=v
    return R,U,te-n0*h
@nb.njit(fastmath=True)
def at(R,U,g0,h,t):
    k=int((t-g0)/h);s=(t-g0)/h-k;a=(1+2*s)*(1-s)**2;b=s*(1-s)**2*h;c=s*s*(3-2*s);d=s*s*(s-1)*h;return a*R[k]+b*U[k]+c*R[k+1]+d*U[k+1]
@nb.njit(fastmath=True)
def lightN(p,T,K,out,R,U,g0,h,fC):
    RA,RB,RC=p[3],p[4],p[5]
    for i in range(len(T)):
        r=at(R,U,g0,h,T[i]);fB=p[6+K[i]];u=.45 if K[i]==0 else(.6 if K[i]==1 else .75);lB=fB;lC=fB*fC;lA=1-lB-lC;b=r[1]-r[0];c=r[2]-r[0];f=1.;dB=np.hypot(b[0],b[1]);dC=np.hypot(c[0],c[1])
        if b[2]>0: f-=lA*hid(dB,RA,RB,u)
        else: f-=lB*hid(dB,RB,RA,.4)
        if c[2]>0: f-=lA*hid(dC,RA,RC,u)
        else: f-=lC*hid(dC,RC,RA,.4)
        x=b-c;dd=np.hypot(x[0],x[1])
        if dd<RB+RC: f-=lC*hid(dd,RC,RB,.4) if x[2]>0 else lB*hid(dd,RB,RC,.4)
        out[i]=f
    return out
@nb.njit(fastmath=True)
def conj(p,R,U,g0,h,t,front):
    """time near t when the pair's centre lines up with A"""
    m2=p[1]+p[2]
    for _ in range(12):
        r=at(R,U,g0,h,t);r2=at(R,U,g0,h,t+.01);x=(p[1]*r[1,0]+p[2]*r[2,0])/m2-r[0,0];x2=(p[1]*r2[1,0]+p[2]*r2[2,0])/m2-r2[0,0];d=x*.01/(x2-x);d=min(8.,max(-8.,d));t=t-d
        if t<g0+20 or t>g0+(len(R)-3)*h-20: return 1e4
    return t
TE=2708.;H=.2;GA=[(251.25,1.3,1),(865.52,1.,1),(1479.8,1.2,1),(552.1,1.5,0),(1166.43,1.3,0),(1780.7,1.6,0)]
LN,HN=LO.copy(),HI.copy();LN[[9,10]]=[606,2700];HN[[9,10]]=[623,2718];LN[14],HN[14]=5,80;LN[15],HN[15]=-1,2;LN[19],HN[19]=-7,7;LN[[16,17]]=-.75;HN[[16,17]]=.75
SC=np.array([.03,.03,.03,.03,.03,.03,.004,.004,.004,1,1,.02,.02,.004,.05,.02,.05,.05,.05,.1])
def model(p,T=T,K=K,t0=200.,t1=3650.):
    R,U,g0=path(p,TE,t0,t1,H);return lightN(p,T,K,np.empty(len(T)),R,U,g0,H,.12),R,U,g0
def prN(p,R,U,g0):
    # Gaia: P 614.266+-.50, conjunctions near its mean epoch, e, i
    A=np.array([conj(p,R,U,g0,H,c,f) for c,_,f in GA]);Pm=(A[2]-A[0])/2;B=(A[5]-A[3])/2
    return np.array([(p[0]-.874)/.04,(p[1]+p[2]-.66)/.03,(p[3]-.82)/.03,(p[4]-rad(p[1])-.01)/.025,(p[5]-rad(p[2])-.01)/.02,((Pm+B)/2-614.266)/.5,(A[:3].mean()-865.52)/1.0,(A[3:].mean()-1166.43)/1.2,(np.hypot(p[11],p[12])-.061)/.012,p[13]/.0042])
def resN(p,s=1.):
    if np.hypot(p[16],p[17])>.8: return np.full(len(T)+10,50.)
    o,R,U,g0=model(p);q=prN(p,R,U,g0);r=np.r_[(F-o)/S/s,q];return np.where(np.isfinite(r),r,50.).clip(-1e3,1e3)
def cN(p): return (resN(p)**2).sum()
def pol(x,L=((6.,'soft_l1'),(2.,'soft_l1'),(1.,'linear')),n=30):
    x=x.clip(LN+1e-6,HN-1e-6);b=(cN(x),x)
    for sc,loss in L:
        try:
            r=least_squares(lambda p:resN(p,sc),x,bounds=(LN,HN),x_scale=SC,loss=loss,max_nfev=n);x=r.x;c=cN(x)
            if c<b[0]: b=(c,x)
        except Exception as e: pass
    return b

NAMES='mA mB mC RA RB RC fB_T fB_r fB_g P1 T1 ec1 es1 ci1 P2 phase2 ec2 es2 ci2 node2'.split()
def lean(p):
    i1,i2=np.arccos(p[13]),np.arccos(p[18]);return np.degrees(np.arccos(np.cos(i1)*np.cos(i2)+np.sin(i1)*np.sin(i2)*np.cos(p[19])))
def eclipses(p,a=1500.,b=4960.):
    o,R,U,g0=model(p,t1=b+30);g=np.arange(a,b,.01);y=lightN(p,g,np.zeros(len(g),int),np.empty(len(g)),R,U,g0,H,.12);d=np.r_[False,y<.997,False];e=np.flatnonzero(np.diff(d.astype(int)));O=[]
    for u,v in zip(e[::2],e[1::2]):
        q=u+y[u:v].argmin();r=at(R,U,g0,H,g[q]);s=r-r[0];w=1 if np.hypot(*s[1,:2])<np.hypot(*s[2,:2]) else 2;O.append((g[q],100-100*y[q],(v-u)*.24,'ABC'[w]+(' in front' if s[w,2]>0 else ' behind') if min(np.hypot(*s[1,:2]),np.hypot(*s[2,:2]))<2 else 'pair'))
    return O
def polish(k):
    J=json.load(open(D_+'solution.json'));n=['main','rival'][k%2];x=np.array(J[n]);g=np.random.default_rng(k);c,y=cN(x),x
    for _ in range(4):
        c2,q=pol(y+SC*g.normal(size=20)*g.choice([.3,1]),((3.,'soft_l1'),(1.,'linear')),20)
        if c2<c: c,y=c2,q
    return n,c,list(y)
if __name__=='__main__':
    J=json.load(open(D_+'solution.json'))
    if sys.argv[1]=='fit':
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(4) as ex: W=list(ex.map(polish,range(4)))
        for n in J: b=min((w for w in W if w[0]==n),key=lambda w:w[1]);print(n,round(b[1],1));J[n]=b[2]
        json.dump(J,open(D_+'solution.json','w'),indent=0)
    from datetime import datetime,timedelta
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
    P={n:np.array(v) for n,v in J.items()}
    for n,p in P.items():
        o,R,U,g0=model(p);r=((F-o)/S)**2;j=least_squares(resN,p,bounds=(LN,HN),x_scale=SC,max_nfev=1).jac;C=np.linalg.pinv(j.T@j);e=np.sqrt(np.diag(C));g=np.random.default_rng(1);dr=[lean(q) for q in g.multivariate_normal(p,C,400)]
        print(f'\n{n}: chi2 {cN(p):.0f} with 10 priors for {len(T)} points; crossings {r[:nE].sum():.0f} for {nE}, quiet stretches {r[nE:][K[nE:]==0].sum():.0f} for {(K[nE:]==0).sum()}, ZTF {r[K>0].sum():.0f} for {(K>0).sum()}')
        print('  '+'  '.join(f'{a} {b:.4f}+-{c:.4f}' for a,b,c in zip(NAMES,p,e)));print(f'  lean {lean(p):.1f} +- {np.std(dr):.1f} deg   e2 {np.hypot(p[16],p[17]):.3f}   e1 {np.hypot(p[11],p[12]):.3f}   priors in sigma',prN(p,R,U,g0).round(1))
        for t,d,h,w in eclipses(p): print(f'  BTJD {t:.2f}  {(datetime(2014,12,8,12)+timedelta(days=t)):%Y-%m-%d %H}h  {d:5.1f}%  {h:4.0f} h  {w}')
    p=P['main'];o,R,U,g0=model(p);f,a=plt.subplots(2,3,figsize=(13,6.6),facecolor='#fcfcfb')
    for x,(c,h,s) in zip(a.ravel(),((1780.35,1.2,'2019: B grazes behind'),(2096.8,1.2,'2020: C crosses, seen by ZTF'),(2392.5,1.2,'2021: B lingers behind for 41 h'),(2708.95,1.2,'2022: B crosses the face'),(3318.57,1.2,'2024 January: B grazes the edge'),(3622.6,1.2,'2024 November: B runs straight behind'))):
        g=np.arange(c-h,c+h,.005);b=1 if c==2096.8 else 0;x.plot((g-c)*24,lightN(p,g,np.full(len(g),b),np.empty(len(g)),R,U,g0,H,.12),color='#2a78d6',lw=2)
        for k,q,l in((0,'#0b0b0b','TESS'),(1,'#e34948','ZTF r'),(2,'#1baf7a','ZTF g')):
            m=(abs(T-c)<h)&(K==k)&((np.arange(len(T))<nE)|(K>0))
            if m.any(): x.plot((T[m]-c)*24,F[m],'.' if k==0 else 'o',color=q,ms=5,label=l)
        x.set_title(s,fontsize=10,loc='left');x.set_facecolor('#fcfcfb');x.grid(color='#e1e0d9',lw=.6);[x.spines[q].set_visible(False) for q in('top','right')];x.legend(frameon=False,fontsize=8,loc='lower left')
    for x in a[1]: x.set_xlabel('hours')
    for x in a[:,0]: x.set_ylabel('light')
    plt.tight_layout();plt.savefig(D_[:-1]+'.png',dpi=110)
    # the one ZTF night left out of the fit, a lone faint point, against both solutions
    t=np.array([2086.824,2089.801,2090.803,2090.817]);k=np.array([1,2,2,2]);print('\nleft out of the fit: ZTF BTJD',t,'seen',(10**(-.4*np.array([.006,.099,-.003,-.005]))).round(3))
    for n,p in P.items(): o,R,U,g0=model(p);print('  ',n,lightN(p,t,k,np.empty(4),R,U,g0,H,.12).round(3))
    p=P['main'];j=least_squares(resN,p,bounds=(LN,HN),x_scale=SC,max_nfev=1).jac;q=np.random.default_rng(2).multivariate_normal(p,np.linalg.pinv(j.T@j),200);v=[];w=[]
    for x in q:
        try: o,R,U,g0=model(x,t1=4620.);v.append(lightN(x,t,k,np.empty(4),R,U,g0,H,.12));g=np.arange(4215,4570,.05);y=lightN(x,g,np.zeros(len(g),int),np.empty(len(g)),R,U,g0,H,.12);a=y.copy();a[g>4300]=1;b=y.copy();b[g<4300]=1;w.append((g[a.argmin()],100-100*a.min(),g[b.argmin()],100-100*b.min()))
        except Exception: pass
    print('   main, over its errors',np.mean(v,0).round(3),'+-',np.std(v,0).round(3));print('next eclipses over the errors (16 50 84%): 2026 July BTJD, depth; 2027 May BTJD, depth',np.percentile(w,[16,50,84],axis=0).T.round(2).tolist())
