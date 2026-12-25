"""The hump of solar-like oscillations in a giant's TESS light.  Eclipses are cut out, each sector is flattened with a 0.55-d Gaussian and its power averaged over a star's sectors.  At 70 trial nu_max (12-240 uHz) the spectrum is fitted with white noise, a red slope, granulation and
a Gaussian hump whose shapes and sizes are tied to nu_max (Kallinger et al. 2014, Mosser et al. 2012); 'amp' is the hump's power over the one expected, D the gain in 2 ln L over no hump.  numax_near, D_near and amp_near: the best within a factor 0.70-2.6 of the Gaia radius's nu_max.
Run from the repository root:  python3 reviews/duet-findings/masses/oscillations/osc.py giants|controls   (writes <name>-osc.csv; 15 and 30 s)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,pickle,collections,numpy as np,pandas as pd
from multiprocessing import Pool
from scipy.ndimage import gaussian_filter1d as gf
from scipy.optimize import nnls
H=os.path.dirname(os.path.abspath(__file__));D=os.path.join(H,'..','..');K=os.path.expanduser('~/.cache/duet-osc');os.makedirs(K,exist_ok=True)
DAY=86400.;ED=[8.]
while ED[-1]<265: ED.append(ED[-1]+max(.9,.03*ED[-1]))
ED=np.array(ED);FC=(ED[1:]+ED[:-1])/2;NU=np.geomspace(12,240,70)
def clean(t,f,dt,mask):
    n=dt/DAY;i=np.round((t-t[0])/n).astype(int);N=i[-1]+1;x=np.zeros(N);w=np.zeros(N);x[i]=f;w[i]=(~mask)
    # cut 0.35 d beside gaps over 0.4 d (scattered light)
    g=np.flatnonzero(np.diff(t)>.4);tt=t[0]+np.arange(N)*n
    for e in [t[0],t[-1],*t[g],*t[g+1]]: w[np.abs(tt-e)<.2]=0
    for it in range(4):
        s=.55/n;b=gf(x*w,s,mode='constant');c=gf(w,s,mode='constant');y=np.where(w>0,x/np.where(c>.15,b/np.maximum(c,1e-9),np.nan)-1,0);bad=~np.isfinite(y);w[bad]=0;y[bad]=0
        if w.sum()<150: return None
        sd=1.4826*np.median(np.abs(y[w>0]));k=(np.abs(y)>4.5*sd)&(w>0)
        if not k.any(): break
        w[k]=0
    return y*1e6*(w>0),w
def psd(y,w,dt):
    M=int(round(60*DAY/dt));y=y-(y.sum()/w.sum())*w;F=np.abs(np.fft.rfft(y,M))**2*2*dt/w.sum()*1e-6;fr=np.arange(len(F))/(M*dt)*1e6;b=np.digitize(fr,ED)-1;k=(b>=0)&(b<len(FC));return np.bincount(b[k],F[k],len(FC))/np.bincount(b[k],minlength=len(FC)),w.sum()*dt/DAY
def spectra(L,mk):
    G=collections.defaultdict(list)
    for sec,cam,dt,t,f in L:
        c=clean(t,f.astype(float),dt,mk(t))
        if c is None or c[1].sum()*dt/DAY<8: continue
        p,T=psd(*c,dt);G[dt].append((sec,p,T,np.median(p[FC>200])))
    O={}
    for dt,v in G.items():
        hi=np.array([x[3] for x in v]);k=hi<4*hi.min();p=np.array([x[1] for x in v])[k];T=np.array([x[2] for x in v])[k];s=[x[0] for x,j in zip(v,k) if j]
        w=T/np.array([np.median(q) for q in p]);O[dt]=(np.average(p,axis=0,weights=w),1/( (w/w.sum())**2/ (T*DAY*1e-6) ).sum(),s)   # effective observed time in 1/uHz
    return O
def basis(nm,dt):
    at=np.sinc(FC*1e-6*dt)**2;a=3382*nm**-.609*.85;g=0
    for b in(.317*nm**.970,.948*nm**.992): g=g+2*np.sqrt(2)/np.pi*a*a/b/(1+(FC/b)**4)
    return at*g,at*2.03e7*nm**-2.38*.72*np.exp(-(FC-nm)**2/2/(.66*nm**.88/2.355)**2)
def fit(O,nm,osc=True):
    X=[];Y=[];K_=[];ds=list(O)
    for j,dt in enumerate(ds):
        p,T,s=O[dt];g,h=basis(nm,dt);W=np.zeros((len(FC),len(ds)*2));W[:,2*j]=1;W[:,2*j+1]=(FC/10)**-3.;X.append(np.c_[W,g]+0. if not osc else np.c_[W,g,h]);Y.append(p);K_.append(T*np.diff(ED))
    X,Y,K_=np.vstack(X),np.concatenate(Y),np.concatenate(K_);m=Y.copy()
    for it in range(12):
        c,_=nnls(X*(np.sqrt(K_)/m)[:,None],Y*np.sqrt(K_)/m);m2=np.maximum(X@c,1e-3*np.median(Y))
        if np.max(np.abs(m2/m-1))<1e-3: m=m2;break
        m=np.sqrt(m*m2) if it<3 else m2
    I=None
    if osc: J=(X*(np.sqrt(K_)/m)[:,None]);q=c>0;q[-1]=True;I=np.sqrt(np.linalg.pinv(J[:,q].T@J[:,q])[-1,-1])
    return 2*(K_*(np.log(m)+Y/m)).sum(),c,I
def scan(O):
    r=[]
    for nm in NU:
        a=fit(O,nm)
        r.append((a[0],a[1][-1],a[2],a[1][-2]))
    r=np.array(r);n0=min(fit(O,nm,False)[0] for nm in NU[::3]);i=np.argmin(r[:,0]);return n0-r[:,0],r
def one(a):
    tic,L,(P,T0,dur,ps),ng=a
    def mk(t):
        if T0!=T0: return np.zeros(len(t),bool)
        h=(.58*dur/24 if dur==dur else .03*P);p=((t-T0)/P+.5)%1-.5;s=ps if ps==ps else .5;m=(np.abs(p)*P<h)|(np.abs((p-s+.5)%1-.5)*P<h*(1 if ps==ps else 1.4));return m
    try: O=spectra(L,mk)
    except Exception as e: return (tic,)+(np.nan,)*9
    if not O: return (tic,)+(np.nan,)*9
    D,r=scan(O);i=np.argmax(D);n=fit(O,ng) if ng==ng and 8<ng<260 else None
    k=(np.log(NU/ng)>-.35)&(np.log(NU/ng)<.95) if ng==ng else np.zeros(len(NU),bool);j=np.flatnonzero(k)[np.argmax(D[k])] if k.any() else -1
    return tic,sum(len(v[2]) for v in O.values()),min(np.median(v[0][FC>200]) for v in O.values()),NU[i],D[i],r[i,1],r[i,2],(NU[j] if j>=0 else np.nan),(D[j] if j>=0 else np.nan),(r[j,1] if j>=0 else np.nan)
COLS='tic nsec white numax D amp amp_err numax_near D_near amp_near'.split()
def lights(n):
    D=collections.defaultdict(list)
    for x in pickle.load(open(os.path.join(K,n+'.pkl'),'rb')): D[x[0]].append(x[1:])
    return D
def stars(n): return pd.read_csv(os.path.join(H,n+'.csv')).drop_duplicates('tic').set_index('tic')
if __name__=='__main__':
    D=lights(sys.argv[1]);s=stars(sys.argv[1]);J=[(t,v,tuple(s.loc[t,['P','T0','dur','ps']]) if 'T0' in s else (np.nan,)*4,s.numax[t]) for t,v in D.items()]
    with Pool(4) as p: R=p.map(one,J,chunksize=4)
    pd.DataFrame(R,columns=COLS).round(3).to_csv(os.path.join(H,sys.argv[1]+'-osc.csv'),index=False)
