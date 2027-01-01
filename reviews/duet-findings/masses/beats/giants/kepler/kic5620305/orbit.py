"""KIC 5620305: every wave of the hidden vibrating star over Kepler's four years on one clock, and the whole orbit from the beats alone.
python3 orbit.py fetch     Kepler's long-cadence light (network, seconds) -> ~/.cache/duet-kic5620305/
python3 orbit.py fit       60 waves, those above Kepler's folding frequency at their true pitch -> orbit.npz (1 min)
python3 orbit.py errors    the orbit again without each twelfth of the time, and with half the waves -> orbit-errors.npz (2 min)"""
import os;os.environ.setdefault('OMP_NUM_THREADS','4')
import sys,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__))+'/';C=os.path.expanduser('~/.cache/duet-kic5620305/');os.makedirs(C,exist_ok=True);K=5620305;ID='2053495985311146880'
def mad(x): return 1.4826*np.median(abs(x-np.median(x)))
def hp(t,y,w):
    a=np.searchsorted(t,t-w/2);b=np.searchsorted(t,t+w/2);o=y.copy()
    for _ in range(3): c=np.r_[0,np.cumsum(o)];m=(c[b]-c[a])/(b-a);s=mad(y-m);o=np.clip(y,m-3*s,m+3*s)
    return y-m
def load(k,w=.32):
    z=np.load(C+'light/%d.npz'%k);t=z['t'];y=z['y'];Y=np.zeros(len(t));e=np.zeros(len(t),bool);b=np.r_[0,np.flatnonzero((np.diff(t)>.4)|(np.diff(z['q'])!=0))+1,len(t)]
    for i,j in zip(b[:-1],b[1:]):
        if j-i<60: e[i:j]=1;continue
        h=hp(t[i:j],y[i:j],w);sg=mad(h);e[i:j]|=abs(h)>6*sg;Y[i:j]=h;e[i:i+7]=1;e[j-7:j]=1
    return t[~e],Y[~e]
def zorb(t,P,tp,e,w,a=1.):   # distance behind the centre of mass over a sin i (giant)
    M=2*np.pi*(t-tp)/P;E=M+0.
    for _ in range(50): E=E-(E-e*np.sin(E)-M)/(1-e*np.cos(E))
    nu=2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2));return a*(1-e*e)/(1+e*np.cos(nu))*np.sin(nu+w)
np.set_printoptions(legacy='1.25');DT=.005
def spec(x,Y,pad=4):   # fast spectrum of Y at times x
    n=2**int(np.ceil(np.log2(np.ptp(x)*pad/DT)));u=(x-x[0])/DT;i=u.astype(int);r=u-i;a=np.bincount(i,Y*(1-r),n)+np.bincount(i+1,Y*r,n);return np.fft.rfftfreq(n,DT),np.fft.rfft(a)*2/len(x)
def solve(x,Y,f):   # linear fit of all waves, normal equations by blocks
    A=np.empty((len(x),2*len(f)));p=2*np.pi*np.outer(x-x.mean(),f);A[:,::2]=np.cos(p);A[:,1::2]=np.sin(p);N=A.T@A;b=A.T@Y;c=np.linalg.solve(N,b);return c,A,N
def refine(x,Y,f,it=3):   # frequencies too
    f=f.copy()
    for _ in range(it):
        c,A,N=solve(x,Y,f);r=Y-A@c;tt=(x-x.mean())*2*np.pi;D=(-A[:,1::2]*c[::2]+A[:,::2]*c[1::2])*tt[:,None];J=np.c_[A,D];NN=J.T@J;d=np.linalg.solve(NN+1e-10*np.diag(np.diag(NN)),J.T@r);df=d[2*len(f):];f+=np.clip(df,-2e-4,2e-4)
    c,A,N=solve(x,Y,f);return f,c,Y-A@c
