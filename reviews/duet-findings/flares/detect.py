"""Flares in the 200-s QLP light of the stars in pool.csv. Each sector: a running median and, below 4.5 d, the star's own fold are divided out, then a 0.3-d running median;
an event is three or more points in a row over 3 sigma with one over 6 (6 times the plain scatter of the 40 points on either side too, and no gap within 12 points). The same search on the inverted light is the control. The phase runs from the sector's deepest minimum.
Run from the repository root:  python3 reviews/duet-findings/flares/detect.py   (network, 6 min on 4 cores; writes ~/.cache/duet-flares/qlp.pkl)"""
import os;os.environ["OMP_NUM_THREADS"]="1"
import numpy as np,pandas as pd,io,time,sys,pickle,urllib.request,urllib.error,warnings
from scipy.ndimage import median_filter
from astropy.io import fits
H=os.path.dirname(os.path.abspath(__file__));CACHE=os.path.expanduser('~/.cache/duet-flares');os.makedirs(CACHE,exist_ok=True)
warnings.filterwarnings('ignore')
B='https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/'
def get(tic,s):
    t=f'{int(tic):016d}'
    for v in (('v02','v01') if 74<=s<=79 else ('v01','v02')):
        for k in range(4):
            try: return urllib.request.urlopen(f'{B}s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_{v}_llc.fits',timeout=40).read()
            except urllib.error.HTTPError as e:
                if e.code in(403,404): break
            except Exception: time.sleep(1+k)
def load(b):
    d=fits.open(io.BytesIO(b))[1].data;q=d['QUALITY'];t=d['TIME'];f=d['SAP_FLUX'].astype(float)
    ok=np.isfinite(t)&np.isfinite(f)&((q&~4096)==0)&(f>0)
    c=[n for n in('SAP_X','SAP_Y','SAP_BKG')]
    return (t[ok],f[ok],*[np.asarray(d[n][ok],float) for n in c])
def segs(t,g=.3): i=np.r_[0,np.where(np.diff(t)>g)[0]+1,len(t)];return list(zip(i[:-1],i[1:]))
def med(t,f,w,dt):
    o=np.empty_like(f)
    for a,b in segs(t): o[a:b]=median_filter(f[a:b],max(3,min(int(w/dt),b-a))|1,mode='nearest')
    return o
def flat(t,f,P):
    """residual light, phase of the deepest minimum, the fold"""
    f=f/np.median(f);dt=np.median(np.diff(t));n=80 if P>1 else 50
    L=med(t,f,min(1.5*P,2.) if P<3 else 1.,dt);g=f/L
    ph=((t-t[0])/P)%1;b=(ph*n).astype(int);T=np.array([np.median(g[b==k]) if (b==k).sum()>2 else np.nan for k in range(n)]);k=np.isfinite(T)
    i=np.nanargmin(T);T0=t[0]+(i+.5)/n*P;dep=1-T[i];cov=k.mean()
    if P<4.5 and cov>.8:
        x=(np.arange(n)+.5)/n;tm=np.interp(ph,x[k],T[k],period=1);h=f/tm
    else: h=f
    r=h/med(t,h,.3,dt)-1
    return r,T0,dep,cov,dt,T
def events(t,r,X,Y,K,P,T0,sign=1,sn=6,lo=3,nmin=3):
    z=r*sign;sg=1.4826*np.median(np.abs(z));ev=[]
    if not sg>0: return sg,ev
    # a local scatter too, so that noisy stretches do not fire
    ls=1.4826*median_filter(np.abs(z),int(1/np.median(np.diff(t)))|1,mode='nearest');u=z/np.maximum(sg,ls)
    for a,b in segs(t,.05):
        h=np.r_[False,u[a:b]>lo,False];st=np.where(h[1:]&~h[:-1])[0];en=np.where(~h[1:]&h[:-1])[0]
        for i,j in zip(st,en):
            if j-i<nmin or i<6 or j>b-a-6: continue
            k=np.arange(a+i,a+j);p=k[np.argmax(u[k])]
            if u[p]<sn: continue
            w=np.r_[max(a,a+i-40):a+i-1,a+j+1:min(b,a+j+41)]                       # light on both sides, and quiet: no gap edges or noisy patches
            if i<12 or b-a-j<12 or z[p]<6*np.std(z[w]) or np.std(z[w])>2.5*sg: continue
            c=np.r_[max(a,a+i-12):a+i-1,a+j+1:min(b,a+j+13)]
            sx=np.median(np.abs(np.diff(X[c])))+1e-4;sy=np.median(np.abs(np.diff(Y[c])))+1e-4
            ev.append((t[p],((t[p]-T0)/P)%1,z[p],u[p],j-i,p-k[0],k[-1]-p,np.trapezoid(z[k],t[k])*86400,np.hypot((X[p]-np.median(X[c]))/sx,(Y[p]-np.median(Y[c]))/sy),np.hypot(X[p]-np.median(X[c]),Y[p]-np.median(Y[c])),(K[p]-np.median(K[c]))/(1.4826*np.median(np.abs(K[c]-np.median(K[c])))+1e-9)))
    return sg,ev
def star(a):
    tic,P,secs=a;E=[];M=[]
    for s in secs:
        b=get(tic,s)
        if b is None: continue
        try: t,f,X,Y,K=load(b)
        except Exception: continue
        if len(t)<2000: continue
        r,T0,dep,cov,dt,T=flat(t,f,P);sg,e=events(t,r,X,Y,K,P,T0);sg,n=events(t,r,X,Y,K,P,T0,-1)
        M.append((tic,s,P,T0,dep,cov,sg,len(t),np.histogram(((t-T0)/P)%1,20,(0,1))[0],T,np.median(f)));E+=[(tic,s,1)+x for x in e]+[(tic,s,-1)+x for x in n]
    return M,E
if __name__=='__main__':
    from multiprocessing import Pool
    D=pd.read_csv(os.path.join(H,'pool.csv'))
    t0=time.time();J=[(r.tic,r.P,[int(x) for x in r.secs.split()]) for r in D.itertuples()]
    with Pool(16) as p: R=p.map(star,J,chunksize=2)
    pickle.dump(R,open(os.path.join(CACHE,'qlp.pkl'),'wb'));print(len(J),sum(len(r[0]) for r in R),sum(len(r[1]) for r in R),time.time()-t0)
