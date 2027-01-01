"""The height of a passing box of light, three lengths a star, at every hour of every sector of the stars that do not eclipse -> ~/.cache/duet-quietlight/scan-<lc|lc1>.pkl
python3 scan.py lc; python3 scan.py lc1     after stars.py and ../../circumbinary/raw-search/light.py (plan and run, new and old, with $ROWS and $LIGHT set to each of the two caches); INJECT=1 puts a white dwarf's lens into every star first (scan-...-inj.pkl)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,glob,pickle,ctypes,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__))+'/';R=H+'../../';C=os.path.expanduser('~/.cache/duet-quietlight/');LC=os.path.expanduser('~/.cache/duet-lenslight/');os.environ.setdefault('ROWS',C+'rows.csv')
sys.path[:0]=[R+'circumbinary/raw-search',R+'triples/tipping',R+'ffi-pixels',R+'novelty'];import long as L,dips as DD
so=os.path.expanduser('~/.cache/box.so')
if not os.path.exists(so): os.system(f'gcc -O3 -march=native -ffast-math -fno-finite-math-only -shared -fPIC {H}box.c -o {so} -lm')
Z_=ctypes.CDLL(so).box;dp=ctypes.POINTER(ctypes.c_double);P_=lambda a:a.ctypes.data_as(dp)
def box(t,f,T,W,dt,g,ord):
    y=np.empty(len(g));e=np.empty(len(g));t,f,g=[np.ascontiguousarray(v,float) for v in(t,f,g)];Z_(P_(t),P_(f),len(t),ctypes.c_double(T),ctypes.c_double(W),ctypes.c_double(dt),ctypes.c_int(ord),P_(g),len(g),P_(y),P_(e));return y,e
S=pd.read_csv(C+'stars.csv').set_index('row_id');S=S[(S.amp>5e-5)&(S.R1<4)&(S.period>15)];INJ=bool(os.environ.get('INJECT'));LEN=(.95,.7,.4)
rs=lambda x:1.4826*np.nanmedian(np.abs(x-np.nanmedian(x)))
yy,xx=np.mgrid[:7,:7];AP=(1.1,1.6,2.1,2.6)
def common(t,Cv,j,ok,n):
    """the way the bright stars' centres of light move together"""
    Y=np.array([v[j]-np.median(v[j]) for v in Cv.values() if v[3]>1500 and np.isfinite(v[j]).all()])
    if len(Y)<6: return np.zeros((0,len(t)))
    Y=np.clip(Y/(1.48*np.median(abs(Y),1)+1e-9)[:,None],-5,5);V=np.linalg.svd(Y[:,ok],full_matrices=False)[2];p=np.zeros((n,len(t)));p[:,ok]=V[:n];return p
def one(fn):
    try: return look(fn)
    except Exception as e: print(fn,repr(e)[:90],flush=True);return []
def look(fn):
    """each star's light in four apertures with what its CCD shares taken out (eight drifts of the light, four of the aim, the star's own sky); the aperture and the baseline (parabola or quartic) that leave the least are kept"""
    Z=dict(np.load(C+fn)) if os.path.exists(C+fn) else {};Z2=np.load(LC+fn) if os.path.exists(LC+fn) else {}
    if Z2 and Z and len(Z['t'])==len(Z2['t']): Z.update({k:Z2[k] for k in Z2.files})
    elif Z2: Z=dict(Z2)
    t=Z['t'];O=[];n=os.path.basename(fn)[:-4];s,cam,ccd=map(int,n.split('-'));Cv={};rng=np.random.default_rng(s*100+cam*10+ccd)
    for r in Z:
        if '|' in r or r in('t','cr'): continue
        xy=Z[r+'|xy'];a,b,bg,g=L.light(Z[r].astype(float),xy);m=np.median(a)
        if not m>60: continue
        d=np.hypot(xx-xy[0],yy-xy[1]);w=d<2.3;F=g[w];T=F.sum(0);Cv[r]=(a/m,b/np.median(b),bg/m,m,(F*xx[w][:,None]).sum(0)/T,(F*yy[w][:,None]).sum(0)/T,[g[d<=q].sum(0) for q in AP])
    if not Cv: return O
    P,sh,ok=L.drifts(t,Cv,4 if len(Cv)<20 else 8);P=np.vstack([P,common(t,Cv,4,ok,2),common(t,Cv,5,ok,2)]);u=(t-t.mean())/(t[-1]-t[0])*2;dt=np.median(np.diff(t));mid=np.array([t.mean()]);cr=Z['cr']
    for r,(_,_,bg,m,_,_,ap) in Cv.items():
        if r not in S.index: continue
        q=S.loc[r];bo=ok&(bg<np.median(bg)+8*rs(bg)+.05);ts=t+float(DD.lk.delay(mid,q.ra_deg,q.dec_deg)[0]-DD.lk.delay(mid,*cr)[0]);p=1.;inj=np.nan
        if bo.sum()<300: continue
        if INJ: inj=ts[rng.choice(np.flatnonzero(bo))];p=1+q.amp*(abs(ts-inj)<q.dur/48*np.sqrt(1-rng.uniform(0,.95)**2))
        A=np.c_[np.ones(len(t)),u,u*u,P.T,bg-np.median(bg)];v=[]
        for a in ap:
            md=np.median(a)
            if not md>0: v.append(None);continue
            y=L.mend(a/md*p);w=y[bo]
            for _ in range(3): c=np.linalg.lstsq(A[bo],w,rcond=None)[0];res=y[bo]-A[bo]@c;h=3*rs(res);w=A[bo]@c+np.clip(res,-h,h)
            v.append((y-A[:,3:]@c[3:])[bo]-1)
        g=np.arange(ts[0]+.2,ts[-1]-.2,1/24.);x=ts[bo];T=max(LEN[1]*q.dur,2.5)/24;best=[]
        for k in range(3):
            for od in(2,4):
                if v[k] is not None: best.append((rs(box(x,v[k],T,max(.9*T,.6),dt,g,od)[0])*(1.25 if od==2 else 1),k,od))
        best=[z for z in best if z[0]==z[0]]
        if not best: continue
        _,k,od=min(best);k2=3 if k<2 else 1;rec=[]
        if v[k2] is None: continue
        for l in LEN:
            T=max(l*q.dur,2.5)/24;W=max(.9*T,.6);y1,e1=box(x,v[k],T,W,dt,g,od);y2,_=box(x,v[k2],T,W,dt,g,od);bb,_=box(x,bg[bo]-np.median(bg),T,W,dt,g,od);rec.append([z.astype('f4') for z in(y1,e1,y2,bb)])
        O.append((r,s,n,g[0],len(g),m,inj,np.array(rec)))
    return O
if __name__=='__main__':
    sub=sys.argv[1];F=sorted({sub+'/'+os.path.basename(f) for c in(C,LC) for f in glob.glob(c+sub+'/*.npz') if 'tmp' not in f})
    with Pool(4) as p: X=[x for v in p.imap_unordered(one,F,chunksize=2) for x in v]
    pickle.dump(X,open(C+f'scan-{sub}{"-inj" if INJ else ""}.pkl','wb'));print(len(F),len(X),len({x[0] for x in X}))