def extract(x,Y,n,lo=3.5,hi=float(os.environ.get('HI',48.5)),stop=5.):
    f=np.array([]);r=Y.copy();
    while len(f)<n:
        F,S=spec(x,r);P=abs(S);g=(F>lo)&(F<hi);new=[]
        # local noise
        m=int(.5/F[1]);P2=P.copy();med=np.array([np.median(P[q:q+m]) for q in range(0,len(P)-m,m)]);ns=np.interp(np.arange(len(P)),(np.arange(len(med))+.5)*m,med)*1.06
        Q=np.where(g,P/ns,0)
        for _ in range(8 if len(f)>=8 else 1):
            j=int(Q.argmax())
            if Q[j]<stop: break
            new.append(F[j]);Q[abs(F-F[j])<3/np.ptp(x)]=0
            if Q.max()<.5*(P[j]/ns[j]): break
        if not new: break
        f=np.r_[f,new];f,c,r=refine(x,Y,f,2)
        k=np.ones(len(f),bool)   # merge twins
        o=np.argsort(f)
        for a,b in zip(o[:-1],o[1:]):
            if f[b]-f[a]<.5/np.ptp(x): k[b]=0
        if not k.all(): f=f[k];f,c,r=refine(x,Y,f,1);
        if not k.all() and len(new)==1: break
    return f[:n],*refine(x,Y,f[:n],3)[1:]
LIM=np.array([40,15,.05,.05,20])
def nlls(t,Y,f,p,free=(1,1,1,1,1),it=6,w=None):
    """p = [a2 sin i (s), P, e cos w, e sin w, tp-ish T0 (mean longitude zero)]; the partner is nearer by a*zorb (giant's w)"""
    f=f.copy();p=np.array(p,float);fr=np.flatnonzero(free)
    def tau(p):
        a,P,ec,es,T=p;e=np.hypot(ec,es);w_=np.arctan2(es,ec);tp=T+w_/2/np.pi*P;return a/86400*zorb(t,P,tp,e,w_)
    h=np.array([1,.02,1e-4,1e-4,.02]);tm=t.mean();hist=[]
    W=np.ones(len(t)) if w is None else w;sw=np.sqrt(W)
    for q in range(it):
        x=t+tau(p);ph=2*np.pi*np.outer(x-tm,f);C=np.cos(ph)*sw[:,None];S=np.sin(ph)*sw[:,None];A=np.c_[C,S];n=len(f);y=Y*sw;c=np.linalg.solve(A.T@A,A.T@y);r=y-A@c;hist.append((r**2).sum())
        g=(-S*c[:n]+C*c[n:])*2*np.pi;D=g*(x-tm)[:,None];dYdx=(g*f).sum(1);O=np.array([(tau(p+h*(np.arange(5)==i))-tau(p-h*(np.arange(5)==i)))/2/h[i]*dYdx for i in fr]).T
        J=np.c_[A,D,O];sc=np.sqrt((J**2).sum(0));J/=sc;N=J.T@J+1e-12*np.eye(J.shape[1]);d=np.linalg.solve(N,J.T@r)/sc;f+=np.clip(d[2*n:3*n],-1e-4,1e-4);st=d[3*n:]*min(1,1/np.max(abs(d[3*n:])/(LIM[fr])));p[fr]+=st
    V=np.linalg.inv(N)/np.outer(sc,sc);s2=(r**2).sum()/(len(t)-J.shape[1]);return p,V[3*n:,3*n:]*s2,f,c,r/sw,hist
