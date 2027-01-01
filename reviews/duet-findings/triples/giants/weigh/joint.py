"""A giant and its close pair weighed from every sector's light at once: the pair's own eclipses, their early and late arrival,
the crossings of the giant's face or the days behind it, and Gaia DR4's velocity orbit as a prior.
python3 joint.py STAR lm 8          fits from eight random starts, half of them with the pair circling backwards
python3 joint.py STAR mc 75 0       draws round the best fit for 75 s a chain; they move slowly along the weight ratio, so take its error from profile.py
(light: light.py; the discs: three.c; the stars and Gaia DR4's orbits: stars.json; results in ~/.cache/duet-weigh3)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,json,glob,re,ctypes,numpy as np
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__))+'/';C=os.path.expanduser('~/.cache/duet-weigh3/')
R=os.environ.get('DF',H+'../../../');sys.path[:0]=[R+'triples/tipping',R+'ffi-pixels',R+'novelty']
import cut
if not os.path.exists(C+'three.so') or os.path.getmtime(C+'three.so')<os.path.getmtime(H+'three.c'): os.system('gcc -O3 -march=native -ffast-math -shared -fPIC -o %sthree.so %sthree.c -lm'%(C,H))
lib=ctypes.CDLL(C+'three.so');D_=np.ctypeslib.ndpointer(float,flags='C');lib.light.argtypes=[D_,D_,D_,ctypes.c_int,ctypes.c_int,D_,D_,D_]
# position; Gaia DR4's period, e, omega of the giant, K1 with errors; the pair's period and a main eclipse; the pair in front (BTJD)
ST=json.load(open(H+'stars.json'))
def light3(p,t,ex,ns=5):
    o,l,x=np.empty(len(t)),np.empty(len(t)),np.empty(len(t));lib.light(np.ascontiguousarray(p,float),t,ex,len(t),ns,o,l,x);return o,l,x
def load(k,cad=30.,r=1.6):
    S=ST[k];O=[]
    for fn in sorted(glob.glob(C+k+'-*.npz'),key=lambda f:int(re.findall(r'-(\d+)\.',f)[0])):
        s=int(re.findall(r'-(\d+)\.',fn)[0])
        if s in S.get('skip',[]): continue
        t,f,c,bg,xy,RR=cut.lc(fn,S['ra'],S['dec'],cad=cad,r=S.get('ap',r));m=np.median(f);b=bg/m;ok=(b<np.median(b)+S.get('sky',.25))&np.isfinite(f)
        g=np.r_[True,np.diff(t)>.3];e=np.r_[np.flatnonzero(g),len(t)];edge=np.zeros(len(t),bool)
        for i,j in zip(e[:-1],e[1:]): edge[i:min(i+10,j)]=1;edge[max(i,j-3):j]=1
        ok&=~edge;O.append((s,t[ok],f[ok]/m,np.full(ok.sum(),float(np.median(np.diff(t))))))
    return O
MM=[.1,.3,.5,.6,.7,.8,.9,1.,1.1,1.2,1.4,1.7,2.5];MR=[.13,.31,.49,.6,.69,.78,.88,1.,1.13,1.28,1.5,1.75,2.2]
def bs(x):   # cubic B-spline of unit knots
    x=abs(x);return np.where(x<1,(4-6*x*x+3*x**3)/6,np.where(x<2,(2-x)**3/6,0))
class Star:
    def __init__(s,k,L=None,ns=5):
        s.k=k;s.S=S=ST[k];L=L or load(k);s.ns=ns;s.sec=np.concatenate([np.full(len(t),q) for q,t,_,_ in L]);s.t=np.concatenate([x[1] for x in L]);s.y=np.concatenate([x[2] for x in L]);s.ex=np.concatenate([x[3] for x in L]);s.sig=np.ones(len(s.t))
        s.fG=1.0361e-7*S['K1']**3*S['P']*(1-S['e']**2)**1.5;s.w=np.radians(S['w']);s.keep=np.ones(len(s.t),bool)
        # the giant's own slow changes: splines, wider where a crossing falls; the pair's shape between eclipses: three harmonics
        B=[]
        for q,t,_,_ in L:
            kn=S['wide'].get(str(q),S['knot']);m=s.sec==q;g=np.cumsum(np.r_[0,np.diff(s.t[m])>S.get('gap',.8)])
            for i in np.unique(g):
                x=s.t[m][g==i];a,b=x[0],x[-1];n=max(1,int(round((b-a)/kn)));h=(b-a)/n
                for c in range(-1,n+2):
                    v=np.zeros(len(s.t));idx=np.flatnonzero(m)[g==i];v[idx]=bs((x-a)/h-c);B.append(v)
        for q in np.unique(s.sec):   # a star's own waves, as a comb of sines sector by sector
            m=s.sec==q;u=s.t*m;sp=np.ptp(s.t[m])
            for lo,hi in S.get('band',[]):
                for f in np.linspace(lo,hi,int(round((hi-lo)*sp))+1):
                    for h in(np.cos,np.sin): B.append(np.where(m,h(2*np.pi*f*(s.t-s.t[m][0])),0))
        s.B0=np.array(B).T;s.tr=np.ones(len(s.t))
    NM='k lnf fb dPin tin dPo Te ecosw esinw cio cii dO R1 Ra Rb L2 la u1 us'.split()
    def phys(s,x):
        k,lf,fb,dP,tin,dPo,Te,ec,es,cio,cii,dO,R1,Ra,Rb,L2,la,u1,us=x;S=s.S;e=np.hypot(ec,es);w=np.arctan2(es,ec);io=np.arccos(cio);f=s.fG*np.exp(lf);Mp=f*(1+k)**2/np.sin(io)**3;Po=S['P']+dPo
        if S['side']=='behind':   # from the day behind to the day in front
            g=lambda nu:(lambda E:E-e*np.sin(E))(2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2)));wp=w+np.pi;Tf=Te+(g(-np.pi/2-wp)-g(np.pi/2-wp))%(2*np.pi)*Po/2/np.pi
        else: Tf=Te
        return np.array([k*Mp,Mp*(1-fb),Mp*fb,S['Pin']+dP,tin,Po,Tf,e,w,io,np.arccos(cii),dO,R1,Ra,Rb,1-L2,L2*la,L2*(1-la),u1,us])
    def model(s,x): p=s.phys(x);return (p,)+light3(p,s.t,s.ex,s.ns)
    def harm(s,p,lag): u=2*np.pi*(s.t-lag-p[4])/p[3];return np.array([f(n*u) for n in(1,2,3) for f in(np.cos,np.sin)]).T
    def basis(s,x):
        p,m,l,_=s.model(x);s.Bh=np.c_[s.B0,s.harm(p,l)];W=(1/s.sig*s.keep)[:,None];s.Q=np.linalg.qr(s.Bh*W)[0]
        c=s.Q@(s.Q.T@((s.y-s.tr*(m-1))/s.sig*s.keep));return c*s.sig
    def prior(s,x):
        S=s.S;k,lf,fb,dP,tin,dPo,Te,ec,es,cio,cii,dO,R1,Ra,Rb,L2,la,u1,us=x;q=(lf/(3*S['eK']/S['K1']))**2+(dPo/S['eP'])**2
        e0,w0=S['e'],s.w
        if e0>.05: e=np.hypot(ec,es);dw=(np.arctan2(es,ec)-w0+np.pi)%(2*np.pi)-np.pi;q+=((e-e0)/S['ee'])**2+(dw/np.radians(S['ew']))**2
        else: q+=(ec**2+es**2)/S['ee']**2
        if S.get('Rlum'): q+=(np.log(R1/S['Rlum'])/.1)**2   # the giant's size from its brightness, colour and parallax
        if S.get('dwarfs'):   # two ordinary small stars: size from weight, to 8% (Torres-like mean of middle-aged dwarfs)
            Mp=s.fG*np.exp(lf)*(1+k)**2
            for M,R_ in((Mp*(1-fb),Ra),(Mp*fb,Rb)): q+=(np.log(R_/np.interp(M,MM,MR))/.08)**2
        q+=((u1-.55)/.08)**2+((us-.33)/.1)**2;return q
    def lims(s):
        S=s.S;lo=dict(k=.2,lnf=-.15,fb=.25,dPin=-3e-5,tin=s.tin-.05,dPo=-6*S['eP'],Te=S['Te']-1.2,ecosw=-.9,esinw=-.9,cio=0,cii=-.5,dO=-3.2,R1=3,Ra=.3,Rb=.3,L2=.001,la=.02,u1=.2,us=0);hi=dict(k=2.5,lnf=.15,fb=.75,dPin=3e-5,tin=s.tin+.05,dPo=6*S['eP'],Te=S['Te']+1.2,ecosw=.9,esinw=.9,cio=.2,cii=.5,dO=3.2,R1=40,Ra=6,Rb=6,L2=.9,la=.98,u1=.9,us=.8)
        return np.array([lo[n] for n in s.NM]),np.array([hi[n] for n in s.NM])
    def way(s,w): i=s.NM.index('dO');s.LO[i],s.HI[i]=(-1.55,1.55) if w==0 else (1.6,4.7)
    def chi(s,x,full=False):
        if not full and ((x<s.LO)|(x>s.HI)).any(): return 1e99
        p,m,l,d=s.model(x);a=4.20828*(p[3]**2*(p[1]+p[2]))**(1/3)
        if not full and p[13]+p[14]>.8*a: return 1e99
        r=(s.y-s.tr*(m-1))/s.sig*s.keep;c=s.Q.T@r;r=r-s.Q@c
        if full: return p,m,l,d,r
        return np.minimum(r*r,16).sum()+s.prior(x)
    def rough(s):   # the pair's main eclipse, from the light folded
        Pn=s.S['Pin'];z=s.y-cut_hp(s.t,s.y);b=((s.t/Pn)%1*200).astype(int);v=np.array([np.median(z[b==j]) for j in range(200)]);v=np.convolve(np.r_[v[-4:],v,v[:4]],np.ones(5)/5,'same')[4:-4];j=int(v.argmin());mid=np.median(s.t);n=np.round(mid/Pn);s.tin=(n+(j+.5)/200)*Pn;s.fold=v;return s.tin
def cut_hp(t,y,w=.7):
    o=np.empty(len(t));a=np.searchsorted(t,t-w/2);b=np.searchsorted(t,t+w/2)
    for i in range(len(t)): o[i]=np.median(y[a[i]:b[i]])
    return o
def start(s,r,W,way=None):
    S=s.S;LO,HI=s.LO,s.HI;X=LO+(HI-LO)*r.random((W,len(LO)));n=s.NM.index
    def g(nm,m,sd): X[:,n(nm)]=np.clip(r.normal(m,sd,W),LO[n(nm)]+1e-9,HI[n(nm)]-1e-9)
    g('k',.8,.2);g('lnf',0,.02);g('fb',.5,.05);g('dPin',0,3e-6);g('tin',s.tin,.006);g('dPo',0,S['eP']);g('Te',S['Te'],.05);g('u1',.55,.05);g('us',.33,.05);g('R1',S['R1'],.15*S['R1']);g('Ra',S.get('Ra',1.3),.3);g('Rb',S.get('Rb',1.3),.3);g('cio',.02,.02);g('la',.5,.1);X[:,n('cio')]=abs(X[:,n('cio')]);X[:,n('L2')]=S.get('L2',.1)*np.exp(r.normal(0,.3,W));g('cii',0,.08)
    e,w=S['e'],s.w
    if e>.05: ee=r.normal(e,S['ee'],W);ww=r.normal(w,np.radians(S['ew']),W);X[:,n('ecosw')]=ee*np.cos(ww);X[:,n('esinw')]=ee*np.sin(ww)
    else: g('ecosw',0,S['ee']);g('esinw',0,S['ee'])
    X[:,n('dO')]=r.normal(0,.05,W)+np.pi*way;return X
def lone(b):   # bad points, but never a run of more than three: that would be an eclipse the model lacks
    o=b.copy();e=np.flatnonzero(np.diff(np.r_[0,b.astype(int),0]))
    for i,j in zip(e[::2],e[1::2]):
        if j-i>3: o[i:j]=0
    return o
def settle(s,x):   # the giant's slow trend, each sector's scatter and the outliers, given a model
    for _ in range(3):
        c=s.basis(x);p,m,l,d=s.model(x);s.tr=s.B0@np.linalg.lstsq(s.B0*s.keep[:,None],(s.y-(m-1)*s.tr)*s.keep,rcond=None)[0];c=s.basis(x);r=(s.y-s.tr*(m-1)-c)
        for q in np.unique(s.sec):
            i=s.sec==q;w=1.4826*np.median(abs(r[i&s.keep]));z=r[i];nb=len(z)//4*4;b=z[:nb].reshape(-1,4).mean(1);red=max(1.,1.4826*np.median(abs(b))*2/w);s.sig[i]=w*min(red,2.5);s.keep[i]=~lone(abs(z)>8*w)
    s.basis(x);return r,c
def lm(s,x,steps=40,mask=None,tol=.02):   # Gauss-Newton with damping, numerical slopes
    SC=np.array(SCALE);lam=1e-2;c0=s.chi(x);P=s.prior
    def res(v):
        p,m,l,d=s.model(v);r=(s.y-s.tr*(m-1))/s.sig*s.keep;return r-s.Q@(s.Q.T@r)
    def pg(v):   # slopes and curvature of the prior
        g=np.zeros(len(v));h=np.zeros(len(v));b=P(v)
        for i in range(len(v)):
            d=np.zeros(len(v));d[i]=SC[i];u,w=P(v+d),P(v-d);g[i]=(u-w)/2/SC[i];h[i]=max((u+w-2*b)/SC[i]**2,0)
        return g,h
    for it in range(steps):
        r0=res(x);J=np.empty((len(r0),len(x)))
        for i in range(len(x)): d=np.zeros(len(x));d[i]=SC[i];J[:,i]=(s.model(x-d)[1]-s.model(x+d)[1])*s.tr/s.sig*s.keep/2/SC[i]
        J-=s.Q@(s.Q.T@J)
        ok=abs(r0)<4;A=J[ok].T@J[ok];g=J[ok].T@r0[ok];pg_,ph=pg(x);A=A+np.diag(ph/2);g=g+pg_/2;D=np.diag(A).copy()+1e-12;gain=0
        for _ in range(8):
            v=x-np.linalg.solve(A+np.diag(D*lam),g);v=np.clip(v,s.LO+1e-9,s.HI-1e-9);c=s.chi(v)
            if c<c0: gain=c0-c;x,c0=v,c;lam=max(lam/5,1e-7);break
            lam*=6
        if gain<tol: break
    return x,c0,A
SCALE=[.004,.002,.003,2e-8,2e-4,3e-4,.002,3e-4,3e-4,3e-4,.003,.005,.03,.006,.006,.0006,.004,.02,.02]
def init(k,N0=0):
    s=Star(k);s.rough();s.LO,s.HI=s.lims();n=s.NM.index;x=(s.LO+s.HI)/2;S=s.S
    x[n('k')]=.8;x[n('fb')]=.5;x[n('tin')]=s.tin;x[n('Te')]=S['Te'];x[n('R1')]=S['R1'];x[n('Ra')]=x[n('Rb')]=1.3;x[n('L2')]=S.get('L2',.1);x[n('la')]=.5;x[n('cio')]=.01;x[n('cii')]=0;x[n('dO')]=0;x[n('dPin')]=x[n('dPo')]=x[n('lnf')]=0;x[n('ecosw')],x[n('esinw')]=S['e']*np.cos(s.w),S['e']*np.sin(s.w);x[n('u1')],x[n('us')]=.55,.33
    s.sig[:]=S.get('sig0',.0006);s.basis(x);return s
def job(a):
    k,seed,way,N=a;s=init(k);r=np.random.default_rng(seed);X=start(s,r,48,way)
    for n_ in(N//4,N//4,N//4,N//4): X,c,_=de(s,X,n_,r);settle(s,X[c.argmin()]);
    c=np.array([s.chi(x) for x in X]);return way,c.min(),X,c,s.tr,s.sig,s.keep
def job(a):
    k,seed,way=a;s=init(k);s.way(way);r=np.random.default_rng(seed);X=start(s,r,24,way);c=np.array([s.chi(x) for x in X]);O=[]
    for i in np.argsort(c)[:3]:
        s=init(k);s.way(way);x=X[i]
        for _ in range(3): x,q,A=lm(s,x,14);settle(s,x)
        s0=s.chi(x);O.append((way,s0,x,s.tr,s.sig,s.keep))
    return O
def say(s,x): return ' '.join('%s %.4f'%z for z in zip(s.NM,x))+' | M %.2f %.2f %.2f'%tuple(s.phys(x)[:3])
def mc(a):   # draws round a solution: walkers from the curvature, then differential-evolution steps for T seconds
    import time
    k,seed,g,T=a;s=init(k);s.way(g[0]);s.tr,s.sig,s.keep=g[3:];s.basis(g[2]);r=np.random.default_rng(seed);x,c,A=lm(s,g[2],4);V=np.linalg.inv(A+1e-9*np.diag(np.diag(A)));S_=np.linalg.cholesky((V+V.T)/2+1e-30*np.eye(len(x)));W=40;X=[]
    while len(X)<W:
        v=x+S_@r.normal(0,.9,len(x))
        if ((v>s.LO)&(v<s.HI)).all(): X.append(v)
        else: v=np.clip(v,s.LO+1e-6*(s.HI-s.LO),s.HI-1e-6*(s.HI-s.LO));X.append(v)
    X=np.array(X);t=time.time();O=[];C_=np.array([s.chi(v) for v in X]);acc=n=0;gam=2.38/np.sqrt(2*len(x))
    while time.time()-t<T:
        for i in range(W):
            p,q=r.choice(W,2,replace=False);f=1. if r.random()<.1 else gam*r.choice([.5,1.]);v=X[i]+f*(X[p]-X[q])*(r.random(len(x))<r.choice([1.,.5]))+S_@r.normal(0,1e-3,len(x));c=s.chi(v);n+=1
            if np.log(r.random())<(C_[i]-c)/2: X[i],C_[i]=v,c;acc+=1
        O.append(np.c_[X,C_].copy())
    return np.array(O),acc/n
def table(s,O):
    Q=[]
    for x in O:
        p=s.phys(x[:-1]);M1,Ma,Mb=p[:3];Pi,Po=p[3],p[5];e=p[7];w=p[8];A=4.20828*(Po**2*(M1+Ma+Mb))**(1/3);ni=np.array([np.sin(p[10])*np.sin(p[11]),-np.sin(p[10])*np.cos(p[11]),np.cos(p[10])]);no=np.array([0,-np.sin(p[9]),np.cos(p[9])])
        rf,rb=A*(1-e*e)/(1-e*np.sin(w)),A*(1-e*e)/(1+e*np.sin(w))   # distance with the pair in front, behind
        ja,jb,j1=p[16]/p[13]**2,p[17]/p[14]**2,p[15]/p[12]**2
        Q.append(dict(giant_msun=M1,a_msun=Ma,b_msun=Mb,giant_rsun=p[12],a_rsun=p[13],b_rsun=p[14],ratio=x[0],giant_light=p[15],a_light=p[16],b_light=p[17],a_over_giant_surface=ja/j1,b_over_giant_surface=jb/j1,logg_giant=4.438+np.log10(M1/p[12]**2),logg_a=4.438+np.log10(Ma/p[13]**2),logg_b=4.438+np.log10(Mb/p[14]**2),wide_tilt=np.degrees(p[9]),pair_tilt=np.degrees(p[10]),lean=np.degrees(np.arccos(np.clip(ni@no,-1,1))),impact_front=rf*np.cos(p[9])/p[12],impact_behind=rb*np.cos(p[9])/p[12],e=e,ecosw=x[7],esinw=x[8],P_wide=Po,P_pair=p[3],T_pair=p[4],T_front=p[6]))
    return Q
def say(s,x): return ' '.join('%s %.4f'%z for z in zip(s.NM,x))+' | M %.2f %.2f %.2f'%tuple(s.phys(x)[:3])
if __name__=='__main__':
    import time,pickle
    k=sys.argv[1];m=sys.argv[2];t0=time.time()
    if m=='lm':
        N=int(sys.argv[3])
        with Pool(4) as p: G=[x for g in p.map(job,[(k,i,i%2) for i in range(N)],chunksize=1) for x in g]
        s=init(k);G.sort(key=lambda g:g[1]);pickle.dump(G,open(C+k+'-lm.pkl','wb'));print(k,'points',len(s.t),'time %.0f'%(time.time()-t0))
        for w in(0,1):
            for g in [g for g in G if g[0]==w][:3]: print('way',g[0],'chi2 %.1f'%g[1],say(s,g[2]),'sig',{int(q):round(float(g[4][s.sec==q][0])*1e3,2) for q in np.unique(s.sec)},'out',int((~g[5]).sum()))
    else:
        T=float(sys.argv[3]);w=int(sys.argv[4]);G=[g for g in pickle.load(open(C+k+'-lm.pkl','rb')) if g[0]==w]
        with Pool(4) as p: R_=p.map(mc,[(k,i,G[0],T) for i in range(4)])
        s=init(k);s.way(w);n=min(len(r[0]) for r in R_);Z=np.array([r[0][n//3:n] for r in R_]);mid=np.median(Z,(1,2));sd=Z.std((1,2)).mean(0);O=Z.reshape(-1,Z.shape[-1]);b=O[O[:,-1].argmin()];D=table(s,O[::max(1,len(O)//4000)])
        print(k,'way',w,'steps',n,'taken',[round(r[1],2) for r in R_],'best chi2 %.1f'%b[-1],'worst drift between chains, in sigma %.2f'%(np.ptp(mid,0)/sd).max());print(say(s,b[:-1]))
        for q in D[0]: v=np.array([d[q] for d in D]);lo,me,hi=np.percentile(v,[16,50,84]);print('  %-22s %.5f  (%.5f to %.5f)'%(q,me,lo,hi) if q[:2] in('P_','T_') else '  %-22s %.4f  (%.4f to %.4f)'%(q,me,lo,hi))
        pickle.dump((w,b,O[::max(1,len(O)//4000)],G[0]),open(C+k+'-mc%d.pkl'%w,'wb'))
