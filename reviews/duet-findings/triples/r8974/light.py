"""R8974 (TIC 277981491): light from TESS's full-frame cubes and a time for every eclipse -> times.csv.
  python3 light.py      cutouts to ~/.cache/duet-r8974 (a few minutes, needs network and tess-point), then the times"""
import os,sys,numpy as np,time
H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[H+'/../../ffi-pixels',H+'/../../novelty'];C=os.path.expanduser('~/.cache/duet-r8974/');os.makedirs(C,exist_ok=True)
from concurrent.futures import ThreadPoolExecutor
import ffi_wcs as W,tess_cube as TC
from tess_stars2px import tess_stars2px_function_entry as X
S={277981491:(104.10854912,-78.32286757)}
def one(a):
    tic,s=a;ra,de=S[tic]
    try:
        try: L=[l for l in W.locate(s,ra,de)]
        except Exception: L=[]
        o=X(tic,ra,de,trySector=s)
        if not L or not np.isfinite(L[0][2]): L=[(int(o[4][0]),int(o[5][0]),float(o[6][0])-1,float(o[7][0])-1)] if len(o[3]) and o[3][0]==s else []
        if not L: return tic,s,None
        cam,ccd,col,r=L[0];r0,c0=int(round(r))-6,int(round(col))-6;d=TC.cached_cutout(s,cam,ccd,r0,c0,13,f'cl{tic}')
        np.savez_compressed(C+f'{tic}-{s}.npz',t=(d['TSTART']+d['TSTOP'])/2,q=d.get('DQUALITY',d.get('QUALITY')),f=d['flux'].astype(np.float32),r=r-r0,c=col-c0);return tic,s,'ok'
    except Exception as e: return tic,s,repr(e)[:90]
J=[]
for tic,(ra,de) in S.items():
    o=X(tic,ra,de);J+=[(tic,int(s)) for s in o[3] if s<112]
J=[j for j in J if not os.path.exists(C+f'{j[0]}-{j[1]}.npz')];print(len(J),J,flush=True)
with ThreadPoolExecutor(8) as p:
    for r in p.map(one,J): print(r,round(time.process_time()),flush=True)
def lc(tic,s,rad=1.6):
    d=np.load(C+f'{tic}-{s}.npz');f=d['f'].astype(float);t=d['t'];k=(d['q']==0)&np.isfinite(f).all(axis=(0,1));f,t=f[:,:,k],t[k]
    y,x=np.mgrid[:13,:13];R=np.hypot(y-d['r'],x-d['c']);M=np.median(f,2);lo=(R>=2.5)&(M<=np.percentile(M[R>=2.5],35));bg=np.median(f[lo],axis=0);z=(f-bg)[R<=rad].sum(0)
    g=(bg<np.median(bg)+6*1.4826*np.median(abs(bg-np.median(bg)))+30);return t[g],z[g]/np.median(z[g]),np.median(z)
def flat(t,z,ph=None,W=.75):
    # running median trend of window W d, two passes with dips masked
    w=np.ones(len(t),bool);o=np.empty(len(t))
    for it in range(2):
        for i in range(len(t)):
            a,b=np.searchsorted(t,[t[i]-W,t[i]+W]);q=w[a:b];o[i]=np.median(z[a:b][q]) if q.sum()>5 else np.nan
        r=z/o;s=1.4826*np.nanmedian(abs(r-np.nanmedian(r)));w=r>1-2.5*s
    return z/o
import glob,re,csv
P=5.6193694;T=1657.16513;O=[]
from scipy.optimize import minimize_scalar
def shape(u,W): q=np.clip((W-abs(u))/(W*.55),0,1);return q
# two passes: template width first, then per-eclipse time
E=[]
for s in sorted(int(re.search(r'-(\d+).npz',g)[1]) for g in glob.glob(C+'277981491-*.npz')):
    t,z,m=lc(277981491,s);r=flat(t,z);dt=np.median(np.diff(t))
    for h in(0,1):
        for k in range(int(np.ceil((t[0]-T)/P-h/2)),int((t[-1]-T)/P-h/2)+1):
            c=T+(k+h/2)*P;w=(abs(t-c)<.4)&np.isfinite(r)
            if w.sum()<.6*.8/dt: continue
            E.append((s,h,k,c,t[w]-c,r[w],dt))
def fit(x,y,c0,W,dt):
    sub=(np.arange(5)-2)/5*dt if dt>.01 else np.zeros(1)
    q=np.mean([shape(x-c0+a,W) for a in sub],0);A=np.c_[np.ones(len(x)),x,-q];p=np.linalg.lstsq(A,y,rcond=None)[0];return ((y-A@p)**2).sum(),p[2],abs(x-c0)
W=.05;w=csv.writer(open(H+'/times.csv','w'),lineterminator='\n');w.writerow('sector kind n btjd err depth derr'.split())
for s,h,k,c,x,y,dt in E:
    n=np.std(np.diff(y))/2**.5;g=np.arange(-.05,.0651,.0005);v=np.array([(lambda a:(a[0]/n**2,a[1]))(fit(x,y,a,W,dt)) for a in g]);i=v[:,0].argmin();q=v[:,0]-v[i,0];b=q<1.;er=max(np.ptp(g[b])/2,.0007)
    core=abs(x-g[i])<W*.8
    if core.sum()<.6*W*1.6/dt or v[i,1]<4*n/np.sqrt(max(core.sum(),1)) or i in(0,len(g)-1) or er>.012: continue
    w.writerow([s,h,k,round(c+g[i],5),round(er,5),round(v[i,1],4),round(n/np.sqrt(core.sum()),4)])