def fit(k=K,sid=ID,n=60,k0=1.3):
    t2=pd.read_csv(H+'../../weights/dr4-rows.csv',dtype={'source_id':str});o=t2[(t2.source_id==sid)&t2.semi_amplitude_primary.notna()].iloc[0]
    t,Y=load(k);e,w=o.eccentricity,np.radians(o.arg_periastron);a1=o.semi_amplitude_primary*o.period*86400*np.sqrt(1-e*e)/2/np.pi/299792.458;P=o.period;tp=o.t_periastron+936.875
    p=[a1*k0,P,e*np.cos(w),e*np.sin(w),tp-w/2/np.pi*P]
    f,c,r=extract(t+k0*a1/86400*zorb(t,P,tp,e,w),Y,min(n,20));p,V,f,c,r,h=nlls(t,Y,f,p);print(np.round(h,8))
    def x_(p): a,P,ec,es,T=p;ee=np.hypot(ec,es);w_=np.arctan2(es,ec);return a/86400*zorb(t,P,T+w_/2/np.pi*P,ee,w_)
    f,c,r=extract(t+x_(p),Y,n);p,V,f,c,r,h=nlls(t,Y,f,p);s=np.sqrt(np.diag(V));print(np.round(h,8),len(f))
    def show(p,s,l): print(l,'a2 sin i %.2f +- %.2f s; P %.2f +- %.2f; ecosw %.4f +- %.4f esinw %.4f +- %.4f; T %.2f +- %.2f; e %.4f w %.2f'%(*np.ravel(np.c_[p,s]),np.hypot(p[2],p[3]),np.degrees(np.arctan2(p[3],p[2]))%360),'left %.0f ppm'%(r.std()*1e6))
    show([a1*k0,P,e*np.cos(w),e*np.sin(w),tp-w/2/np.pi*P],[0]*5,'gaia (a = k a1)');print('Gaia errors P %.2f e %.4f w %.2f tp %.2f'%(o.period_error,o.eccentricity_error,o.arg_periastron_error,o.t_periastron_error));show(p,s,'all free')
    F,S=spec(t+x_(p),r);P2=abs(S)**2;g=(F>8)&(F<24);print('noise power at the waves over white: %.2f'%(P2[g].mean()/(4*r.var()/len(r))))
    amp=np.hypot(c[:len(f)],c[len(f):])*1e6;i=np.argsort(-amp);print(np.c_[f[i],amp[i]][:60].round(3).tolist())
    np.savez(H+'orbit.npz',p=p,V=V,f=f,c=c)
def one(i):
    z=np.load(H+'orbit.npz');t,Y=load(K);f,p=z['f'],z['p'];b=np.linspace(t[0],t[-1]+.01,13)
    if i<12: g=~((t>=b[i])&(t<b[i+1]));return nlls(t[g],Y[g],f,p,it=3)[0]
    # only some waves swing freely: the others taken out with the whole fit
    n=len(f);c=z['c'];sel=np.random.default_rng(i).permutation(n)<n//2;e=np.hypot(p[2],p[3]);w=np.arctan2(p[3],p[2]);x=t+p[0]/86400*zorb(t,p[1],p[4]+w/2/np.pi*p[1],e,w);tm=t.mean();ph=2*np.pi*np.outer(x-tm,f[~sel]);r=Y-np.cos(ph)@c[:n][~sel]-np.sin(ph)@c[n:][~sel];return nlls(t,r,f[sel],p,it=4)[0]
if __name__=='__main__':
    if sys.argv[1]=='fetch':
        import urllib.request,re;sys.path[:0]=[H+'..'];s='%09d'%K;x=urllib.request.urlopen('https://stpubdata.s3.amazonaws.com/?list-type=2&prefix=kepler/public/lightcurves/%s/%s/'%(s[:4],s)).read().decode();open(C+'llc.txt','w').write('\n'.join(re.findall(r'<Key>kepler/public/([^<]*_llc\.fits)',x)));os.chdir(C);import fetch;print(fetch.one((K,K)))
    if sys.argv[1]=='fit': fit()
    if sys.argv[1]=='errors':
        from multiprocessing import Pool
        z=np.load(H+'orbit.npz');p=z['p']
        with Pool(4) as q: R=np.array(q.map(one,range(20),chunksize=1))
        J=R[:12];Q=11/12*(J-J.mean(0)).T@(J-J.mean(0));np.savez(H+'orbit-errors.npz',p=p,C=Q,V=z['V']);print('swing (s), P, e cos w, e sin w, T');print('best',p.round(4),'\nfit errors',np.sqrt(np.diag(z['V'])).round(4),'\nleaving out each twelfth',np.sqrt(np.diag(Q)).round(4),'\nhalf the waves, scatter',R[12:].std(0).round(4))
